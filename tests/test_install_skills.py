#!/usr/bin/env python3
"""
Unit tests for scripts/install_skills.py.

Covers:
- All 3 host path maps (codex, claude, copilot) in both project and user scope
- Four-skill default install, with every copied skill re-validated via validate_skill_dir
- Repeated selective --skill flags (deduplicated subset install)
- Unknown skill name: exit 1 with no writes
- --dry-run: exit 0 with no writes
- Existing destination refused: sentinel untouched, other selected skills not installed
- Destination path traversing a symlink refused (skipped if the platform cannot create symlinks)
- Symlinked-path detection ordering: the check on skills_root runs before any skills_root
  creation (deterministic mock-based test; no real symlink required)
- CLI invocation from a cwd outside the repository checkout (subprocess)
- Injected staged-copy validation failure: CLI reports no success, explains the
  failure on stderr, and no final skill destination remains (staging cleanup)
- Injected copy-stage error: CLI returns nonzero and no final destinations remain
- Injected mid-populate failure: CLI returns nonzero, reports the exact partial
  destination and exactly which skills are already installed; pre-existing user
  data is never deleted or overwritten
- Deterministic race simulation: an empty destination appearing after preflight
  but before the exclusive final reservation fails the install (no overwrite)
  and the empty destination remains intact
- --check mode: reports MISSING / OK / STALE / INVALID per skill, writes nothing,
  exits 0 only when every requested skill is installed, valid, and identical to
  the repository source; --check and --dry-run are mutually exclusive

All tests construct temporary directories and never alter the repository's own
skills/ directory or execute installed content.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Add scripts directory to sys.path to allow importing install_skills
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import install_skills  # noqa: E402
from validate_skills import DEFAULT_EXPECTED_SKILLS, validate_skill_dir  # noqa: E402

REPO_ROOT = SCRIPTS_DIR.parent
INSTALL_SCRIPT = SCRIPTS_DIR / "install_skills.py"

# Explicit expected destination subpaths per host and scope (README.md table).
EXPECTED_PROJECT_SUBDIR = {
    "codex": (".agents", "skills"),
    "claude": (".claude", "skills"),
    "copilot": (".github", "skills"),
}
EXPECTED_USER_SUBDIR = {
    "codex": (".agents", "skills"),
    "claude": (".claude", "skills"),
    "copilot": (".copilot", "skills"),
}


def run_main(argv: list[str]) -> tuple[int, str, str]:
    """Run install_skills.main in-process, capturing exit code, stdout, stderr."""
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
        code = install_skills.main(argv)
    return code, stdout_buffer.getvalue(), stderr_buffer.getvalue()


class TestHostPathMaps(unittest.TestCase):
    """All 3 host path maps in project and user scope install to the documented paths."""

    def test_project_scope_all_hosts(self) -> None:
        for host, parts in EXPECTED_PROJECT_SUBDIR.items():
            with self.subTest(host=host, scope="project"), tempfile.TemporaryDirectory() as tmp:
                project_dir = Path(tmp) / "my-project"
                project_dir.mkdir()
                code, stdout, stderr = run_main(
                    ["--host", host, "--project-dir", str(project_dir)]
                )
                self.assertEqual(code, 0, msg=f"stderr: {stderr}")
                skills_root = project_dir.joinpath(*parts)
                self.assertTrue(skills_root.is_dir(), msg=f"missing {skills_root}")
                for name in DEFAULT_EXPECTED_SKILLS:
                    dest = skills_root / name
                    self.assertTrue(dest.is_dir(), msg=f"missing {dest}")
                    self.assertEqual(
                        validate_skill_dir(dest),
                        [],
                        msg=f"installed copy of {name} failed validation",
                    )
                self.assertIn(f"Installed {len(DEFAULT_EXPECTED_SKILLS)} skill(s)", stdout)

    def test_user_scope_all_hosts(self) -> None:
        for host, parts in EXPECTED_USER_SUBDIR.items():
            with self.subTest(host=host, scope="user"), tempfile.TemporaryDirectory() as tmp:
                fake_home = Path(tmp) / "home"
                fake_home.mkdir()
                with mock.patch.object(Path, "home", return_value=fake_home):
                    code, stdout, stderr = run_main(["--host", host, "--user"])
                self.assertEqual(code, 0, msg=f"stderr: {stderr}")
                skills_root = fake_home.joinpath(*parts)
                self.assertTrue(skills_root.is_dir(), msg=f"missing {skills_root}")
                for name in DEFAULT_EXPECTED_SKILLS:
                    dest = skills_root / name
                    self.assertTrue(dest.is_dir(), msg=f"missing {dest}")
                    self.assertEqual(validate_skill_dir(dest), [])
                self.assertIn("user-wide", stdout)


class TestSelection(unittest.TestCase):
    """Default four-skill install and repeated selective --skill flags."""

    def test_default_installs_all_four_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(["--host", "codex", "--project-dir", str(project_dir)])
            self.assertEqual(code, 0, msg=stderr)
            skills_root = project_dir / ".agents" / "skills"
            installed = sorted(p.name for p in skills_root.iterdir() if p.is_dir())
            self.assertEqual(installed, sorted(DEFAULT_EXPECTED_SKILLS))
            self.assertEqual(len(DEFAULT_EXPECTED_SKILLS), 4)
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertEqual(validate_skill_dir(skills_root / name), [])

    def test_repeated_selective_skill_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, stdout, stderr = run_main(
                [
                    "--host", "claude", "--project-dir", str(project_dir),
                    "--skill", "authorization-review",
                    "--skill", "authorization-review",
                    "--skill", "api-threat-model",
                ]
            )
            self.assertEqual(code, 0, msg=stderr)
            skills_root = project_dir / ".claude" / "skills"
            installed = sorted(p.name for p in skills_root.iterdir() if p.is_dir())
            self.assertEqual(installed, ["api-threat-model", "authorization-review"])
            self.assertIn("Installed 2 skill(s)", stdout)
            for name in installed:
                self.assertEqual(validate_skill_dir(skills_root / name), [])


class TestRefusals(unittest.TestCase):
    """Unknown names, dry-run, existing targets, and symlinked targets write nothing."""

    def test_unknown_skill_name_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, stdout, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--skill", "no-such-skill"]
            )
            self.assertEqual(code, 1)
            self.assertIn("Unknown skill 'no-such-skill'", stderr)
            self.assertNotIn("Installed", stdout)
            skills_root = project_dir / ".agents" / "skills"
            self.assertFalse(skills_root.exists(), "no destination tree may be created")

    def test_dry_run_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, stdout, stderr = run_main(
                ["--host", "copilot", "--project-dir", str(project_dir), "--dry-run"]
            )
            self.assertEqual(code, 0, msg=stderr)
            self.assertIn("DRY-RUN", stdout)
            self.assertIn("no files written", stdout)
            self.assertEqual(len(DEFAULT_EXPECTED_SKILLS), 4)
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertIn(f"would copy", stdout)
            skills_root = project_dir / ".github" / "skills"
            self.assertFalse(skills_root.exists(), "dry-run must not create destinations")

    def test_existing_target_refused_and_sentinel_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            skills_root = project_dir / ".claude" / "skills"
            existing = skills_root / "authorization-review"
            existing.mkdir(parents=True)
            sentinel = existing / "SENTINEL.txt"
            sentinel.write_text("do-not-touch", encoding="utf-8")

            code, stdout, stderr = run_main(
                [
                    "--host", "claude", "--project-dir", str(project_dir),
                    "--skill", "authorization-review",
                    "--skill", "api-threat-model",
                ]
            )
            self.assertEqual(code, 1)
            self.assertIn("refusing to overwrite", stderr)
            self.assertNotIn("Installed", stdout)
            # Sentinel content and existing target are unaltered
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "do-not-touch")
            self.assertTrue(existing.is_dir())
            # No other selected skill was installed (preflight rejects before any write)
            self.assertFalse((skills_root / "api-threat-model").exists())

    def test_symlinked_destination_path_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            real_dir = tmp_path / "elsewhere"
            real_dir.mkdir()
            linked = project_dir / ".claude"
            try:
                project_dir.mkdir()
                os.symlink(real_dir, linked)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"platform cannot create symlinks: {exc}")

            code, stdout, stderr = run_main(
                ["--host", "claude", "--project-dir", str(project_dir)]
            )
            self.assertEqual(code, 1)
            self.assertIn("symlink", stderr.lower())
            self.assertNotIn("Installed", stdout)
            # Nothing was written through the symlink into the real directory
            self.assertEqual(list(real_dir.iterdir()), [])

    def test_symlink_check_runs_before_skills_root_creation(self) -> None:
        """Deterministic (mock-based, no real symlink needed): if a host path
        component becomes a symlink after preflight, the symlinked-path check
        must reject before skills_root.mkdir runs, so no directory can be
        created through the symlink outside the requested project."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            skills_root = project_dir / ".agents" / "skills"
            sentinel = project_dir / ".agents"

            events: list[str] = []
            real_mkdir = Path.mkdir

            def tracking_mkdir(self: Path, *args: object, **kwargs: object) -> None:
                if self == skills_root or skills_root in self.parents:
                    events.append(f"mkdir:{self}")
                real_mkdir(self, *args, **kwargs)

            def fake_first_symlinked(base: Path, leaf: Path) -> Path | None:
                # Preflight (leaf == skills_root / name) sees no symlink;
                # only the pre-creation check on skills_root itself detects
                # the component that became a symlink after preflight.
                if leaf == skills_root:
                    events.append(f"check:{leaf}")
                    return sentinel
                return None

            with mock.patch.object(
                install_skills, "first_symlinked_component", side_effect=fake_first_symlinked
            ), mock.patch.object(Path, "mkdir", tracking_mkdir):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            self.assertEqual(code, 1)
            self.assertIn("symlink", stderr.lower())
            self.assertNotIn("Installed", stdout)
            # The pre-creation check fired and skills_root was never created
            self.assertIn(f"check:{skills_root}", events)
            self.assertFalse(skills_root.exists(), "no skills_root may be created through a symlink")
            self.assertFalse(
                any(e.startswith("mkdir:") for e in events),
                f"skills_root.mkdir must not run after the symlink check fails: {events}",
            )
            staging_leftovers = [
                p for p in project_dir.iterdir() if p.name.startswith(".install-skills-staging-")
            ]
            self.assertEqual(staging_leftovers, [], "staging area must be cleaned up")

    def test_source_skill_with_symlink_rejected_before_copy(self) -> None:
        """A source skill containing a symlink must be rejected in preflight,
        before any copytree or validation reads linked content."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            outside = tmp_path / "outside"
            outside.mkdir()
            (outside / "private-marker.txt").write_text("secret", encoding="utf-8")

            # Create a source skill with a symlink pointing outside the repo
            source_root = tmp_path / "skills"
            source_root.mkdir()
            skill_dir = source_root / "authorization-review"
            skill_dir.mkdir()
            # Copy the real skill content first
            real_skill = REPO_ROOT / "skills" / "authorization-review"
            shutil.copytree(real_skill, skill_dir, dirs_exist_ok=True)
            # Add a symlink inside the skill
            try:
                os.symlink(outside, skill_dir / "external-data")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"platform cannot create symlinks: {exc}")

            # Run installer with our modified source root
            with mock.patch.object(install_skills, "SOURCE_ROOT", source_root):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "authorization-review"]
                )

            # Must be rejected in preflight
            self.assertEqual(code, 1)
            self.assertIn("symlink", stderr.lower())
            self.assertIn("rejected", stderr.lower())
            self.assertNotIn("Installed", stdout)
            # Outside content must never be copied
            self.assertFalse((project_dir / ".agents" / "skills" / "authorization-review").exists())
            self.assertFalse((project_dir / ".agents" / "skills").exists())

    def test_source_skill_with_windows_junction_rejected(self) -> None:
        """A source skill containing a Windows directory junction must be
        rejected in preflight. Skipped if junction creation is unavailable."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            outside = tmp_path / "outside"
            outside.mkdir()
            (outside / "private-marker.txt").write_text("secret", encoding="utf-8")

            # Check if we can create junctions (Windows only)
            if os.name != "nt" or not (
                hasattr(Path, "is_junction") or hasattr(os.path, "isjunction")
            ):
                self.skipTest("Windows junction creation/inspection unavailable on this platform")

            source_root = tmp_path / "skills"
            source_root.mkdir()
            skill_dir = source_root / "authorization-review"
            skill_dir.mkdir()
            real_skill = REPO_ROOT / "skills" / "authorization-review"
            shutil.copytree(real_skill, skill_dir, dirs_exist_ok=True)

            # Create a junction inside the skill pointing outside
            junction_target = skill_dir / "external-data"
            result = subprocess.run(
                ["cmd.exe", "/c", "mklink", "/J", str(junction_target), str(outside)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                self.skipTest(f"platform cannot create a junction: {result.stderr or result.stdout}")

            # Verify our detection works
            self.assertTrue(install_skills.is_symlink_or_junction(junction_target))

            # Run installer with our modified source root
            with mock.patch.object(install_skills, "SOURCE_ROOT", source_root):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "authorization-review"]
                )

            # Must be rejected in preflight
            self.assertEqual(code, 1)
            self.assertIn("junction", stderr.lower())
            self.assertIn("rejected", stderr.lower())
            self.assertNotIn("Installed", stdout)
            # Outside content must never be copied
            self.assertFalse((project_dir / ".agents" / "skills" / "authorization-review").exists())

    def test_staged_tree_defensive_scan_catches_link(self) -> None:
        """Defensive scan on staged tree catches a link that appeared after
        source scan but before validation (simulated TOCTOU race).

        On Windows, uses a junction injection since copytree with symlinks=True
        preserves ordinary symlinks but still follows junctions. The staged scan
        catches preserved symlinks; a junction introduced after preflight is NOT
        caught because copytree follows it. Existing source scan catches static
        junctions; concurrent junction replacement remains a residual race.
        """
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            outside = tmp_path / "outside"
            outside.mkdir()
            (outside / "private-marker.txt").write_text("secret", encoding="utf-8")

            # Check if we can create junctions (Windows) or symlinks (POSIX)
            can_create_junction = (
                os.name == "nt"
                and (hasattr(Path, "is_junction") or hasattr(os.path, "isjunction"))
            )
            can_create_symlink = True
            try:
                test_link = tmp_path / "test_link"
                test_target = tmp_path / "test_target"
                test_target.mkdir()
                os.symlink(test_target, test_link)
                test_link.unlink()
                test_target.rmdir()
            except (OSError, NotImplementedError):
                can_create_symlink = False

            if not can_create_junction and not can_create_symlink:
                self.skipTest("platform cannot create symlinks or junctions")

            real_copytree = shutil.copytree
            first_skill = DEFAULT_EXPECTED_SKILLS[0]

            def injecting_copytree(src: str, dst: str, **kwargs: object) -> None:
                real_copytree(src, dst, **kwargs)
                if Path(dst).name == first_skill:
                    # Inject a link into the staged copy (simulating TOCTOU)
                    injected_link = Path(dst) / "injected-link"
                    if can_create_junction:
                        result = subprocess.run(
                            ["cmd.exe", "/c", "mklink", "/J", str(injected_link), str(outside)],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        if result.returncode != 0:
                            self.skipTest(f"platform cannot create a junction: {result.stderr or result.stdout}")
                    elif can_create_symlink:
                        try:
                            os.symlink(outside, injected_link)
                        except (OSError, NotImplementedError):
                            self.skipTest("platform cannot create symlinks in staging")

            with mock.patch.object(install_skills.shutil, "copytree", side_effect=injecting_copytree):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            # Must be caught by defensive scan
            self.assertEqual(code, 1)
            self.assertIn("rejected", stderr.lower())
            self.assertNotIn("Installed", stdout)
            self.assertFalse((project_dir / ".agents" / "skills").exists())

    def test_destination_race_guard_windows_junction(self) -> None:
        """Destination race guard: after os.mkdir reserves the destination,
        an attacker could replace it with a Windows junction before population.
        The installer must recheck dest_dir before each rename and abort cleanly,
        leaving the outside target unchanged."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            outside = tmp_path / "outside"
            outside.mkdir()
            (outside / "private-marker.txt").write_text("secret", encoding="utf-8")

            # Check if we can create junctions (Windows only)
            if os.name != "nt" or not (
                hasattr(Path, "is_junction") or hasattr(os.path, "isjunction")
            ):
                self.skipTest("Windows junction creation/inspection unavailable on this platform")

            real_mkdir = os.mkdir
            first_skill = DEFAULT_EXPECTED_SKILLS[0]
            dest_dir_path = project_dir / ".agents" / "skills" / first_skill

            def racing_mkdir(path, mode=0o777, *args, **kwargs):
                result = real_mkdir(path, mode, *args, **kwargs)
                # After the first skill's destination directory is created,
                # replace it with a junction to outside.
                if Path(path) == dest_dir_path:
                    # Remove the created directory and create a junction
                    Path(path).rmdir()
                    result_junc = subprocess.run(
                        ["cmd.exe", "/c", "mklink", "/J", str(path), str(outside)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if result_junc.returncode != 0:
                        self.skipTest(f"platform cannot create a junction: {result_junc.stderr or result_junc.stdout}")
                return result

            with mock.patch.object(install_skills.os, "mkdir", side_effect=racing_mkdir):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            # Installer must detect the junction and abort
            self.assertEqual(code, 1)
            self.assertIn("destination path traverses a symlink or junction after reservation", stderr.lower())
            self.assertNotIn("Installed", stdout)
            # Outside target must be unchanged
            self.assertEqual((outside / "private-marker.txt").read_text(encoding="utf-8"), "secret")
            # No skill payload should have been written outside (e.g., no SKILL.md)
            self.assertFalse((outside / "SKILL.md").exists(), "no skill payload written to outside target")
            # The junction intentionally remains at dest_dir; verify it's still a junction
            dest_dir = project_dir / ".agents" / "skills" / first_skill
            self.assertTrue(install_skills.is_symlink_or_junction(dest_dir))
            # Clean up the test-created junction
            try:
                dest_dir.rmdir()
            except OSError:
                pass


class TestInvocation(unittest.TestCase):
    """The CLI works when invoked from a cwd outside the repository checkout."""

    def test_subprocess_from_foreign_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALL_SCRIPT),
                    "--host", "codex",
                    "--project-dir", str(project_dir),
                ],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            skills_root = project_dir / ".agents" / "skills"
            for name in DEFAULT_EXPECTED_SKILLS:
                dest = skills_root / name
                self.assertTrue(dest.is_dir(), msg=f"missing {dest}")
                self.assertEqual(validate_skill_dir(dest), [])
            self.assertIn(f"Installed {len(DEFAULT_EXPECTED_SKILLS)} skill(s)", result.stdout)


class TestFailureInjection(unittest.TestCase):
    """Failures during staging/moving must not report success or leave final destinations."""

    def test_staged_copy_corruption_leaves_no_final_destinations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            real_copytree = shutil.copytree
            first_skill = DEFAULT_EXPECTED_SKILLS[0]

            def corrupting_copytree(src: str, dst: str, **kwargs: object) -> None:
                real_copytree(src, dst, **kwargs)
                # Inject corruption into the staged copy: corrupt its SKILL.md
                if Path(dst).name == first_skill:
                    (Path(dst) / "SKILL.md").write_text("corrupted, no frontmatter", encoding="utf-8")

            with mock.patch.object(install_skills.shutil, "copytree", side_effect=corrupting_copytree):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            # CLI must not report success
            self.assertEqual(code, 1)
            self.assertNotIn("Installed", stdout)
            self.assertIn("failed validation", stderr)

            # No final skill destination may remain: staging failed validation
            # before skills_root was created, and TemporaryDirectory cleanup
            # removed the staging area.
            skills_root = project_dir / ".agents" / "skills"
            self.assertFalse(skills_root.exists(), "no final skills_root may remain after staged corruption")
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertFalse((skills_root / name).exists(), f"{name} must not be installed")
            staging_leftovers = [
                p for p in project_dir.iterdir() if p.name.startswith(".install-skills-staging-")
            ]
            self.assertEqual(staging_leftovers, [], "staging area must be cleaned up")

    def test_copy_stage_error_leaves_no_final_destinations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            def failing_copytree(src: str, dst: str, **kwargs: object) -> None:
                raise OSError("simulated copy-stage failure")

            with mock.patch.object(install_skills.shutil, "copytree", side_effect=failing_copytree):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            self.assertEqual(code, 1)
            self.assertNotIn("Installed", stdout)
            self.assertIn("failed to stage copy", stderr)
            self.assertIn("simulated copy-stage failure", stderr)

            skills_root = project_dir / ".agents" / "skills"
            self.assertFalse(skills_root.exists(), "no final skills_root may remain after copy-stage error")
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertFalse((skills_root / name).exists(), f"{name} must not be installed")
            staging_leftovers = [
                p for p in project_dir.iterdir() if p.name.startswith(".install-skills-staging-")
            ]
            self.assertEqual(staging_leftovers, [], "staging area must be cleaned up")

    def test_mid_populate_failure_reports_partial_dest_and_already_installed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            real_rename = os.rename
            first_skill = DEFAULT_EXPECTED_SKILLS[0]
            second_skill = DEFAULT_EXPECTED_SKILLS[1]

            def failing_rename(src: str, dst: str) -> None:
                # Fail while populating the second skill's reserved directory
                # (rename destinations are dest_dir/<entry>).
                if Path(dst).parent.name == second_skill:
                    raise OSError("simulated populate failure")
                real_rename(src, dst)

            with mock.patch.object(install_skills.os, "rename", side_effect=failing_rename):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            self.assertEqual(code, 1)
            self.assertIn("failed to populate reserved destination", stderr)
            # The exact partial destination is reported clearly
            self.assertIn("partial install may remain at", stderr)
            self.assertIn(str(project_dir / ".agents" / "skills" / second_skill), stderr)
            # Exactly the skills already installed are reported as installed
            self.assertIn("Already installed before this failure", stderr)
            self.assertIn(first_skill, stderr)
            self.assertNotIn(second_skill, stderr.split("Already installed")[1])

            skills_root = project_dir / ".agents" / "skills"
            # The first skill was fully installed before the failure and stays in place
            self.assertTrue((skills_root / first_skill).is_dir())
            self.assertEqual(validate_skill_dir(skills_root / first_skill), [])
            # The second skill's reserved directory exists but is a reported
            # partial (empty) install, never silently deleted or overwritten
            self.assertTrue((skills_root / second_skill).is_dir())
            self.assertEqual(list((skills_root / second_skill).iterdir()), [])
            # Later skills were never reserved or installed
            for name in DEFAULT_EXPECTED_SKILLS[2:]:
                self.assertFalse((skills_root / name).exists(), f"{name} must not be installed")
            staging_leftovers = [
                p for p in project_dir.iterdir() if p.name.startswith(".install-skills-staging-")
            ]
            self.assertEqual(staging_leftovers, [], "staging area must be cleaned up")

    def test_empty_destination_appearing_before_reservation_is_refused_and_intact(self) -> None:
        """Deterministic race simulation: an empty destination directory that
        appears after preflight but before the exclusive final reservation must
        make the command fail without overwriting it, and the empty destination
        must remain intact (POSIX os.rename would silently replace it)."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            skills_root = project_dir / ".agents" / "skills"
            raced_skill = DEFAULT_EXPECTED_SKILLS[0]
            raced_dest = skills_root / raced_skill
            real_mkdir = os.mkdir

            def racing_mkdir(path, mode=0o777, *args, **kwargs):
                # Simulate the race: the destination appears (empty) after
                # preflight but before the exclusive reservation mkdir runs.
                if Path(path).parent == skills_root:
                    real_mkdir(path, mode, *args, **kwargs)
                return real_mkdir(path, mode, *args, **kwargs)

            with mock.patch.object(install_skills.os, "mkdir", side_effect=racing_mkdir):
                code, stdout, stderr = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir)]
                )

            self.assertEqual(code, 1)
            self.assertIn("refusing to overwrite", stderr)
            self.assertIn(str(raced_dest), stderr)
            self.assertNotIn("Installed", stdout)
            self.assertIn("No skills had been installed yet", stderr)
            # The empty destination that appeared in the gap remains intact.
            self.assertTrue(raced_dest.is_dir())
            self.assertEqual(list(raced_dest.iterdir()), [], "empty destination must be untouched")
            # No other skill destination was created.
            for name in DEFAULT_EXPECTED_SKILLS[1:]:
                self.assertFalse((skills_root / name).exists(), f"{name} must not be installed")
            staging_leftovers = [
                p for p in project_dir.iterdir() if p.name.startswith(".install-skills-staging-")
            ]
            self.assertEqual(staging_leftovers, [], "staging area must be cleaned up")


