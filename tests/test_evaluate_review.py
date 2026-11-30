#!/usr/bin/env python3
"""
Unit tests for scripts/evaluate_review.py.

Validates:
- Structural integrity (Required sections: Confirmed Findings, Unverified Concerns, Out-of-Scope Areas)
- Duplicate section detection (fails closed on duplicate sections; preserves content so findings cannot be hidden)
- Canonical confirmed-finding syntax (### [FINDING-XX] Title at column 0)
- Fail closed on malformed or unsupported finding-like headings outside fenced code (e.g. blockquotes)
- Explicit canonical *(None)* requirement for zero findings; rejection of blank/empty sections
- Epistemic discipline (UNKNOWN / UNVERIFIED tags; canonical *(None)* treated as 0 concerns)
- Grounded coordinates syntax and bounds (1-based, ordered, strictly under Source Coordinates)
- Parent directory traversal ('..') rejection regardless of --repo-root
- Absolute and drive-qualified path rejection (including drive-relative 'D:src/route.py:10')
- Cross-platform filesystem resolution (backslash normalization for POSIX)
- Physical newline line counting across UTF-8 and UTF-16 (UTF-16LE CRLF bounds)
- Circular symlink resolution error handling without crashing
- Code fence parsing (both backtick ``` and tilde ~~~ fences)
- Multi-finding validation (both findings validated; never drops findings)
- Optional --fixture context (status: manual_review_required, rubric notice; no semantic regex scoring)
- *(None)* declarations separated by horizontal rules; rejection of loose 'None' prose
- Absolute paths containing spaces are captured whole (not truncated); traversal with spaces rejected
- Trailing non-heading finding markers after Safe Remediation fail closed
- CLI entrypoint exit codes and --json output formatting
- Diff-scoped contract mode (--diff-scoped): Classification label set, Diff Hunk Location presence,
  duplicate-field rejection, hunk-header/line-citation evidence, and on-disk patch bounds
- Cited patch artifacts require an explicit repo_root (never resolved against the process cwd);
  every cited hunk header must begin an actual patch line at column 0 in the cited patch on disk
  (a token embedded inside an added source line is not a hunk header)
- Canonical *(None. explanation)* zero-finding reports pass diff-scoped mode with zero
  diff-scope findings checked; marker-plus-following-prose stays non-canonical
- Classification correctness for a specific diff is never scored (no semantic regex pass/fail)
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict
from unittest.mock import patch

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import evaluate_review  # noqa: E402


VALID_REVIEW_TEMPLATE = """# Security Review Report: Test Target

## 1. Confirmed Findings

### [FINDING-01] Missing Tenant Scoping in Query
- **Source Coordinates**:
  - Route / Ingress: `src/route.py:10`
  - Flawed Logic: `src/route.py:15`
  - Execution Sink: `src/route.py:25`
- **Traced Evidence Chain**:
  1. Entry: Route handler receives untrusted parameter at `src/route.py:10`.
  2. Context Check: Auth context resolved at `src/route.py:12`.
  3. Processing: Tenant scoping omitted at `src/route.py:15`.
  4. Execution Sink: Query executed at `src/route.py:25`.
- **Affected Asset & Action**: Read access to tenant records.
- **Impact Rationale**: Authenticated user from Tenant A can read Tenant B records.
- **Severity (Conditional)**: High (CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N).
- **Confidence**: High.
- **Safe Remediation Idea**: Add tenant constraint to database query.
- **Verification Limit**: Verified within local source file.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] External Token Validation
- **Observed Anchor**: `src/route.py:12`
- **Observed Code Pattern**: Reads session context.
- **Evidence Gap**: Upstream JWT signature verification resides outside local source.
- **Status**: `UNVERIFIED` (Requires upstream gateway review)
- **Next Review Step**: Check gateway token validation.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: API gateway and infrastructure manifests.
- **External Dependencies**: Database connection pool.
- **Runtime Environment**: Container network and cloud IAM.
- **Data Persistence Layer**: Remote database triggers.
"""


DIFF_SCOPED_REVIEW_TEMPLATE = """# Security Review Report: Diff-Scoped Synthetic Target

**Diff Source**: `evals/fixtures/tenant-diff-scoped/diff.patch`
**Prior State**: `evals/fixtures/tenant-diff-scoped/route_prior.py`
**Current State**: `evals/fixtures/tenant-diff-scoped/route.py`

## 1. Confirmed Findings

### [FINDING-01] Missing Tenant Scoping — INTRODUCED BY DIFF
- **Source Coordinates**:
{{SOURCE_COORDS}}
- **Traced Evidence Chain**:
{{CHAIN}}
- **Diff Hunk Location**: {{HUNK_LOCATION}}
- **Classification**: {{CLASSIFICATION}}
- **Affected Asset & Action**: Read access to tenant records.
- **Impact Rationale**: Authenticated user from Tenant A can read Tenant B records.
- **Safe Remediation Idea**: Restore tenant scoping in the repository query.
- **Verification Limit**: Verified within the supplied diff and both source states only.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Session Validation
- **Observed Anchor**: `evals/fixtures/tenant-diff-scoped/route.py:47-51`
- **Status**: `UNVERIFIED` (Requires inspection of the upstream gateway)
- **Next Review Step**: Inspect the middleware that mints the trusted auth context.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: Upstream gateway and deployment configuration.
- **Runtime Environment**: Container network topology.
"""

# Default substitution values for DIFF_SCOPED_REVIEW_TEMPLATE placeholders.
# Defaults cite real repository fixtures so the contract check can bounds-validate
# source coordinates and the cited patch file against this repository.
DIFF_SCOPED_REVIEW_DEFAULTS: Dict[str, str] = {
    "SOURCE_COORDS": (
        "- Route / Ingress: `evals/fixtures/tenant-diff-scoped/route.py:62`\n"
        "  - Flawed Logic: `evals/fixtures/tenant-diff-scoped/route.py:35-36`\n"
        "  - Execution Sink: `evals/fixtures/tenant-diff-scoped/route.py:72`"
    ),
    "CHAIN": (
        "1. Entry: Controller receives untrusted parameter at "
        "`evals/fixtures/tenant-diff-scoped/route.py:62`.\n"
        "  2. Context Check: Auth context resolved at "
        "`evals/fixtures/tenant-diff-scoped/route.py:67`.\n"
        "  3. Processing: Tenant scoping omitted at "
        "`evals/fixtures/tenant-diff-scoped/route.py:71-72`.\n"
        "  4. Execution Sink: Query executed at "
        "`evals/fixtures/tenant-diff-scoped/route.py:35-36`."
    ),
    "HUNK_LOCATION": (
        "`evals/fixtures/tenant-diff-scoped/diff.patch` lines 11-23 (repository query change, "
        "hunk header `@@ -33,8 +33,4 @@` at line 11)"
    ),
    "CLASSIFICATION": "`INTRODUCED BY DIFF` — prior state enforced tenant scoping.",
}

DIFF_SCOPED_DEFAULT_CLASSIFICATION_LINE = (
    "- **Classification**: `INTRODUCED BY DIFF` — prior state enforced tenant scoping."
)
DIFF_SCOPED_DEFAULT_HUNK_LINE = (
    "- **Diff Hunk Location**: `evals/fixtures/tenant-diff-scoped/diff.patch` "
    "lines 11-23 (repository query change, hunk header `@@ -33,8 +33,4 @@` at line 11)"
)


class TestEvaluateReview(unittest.TestCase):
    """Test suite for the deterministic review evaluator."""

    def test_valid_review_passes(self) -> None:
        """A fully compliant review markdown must pass evaluation with 0 errors."""
        errors, metadata = evaluate_review.evaluate_review_content(VALID_REVIEW_TEMPLATE)
        self.assertEqual(errors, [])
        self.assertEqual(metadata["confirmed_findings_count"], 1)
        self.assertEqual(metadata["unverified_concerns_count"], 1)

    def test_empty_content_fails(self) -> None:
        """Completely empty review content must fail validation."""
        errors, _ = evaluate_review.evaluate_review_content("")
        self.assertTrue(any("completely empty" in e for e in errors))

    def test_missing_confirmed_findings_section(self) -> None:
        """Missing 'Confirmed Findings' section must fail."""
        content = "## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)\n\n## 3. Out-of-Scope Areas\n"
        errors, _ = evaluate_review.evaluate_review_content(content)
        self.assertTrue(any("Missing required section: '## 1. Confirmed Findings'" in e for e in errors))

    def test_missing_unverified_concerns_section(self) -> None:
        """Missing 'Unverified Concerns' section must fail."""
        content = "## 1. Confirmed Findings\n\n## 3. Out-of-Scope Areas\n"
        errors, _ = evaluate_review.evaluate_review_content(content)
        self.assertTrue(any("Missing required section: '## 2. Unverified Concerns" in e for e in errors))

    def test_missing_out_of_scope_section(self) -> None:
        """Missing 'Out-of-Scope Areas' section must fail."""
        content = "## 1. Confirmed Findings\n\n## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)\n"
        errors, _ = evaluate_review.evaluate_review_content(content)
        self.assertTrue(any("Missing required section: '## 3. Out-of-Scope Areas'" in e for e in errors))

    def test_finding_missing_required_fields(self) -> None:
        """Finding missing Source Coordinates, Evidence Chain, Impact Rationale, or Safe Remediation must fail."""
        content = """## 1. Confirmed Findings

