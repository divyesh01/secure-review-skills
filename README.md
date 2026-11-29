# Secure Review Skills

[![Validate](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/divyesh01/secure-review-skills/actions/workflows/validate.yml)

Secure Review Skills is a four-skill pack for reviewing API authorization in local source code with an AI coding assistant. The skills are passive: they read files on disk and do not run the application, execute tests, or send network requests. Each skill is designed to stand alone, and the four can also be chained from ingress discovery to final reporting.

The skills use the directory and `SKILL.md` format defined by the [Agent Skills Specification](https://agentskills.io/specification).

---

## Review Sequence

Use any skill on its own, or follow this sequence for a complete source review:

1. **`skills/api-threat-model` — Ingress Inventory**<br>
   Discovers entry points, HTTP handlers, transport methods, and caller trust boundaries across the codebase. It maps where unauthenticated and credentialed requests enter the application and catalogs exposed endpoints.

2. **`skills/authorization-review` — Pathway Tracing**<br>
   Follows individual request paths from router registration through authentication filters, handler logic, and data storage queries. It verifies whether object lookups and state mutations explicitly scope data access to the caller's validated identity context.

3. **`skills/security-test-planner` — Non-Executed Test Design**<br>
   Formulates declarative test matrices for positive access flows, cross-tenant isolation, and negative authorization boundaries using synthetic identities. It defines test scenarios without compiling test code, launching test harnesses, or dispatching network traffic.

4. **`skills/evidence-based-findings` — Partitioned Reporting**<br>
   Compiles code review findings into a structured summary that strictly separates statically verified findings (backed by exact source file and line coordinates) from uninspected areas and uncertainties marked as `UNKNOWN` or `UNVERIFIED`.

---

## Installation

To install, copy complete individual folders from the `skills/` directory into your host environment's designated skills folder.

### Documented Host Locations

| Host Environment | Project Scope | User-Wide Scope |
| :--- | :--- | :--- |
| **Codex** | `.agents/skills/` | `~/.agents/skills/` |
| **Claude Code** | `.claude/skills/` | `~/.claude/skills/` |
| **GitHub Copilot** | `.github/skills/`, `.agents/skills/`, or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` |

> [!NOTE]
> These are documented folder locations, not runtime compatibility test results. Runtime compatibility with these hosts remains unverified. See the official [Claude Code skills guide](https://code.claude.com/docs/en/skills), [GitHub Copilot skills guide](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills), and [Codex CLI reference](https://developers.openai.com/api/reference/cli) for host-specific details.

### Install with GitHub CLI

`gh skill` is in public preview and requires GitHub CLI 2.90.0 or later. GitHub recommends previewing a skill before installing it because published skills are not verified by GitHub. Preview the instructions first:

```bash
gh skill preview divyesh01/secure-review-skills authorization-review
```

If the instructions and scope look right, install the skill:

```bash
gh skill install divyesh01/secure-review-skills authorization-review --agent codex --scope project
```

Review each `SKILL.md` before loading it into an assistant. See GitHub's [agent skills installation guide](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) for current CLI requirements and supported hosts.

---

## Example Request

Once placed in your agent's skills path, you can prompt an assistant to audit an API boundary:

```text
Inspect the order processing handlers under `src/controllers/orders/` using `authorization-review`.
Trace the incoming request path from routing down to the ORM query in `src/repositories/orders.ts`.
Verify whether tenant filtering is enforced on the database query or if the `orderId` is retrieved without scoping.
Do not execute tests or modify code. Format your observations using `evidence-based-findings`, marking any uninspected middleware as UNVERIFIED.
```

For real-world workflows (PR diff reviews, BOLA audits, BFLA checks, external policy triage), see the [AppSec Reviewer Guide](docs/APPSEC_REVIEWER_GUIDE.md).

---

## Review Evaluation & Verification Tooling

To ensure review reports adhere to evidence-grounding standards and contain accurate coordinates, the repository includes a zero-dependency offline review evaluator (`scripts/evaluate_review.py`):

```bash
# Validate review structure, reject path escapes, and verify cited 1-based coordinates on disk
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --repo-root .

# Supply optional fixture context for manual review against evals/rubric.md
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --fixture tenant-unscoped
```

The evaluator enforces canonical report structure (`### [FINDING-XX] Title` or explicit `*(None)*`), fails closed on duplicate sections, malformed nonempty confirmed content, and unsupported finding-like headings outside fenced code, parses coordinates strictly from the `Source Coordinates` field, requires repository-relative paths without parent directory traversal, and bounds line coordinates against physical newline-delimited lines on disk across UTF-8 and UTF-16 encodings.

> [!NOTE]
> **Validation Scope & Manual Review Notice**: The offline tool validates report structure, syntax, epistemic tags, repository-relative coordinates, and file line bounds only. It does **not** score semantic vulnerability correctness or evaluate model security competence with regex. The `--fixture` flag supplies optional context with status `manual_review_required`. True semantic correctness and finding accuracy must be evaluated manually by human reviewers using [`evals/rubric.md`](evals/rubric.md) and [`evals/fixtures/expected-results.md`](evals/fixtures/expected-results.md).

Reference review artifacts demonstrating compliant output formats are available under `evals/samples/`:
- `evals/samples/sample-tenant-unscoped-review.md`: Confirmed tenant-unscoped flaw (BOLA/IDOR).
- `evals/samples/sample-external-policy-review.md`: Disciplined handling of uninspected external policy engine (`UNKNOWN`).
- `evals/samples/sample-role-bypass-review.md`: Confirmed missing role check on mutative deletion (BFLA).

---

## Project Status & Evaluation Transparency

This repository is a public pre-release. There is no tagged `v0.1.0` release, and no benchmark results or cross-host runtime compatibility claims are being made. The project includes synthetic review fixtures and manual scoring instructions for human evaluation; automated agent benchmarks, model scoring runs, and cross-host runtime tests have not been conducted.

The optional evaluator and test tooling was run on Python 3.12 and uses only the Python standard library. No lower Python version is claimed as supported without separate evidence.

The project makes no claims about vulnerability detection coverage, correctness rates, or benchmark standings.

## Project Documents

- [AppSec Reviewer Guide](docs/APPSEC_REVIEWER_GUIDE.md): practical workflows, prompt templates for 5 scenarios, and triage decision trees.
- [Project brief](docs/PROJECT_BRIEF.md): audience, scope, limitations, and v0.1 acceptance criteria.
- [Reference study](docs/REFERENCE_STUDY.md): design lessons from related open-source skill repositories.
- [Host compatibility](docs/COMPATIBILITY.md): documented install paths and current runtime verification status.
- [Release readiness](docs/RELEASE_READINESS.md): the ten-step launch plan, current status, and release gates.
- [Feedback template](docs/FEEDBACK_TEMPLATE.md): a structured form for trial reports and developer feedback.

---

## Scope & Limitations

- **Source inspection only**: Skills operate exclusively on local files. They do not execute application binaries, run unit test suites, send HTTP requests, or probe network endpoints.
- **External tier invisibility**: Defenses implemented upstream—such as API gateway routing, cloud load balancer headers, reverse-proxy authentication, or external identity providers—cannot be validated through local source and must be tagged as `UNKNOWN` or `UNVERIFIED`.
- **Model reasoning variation**: While skills define explicit rules and guardrails, the thoroughness and precision of the review depend on the capabilities of the underlying language model executing the workflow.
- **Passive test planning**: The test planner designs conceptual scenario matrices and negative test cases; it does not produce executable test scripts or trigger dynamic security fuzzing.

---

## License

This project is licensed under the terms of the MIT License.
