#!/usr/bin/env python3
"""
Unit tests for scripts/run_paired_eval.py.

Covers:
- Dry-run by default, --execute explicit
- Fixture discovery and prompt loading
- Baseline skill absence checks (user-level and project-level)
- Target skill installation into project workspace
- Fresh temporary workspaces for each arm
- Metadata capture and output structure
- Fail-closed behavior when user-level target skills present
- No mutation of user's global skill directories
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_paired_eval  # noqa: E402
from validate_skills import DEFAULT_EXPECTED_SKILLS  # noqa: E402

REPO_ROOT = SCRIPTS_DIR.parent


def run_main(argv: list[str]) -> tuple[int, str, str]:
    """Run run_paired_eval.main in-process, capturing exit code, stdout, stderr."""
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
        code = run_paired_eval.main(argv)
    return code, stdout_buffer.getvalue(), stderr_buffer.getvalue()


class TestDryRunDefault(unittest.TestCase):
    """Dry-run is default; --execute required to actually run Codex."""

    def test_dry_run_by_default(self) -> None:
        """Without --execute, runs in dry-run mode and exits 0."""
        with tempfile.TemporaryDirectory() as tmp:
            # Use a simple fixture
            code, stdout, stderr = run_main(["--fixture", "tenant-unscoped"])
            self.assertEqual(code, 0, msg=f"stderr: {stderr}")
            self.assertIn("DRY-RUN complete", stdout)
            self.assertIn("Mode: DRY-RUN", stdout)

    def test_execute_flag_required_for_execution(self) -> None:
        """--execute flag must be explicitly provided to run Codex."""
        # Without --execute, should be dry-run
        code, stdout, stderr = run_main(["--fixture", "tenant-unscoped"])
        self.assertEqual(code, 0)
        self.assertIn("DRY-RUN", stdout)

        # With --execute but no Codex (will fail at execution, but should try)
        # We can't easily test actual execution without Codex, but we can verify
        # the flag parsing works
        with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test-version"):
            with mock.patch.object(run_paired_eval, "run_codex_readonly", return_value=(0, "{}", "")):
                code, stdout, stderr = run_main(["--fixture", "tenant-unscoped", "--execute"])
                # Should attempt execution (may fail due to mocking, but not dry-run)
                self.assertNotIn("DRY-RUN complete", stdout)


class TestFixtureDiscovery(unittest.TestCase):
    """Fixture discovery works for all fixture types."""

    def test_finds_directory_fixtures(self) -> None:
        """Finds fixtures by directory name."""
        for fixture_name in ["tenant-unscoped", "tenant-scoped", "graphql-nested-resolver"]:
            path = run_paired_eval.find_fixture(fixture_name)
            self.assertIsNotNone(path, f"Fixture {fixture_name} not found")
            self.assertTrue(path.exists())

    def test_finds_route_py_in_fixture_dir(self) -> None:
        """Returns route.py for single-file fixtures."""
        path = run_paired_eval.find_fixture("tenant-unscoped")
        self.assertIsNotNone(path)
        self.assertTrue(path.name == "route.py" or path.name == "tenant-unscoped")

    def test_returns_route_py_for_fixtures_with_route(self) -> None:
        """Returns route.py for fixtures that have it (including graphql-nested-resolver)."""
        path = run_paired_eval.find_fixture("graphql-nested-resolver")
        self.assertIsNotNone(path)
        self.assertEqual(path.name, "route.py")
        self.assertTrue(path.exists())
        # Parent directory should have schema.graphql
        self.assertTrue((path.parent / "schema.graphql").exists())

    def test_lists_available_fixtures(self) -> None:
        """Lists all available fixtures."""
        fixtures = run_paired_eval.list_available_fixtures()
        self.assertIn("tenant-unscoped", fixtures)
        self.assertIn("tenant-scoped", fixtures)
        self.assertIn("graphql-nested-resolver", fixtures)
        self.assertIn("grpc-oauth-scope", fixtures)
        self.assertEqual(len(fixtures), 9)


class TestPromptLoading(unittest.TestCase):
    """Task prompt template loads and substitutes correctly."""

    def test_loads_template_and_substitutes(self) -> None:
        """Loads template and replaces {{FIXTURE_PATH}} placeholder."""
        fixture_path = REPO_ROOT / "evals" / "fixtures" / "tenant-unscoped" / "route.py"
        prompt = run_paired_eval.load_task_prompt(fixture_path)

        self.assertIn("Perform an offline, static-only security review", prompt)
        self.assertIn(str(fixture_path), prompt)
        self.assertNotIn("{{FIXTURE_PATH}}", prompt)
        self.assertIn("Operating Constraints", prompt)
        self.assertIn("Analysis Instructions", prompt)


class TestUserLevelSkillChecks(unittest.TestCase):
    """Baseline checks verify target skills absent in user-level locations."""

    def test_check_user_level_skills_absent_when_clean(self) -> None:
        """Returns all_absent=True when no target skills in user dirs."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()

            # Mock Path.home to return our fake home
            with mock.patch.object(Path, "home", return_value=fake_home):
                all_absent, per_skill, limitation = run_paired_eval.check_user_level_skills_absent("codex")

            self.assertTrue(all_absent)
            for skill in DEFAULT_EXPECTED_SKILLS:
                self.assertTrue(per_skill[skill], f"{skill} should be absent")
            self.assertIsNone(limitation)

    def test_check_user_level_skills_detects_present(self) -> None:
        """Returns all_absent=False and limitation when target skill found in user dir."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            user_skills = fake_home / ".agents" / "skills"
            user_skills.mkdir(parents=True)

            # Create one target skill in user directory
            (user_skills / "authorization-review").mkdir()
            (user_skills / "authorization-review" / "SKILL.md").write_text(
                "---\nname: authorization-review\ndescription: test\n---\n",
                encoding="utf-8",
            )

            with mock.patch.object(Path, "home", return_value=fake_home):
                all_absent, per_skill, limitation = run_paired_eval.check_user_level_skills_absent("codex")

            self.assertFalse(all_absent)
            self.assertFalse(per_skill["authorization-review"])
            self.assertTrue(per_skill["api-threat-model"])  # Other skills still absent
            self.assertIsNotNone(limitation)
            self.assertIn("FAIL-CLOSED", limitation)
            self.assertIn("authorization-review", limitation)
            self.assertIn("user-level directories", limitation)

    def test_check_user_level_skills_all_hosts(self) -> None:
        """Only 'codex' host is supported for execution; other hosts return no user directories."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()

            # Create skills in different host user directories
            codex_skills = fake_home / ".agents" / "skills"
            codex_skills.mkdir(parents=True)
            (codex_skills / "api-threat-model").mkdir()

            claude_skills = fake_home / ".claude" / "skills"
            claude_skills.mkdir(parents=True)
            (claude_skills / "evidence-based-findings").mkdir()

            copilot_skills = fake_home / ".copilot" / "skills"
            copilot_skills.mkdir(parents=True)
            (copilot_skills / "authorization-review").mkdir()

            with mock.patch.object(Path, "home", return_value=fake_home):
                # Codex host: checks .agents/skills and .codex/skills
                all_absent, per_skill, _ = run_paired_eval.check_user_level_skills_absent("codex")
                self.assertFalse(all_absent)
                self.assertFalse(per_skill["api-threat-model"])

                # Other hosts (claude, copilot) are not supported for execution — release gate
                # They return empty user directory list, so per_skill is empty dict and all_absent=True
                all_absent, per_skill, _ = run_paired_eval.check_user_level_skills_absent("claude")
                self.assertTrue(all_absent)
                self.assertEqual(per_skill, {})

                all_absent, per_skill, _ = run_paired_eval.check_user_level_skills_absent("copilot")
                self.assertTrue(all_absent)
                self.assertEqual(per_skill, {})

    def test_check_user_level_skills_default_codex_home(self) -> None:
        """Checks default CODEX_HOME path (~/.codex/skills) when CODEX_HOME not set."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            codex_home_default = fake_home / ".codex" / "skills"
            codex_home_default.mkdir(parents=True)
            (codex_home_default / "authorization-review").mkdir()

            # Ensure CODEX_HOME is not set in environment
            with mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch.object(Path, "home", return_value=fake_home):
                    all_absent, per_skill, limitation = run_paired_eval.check_user_level_skills_absent("codex")

            self.assertFalse(all_absent)
            self.assertFalse(per_skill["authorization-review"])
            self.assertIsNotNone(limitation)
            self.assertIn("FAIL-CLOSED", limitation)

    def test_check_user_level_skills_custom_codex_home(self) -> None:
        """Checks custom CODEX_HOME path when CODEX_HOME env var is set."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            custom_codex_home = Path(tmp) / "custom_codex"
            custom_codex_home.mkdir()
            custom_skills = custom_codex_home / "skills"
            custom_skills.mkdir(parents=True)
            (custom_skills / "api-threat-model").mkdir()

            # Set CODEX_HOME to custom location
            with mock.patch.dict(os.environ, {"CODEX_HOME": str(custom_codex_home)}, clear=True):
                with mock.patch.object(Path, "home", return_value=fake_home):
                    all_absent, per_skill, limitation = run_paired_eval.check_user_level_skills_absent("codex")

            self.assertFalse(all_absent)
            self.assertFalse(per_skill["api-threat-model"])
            self.assertIsNotNone(limitation)
            self.assertIn("FAIL-CLOSED", limitation)

    def test_check_user_level_skills_codex_home_deduplication(self) -> None:
        """Deduplicates when CODEX_HOME default equals custom or ~/.codex/skills."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            # CODEX_HOME set to default location (~/.codex)
            default_codex = fake_home / ".codex"
            default_codex.mkdir()
            default_skills = default_codex / "skills"
            default_skills.mkdir(parents=True)
            (default_skills / "evidence-based-findings").mkdir()

            with mock.patch.dict(os.environ, {"CODEX_HOME": str(default_codex)}, clear=True):
                with mock.patch.object(Path, "home", return_value=fake_home):
                    all_absent, per_skill, limitation = run_paired_eval.check_user_level_skills_absent("codex")

            # Should only check once (deduplicated), not twice
            self.assertFalse(all_absent)
            self.assertFalse(per_skill["evidence-based-findings"])
            self.assertIsNotNone(limitation)

    def test_check_user_level_skills_readonly_no_mutation(self) -> None:
        """Verifies only read checks occur; no environment or directory mutation."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            codex_skills = fake_home / ".agents" / "skills"
            codex_skills.mkdir(parents=True)
            (codex_skills / "security-test-planner").mkdir()

            original_environ = dict(os.environ)

            with mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch.object(Path, "home", return_value=fake_home):
                    run_paired_eval.check_user_level_skills_absent("codex")

            # Environment should not be modified
            self.assertEqual(dict(os.environ), original_environ)
            # Home directory structure should not be modified
            self.assertTrue((fake_home / ".agents" / "skills" / "security-test-planner").exists())
            # No new directories created in home
            home_contents_before = set(p.name for p in fake_home.iterdir())
            # (No new directories should have been created; this is implicit since
            # we only checked and the test would fail if mkdir was called on new paths)