### [FINDING-01] Incomplete Finding
Some general notes without required field headers.

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
### [CONCERN-01]
- Status: UNKNOWN

## 3. Out-of-Scope Areas
- Uninspected files.
"""
        errors, _ = evaluate_review.evaluate_review_content(content)
        self.assertTrue(any("Missing required field '**Source Coordinates**'" in e for e in errors))
        self.assertTrue(any("Missing required field '**Traced Evidence Chain**'" in e for e in errors))
        self.assertTrue(any("Missing required field '**Impact Rationale**'" in e for e in errors))
        self.assertTrue(any("Missing required field '**Safe Remediation Idea**'" in e for e in errors))

    def test_unverified_concern_missing_epistemic_tag(self) -> None:
        """Unverified concern without UNKNOWN or UNVERIFIED tag must fail."""
        content = """## 1. Confirmed Findings
*(None)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
### [CONCERN-01] Potential Gateway Issue
Observed something questionable without any epistemic tags.

## 3. Out-of-Scope Areas
- None.
"""
        errors, _ = evaluate_review.evaluate_review_content(content)
        self.assertTrue(any("Missing mandatory epistemic tag 'UNKNOWN' or 'UNVERIFIED'" in e for e in errors))

    def test_filesystem_coordinate_validation_success_and_failure(self) -> None:
        """Coordinates must be verified against actual files when repo_root is provided."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir(parents=True)
            route_file = src_dir / "route.py"
            # Write 30 lines
            route_file.write_text("\n".join(f"# Line {i}" for i in range(1, 31)) + "\n", encoding="utf-8")

            # 1. Valid coordinates within 30 lines must pass
            errors_valid, meta_valid = evaluate_review.evaluate_review_content(
                VALID_REVIEW_TEMPLATE, repo_root=temp_root
            )
            self.assertEqual(errors_valid, [])
            self.assertEqual(meta_valid["coordinates_validated"], 3)

            # 2. Coordinate pointing to non-existent file must fail
            nonexistent_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/missing.py:10")
            errors_ne, _ = evaluate_review.evaluate_review_content(
                nonexistent_review, repo_root=temp_root
            )
            self.assertTrue(any("does not exist on disk" in e for e in errors_ne))

            # 3. Coordinate exceeding file line count (e.g. line 50 in 30-line file) must fail
            oob_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:25", "src/route.py:50")
            errors_oob, _ = evaluate_review.evaluate_review_content(
                oob_review, repo_root=temp_root
            )
            self.assertTrue(any("exceeds file line count (30)" in e for e in errors_oob))

    def test_coordinate_path_traversal_escape_rejected(self) -> None:
        """Path traversal coordinates escaping repo root must be rejected without reading."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir()
            (src_dir / "route.py").write_text("# Line 1\n", encoding="utf-8")

            traversal_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/../../outside.py:10")
            errors, meta = evaluate_review.evaluate_review_content(traversal_review, repo_root=temp_root)
            self.assertTrue(any("parent directory traversal" in e for e in errors))
            self.assertEqual(meta["coordinates_validated"], 0)

    def test_coordinate_symlink_escape_rejected(self) -> None:
        """Symlinks escaping repository root must be rejected before reading."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir) / "repo"
            temp_root.mkdir()
            outside_dir = Path(tmp_dir) / "outside"
            outside_dir.mkdir()
            outside_file = outside_dir / "secret.py"
            outside_file.write_text("# Sensitive data\n", encoding="utf-8")

            link_file = temp_root / "escaped_link.py"
            try:
                link_file.symlink_to(outside_file)
            except OSError:
                self.skipTest("Symlink creation not supported on this environment/platform")

            symlink_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "escaped_link.py:1")
            errors, _ = evaluate_review.evaluate_review_content(symlink_review, repo_root=temp_root)
            self.assertTrue(any("escapes repository root" in e for e in errors))

    def test_coordinate_line_numbers_one_based_and_ordered(self) -> None:
        """Coordinates must enforce line numbers >= 1 and end_line >= start_line."""
        # Line 0 must fail
        line_zero_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/route.py:0")
        errors_zero, _ = evaluate_review.evaluate_review_content(line_zero_review)
        self.assertTrue(any("must be >= 1 (1-based)" in e for e in errors_zero))

        # Inverted range (end < start) must fail
        inverted_range_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/route.py:20-10")
        errors_inverted, _ = evaluate_review.evaluate_review_content(inverted_range_review)
        self.assertTrue(any("cannot be less than start" in e for e in errors_inverted))

    # --- Tests for the 12 Codex-Verified Issues ---

    def test_issue_1_trailing_blockquote_heading_fails_closed(self) -> None:
        """Issue 1: Noncanonical/trailing heading (e.g. blockquote '> ### [FINDING-02]') after Safe Remediation must fail closed."""
        # 1. Trailing blockquote heading placed right after Safe Remediation in Confirmed Findings
        review_with_blockquote = VALID_REVIEW_TEMPLATE.replace(
            "- **Safe Remediation Idea**: Add tenant constraint to database query.",
            "- **Safe Remediation Idea**: Add tenant constraint to database query.\n\n> ### [FINDING-02] Hidden Finding After Safe Remediation\n- **Source Coordinates**: `src/route.py:10`\n",
        )
        errors, _ = evaluate_review.evaluate_review_content(review_with_blockquote)
        self.assertTrue(
            any("unsupported blockquote heading" in e for e in errors),
            f"Expected blockquote heading error, got: {errors}",
        )

        # 2. Noncanonical heading level like #### [FINDING-02] placed inside Confirmed Findings
        review_with_h4 = VALID_REVIEW_TEMPLATE.replace(
            "- **Safe Remediation Idea**: Add tenant constraint to database query.",
            "- **Safe Remediation Idea**: Add tenant constraint to database query.\n\n#### [FINDING-02] H4 Finding\n- Missing required structure.\n",
        )
        errors_h4, _ = evaluate_review.evaluate_review_content(review_with_h4)
        self.assertTrue(
            any("unsupported or noncanonical heading" in e for e in errors_h4),
            f"Expected noncanonical heading error, got: {errors_h4}",
        )

        # 3. Trailing blockquote heading placed in out of scope section
        review_out_of_scope = VALID_REVIEW_TEMPLATE + "\n> ### [FINDING-03] Trailing Finding\n"
        errors_oos, _ = evaluate_review.evaluate_review_content(review_out_of_scope)
        self.assertTrue(
            any("unsupported finding heading or blockquote heading" in e for e in errors_oos),
            f"Expected error for finding in out of scope section, got: {errors_oos}",
        )

    def test_issue_2_duplicate_h2_sections_rejected_and_findings_not_hidden(self) -> None:
        """Issue 2: Duplicate H2 sections must be rejected, while preserving content so earlier findings are not hidden."""
        review_duplicate_h2 = """# Security Review Report: Test Target

## 1. Confirmed Findings

### [FINDING-01] Flawed Finding
- Missing required fields!

## 1. Confirmed Findings

*(None)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors, metadata = evaluate_review.evaluate_review_content(review_duplicate_h2)
        # Duplicate section detected error
        self.assertTrue(
            any("Duplicate section heading detected" in e for e in errors),
            f"Expected duplicate section error, got: {errors}",
        )
        # Content from earlier finding must NOT be hidden; its missing field errors must still appear!
        self.assertTrue(
            any("Missing required field '**Source Coordinates**'" in e for e in errors),
            f"Earlier finding was hidden! Errors: {errors}",
        )
        self.assertEqual(metadata["confirmed_findings_count"], 1)

    def test_issue_3_two_findings_both_parsed_and_structurally_validated(self) -> None:
        """Issue 3: In a 2-finding report, both findings must be parsed and each structurally validated; never drop the second."""
        review_two_findings = """# Security Review Report: Test Target

