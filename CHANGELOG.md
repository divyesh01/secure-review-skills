# Changelog

## Unreleased

- Add Ubuntu/macOS/Windows CI matrix, clearer clone-and-run quick start, and stricter UNRATED and inert-fixture evidence guidance.
- Refresh the release-readiness tracker and roadmap against public `main` at `5a28cfd` and its successful GitHub Actions run; document the remaining runtime, paired-evaluation, and external-feedback gates.
- Security fix in `scripts/install_skills.py`: reject symlinks and Windows reparse points (junctions) inside a source skill before validation and staging. The preflight scan includes the skill root; the staged scan catches preserved symlinks. Windows junctions present during preflight are rejected, while concurrent replacement of a source junction remains outside the check's guarantee. `shutil.copytree(symlinks=True)` preserves ordinary symlinks for staged rejection. Added destination race guards after exclusive directory reservation and before each staged-file rename, with regression tests for source symlinks, junctions, staged-link injection, and destination-junction replacement.
- Align the canonical evidence-based findings format with diff-scoped reviews: conditional `Classification` and `Diff Hunk Location` fields, evaluator-compatible field syntax, and explicit provenance-only limits.
- Add `--diff-scoped` validation mode to `scripts/evaluate_review.py` and a matching `--diff-scoped` flag on `scripts/batch_validate.py`, enforcing the diff-scoped authorization review contract already defined in `skills/authorization-review/SKILL.md`: per-finding `Classification` limited to `INTRODUCED BY DIFF` / `PRE-EXISTING` / `UNCHANGED` / `UNKNOWN`, a separate `Diff Hunk Location` field, and bounds-checking of cited hunk lines against the cited patch file on disk. Structural and epistemic only; classification correctness for a specific diff is never scored by regex. Documented in `README.md` and `docs/APPSEC_REVIEWER_GUIDE.md` and covered by new unit tests.
- Add `--check` mode to `scripts/install_skills.py`: inspect a host destination without writing, reporting each skill as `OK` / `STALE` / `INVALID` / `MISSING` (validated and hash-compared against the repository source), and point the never-overwrite refusal error at `--check`.
- Add a copy-pasteable offline sample-report check and update the release-readiness tracker with current remote-main CI evidence and candidate gates; clarify installation and tester-feedback instructions.
- Add comprehensive Application Security Reviewer Guide and prompt cookbook (`docs/APPSEC_REVIEWER_GUIDE.md`) covering 5 practical review scenarios (PR diff review, multi-tenant BOLA deep-dive, BFLA audit, external policy triage, QA test planning).
- Add deterministic offline review evaluator tool (`scripts/evaluate_review.py`) validating structural integrity, coordinate syntax and disk bounds, epistemic discipline, and providing optional fixture context for manual rubric review.
- Add fourth synthetic static-review fixture (`role-bypass`) demonstrating Broken Function Level Authorization (BFLA), with answer key and evaluation rubric criteria.
- Add three exemplar sample review reports under `evals/samples/` (`sample-tenant-unscoped-review.md`, `sample-external-policy-review.md`, `sample-role-bypass-review.md`).
- Extend skill validator with `--check-fixtures` capability and expand the automated test suite to 67 unit tests with deterministic evaluator regression coverage.
- Add four evidence-first, local-source-only API security review skills.
- Add three synthetic fixtures, a ground-truth answer key, a standardized offline prompt, and a human-run scoring rubric.
- Add a standard-library skill validator, 27 unit tests, and a least-privilege GitHub Actions workflow.
- Document installation locations, security boundaries, contribution guidance, and the MIT license.
- Add the project brief, reference study, host compatibility report, feedback template, and ten-step release-readiness plan.
- Publish the public GitHub repository and receive a successful initial Actions run; refresh the workflow actions to current Node.js 24 releases.