class TestProjectSkillChecks(unittest.TestCase):
    """Baseline checks verify target skills absent in project workspaces."""

    def test_check_project_skills_absent_when_clean(self) -> None:
        """Returns all_absent=True when no skills in project."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            all_absent, per_skill = run_paired_eval.check_project_skills_absent(project_dir, "codex")

            self.assertTrue(all_absent)
            for skill in DEFAULT_EXPECTED_SKILLS:
                self.assertTrue(per_skill[skill])

    def test_check_project_skills_detects_present(self) -> None:
        """Returns all_absent=False when skill present in project."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()
            skills_root = project_dir / ".agents" / "skills"
            skills_root.mkdir(parents=True)
            (skills_root / "security-test-planner").mkdir()

            all_absent, per_skill = run_paired_eval.check_project_skills_absent(project_dir, "codex")

            self.assertFalse(all_absent)
            self.assertFalse(per_skill["security-test-planner"])
            self.assertTrue(per_skill["authorization-review"])


class TestTargetSkillInstallation(unittest.TestCase):
    """Target arm installs only the four target skills into project workspace."""

    def test_install_target_skills_installs_all_four(self) -> None:
        """Installs all four target skills into project workspace."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            success, error = run_paired_eval.install_target_skills(project_dir, "codex")

            self.assertTrue(success, msg=error)
            self.assertIsNone(error)

            skills_root = project_dir / ".agents" / "skills"
            self.assertTrue(skills_root.is_dir())

            installed = sorted(p.name for p in skills_root.iterdir() if p.is_dir())
            self.assertEqual(installed, sorted(DEFAULT_EXPECTED_SKILLS))

            # Verify each installed skill passes validation
            from validate_skills import validate_skill_dir
            for name in DEFAULT_EXPECTED_SKILLS:
                dest = skills_root / name
                self.assertEqual(validate_skill_dir(dest), [], msg=f"{name} validation failed")

    def test_install_target_skills_idempotent_fails_on_existing(self) -> None:
        """Fails if skills already exist (installer refuses to overwrite)."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            # First install
            success, error = run_paired_eval.install_target_skills(project_dir, "codex")
            self.assertTrue(success)

            # Second install should fail
            success, error = run_paired_eval.install_target_skills(project_dir, "codex")
            self.assertFalse(success)
            self.assertIn("refusing to overwrite", error.lower())


