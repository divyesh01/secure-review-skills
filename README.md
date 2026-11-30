# Secure Review Skills

[![Validate](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml)

Four passive skills for static API authorization review in local source code. They read target source files only; they do not run the target app or tests or send network traffic. Within the inspected source scope, their instructions cover REST, GraphQL, and gRPC paths, including nested resolvers and RPCs.

## Contents

- [Quick start](#quick-start)
- [Skills](#skills)
- [Example](#example)
- [Evaluation](#evaluation)
- [Limits](#limits)
- [Compatibility](#compatibility)
- [Project docs](#project-docs)

## Quick start

Copy complete skill folders into your host's skills directory:

```bash
mkdir -p .claude/skills
cp -r skills/authorization-review .claude/skills/
```

Or use GitHub CLI (`gh` 2.90.0+, public preview; preview first):

```bash
gh skill preview divyesh01/secure-review-skills authorization-review
```

Inspect the preview before installing; GitHub does not verify skills. If the instructions and scope look right, install:

```bash
gh skill install divyesh01/secure-review-skills authorization-review --agent codex --scope project
```

See GitHub's [agent skills installation guide](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) for current CLI requirements and supported hosts.

Review each `SKILL.md` before loading it. Validate repository metadata and fixtures:

```bash
python scripts/validate_skills.py --check-fixtures
```

## Skills

| Skill | Use for | Typical output |
| --- | --- | --- |
| `api-threat-model` | Ingress, handlers, and trust boundaries | endpoint inventory |
| `authorization-review` | Request paths and tenant/object scoping | finding candidates |
| `security-test-planner` | Non-executed authorization test matrices | scenario matrix |
| `evidence-based-findings` | Partitioned, evidence-grounded reporting | structured report |

Use any skill alone, or chain them as ingress inventory -> pathway tracing -> test planning -> reporting.

## Example

Review a bundled fixture and validate the report structure:

```text
Review evals/fixtures/tenant-unscoped/route.py with authorization-review and evidence-based-findings.
Trace ingress, identity, and tenant scoping; cite exact file:line coordinates.
Mark uninspected middleware or policy engines as UNVERIFIED.
```

```bash
# Checks the included sample report against its fixture context
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --repo-root . --fixture tenant-unscoped
```

See [docs/APPSEC_REVIEWER_GUIDE.md](docs/APPSEC_REVIEWER_GUIDE.md) for PR-diff, BOLA, BFLA, and policy-triage workflows.

## Evaluation

The repository provides synthetic fixtures, a rubric, and an offline structural evaluator. No benchmark results or model scores are published.

**Diff-scoped regression workflow**: See the PR diff-scoped authorization review workflow in [docs/APPSEC_REVIEWER_GUIDE.md](docs/APPSEC_REVIEWER_GUIDE.md) and the corresponding sample report at [evals/samples/sample-diff-scoped-review.md](evals/samples/sample-diff-scoped-review.md).

```bash
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --repo-root .
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --repo-root . --fixture tenant-unscoped
```

**Batch validation (recommended for maintainers)** — validate all sample reviews, fixtures, and skills in one command:

```bash
python scripts/batch_validate.py --repo-root .
```

See [evals/README.md](evals/README.md) for selective validation flags (`--samples-only`, `--fixtures-only`, `--skills-only`) and JSON output (`--json`) for CI/CD integration.

`scripts/evaluate_review.py` checks report structure and cited source coordinates only; it does not determine semantic vulnerability correctness. The `--fixture` flag supplies manual-review context (`manual_review_required`) and is not benchmark results. Score semantic correctness manually using [evals/rubric.md](evals/rubric.md) and [evals/fixtures/expected-results.md](evals/fixtures/expected-results.md).

References: [evals/rubric.md](evals/rubric.md), [evals/fixtures/expected-results.md](evals/fixtures/expected-results.md), [evals/task-prompt-template.md](evals/task-prompt-template.md), [evals/README.md](evals/README.md).

## Limits

- Source inspection only: skills analyze target source files; they do not run the target application or its tests, or send network traffic. Repo-local commands such as the evaluator are separate tooling.
- Upstream defenses (gateways, proxies, identity providers) cannot be validated locally and must be marked `UNKNOWN` or `UNVERIFIED`.
- Test planning defaults to declarative matrices/pseudocode. Code-looking snippets may be included only as labeled inert text when an existing test framework and an in-process/mocked harness are evidenced; drafts are never saved or run, and planning never involves live network traffic or fuzzing.
- Review quality depends on the executing model's reasoning.
- Explicit non-guarantees (not SAST, no vulnerability guarantee) and data-handling details: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md#explicit-non-guarantees-not-sast-no-vulnerability-guarantee-no-external-privacy-guarantee).

## Compatibility

| Host | Project scope | User-wide scope |
| --- | --- | --- |
| OpenAI Codex | `.agents/skills/<skill-name>/` | `~/.agents/skills/<skill-name>/` |
| Anthropic Claude Code | `.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` |
| GitHub Copilot | `.github/skills/`, `.agents/skills/`, or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` |

Documented install paths only; runtime host compatibility is explicitly unverified, and there are no published benchmark results. See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

Pre-release status (v0.1.0 pending): [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md).

## Project docs

- [Project brief](docs/PROJECT_BRIEF.md)
- [AppSec reviewer guide](docs/APPSEC_REVIEWER_GUIDE.md)
- [Compatibility](docs/COMPATIBILITY.md)
- [Release readiness](docs/RELEASE_READINESS.md)
- [Feedback template](docs/FEEDBACK_TEMPLATE.md)
- [Reference study](docs/REFERENCE_STUDY.md)

## Contributing and security

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SECURITY.md](SECURITY.md)

## Maintainer

`@divyesh01` is the current sole contributor, as GitHub listed on 2026-11-29. See the [contributors page](https://github.com/divyesh01/secure-review-skills/graphs/contributors).

## License

MIT. See [LICENSE](LICENSE).
" filePath: "C:\Users\divye\Documents\Codex\2026-11-28\i-m-thinking\work\secure-review-skills-readme\README.md"
