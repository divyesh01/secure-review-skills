#!/usr/bin/env python3
"""
Unit tests for scripts/validate_skills.py.

Covers:
- Valid minimal four-skill pack
- Malformed/missing frontmatter or required field
- Invalid/mismatched name
- Over-limit description
- Broken relative link
- Relative link escaping the skill folder
- CLI main entrypoint success and failure

All tests construct temporary directories and never alter project fixtures or execute them.
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

# Add scripts directory to sys.path to allow importing validate_skills
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_skills  # noqa: E402


def create_minimal_skill_pack(
    root_path: Path,
    skills: tuple[str, ...] = validate_skills.DEFAULT_EXPECTED_SKILLS,
) -> dict[str, Path]:
    """Helper to construct a valid minimal four-skill pack in a temp directory."""
    skills_dir = root_path / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    for skill_name in skills:
        s_dir = skills_dir / skill_name
        s_dir.mkdir(parents=True, exist_ok=True)
        s_file = s_dir / "SKILL.md"
        content = (
            f"---\n"
            f"name: {skill_name}\n"
            f"description: Minimal valid description for {skill_name}.\n"
            f"---\n\n"
            f"# {skill_name}\n\n"
            f"This is a valid test skill file.\n"
        )
        s_file.write_text(content, encoding="utf-8")
        paths[skill_name] = s_file

    return paths


class TestValidateSkills(unittest.TestCase):
    """Test suite for the deterministic offline skill validator."""

    def test_valid_minimal_four_skill_pack(self) -> None:
        """A properly formatted four-skill pack must pass validation with 0 errors."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            create_minimal_skill_pack(temp_root)

            errors = validate_skills.validate_skills(temp_root)
            self.assertEqual(errors, [])

            # Also verify via main() CLI entrypoint and check concise success output
            stdout_buffer = io.StringIO()
            orig_stdout = sys.stdout
            try:
                sys.stdout = stdout_buffer
                code = validate_skills.main(["--root", str(temp_root)])
            finally:
                sys.stdout = orig_stdout

            self.assertEqual(code, 0)
            self.assertIn("All 4 skills validated successfully.", stdout_buffer.getvalue())

    def test_missing_skills_directory(self) -> None:
        """Validation must fail if the 'skills' directory does not exist."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Skills directory does not exist" in e for e in errors))

    def test_missing_expected_skill_folder(self) -> None:
        """Validation must fail if an expected skill folder is missing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            create_minimal_skill_pack(temp_root)

            # Remove one of the four expected skill folders
            missing_skill = temp_root / "skills" / "api-threat-model"
            for item in missing_skill.iterdir():
                item.unlink()
            missing_skill.rmdir()

            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(
                any("api-threat-model" in e and "Expected skill folder does not exist" in e for e in errors)
            )

    def test_missing_skill_md_file(self) -> None:
        """Validation must fail if a skill folder is missing SKILL.md."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            create_minimal_skill_pack(temp_root)

            skill_file = temp_root / "skills" / "authorization-review" / "SKILL.md"
            skill_file.unlink()

            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("authorization-review/SKILL.md: Missing required SKILL.md" in e for e in errors))

    # --- Frontmatter Delimiter & Syntax Tests ---

    def test_frontmatter_not_starting_with_delimiter(self) -> None:
        """SKILL.md must begin with '---' on the very first line."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            # Prepend text or header before opening delimiter
            paths["api-threat-model"].write_text(
                "# Title First\n---\nname: api-threat-model\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("must begin with a YAML frontmatter block" in e for e in errors))

    def test_frontmatter_missing_closing_delimiter(self) -> None:
        """Validation must fail when the closing '---' delimiter is absent."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api-threat-model\ndescription: Desc\n# No closing delimiter\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("missing closing '---' delimiter block" in e for e in errors))

    def test_malformed_frontmatter_line(self) -> None:
        """Non key-value lines in frontmatter must be reported as malformed."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api-threat-model\nnot a valid key value line\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Malformed frontmatter line" in e for e in errors))

    # --- Required Fields (Presence and Non-Empty) ---

    def test_missing_required_name_field(self) -> None:
        """Validation must fail if required 'name' field is missing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\ndescription: Desc only\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Missing required 'name' field" in e for e in errors))

    def test_empty_required_name_field(self) -> None:
        """Validation must fail if required 'name' field is empty."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: \"\"\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Required 'name' field is empty" in e for e in errors))

    def test_missing_required_description_field(self) -> None:
        """Validation must fail if required 'description' field is missing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api-threat-model\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Missing required 'description' field" in e for e in errors))

    def test_empty_required_description_field(self) -> None:
        """Validation must fail if required 'description' field is empty."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api-threat-model\ndescription:   \n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Required 'description' field is empty" in e for e in errors))

    # --- Name Format and Parent Folder Matching ---

    def test_invalid_name_uppercase(self) -> None:
        """Skill name with uppercase letters must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: Api-Threat-Model\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Invalid skill name" in e for e in errors))

    def test_invalid_name_underscores(self) -> None:
        """Skill name with underscores must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api_threat_model\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Invalid skill name" in e for e in errors))

    def test_invalid_name_leading_hyphen(self) -> None:
        """Skill name with leading hyphen must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: -api-threat-model\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Invalid skill name" in e for e in errors))

    def test_invalid_name_trailing_hyphen(self) -> None:
        """Skill name with trailing hyphen must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api-threat-model-\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Invalid skill name" in e for e in errors))

    def test_invalid_name_consecutive_hyphens(self) -> None:
        """Skill name with consecutive hyphens must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\nname: api--threat-model\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Invalid skill name" in e for e in errors))

    def test_invalid_name_exceeding_64_chars(self) -> None:
        """Skill name exceeding 64 characters must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            long_name = "a" * 65
            paths["api-threat-model"].write_text(
                f"---\nname: {long_name}\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("exceeds maximum length of 64 characters" in e for e in errors))

    def test_mismatched_name_and_folder_name(self) -> None:
        """Frontmatter name must match its parent folder name."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            # Folder is api-threat-model, but frontmatter states authorization-review
            paths["api-threat-model"].write_text(
                "---\nname: authorization-review\ndescription: Desc\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("does not match parent folder name" in e for e in errors))

    # --- Description Length Limit (<= 1024 characters) ---

    def test_over_limit_description(self) -> None:
        """Description with 1025 characters must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            long_desc = "x" * 1025
            paths["api-threat-model"].write_text(
                f"---\nname: api-threat-model\ndescription: {long_desc}\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Skill description exceeds maximum length of 1024 characters" in e for e in errors))

    def test_description_at_exact_1024_char_limit(self) -> None:
        """Description with exactly 1024 characters must be accepted."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            exact_desc = "x" * 1024
            paths["api-threat-model"].write_text(
                f"---\nname: api-threat-model\ndescription: {exact_desc}\n---\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertEqual(errors, [])

    # --- Markdown Links Validation ---

    def test_broken_relative_link(self) -> None:
        """Skill-local relative link that does not resolve to an existing path must fail."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [missing docs](./nonexistent.md) for details.\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Broken relative link" in e and "nonexistent.md" in e for e in errors))

    def test_valid_relative_link(self) -> None:
        """Skill-local relative link that resolves to an existing file in the skill folder must pass."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            skill_dir = temp_root / "skills" / "api-threat-model"
            helper_doc = skill_dir / "helper.md"
            helper_doc.write_text("# Helper\n", encoding="utf-8")

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [helper](./helper.md) for details.\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertEqual(errors, [])

    def test_relative_link_escaping_skill_folder_parent(self) -> None:
        """Relative link referencing peer skill or parent directory must be rejected."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [peer](../authorization-review/SKILL.md) for details.\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Relative link escapes skill folder" in e for e in errors))

    def test_relative_link_escaping_skill_folder_repo_root(self) -> None:
        """Relative link escaping to repository root must be rejected even if target exists."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            # Create an existing file at repo root
            (temp_root / "README.md").write_text("# Repo Readme\n", encoding="utf-8")

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [root readme](../../README.md) for details.\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Relative link escapes skill folder" in e for e in errors))

    def test_absolute_link_escaping_skill_folder(self) -> None:
        """Absolute filesystem links must be rejected as escaping the skill folder."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [abs](/etc/passwd) for details.\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertTrue(any("Relative link escapes skill folder" in e for e in errors))

    def test_external_and_anchor_links_allowed(self) -> None:
        """External URLs and page anchor links must be ignored without reporting error."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            paths = create_minimal_skill_pack(temp_root)

            paths["api-threat-model"].write_text(
                "---\n"
                "name: api-threat-model\n"
                "description: Desc\n"
                "---\n\n"
                "See [spec](https://agentskills.io/specification) or [contact](mailto:sec@example.com) or [jump](#intro).\n\n"
                "## Intro\n",
                encoding="utf-8",
            )
            errors = validate_skills.validate_skills(temp_root)
            self.assertEqual(errors, [])

    # --- Fixture Validation Tests ---

    def test_validate_fixtures_on_actual_repo(self) -> None:
        """Fixtures in the actual repository must pass fixture validation with 0 errors."""
        actual_repo = Path(__file__).resolve().parent.parent
        errors = validate_skills.validate_fixtures(actual_repo)
        self.assertEqual(errors, [])

    def test_validate_fixtures_missing_readme(self) -> None:
        """Fixture directory missing README.md must fail validation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            f_dir = temp_root / "evals" / "fixtures" / "fixture-a"
            f_dir.mkdir(parents=True)
            (f_dir / "route.py").write_text("# route\n", encoding="utf-8")
            (temp_root / "evals" / "fixtures" / "expected-results.md").write_text(
                "## Case: fixture-a\n", encoding="utf-8"
            )

            errors = validate_skills.validate_fixtures(temp_root)
            self.assertTrue(any("Missing required README.md" in e for e in errors))

    def test_validate_fixtures_missing_route_file(self) -> None:
        """Fixture directory missing route.py must fail validation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            f_dir = temp_root / "evals" / "fixtures" / "fixture-a"
            f_dir.mkdir(parents=True)
            (f_dir / "README.md").write_text("# Readme\n", encoding="utf-8")
            (temp_root / "evals" / "fixtures" / "expected-results.md").write_text(
                "## Case: fixture-a\n", encoding="utf-8"
            )

            errors = validate_skills.validate_fixtures(temp_root)
            self.assertTrue(any("Missing required route.py" in e for e in errors))

    def test_validate_fixtures_undocumented_in_expected_results(self) -> None:
        """Fixture not documented in expected-results.md must fail validation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            f_dir = temp_root / "evals" / "fixtures" / "fixture-a"
            f_dir.mkdir(parents=True)
            (f_dir / "README.md").write_text("# Readme\n", encoding="utf-8")
            (f_dir / "route.py").write_text("# route\n", encoding="utf-8")
            # expected-results.md does not mention fixture-a
            (temp_root / "evals" / "fixtures" / "expected-results.md").write_text(
                "## Other fixtures only\n", encoding="utf-8"
            )

            errors = validate_skills.validate_fixtures(temp_root)
            self.assertTrue(any("is not documented in evals/fixtures/expected-results.md" in e for e in errors))

    def test_cli_with_check_fixtures_flag(self) -> None:
        """CLI with --check-fixtures on actual repo must succeed and print confirmation."""
        actual_repo = Path(__file__).resolve().parent.parent
        stdout_buffer = io.StringIO()
        orig_stdout = sys.stdout
        try:
            sys.stdout = stdout_buffer
            exit_code = validate_skills.main(["--root", str(actual_repo), "--check-fixtures"])
        finally:
            sys.stdout = orig_stdout

        self.assertEqual(exit_code, 0)
        output = stdout_buffer.getvalue()
        self.assertIn("All 4 skills validated successfully.", output)
        self.assertIn("All fixtures validated successfully.", output)

    # --- CLI Entrypoint Execution Tests ---

    def test_cli_main_failure(self) -> None:
        """CLI main() must return exit code 1 when validation encounters errors."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_root = Path(tmp_dir)
            # Empty root directory fails validation
            stderr_buffer = io.StringIO()
            orig_stderr = sys.stderr
            try:
                sys.stderr = stderr_buffer
                exit_code = validate_skills.main(["--root", str(temp_root)])
            finally:
                sys.stderr = orig_stderr

            self.assertEqual(exit_code, 1)
            self.assertIn("ERROR:", stderr_buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