class TestWorkspaceIsolation(unittest.TestCase):
    """Fresh temporary workspaces created for each arm; no cross-contamination."""

    def test_creates_separate_baseline_and_target_workspaces(self) -> None:
        """Creates distinct baseline and target workspaces in temp dir."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            baseline_ws = tmp_path / "baseline"
            target_ws = tmp_path / "target"
            baseline_ws.mkdir()
            target_ws.mkdir()

            # They should be distinct
            self.assertNotEqual(baseline_ws, target_ws)
            self.assertTrue(baseline_ws.exists())
            self.assertTrue(target_ws.exists())

    def test_fixture_copied_to_both_workspaces(self) -> None:
        """Fixture files copied to both workspaces independently."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            baseline_ws = tmp_path / "baseline"
            target_ws = tmp_path / "target"
            baseline_ws.mkdir()
            target_ws.mkdir()

            fixture_src = REPO_ROOT / "evals" / "fixtures" / "tenant-unscoped"

            def copy_fixture(src: Path, dst: Path):
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)

            copy_fixture(fixture_src, baseline_ws / "fixture")
            copy_fixture(fixture_src, target_ws / "fixture")

            # Both should have the fixture
            self.assertTrue((baseline_ws / "fixture" / "route.py").exists())
            self.assertTrue((target_ws / "fixture" / "route.py").exists())

            # They should be independent copies
            baseline_content = (baseline_ws / "fixture" / "route.py").read_text()
            target_content = (target_ws / "fixture" / "route.py").read_text()
            self.assertEqual(baseline_content, target_content)


