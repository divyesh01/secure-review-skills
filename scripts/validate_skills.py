#!/usr/bin/env python3
"""
Skill Validator for Secure Review Skills.

Validates that skill directories, metadata frontmatter, and local relative
markdown links conform to expected conventions using only the Python standard library.

Note on YAML Frontmatter:
Because no third-party YAML parser is allowed or used, this validator parses and
verifies the required simple 'name' and 'description' frontmatter subset (key-value
pairs, optional quotes, folded/multiline strings), NOT the full YAML grammar.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Sequence

DEFAULT_EXPECTED_SKILLS: tuple[str, ...] = (
    "api-threat-model",
    "authorization-review",
    "evidence-based-findings",
    "security-test-planner",
)

MAX_NAME_LENGTH: int = 64
MAX_DESCRIPTION_LENGTH: int = 1024

NAME_REGEX: re.Pattern[str] = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

INLINE_LINK_PATTERN: re.Pattern[str] = re.compile(
    r"!?\[(?P<text>[^\]]*)\]\((?P<target><[^>]+>|(?:\([^\s)]*\)|[^\s)])+)(?:\s+(?P<title>[\"'][^\"']*[\"']))?\)"
)
REF_LINK_PATTERN: re.Pattern[str] = re.compile(
    r"^\s*\[(?P<label>[^\]]+)\]:\s*(?P<target><[^>]+>|[^\s]+)(?:\s+[\"'][^\"']*[\"'])?",
    re.MULTILINE,
)


def is_external_or_anchor(target: str) -> bool:
    """Check if link target is an external URI or pure anchor/query."""
    target = target.strip()
    if not target or target.startswith("#"):
        return True
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", target):
        return True
    if target.startswith("mailto:") or target.startswith("tel:"):
        return True
    return False


def format_display_path(path: Path, repo_root: Path | None = None) -> str:
    """Format path for consistent, platform-independent error display."""
    if repo_root is not None:
        try:
            rel = path.resolve().relative_to(repo_root.resolve())
            return str(rel).replace("\\", "/")
        except (ValueError, RuntimeError):
            pass
    return str(path).replace("\\", "/")


def parse_simple_frontmatter(
    content: str,
) -> tuple[dict[str, str] | None, list[str]]:
    """
    Parse a simple subset of YAML frontmatter delimited by '---'.

    Checks key-value pairs (e.g. name: ... and description: ...) without
    requiring a full YAML grammar engine or third-party packages.
    Returns (fields_dict, errors_list). If frontmatter block delimiters are
    missing or malformed, fields_dict is None.
    """
    errors: list[str] = []
    lines = content.splitlines()

    if not lines or lines[0].strip() != "---":
        return None, [
            "SKILL.md must begin with a YAML frontmatter block starting with '---' on the first line"
        ]

    closing_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            closing_idx = i
            break

    if closing_idx == -1:
        return None, [
            "Malformed frontmatter: missing closing '---' delimiter block"
        ]

    fm_lines = lines[1:closing_idx]
    fields: dict[str, str] = {}
    current_key: str | None = None
    current_val_lines: list[str] = []

    def save_current_field() -> None:
        nonlocal current_key, current_val_lines
        if current_key is None:
            return
        val_str = "\n".join(current_val_lines).strip()
        # Handle folded '>' or literal '|' indicators
        if val_str.startswith(">") or val_str.startswith("|"):
            val_str = val_str[1:].strip()
        # Strip matching surrounding single or double quotes
        if (
            (val_str.startswith('"') and val_str.endswith('"') and len(val_str) >= 2)
            or (val_str.startswith("'") and val_str.endswith("'") and len(val_str) >= 2)
        ):
            val_str = val_str[1:-1]
        fields[current_key] = val_str
        current_key = None
        current_val_lines = []

    for line_num, line in enumerate(fm_lines, start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        match = re.match(r"^([a-zA-Z0-9_-]+)\s*:(.*)$", line)
        if match:
            # Check indentation: indented key: inside a parent key is continuation
            if line.startswith(" ") or line.startswith("\t"):
                if current_key:
                    current_val_lines.append(stripped)
                    continue
            save_current_field()
            key = match.group(1)
            rest = match.group(2).strip()
            if key in fields:
                errors.append(f"Line {line_num}: Duplicate frontmatter key '{key}'")
            current_key = key
            if rest:
                current_val_lines.append(rest)
        else:
            if current_key is not None and (line.startswith(" ") or line.startswith("\t")):
                current_val_lines.append(stripped)
            else:
                errors.append(
                    f"Line {line_num}: Malformed frontmatter line (expected simple 'key: value'): '{line}'"
                )

    save_current_field()
    return fields, errors


def check_markdown_links(
    file_path: Path,
    skill_dir: Path,
    repo_root: Path | None = None,
) -> list[str]:
    """
    Validate that skill-local relative Markdown links resolve to existing paths
    and do not escape the skill folder.
    """
    errors: list[str] = []
    disp_file = format_display_path(file_path, repo_root)

    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as exc:
        return [f"{disp_file}: Failed to read file: {exc}"]

    # Extract inline links and reference links
    targets: list[str] = []
    for match in INLINE_LINK_PATTERN.finditer(content):
        targets.append(match.group("target"))
    for match in REF_LINK_PATTERN.finditer(content):
        targets.append(match.group("target"))

    resolved_skill_dir = skill_dir.resolve()

    for raw_target in targets:
        target = raw_target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()

        if is_external_or_anchor(target):
            continue

        parsed = urllib.parse.urlparse(target)
        path_str = urllib.parse.unquote(parsed.path)
        if not path_str:
            continue

        link_path = Path(path_str)

        # Check for absolute filesystem paths (which escape the skill folder)
        if (
            link_path.is_absolute()
            or path_str.startswith("/")
            or path_str.startswith("\\")
        ):
            errors.append(
                f"{disp_file}: Relative link escapes skill folder: '{raw_target}'"
            )
            continue

        # Resolve relative target against the containing file's directory
        try:
            resolved_target = (file_path.parent / link_path).resolve()
        except Exception as exc:
            errors.append(
                f"{disp_file}: Error resolving link '{raw_target}': {exc}"
            )
            continue

        # Check whether resolved target escapes the skill folder boundary
        try:
            resolved_target.relative_to(resolved_skill_dir)
            is_inside = True
        except ValueError:
            is_inside = False

        if not is_inside:
            errors.append(
                f"{disp_file}: Relative link escapes skill folder: '{raw_target}'"
            )
        elif not resolved_target.exists():
            errors.append(
                f"{disp_file}: Broken relative link: '{raw_target}' (target does not exist)"
            )

    return errors


def validate_skill_file(
    skill_file: Path,
    skill_dir: Path,
    repo_root: Path | None = None,
) -> list[str]:
    """Validate a SKILL.md file's frontmatter and link contents."""
    errors: list[str] = []
    disp_file = format_display_path(skill_file, repo_root)

    try:
        content = skill_file.read_text(encoding="utf-8")
    except Exception as exc:
        return [f"{disp_file}: Failed to read file: {exc}"]

    fields, fm_errors = parse_simple_frontmatter(content)
    for err in fm_errors:
        errors.append(f"{disp_file}: {err}")

    if fields is not None:
        # Check required 'name' field
        if "name" not in fields:
            errors.append(f"{disp_file}: Missing required 'name' field in frontmatter")
        else:
            name = fields["name"].strip()
            if not name:
                errors.append(f"{disp_file}: Required 'name' field is empty in frontmatter")
            else:
                if not NAME_REGEX.match(name):
                    errors.append(
                        f"{disp_file}: Invalid skill name '{name}': must use lowercase "
                        "letters/digits/hyphens with no leading, trailing, or consecutive hyphens"
                    )
                if len(name) > MAX_NAME_LENGTH:
                    errors.append(
                        f"{disp_file}: Skill name '{name}' exceeds maximum length of "
                        f"{MAX_NAME_LENGTH} characters (length: {len(name)})"
                    )
                if name != skill_dir.name:
                    errors.append(
                        f"{disp_file}: Skill name '{name}' does not match parent folder name '{skill_dir.name}'"
                    )

        # Check required 'description' field
        if "description" not in fields:
            errors.append(f"{disp_file}: Missing required 'description' field in frontmatter")
        else:
            description = fields["description"].strip()
            if not description:
                errors.append(f"{disp_file}: Required 'description' field is empty in frontmatter")
            else:
                if len(description) > MAX_DESCRIPTION_LENGTH:
                    errors.append(
                        f"{disp_file}: Skill description exceeds maximum length of "
                        f"{MAX_DESCRIPTION_LENGTH} characters (length: {len(description)})"
                    )

    return errors


