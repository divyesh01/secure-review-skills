#!/usr/bin/env python3
"""
Skill Installer for Secure Review Skills.

Copies complete skill folders from this repository's skills/ directory into a
host's documented skill directory (see the Compatibility table in README.md).

Standard library only; performs no network access and executes no target code.
Every selected skill name, source directory, and destination path is
preflighted before anything is written. Unknown or invalid source skills,
any existing target skill path, and symlinked target paths are rejected;
existing targets are never overwritten. --dry-run writes no files.

Copies are staged: after preflight, all selected skill folders are copied into
a TemporaryDirectory created under the scope base (same filesystem) and every
staged copy is validated before any final destination is created. If any
staged copy or validation fails, the installer exits nonzero and the
TemporaryDirectory cleanup leaves no final skill folders behind. Only then,
after rechecking the skills_root path itself for symlinked components, is the
documented skills_root created and each final skill directory RESERVED with an
exclusive os.mkdir, rechecking symlinked components and lexists before every
reservation. os.mkdir fails with FileExistsError on every platform (Windows
and POSIX) if the destination already exists or appears concurrently; plain
os.rename is not a portable no-clobber operation because POSIX silently
replaces an empty destination directory. Each reserved directory is then
populated entry-by-entry from its validated staged copy without replacing the
reserved root. If populating fails, the exact partial destination is reported
and is never deleted automatically; if a later reservation fails, the skills
already installed are reported. Pre-existing user data is never deleted or
overwritten, and no protection is claimed against concurrent modification of a
newly reserved directory itself.

Documented host paths (README.md Compatibility table):
    codex:   project <project-dir>/.agents/skills/<name>/   user ~/.agents/skills/<name>/
    claude:  project <project-dir>/.claude/skills/<name>/   user ~/.claude/skills/<name>/
    copilot: project <project-dir>/.github/skills/<name>/   user ~/.copilot/skills/<name>/
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Sequence

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_skills
from validate_skills import DEFAULT_EXPECTED_SKILLS, NAME_REGEX, validate_skill_dir

REPO_ROOT = SCRIPTS_DIR.parent
SOURCE_ROOT = REPO_ROOT / "skills"

HOSTS: tuple[str, ...] = ("codex", "claude", "copilot")

# Canonical first-listed documented destination per host and scope (README.md).
PROJECT_SKILLS_SUBDIR: dict[str, tuple[str, ...]] = {
    "codex": (".agents", "skills"),
    "claude": (".claude", "skills"),
    "copilot": (".github", "skills"),
}
USER_SKILLS_SUBDIR: dict[str, tuple[str, ...]] = {
    "codex": (".agents", "skills"),
    "claude": (".claude", "skills"),
    "copilot": (".copilot", "skills"),
}


def destination_root(host: str, project_dir: str | None, user: bool) -> tuple[Path, Path]:
    """
    Return (base, skills_root) for the requested host and scope.

    base is the directory whose descendants are checked for symlinks;
    skills_root is the directory into which skill folders are installed.
    """
    if user:
        base = Path.home()
        parts = USER_SKILLS_SUBDIR[host]
    else:
        assert project_dir is not None
        base = Path(project_dir).expanduser()
        parts = PROJECT_SKILLS_SUBDIR[host]
    skills_root = base.joinpath(*parts)
    return base, skills_root


def first_symlinked_component(base: Path, leaf: Path) -> Path | None:
    """Return the first symlink on the path from base to leaf (inclusive)."""
    try:
        rel = leaf.relative_to(base)
    except ValueError:
        return None
    current = base
    if current.is_symlink():
        return current
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            return current
    return None


def preflight_skill(
    name: str,
    source_root: Path,
    base: Path,
    skills_root: Path,
) -> tuple[Path | None, Path | None, list[str]]:
    """
    Preflight one skill name, its source directory, and its destination.

    Returns (source_dir, dest_dir, errors). A non-empty errors list means the
    skill must not be installed.
    """
    errors: list[str] = []

    if not NAME_REGEX.match(name):
        errors.append(f"Invalid skill name '{name}': must use lowercase letters/digits/hyphens")
        return None, None, errors
    if name not in DEFAULT_EXPECTED_SKILLS:
        errors.append(
            f"Unknown skill '{name}': not one of {', '.join(DEFAULT_EXPECTED_SKILLS)}"
        )
        return None, None, errors

    source_dir = source_root / name
    if source_dir.is_symlink() or not source_dir.is_dir():
        errors.append(f"Source skill directory missing or not a directory: {source_dir}")
    elif not (source_dir / "SKILL.md").is_file():
        errors.append(f"Source skill is invalid (missing SKILL.md): {source_dir}")
    else:
        source_errors = validate_skill_dir(source_dir, REPO_ROOT)
        if source_errors:
            errors.append(f"Source skill '{name}' failed validation:")
            errors.extend(f"  {err}" for err in source_errors)

    dest_dir = skills_root / name
    if os.path.lexists(dest_dir):
        errors.append(f"Destination already exists (refusing to overwrite): {dest_dir}")
    symlinked = first_symlinked_component(base, dest_dir)
    if symlinked is not None:
        errors.append(f"Destination path traverses a symlink (rejected): {symlinked}")

    return source_dir, dest_dir, errors


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Install secure-review skills into a host's documented skill directory.\n"
            "Preflights every selected skill, source, and destination before writing;\n"
            "never overwrites existing targets; --dry-run writes no files."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--host",
        required=True,
        choices=HOSTS,
        help="Target host: codex, claude, or copilot",
    )
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument(
        "--project-dir",
        dest="project_dir",
        default=None,
        metavar="PATH",
        help="Install into the project's documented skill directory under PATH",
    )
    scope.add_argument(
        "--user",
        action="store_true",
        help="Install into the user-wide documented skill directory under the home directory",
    )
    parser.add_argument(
        "--skill",
        dest="skills",
        action="append",
        default=None,
        metavar="NAME",
        help=f"Skill to install (repeatable); default: all of {', '.join(DEFAULT_EXPECTED_SKILLS)}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preflight and report what would be installed without writing any files",
    )
    return parser.parse_args(argv)


def populate_reserved_dir(staged_dir: Path, dest_dir: Path) -> None:
    """
    Populate the reserved (newly created, empty) destination directory from
    the validated staged copy, moving each staged entry individually. The
    reserved root itself is never replaced; a failure midway leaves a
    clearly reportable partial destination instead of clobbering anything.
    """
    for entry in sorted(staged_dir.iterdir()):
        os.rename(entry, dest_dir / entry.name)


def report_already_installed(installed: list[str], stderr) -> None:
    """Report exactly which skills were already moved into place before a failure."""
    if installed:
        stderr.write(
            "Already installed before this failure (left in place, not deleted): "
            + ", ".join(installed)
            + "\n"
        )
    else:
        stderr.write("No skills had been installed yet when this failure occurred.\n")


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)

    selected = list(dict.fromkeys(args.skills)) if args.skills else list(DEFAULT_EXPECTED_SKILLS)
    base, skills_root = destination_root(args.host, args.project_dir, args.user)

    if not SOURCE_ROOT.is_dir():
        sys.stderr.write(f"ERROR: Source skills directory not found: {SOURCE_ROOT}\n")
        return 1

    # Preflight every selected name, source directory, and destination before writing.
    plan: list[tuple[str, Path, Path]] = []
    errors: list[str] = []
    for name in selected:
        source_dir, dest_dir, skill_errors = preflight_skill(name, SOURCE_ROOT, base, skills_root)
        errors.extend(skill_errors)
        if not skill_errors and source_dir is not None and dest_dir is not None:
            plan.append((name, source_dir, dest_dir))

    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1

    scope_label = "user-wide" if args.user else f"project ({base})"
    print(f"Host: {args.host} | Scope: {scope_label} | Destination: {skills_root}")
    print(f"Source root: {SOURCE_ROOT}")

    if args.dry_run:
        for name, source_dir, dest_dir in plan:
            print(f"DRY-RUN: would copy {source_dir} -> {dest_dir}")
        print(f"DRY-RUN: {len(plan)} skill(s) would be installed; no files written.")
        return 0

    # The explicit scope base must be an existing directory; staging happens
    # under it so staged copies and final destinations share one filesystem.
    if not base.is_dir():
        sys.stderr.write(f"ERROR: Scope base directory does not exist: {base}\n")
        return 1

    installed: list[str] = []
    try:
        with tempfile.TemporaryDirectory(prefix=".install-skills-staging-", dir=base) as staging_str:
            staging = Path(staging_str)

            # Stage every selected skill and validate each staged copy before
            # any final destination is created. On any error, return nonzero;
            # TemporaryDirectory cleanup removes the staging area, leaving no
            # final skill folders behind.
            for name, source_dir, dest_dir in plan:
                staged_dir = staging / name
                try:
                    shutil.copytree(source_dir, staged_dir)
                except OSError as exc:
                    sys.stderr.write(
                        f"ERROR: failed to stage copy of '{name}' from {source_dir}: {exc}\n"
                    )
                    return 1
                staged_errors = validate_skill_dir(staged_dir)
                if staged_errors:
                    for err in staged_errors:
                        sys.stderr.write(
                            f"ERROR: staged copy of '{name}' failed validation: {err}\n"
                        )
                    return 1
                print(f"Staged {name}: copy validated in staging area")

            # All staged copies are valid. Recheck the skills_root path for
            # symlinked components BEFORE creating it: a host path component
            # may have become a symlink since preflight, and mkdir would
            # follow it and create directories outside the requested scope.
            symlinked = first_symlinked_component(base, skills_root)
            if symlinked is not None:
                sys.stderr.write(
                    f"ERROR: destination path traverses a symlink (rejected): {symlinked}\n"
                )
                return 1
            skills_root.mkdir(parents=True, exist_ok=True)
            # Recheck symlinked components and lexists before reserving every
            # final destination, then reserve it with an exclusive os.mkdir.
            # os.mkdir raises FileExistsError on every platform if the
            # destination exists or appears in the gap; os.rename alone cannot
            # be used for the final step because POSIX silently replaces an
            # empty destination directory instead of failing.
            for name, source_dir, dest_dir in plan:
                if os.path.lexists(dest_dir):
                    sys.stderr.write(
                        f"ERROR: destination appeared during install (refusing to overwrite): {dest_dir}\n"
                    )
                    report_already_installed(installed, sys.stderr)
                    return 1
                symlinked = first_symlinked_component(base, dest_dir)
                if symlinked is not None:
                    sys.stderr.write(
                        f"ERROR: destination path traverses a symlink (rejected): {symlinked}\n"
                    )
                    report_already_installed(installed, sys.stderr)
                    return 1
                try:
                    os.mkdir(dest_dir)
                except FileExistsError:
                    sys.stderr.write(
                        f"ERROR: destination appeared during install (refusing to overwrite): {dest_dir}\n"
                    )
                    report_already_installed(installed, sys.stderr)
                    return 1
                except OSError as exc:
                    sys.stderr.write(
                        f"ERROR: failed to reserve destination {dest_dir}: {exc}\n"
                    )
                    report_already_installed(installed, sys.stderr)
                    return 1
                # Populate the reserved directory from the validated staged
                # copy without replacing the reserved root.
                try:
                    populate_reserved_dir(staging / name, dest_dir)
                except OSError as exc:
                    sys.stderr.write(
                        f"ERROR: failed to populate reserved destination {dest_dir} "
                        f"from the validated staged copy of '{name}': {exc}\n"
                        f"ERROR: partial install may remain at {dest_dir}; "
                        "it is reported here and never deleted automatically\n"
                    )
                    report_already_installed(installed, sys.stderr)
                    return 1
                installed.append(name)
                print(f"Installed {name}: {source_dir} -> {dest_dir} (validated)")
    except OSError as exc:
        sys.stderr.write(f"ERROR: filesystem error during install: {exc}\n")
        report_already_installed(installed, sys.stderr)
        return 1

    print(f"Installed {len(installed)} skill(s) into {skills_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