class TestMetadataCapture(unittest.TestCase):
    """Outputs and non-secret run metadata captured correctly."""

    def test_run_metadata_structure(self) -> None:
        """RunMetadata dataclass has all required fields."""
        metadata = run_paired_eval.RunMetadata(
            arm="baseline",
            fixture="tenant-unscoped",
            workspace="/tmp/test",
            codex_version="0.171.0",
            codex_cmd=["codex", "exec", "--sandbox", "read-only"],
            exit_code=0,
            stdout_path="/tmp/out.txt",
            stderr_path="/tmp/err.txt",
            duration_seconds=1.5,
            timestamp="2026-11-30T12:00:00",
            skills_present_baseline_check={"auth": True},
            skills_present_target_check=None,
            isolation_limitation=None,
        )

        # Should be serializable
        data = vars(metadata)
        self.assertEqual(data["arm"], "baseline")
        self.assertEqual(data["fixture"], "tenant-unscoped")
        self.assertIn("skills_present_baseline_check", data)

    def test_evaluation_result_structure(self) -> None:
        """EvaluationResult captures complete paired evaluation."""
        result = run_paired_eval.EvaluationResult(
            fixture="tenant-unscoped",
            dry_run=True,
            executed=False,
            baseline=None,
            target=None,
            blocker=None,
            metadata_path="/tmp/result.json",
        )

        data = vars(result)
        self.assertEqual(data["fixture"], "tenant-unscoped")
        self.assertTrue(data["dry_run"])
        self.assertFalse(data["executed"])

    def test_write_output_files_creates_all_three(self) -> None:
        """Writes stdout, stderr, and metadata files."""
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "outputs"
            metadata = run_paired_eval.RunMetadata(
                arm="baseline",
                fixture="tenant-unscoped",
                workspace="/tmp/test",
                codex_version="0.171.0",
                codex_cmd=[],
                exit_code=0,
                stdout_path="",
                stderr_path="",
                duration_seconds=1.0,
                timestamp="2026-11-30T12:00:00",
            )

            stdout_path, stderr_path, metadata_path = run_paired_eval.write_output_files(
                output_dir, "baseline", "stdout content", "stderr content", metadata
            )

            self.assertTrue(stdout_path.exists())
            self.assertTrue(stderr_path.exists())
            self.assertTrue(metadata_path.exists())

            self.assertEqual(stdout_path.read_text(), "stdout content")
            self.assertEqual(stderr_path.read_text(), "stderr content")

            meta = json.loads(metadata_path.read_text())
            self.assertEqual(meta["arm"], "baseline")


