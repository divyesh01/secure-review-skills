#!/usr/bin/env python3
"""
Batch Validator for Secure Review Skills Evaluation.

Validates multiple review reports and fixtures in a single run, producing
a summary table and optional JSON output for CI/CD integration.

The optional --diff-scoped flag additionally enforces the diff-scoped
authorization review contract (per-finding Classification and Diff Hunk
Location fields) on every sample review. Structural and epistemic checks
only; classification correctness is never scored by regex and remains
human-reviewed against evals/rubric.md and evals/fixtures/expected-results.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Import the existing evaluation logic
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import evaluate_review
import validate_skills


SAMPLE_REVIEWS: tuple[tuple[str, str], ...] = (
    ("sample-tenant-unscoped-review.md", "tenant-unscoped"),
    ("sample-tenant-scoped-review.md", "tenant-scoped"),
    ("sample-role-bypass-review.md", "role-bypass"),
    ("sample-external-policy-review.md", "external-policy"),
    ("sample-graphql-nested-resolver-review.md", "graphql-nested-resolver"),
    ("sample-orm-parent-scoped-review.md", "orm-parent-scoped"),
    ("sample-bopla-mass-assignment-review.md", "bopla-mass-assignment"),
    ("sample-grpc-oauth-scope-review.md", "grpc-oauth-scope"),
    ("sample-diff-scoped-review.md", "tenant-diff-scoped"),
)

FIXTURE_NAMES: tuple[str, ...] = (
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


def _repo_relative_path(path: Path, repo_root: Path) -> str:
    """Return repository-relative path as POSIX string.

    If the path resolves outside the repository root or resolution raises,
    return a safe placeholder: <outside-repo>.
    """
    try:
        resolved_path = path.resolve()
        resolved_root = repo_root.resolve()
        rel = resolved_path.relative_to(resolved_root)
        return str(rel).replace("\\", "/")
    except (ValueError, RuntimeError, OSError):
        return "<outside-repo>"


def validate_single_review(
    review_path: Path,
    repo_root: Path,
    fixture_name: str | None = None,
    diff_scoped: bool = False,
) -> dict[str, Any]:
    """Validate a single review file and return structured results."""
    try:
        content = review_path.read_text(encoding="utf-8")
    except Exception as exc:
        return {
            "file": _repo_relative_path(review_path, repo_root),
            "passed": False,
            "errors": [f"Failed to read file: {exc}"],
            "metadata": {},
        }

    errors, metadata = evaluate_review.evaluate_review_content(
        content=content,
        repo_root=repo_root,
        fixture_name=fixture_name,
        diff_scope=diff_scoped,
    )

    return {
        "file": _repo_relative_path(review_path, repo_root),
        "passed": len(errors) == 0,
        "errors": errors,
        "metadata": metadata,
    }


def validate_all_samples(repo_root: Path, diff_scoped: bool = False) -> list[dict[str, Any]]:
    """Validate all sample review files, optionally enforcing the diff-scoped contract.

    The diff-scoped contract applies only to reports for diff-scoped fixtures
    (whole-file reviews are not diff-scoped reports and are never required to
    carry diff-hunk fields).
    """
    results: list[dict[str, Any]] = []
    samples_dir = repo_root / "evals" / "samples"

    for sample_name, fixture_name in SAMPLE_REVIEWS:
        review_path = samples_dir / sample_name
        if not review_path.is_file():
            results.append({
                "file": _repo_relative_path(review_path, repo_root),
                "passed": False,
                "errors": [f"Sample file not found: {sample_name}"],
                "metadata": {},
            })
            continue

        apply_diff_scope = (
            diff_scoped and fixture_name in evaluate_review.DIFF_SCOPED_FIXTURES
        )
        result = validate_single_review(review_path, repo_root, fixture_name, apply_diff_scope)
        result["fixture"] = fixture_name
        result["sample"] = sample_name
        results.append(result)

    return results


def validate_all_fixtures(repo_root: Path) -> list[dict[str, Any]]:
    """Validate all synthetic fixtures."""
    errors = validate_skills.validate_fixtures(repo_root)
    passed = len(errors) == 0

    return [{
        "component": "fixtures",
        "passed": passed,
        "errors": errors,
        "metadata": {"fixture_count": len(FIXTURE_NAMES)},
    }]


def validate_all_skills(repo_root: Path) -> list[dict[str, Any]]:
    """Validate all skill directories."""
    errors = validate_skills.validate_skills(repo_root)
    passed = len(errors) == 0

    return [{
        "component": "skills",
        "passed": passed,
        "errors": errors,
        "metadata": {"skill_count": len(validate_skills.DEFAULT_EXPECTED_SKILLS)},
    }]


def print_summary_table(results: list[dict[str, Any]]) -> None:
    """Print a human-readable summary table."""
    print("\n" + "=" * 80)
    print("BATCH VALIDATION SUMMARY")
    print("=" * 80)

    total = len(results)
    passed = sum(1 for r in results if r.get("passed", False))
    failed = total - passed

    # Component-level results
    for result in results:
        if "component" in result:
            status = "PASS" if result["passed"] else "FAIL"
            component = result["component"]
            count = result["metadata"].get("fixture_count") or result["metadata"].get("skill_count", 0)
            print(f"  {component.upper():12}  [{status}]  ({count} items)")

            if not result["passed"]:
                for err in result["errors"]:
                    print(f"    ERROR: {err}")

    # Sample-level results
    sample_results = [r for r in results if "sample" in r]
    if sample_results:
        sample_total = len(sample_results)
        sample_passed = sum(1 for r in sample_results if r.get("passed", False))
        print(f"\n  SAMPLE REVIEWS ({sample_passed}/{sample_total} passed):")
        for result in sample_results:
            status = "PASS" if result["passed"] else "FAIL"
            fixture = result.get("fixture", "unknown")
            sample = result.get("sample", "unknown")
            print(f"    {fixture:30}  [{status}]  ({sample})")
            if not result["passed"]:
                for err in result["errors"][:3]:  # Show first 3 errors
                    print(f"      - {err}")
                if len(result["errors"]) > 3:
                    print(f"      ... and {len(result['errors']) - 3} more error(s)")

    print(f"\n  OVERALL: {passed}/{total} validation targets passed")
    print("=" * 80)


def print_json_output(results: list[dict[str, Any]]) -> None:
    """Print machine-readable JSON output."""
    output = {
        "summary": {
            "total": len(results),
            "passed": sum(1 for r in results if r.get("passed", False)),
            "failed": sum(1 for r in results if not r.get("passed", False)),
        },
        "results": results,
    }
    print(json.dumps(output, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Batch validate review reports, fixtures, and skills.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validate everything (samples, fixtures, skills)
  python scripts/batch_validate.py --repo-root .

  # Validate only sample reviews
  python scripts/batch_validate.py --repo-root . --samples-only

  # Validate only fixtures
  python scripts/batch_validate.py --repo-root . --fixtures-only

  # Validate only skills
  python scripts/batch_validate.py --repo-root . --skills-only

  # Combine flags: validate samples AND fixtures, skip skills
  python scripts/batch_validate.py --repo-root . --samples-only --fixtures-only

  # Also enforce the diff-scoped authorization review contract on every sample
  python scripts/batch_validate.py --repo-root . --diff-scoped

  # JSON output for CI/CD
  python scripts/batch_validate.py --repo-root . --json

Notes:
  - Selector flags (--samples-only, --fixtures-only, --skills-only) can be combined
    to validate multiple components together.
  - Omitting all selector flags runs all validations (samples, fixtures, skills).
  - --diff-scoped adds the diff-scoped contract check to sample validation only.
        """,
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root directory (default: auto-detected)",
    )
    parser.add_argument(
        "--samples-only",
        action="store_true",
        help="Validate only sample review files",
    )
    parser.add_argument(
        "--fixtures-only",
        action="store_true",
        help="Validate only synthetic fixtures",
    )
    parser.add_argument(
        "--skills-only",
        action="store_true",
        help="Validate only skill directories",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results in machine-readable JSON format",
    )
    parser.add_argument(
        "--diff-scoped",
        action="store_true",
        help=(
            "Also enforce the diff-scoped authorization review contract on sample reviews for "
            "diff-scoped fixtures (per-finding Classification and Diff Hunk Location fields, hunk "
            "citations checked against cited patch files). Structural only; semantic correctness "
            "remains human-reviewed."
        ),
    )
    args = parser.parse_args(argv)

    # Determine repo root
    if args.repo_root:
        repo_root = args.repo_root.resolve()
    else:
        repo_root = Path(__file__).resolve().parent.parent

    # Collect results based on flags
    results: list[dict[str, Any]] = []

    if args.samples_only or (not args.fixtures_only and not args.skills_only):
        results.extend(validate_all_samples(repo_root, args.diff_scoped))

    if args.fixtures_only or (not args.samples_only and not args.skills_only):
        results.extend(validate_all_fixtures(repo_root))

    if args.skills_only or (not args.samples_only and not args.fixtures_only):
        results.extend(validate_all_skills(repo_root))

    # Output results
    if args.json:
        print_json_output(results)
    else:
        print_summary_table(results)

    # Exit code: 0 if all passed, 1 if any failed
    all_passed = all(r.get("passed", False) for r in results)
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())