class TestCheckMode(unittest.TestCase):
    """--check inspects a destination, writes nothing, and exits nonzero unless
    every requested skill is installed, valid, and identical to the repo source."""

    def create_junction(self, link: Path, target: Path) -> None:
        if os.name != "nt" or not (
            hasattr(Path, "is_junction") or hasattr(os.path, "isjunction")
        ):
            self.skipTest("Windows junction inspection is unavailable on this platform")
        result = subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.skipTest(f"platform cannot create a junction: {result.stderr or result.stdout}")
        self.assertTrue(install_skills.is_symlink_or_junction(link))

    def test_link_check_detects_reparse_attribute_fallback(self) -> None:
        """Older Python versions still reject Windows reparse points safely."""
        path = Path("mocked-reparse-point")
        with (
            mock.patch.object(Path, "is_symlink", return_value=False),
            mock.patch.object(Path, "is_junction", return_value=False, create=True),
            mock.patch.object(os.path, "isjunction", return_value=False, create=True),
            mock.patch.object(
                Path,
                "lstat",
                return_value=mock.Mock(st_file_attributes=0x400),
            ),
        ):
            self.assertTrue(install_skills.is_symlink_or_junction(path))

    def test_check_on_empty_destination_reports_missing_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, stdout, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 1)
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertIn(f"MISSING  {name}", stdout)
            self.assertIn("Not all requested skills", stdout)
            self.assertFalse((project_dir / ".agents" / "skills").exists(), "--check must not create anything")

    def test_check_after_full_install_reports_ok_and_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(["--host", "codex", "--project-dir", str(project_dir)])
            self.assertEqual(code, 0, msg=stderr)
            code, stdout, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 0, msg=stderr)
            for name in DEFAULT_EXPECTED_SKILLS:
                self.assertIn(f"OK       {name}", stdout)
            self.assertIn("up to date", stdout)

    def test_check_subset_with_skill_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(
                ["--host", "claude", "--project-dir", str(project_dir),
                 "--skill", "authorization-review"]
            )
            self.assertEqual(code, 0, msg=stderr)
            code, stdout, _ = run_main(
                ["--host", "claude", "--project-dir", str(project_dir),
                 "--skill", "authorization-review", "--check"]
            )
            self.assertEqual(code, 0)
            self.assertIn("OK       authorization-review", stdout)
            self.assertNotIn("api-threat-model", stdout)

    def test_check_detects_stale_installed_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(["--host", "codex", "--project-dir", str(project_dir)])
            self.assertEqual(code, 0, msg=stderr)
            installed = project_dir / ".agents" / "skills" / "authorization-review" / "SKILL.md"
            installed.write_text(installed.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            code, stdout, _ = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 1)
            self.assertIn("STALE    authorization-review", stdout)
            # Tampered content was not overwritten by --check
            self.assertIn("# tampered", installed.read_text(encoding="utf-8"))

    def test_check_detects_invalid_installed_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(["--host", "codex", "--project-dir", str(project_dir)])
            self.assertEqual(code, 0, msg=stderr)
            skill_file = project_dir / ".agents" / "skills" / "api-threat-model" / "SKILL.md"
            skill_file.write_text("corrupted, no frontmatter", encoding="utf-8")
            code, stdout, _ = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 1)
            self.assertIn("INVALID  api-threat-model", stdout)
            self.assertIn("failed validation", stdout)

    def test_check_and_dry_run_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            with self.assertRaises(SystemExit) as ctx:
                run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--check", "--dry-run"]
                )
            self.assertEqual(ctx.exception.code, 2)

    def test_refusal_error_points_to_check_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            skills_root = project_dir / ".agents" / "skills"
            (skills_root / "authorization-review").mkdir(parents=True)
            code, _, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir),
                 "--skill", "authorization-review"]
            )
            self.assertEqual(code, 1)
            self.assertIn("refusing to overwrite", stderr)
            self.assertIn("--check", stderr)

    def test_check_detects_symlinked_skills_root(self) -> None:
        """--check must detect when skills_root path traverses a symlink."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            real_skills = tmp_path / "real-skills"
            real_skills.mkdir()
            linked = project_dir / ".agents" / "skills"
            linked.parent.mkdir(parents=True)
            try:
                os.symlink(real_skills, linked)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"platform cannot create symlinks: {exc}")

            # Pre-create a skill in the real location to avoid MISSING noise
            (real_skills / "authorization-review").mkdir(parents=True)
            (real_skills / "authorization-review" / "SKILL.md").write_text(
                "---\nname: authorization-review\ndescription: test\n---\n",
                encoding="utf-8",
            )

            code, stdout, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 1)
            self.assertIn("symlink", stdout.lower())
            self.assertIn("INVALID", stdout)

    def test_check_detects_symlinked_skill_path(self) -> None:
        """--check must detect when an individual skill path traverses a symlink."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project_dir = tmp_path / "proj"
            project_dir.mkdir()
            skills_root = project_dir / ".agents" / "skills"
            skills_root.mkdir(parents=True)

            real_skill = tmp_path / "real-auth"
            real_skill.mkdir()
            (real_skill / "SKILL.md").write_text(
                "---\nname: authorization-review\ndescription: test\n---\n",
                encoding="utf-8",
            )
            linked_skill = skills_root / "authorization-review"
            try:
                os.symlink(real_skill, linked_skill)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"platform cannot create symlinks: {exc}")

            code, stdout, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir), "--check"]
            )
            self.assertEqual(code, 1)
            self.assertIn("symlink", stdout.lower())
            self.assertIn("INVALID  authorization-review", stdout)

    def test_check_rejects_traversal_skill_name_before_inspection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            with (
                mock.patch.object(install_skills, "first_symlinked_component") as symlink_check,
                mock.patch.object(install_skills, "validate_skill_dir") as validator,
                mock.patch.object(install_skills, "dir_fingerprint") as fingerprint,
            ):
                code, stdout, _ = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "..\\..\\outside", "--check"]
                )
            self.assertEqual(code, 1)
            self.assertIn("INVALID", stdout)
            symlink_check.assert_not_called()
            validator.assert_not_called()
            fingerprint.assert_not_called()

    def test_check_symlinked_parent_is_rejected_before_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            fake_link = project_dir / ".agents"
            with (
                mock.patch.object(
                    install_skills,
                    "first_symlinked_component",
                    return_value=fake_link,
                ) as symlink_check,
                mock.patch.object(install_skills, "validate_skill_dir") as validator,
                mock.patch.object(install_skills, "dir_fingerprint") as fingerprint,
            ):
                code, stdout, _ = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "authorization-review", "--check"]
                )
            self.assertEqual(code, 1)
            self.assertIn("symlink", stdout.lower())
            self.assertEqual(symlink_check.call_count, 1)
            validator.assert_not_called()
            fingerprint.assert_not_called()

    def test_check_detects_extra_empty_directory_as_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir),
                 "--skill", "authorization-review"]
            )
            self.assertEqual(code, 0, msg=stderr)
            installed = project_dir / ".agents" / "skills" / "authorization-review"
            (installed / "unexpected-empty-directory").mkdir()
            code, stdout, _ = run_main(
                ["--host", "codex", "--project-dir", str(project_dir),
                 "--skill", "authorization-review", "--check"]
            )
            self.assertEqual(code, 1)
            self.assertIn("STALE    authorization-review", stdout)

    def test_check_detects_symlink_without_reading_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_dir = root / "proj"
            project_dir.mkdir()
            code, _, stderr = run_main(
                ["--host", "codex", "--project-dir", str(project_dir),
                 "--skill", "authorization-review"]
            )
            self.assertEqual(code, 0, msg=stderr)
            installed = project_dir / ".agents" / "skills" / "authorization-review"
            target = root / "outside.txt"
            target.write_text("must never be followed", encoding="utf-8")
            link = installed / "outside-link.txt"
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"platform cannot create symlinks: {exc}")

            original_read_bytes = Path.read_bytes
            read_paths: list[Path] = []

            def guarded_read_bytes(path: Path) -> bytes:
                read_paths.append(path)
                if path == link:
                    raise AssertionError("fingerprinting followed a symlink target")
                return original_read_bytes(path)

            with mock.patch.object(Path, "read_bytes", guarded_read_bytes):
                code, stdout, _ = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "authorization-review", "--check"]
                )
            self.assertEqual(code, 1)
            self.assertIn("INVALID  authorization-review", stdout)
            self.assertNotIn(link, read_paths)

    def test_check_rejects_windows_junctioned_skills_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_dir = root / "project"
            project_dir.mkdir()
            real_agents = root / "real-agents"
            real_skill_root = real_agents / "skills"
            real_skill_root.mkdir(parents=True)
            shutil.copytree(REPO_ROOT / "skills" / "authorization-review", real_skill_root / "authorization-review")
            junction = project_dir / ".agents"
            self.create_junction(junction, real_agents)

            with (
                mock.patch.object(install_skills, "dir_fingerprint") as fingerprint,
                mock.patch.object(install_skills, "validate_skill_dir") as validator,
            ):
                code, stdout, _ = run_main(
                    ["--host", "codex", "--project-dir", str(project_dir),
                     "--skill", "authorization-review", "--check"]
                )
            self.assertEqual(code, 1)
            self.assertIn("junction", stdout.lower())
            fingerprint.assert_not_called()
            validator.assert_not_called()

    def test_dir_fingerprint_does_not_walk_into_windows_junction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skill"
            root.mkdir()
            external = Path(tmp) / "outside"
            external.mkdir()
            (external / "sentinel.txt").write_text("outside", encoding="utf-8")
            self.create_junction(root / "external-dir", external)
            fingerprint = install_skills.dir_fingerprint(root)
            self.assertIn("external-dir", fingerprint)
            self.assertTrue(fingerprint["external-dir"].startswith("link:"))
            self.assertNotIn("external-dir/sentinel.txt", fingerprint)


if __name__ == "__main__":
    unittest.main()