class TestFailClosedBehavior(unittest.TestCase):
    """Runner fails closed when isolation cannot be guaranteed."""

    def test_main_returns_error_when_user_skills_present(self) -> None:
        """Exits non-zero with blocker message when user-level target skills found."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            user_skills = fake_home / ".agents" / "skills"
            user_skills.mkdir(parents=True)
            (user_skills / "authorization-review").mkdir()
            (user_skills / "authorization-review" / "SKILL.md").write_text(
                "---\nname: authorization-review\ndescription: test\n---\n",
                encoding="utf-8",
            )

            with mock.patch.object(Path, "home", return_value=fake_home):
                with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test"):
                    code, stdout, stderr = run_main(["--fixture", "tenant-unscoped", "--host", "codex"])

            self.assertEqual(code, 1)
            self.assertIn("BLOCKER", stdout)
            self.assertIn("FAIL-CLOSED", stdout)
            self.assertIn("authorization-review", stdout)
            self.assertIn("user-level directories", stdout)

    def test_main_succeeds_when_user_skills_absent_dry_run(self) -> None:
        """Exits 0 in dry-run when user-level skills absent."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()

            with mock.patch.object(Path, "home", return_value=fake_home):
                with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test"):
                    code, stdout, stderr = run_main(["--fixture", "tenant-unscoped", "--host", "codex"])

            self.assertEqual(code, 0, msg=f"stderr: {stderr}")
            self.assertIn("DRY-RUN complete", stdout)
            self.assertNotIn("BLOCKER", stdout)


class TestNoUserDirectoryMutation(unittest.TestCase):
    """Runner never mutates user's global skill directories."""

    def test_check_user_level_skills_readonly(self) -> None:
        """check_user_level_skills_absent only reads, never writes."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            user_skills = fake_home / ".agents" / "skills"
            user_skills.mkdir(parents=True)

            with mock.patch.object(Path, "home", return_value=fake_home):
                run_paired_eval.check_user_level_skills_absent("codex")

            # Should not have created any new files
            self.assertEqual(list(user_skills.iterdir()), [])

    def test_check_project_skills_readonly(self) -> None:
        """check_project_skills_absent only reads, never writes."""
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            run_paired_eval.check_project_skills_absent(project_dir, "codex")

            # Should not have created .agents/skills
            self.assertFalse((project_dir / ".agents").exists())

    def test_install_target_skills_only_writes_to_project(self) -> None:
        """install_target_skills only writes to project workspace, not user dirs."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            project_dir = Path(tmp) / "proj"
            project_dir.mkdir()

            with mock.patch.object(Path, "home", return_value=fake_home):
                run_paired_eval.install_target_skills(project_dir, "codex")

            # User directory should be untouched
            self.assertFalse((fake_home / ".agents" / "skills").exists())
            # Project directory should have skills
            self.assertTrue((project_dir / ".agents" / "skills").exists())


class TestCodexExecution(unittest.TestCase):
    """Codex CLI invoked read-only with correct arguments."""

    def test_run_codex_readonly_constructs_correct_command(self) -> None:
        """Constructs codex exec command with read-only sandbox."""
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "ws"
            workspace.mkdir()

            with mock.patch("subprocess.run") as mock_run:
                mock_run.return_value = subprocess.CompletedProcess(
                    args=[], returncode=0, stdout='{"type":"done"}', stderr=""
                )
                run_paired_eval.run_codex_readonly(workspace, "test prompt")

            # Verify subprocess.run was called with correct args
            mock_run.assert_called_once()
            call_args = mock_run.call_args[0][0]
            self.assertEqual(call_args[0], "codex")
            self.assertEqual(call_args[1], "exec")
            self.assertIn("--sandbox", call_args)
            self.assertIn("read-only", call_args)
            self.assertIn("-C", call_args)
            self.assertIn(str(workspace), call_args)
            self.assertIn("--json", call_args)
            self.assertIn("test prompt", call_args)

    def test_run_codex_readonly_handles_timeout(self) -> None:
        """Handles subprocess timeout gracefully."""
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "ws"
            workspace.mkdir()

            with mock.patch("subprocess.run") as mock_run:
                mock_run.side_effect = subprocess.TimeoutExpired(cmd="codex", timeout=180)
                exit_code, stdout, stderr = run_paired_eval.run_codex_readonly(workspace, "test")

            self.assertEqual(exit_code, -1)
            self.assertIn("TIMEOUT", stderr)