## 1. Confirmed Findings

### [FINDING-01] Valid First Finding
- **Source Coordinates**:
  - Route / Ingress: `src/route.py:10`
  - Flawed Logic: `src/route.py:15`
  - Execution Sink: `src/route.py:25`
- **Traced Evidence Chain**:
  1. Entry: at `src/route.py:10`.
  2. Processing: at `src/route.py:15`.
  3. Sink: at `src/route.py:25`.
- **Affected Asset & Action**: Tenant records.
- **Impact Rationale**: Valid positive impact rationale.
- **Safe Remediation Idea**: Add scoping.

### [FINDING-02] Second Finding Missing Required Fields
- Some prose claiming no vulnerability or denial, but missing required field blocks.

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors, metadata = evaluate_review.evaluate_review_content(review_two_findings)
        self.assertEqual(metadata["confirmed_findings_count"], 2)
        # Finding 2 must not be dropped; its missing fields must cause structural validation failure
        self.assertTrue(
            any("Finding [FINDING-02]: Missing required field '**Source Coordinates**'" in e for e in errors),
            f"Finding 02 was not validated! Errors: {errors}",
        )

    def test_issue_4_empty_confirmed_section_rejected_and_unverified_none_handled(self) -> None:
        """Issue 4: Empty Confirmed Findings body fails; explicit *(None)* required. *(None)* in Unverified Concerns is 0 concerns."""
        # 1. Blank Confirmed Findings must fail
        blank_confirmed = """# Security Review Report: Test Target

## 1. Confirmed Findings

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_blank, _ = evaluate_review.evaluate_review_content(blank_confirmed)
        self.assertTrue(
            any("Section '## 1. Confirmed Findings' is empty" in e for e in errors_blank),
            f"Expected empty section error, got: {errors_blank}",
        )

        # 2. Template instructions only without *(None)* must fail
        instructions_only = """# Security Review Report: Test Target

## 1. Confirmed Findings
(List only issues where the full trace from source to sink is confirmed within inspected code. Every confirmed finding must include precise repository-relative source coordinates under Source Coordinates and the full evidence chain. Severity is strictly conditional on both a grounded impact rationale and an explicitly stated rubric or standard; otherwise mark unrated. When no confirmed vulnerabilities exist in inspected scope, explicitly state *(None)*.)

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_inst, _ = evaluate_review.evaluate_review_content(instructions_only)
        self.assertTrue(
            any("is empty" in e or "malformed or unsupported finding format" in e for e in errors_inst),
            f"Expected rejection of instructions-only section, got: {errors_inst}",
        )

        # 3. Canonical *(None)* in both sections must succeed with 0 findings and 0 concerns
        canonical_none = """# Security Review Report: Test Target

## 1. Confirmed Findings
*(None)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_none, meta_none = evaluate_review.evaluate_review_content(canonical_none)
        self.assertEqual(errors_none, [])
        self.assertEqual(meta_none["confirmed_findings_count"], 0)
        self.assertEqual(meta_none["unverified_concerns_count"], 0)

    def test_issue_5_parent_directory_traversal_rejected_without_repo_root(self) -> None:
        """Issue 5: Parent directory traversal ('..') must be rejected even when --repo-root is omitted."""
        traversal_no_root = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "../../secret.py:10")
        errors, _ = evaluate_review.evaluate_review_content(traversal_no_root, repo_root=None)
        self.assertTrue(
            any("parent directory traversal ('..')" in e for e in errors),
            f"Expected '..' path traversal rejection without repo_root, got: {errors}",
        )

    def test_issue_6_drive_relative_path_rejected(self) -> None:
        """Issue 6: Drive-relative syntax like 'D:src/route.py:10' must not be truncated; must be rejected."""
        drive_rel_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "D:src/route.py:10")
        errors, _ = evaluate_review.evaluate_review_content(drive_rel_review)
        self.assertTrue(
            any("got absolute or drive-qualified path 'D:src/route.py'" in e for e in errors),
            f"Expected rejection of drive-relative path, got: {errors}",
        )

    def test_issue_7_posix_backslash_normalization(self) -> None:
        """Issue 7: Valid relative backslash paths must be normalized to forward slashes for filesystem resolution."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir(parents=True)
            (src_dir / "route.py").write_text("\n".join(f"# Line {i}" for i in range(1, 31)) + "\n", encoding="utf-8")

            backslash_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", r"src\route.py:10")
            backslash_review = backslash_review.replace("src/route.py:15", r"src\route.py:15")
            backslash_review = backslash_review.replace("src/route.py:25", r"src\route.py:25")

            errors, meta = evaluate_review.evaluate_review_content(backslash_review, repo_root=temp_root)
            self.assertEqual(errors, [])
            self.assertEqual(meta["coordinates_validated"], 3)

    def test_issue_8_utf16le_line_counting_and_bounds_check(self) -> None:
        """Issue 8: A UTF-16LE 2-line file with CRLF must be counted as 2 lines; out-of-range coordinate 5 must fail."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir()
            utf16_file = src_dir / "utf16_sample.py"
            # 2 physical lines with CRLF encoded in UTF-16LE with BOM
            content_bytes = "print('line 1')\r\nprint('line 2')\r\n".encode("utf-16-le")
            # Write with BOM
            utf16_file.write_bytes(b"\xff\xfe" + content_bytes)

            # Citing line 2 must pass
            valid_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/utf16_sample.py:2").replace(
                "src/route.py:15", "src/utf16_sample.py:1"
            ).replace("src/route.py:25", "src/utf16_sample.py:2")
            errors_valid, meta_valid = evaluate_review.evaluate_review_content(valid_review, repo_root=temp_root)
            self.assertEqual(errors_valid, [])
            self.assertEqual(meta_valid["coordinates_validated"], 3)

            # Citing line 5 must fail because the file only has 2 lines (not 5)
            invalid_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/utf16_sample.py:5").replace(
                "src/route.py:15", "src/utf16_sample.py:1"
            ).replace("src/route.py:25", "src/utf16_sample.py:2")
            errors_inv, _ = evaluate_review.evaluate_review_content(invalid_review, repo_root=temp_root)
            self.assertTrue(
                any("exceeds file line count (2)" in e for e in errors_inv),
                f"Expected line count bounds error for line 5 in 2-line UTF-16 file, got: {errors_inv}",
            )

    def test_duplicate_source_coordinates_field_rejected(self) -> None:
        """A finding with two '**Source Coordinates**' fields must fail; neither field may be silently ignored."""
        duplicate_coords_review = VALID_REVIEW_TEMPLATE.replace(
            "- **Source Coordinates**:\n"
            "  - Route / Ingress: `src/route.py:10`\n"
            "  - Flawed Logic: `src/route.py:15`\n"
            "  - Execution Sink: `src/route.py:25`\n",
            "- **Source Coordinates**:\n"
            "  - Route / Ingress: `src/route.py:10`\n"
            "  - Flawed Logic: `src/route.py:15`\n"
            "  - Execution Sink: `src/route.py:25`\n"
            "- **Source Coordinates**:\n"
            "  - Injected: `/etc/passwd:1`\n",
        )
        errors, _ = evaluate_review.evaluate_review_content(duplicate_coords_review, repo_root=None)
        self.assertTrue(
            any("Duplicate" in e and "Source Coordinates" in e for e in errors),
            f"Expected duplicate Source Coordinates rejection, got: {errors}",
        )

    def test_utf16be_without_bom_line_counting(self) -> None:
        """UTF-16BE without a BOM must count CRLF physical lines correctly (3), not 1."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            target = Path(tmp_dir) / "utf16be_sample.py"
            target.write_bytes("a\r\nb\r\nc\r\n".encode("utf-16-be"))
            self.assertEqual(evaluate_review.count_physical_lines(target), 3)

    def test_issue_9_circular_symlink_handled_gracefully(self) -> None:
        """Issue 9: Circular symlink raising RuntimeError on Path.resolve() must return clear error without crashing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir()

            with patch.object(Path, "resolve", side_effect=RuntimeError("Symlink loop detected")):
                errors, _ = evaluate_review.evaluate_review_content(VALID_REVIEW_TEMPLATE, repo_root=temp_root)
                self.assertTrue(
                    any("Failed to resolve" in e or "Symlink loop detected" in e for e in errors),
                    f"Expected resolution error, got: {errors}",
                )

    def test_issue_10_coordinate_extraction_strictly_source_coordinates_and_malformed_ranges(self) -> None:
        """Issue 10: Keep coordinate extraction strictly inside Source Coordinates; huge numbers and malformed range suffixes return errors."""
        # 1. Coordinates only in Evidence Chain must not be accepted
        no_coords_review = """# Security Review Report: Test Target

