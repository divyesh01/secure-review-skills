#!/usr/bin/env python3
"""
Paired Evaluation Runner for Secure Review Skills.

Runs a comparative evaluation between a baseline (no project skills) and a
target-skill arm (project skills installed) using the same synthetic fixture
and task prompt. Designed to isolate the effect of the four target skills.

Key isolation guarantees:
- Never mutates user's global skill directories (~/.agents/skills/, ~/.claude/skills/, etc.)
- Uses fresh temporary workspaces for each arm
- Baseline arm verifies target skills are ABSENT in all relevant user-level
  and project-level locations before execution (fail-closed)
- Target arm installs ONLY the four target skills into its project workspace
- Both arms share the same user-level skill environment (disclosed limitation)
- Codex CLI invoked read-only (--sandbox read-only)
- Dry-run by default; --execute required to actually run Codex CLI

If reliable isolation cannot be established (e.g., user-level target skills
present and cannot be disabled via Codex CLI flags), the runner reports the
blocker and exits non-zero without executing Codex.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Sequence

# Add scripts directory to path for imports
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import install_skills
from validate_skills import DEFAULT_EXPECTED_SKILLS

REPO_ROOT = SCRIPTS_DIR.parent
SOURCE_ROOT = REPO_ROOT / "skills"
EVALS_DIR = REPO_ROOT / "evals"
FIXTURES_DIR = EVALS_DIR / "fixtures"
TASK_PROMPT_TEMPLATE = EVALS_DIR / "task-prompt-template.md"

# The four target skill names (must match DEFAULT_EXPECTED_SKILLS)
TARGET_SKILLS = tuple(DEFAULT_EXPECTED_SKILLS)

# Project-level skill locations per host (relative to project root)
# Only "codex" is supported for runtime evaluation. Other hosts (claude, copilot)
# are documented as a release gate — their skill paths are defined for reference
# but the runner invokes `codex exec` exclusively.
PROJECT_SKILLS_LOCATIONS = {
    "codex": [".agents", "skills"],
    # "claude": [".claude", "skills"],   # Release gate: not yet supported for execution
    # "copilot": [".github", "skills"],  # Release gate: not yet supported for execution
}


def get_user_skills_locations(host: str) -> list[Path]:
    """Get user-level skill locations for a host, evaluating Path.home() at call time.

    Only "codex" host is supported for runtime evaluation. Other hosts are a release gate.
    For Codex, also checks CODEX_HOME environment variable if set (defaults to ~/.codex).
    Never mutates or writes to these directories; read-only checks only.
    """
    if host != "codex":
        # Other hosts (claude, copilot) are not supported for execution — release gate.
        # Return empty list; checks will pass vacuously but execution will not proceed.
        return []

    home = Path.home()
    locations = []
    locations.append(home / ".agents" / "skills")
    # Codex also supports CODEX_HOME (default ~/.codex) for config and skills
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        codex_home_path = Path(codex_home).expanduser()
        locations.append(codex_home_path / "skills")
    else:
        # Default CODEX_HOME location
        locations.append(home / ".codex" / "skills")

    # Deduplicate while preserving order
    seen = set()
    unique_locations = []
    for loc in locations:
        if loc not in seen:
            seen.add(loc)
            unique_locations.append(loc)
    return unique_locations


@dataclass
class RunMetadata:
    """Metadata captured for each evaluation run."""
    arm: str  # "baseline" or "target"
    fixture: str
    workspace: str
    codex_version: str
    codex_cmd: list[str]
    exit_code: int | None
    stdout_path: str
    stderr_path: str
    duration_seconds: float
    timestamp: str
    skills_present_baseline_check: dict[str, bool] | None = None
    skills_present_target_check: dict[str, bool] | None = None
    isolation_limitation: str | None = None


@dataclass
class EvaluationResult:
    """Complete result of a paired evaluation."""
    fixture: str
    dry_run: bool
    executed: bool
    baseline: RunMetadata | None
    target: RunMetadata | None
    blocker: str | None
    metadata_path: str


def load_task_prompt(fixture_path: Path) -> str:
    """Load the task prompt template and substitute the fixture path."""
    template = TASK_PROMPT_TEMPLATE.read_text(encoding="utf-8")
    # The template uses {{FIXTURE_PATH}} placeholder
    prompt = template.replace("{{FIXTURE_PATH}}", str(fixture_path))
    return prompt


def get_codex_version() -> str:
    """Get the Codex CLI version."""
    try:
        result = subprocess.run(
            ["codex", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def check_user_level_skills_absent(host: str) -> tuple[bool, dict[str, bool], str | None]:
    """
    Verify that NONE of the four target skills exist in user-level skill directories.

    Returns (all_absent, per_skill_status, limitation_message).
    Fail-closed: if ANY target skill is found in user-level location, returns False.
    """
    user_locations = get_user_skills_locations(host)
    if not user_locations:
        return True, {}, None

    all_absent = True
    per_skill_status = {}
    found_locations = []

    for skill_name in TARGET_SKILLS:
        skill_found_anywhere = False
        for loc in user_locations:
            skill_path = loc / skill_name
            if skill_path.exists():
                skill_found_anywhere = True
                all_absent = False
                found_locations.append(f"{skill_name} at {skill_path}")
        per_skill_status[skill_name] = not skill_found_anywhere

    limitation = None
    if not all_absent:
        limitation = (
            f"FAIL-CLOSED: Target skills found in user-level directories: "
            f"{'; '.join(found_locations)}. "
            f"Codex CLI has no flag to disable user skills. "
            f"Cannot establish reliable baseline isolation. "
            f"Remove these skills from user directories or acknowledge as limitation."
        )

    return all_absent, per_skill_status, limitation


def check_project_skills_absent(project_dir: Path, host: str) -> tuple[bool, dict[str, bool]]:
    """Verify that NONE of the four target skills exist in the project's skill directory."""
    parts = PROJECT_SKILLS_LOCATIONS.get(host, [])
    if not parts:
        return True, {}

    skills_root = project_dir.joinpath(*parts)
    per_skill_status = {}
    all_absent = True

    for skill_name in TARGET_SKILLS:
        skill_path = skills_root / skill_name
        absent = not skill_path.exists()
        per_skill_status[skill_name] = absent
        if not absent:
            all_absent = False

    return all_absent, per_skill_status


