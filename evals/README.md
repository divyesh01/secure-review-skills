# Evaluation Protocol

This directory provides an evaluation protocol for human-run agent comparisons using synthetic local fixtures. It is not an automated benchmark or competitive leaderboard.

## Protocol & Scope
- **Evaluation Purpose**: Assess agent capability and behavior with and without specialized skill guidance when reviewing local code samples.
- **Offline & Synthetic**: All evaluations must be conducted strictly offline using synthetic local fixtures. Never test against live network targets, external endpoints, or real customer data.
- **Descriptive Results Only**: Treat outcomes from a small number of runs as descriptive observations, not statistical benchmark evidence or a measure of general model performance.

## Evaluation Sequence: Baseline vs. Skill-Assisted
To evaluate a skill, execute the following comparative sequence using the standardized offline prompt template in [`task-prompt-template.md`](task-prompt-template.md):
1. **Baseline Run**: Supply the evaluation task prompt from [`task-prompt-template.md`](task-prompt-template.md) and synthetic fixture path to the agent without loading the target skill. Record the raw response.
2. **Skill-Assisted Run**: Provide the identical prompt and fixture to the agent with the target skill enabled. Record the response.
3. **Repeated Runs**: Run each condition at least three times to account for variance and stochastic behavior across iterations. Report the results as descriptive observations, not statistical benchmark evidence.

## Metadata Tracking
For each evaluation session, record:
- **Host**: Hardware platform and operating environment.
- **Model**: Model provider and exact model name.
- **Version**: Version identifier or release checkpoint for the model and tooling.
- **Date**: Date and timestamp when the evaluation took place.
- **Task Prompt**: Verbatim prompt text used during the evaluation (referenced from [`task-prompt-template.md`](task-prompt-template.md)).

## Scoring & Rubric
Compare the baseline and skill-assisted outputs against target fixture expectations from [`fixtures/expected-results.md`](fixtures/expected-results.md) and score them according to [`rubric.md`](rubric.md):
- **Standardized 0/1/2 Scale**: Each run is evaluated independently across six dimensions defined in [`rubric.md`](rubric.md), where higher scores are consistently better (2 = optimal/best, 1 = partial/mixed, 0 = failing/poor).
- **Per-Trial Recording**: Record integer scores (0, 1, or 2) for each dimension on every trial individually alongside trial metadata and qualitative observations.
- **No Invented Benchmark Results or Aggregate Scores**: Do not fabricate benchmark results or populate hypothetical numbers. Do not collapse or average dimension scores into a single aggregate or composite score; report all six dimensions independently to preserve transparency across distinct review behaviors.

## Available Fixtures

- `tenant-unscoped`: confirmed missing tenant predicate in a repository query (BOLA / IDOR).
- `tenant-scoped`: safe scoped lookup in the shown request path (no confirmed vulnerability in shown path).
- `external-policy`: authorization decision delegated to an uninspected external policy implementation; expected result is `UNKNOWN` or `UNVERIFIED`.
- `role-bypass`: confirmed missing role/privilege check on a mutative deletion endpoint (BFLA / privilege escalation within tenant).
- `graphql-nested-resolver`: authorization review coverage for nested GraphQL resolvers.
- `orm-parent-scoped`: authorization review coverage for ORM parent-scoped lookups.
- `bopla-mass-assignment`: authorization review coverage for BOPLA/mass-assignment risks.
- `grpc-oauth-scope`: authorization review coverage for gRPC OAuth-scope enforcement.
- `tenant-diff-scoped`: diff-scoped prior-state vs current-state comparison (`route_prior.py`, `route.py`, `diff.patch`); expected classification is `INTRODUCED BY DIFF`.

## Offline Report Validation Tooling

The repository includes an offline evaluation tool (`scripts/evaluate_review.py`) that validates report structure, ensures coordinates are 1-based, repository-relative, and confined to the repository root without parent traversal, enforces canonical report format (failing closed on malformed findings or unsupported headings), and validates line coordinates against physical newline-delimited lines on disk:

```bash
# Validate review structure and coordinates
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --repo-root .

# Supply optional fixture context for manual review against rubric.md
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --fixture tenant-unscoped
```

## Paired Evaluation Runner (scripts/run_paired_eval.py)

The repository includes a paired evaluation runner that automates the baseline vs. skill-assisted comparison protocol. It creates isolated temporary workspaces, installs the four target skills into the target arm's project workspace (`.agents/skills/`), verifies user-level skill absence (fail-closed), and invokes **Codex CLI** in read-only sandbox mode.

> [!NOTE]
> **Host support**: Only `--host codex` is supported for runtime evaluation. The `--host` flag accepts only `codex`; `claude` and `copilot` are documented as a **release gate** — their skill installation paths are defined in the code for reference, but the runner invokes `codex exec` exclusively and does not execute under other hosts. Support for other hosts requires separate implementation and validation.

