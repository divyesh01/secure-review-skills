#!/usr/bin/env python3
"""
Review Evaluator for Secure Review Skills.

Validates markdown security review reports produced according to
evidence-based-findings guidelines using only the Python standard library.

Checks:
- Structural integrity (Required sections: Confirmed Findings, Unverified Concerns, Out-of-Scope Areas)
- Duplicate section detection (fails closed when sections are repeated; preserves content for validation)
- Canonical confirmed-finding syntax (### [FINDING-XX] Title at column 0)
- Fails closed on malformed or unsupported finding-like headings outside fenced code
- Requires explicit canonical *(None)* when no confirmed findings exist; rejects empty sections
- Grounded coordinates syntax (1-based file:line coordinates parsed strictly from Source Coordinates field)
- Repository-relative coordinates enforcement (rejects absolute, drive-qualified, or parent-traversal '..' paths)
- Path confinement (rejects coordinate paths escaping the declared repository root)
- Physical newline line bounds validation against disk (counting actual \n / \r\n across UTF-8 and UTF-16)
- Safe handling of circular symlinks and malformed filesystem constructs
- Required finding attributes (Source Coordinates, Traced Evidence Chain, Impact Rationale, Safe Remediation Idea)
- Epistemic discipline (consistent use of UNKNOWN / UNVERIFIED for unverified concerns; allows *(None)*)
- Optional fixture context (--fixture): records fixture context with status 'manual_review_required'
  and notice to evaluate semantic correctness using evals/rubric.md. Does NOT score semantic correctness
  with regex.
- Optional diff-scoped mode (--diff-scoped): enforces the diff-scoped authorization review contract
  (per-finding Classification and Diff Hunk Location fields). A cited patch artifact requires an
  explicit --repo-root (paths are never resolved against the process working directory) and is then
   read on disk to confirm every cited hunk header begins an actual patch line at column 0 (a
   token embedded in an added or removed source line is not a hunk header), with physical line
   citations bounds-checked against it. Structural/epistemic only; never validates that a
  classification is semantically correct for a given diff.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Coordinate pattern: optional drive prefix, then a path that may contain spaces or
# parentheses (so absolute paths are captured whole instead of being truncated into
# a misleading relative fragment), followed by :line or #Lline and an optional range.
COORDINATE_PATTERN = re.compile(
    r"(?P<file>(?:[a-zA-Z]:)?[^`\n\r:<>|]+?\.(?:py|ts|js|go|java|cs|rb|php|rs|c|cpp|h|json|ya?ml|md|graphql|gql|graphqls|proto))"
    r"\s*(?::|#L)\s*"
    r"(?P<start>[^\s`,;)\-\]]+)"
    r"(?:\s*-\s*(?:L)?(?P<end>[^\s`,;)\-\]]*))?"
    r"(?P<extra>[^\s`,;)]+)?",
    re.IGNORECASE,
)

KNOWN_FIXTURES: tuple[str, ...] = (
    "tenant-unscoped",
    "tenant-scoped",
    "external-policy",
    "role-bypass",
    "graphql-nested-resolver",
    "orm-parent-scoped",
    "bopla-mass-assignment",
    "grpc-oauth-scope",
    "tenant-diff-scoped",
)

# Diff-scoped review contract (see skills/authorization-review/SKILL.md, "Diff-Scoped Authorization Review").
# Every confirmed finding in a diff-scoped report must carry one of these classifications and a
# separate diff-hunk location. Classification correctness is semantic and stays human-reviewed.
DIFF_SCOPE_CLASSIFICATIONS: tuple[str, ...] = (
    "INTRODUCED BY DIFF",
    "PRE-EXISTING",
    "UNCHANGED",
    "UNKNOWN",
)

# Fixtures whose expected review is diff-scoped (prior-state vs current-state comparison).
# The contract check applies only to diff-scoped reports, never to whole-file reviews.
DIFF_SCOPED_FIXTURES: tuple[str, ...] = ("tenant-diff-scoped",)

# Unified-diff hunk header, e.g. '@@ -33,8 +33,4 @@' or '@@ -9 +9 @@'.
DIFF_HUNK_HEADER_PATTERN: re.Pattern[str] = re.compile(
    r"@@\s*-\d+(?:,\d+)?\s*\+\d+(?:,\d+)?\s*@@"
)

# Physical line citation inside a diff-hunk location field, e.g. 'lines 11-23' or 'at line 24'.
DIFF_HUNK_LINE_PATTERN: re.Pattern[str] = re.compile(
    r"\blines?\s*(?P<start>\d+)(?:\s*-\s*(?P<end>\d+))?",
    re.IGNORECASE,
)

# Diff/patch artifacts whose physical lines can be bounds-checked on disk.
DIFF_ARTIFACT_SUFFIXES: tuple[str, ...] = (".patch", ".diff")

# Repository-relative path token inside a diff-hunk location field, e.g.
# 'evals/fixtures/tenant-diff-scoped/diff.patch'.
DIFF_ARTIFACT_PATH_PATTERN: re.Pattern[str] = re.compile(
    r"(?P<path>[^\s`*()\[\]<>]+\.[A-Za-z0-9]+)"
)


def is_subpath(child: Path, parent: Path) -> bool:
    """Check if child path is strictly inside parent directory (not escaping and not parent itself)."""
    try:
        return child.is_relative_to(parent) and child != parent
    except AttributeError:
        try:
            rel = child.relative_to(parent)
            return str(rel) != "." and not str(rel).startswith("..")
        except ValueError:
            return False


def is_absolute_or_drive_path(file_path: str) -> bool:
    """Check if path string is absolute, drive-qualified (e.g. C:, D:), UNC (\\\\), or root-relative (/ or \\)."""
    p = file_path.strip().replace("\\", "/")
    if p.startswith("/"):
        return True
    if re.match(r"^[a-zA-Z]:", file_path.strip()):
        return True
    if file_path.strip().startswith("\\\\") or file_path.strip().startswith("//"):
        return True
    try:
        if Path(file_path).is_absolute():
            return True
    except Exception:
        pass
    return False


def detect_utf16_encoding(raw_bytes: bytes) -> Optional[str]:
    """
    Detect UTF-16 byte order for BOM-less content by inspecting null-byte positions.

    In ASCII-heavy UTF-16LE text the null bytes occupy odd offsets; in UTF-16BE
    they occupy even offsets. Returns 'utf-16-le', 'utf-16-be', or None when the
    content is not clearly UTF-16.
    """
    if len(raw_bytes) < 2 or len(raw_bytes) % 2 != 0:
        return None

    even_nulls = raw_bytes[0::2].count(0)
    odd_nulls = raw_bytes[1::2].count(0)
    pair_count = len(raw_bytes) // 2
    even_ratio = even_nulls / pair_count
    odd_ratio = odd_nulls / pair_count

    # Require a meaningful share of one parity to be null so a stray NUL byte in
    # otherwise valid UTF-8 is not misclassified as UTF-16.
    if even_ratio >= 0.3 and even_ratio > odd_ratio * 2:
        return "utf-16-be"
    if odd_ratio >= 0.3 and odd_ratio > even_ratio * 2:
        return "utf-16-le"
    return None


def count_physical_lines(target_file: Path) -> int:
    """
    Count physical newline-delimited lines (\\n or \\r\\n).
    Supports UTF-8, UTF-16LE, and UTF-16BE encodings (with or without BOM).
    Does not treat form-feeds (\\f), vertical tabs (\\v), or Unicode line separators (\\u2028, \\u2029)
    as line breaks.
    Raises ValueError on unsupported or malformed encodings.
    """
    raw_bytes = target_file.read_bytes()
    if not raw_bytes:
        return 0

    # 1. Detect UTF-16 from BOM
    if raw_bytes.startswith(b"\xff\xfe"):
        text = raw_bytes[2:].decode("utf-16-le")
    elif raw_bytes.startswith(b"\xfe\xff"):
        text = raw_bytes[2:].decode("utf-16-be")
    elif raw_bytes.startswith(b"\xef\xbb\xbf"):
        text = raw_bytes[3:].decode("utf-8")
    else:
        # Check if null bytes indicate UTF-16 without BOM (e.g. ASCII in UTF-16LE/BE)
        if b"\x00" in raw_bytes:
            detected_encoding = detect_utf16_encoding(raw_bytes)
            if detected_encoding is not None:
                try:
                    text = raw_bytes.decode(detected_encoding)
                except UnicodeDecodeError as exc:
                    raise ValueError(f"Unsupported file encoding in '{target_file.name}': {exc}") from exc
            else:
                try:
                    text = raw_bytes.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise ValueError(f"Unsupported file encoding in '{target_file.name}': {exc}") from exc
        else:
            try:
                text = raw_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError(f"Unsupported file encoding in '{target_file.name}': {exc}") from exc

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return len(lines)


def read_patch_text(target_file: Path) -> str:
    """
    Read a patch artifact as text using the same encoding detection as
    count_physical_lines (UTF-8, UTF-16LE, UTF-16BE, with or without BOM).

    Decoding is lenient (replacement characters cannot match a hunk header), so
    the result is used only to confirm that a cited unified-diff hunk header
    actually appears in the patch. Raises OSError/RuntimeError when the file
    cannot be read.
    """
    raw_bytes = target_file.read_bytes()
    if raw_bytes.startswith(b"\xff\xfe"):
        return raw_bytes[2:].decode("utf-16-le", errors="replace")
    if raw_bytes.startswith(b"\xfe\xff"):
        return raw_bytes[2:].decode("utf-16-be", errors="replace")
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        return raw_bytes[3:].decode("utf-8", errors="replace")
    if b"\x00" in raw_bytes:
        detected_encoding = detect_utf16_encoding(raw_bytes)
        if detected_encoding is not None:
            return raw_bytes.decode(detected_encoding, errors="replace")
    return raw_bytes.decode("utf-8", errors="replace")


def hunk_header_begins_patch_line(patch_text: str, header: str) -> bool:
    """
    Check whether a cited hunk header begins an actual patch line at column 0.

    Substring matching ('header in patch_text') is insufficient: an added or
    removed source line can embed the same syntactically valid token without
    being a unified-diff hunk header (for example '+    # @@ -3,2 +3,2 @@').
    Any optional unified-diff section text after the closing '@@' is allowed,
    but the header must start the physical line.
    """
    normalized = patch_text.replace("\r\n", "\n").replace("\r", "\n")
    for line in normalized.split("\n"):
        if not line.startswith(header):
            continue
        if len(line) == len(header) or line[len(header)].isspace():
            return True
    return False


def is_canonical_none_declaration(text: str) -> bool:
    """
    Check for the documented canonical '*(None)*' declaration, optionally with an
    explanatory suffix (for example '*(None. ...)*').

    Horizontal-rule separators and the skill's template instruction line are
    ignored. Blank text, loose prose (a bare 'None', 'No vulnerabilities found'),
    and malformed markers are strictly rejected so only the documented explicit
    declaration can mean zero findings.
    """
    cleaned = text.strip()
    if not cleaned:
        return False

    kept: List[str] = []
    for line in cleaned.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Ignore markdown horizontal rules used as section separators.
        if re.fullmatch(r"([-*_])(?:\s*\1){2,}", stripped):
            continue
        # Ignore the template instruction line shipped in the skill template.
        if re.fullmatch(r"\(List only issues[^)]*\)", stripped, re.IGNORECASE):
            continue
        kept.append(stripped)

    body = "\n".join(kept).strip()
    if not body:
        return False

    # Only the documented canonical marker counts; explanation may follow 'None'
    # inside the same emphasis/parenthesis wrapper.
    return bool(
        re.fullmatch(r"\*\(\s*None\b.*?\)\*", body, re.IGNORECASE | re.DOTALL)
    )


def extract_source_coordinates_text(block: str) -> Optional[str]:
    """Extract text strictly under '- **Source Coordinates**' field."""
    m = re.search(
        r"-\s*\*\*Source Coordinates\*\*:?(?P<coords_body>.*?)(?=\n\s*-\s*\*\*|\Z)",
        block,
        re.DOTALL | re.IGNORECASE,
    )
    if m:
        return m.group("coords_body")
    return None


def count_field_labels_outside_fences(block: str, label_pattern: str) -> int:
    """Count occurrences of a field label outside fenced code blocks."""
    pattern = re.compile(label_pattern, re.IGNORECASE)
    count = 0
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in block.splitlines():
        fence_match = re.match(r"^\s{0,3}(?P<fence>`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group("fence")
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
            continue
        if in_fence:
            continue
        if pattern.search(line):
            count += 1

    return count


def extract_sections(content: str) -> Tuple[Dict[str, str], List[str]]:
    """
    Extract major markdown sections from review content, ignoring headings inside fenced code blocks.
    Detects and reports duplicate H2 section headings, while preserving and concatenating their content
    so earlier findings cannot be hidden.
    Returns (sections_dict, errors_list).
    """
    sections: Dict[str, str] = {}
    errors: List[str] = []
    seen_section_keys: List[str] = []

    current_section: Optional[str] = None
    current_lines: List[str] = []

    in_fenced_code = False
    fence_char = ""
    fence_len = 0

    for line in content.splitlines():
        fence_match = re.match(r"^\s{0,3}(?P<fence>`{3,}|~{3,})(?P<info>.*)$", line)
        if fence_match:
            f_marker = fence_match.group("fence")
            f_char = f_marker[0]
            f_len = len(f_marker)
            if not in_fenced_code:
                in_fenced_code = True
                fence_char = f_char
                fence_len = f_len
            else:
                if f_char == fence_char and f_len >= fence_len:
                    in_fenced_code = False
                    fence_char = ""
                    fence_len = 0

        if not in_fenced_code:
            match = re.match(r"^##\s+(?:[0-9]+\.\s+)?(?P<title>.+)$", line.strip())
            if match:
                if current_section is not None:
                    prev_body = "\n".join(current_lines).strip()
                    if current_section in sections:
                        sections[current_section] = sections[current_section] + "\n\n" + prev_body
                    else:
                        sections[current_section] = prev_body

                raw_title = match.group("title").strip()
                title_lower = raw_title.lower()
                if "confirmed" in title_lower and "finding" in title_lower:
                    canonical_key = "confirmed"
                elif "unverified" in title_lower or "unknown" in title_lower or "concern" in title_lower:
                    canonical_key = "unverified"
                elif "out" in title_lower and "scope" in title_lower:
                    canonical_key = "out_of_scope"
                else:
                    canonical_key = title_lower

                if canonical_key in seen_section_keys:
                    errors.append(
                        f"Duplicate section heading detected: '{line.strip()}'. Duplicate sections are prohibited."
                    )
                else:
                    seen_section_keys.append(canonical_key)

                current_section = canonical_key
                current_lines = []
                continue

        if current_section is not None:
            current_lines.append(line)

    if current_section is not None:
        last_body = "\n".join(current_lines).strip()
        if current_section in sections:
            sections[current_section] = sections[current_section] + "\n\n" + last_body
        else:
            sections[current_section] = last_body

    return sections, errors


def split_markdown_blocks(text: str, heading_pattern: str) -> List[str]:
    """Split text into blocks by a heading pattern outside of fenced code blocks."""
    blocks: List[List[str]] = []
    current_block: List[str] = []

    in_fenced_code = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        fence_match = re.match(r"^\s{0,3}(?P<fence>`{3,}|~{3,})(?P<info>.*)$", line)
        if fence_match:
            f_marker = fence_match.group("fence")
            f_char = f_marker[0]
            f_len = len(f_marker)
            if not in_fenced_code:
                in_fenced_code = True
                fence_char = f_char
                fence_len = f_len
            else:
                if f_char == fence_char and f_len >= fence_len:
                    in_fenced_code = False
                    fence_char = ""
                    fence_len = 0

        if not in_fenced_code and re.match(heading_pattern, line.strip()):
            if current_block:
                blocks.append(current_block)
            current_block = [line]
        else:
            current_block.append(line)

    if current_block:
        blocks.append(current_block)

    return ["\n".join(b).strip() for b in blocks if "\n".join(b).strip()]


def parse_findings(confirmed_text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Parse individual finding blocks from the confirmed findings section.
    Fails closed on nonempty malformed confirmed content and unsupported headings.
    Returns (findings_list, formatting_errors_list).
    """
    findings: List[Dict[str, Any]] = []
    formatting_errors: List[str] = []

    # 1. Scan line-by-line outside fenced code for noncanonical/unsupported headings or blockquotes
    in_fence = False
    fence_ch = ""
    fence_len = 0

    for line in confirmed_text.splitlines():
        fence_match = re.match(r"^\s{0,3}(?P<fence>`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group("fence")
            if not in_fence:
                in_fence = True
                fence_ch = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_ch and len(marker) >= fence_len:
                in_fence = False
            continue

        if in_fence:
            continue

        stripped = line.strip()
        if not stripped:
            continue

        # Check for blockquote headings e.g. '> ### [FINDING-02]' or '> ### Finding'
        if re.match(r"^\s*>\s*#{1,6}\s+", line) or re.match(r"^\s*>\s*\[?finding", line, re.IGNORECASE):
            formatting_errors.append(
                f"Section '## 1. Confirmed Findings' contains unsupported blockquote heading or malformed finding syntax: '{stripped}'"
            )
            continue

        # Check for markdown headings #{1,6}
        heading_m = re.match(r"^\s*(#{1,6})\s+(.*)$", line)
        if heading_m:
            # Canonical format is strictly column 0: "### [ID] Title"
            if not re.match(r"^###\s+\[[A-Za-z0-9_\-]+\]\s+\S+", line):
                formatting_errors.append(
                    f"Section '## 1. Confirmed Findings' contains unsupported or noncanonical heading: '{stripped}'. "
                    "Confirmed findings must use canonical '### [FINDING-XX] Title' format at column 0."
                )
                continue
        else:
            # Check if a non-heading line contains finding-like markers outside canonical headers
            if re.search(r"^\s*(?:[-*+]\s+)?(?:\*\*|__)?\[?finding[\s_-]*\d+\]?", line, re.IGNORECASE):
                formatting_errors.append(
                    f"Section '## 1. Confirmed Findings' contains malformed finding formatting: '{stripped}'"
                )

    # 2. Split into finding blocks by canonical header outside code fences
    blocks = split_markdown_blocks(confirmed_text, r"^###\s+\[")

    for block in blocks:
        block = block.strip()
        if not block.startswith("###"):
            continue

        header_line = block.splitlines()[0]
        title_match = re.search(r"###\s+\[([^\]]+)\]\s*(.*)", header_line)
        finding_id = title_match.group(1).strip() if title_match else "UNKNOWN"
        finding_title = title_match.group(2).strip() if title_match else header_line

        # Check for required fields
        coord_label_count = count_field_labels_outside_fences(
            block, r"-\s*\*\*Source Coordinates\*\*"
        )
        if coord_label_count > 1:
            formatting_errors.append(
                f"Finding [{finding_id}]: Duplicate '**Source Coordinates**' field detected "
                f"({coord_label_count} occurrences); each required field may appear only once."
            )

        has_coords = bool(re.search(r"-\s*\*\*Source Coordinates\*\*", block, re.IGNORECASE))
        has_chain = bool(re.search(r"-\s*\*\*Traced Evidence Chain\*\*", block, re.IGNORECASE))
        has_impact = bool(re.search(r"-\s*\*\*Impact Rationale\*\*", block, re.IGNORECASE))
        has_remediation = bool(re.search(r"-\s*\*\*Safe Remediation(?:\s+Idea)?\*\*", block, re.IGNORECASE))

        # Extract coordinates strictly from Source Coordinates field
        source_coords_body = extract_source_coordinates_text(block)
        coords: List[Tuple[str, int, Optional[int]]] = []
        parsing_coord_errors: List[str] = []

        if source_coords_body:
            for match in COORDINATE_PATTERN.finditer(source_coords_body):
                file_name = match.group("file").strip()
                start_str = match.group("start")
                end_str = match.group("end")
                extra = match.group("extra")

                if extra:
                    parsing_coord_errors.append(
                        f"Finding [{finding_id}]: Malformed coordinate range suffix in '{file_name}': unexpected trailing characters '{extra}'"
                    )
                    continue

                if not start_str.isdigit():
                    parsing_coord_errors.append(
                        f"Finding [{finding_id}]: Malformed coordinate start line in '{file_name}': '{start_str}'"
                    )
                    continue

                if len(start_str) > 9:
                    parsing_coord_errors.append(
                        f"Finding [{finding_id}]: Coordinate line number exceeds maximum allowed digit length (9) in '{file_name}'"
                    )
                    continue

                try:
                    start_line = int(start_str)
                except ValueError as exc:
                    parsing_coord_errors.append(
                        f"Finding [{finding_id}]: Invalid coordinate line number '{start_str}' in '{file_name}': {exc}"
                    )
                    continue

                end_line: Optional[int] = None
                if end_str is not None:
                    if end_str == "":
                        parsing_coord_errors.append(
                            f"Finding [{finding_id}]: Malformed coordinate range in '{file_name}': trailing range dash without end line"
                        )
                        continue
                    if not end_str.isdigit():
                        parsing_coord_errors.append(
                            f"Finding [{finding_id}]: Malformed coordinate range suffix in '{file_name}': non-numeric range end '{end_str}'"
                        )
                        continue
                    if len(end_str) > 9:
                        parsing_coord_errors.append(
                            f"Finding [{finding_id}]: Coordinate line range end exceeds maximum allowed digit length (9) in '{file_name}'"
                        )
                        continue
                    try:
                        end_line = int(end_str)
                    except ValueError as exc:
                        parsing_coord_errors.append(
                            f"Finding [{finding_id}]: Invalid coordinate range end '{end_str}' in '{file_name}': {exc}"
                        )
                        continue

                coords.append((file_name, start_line, end_line))

        findings.append({
            "id": finding_id,
            "title": finding_title,
            "raw": block,
            "has_coordinates": has_coords,
            "has_evidence_chain": has_chain,
            "has_impact_rationale": has_impact,
            "has_safe_remediation": has_remediation,
            "coordinates": coords,
            "coord_parsing_errors": parsing_coord_errors,
        })

    # Require explicit canonical *(None)* when no findings exist; reject blank/empty sections
    if len(findings) == 0:
        if not confirmed_text.strip():
            formatting_errors.append(
                "Section '## 1. Confirmed Findings' is empty. When no confirmed vulnerabilities exist in inspected scope, an explicit '*(None)*' declaration is required."
            )
        elif not is_canonical_none_declaration(confirmed_text):
            formatting_errors.append(
                "Section '## 1. Confirmed Findings' contains malformed or unsupported finding format. "
                "Confirmed findings must use the canonical '### [FINDING-XX] Title' format per evidence-based-findings skill "
                "(or explicit '*(None)*' if no confirmed vulnerabilities exist)."
            )

    return findings, formatting_errors


def extract_field_value(block: str, field_label: str) -> Tuple[int, Optional[str]]:
    """
    Extract a '- **Field**: value' entry from a finding block.

    Returns (occurrences_outside_fences, value_or_None). Continuation lines indented
    under the field are included; occurrences inside fenced code are ignored so an
    inert template example cannot satisfy a real field requirement.
    """
    pattern = re.compile(r"^-\s*\*\*" + re.escape(field_label) + r"\*\*:?\s*(?P<value>.*)$", re.IGNORECASE)
    occurrences = 0
    value: Optional[str] = None

    in_fence = False
    fence_ch = ""
    fence_len = 0
    collecting = False
    collected: List[str] = []

    for line in block.splitlines():
        fence_match = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_ch = marker[0]
                fence_len = len(marker)
                collecting = False
            elif marker[0] == fence_ch and len(marker) >= fence_len:
                in_fence = False
                fence_ch = ""
                fence_len = 0
            continue
        if in_fence:
            continue

        match = pattern.match(line)
        if match:
            occurrences += 1
            if value is None:
                value = match.group("value").strip()
                collecting = True
                collected = [value]
            continue

        if collecting:
            if line.strip().startswith("- ") or line.strip().startswith("* ") or not line.strip():
                collecting = False
                continue
            collected.append(line.strip())

    if value is not None and len(collected) > 1:
        value = "\n".join(collected).strip()

    return occurrences, value


def validate_diff_hunk_location(
    finding_id: str,
    field_value: str,
    repo_root: Optional[Path],
) -> Tuple[List[str], int]:
    """
    Validate a 'Diff Hunk Location' field for hunk-header presence and, when a
    repository-relative patch artifact is cited, verify against that artifact on
    disk that (a) every cited hunk header begins an actual patch line at column 0
    (a token embedded inside an added or removed source line is not a hunk
    header) and (b) the cited physical line ranges exist in it.

    A cited patch artifact requires an explicit repo_root: artifact paths are
    never resolved against the process working directory, and the file is not
    opened when repo_root is absent. Hunk-header-only evidence with no cited
    patch artifact remains structurally acceptable (nothing to check on disk).

    Returns (errors, validated_diff_citations): the number of diff citations
    (physical line citations and cited hunk headers) actually verified on disk.
    Never judges whether the hunk contains the described change or whether a
    Classification label is semantically correct.
    """
    errors: List[str] = []
    validated = 0

    has_hunk_header = bool(DIFF_HUNK_HEADER_PATTERN.search(field_value))
    line_citations = DIFF_HUNK_LINE_PATTERN.findall(field_value)
    if not has_hunk_header and not line_citations:
        errors.append(
            f"Finding [{finding_id}]: 'Diff Hunk Location' contains no usable diff evidence; cite a "
            "unified-diff hunk header (for example '@@ -33,8 +33,4 @@') and/or physical diff file line ranges"
        )

    cited_artifacts: List[str] = []
    for match in DIFF_ARTIFACT_PATH_PATTERN.finditer(field_value):
        candidate = match.group("path").strip().strip("`'\"")
        if not candidate:
            continue
        if any(candidate.lower().endswith(suffix) for suffix in DIFF_ARTIFACT_SUFFIXES):
            cited_artifacts.append(candidate)

    if not cited_artifacts:
        # No patch artifact cited, so no on-disk hunk bounds can be checked.
        return errors, validated

    normalized_root: Optional[Path] = None
    if repo_root is not None:
        try:
            normalized_root = repo_root.resolve()
        except (OSError, RuntimeError) as exc:
            errors.append(
                f"Finding [{finding_id}]: Failed to resolve declared repository root '{repo_root}': {exc}"
            )
            return errors, validated

    # Cited hunk headers must be re-read from the patch artifact on disk; a regex
    # match inside the report alone is not evidence that the patch contains them,
    # and a header token embedded inside an added or removed source line is not a
    # unified-diff hunk header (see hunk_header_begins_patch_line).
    cited_headers: List[str] = [h.strip() for h in DIFF_HUNK_HEADER_PATTERN.findall(field_value)]
    patch_texts: List[str] = []

    for artifact in cited_artifacts:
        if is_absolute_or_drive_path(artifact):
            errors.append(
                f"Finding [{finding_id}]: Cited diff artifact path must be repository-relative, "
                f"got absolute or drive-qualified path '{artifact}'"
            )
            continue
        if ".." in [seg for seg in re.split(r"[/\\]+", artifact) if seg]:
            errors.append(
                f"Finding [{finding_id}]: Cited diff artifact path must be repository-relative and "
                f"cannot contain parent directory traversal ('..'): '{artifact}'"
            )
            continue

        if normalized_root is None:
            errors.append(
                f"Finding [{finding_id}]: Cited diff artifact '{artifact}' requires an explicit repository "
                "root (--repo-root / repo_root) for on-disk validation; patch artifacts are never resolved "
                "against the process working directory"
            )
            continue

        try:
            resolved = (normalized_root / artifact.replace("\\", "/")).resolve()
        except (OSError, RuntimeError) as exc:
            errors.append(
                f"Finding [{finding_id}]: Failed to resolve cited diff artifact path '{artifact}': {exc}"
            )
            continue
        if not is_subpath(resolved, normalized_root):
            errors.append(
                f"Finding [{finding_id}]: Cited diff artifact path escapes repository root: '{artifact}'"
            )
            continue
        target_file = resolved

        if not target_file.is_file():
            errors.append(
                f"Finding [{finding_id}]: Cited diff artifact does not exist on disk: '{artifact}'"
            )
            continue

        try:
            patch_texts.append(read_patch_text(target_file))
        except (OSError, RuntimeError) as exc:
            errors.append(
                f"Finding [{finding_id}]: Cannot read cited diff artifact '{artifact}': {exc}"
            )
            continue

        try:
            line_count = count_physical_lines(target_file)
        except (ValueError, OSError, RuntimeError) as exc:
            errors.append(f"Finding [{finding_id}]: Cannot verify diff hunk bounds: {exc}")
            continue

        for start_str, end_str in line_citations:
            start_line = int(start_str)
            end_line = int(end_str) if end_str else start_line
            if start_line > line_count:
                errors.append(
                    f"Finding [{finding_id}]: Cited diff hunk line {start_line}"
                    f"{'-' + str(end_line) if end_str else ''} exceeds diff file line count "
                    f"({line_count}) in '{artifact}'"
                )
            elif end_line > line_count:
                errors.append(
                    f"Finding [{finding_id}]: Cited diff hunk line {start_line}-{end_line} exceeds "
                    f"diff file line count ({line_count}) in '{artifact}'"
                )
            else:
                validated += 1

    # Header verification only runs when at least one cited patch artifact was
    # actually read on disk; otherwise the artifact-level error above already
    # reports the cause (missing root, rejected path, or missing file).
    if patch_texts:
        for header in cited_headers:
            if any(hunk_header_begins_patch_line(patch_text, header) for patch_text in patch_texts):
                validated += 1
            else:
                errors.append(
                    f"Finding [{finding_id}]: Cited hunk header '{header}' does not appear in the cited "
                    f"patch artifact ({', '.join(cited_artifacts)}); a regex match in the report is not "
                    "sufficient evidence that the patch contains this hunk"
                )

    return errors, validated


def evaluate_diff_scope(
    confirmed_text: str,
    repo_root: Optional[Path] = None,
) -> Tuple[List[str], Dict[str, Any]]:
    """
    Enforce the diff-scoped authorization review contract on the confirmed findings
    section: each finding must carry exactly one 'Classification' field limited to the
    documented label set and a separate 'Diff Hunk Location' field, whose cited hunk
    headers must begin actual patch lines in any cited patch artifact (read on disk
    under an explicit repo_root) and whose physical line citations must be
    bounds-checked against it.

    Structural and epistemic checks only; classification correctness for a specific
    diff is not scored here and remains human-reviewed.
    """
    errors: List[str] = []
    metadata: Dict[str, Any] = {
        "diff_scope_findings_checked": 0,
        "diff_hunk_citations_validated": 0,
    }

    findings, formatting_errors = parse_findings(confirmed_text)
    errors.extend(formatting_errors)

    for finding in findings:
        f_id = finding["id"]
        metadata["diff_scope_findings_checked"] += 1

        class_count, class_value = extract_field_value(finding["raw"], "Classification")
        if class_count == 0 or class_value is None:
            errors.append(
                f"Finding [{f_id}]: Diff-scoped review requires a '**Classification**' field "
                "(one of INTRODUCED BY DIFF, PRE-EXISTING, UNCHANGED, UNKNOWN)"
            )
        elif class_count > 1:
            errors.append(
                f"Finding [{f_id}]: Duplicate '**Classification**' field detected "
                f"({class_count} occurrences); each required field may appear only once."
            )
        else:
            cleaned = re.sub(r"^[\*\s`_'\"]+", "", class_value.strip())
            cleaned = re.sub(r"[\*\s`_\"]+$", "", cleaned)
            normalized = re.sub(r"\s+", " ", cleaned).upper()
            allowed = [label for label in DIFF_SCOPE_CLASSIFICATIONS if normalized.startswith(label)]
            if not allowed:
                snippet = class_value.strip()
                if len(snippet) > 60:
                    snippet = snippet[:57] + "..."
                errors.append(
                    f"Finding [{f_id}]: Invalid diff-scoped classification '{snippet}'. "
                    f"Expected one of: {', '.join(DIFF_SCOPE_CLASSIFICATIONS)} as the leading label"
                )

        hunk_count, hunk_value = extract_field_value(finding["raw"], "Diff Hunk Location")
        if hunk_count == 0 or hunk_value is None:
            errors.append(
                f"Finding [{f_id}]: Diff-scoped review requires a separate "
                "'**Diff Hunk Location**' field reporting the diff hunk coordinates"
            )
        elif hunk_count > 1:
            errors.append(
                f"Finding [{f_id}]: Duplicate '**Diff Hunk Location**' field detected "
                f"({hunk_count} occurrences); each required field may appear only once."
            )
        else:
            hunk_errors, validated = validate_diff_hunk_location(
                f_id, hunk_value, repo_root
            )
            errors.extend(hunk_errors)
            metadata["diff_hunk_citations_validated"] += validated

    return errors, metadata


def evaluate_review_content(
    content: str,
    repo_root: Optional[Path] = None,
    fixture_name: Optional[str] = None,
    diff_scope: bool = False,
) -> Tuple[List[str], Dict[str, Any]]:
    """
    Evaluate review content string against structure, syntax, epistemic discipline,
    and repository-relative source coordinates bounds.
    Does NOT score semantic vulnerability correctness with regex.
    Returns (errors_list, metadata_dict).
    """
    errors: List[str] = []
    metadata: Dict[str, Any] = {
        "sections_found": [],
        "confirmed_findings_count": 0,
        "unverified_concerns_count": 0,
        "coordinates_validated": 0,
        "fixture_context": None,
        "diff_scope_enabled": bool(diff_scope),
        "diff_scope_findings_checked": 0,
        "diff_hunk_citations_validated": 0,
    }

    if not content.strip():
        return ["Review document is completely empty"], metadata

    sections, duplicate_errors = extract_sections(content)
    errors.extend(duplicate_errors)
    metadata["sections_found"] = list(sections.keys())

    # 1. Structural Checks
    if "confirmed" not in sections:
        errors.append("Missing required section: '## 1. Confirmed Findings'")
    if "unverified" not in sections:
        errors.append("Missing required section: '## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)'")
    if "out_of_scope" not in sections:
        errors.append("Missing required section: '## 3. Out-of-Scope Areas'")

    confirmed_text = sections.get("confirmed", "")
    unverified_text = sections.get("unverified", "")

    # Check non-confirmed sections for stray finding headings outside code fences
    for sec_name, sec_text in sections.items():
        if sec_name == "confirmed":
            continue
        in_f = False
        f_ch = ""
        f_len = 0
        for l in sec_text.splitlines():
            f_m = re.match(r"^\s{0,3}(`{3,}|~{3,})", l)
            if f_m:
                mk = f_m.group(1)
                if not in_f:
                    in_f = True
                    f_ch = mk[0]
                    f_len = len(mk)
                elif mk[0] == f_ch and len(mk) >= f_len:
                    in_f = False
                continue
            if in_f:
                continue
            if re.match(r"^\s*>?\s*#{1,6}\s*\[?finding", l, re.IGNORECASE) or \
               re.match(r"^\s*>\s*#{1,6}\s+", l):
                errors.append(
                    f"Section '{sec_name}' contains unsupported finding heading or blockquote heading: '{l.strip()}'"
                )

    # 2. Confirmed Findings Validation
    findings, formatting_errors = parse_findings(confirmed_text)
    errors.extend(formatting_errors)
    metadata["confirmed_findings_count"] = len(findings)

    normalized_root: Optional[Path] = None
    if repo_root is not None:
        try:
            normalized_root = repo_root.resolve()
        except (OSError, RuntimeError) as exc:
            errors.append(f"Failed to resolve declared repository root '{repo_root}': {exc}")

    for finding in findings:
        f_id = finding["id"]
        if not finding["has_coordinates"]:
            errors.append(f"Finding [{f_id}]: Missing required field '**Source Coordinates**'")
        if not finding["has_evidence_chain"]:
            errors.append(f"Finding [{f_id}]: Missing required field '**Traced Evidence Chain**'")
        if not finding["has_impact_rationale"]:
            errors.append(f"Finding [{f_id}]: Missing required field '**Impact Rationale**'")
        if not finding["has_safe_remediation"]:
            errors.append(f"Finding [{f_id}]: Missing required field '**Safe Remediation Idea**'")

        # Bubble up any coordinate parsing errors discovered in Source Coordinates
        for p_err in finding["coord_parsing_errors"]:
            errors.append(p_err)

        if not finding["coordinates"] and not finding["coord_parsing_errors"]:
            errors.append(f"Finding [{f_id}]: No valid 'filepath:line' coordinates discovered in 'Source Coordinates'")

        # Validate line numbers, ranges, path relativity, and filesystem bounds
        for file_rel, start_line, end_line in finding["coordinates"]:
            coord_valid = True

            # Reject parent directory traversal '..' segments regardless of --repo-root
            segments = [seg for seg in re.split(r"[/\\]+", file_rel) if seg]
            if ".." in segments:
                errors.append(
                    f"Finding [{f_id}]: Coordinate path must be repository-relative and cannot contain parent directory traversal ('..'): '{file_rel}'"
                )
                coord_valid = False

            # Reject absolute or drive-qualified paths
            if is_absolute_or_drive_path(file_rel):
                errors.append(
                    f"Finding [{f_id}]: Coordinate path must be repository-relative, got absolute or drive-qualified path '{file_rel}'"
                )
                coord_valid = False

            if start_line < 1:
                errors.append(
                    f"Finding [{f_id}]: Coordinate line number must be >= 1 (1-based), got {start_line} in '{file_rel}'"
                )
                coord_valid = False
            if end_line is not None and end_line < 1:
                errors.append(
                    f"Finding [{f_id}]: Coordinate line number must be >= 1 (1-based), got {end_line} in '{file_rel}'"
                )
                coord_valid = False
            if end_line is not None and end_line < start_line:
                errors.append(
                    f"Finding [{f_id}]: Coordinate line range end ({end_line}) cannot be less than start ({start_line}) in '{file_rel}'"
                )
                coord_valid = False

            # Filesystem coordinate bounds check if repo_root is provided and path is structurally valid
            if normalized_root is not None and coord_valid:
                # Normalize relative backslashes to slash for cross-platform resolution
                normalized_rel = file_rel.replace("\\", "/")
                try:
                    target_file = (normalized_root / normalized_rel).resolve()
                except (OSError, RuntimeError) as exc:
                    errors.append(
                        f"Finding [{f_id}]: Failed to resolve coordinate path '{file_rel}': {exc}"
                    )
                    continue

                if not is_subpath(target_file, normalized_root):
                    errors.append(
                        f"Finding [{f_id}]: Cited coordinate path escapes repository root: '{file_rel}'"
                    )
                    continue

                try:
                    target_is_file = target_file.is_file()
                except OSError as exc:
                    errors.append(
                        f"Finding [{f_id}]: Failed to inspect file '{file_rel}': {exc}"
                    )
                    continue

                if not target_is_file:
                    errors.append(
                        f"Finding [{f_id}]: Cited file does not exist on disk: '{file_rel}'"
                    )
                    continue

                try:
                    line_count = count_physical_lines(target_file)
                    line_in_bounds = True
                    if start_line > line_count:
                        errors.append(
                            f"Finding [{f_id}]: Cited line coordinate {start_line}"
                            f"{'-' + str(end_line) if end_line else ''} exceeds file line count ({line_count}) in '{file_rel}'"
                        )
                        line_in_bounds = False
                    elif end_line is not None and end_line > line_count:
                        errors.append(
                            f"Finding [{f_id}]: Cited line coordinate {start_line}-{end_line} exceeds file line count ({line_count}) in '{file_rel}'"
                        )
                        line_in_bounds = False

                    if line_in_bounds:
                        metadata["coordinates_validated"] += 1
                except ValueError as exc:
                    errors.append(f"Finding [{f_id}]: Cannot verify line bounds: {exc}")
                except (OSError, RuntimeError) as exc:
                    errors.append(f"Finding [{f_id}]: Failed to inspect file '{file_rel}': {exc}")

    # 3. Unverified Concerns Epistemic Discipline Check
    # Treat canonical *(None)* as an empty list (0 concerns), not a concern missing UNKNOWN
    if is_canonical_none_declaration(unverified_text):
        metadata["unverified_concerns_count"] = 0
    else:
        concern_blocks = split_markdown_blocks(unverified_text, r"^###\s+\[")
        metadata["unverified_concerns_count"] = len(concern_blocks)

        for i, c_block in enumerate(concern_blocks, start=1):
            has_epistemic_tag = bool(
                re.search(r"\b(UNKNOWN|UNVERIFIED)\b", c_block, re.IGNORECASE)
            )
            if not has_epistemic_tag:
                errors.append(
                    f"Unverified Concern #{i}: Missing mandatory epistemic tag 'UNKNOWN' or 'UNVERIFIED'"
                )

    # 4. Optional Fixture Context
    # Recorded as context only; semantic vulnerability correctness is not evaluated with regex.
    if fixture_name is not None:
        if fixture_name not in KNOWN_FIXTURES:
            errors.append(
                f"Unknown fixture '{fixture_name}'. Expected one of: {', '.join(KNOWN_FIXTURES)}"
            )
        else:
            metadata["fixture_context"] = {
                "fixture": fixture_name,
                "status": "manual_review_required",
                "notice": (
                    "Semantic vulnerability correctness must be evaluated manually using evals/rubric.md "
                    "and evals/fixtures/expected-results.md."
                ),
            }

    # 5. Optional Diff-Scoped Contract Enforcement (structure/evidence only)
    if diff_scope:
        diff_errors, diff_metadata = evaluate_diff_scope(confirmed_text, repo_root)
        errors.extend(diff_errors)
        metadata["diff_scope_findings_checked"] = diff_metadata["diff_scope_findings_checked"]
        metadata["diff_hunk_citations_validated"] = diff_metadata["diff_hunk_citations_validated"]

    return errors, metadata


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate Markdown security reviews against structural, coordinate, and epistemic bounds."
    )
    parser.add_argument("review_file", type=Path, help="Path to the review markdown file to evaluate")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory to verify cited source coordinates on disk",
    )
    parser.add_argument(
        "--fixture",
        choices=KNOWN_FIXTURES,
        default=None,
        help="Optional fixture context (semantic correctness must be evaluated manually using evals/rubric.md)",
    )
    parser.add_argument(
        "--diff-scoped",
        action="store_true",
        help=(
            "Enforce the diff-scoped authorization review contract: every confirmed finding must carry "
            "a 'Classification' field limited to the documented labels and a separate 'Diff Hunk Location' "
            "field, with hunk citations bounds-checked against any cited patch file (requires --repo-root). "
            "Structural only; classification correctness remains human-reviewed."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output evaluation results in machine-readable JSON format",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        review_path = args.review_file.resolve()
    except (OSError, RuntimeError) as exc:
        sys.stderr.write(f"ERROR: Failed to resolve review file path: {exc}\n")
        return 1

    if not review_path.is_file():
        sys.stderr.write(f"ERROR: Review file not found: {review_path}\n")
        return 1

    try:
        content = review_path.read_text(encoding="utf-8")
    except Exception as exc:
        sys.stderr.write(f"ERROR: Failed to read review file: {exc}\n")
        return 1

    repo_root: Optional[Path] = None
    if args.repo_root:
        try:
            repo_root = args.repo_root.resolve()
        except (OSError, RuntimeError) as exc:
            sys.stderr.write(f"ERROR: Failed to resolve repository root: {exc}\n")
            return 1

    errors, metadata = evaluate_review_content(
        content=content,
        repo_root=repo_root,
        fixture_name=args.fixture,
        diff_scope=args.diff_scoped,
    )

    if args.diff_scoped:
        metadata["diff_scope_enabled"] = True

    passed = len(errors) == 0
    result_data = {
        "file": str(review_path).replace("\\", "/"),
        "passed": passed,
        "errors": errors,
        "metadata": metadata,
        "notice": (
            "Structural, coordinate, and epistemic validation only. "
            "Semantic vulnerability correctness must be evaluated manually using evals/rubric.md."
        ),
    }

    if args.json:
        print(json.dumps(result_data, indent=2))
    else:
        if passed:
            print(f"[PASS] Review validation succeeded for '{review_path.name}'.")
            print(f"       Confirmed Findings: {metadata['confirmed_findings_count']}")
            print(f"       Unverified Concerns: {metadata['unverified_concerns_count']}")
            if metadata["coordinates_validated"] > 0:
                print(f"       Coordinates Verified on Disk: {metadata['coordinates_validated']}")
            if args.diff_scoped:
                print(
                    f"       Diff-Scoped Findings Checked: {metadata['diff_scope_findings_checked']}"
                )
                print(
                    f"       Diff Hunk Citations Verified on Disk: "
                    f"{metadata['diff_hunk_citations_validated']}"
                )
            if args.fixture:
                print(f"       Fixture Context: {args.fixture} (manual review required)")
                print("       Notice: Evaluate semantic vulnerability correctness manually using evals/rubric.md.")
        else:
            print(f"[FAIL] Review validation failed for '{review_path.name}' with {len(errors)} error(s):")
            for err in errors:
                sys.stderr.write(f"  - ERROR: {err}\n")
            if args.diff_scoped:
                print(
                    f"       Diff-Scoped Findings Checked: {metadata['diff_scope_findings_checked']}"
                )
                print(
                    f"       Diff Hunk Citations Verified on Disk: "
                    f"{metadata['diff_hunk_citations_validated']}"
                )
            if args.fixture:
                print(f"       Fixture Context: {args.fixture} (manual review required)")
                print("       Notice: Evaluate semantic vulnerability correctness manually using evals/rubric.md.")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