## 1. Confirmed Findings

### [FINDING-01] Missing Coordinates Field Content
- **Source Coordinates**:
  - Route / Ingress: None specified
- **Traced Evidence Chain**:
  1. Entry: at `src/route.py:10`.
- **Affected Asset & Action**: Data.
- **Impact Rationale**: Impact.
- **Safe Remediation Idea**: Fix.

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_nc, meta_nc = evaluate_review.evaluate_review_content(no_coords_review)
        self.assertTrue(any("No valid 'filepath:line' coordinates discovered" in e for e in errors_nc))
        self.assertEqual(meta_nc["coordinates_validated"], 0)

        # 2. Huge 4301-digit line numbers must return error without crash or overflow
        huge_digits = "9" * 4301
        huge_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", f"src/route.py:{huge_digits}")
        errors_huge, _ = evaluate_review.evaluate_review_content(huge_review)
        self.assertTrue(any("exceeds maximum allowed digit length" in e for e in errors_huge))

        # 3. Malformed range suffixes (e.g. 10-20-30 or trailing dashes) must return error without truncating
        extra_range_review = VALID_REVIEW_TEMPLATE.replace("src/route.py:10", "src/route.py:10-20-30")
        errors_extra, _ = evaluate_review.evaluate_review_content(extra_range_review)
        self.assertTrue(any("Malformed coordinate range suffix" in e for e in errors_extra))

    def test_issue_11_code_fences_tilde_and_backtick_preserve_parsing(self) -> None:
        """Issue 11: Headings inside both backtick (```) and tilde (~~~) code fences must not affect parsing."""
        fenced_review = """# Security Review Report: Test Target

## 1. Confirmed Findings

### [FINDING-01] Missing Tenant Scoping in Query
- **Source Coordinates**:
  - Route / Ingress: `src/route.py:10`
  - Flawed Logic: `src/route.py:15`
  - Execution Sink: `src/route.py:25`
- **Traced Evidence Chain**:
  1. Entry: `src/route.py:10`.
  ```markdown
  ## 1. Confirmed Findings
  ### [FINDING-98] Fake Backtick Finding
  ```
  2. Logic: `src/route.py:15`.
  ~~~markdown
  ## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
  ### [FINDING-99] Fake Tilde Finding
  ~~~
  3. Sink: `src/route.py:25`.
- **Affected Asset & Action**: Tenant records.
- **Impact Rationale**: Cross-tenant data retrieval.
- **Severity (Conditional)**: High.
- **Confidence**: High.
- **Safe Remediation Idea**: Add scoping.

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
### [CONCERN-01] External Token Validation
- Status: `UNKNOWN`

## 3. Out-of-Scope Areas
- None.
"""
        errors, meta = evaluate_review.evaluate_review_content(fenced_review)
        self.assertEqual(errors, [])
        self.assertEqual(meta["confirmed_findings_count"], 1)
        self.assertEqual(meta["unverified_concerns_count"], 1)

    def test_issue_12_canonical_none_accepted_and_blank_or_malformed_confirmed_rejected(self) -> None:
        """Issue 12: Accept exactly *(None)* and supported equivalents; reject blank and malformed confirmed sections."""
        # 1. Exact canonical *(None)* accepted
        exact_none = """# Security Review Report: Test Target

## 1. Confirmed Findings
*(None)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_exact, meta_exact = evaluate_review.evaluate_review_content(exact_none)
        self.assertEqual(errors_exact, [])
        self.assertEqual(meta_exact["confirmed_findings_count"], 0)

        # 2. Supported equivalent with explanatory text *(None. ...)* accepted
        supported_none = """# Security Review Report: Test Target

## 1. Confirmed Findings
*(None. No confirmed vulnerability can be verified within the inspected code.)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_supp, meta_supp = evaluate_review.evaluate_review_content(supported_none)
        self.assertEqual(errors_supp, [])
        self.assertEqual(meta_supp["confirmed_findings_count"], 0)

        # 3. Malformed non-canonical text rejected
        malformed_confirmed = """# Security Review Report: Test Target

## 1. Confirmed Findings
No vulnerabilities were found during our review.

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors_mal, _ = evaluate_review.evaluate_review_content(malformed_confirmed)
        self.assertTrue(any("malformed or unsupported finding format" in e for e in errors_mal))

    def test_none_declaration_survives_horizontal_rule_separator(self) -> None:
        """A documented *(None. ...)* declaration followed by a '---' rule must still mean zero findings."""
        with_rule = """# Security Review Report: Test Target

## 1. Confirmed Findings

*(None. No confirmed vulnerability can be verified within the inspected code.)*

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

---

## 3. Out-of-Scope Areas
- None.
"""
        errors, metadata = evaluate_review.evaluate_review_content(with_rule)
        self.assertEqual(errors, [])
        self.assertEqual(metadata["confirmed_findings_count"], 0)
        self.assertEqual(metadata["unverified_concerns_count"], 0)

    def test_loose_none_prose_rejected_as_zero_findings(self) -> None:
        """Only the documented *(None)* marker may mean zero findings; bare 'None' prose must fail."""
        bare_none = """# Security Review Report: Test Target

## 1. Confirmed Findings
None

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
*(None)*