def validate_skill_dir(
    skill_dir: Path,
    repo_root: Path | None = None,
) -> list[str]:
    """Validate a single skill directory and all contained markdown files."""
    errors: list[str] = []
    disp_dir = format_display_path(skill_dir, repo_root)

    folder_name = skill_dir.name
    if not NAME_REGEX.match(folder_name):
        errors.append(
            f"{disp_dir}: Folder name '{folder_name}' is invalid; must use lowercase "
            "letters/digits/hyphens without leading, trailing, or consecutive hyphens"
        )
    if len(folder_name) > MAX_NAME_LENGTH:
        errors.append(
            f"{disp_dir}: Folder name '{folder_name}' exceeds maximum length of "
            f"{MAX_NAME_LENGTH} characters"
        )

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        errors.append(f"{disp_dir}/SKILL.md: Missing required SKILL.md file")
        return errors

    errors.extend(validate_skill_file(skill_file, skill_dir, repo_root))

    # Validate links in all markdown files within the skill folder
    md_files = sorted(skill_dir.rglob("*.md"))
    for md_file in md_files:
        errors.extend(check_markdown_links(md_file, skill_dir, repo_root))

    return errors


def validate_skills(
    repo_root: Path | str | None = None,
    expected_skills: Sequence[str] | None = None,
) -> list[str]:
    """
    Validate all skills in repo_root against specification rules.

    Parameters:
        repo_root: Repository root path (defaults to auto-detected repository root).
        expected_skills: Sequence of required skill directory names
                         (defaults to DEFAULT_EXPECTED_SKILLS).

    Returns:
        A list of error message strings (empty list indicates all checks passed).
    """
    if repo_root is None:
        repo_root = Path(__file__).resolve().parent.parent
    else:
        repo_root = Path(repo_root).resolve()

    skills_dir = repo_root / "skills"
    disp_skills_dir = format_display_path(skills_dir, repo_root)

    if not skills_dir.is_dir():
        return [f"{disp_skills_dir}: Skills directory does not exist or is not a directory"]

    target_skills = (
        list(expected_skills)
        if expected_skills is not None
        else list(DEFAULT_EXPECTED_SKILLS)
    )
    errors: list[str] = []

    # 1. Ensure all expected skill folders exist and have SKILL.md
    for skill_name in target_skills:
        skill_folder = skills_dir / skill_name
        disp_folder = format_display_path(skill_folder, repo_root)
        if not skill_folder.is_dir():
            errors.append(f"{disp_folder}: Expected skill folder does not exist")
        elif not (skill_folder / "SKILL.md").is_file():
            errors.append(f"{disp_folder}/SKILL.md: Missing required SKILL.md file")

    # 2. Validate all skill directories in skills/
    skill_dirs = sorted(
        [d for d in skills_dir.iterdir() if d.is_dir() and not d.name.startswith(".")],
        key=lambda p: p.name,
    )
    for s_dir in skill_dirs:
        errors.extend(validate_skill_dir(s_dir, repo_root))

    return errors


