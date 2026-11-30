# Secure Review Skills

[![Validate](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml)

Four passive skills for static API authorization review in local source code. They read target source files only; they do not run the target app or tests or send network traffic. Within the inspected source scope, their instructions cover REST, GraphQL, and gRPC paths, including nested resolvers and RPCs.

**Built with:** portable Markdown Agent Skills plus Python standard-library tools for validation, installation, and structural evaluation. No service or API key is required. Documented install paths do not imply verified runtime behavior in each host; see [Compatibility](#compatibility).

<p align="center">
  <img src="assets/social-preview.png" alt="Authorization review, backed by evidence — four passive skills for local API source review with no live traffic." width="1280">
</p>

If these skills are useful to you, consider starring this repository.

## Try the sample report check

<p align="center">
  <img src="assets/sample-report-check.svg" alt="Illustrated view of the repository's fixture/structure validator output for the diff-scoped sample report check. Shows the exact command and its verified output. Structural/coordinate validation only — not an AI review or semantic correctness proof." width="960">
</p>

From the repository root, run this before installing skills. It checks a bundled diff-scoped sample report against its fixture (Python standard library only; no network access and no target code executed):

```bash
python scripts/evaluate_review.py evals/samples/sample-diff-scoped-review.md --repo-root . --fixture tenant-diff-scoped --diff-scoped
```

Verified output from that exact command (exit code 0):

```text
[PASS] Review validation succeeded for 'sample-diff-scoped-review.md'.
       Confirmed Findings: 1
       Unverified Concerns: 1
       Coordinates Verified on Disk: 9
       Diff-Scoped Findings Checked: 1
       Diff Hunk Citations Verified on Disk: 10
       Fixture Context: tenant-diff-scoped (manual review required)
       Notice: Evaluate semantic vulnerability correctness manually using evals/rubric.md.
```

The input being checked is the sample report at [evals/samples/sample-diff-scoped-review.md](evals/samples/sample-diff-scoped-review.md). This check verifies report structure and cited source/hunk coordinates only; it does not judge whether any finding is semantically correct. Semantic correctness still requires human review against [evals/rubric.md](evals/rubric.md) and [evals/fixtures/expected-results.md](evals/fixtures/expected-results.md). The fuller walkthrough is in [Example](#example) and [Evaluation](#evaluation); installation starts in [Quick start](#quick-start).

## Contents

- [Quick start](#quick-start)
- [Skills](#skills)
- [Example](#example)
- [Evaluation](#evaluation)
- [Limits](#limits)
- [Compatibility](#compatibility)
- [Project docs](#project-docs)

## Quick start

Install all four skills into your host's documented skill directory with the bundled installer (Python standard library only, no network access, no target code executed). Clone the repository, then run the installer from the cloned root (or use the script's relative path), and point `--project-dir` at the project you want the skills installed into:

```bash
git clone https://github.com/divyesh01/secure-review-skills.git
cd secure-review-skills
python scripts/install_skills.py --host codex --project-dir /path/to/my-project
```

Or install user-wide for all projects with `--user`:

```bash
python scripts/install_skills.py --host codex --user
```

On Windows PowerShell, use `python` and a Windows project path:

```powershell
python .\scripts\install_skills.py --host codex --project-dir 'C:\path\to\my-project'
python .\scripts\install_skills.py --host codex --user
```

This installs all four skills (`api-threat-model`, `authorization-review`, `evidence-based-findings`, `security-test-planner`) into the exact destination paths for the chosen host and scope:

| Host (`--host`) | Project scope (`--project-dir .`) | User-wide scope (`--user`) |
| --- | --- | --- |
| `codex` | `./.agents/skills/<skill-name>/` | `~/.agents/skills/<skill-name>/` |
| `claude` | `./.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` |
| `copilot` | `./.github/skills/<skill-name>/` | `~/.copilot/skills/<skill-name>/` |

The installer refuses to replace any destination that already exists. It reserves each skill directory with exclusive creation and rechecks paths while populating it; a destination that appears before reservation is refused, and a copy failure can leave a clearly reported partial destination that the installer never deletes automatically. These checks do not isolate against a hostile local process changing paths concurrently (see [Limits](#limits)). Preview the exact copies first with a dry run (writes no files):

```bash
python /path/to/secure-review-skills/scripts/install_skills.py --host codex --project-dir /path/to/my-project --dry-run
```

Or install a subset by repeating `--skill`:

```bash
python /path/to/secure-review-skills/scripts/install_skills.py --host codex --project-dir /path/to/my-project --skill authorization-review --skill evidence-based-findings
```

Verify what is installed at a destination — and whether each installed copy is valid and still matches this repository — with `--check` (writes nothing):

```bash
python /path/to/secure-review-skills/scripts/install_skills.py --host codex --project-dir /path/to/my-project --check
```

`--check` reports each skill as `OK` (installed, valid, matches the repository), `STALE` (installed but differs from this repository), `INVALID` (present but fails validation), or `MISSING`, and exits nonzero unless every requested skill is `OK`. The existing-destination refusal error points here, so after a refused install you can see exactly what is in place; to update a `STALE` skill, delete that skill folder yourself and re-run the install.

Manual alternative — copy complete skill folders from the cloned skills repository into your project's host skills directory yourself:

```bash
mkdir -p /path/to/my-project/.agents/skills
cp -r /path/to/secure-review-skills/skills/authorization-review /path/to/secure-review-skills/skills/api-threat-model /path/to/secure-review-skills/skills/security-test-planner /path/to/secure-review-skills/skills/evidence-based-findings /path/to/my-project/.agents/skills/
```

Or use GitHub CLI (`gh` 2.102.0+ recommended for `gh skill search`; preview first). GitHub CLI skills are in public preview and skills are unverified — always preview before installing. Advisory GHSA-qcwj-mr2r-2cx7: `gh` 2.90.0–2.101.0 have an argument-injection issue in interactive `gh skill search` that can write attacker-controlled skills outside the chosen destination if a malicious result is selected; non-interactive/JSON search is unaffected; fixed in 2.102.0. Direct `gh skill preview` and `gh skill install` are not affected.

```bash
gh skill preview divyesh01/secure-review-skills authorization-review
```

Inspect the preview before installing; GitHub does not verify skill contents. If the instructions and scope look right, install:

```bash
gh skill install divyesh01/secure-review-skills authorization-review --agent codex --scope project
```

See GitHub's [agent skills installation guide](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) for current CLI requirements and supported hosts. Reference: [gh skill manual](https://cli.github.com/manual/gh_skill), [GHSA-qcwj-mr2r-2cx7 advisory](https://github.com/cli/cli/security/advisories/GHSA-qcwj-mr2r-2cx7).

These are documented install paths only; runtime host compatibility is explicitly unverified and no benchmark results are published (see [Compatibility](#compatibility)).

Review each `SKILL.md` before loading it. Validate repository metadata and fixtures:

```bash
python scripts/validate_skills.py --check-fixtures
```

First use — paste this one prompt into your host with all four skills installed to review your own code or diff:

```text
Review my own code with all four installed skills applied to my current changes (git diff plus the changed files under <path-to-my-project>):
1. api-threat-model: inventory ingress endpoints, handlers, and trust boundaries.
2. authorization-review: trace request paths and tenant/object scoping on those endpoints.
3. security-test-planner: produce a non-executed authorization test matrix for the risky paths.
4. evidence-based-findings: report findings partitioned by confidence, each with exact file:line evidence, and mark any uninspected middleware or policy engine UNVERIFIED.
Expected structured output: an endpoint inventory, finding candidates with file:line citations, a scenario test matrix, and a final structured report.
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

Validate a diff-scoped report against the diff-review contract (`--diff-scoped` additionally requires a per-finding `Classification` limited to `INTRODUCED BY DIFF`, `PRE-EXISTING`, `UNCHANGED`, `UNKNOWN`, a separate `Diff Hunk Location` field, and bounds-checks cited hunk lines against the cited patch file; it never scores whether a classification is correct for that diff):

```bash
python scripts/evaluate_review.py evals/samples/sample-diff-scoped-review.md --repo-root . --fixture tenant-diff-scoped --diff-scoped

# Maintainer-wide: same contract check across every diff-scoped sample
python scripts/batch_validate.py --repo-root . --diff-scoped
```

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
- The installer rejects source and destination symlinks or junctions it detects, but it does not isolate against a hostile local process changing paths during installation.
- Explicit non-guarantees (not SAST, no vulnerability guarantee) and data-handling details: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md#explicit-non-guarantees-not-sast-no-vulnerability-guarantee-no-external-privacy-guarantee).

## Compatibility

| Host | Project scope | User-wide scope |
| --- | --- | --- |
| OpenAI Codex | `.agents/skills/<skill-name>/` | `~/.agents/skills/<skill-name>/` |
| Anthropic Claude Code | `.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` |
| GitHub Copilot | `.github/skills/`, `.agents/skills/`, or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` |

Documented install paths only; runtime host compatibility is explicitly unverified. A supplemental OpenCode offline structural smoke test and skill discovery check passed, but this is not an officially supported host and does not constitute runtime validation for Codex/Claude/Copilot (Codex sandbox setup failed, Claude Code unauthenticated, Copilot CLI unavailable). No benchmark results are published. See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

Pre-release status (v0.1.0 pending): [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md).

## Project docs

- [Roadmap](ROADMAP.md)
- [Project brief](docs/PROJECT_BRIEF.md)
- [AppSec reviewer guide](docs/APPSEC_REVIEWER_GUIDE.md)
- [Compatibility](docs/COMPATIBILITY.md)
- [Release readiness](docs/RELEASE_READINESS.md)
- [Feedback template](docs/FEEDBACK_TEMPLATE.md)
- [Reference study](docs/REFERENCE_STUDY.md)

## Contributing and security

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SECURITY.md](SECURITY.md)
- Report a bug, request a feature, or report host compatibility via the [issue forms](https://github.com/divyesh01/secure-review-skills/issues/new/choose); blank issues are welcome too. Tester feedback: use the [Tester feedback issue form](https://github.com/divyesh01/secure-review-skills/issues/new?template=user_feedback.yml) (structured on [docs/FEEDBACK_TEMPLATE.md](docs/FEEDBACK_TEMPLATE.md)) or see the open request for independent testers in [issue #1](https://github.com/divyesh01/secure-review-skills/issues/1). Security vulnerabilities: [SECURITY.md](SECURITY.md) only.

## Maintainer

Maintained by [@divyesh01](https://github.com/divyesh01). See the [contributors page](https://github.com/divyesh01/secure-review-skills/graphs/contributors) for all contributors.

## License

MIT. See [LICENSE](LICENSE).
