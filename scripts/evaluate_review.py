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


def evaluate_review_content(
    content: str,
    repo_root: Optional[Path] = None,
    fixture_name: Optional[str] = None,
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
    )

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
            if args.fixture:
                print(f"       Fixture Context: {args.fixture} (manual review required)")
                print("       Notice: Evaluate semantic vulnerability correctness manually using evals/rubric.md.")
        else:
            print(f"[FAIL] Review validation failed for '{review_path.name}' with {len(errors)} error(s):")
            for err in errors:
                sys.stderr.write(f"  - ERROR: {err}\n")
            if args.fixture:
                print(f"       Fixture Context: {args.fixture} (manual review required)")
                print("       Notice: Evaluate semantic vulnerability correctness manually using evals/rubric.md.")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