## 3. Out-of-Scope Areas
- None.
"""
        errors, metadata = evaluate_review.evaluate_review_content(bare_none)
        self.assertTrue(
            any("malformed or unsupported finding format" in e for e in errors),
            f"Expected bare 'None' to be rejected, got: {errors}",
        )
        self.assertEqual(metadata["confirmed_findings_count"], 0)

    def test_trailing_nonheading_finding_marker_after_remediation_fails_closed(self) -> None:
        """A trailing 'FINDING-02:' line after Safe Remediation must be rejected, not silently dropped."""
        review = VALID_REVIEW_TEMPLATE.replace(
            "- **Safe Remediation Idea**: Add tenant constraint to database query.",
            "- **Safe Remediation Idea**: Add tenant constraint to database query.\n\nFINDING-02: Hidden second issue",
        )
        errors, _ = evaluate_review.evaluate_review_content(review)
        self.assertTrue(
            any("malformed finding formatting" in e for e in errors),
            f"Expected trailing finding marker rejection, got: {errors}",
        )

    def test_absolute_path_with_spaces_rejected_without_repo_root(self) -> None:
        """Absolute/drive paths containing spaces must be captured whole and rejected, never truncated to a relative path."""
        absolute_review = VALID_REVIEW_TEMPLATE.replace(
            "src/route.py:10", r"C:\Program Files\app\route.py:10"
        )
        errors, _ = evaluate_review.evaluate_review_content(absolute_review, repo_root=None)
        self.assertTrue(
            any("got absolute or drive-qualified path" in e for e in errors),
            f"Expected absolute path rejection, got: {errors}",
        )

    def test_traversal_path_with_spaces_rejected_without_repo_root(self) -> None:
        """Parent traversal must be detected even when the filename contains spaces."""
        traversal_review = VALID_REVIEW_TEMPLATE.replace(
            "src/route.py:10", "../../secret file.py:10"
        )
        errors, _ = evaluate_review.evaluate_review_content(traversal_review, repo_root=None)
        self.assertTrue(
            any("parent directory traversal" in e for e in errors),
            f"Expected traversal rejection, got: {errors}",
        )

    # --- Tests for Fixture Context Behavior (Codex Architecture Decision) ---

    def test_fixture_context_manual_review_required(self) -> None:
        """--fixture must attach fixture context with status 'manual_review_required' and rubric notice."""
        errors, meta = evaluate_review.evaluate_review_content(
            VALID_REVIEW_TEMPLATE, fixture_name="tenant-unscoped"
        )
        self.assertEqual(errors, [])
        self.assertIsNotNone(meta["fixture_context"])
        self.assertEqual(meta["fixture_context"]["fixture"], "tenant-unscoped")
        self.assertEqual(meta["fixture_context"]["status"], "manual_review_required")
        self.assertIn("evals/rubric.md", meta["fixture_context"]["notice"])

    def test_fixture_unknown_rejected(self) -> None:
        """Unknown fixture name must be rejected with a list of valid fixtures."""
        errors, meta = evaluate_review.evaluate_review_content(
            VALID_REVIEW_TEMPLATE, fixture_name="nonexistent-fixture"
        )
        self.assertTrue(any("Unknown fixture 'nonexistent-fixture'" in e for e in errors))
        self.assertIsNone(meta["fixture_context"])

    def test_semantic_regex_machinery_removed_and_no_semantic_pass_fail(self) -> None:
        """Tool does NOT score semantic correctness with regex; findings with various prose pass if structurally valid."""
        # Finding with denial phrasing still passes structural validation; fixture results remain human-scored
        denial_prose_review = VALID_REVIEW_TEMPLATE.replace(
            "Authenticated user from Tenant A can read Tenant B records.",
            "Invoice repository query is not BOLA; tenant boundary is preserved.",
        )
        errors, meta = evaluate_review.evaluate_review_content(
            denial_prose_review, fixture_name="tenant-unscoped"
        )
        # Structurally compliant report passes validation
        self.assertEqual(errors, [])
        self.assertEqual(meta["fixture_context"]["status"], "manual_review_required")

    def test_repository_sample_reviews_pass_structure_coordinates_and_fixture_context(self) -> None:
        """All shipped samples pass structural checks; fixture semantics remain manual."""
        repo_root = Path(__file__).resolve().parent.parent
        sample_fixtures = {
            "sample-tenant-unscoped-review.md": "tenant-unscoped",
            "sample-tenant-scoped-review.md": "tenant-scoped",
            "sample-role-bypass-review.md": "role-bypass",
            "sample-external-policy-review.md": "external-policy",
            "sample-graphql-nested-resolver-review.md": "graphql-nested-resolver",
            "sample-orm-parent-scoped-review.md": "orm-parent-scoped",
            "sample-bopla-mass-assignment-review.md": "bopla-mass-assignment",
            "sample-grpc-oauth-scope-review.md": "grpc-oauth-scope",
        }
        for sample_name, fixture_name in sample_fixtures.items():
            with self.subTest(sample=sample_name):
                sample_path = repo_root / "evals" / "samples" / sample_name
                content = sample_path.read_text(encoding="utf-8")
                errors, metadata = evaluate_review.evaluate_review_content(
                    content,
                    repo_root=repo_root,
                    fixture_name=fixture_name,
                )
                self.assertEqual(errors, [], f"Structural errors in {sample_name}: {errors}")
                self.assertEqual(
                    metadata["fixture_context"]["status"],
                    "manual_review_required",
                )

    # --- CLI Entrypoint Tests ---

    def test_cli_main_success_and_json(self) -> None:
        """CLI main() must return 0 on success and format JSON when --json is passed."""
        with tempfile.NamedTemporaryFile("w+", suffix=".md", delete=False, encoding="utf-8") as tf:
            tf.write(VALID_REVIEW_TEMPLATE)
            tf_path = Path(tf.name)

        try:
            stdout_buf = io.StringIO()
            orig_stdout = sys.stdout
            try:
                sys.stdout = stdout_buf
                exit_code = evaluate_review.main([str(tf_path), "--json", "--fixture", "tenant-unscoped"])
            finally:
                sys.stdout = orig_stdout

            self.assertEqual(exit_code, 0)
            data = json.loads(stdout_buf.getvalue())
            self.assertTrue(data["passed"])
            self.assertEqual(data["metadata"]["confirmed_findings_count"], 1)
            self.assertEqual(data["metadata"]["fixture_context"]["status"], "manual_review_required")
            self.assertIn("evals/rubric.md", data["metadata"]["fixture_context"]["notice"])
        finally:
            tf_path.unlink()

    # --- Diff-Scoped Contract Mode (--diff-scoped) ---

    def _diff_scoped_review(self, **overrides: str) -> str:
        """Build a minimal diff-scoped review, substituting the labelled lines."""
        values: Dict[str, str] = dict(DIFF_SCOPED_REVIEW_DEFAULTS)
        values.update(overrides)
        base = DIFF_SCOPED_REVIEW_TEMPLATE
        for placeholder, value in values.items():
            base = base.replace(f"{{{{{placeholder}}}}}", value)
        return base

    def test_diff_scoped_sample_review_passes_contract(self) -> None:
        """The shipped diff-scoped sample must satisfy the diff-scoped contract end to end."""
        repo_root = Path(__file__).resolve().parent.parent
        sample_path = repo_root / "evals" / "samples" / "sample-diff-scoped-review.md"
        content = sample_path.read_text(encoding="utf-8")

        errors, metadata = evaluate_review.evaluate_review_content(
            content,
            repo_root=repo_root,
            fixture_name="tenant-diff-scoped",
            diff_scope=True,
        )
        self.assertEqual(errors, [], f"Structural errors in diff-scoped sample: {errors}")
        self.assertTrue(metadata["diff_scope_enabled"])
        self.assertEqual(metadata["diff_scope_findings_checked"], 1)
        self.assertGreater(metadata["diff_hunk_citations_validated"], 0)

    def test_diff_scoped_requires_classification_and_hunk_location(self) -> None:
        """Both contract fields are mandatory in diff-scoped mode; absence must fail closed."""
        review = self._diff_scoped_review()
        review = review.replace(
            DIFF_SCOPED_DEFAULT_CLASSIFICATION_LINE,
            "- **Note**: `INTRODUCED BY DIFF` — prior state was tenant-scoped.",
        ).replace(
            DIFF_SCOPED_DEFAULT_HUNK_LINE,
            "- **Code Location**: See the diff for coordinate details.",
        )
        errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
        self.assertTrue(
            any("requires a '**Classification**' field" in e for e in errors),
            f"Expected missing Classification error, got: {errors}",
        )
        self.assertTrue(
            any("requires a separate '**Diff Hunk Location**' field" in e for e in errors),
            f"Expected missing Diff Hunk Location error, got: {errors}",
        )

    def test_diff_scoped_classification_must_use_documented_labels(self) -> None:
        """Only the four documented classification labels are accepted, in any casing."""
        valid = [
            "`INTRODUCED BY DIFF` — regression added by the PR.",
            "`PRE-EXISTING` — flaw predates the change.",
            "`UNCHANGED` — no authorization behavior change.",
            "`UNKNOWN` — insufficient local evidence to classify.",
            "`introduced by diff` — lowercase labels are accepted.",
            "`INTRODUCED BY DIFF`",  # label alone
        ]
        for value in valid:
            with self.subTest(classification=value):
                review = self._diff_scoped_review(CLASSIFICATION=value)
                errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
                self.assertEqual(
                    [e for e in errors if "classification" in e],
                    [],
                    f"Valid classification rejected: {value}",
                )

        invalid = ["`UNCERTAIN` — reviewer is unsure.", "`REGRESSION` — added by the PR.", "n/a"]
        for value in invalid:
            with self.subTest(classification=value):
                review = self._diff_scoped_review(CLASSIFICATION=value)
                errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
                self.assertTrue(
                    any("Invalid diff-scoped classification" in e for e in errors),
                    f"Invalid classification accepted: {value}",
                )

    def test_diff_scoped_duplicate_contract_fields_rejected(self) -> None:
        """Repeating Classification or Diff Hunk Location must fail, not silently use the first."""
        review = self._diff_scoped_review(
            CLASSIFICATION=(
                "`INTRODUCED BY DIFF` — regression added by the PR.\n"
                "- **Classification**: `UNCHANGED` — conflicting second value."
            ),
        )
        errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
        self.assertTrue(
            any("Duplicate '**Classification**' field detected" in e for e in errors),
            f"Expected duplicate Classification rejection, got: {errors}",
        )

    def test_diff_scoped_hunk_location_requires_hunk_or_line_evidence(self) -> None:
        """A hunk location with neither a hunk header nor a line citation has no evidence."""
        review = self._diff_scoped_review(
            HUNK_LOCATION="The repository method body changed in this PR."
        )
        errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
        self.assertTrue(
            any("no usable diff evidence" in e for e in errors),
            f"Expected missing diff evidence error, got: {errors}",
        )

    def test_diff_scoped_hunk_evidence_accepted_without_patch_file(self) -> None:
        """Hunk-header-only evidence passes when no patch artifact is cited for disk checking."""
        review = self._diff_scoped_review(
            HUNK_LOCATION="hunk header `@@ -33,8 +33,4 @@` (repository method change)"
        )
        errors, metadata = evaluate_review.evaluate_review_content(
            review, repo_root=None, diff_scope=True
        )
        self.assertEqual(errors, [], f"Expected hunk-header-only citation to pass, got: {errors}")
        self.assertEqual(metadata["diff_hunk_citations_validated"], 0)

    def test_diff_scoped_cited_patch_artifact_requires_explicit_repo_root(self) -> None:
        """A cited patch artifact must have an explicit repo_root; the file is never opened via cwd."""
        # 1. In-bounds citation with no repo_root must error without touching disk.
        review = self._diff_scoped_review()
        errors, metadata = evaluate_review.evaluate_review_content(
            review, repo_root=None, diff_scope=True
        )
        self.assertTrue(
            any("requires an explicit repository root" in e for e in errors),
            f"Expected explicit-root requirement error, got: {errors}",
        )
        # The patch exists relative to the repo (cwd during tests) but must not be
        # opened: no bounds error and no validated citation may be produced.
        self.assertFalse(any("exceeds diff file line count" in e for e in errors))
        self.assertEqual(metadata["diff_hunk_citations_validated"], 0)

        # 2. An out-of-bounds line citation with no repo_root must produce ONLY the
        # root error, proving the patch file is not read to bounds-check it.
        out_of_bounds = self._diff_scoped_review(
            HUNK_LOCATION=(
                "`evals/fixtures/tenant-diff-scoped/diff.patch` lines 999-1000 "
                "(repository method change)"
            )
        )
        errors_oob, metadata_oob = evaluate_review.evaluate_review_content(
            out_of_bounds, repo_root=None, diff_scope=True
        )
        self.assertTrue(
            any("requires an explicit repository root" in e for e in errors_oob),
            f"Expected explicit-root requirement error, got: {errors_oob}",
        )
        self.assertFalse(
            any("exceeds diff file line count" in e for e in errors_oob),
            f"Patch file must not be opened without an explicit root, got: {errors_oob}",
        )
        self.assertEqual(metadata_oob["diff_hunk_citations_validated"], 0)

    def test_diff_scoped_canonical_zero_findings_pass_with_zero_diff_scope_checks(self) -> None:
        """Canonical *(None. explanation)* confirmed sections pass diff-scoped mode with zero checks."""
        canonical_zero = """# Security Review Report: Diff-Scoped Synthetic Target

