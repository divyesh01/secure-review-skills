#!/usr/bin/env python3
"""
Unit tests for scripts/batch_validate.py.

Validates:
- Batch validation of all sample reviews
- Batch validation of fixtures
- Batch validation of skills
- CLI entrypoint success and failure modes
- JSON output formatting
- Selective validation flags (--samples-only, --fixtures-only, --skills-only)
- Optional diff-scoped contract mode (--diff-scoped) scoped to diff-scoped fixtures only
"""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import batch_validate  # noqa: E402


# Sample whose expected report is diff-scoped (prior-state vs current-state comparison).
DIFF_SCOPED_SAMPLE_NAME = "sample-diff-scoped-review.md"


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


class TestBatchValidate(unittest.TestCase):
    """Test suite for the batch validator."""

    def setUp(self) -> None:
        """Create a temporary repository structure for testing."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo_root = Path(self.temp_dir.name)

        # Create evals/samples directory with sample reviews
        self.samples_dir = self.repo_root / "evals" / "samples"
        self.samples_dir.mkdir(parents=True)

        # Create evals/fixtures directory structure
        self.fixtures_dir = self.repo_root / "evals" / "fixtures"
        self.fixtures_dir.mkdir(parents=True)

        # Create skills directory structure
        self.skills_dir = self.repo_root / "skills"
        self.skills_dir.mkdir(parents=True)

        # Create minimal valid skills
        for skill_name in batch_validate.validate_skills.DEFAULT_EXPECTED_SKILLS:
            skill_dir = self.skills_dir / skill_name
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                f"---\nname: {skill_name}\ndescription: Test skill.\n---\n\n# {skill_name}\n",
                encoding="utf-8",
            )

        # Create expected-results.md for fixtures
        (self.fixtures_dir / "expected-results.md").write_text(
            "\n".join(f"## Case: {name}\n" for name in batch_validate.FIXTURE_NAMES),
            encoding="utf-8",
        )

        # Create fixture directories with README.md and route.py (with enough lines for coordinate validation)
        for fixture_name in batch_validate.FIXTURE_NAMES:
            fixture_dir = self.fixtures_dir / fixture_name
            fixture_dir.mkdir(parents=True)
            (fixture_dir / "README.md").write_text(f"# {fixture_name}\n", encoding="utf-8")
            # Create route.py with 30 lines to satisfy coordinate validation
            route_content = "\n".join(f"# Line {i}" for i in range(1, 31)) + "\n"
            (fixture_dir / "route.py").write_text(route_content, encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _create_sample_reviews(self) -> None:
        """Create all 9 sample review files."""
        for sample_name, fixture_name in batch_validate.SAMPLE_REVIEWS:
            review_path = self.samples_dir / sample_name
            # Customize the template for each fixture
            content = VALID_REVIEW_TEMPLATE.replace(
                "src/route.py:10", f"evals/fixtures/{fixture_name}/route.py:10"
            ).replace(
                "src/route.py:15", f"evals/fixtures/{fixture_name}/route.py:15"
            ).replace(
                "src/route.py:25", f"evals/fixtures/{fixture_name}/route.py:25"
            ).replace(
                "src/route.py:12", f"evals/fixtures/{fixture_name}/route.py:12"
            )
            review_path.write_text(content, encoding="utf-8")

    def test_validate_all_samples_passes(self) -> None:
        """All valid sample reviews should pass validation."""
        self._create_sample_reviews()

        results = batch_validate.validate_all_samples(self.repo_root)

        self.assertEqual(len(results), 9)
        for result in results:
            self.assertTrue(result["passed"], f"Sample {result.get('sample')} failed: {result['errors']}")
            self.assertEqual(result["metadata"]["confirmed_findings_count"], 1)
            self.assertEqual(result["metadata"]["unverified_concerns_count"], 1)

    def test_validate_all_samples_missing_file_fails(self) -> None:
        """Missing sample review file should be reported as failure."""
        # Don't create sample reviews - they'll be missing
        results = batch_validate.validate_all_samples(self.repo_root)

        self.assertEqual(len(results), 9)
        for result in results:
            self.assertFalse(result["passed"])
            self.assertTrue(any("not found" in e for e in result["errors"]))

    def test_validate_all_fixtures_passes(self) -> None:
        """Valid fixtures should pass validation."""
        results = batch_validate.validate_all_fixtures(self.repo_root)

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["passed"])
        self.assertEqual(results[0]["component"], "fixtures")
        self.assertEqual(results[0]["metadata"]["fixture_count"], 9)

    def test_validate_all_fixtures_missing_readme_fails(self) -> None:
        """Fixture missing README.md should fail."""
        # Remove one README
        (self.fixtures_dir / "tenant-unscoped" / "README.md").unlink()

        results = batch_validate.validate_all_fixtures(self.repo_root)

        self.assertFalse(results[0]["passed"])
        self.assertTrue(any("Missing required README.md" in e for e in results[0]["errors"]))

    def test_validate_all_fixtures_missing_route_fails(self) -> None:
        """Fixture missing route.py should fail."""
        (self.fixtures_dir / "tenant-unscoped" / "route.py").unlink()

        results = batch_validate.validate_all_fixtures(self.repo_root)

        self.assertFalse(results[0]["passed"])
        self.assertTrue(any("Missing required route.py" in e for e in results[0]["errors"]))

    def test_validate_all_fixtures_undocumented_fails(self) -> None:
        """Fixture not in expected-results.md should fail."""
        (self.fixtures_dir / "expected-results.md").write_text("## Other only\n", encoding="utf-8")

        results = batch_validate.validate_all_fixtures(self.repo_root)

        self.assertFalse(results[0]["passed"])
        self.assertTrue(any("not documented in evals/fixtures/expected-results.md" in e for e in results[0]["errors"]))

    def test_validate_all_skills_passes(self) -> None:
        """Valid skills should pass validation."""
        results = batch_validate.validate_all_skills(self.repo_root)

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["passed"])
        self.assertEqual(results[0]["component"], "skills")
        self.assertEqual(results[0]["metadata"]["skill_count"], 4)

    def test_validate_all_skills_missing_skill_fails(self) -> None:
        """Missing skill should fail validation."""
        # Remove one skill
        skill_dir = self.skills_dir / "api-threat-model"
        for item in skill_dir.iterdir():
            item.unlink()
        skill_dir.rmdir()

        results = batch_validate.validate_all_skills(self.repo_root)

        self.assertFalse(results[0]["passed"])
        self.assertTrue(any("Expected skill folder does not exist" in e for e in results[0]["errors"]))

    # --- CLI Entrypoint Tests ---

    def test_cli_main_all_pass(self) -> None:
        """CLI should return 0 when all validations pass."""
        self._create_sample_reviews()

        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root)])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("BATCH VALIDATION SUMMARY", output)
        self.assertIn("OVERALL: 11/11 validation targets passed", output)  # 9 samples + 1 fixtures + 1 skills

    def test_cli_main_samples_only(self) -> None:
        """CLI with --samples-only should only validate samples."""
        self._create_sample_reviews()

        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root), "--samples-only"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("SAMPLE REVIEWS (9/9 passed)", output)
        self.assertNotIn("FIXTURES", output)
        self.assertNotIn("SKILLS", output)

    def test_cli_main_fixtures_only(self) -> None:
        """CLI with --fixtures-only should only validate fixtures."""
        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root), "--fixtures-only"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("FIXTURES", output)
        self.assertNotIn("SAMPLE REVIEWS", output)
        self.assertNotIn("SKILLS", output)

    def test_cli_main_skills_only(self) -> None:
        """CLI with --skills-only should only validate skills."""
        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root), "--skills-only"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("SKILLS", output)
        self.assertNotIn("SAMPLE REVIEWS", output)
        self.assertNotIn("FIXTURES", output)

    def test_cli_main_samples_and_fixtures_only(self) -> None:
        """CLI with --samples-only --fixtures-only should validate samples and fixtures, skip skills."""
        self._create_sample_reviews()

        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root), "--samples-only", "--fixtures-only"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("SAMPLE REVIEWS (9/9 passed)", output)
        self.assertIn("FIXTURES", output)
        self.assertNotIn("SKILLS", output)
        # Overall should be 10 targets (9 samples + 1 fixtures), not 11
        self.assertIn("OVERALL: 10/10 validation targets passed", output)

    def test_cli_main_json_output(self) -> None:
        """CLI with --json should output valid JSON."""
        self._create_sample_reviews()

        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root), "--json"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        data = json.loads(output)

        self.assertIn("summary", data)
        self.assertIn("results", data)
        self.assertEqual(data["summary"]["total"], 11)
        self.assertEqual(data["summary"]["passed"], 11)
        self.assertEqual(data["summary"]["failed"], 0)

    def test_cli_main_failure(self) -> None:
        """CLI should return 1 when any validation fails."""
        # Don't create sample reviews - they'll fail
        stderr_buffer = io.StringIO()
        orig_stderr = sys.stderr
        try:
            sys.stderr = stderr_buffer
            exit_code = batch_validate.main(["--repo-root", str(self.repo_root)])
        finally:
            sys.stderr = orig_stderr

        self.assertEqual(exit_code, 1)

    def test_validate_single_review_invalid_json(self) -> None:
        """Test validation of a review with invalid content."""
        review_path = self.samples_dir / "invalid.md"
        review_path.write_text("not a valid review", encoding="utf-8")

        result = batch_validate.validate_single_review(review_path, self.repo_root)

        self.assertFalse(result["passed"])
        self.assertTrue(len(result["errors"]) > 0)

    # --- Regression Tests for Targeted Issues ---

    def test_summary_table_shows_sample_specific_totals(self) -> None:
        """Regression test: SAMPLE REVIEWS line must show sample-specific passed/total (9/9), not global."""
        self._create_sample_reviews()

        results = batch_validate.validate_all_samples(self.repo_root)
        results.extend(batch_validate.validate_all_fixtures(self.repo_root))
        results.extend(batch_validate.validate_all_skills(self.repo_root))

        # Capture stdout from print_summary_table
        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            batch_validate.print_summary_table(results)
        finally:
            sys.stdout = orig_stdout

        output = stdout_buffer.getvalue()
        # Should show "SAMPLE REVIEWS (9/9 passed)" not "SAMPLE REVIEWS (11/11 passed)"
        self.assertIn("SAMPLE REVIEWS (9/9 passed)", output)
        self.assertNotIn("SAMPLE REVIEWS (11/11 passed)", output)
        self.assertIn("OVERALL: 11/11 validation targets passed", output)

    def test_json_output_file_fields_are_repo_relative(self) -> None:
        """Regression test: JSON 'file' fields must be repo-relative paths, not absolute."""
        self._create_sample_reviews()

        results = batch_validate.validate_all_samples(self.repo_root)

        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            batch_validate.print_json_output(results)
        finally:
            sys.stdout = orig_stdout

        output = stdout_buffer.getvalue()
        data = json.loads(output)

        for result in data["results"]:
            file_path = result["file"]
            # Should not be absolute (no drive letter, no leading slash, no leading backslash)
            self.assertFalse(file_path.startswith("/"), f"File path should not be absolute: {file_path}")
            self.assertFalse(file_path.startswith("\\"), f"File path should not be absolute: {file_path}")
            self.assertFalse(re.match(r"^[a-zA-Z]:", file_path), f"File path should not be drive-qualified: {file_path}")
            # Should be repo-relative (start with evals/samples/)
            self.assertTrue(file_path.startswith("evals/samples/"), f"File path should be repo-relative: {file_path}")

    def test_missing_sample_paths_are_repo_relative(self) -> None:
        """Regression test: Missing sample file paths in results must be repo-relative."""
        # Don't create sample reviews - they'll be missing
        results = batch_validate.validate_all_samples(self.repo_root)

        for result in results:
            file_path = result["file"]
            self.assertFalse(file_path.startswith("/"), f"Missing file path should not be absolute: {file_path}")
            self.assertFalse(file_path.startswith("\\"), f"Missing file path should not be absolute: {file_path}")
            self.assertFalse(re.match(r"^[a-zA-Z]:", file_path), f"Missing file path should not be drive-qualified: {file_path}")
            self.assertTrue(file_path.startswith("evals/samples/"), f"Missing file path should be repo-relative: {file_path}")

    # --- Tests for _repo_relative_path outside repository handling ---

    def test_repo_relative_path_outside_repository(self) -> None:
        """Paths resolving outside repo_root should return safe placeholder <outside-repo>."""
        with tempfile.TemporaryDirectory() as outside_dir:
            outside_file = Path(outside_dir) / "outside_file.txt"
            outside_file.write_text("test", encoding="utf-8")

            result = batch_validate._repo_relative_path(outside_file, self.repo_root)

            self.assertEqual(result, "<outside-repo>")
            self.assertNotIn(str(outside_dir), result)
            self.assertNotIn(outside_file.resolve().anchor, result)
            self.assertNotIn("outside_file.txt", result)

    def test_repo_relative_path_outside_repository_nested(self) -> None:
        """Nested paths outside repo_root should return safe placeholder <outside-repo>."""
        with tempfile.TemporaryDirectory() as outside_dir:
            nested_file = Path(outside_dir) / "subdir" / "nested_file.py"
            nested_file.parent.mkdir(parents=True)
            nested_file.write_text("test", encoding="utf-8")

            result = batch_validate._repo_relative_path(nested_file, self.repo_root)

            self.assertEqual(result, "<outside-repo>")
            self.assertNotIn("subdir", result)
            self.assertNotIn(str(outside_dir), result)
            self.assertNotIn("nested_file.py", result)

    def test_repo_relative_path_inside_repository_works(self) -> None:
        """Paths inside repo_root should return normal repo-relative paths."""
        inside_file = self.repo_root / "evals" / "samples" / "test.md"
        inside_file.parent.mkdir(parents=True, exist_ok=True)
        inside_file.write_text("test", encoding="utf-8")

        result = batch_validate._repo_relative_path(inside_file, self.repo_root)

        self.assertEqual(result, "evals/samples/test.md")
        self.assertFalse(result.startswith("<outside-repo>"))

    def test_repo_relative_path_outside_repo_placeholder_no_parent_dirs(self) -> None:
        """Outside-repo placeholder must not include any parent directory components or basename."""
        with tempfile.TemporaryDirectory() as outside_dir:
            outside_file = Path(outside_dir) / "secret" / "path" / "credentials.json"
            outside_file.parent.mkdir(parents=True, exist_ok=True)
            outside_file.write_text("test", encoding="utf-8")

            result = batch_validate._repo_relative_path(outside_file, self.repo_root)

            self.assertEqual(result, "<outside-repo>")
            self.assertNotIn("secret", result)
            self.assertNotIn("path", result)
            self.assertNotIn(str(outside_dir), result)
            self.assertNotIn("credentials.json", result)


# --- Diff-Scoped Contract Mode (--diff-scoped) ---

    def test_diff_scoped_flag_applies_only_to_diff_scoped_fixtures(self) -> None:
        """--diff-scoped must enforce the contract only for diff-scoped fixture samples."""
        self._create_sample_reviews()

        # Baseline: the synthetic whole-file review passes as-is.
        results = batch_validate.validate_all_samples(self.repo_root, diff_scoped=False)
        self.assertTrue(all(r["passed"] for r in results))

        # With the flag: only the diff-scoped sample gains the contract check.
        results = batch_validate.validate_all_samples(self.repo_root, diff_scoped=True)
        enabled = {
            r["sample"]: r["metadata"]["diff_scope_enabled"]
            for r in results
        }
        self.assertTrue(enabled[DIFF_SCOPED_SAMPLE_NAME])
        for sample_name in enabled:
            if sample_name != DIFF_SCOPED_SAMPLE_NAME:
                self.assertFalse(
                    enabled[sample_name],
                    f"Diff-scoped contract applied to non-diff sample {sample_name}",
                )

    def test_diff_scoped_sample_without_contract_fields_fails(self) -> None:
        """A diff-scoped sample lacking the contract fields must fail batch validation."""
        self._create_sample_reviews()
        sample_path = self.samples_dir / DIFF_SCOPED_SAMPLE_NAME
        content = sample_path.read_text(encoding="utf-8")
        content = content.replace(
            "- **Safe Remediation Idea**: Add tenant constraint to database query.",
            "- **Safe Remediation Idea**: Add tenant constraint to database query.\n",
        )
        # Strip the diff-scoped fields entirely (none exist in the synthetic template).
        sample_path.write_text(content, encoding="utf-8")

        results = batch_validate.validate_all_samples(self.repo_root, diff_scoped=True)
        failing = [r for r in results if r["sample"] == DIFF_SCOPED_SAMPLE_NAME]
        self.assertEqual(len(failing), 1)
        self.assertFalse(failing[0]["passed"])
        self.assertTrue(
            any("requires a '**Classification**' field" in e for e in failing[0]["errors"]),
            f"Unexpected errors: {failing[0]['errors']}",
        )

    def test_cli_diff_scoped_flag_exit_code_and_summary(self) -> None:
        """CLI --diff-scoped fails on a contract-free diff sample and passes with contract fields."""
        self._create_sample_reviews()

        # Synthetic template has no diff-scoped fields -> batch must exit 1.
        stderr_buf = io.StringIO()
        orig_stderr = sys.stderr
        try:
            sys.stderr = stderr_buf
            exit_code = batch_validate.main(
                ["--repo-root", str(self.repo_root), "--samples-only", "--diff-scoped"]
            )
        finally:
            sys.stderr = orig_stderr
        self.assertEqual(exit_code, 1)

        # A contract-complete diff-scoped sample makes the same command pass.
        repo_root = Path(__file__).resolve().parent.parent
        real_diff_sample = repo_root / "evals" / "samples" / DIFF_SCOPED_SAMPLE_NAME
        real_diff_fixture = repo_root / "evals" / "fixtures" / "tenant-diff-scoped"
        (self.samples_dir / DIFF_SCOPED_SAMPLE_NAME).write_text(
            real_diff_sample.read_text(encoding="utf-8"), encoding="utf-8"
        )
        # Copy the real fixture so repo-relative coordinates resolve inside the temp repo.
        dest_fixture = self.fixtures_dir / "tenant-diff-scoped"
        dest_fixture.mkdir(parents=True, exist_ok=True)
        for name in ("route.py", "route_prior.py", "diff.patch", "README.md"):
            (dest_fixture / name).write_bytes((real_diff_fixture / name).read_bytes())

        stdout_buf = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buf
            exit_code = batch_validate.main(
                ["--repo-root", str(self.repo_root), "--samples-only", "--diff-scoped"]
            )
        finally:
            sys.stdout = orig_stdout
        self.assertEqual(exit_code, 0)
        output = stdout_buf.getvalue()
        self.assertIn("SAMPLE REVIEWS (9/9 passed)", output)
        self.assertIn("tenant-diff-scoped", output)
        self.assertIn("[PASS]", output)


if __name__ == "__main__":
    unittest.main()