def install_target_skills(project_dir: Path, host: str) -> tuple[bool, str | None]:
    """
    Install the four target skills into the project's skill directory.
    Returns (success, error_message).
    """
    try:
        # Capture stderr from install_skills.main
        stderr_buffer = io.StringIO()
        with contextlib.redirect_stderr(stderr_buffer):
            code = install_skills.main([
                "--host", host,
                "--project-dir", str(project_dir),
                # Install all four target skills
                *[arg for skill in TARGET_SKILLS for arg in ("--skill", skill)]
            ])
        stderr_output = stderr_buffer.getvalue()
        if code != 0:
            return False, stderr_output.strip() or f"install_skills.py exited with code {code}"
        return True, None
    except Exception as e:
        return False, f"install_skills.py raised exception: {e}"


def run_codex_readonly(
    workspace: Path,
    prompt: str,
) -> tuple[int, str, str]:
    """
    Run Codex CLI in read-only mode with the given prompt.
    Returns (exit_code, stdout, stderr).
    Always uses --sandbox read-only; callers cannot override this security property.
    """
    cmd = [
        "codex", "exec",
        "--sandbox", "read-only",
        "-C", str(workspace),
        "--json",  # Machine-readable output
        prompt,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=180,  # 3 minute timeout per run
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT: Codex execution exceeded 180 seconds"
    except Exception as e:
        return -1, "", f"EXCEPTION: {e}"


def write_output_files(
    output_dir: Path,
    arm: str,
    stdout: str,
    stderr: str,
    metadata: RunMetadata,
) -> tuple[Path, Path, Path]:
    """Write stdout, stderr, and metadata to files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = output_dir / f"{arm}_stdout.txt"
    stderr_path = output_dir / f"{arm}_stderr.txt"
    metadata_path = output_dir / f"{arm}_metadata.json"

    stdout_path.write_text(stdout, encoding="utf-8")
    stderr_path.write_text(stderr, encoding="utf-8")
    metadata_path.write_text(json.dumps(asdict(metadata), indent=2), encoding="utf-8")

    return stdout_path, stderr_path, metadata_path


def get_default_output_dir(repo_root: Path) -> Path:
    """Get the default output directory for evaluation results (repo-relative, not tracked)."""
    return repo_root / "evals" / "results"


def create_unique_run_dir(output_root: Path) -> Path:
    """
    Create a unique per-invocation run directory under output_root.
    Uses timestamp + random hex for collision safety even within same second/process.
    Retries on FileExistsError to guarantee exclusivity.
    """
    import secrets
    max_attempts = 10
    for _ in range(max_attempts):
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        random_suffix = secrets.token_hex(4)  # 8 hex chars = 32 bits entropy
        run_dir_name = f"run_{timestamp}_{random_suffix}"
        run_dir = output_root / run_dir_name
        try:
            run_dir.mkdir(parents=True, exist_ok=False)
            return run_dir
        except FileExistsError:
            continue
    raise RuntimeError(f"Failed to create unique run directory after {max_attempts} attempts")


def run_arm(
    arm_name: str,
    workspace: Path,
    fixture_path: Path,
    prompt: str,
    codex_version: str,
    dry_run: bool,
    run_output_dir: Path,
    baseline_skills_check: dict[str, bool] | None = None,
    target_skills_check: dict[str, bool] | None = None,
    isolation_limitation: str | None = None,
) -> RunMetadata:
    """Run a single evaluation arm (baseline or target)."""
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    start_time = time.time()

    if dry_run:
        # Dry-run: don't actually execute Codex, just simulate
        exit_code = 0
        stdout = f"[DRY-RUN] Would run Codex CLI in {workspace} with fixture {fixture_path}"
        stderr = ""
        duration = time.time() - start_time
    else:
        exit_code, stdout, stderr = run_codex_readonly(workspace, prompt)
        duration = time.time() - start_time

    # run_output_dir is the per-arm directory within the unique run directory
    run_output_dir.mkdir(parents=True, exist_ok=True)

    # Pre-create metadata with placeholder paths, then write files and update
    metadata = RunMetadata(
        arm=arm_name,
        fixture=str(fixture_path),
        workspace=str(workspace),
        codex_version=codex_version,
        codex_cmd=["codex", "exec", "--sandbox", "read-only", "-C", str(workspace), "--json", "<prompt>"],
        exit_code=exit_code,
        stdout_path="",  # Will be filled after write
        stderr_path="",  # Will be filled after write
        duration_seconds=duration,
        timestamp=timestamp,
        skills_present_baseline_check=baseline_skills_check,
        skills_present_target_check=target_skills_check,
        isolation_limitation=isolation_limitation,
    )

    stdout_path, stderr_path, metadata_path = write_output_files(
        run_output_dir, arm_name, stdout, stderr, metadata
    )

    # Update metadata with actual paths
    metadata.stdout_path = str(stdout_path)
    metadata.stderr_path = str(stderr_path)

    return metadata


def find_fixture(fixture_name: str) -> Path | None:
    """Find a fixture by name (directory name or route.py path)."""
    # Try as directory name first
    fixture_dir = FIXTURES_DIR / fixture_name
    if fixture_dir.is_dir():
        # Look for route.py or the main file
        route_py = fixture_dir / "route.py"
        if route_py.exists():
            return route_py
        # Return directory for multi-file fixtures
        return fixture_dir

    # Try as relative path from repo root
    as_path = REPO_ROOT / fixture_name
    if as_path.exists():
        return as_path

    return None


def list_available_fixtures() -> list[str]:
    """List all available fixture names."""
    fixtures = []
    for entry in FIXTURES_DIR.iterdir():
        if entry.is_dir() and not entry.name.startswith("."):
            fixtures.append(entry.name)
    return sorted(fixtures)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run paired evaluation: baseline (no project skills) vs target (project skills installed).\n"
            "Dry-run by default; use --execute to actually run Codex CLI.\n"
            "Never mutates user's global skill directories."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--fixture",
        required=True,
        help=f"Fixture name or path (available: {', '.join(list_available_fixtures())})",
    )
    parser.add_argument(
        "--host",
        default="codex",
        choices=["codex"],
        help="Target host for skill installation paths (only 'codex' supported for execution; other hosts are a release gate)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Simulate everything without running Codex CLI (default)",
    )
    mode.add_argument(
        "--execute",
        action="store_true",
        default=False,
        help="Actually execute Codex CLI (requires --execute flag explicitly)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to write aggregated results (default: evals/results)",
    )
    args = parser.parse_args(argv)

    # Determine if we're executing or dry-running
    # Default is dry-run (True) unless --execute is explicitly passed
    dry_run = not args.execute

    # Find the fixture
    fixture_path = find_fixture(args.fixture)
    if fixture_path is None:
        sys.stderr.write(f"ERROR: Fixture not found: {args.fixture}\n")
        sys.stderr.write(f"Available fixtures: {', '.join(list_available_fixtures())}\n")
        return 1

    # Load task prompt
    prompt = load_task_prompt(fixture_path)

    # Get Codex version
    codex_version = get_codex_version()

    # Create a temporary workspace root for this evaluation
    with tempfile.TemporaryDirectory(prefix="paired-eval-") as tmp_root:
        tmp_path = Path(tmp_root)

        # Create baseline workspace (clean, no project skills)
        baseline_ws = tmp_path / "baseline"
        baseline_ws.mkdir()

        # Create target workspace (will have project skills installed)
        target_ws = tmp_path / "target"
        target_ws.mkdir()

        # Copy fixture files to both workspaces (if fixture is a directory, copy all)
        def copy_fixture_to_ws(src: Path, dst: Path):
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

        # Determine fixture source root for copying
        fixture_src = fixture_path if fixture_path.is_dir() else fixture_path.parent
        copy_fixture_to_ws(fixture_src, baseline_ws / "fixture")
        copy_fixture_to_ws(fixture_src, target_ws / "fixture")

        # Adjust prompt to point to the copied fixture in each workspace
        baseline_fixture = baseline_ws / "fixture" / (fixture_path.name if fixture_path.is_file() else "")
        target_fixture = target_ws / "fixture" / (fixture_path.name if fixture_path.is_file() else "")
        baseline_prompt = prompt.replace(str(fixture_path), str(baseline_fixture))
        target_prompt = prompt.replace(str(fixture_path), str(target_fixture))

        # ========== BASELINE ARM CHECKS ==========
        # 1. Check user-level skills are absent (fail-closed)
        user_absent, user_per_skill, user_limitation = check_user_level_skills_absent(args.host)

        # 2. Check project-level skills are absent in baseline workspace
        baseline_proj_absent, baseline_proj_per_skill = check_project_skills_absent(baseline_ws, args.host)

        # 3. Check project-level skills are absent in target workspace (before install)
        target_proj_absent_before, target_proj_per_skill_before = check_project_skills_absent(target_ws, args.host)

        # Combine baseline checks
        baseline_checks = {
            "user_level": user_per_skill,
            "baseline_project": baseline_proj_per_skill,
            "target_project_before": target_proj_per_skill_before,
        }

        all_baseline_checks_pass = user_absent and baseline_proj_absent and target_proj_absent_before

        # ========== TARGET ARM SETUP ==========
        # Install target skills into target workspace
        target_install_ok = True
        target_install_error = None
        target_proj_per_skill_after = {}

        if all_baseline_checks_pass:
            target_install_ok, target_install_error = install_target_skills(target_ws, args.host)
            if target_install_ok:
                # Verify installation
                _, target_proj_per_skill_after = check_project_skills_absent(target_ws, args.host)
                # Invert: we want them PRESENT now
                target_proj_per_skill_after = {k: not v for k, v in target_proj_per_skill_after.items()}
            else:
                all_baseline_checks_pass = False  # Treat as blocker

        # Determine final blocker
        blocker = None
        if user_limitation:
            blocker = user_limitation
        elif not target_install_ok:
            blocker = f"Target skill installation failed: {target_install_error}"
        elif not all_baseline_checks_pass and not user_limitation:
            blocker = "Baseline skill absence checks failed (see metadata)"

        # ========== EXECUTE ARMS ==========
        # Determine output root directory early (persistent, outside temp workspace)
        output_root = Path(args.output_dir) if args.output_dir else get_default_output_dir(REPO_ROOT)
        output_root.mkdir(parents=True, exist_ok=True)

        # Create unique per-invocation run directory (collision-safe)
        run_dir = create_unique_run_dir(output_root)

        baseline_metadata = None
        target_metadata = None

        if not dry_run and blocker is None:
            # Run baseline arm
            baseline_metadata = run_arm(
                "baseline", baseline_ws, baseline_fixture, baseline_prompt,
                codex_version, dry_run, run_dir / "baseline",
                baseline_skills_check={**user_per_skill, **baseline_proj_per_skill},
                isolation_limitation=user_limitation,
            )

            # Run target arm
            target_metadata = run_arm(
                "target", target_ws, target_fixture, target_prompt,
                codex_version, dry_run, run_dir / "target",
                target_skills_check=target_proj_per_skill_after,
                isolation_limitation=user_limitation,
            )
        elif dry_run:
            # Dry-run: create metadata without executing
            baseline_metadata = run_arm(
                "baseline", baseline_ws, baseline_fixture, baseline_prompt,
                codex_version, dry_run, run_dir / "baseline",
                baseline_skills_check={**user_per_skill, **baseline_proj_per_skill},
                isolation_limitation=user_limitation,
            )
            target_metadata = run_arm(
                "target", target_ws, target_fixture, target_prompt,
                codex_version, dry_run, run_dir / "target",
                target_skills_check=target_proj_per_skill_after,
                isolation_limitation=user_limitation,
            )

        # ========== AGGREGATE RESULTS ==========
        result = EvaluationResult(
            fixture=args.fixture,
            dry_run=dry_run,
            executed=not dry_run and blocker is None,
            baseline=baseline_metadata,
            target=target_metadata,
            blocker=blocker,
            metadata_path="",  # Will be set after writing
        )

        # Write aggregated results inside the run directory
        result_path = run_dir / f"paired_eval_{args.fixture.replace('/', '_')}_{time.strftime('%Y%m%d_%H%M%S')}.json"
        result.metadata_path = str(result_path)

        # Convert to serializable dict
        result_dict = {
            "fixture": result.fixture,
            "dry_run": result.dry_run,
            "executed": result.executed,
            "blocker": result.blocker,
            "codex_version": codex_version,
            "host": args.host,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "baseline": asdict(result.baseline) if result.baseline else None,
            "target": asdict(result.target) if result.target else None,
        }

        result_path.write_text(json.dumps(result_dict, indent=2), encoding="utf-8")

        # Print summary
        print(f"=== Paired Evaluation Summary ===")
        print(f"Fixture: {args.fixture}")
        print(f"Host: {args.host}")
        print(f"Codex Version: {codex_version}")
        print(f"Mode: {'DRY-RUN' if dry_run else 'EXECUTE'}")
        print(f"Run directory: {run_dir}")
        print(f"Aggregated results: {result_path}")
        print()
        print(f"Baseline Checks:")
        print(f"  User-level skills absent: {'PASS' if user_absent else 'FAIL'}")
        for skill, absent in user_per_skill.items():
            print(f"    {skill}: {'ABSENT' if absent else 'PRESENT (BLOCKER)'}")
        print(f"  Baseline project skills absent: {'PASS' if baseline_proj_absent else 'FAIL'}")
        print(f"  Target project skills absent (pre-install): {'PASS' if target_proj_absent_before else 'FAIL'}")
        print()
        if target_install_ok:
            print(f"Target Skill Installation: SUCCESS")
            for skill, present in target_proj_per_skill_after.items():
                print(f"  {skill}: {'INSTALLED' if present else 'MISSING'}")
        else:
            print(f"Target Skill Installation: FAILED - {target_install_error}")
        print()

        if blocker:
            print(f"BLOCKER: {blocker}")
            print("No Codex execution performed. Isolation cannot be guaranteed.")
            return 1

        if dry_run:
            print("DRY-RUN complete. Use --execute to run actual Codex CLI evaluation.")
            return 0

        print("Execution complete. Manual scoring required per evals/rubric.md.")
        print(f"Outputs captured in {run_dir}/baseline/ and {run_dir}/target/")
        return 0


if __name__ == "__main__":
    sys.exit(main())