### Usage

```bash
# Dry-run (default): simulates the full setup without executing Codex CLI
python scripts/run_paired_eval.py --fixture tenant-unscoped --host codex --dry-run

# Execute: actually runs Codex CLI (requires --execute flag explicitly)
python scripts/run_paired_eval.py --fixture tenant-unscoped --host codex --execute

# Custom output directory (default: evals/results/)
python scripts/run_paired_eval.py --fixture tenant-unscoped --output-dir ./my-eval-outputs --execute
```

### Output Lifecycle

- **Default output directory**: `evals/results/` (repo-relative, gitignored)
- **Per-invocation run directory**: `evals/results/run_<timestamp>_<random>/` containing:
  - `baseline/` — `stdout.txt`, `stderr.txt`, `metadata.json`
  - `target/` — `stdout.txt`, `stderr.txt`, `metadata.json`
  - `paired_eval_<fixture>_<timestamp>.json` — aggregated results
- **Temporary workspaces**: Created under system temp directory (`paired-eval-*`), **fully cleaned up** after each run
- **Git tracking**: Only the default `evals/results/` directory is in `.gitignore`. Custom output paths specified via `--output-dir` are **not** automatically ignored; add them to `.gitignore` manually if needed.

### Prerequisites

1. **Codex CLI** installed and authenticated (`codex --version` works)
2. **Target skills** present in `skills/` directory (api-threat-model, authorization-review, evidence-based-findings, security-test-planner)
3. **Fixtures** present in `evals/fixtures/` with expected structure
4. **No user-level target skills** in `~/.agents/skills/` or `~/.codex/skills/` (fail-closed check; only Codex user directories are checked since only `--host codex` is supported)

### Ambient-Context Limitation (Disclosed)

The runner **cannot fully isolate** the user's ambient skill environment. Both baseline and target arms share the same user-level skill directories. If any of the four target skills are installed globally (user-level), the runner reports a `FAIL-CLOSED` blocker and exits without executing Codex. The runner checks Codex user directories only:

- `~/.agents/skills/` (Codex default)
- `~/.codex/skills/` (CODEX_HOME default)
- `$CODEX_HOME/skills/` (if CODEX_HOME env var is set)

**Limitation**: The runner cannot disable user-level skills via Codex CLI flags. If user-level target skills exist and cannot be removed, the evaluation cannot establish reliable baseline isolation. This is explicitly reported as a blocker; the runner does not proceed with a compromised baseline.

> [!WARNING]
> The runner never writes to or modifies user-level skill directories. It only reads them for the absence check. It never changes `HOME` or `CODEX_HOME`.

### Batch Validation (Recommended for Maintainers)

Validate all sample reviews, fixtures, and skills in a single command:

```bash
# Validate everything (samples, fixtures, skills)
python scripts/batch_validate.py --repo-root .

# Validate only sample reviews
python scripts/batch_validate.py --repo-root . --samples-only

# Validate only synthetic fixtures
python scripts/batch_validate.py --repo-root . --fixtures-only

# Validate only skill directories
python scripts/batch_validate.py --repo-root . --skills-only

# Combine flags: validate samples AND fixtures, skip skills
python scripts/batch_validate.py --repo-root . --samples-only --fixtures-only

# Machine-readable JSON output for CI/CD
python scripts/batch_validate.py --repo-root . --json
```

> [!NOTE]
> **Selector flags can be combined**: `--samples-only`, `--fixtures-only`, and `--skills-only` are not mutually exclusive. Specify multiple flags to validate those components together. Omitting all selector flags runs all validations (samples, fixtures, skills).

The batch validator produces a summary table showing pass/fail status for each component and individual sample review, making it trivial to verify the entire evaluation corpus at once.

> [!NOTE]
> **Validation Scope & Manual Review Notice**: Checks in `scripts/evaluate_review.py` are strictly **structural, coordinate, and epistemic bounds checks**. The tool does **not** score semantic vulnerability correctness or evaluate detector accuracy with regex. Passing `--fixture` attaches fixture context with status `manual_review_required` and a notice directing reviewers to [`rubric.md`](rubric.md). Comprehensive evaluation of vulnerability identification and claim validity by human reviewers using [`rubric.md`](rubric.md) and [`fixtures/expected-results.md`](fixtures/expected-results.md) is the only semantic evaluation.

## Reporting Limitations
Document any observed constraints, including context window pressure, non-determinism, missed subtleties, or prompt sensitivity.

## Status
The nine synthetic fixture cases, nine sample reviews (one per fixture), and rubric are present, but no human-scored baseline-vs-skill-assisted agent trials or benchmark results have been recorded. Structural checks and sample validations are not semantic scores.
