# Roadmap

This roadmap tracks what exists today and what is planned next for Secure Review Skills. It is intentionally undated: milestones are completed when their evidence exists, not when a date arrives. Status is grounded in [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md) and [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md).

## Completed

- **Four skills** conforming to the Agent Skills Specification: `api-threat-model`, `authorization-review`, `security-test-planner`, `evidence-based-findings` (`skills/`).
- **Synthetic evaluation fixtures**: nine isolated fixtures with ground truth (`evals/fixtures/`, `evals/fixtures/expected-results.md`).
- **Evaluation protocol**: task prompt template (`evals/task-prompt-template.md`), six-dimension rubric (`evals/rubric.md`), and offline structural evaluator (`scripts/evaluate_review.py`).
- **Tests and validator**: zero-dependency validator (`scripts/validate_skills.py`) and a unit test suite (`tests/`) that passes locally (146 tests OK, 7 platform-dependent skips), with platform-dependent tests skipped where the platform lacks the required capability (e.g. Windows symlink test).
- **CI**: least-privilege GitHub Actions workflow (`.github/workflows/validate.yml`); passing remote run on commit `5a28cfd` (GitHub Actions run `46469934503`) recorded in [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md).
- **Public pre-release repository**: MIT-licensed, published to GitHub `main` at commit `5a28cfd`.
- **Community scaffolding**: this roadmap, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), structured issue forms (`.github/ISSUE_TEMPLATE/`), and a feedback template ([docs/FEEDBACK_TEMPLATE.md](docs/FEEDBACK_TEMPLATE.md)).

## Planned (not yet done)

| Next action | Completion evidence |
| --- | --- |
| Verify runtime host compatibility in at least two agent hosts (Codex, Claude Code, Copilot) | Smoke tests executed with skills loaded; logged traces added to [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md). Today: **unverified** — local environment blockers (unauthenticated CLI, sandbox provisioning, Copilot not installed) halted attempts. |
| Run paired baseline-vs-skill-assisted trials on all nine fixtures in a verified host | Scored results recorded against `evals/rubric.md` with host, model, prompt, and condition. Today: **no benchmark results or model scores are published**. |
| Collect external developer feedback via the **Tester feedback** issue form (based on [docs/FEEDBACK_TEMPLATE.md](docs/FEEDBACK_TEMPLATE.md)) | Completed tester reports gathered and reviewed; resulting skill revisions documented. Today: **no external feedback has been collected**. |
| Publish the tagged `v0.1.0` release | GitHub release tag and notes exist. Today: **no release tag exists** (`git ls-remote --tags origin` returns no tags); it waits on the runtime, trials, and feedback gates above. |

## How to help

- Report host/runtime compatibility through the **Host compatibility** issue form.
- Report bugs via the **Bug report** form; propose ideas via **Feature request**.
- Send tester feedback through the **Tester feedback** issue form (structured on [docs/FEEDBACK_TEMPLATE.md](docs/FEEDBACK_TEMPLATE.md)).
- Security vulnerabilities: follow [SECURITY.md](SECURITY.md), never public issues.