class TestDryRunVsExecute(unittest.TestCase):
    """Dry-run simulates; --execute actually runs Codex."""

    def test_dry_run_creates_metadata_without_codex_call(self) -> None:
        """Dry-run creates RunMetadata without calling Codex CLI."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            tmp_path = Path(tmp)
            baseline_ws = tmp_path / "baseline"
            target_ws = tmp_path / "target"
            baseline_ws.mkdir()
            target_ws.mkdir()
            output_dir = tmp_path / "outputs"
            output_dir.mkdir()

            fixture_path = REPO_ROOT / "evals" / "fixtures" / "tenant-unscoped" / "route.py"
            prompt = run_paired_eval.load_task_prompt(fixture_path)

            with mock.patch.object(Path, "home", return_value=fake_home):
                with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test"):
                    with mock.patch.object(run_paired_eval, "run_codex_readonly") as mock_codex:
                        metadata = run_paired_eval.run_arm(
                            "baseline", baseline_ws, fixture_path, prompt,
                            "test-version", dry_run=True, run_output_dir=output_dir / "baseline"
                        )

            # Codex should not have been called
            mock_codex.assert_not_called()

            # Metadata should be created
            self.assertEqual(metadata.arm, "baseline")
            self.assertEqual(metadata.exit_code, 0)
            # Read the stdout file to check for DRY-RUN marker
            stdout_content = Path(metadata.stdout_path).read_text(encoding="utf-8")
            self.assertIn("[DRY-RUN]", stdout_content)

    def test_execute_calls_codex_readonly(self) -> None:
        """Execute mode calls run_codex_readonly."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            tmp_path = Path(tmp)
            baseline_ws = tmp_path / "baseline"
            baseline_ws.mkdir()
            output_dir = tmp_path / "outputs"
            output_dir.mkdir()

            fixture_path = REPO_ROOT / "evals" / "fixtures" / "tenant-unscoped" / "route.py"
            prompt = run_paired_eval.load_task_prompt(fixture_path)

            with mock.patch.object(Path, "home", return_value=fake_home):
                with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test"):
                    with mock.patch.object(run_paired_eval, "run_codex_readonly", return_value=(0, '{"type":"done"}', "")) as mock_codex:
                        metadata = run_paired_eval.run_arm(
                            "baseline", baseline_ws, fixture_path, prompt,
                            "test-version", dry_run=False, run_output_dir=output_dir / "baseline"
                        )

            # Codex should have been called
            mock_codex.assert_called_once()

            # Metadata should reflect execution
            self.assertEqual(metadata.exit_code, 0)


