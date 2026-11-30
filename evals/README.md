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