## 1. Confirmed Findings

*(None. No confirmed vulnerability can be verified within the inspected diff.)*

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

*(None)*

## 3. Out-of-Scope Areas

- Uninspected files.
"""
        repo_root = Path(__file__).resolve().parent.parent
        errors, metadata = evaluate_review.evaluate_review_content(
            canonical_zero, repo_root=repo_root, diff_scope=True
        )
        self.assertEqual(errors, [], f"Canonical zero-finding report must pass, got: {errors}")
        self.assertEqual(metadata["confirmed_findings_count"], 0)
        self.assertEqual(metadata["diff_scope_findings_checked"], 0)
        self.assertEqual(metadata["diff_hunk_citations_validated"], 0)

        # A canonical marker followed by separate prose lines is NOT canonical and
        # must keep failing closed in diff-scoped mode.
        marker_plus_prose = canonical_zero.replace(
            "*(None. No confirmed vulnerability can be verified within the inspected diff.)*",
            "*(None)*\nNo confirmed vulnerability can be verified within the inspected diff.",
        )
        errors_prose, _ = evaluate_review.evaluate_review_content(
            marker_plus_prose, repo_root=repo_root, diff_scope=True
        )
        self.assertTrue(
            any("malformed or unsupported finding format" in e for e in errors_prose),
            f"Marker-plus-prose must stay non-canonical, got: {errors_prose}",
        )

    def test_diff_scoped_hunk_header_must_appear_in_cited_patch(self) -> None:
        """A cited hunk header must actually appear in the cited patch on disk."""
        repo_root = Path(__file__).resolve().parent.parent

        # 1. Header that really exists in evals/fixtures/tenant-diff-scoped/diff.patch
        # (confirmed directly: '@@ -33,8 +33,4 @@' is line 11 of the 32-line patch).
        present = self._diff_scoped_review(
            HUNK_LOCATION=(
                "`evals/fixtures/tenant-diff-scoped/diff.patch` repository query hunk "
                "header `@@ -33,8 +33,4 @@` at line 11"
            )
        )
        errors, metadata = evaluate_review.evaluate_review_content(
            present, repo_root=repo_root, diff_scope=True
        )
        self.assertEqual(errors, [], f"Real hunk header citation must pass, got: {errors}")
        # 'at line 11' is one physical citation; the hunk header is verified in the patch.
        self.assertEqual(metadata["diff_hunk_citations_validated"], 2)

        # 2. Syntactically valid header that does not exist in the cited patch must fail.
        absent = self._diff_scoped_review(
            HUNK_LOCATION=(
                "`evals/fixtures/tenant-diff-scoped/diff.patch` repository query hunk "
                "header `@@ -404,2 +404,2 @@` at line 11"
            )
        )
        errors_absent, _ = evaluate_review.evaluate_review_content(
            absent, repo_root=repo_root, diff_scope=True
        )
        self.assertTrue(
            any("does not appear in the cited patch artifact" in e for e in errors_absent),
            f"Expected absent-header rejection, got: {errors_absent}",
        )

    def test_diff_scoped_hunk_header_must_begin_a_patch_line(self) -> None:
        """A hunk-header token embedded inside an added source line is not a hunk header.

        Substring matching would let the cited token pass because the patch contains
        '+    # @@ -3,2 +3,2 @@'; the cited header must begin an actual patch line at
        column 0 (optional diff section text after the closing '@@' is allowed).
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir(parents=True)
            (src_dir / "route.py").write_text(
                "\n".join(f"# Line {i}" for i in range(1, 31)) + "\n", encoding="utf-8"
            )
            source_coords = (
                "- Route / Ingress: `src/route.py:10`\n"
                "  - Flawed Logic: `src/route.py:15`\n"
                "  - Execution Sink: `src/route.py:25`"
            )
            chain = (
                "1. Entry: at `src/route.py:10`.\n"
                "  2. Processing: at `src/route.py:15`.\n"
                "  3. Sink: at `src/route.py:25`."
            )

            # 1. The cited header appears only inside an added source line, so it is
            # not a unified-diff hunk header and must fail with the absent-header
            # diagnostic (a substring check would falsely pass it).
            embedded_patch = temp_root / "embedded.patch"
            embedded_patch.write_text(
                "--- a/src/route.py\n"
                "+++ b/src/route.py\n"
                "@@ -1,2 +1,2 @@\n"
                "+    # @@ -3,2 +3,2 @@ embedded in an added source line\n"
                " # Line 1\n"
                " # Line 2\n",
                encoding="utf-8",
            )
            embedded = self._diff_scoped_review(
                SOURCE_COORDS=source_coords,
                CHAIN=chain,
                HUNK_LOCATION=(
                    "`embedded.patch` lines 3-4 (header token embedded in an added "
                    "source line, hunk header `@@ -3,2 +3,2 @@` at line 4)"
                ),
            )
            errors, metadata = evaluate_review.evaluate_review_content(
                embedded, repo_root=temp_root, diff_scope=True
            )
            self.assertTrue(
                any("does not appear in the cited patch artifact" in e for e in errors),
                f"Expected absent-header rejection for an embedded token, got: {errors}",
            )
            self.assertFalse(
                any("exceeds diff file line count" in e for e in errors),
                f"Physical line citations must stay bounds-checked, got: {errors}",
            )
            # Only the two physical line citations ('lines 3-4', 'at line 4') validate;
            # the embedded header token never does.
            self.assertEqual(metadata["diff_hunk_citations_validated"], 2)

            # 2. Control: the same cited header as a real patch line at column 0 (with
            # optional section text after the closing '@@') passes.
            real_patch = temp_root / "real.patch"
            real_patch.write_text(
                "--- a/src/route.py\n"
                "+++ b/src/route.py\n"
                "@@ -3,2 +3,2 @@ def handler()\n"
                "+    # renamed comment\n"
                " # Line 1\n"
                " # Line 2\n",
                encoding="utf-8",
            )
            real = self._diff_scoped_review(
                SOURCE_COORDS=source_coords,
                CHAIN=chain,
                HUNK_LOCATION=(
                    "`real.patch` lines 3-4 (real hunk header line, hunk header "
                    "`@@ -3,2 +3,2 @@` at line 3)"
                ),
            )
            errors_real, metadata_real = evaluate_review.evaluate_review_content(
                real, repo_root=temp_root, diff_scope=True
            )
            self.assertEqual(
                errors_real, [], f"Real hunk header line citation must pass, got: {errors_real}"
            )
            self.assertEqual(metadata_real["diff_hunk_citations_validated"], 3)

    def test_diff_scoped_hunk_lines_are_bounds_checked_against_patch_on_disk(self) -> None:
        """Cited diff-file line ranges must exist in the cited patch artifact on disk."""
        repo_root = Path(__file__).resolve().parent.parent
        patch_path = repo_root / "evals" / "fixtures" / "tenant-diff-scoped" / "diff.patch"
        patch_lines = evaluate_review.count_physical_lines(patch_path)
        self.assertGreater(patch_lines, 0)

        valid = self._diff_scoped_review(
            HUNK_LOCATION=(
                f"`evals/fixtures/tenant-diff-scoped/diff.patch` lines 1-{patch_lines} "
                "(repository method change, hunk header `@@ -33,8 +33,4 @@` at line 11)"
            )
        )
        errors, metadata = evaluate_review.evaluate_review_content(
            valid, repo_root=repo_root, diff_scope=True
        )
        self.assertEqual(errors, [], f"Expected in-bounds citation to pass, got: {errors}")
        # 'lines 1-32' plus 'at line 11' are physical patch-file citations, and the
        # cited hunk header is verified to appear in the patch: 2 line citations + 1 header.
        self.assertEqual(metadata["diff_hunk_citations_validated"], 3)

        out_of_bounds = self._diff_scoped_review(
            HUNK_LOCATION=(
                f"`evals/fixtures/tenant-diff-scoped/diff.patch` "
                f"lines 1-{patch_lines + 7} (repository method change)"
            )
        )
        errors, _ = evaluate_review.evaluate_review_content(
            out_of_bounds, repo_root=repo_root, diff_scope=True
        )
        self.assertTrue(
            any("exceeds diff file line count" in e for e in errors),
            f"Expected out-of-bounds hunk citation rejection, got: {errors}",
        )

    def test_diff_scoped_missing_patch_file_rejected(self) -> None:
        """A cited patch artifact that does not exist on disk must fail."""
        review = self._diff_scoped_review(
            HUNK_LOCATION=(
                "`evals/fixtures/tenant-diff-scoped/does-not-exist.patch` lines 11-23 "
                "(hunk header `@@ -33,8 +33,4 @@` at line 11)"
            )
        )
        repo_root = Path(__file__).resolve().parent.parent
        errors, _ = evaluate_review.evaluate_review_content(
            review, repo_root=repo_root, diff_scope=True
        )
        self.assertTrue(
            any("Cited diff artifact does not exist on disk" in e for e in errors),
            f"Expected missing patch file rejection, got: {errors}",
        )

    def test_diff_scoped_patch_path_must_be_repo_relative(self) -> None:
        """Absolute and parent-traversal patch artifact paths must be rejected."""
        repo_root = Path(__file__).resolve().parent.parent
        for bad_path in [
            "C:/tmp/change.patch",
            "../outside/change.patch",
        ]:
            with self.subTest(patch_path=bad_path):
                review = self._diff_scoped_review(
                    HUNK_LOCATION=(
                        f"`{bad_path}` lines 11-23 (hunk header `@@ -33,8 +33,4 @@` at line 11)"
                    )
                )
                errors, _ = evaluate_review.evaluate_review_content(
                    review, repo_root=repo_root, diff_scope=True
                )
                self.assertTrue(
                    any(
                        ("absolute or drive-qualified path" in e)
                        or ("parent directory traversal" in e)
                        for e in errors
                    ),
                    f"Expected repo-relative patch path enforcement, got: {errors}",
                )

    def test_diff_scoped_patch_symlink_escape_rejected(self) -> None:
        """A patch symlink pointing outside the repo root must fail before being read."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir) / "repo"
            fixture_dir = temp_root / "evals" / "fixtures" / "tenant-diff-scoped"
            fixture_dir.mkdir(parents=True)
            (fixture_dir / "route.py").write_text(
                "\n".join(f"# Line {i}" for i in range(1, 73)) + "\n", encoding="utf-8"
            )
            (fixture_dir / "route_prior.py").write_text("# Prior state\n", encoding="utf-8")

            outside_dir = Path(tmp_dir) / "outside"
            outside_dir.mkdir()
            outside_patch = outside_dir / "change.patch"
            outside_patch.write_text(
                "--- a/route.py\n+++ b/route.py\n@@ -3,2 +3,2 @@\n x\n y\n",
                encoding="utf-8",
            )

            link_file = fixture_dir / "diff.patch"
            try:
                link_file.symlink_to(outside_patch)
            except OSError:
                self.skipTest("Symlink creation not supported on this environment/platform")

            review = self._diff_scoped_review(
                HUNK_LOCATION=(
                    "`evals/fixtures/tenant-diff-scoped/diff.patch` lines 3-4 "
                    "(hunk header `@@ -3,2 +3,2 @@` at line 3)"
                )
            )
            errors, metadata = evaluate_review.evaluate_review_content(
                review, repo_root=temp_root, diff_scope=True
            )
            self.assertTrue(
                any("Cited diff artifact path escapes repository root" in e for e in errors),
                f"Expected patch symlink escape rejection, got: {errors}",
            )
            # Path confinement rejects the artifact, so the out-of-repo patch is never
            # read to verify the hunk header and line citations would otherwise pass.
            self.assertEqual(metadata["diff_hunk_citations_validated"], 0)
            self.assertFalse(any("does not exist on disk" in e for e in errors))

    def test_diff_scoped_fields_inside_code_fence_do_not_satisfy_contract(self) -> None:
        """A fenced example showing the fields must not satisfy the real contract."""
        review = self._diff_scoped_review()
        review = review.replace(
            DIFF_SCOPED_DEFAULT_CLASSIFICATION_LINE,
            "```text\n- **Classification**: `INTRODUCED BY DIFF`\n```",
        )
        errors, _ = evaluate_review.evaluate_review_content(review, diff_scope=True)
        self.assertTrue(
            any("requires a '**Classification**' field" in e for e in errors),
            f"Expected fenced example to be ignored, got: {errors}",
        )

    def test_diff_scoped_disabled_leaves_plain_reviews_unaffected(self) -> None:
        """Without --diff-scoped, a whole-file review needs no diff fields (no regression)."""
        repo_root = Path(__file__).resolve().parent.parent
        plain = (
            repo_root / "evals" / "samples" / "sample-tenant-unscoped-review.md"
        ).read_text(encoding="utf-8")
        errors, metadata = evaluate_review.evaluate_review_content(
            plain,
            repo_root=repo_root,
            fixture_name="tenant-unscoped",
            diff_scope=False,
        )
        self.assertEqual(errors, [])
        self.assertFalse(metadata["diff_scope_enabled"])
        self.assertEqual(metadata["diff_scope_findings_checked"], 0)
        self.assertEqual(metadata["diff_hunk_citations_validated"], 0)

    def test_diff_scoped_never_scores_classification_correctness(self) -> None:
        """A structurally valid diff-scoped report with a wrong-but-labelled claim still passes.

        Whether the label is semantically correct for the diff is out of scope for the
        structural check and remains human-reviewed against the answer key.
        """
        review = self._diff_scoped_review(
            CLASSIFICATION="`PRE-EXISTING` — flaw predates this diff (unverifiable by structure)."
        )
        repo_root = Path(__file__).resolve().parent.parent
        # The default hunk location cites a patch artifact, which requires an explicit
        # repo_root for on-disk verification (root confinement in Fix A).
        errors, metadata = evaluate_review.evaluate_review_content(
            review, repo_root=repo_root, diff_scope=True
        )
        self.assertEqual(errors, [], f"Structural check must not judge label correctness: {errors}")
        self.assertEqual(metadata["diff_scope_findings_checked"], 1)

    def test_cli_diff_scoped_flag_reports_counts_and_exit_code(self) -> None:
        """CLI --diff-scoped prints contract counts and returns 1 when the contract is violated."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            src_dir = temp_root / "src"
            src_dir.mkdir(parents=True)
            route_file = src_dir / "route.py"
            route_file.write_text("\n".join(f"# Line {i}" for i in range(1, 31)) + "\n", encoding="utf-8")
            patch_file = temp_root / "change.patch"
            patch_file.write_text("--- a/route.py\n+++ b/route.py\n@@ -3,2 +3,2 @@\n x\n y\n", encoding="utf-8")

            valid = self._diff_scoped_review(
                SOURCE_COORDS=(
                    "- Route / Ingress: `src/route.py:10`\n"
                    "  - Flawed Logic: `src/route.py:15`\n"
                    "  - Execution Sink: `src/route.py:25`"
                ),
                CHAIN="1. Entry: at `src/route.py:10`.\n  2. Processing: at `src/route.py:15`.\n  3. Sink: at `src/route.py:25`.",
                HUNK_LOCATION="`change.patch` lines 3-4 (hunk header `@@ -3,2 +3,2 @@` at line 3)",
            )
            valid_path = temp_root / "valid-diff-scoped.md"
            valid_path.write_text(valid, encoding="utf-8")

            stdout_buf = io.StringIO()
            orig_stdout = sys.stdout
            try:
                sys.stdout = stdout_buf
                exit_code = evaluate_review.main(
                    [str(valid_path), "--repo-root", str(temp_root), "--diff-scoped"]
                )
            finally:
                sys.stdout = orig_stdout
            self.assertEqual(exit_code, 0)
            output = stdout_buf.getvalue()
            self.assertIn("Diff-Scoped Findings Checked: 1", output)
            # 'lines 3-4' and 'at line 3' are physical patch-file citations and the
            # cited hunk header is verified to appear in the patch: 2 + 1 verified.
            self.assertIn("Diff Hunk Citations Verified on Disk: 3", output)

            # Missing hunk location must fail with exit code 1
            invalid = self._diff_scoped_review(
                SOURCE_COORDS=(
                    "- Route / Ingress: `src/route.py:10`\n"
                    "  - Flawed Logic: `src/route.py:15`\n"
                    "  - Execution Sink: `src/route.py:25`"
                ),
                CHAIN="1. Entry: at `src/route.py:10`.\n  2. Processing: at `src/route.py:15`.\n  3. Sink: at `src/route.py:25`.",
                HUNK_LOCATION="Changed the repository method body.",
            )
            invalid_path = temp_root / "invalid-diff-scoped.md"
            invalid_path.write_text(invalid, encoding="utf-8")

            stderr_buf = io.StringIO()
            orig_stderr = sys.stderr
            try:
                sys.stderr = stderr_buf
                exit_code = evaluate_review.main(
                    [str(invalid_path), "--repo-root", str(temp_root), "--diff-scoped"]
                )
            finally:
                sys.stderr = orig_stderr
            self.assertEqual(exit_code, 1)
            self.assertIn("no usable diff evidence", stderr_buf.getvalue())

    def test_cli_main_failure_nonexistent_file(self) -> None:
        """CLI main() must return 1 when review file does not exist."""
        stderr_buf = io.StringIO()
        orig_stderr = sys.stderr
        try:
            sys.stderr = stderr_buf
            exit_code = evaluate_review.main(["nonexistent-review-file.md"])
        finally:
            sys.stderr = orig_stderr

        self.assertEqual(exit_code, 1)
        self.assertIn("Review file not found", stderr_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