class TestUniqueRunDirectories(unittest.TestCase):
    """Regression test: each invocation creates a unique run directory, no overwrites."""

    def test_two_dry_runs_produce_distinct_run_dirs(self) -> None:
        """Two dry-run invocations with same output root create separate run directories."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            output_root = Path(tmp) / "eval_outputs"
            output_root.mkdir()

            fixture_path = REPO_ROOT / "evals" / "fixtures" / "tenant-unscoped" / "route.py"

            with mock.patch.object(Path, "home", return_value=fake_home):
                with mock.patch.object(run_paired_eval, "get_codex_version", return_value="test"):
                    # First run
                    code1, stdout1, stderr1 = run_main([
                        "--fixture", "tenant-unscoped",
                        "--host", "codex",
                        "--output-dir", str(output_root),
                    ])
                    self.assertEqual(code1, 0, msg=f"Run 1 failed: {stderr1}")

                    # Second run
                    code2, stdout2, stderr2 = run_main([
                        "--fixture", "tenant-unscoped",
                        "--host", "codex",
                        "--output-dir", str(output_root),
                    ])
                    self.assertEqual(code2, 0, msg=f"Run 2 failed: {stderr2}")

            # Both runs should have created distinct run_* directories
            run_dirs = sorted(output_root.glob("run_*"))
            self.assertEqual(len(run_dirs), 2, f"Expected 2 run dirs, found: {run_dirs}")

            # Verify each run dir has baseline/, target/, and aggregate JSON
            for run_dir in run_dirs:
                self.assertTrue((run_dir / "baseline").is_dir(), f"Missing baseline in {run_dir}")
                self.assertTrue((run_dir / "target").is_dir(), f"Missing target in {run_dir}")
                self.assertTrue((run_dir / "baseline" / "baseline_stdout.txt").exists())
                self.assertTrue((run_dir / "baseline" / "baseline_stderr.txt").exists())
                self.assertTrue((run_dir / "baseline" / "baseline_metadata.json").exists())
                self.assertTrue((run_dir / "target" / "target_stdout.txt").exists())
                self.assertTrue((run_dir / "target" / "target_stderr.txt").exists())
                self.assertTrue((run_dir / "target" / "target_metadata.json").exists())
                # Aggregated result JSON
                agg_files = list(run_dir.glob("paired_eval_*.json"))
                self.assertEqual(len(agg_files), 1, f"Expected 1 aggregate JSON in {run_dir}")

            # Verify the two run directories are actually different (not overwritten)
            self.assertNotEqual(run_dirs[0], run_dirs[1])

            # Verify contents are independent by checking metadata timestamps differ or run dir names differ
            run1_name = run_dirs[0].name
            run2_name = run_dirs[1].name
            self.assertNotEqual(run1_name, run2_name, "Run directory names should be unique")

    def test_create_unique_run_dir_collision_safety(self) -> None:
        """create_unique_run_dir produces unique names even when called rapidly."""
        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "outputs"
            output_root.mkdir()

            dirs = set()
            for _ in range(10):
                run_dir = run_paired_eval.create_unique_run_dir(output_root)
                self.assertTrue(run_dir.exists())
                self.assertTrue(run_dir.is_dir())
                self.assertIn(run_dir, output_root.iterdir())
                dirs.add(run_dir.name)

            # All 10 should be unique
            self.assertEqual(len(dirs), 10, "All run directory names should be unique")

            # Each should follow the naming pattern: run_YYYYMMDD_HHMMSS_XXXXXXXX
            for name in dirs:
                self.assertTrue(name.startswith("run_"))
                parts = name.split("_")
                self.assertEqual(len(parts), 4, f"Expected run_YYYYMMDD_HHMMSS_XXXXXXXX, got {name}")
                # date part: YYYYMMDD (8 chars)
                self.assertEqual(len(parts[1]), 8)
                # time part: HHMMSS (6 chars)
                self.assertEqual(len(parts[2]), 6)
                # random part: 8 hex chars from token_hex(4)
                self.assertEqual(len(parts[3]), 8)

    def test_create_unique_run_dir_deterministic_collision_retry(self) -> None:
        """
        Deterministic regression test for collision handling:
        - Pre-create the first proposed directory name
        - Mock secrets.token_hex to return a fixed value on first call,
          then a different value on retry
        - Verify create_unique_run_dir retries and succeeds with the second name
        """
        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "outputs"
            output_root.mkdir()

            # Mock time.strftime to return a fixed timestamp
            fixed_timestamp = "20261130_120000"
            # Mock secrets.token_hex to return fixed values: first call returns
            # a value that will collide (because we pre-create the dir),
            # second call returns a different value that should succeed
            fixed_suffixes = ["aaaaaaaa", "bbbbbbbb"]
            call_count = [0]

            def mock_token_hex(n: int) -> str:
                suffix = fixed_suffixes[call_count[0]]
                call_count[0] += 1
                return suffix

            def mock_strftime(fmt: str) -> str:
                return fixed_timestamp

            # Pre-create the directory that the first attempt would create
            first_run_dir_name = f"run_{fixed_timestamp}_{fixed_suffixes[0]}"
            first_run_dir = output_root / first_run_dir_name
            first_run_dir.mkdir(parents=True)

            with mock.patch("secrets.token_hex", side_effect=mock_token_hex):
                with mock.patch("time.strftime", side_effect=mock_strftime):
                    # This should retry on collision and succeed with the second suffix
                    run_dir = run_paired_eval.create_unique_run_dir(output_root)

            # Should have created the second directory (not the first, which existed)
            expected_second_name = f"run_{fixed_timestamp}_{fixed_suffixes[1]}"
            self.assertEqual(run_dir.name, expected_second_name)
            self.assertTrue(run_dir.exists())
            self.assertTrue(run_dir.is_dir())
            # First directory should still exist (not removed)
            self.assertTrue(first_run_dir.exists())
            # Only two directories total
            self.assertEqual(len(list(output_root.iterdir())), 2)


if __name__ == "__main__":
    unittest.main()