def validate_fixtures(repo_root: Path | str | None = None) -> list[str]:
    """
    Validate that synthetic fixtures in evals/fixtures conform to project conventions:
    - Each fixture has a directory with README.md and route.py
    - Each fixture is documented in evals/fixtures/expected-results.md
    - Markdown links inside fixture README files resolve properly
    """
    if repo_root is None:
        repo_root = Path(__file__).resolve().parent.parent
    else:
        repo_root = Path(repo_root).resolve()

    fixtures_dir = repo_root / "evals" / "fixtures"
    disp_fixtures_dir = format_display_path(fixtures_dir, repo_root)

    if not fixtures_dir.is_dir():
        return [f"{disp_fixtures_dir}: Fixtures directory does not exist or is not a directory"]

    expected_results_file = fixtures_dir / "expected-results.md"
    if not expected_results_file.is_file():
        return [f"{disp_fixtures_dir}/expected-results.md: Missing expected-results.md file"]

    try:
        expected_results_content = expected_results_file.read_text(encoding="utf-8")
    except Exception as exc:
        return [f"{disp_fixtures_dir}/expected-results.md: Failed to read file: {exc}"]

    errors: list[str] = []
    fixture_dirs = sorted(
        [d for d in fixtures_dir.iterdir() if d.is_dir() and not d.name.startswith(".")],
        key=lambda p: p.name,
    )

    if not fixture_dirs:
        errors.append(f"{disp_fixtures_dir}: No fixture directories found in evals/fixtures")
        return errors

    for f_dir in fixture_dirs:
        disp_f_dir = format_display_path(f_dir, repo_root)
        readme_file = f_dir / "README.md"
        route_file = f_dir / "route.py"

        if not readme_file.is_file():
            errors.append(f"{disp_f_dir}/README.md: Missing required README.md in fixture directory")
        else:
            errors.extend(check_markdown_links(readme_file, f_dir, repo_root))

        if not route_file.is_file():
            errors.append(f"{disp_f_dir}/route.py: Missing required route.py in fixture directory")

        # Check documentation in expected-results.md
        if f_dir.name not in expected_results_content:
            errors.append(
                f"{disp_f_dir}: Fixture '{f_dir.name}' is not documented in evals/fixtures/expected-results.md"
            )

    return errors


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Validate skill directories, YAML frontmatter subset, and relative links.\n"
            "Note: Checks the required simple 'name' and 'description' frontmatter subset,\n"
            "not the full YAML grammar, using the Python standard library."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--root",
        dest="root_flag",
        default=None,
        help="Repository root directory (default: repository root containing this script)",
    )
    parser.add_argument(
        "--check-fixtures",
        action="store_true",
        help="Also validate that synthetic evaluation fixtures conform to project conventions",
    )
    parser.add_argument(
        "root_pos",
        nargs="?",
        default=None,
        help="Positional repository root directory (optional alternative to --root)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    root_arg = args.root_flag or args.root_pos
    repo_root = Path(root_arg).resolve() if root_arg else Path(__file__).resolve().parent.parent

    errors = validate_skills(repo_root=repo_root)

    if args.check_fixtures:
        fixture_errors = validate_fixtures(repo_root=repo_root)
        errors.extend(fixture_errors)

    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1

    print("All 4 skills validated successfully.")
    if args.check_fixtures:
        print("All fixtures validated successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
