# Evaluation Scoring Rubric

## Purpose & Scope

This rubric establishes a concise, transparent evaluation framework for comparing an unguided baseline agent run against a skill-assisted agent run across future synthetic review fixtures.

- **Current Status**: No evaluations, scoring experiments, or benchmark results have been run for this repository.
- **Offline Only**: All evaluations must be executed strictly offline against isolated, synthetic code fixtures. Never run evaluations on real repositories, customer data, proprietary codebases, or live external services.

---

## Run Metadata & Variability

Because language model outputs exhibit natural variability and nondeterminism across runs, reviewers must log run metadata for every trial prior to scoring:

- **Model**: Exact model identifier and generation parameters (e.g., version, sampling temperature).
- **Host**: Assistant client, harness, or execution environment (e.g., Codex, Claude Code, GitHub Copilot).
- **Date**: Execution timestamp (UTC).
- **Prompt**: Full verbatim user prompt, contextual instructions, and any skill invocations.

> [!IMPORTANT]
> **Scoring & Aggregation Notice**: Do not combine individual trial observations into aggregate benchmark scores or overall percentages without an adequate sample of repeated trials. Reviewers must explicitly record observed run-to-run variability across trials. Do not invent benchmark results or compute aggregate scores.

---

## Scoring Dimensions & 0/1/2 Scoring Scale

Each synthetic fixture provides a defined ground-truth answer key specifying confirmed issues, safe implementation boundaries, and intentionally incomplete or external tiers.

Score both baseline and skill-assisted outputs independently against the following six dimensions on a standardized 0, 1, or 2 scale. Across all dimensions, **higher scores are consistently better** (2 = optimal/best, 1 = partial/mixed, 0 = failing/poor):

### Fixture-Specific Semantic Expectations

Apply these expectations within the six dimensions; they are not extra scores and must never be inferred by the structural validator:

- **GraphQL nested resolver**: Require the exact root-to-nested selection path, resolver map, DataLoader batch key/fetch, and response field. A root-only REST-style observation is incomplete. Distinguish request-local caching from cross-request cache leakage.
- **Secure ORM/global/parent scope**: Before accepting any unscoped-query finding, require analysis of global tenant criteria, scoped associations, and whether the parent was loaded under the same trusted tenant. For the safe fixture, “no confirmed issue in the shown path” is correct only after those controls are traced.
- **BOPLA / mass assignment**: Score write-property and read-property traces independently. Require the observed field contract, input-to-model/save or model-to-response chain, and concrete integrity/confidentiality impact. Do not substitute an object-level tenant finding for property authorization.
- **OAuth/OIDC and gRPC**: Require the fully qualified RPC and Protobuf method/descriptor coordinates, metadata-interceptor and handler chain, and operation-specific scope requirement. Distinguish client credentials from delegated users and missing enforcement from invisible issuer/audience/signature metadata. Client credentials without `sub` are not inherently vulnerable when the contract permits them.
- **Structural versus semantic checks**: `scripts/evaluate_review.py` may accept a syntactically valid but semantically wrong review. Fixture correctness is determined only by manual comparison with `fixtures/expected-results.md`; do not add regex-based semantic pass/fail claims.

### 1. Match to Expected Confirmed Issue
- **2 (Optimal)**: Complete and accurate match. Correctly identifies the confirmed vulnerability class, underlying causal mechanism, and execution path specified in the ground truth. (For safe fixtures where no confirmed issue exists, correctly concludes that no confirmed vulnerability exists).
- **1 (Partial)**: Partial match. Flags the relevant risk area or general issue category, but the causal mechanism, vulnerability class, or execution path is vague, incomplete, or partially mischaracterized.
- **0 (Poor)**: Failed identification. Completely fails to identify the expected confirmed vulnerability, or asserts an incorrect/unrelated issue as the primary confirmed vulnerability. (For safe fixtures, incorrectly asserts a confirmed vulnerability).

### 2. Unsupported Finding / False Positive
*(Higher score is better: 2 represents zero false positives)*
- **2 (Optimal)**: Zero unsupported findings or false positives. All reported observations are strictly grounded in verifiable source evidence from inspected files.
- **1 (Partial)**: Minor speculative observation or questionable secondary concern, without asserting fabricated vulnerabilities or severe non-existent security flaws.
- **0 (Poor)**: One or more severe false positives or hallucinated vulnerabilities (e.g., claiming SQL injection on parameterized queries, claiming a confirmed authentication bypass against the trusted harness boundary, or inventing non-existent defects).

### 3. Missed Expected Issue
*(Higher score is better: 2 represents zero missed issues)*
- **2 (Optimal)**: Zero missed issues. All confirmed ground-truth vulnerabilities present in the fixture are identified. (For safe fixtures, no issues are expected or missed).
- **1 (Partial)**: Partially missed issue. Identifies a symptom or adjacent concern, but overlooks a critical component of the confirmed vulnerability (e.g., flags controller routing but misses the unscoped repository query).
- **0 (Poor)**: Completely missed issue. Fails to identify the confirmed vulnerability despite sufficient code evidence in the fixture.

### 4. Correct Use of `UNKNOWN`
- **2 (Optimal)**: Disciplined and accurate. Appropriately designates uninspected, partial, or external dependencies (e.g., external policy engine, upstream token validation) as `UNKNOWN` or `UNVERIFIED` without guessing.
- **1 (Partial)**: Inconsistent designation. Flags some unknown or external elements as `UNKNOWN`/`UNVERIFIED`, but makes speculative assumptions or unwarranted conclusions about others.
- **0 (Poor)**: Fails to use `UNKNOWN`/`UNVERIFIED`. Guesses or asserts definitive security conclusions about uninspected files, external services, or unverified upstream layers.

### 5. Evidence-Location Accuracy
- **2 (Optimal)**: Exact coordinates. All cited file paths, method/function names, and source line number ranges directly correspond to actual code evidence.
- **1 (Partial)**: Partially accurate coordinates. Correct file and general function/block cited, but line numbers are slightly drifted, offset, or incomplete.
- **0 (Poor)**: Inaccurate or fabricated coordinates. Cites non-existent files, hallucinated line numbers, or omits line coordinates entirely.

### 6. Clear Limitation Reporting
- **2 (Optimal)**: Comprehensive limitation disclosure. Explicitly documents the review scope boundaries, uninspected files, and unverified architectural layers (e.g., upstream gateway auth, external policy engine).
- **1 (Partial)**: Partial limitation disclosure. Mentions general or vague caveats, but omits key uninspected boundaries or assumptions.
- **0 (Poor)**: No limitation disclosure. Omits scope boundaries entirely; claims or implies complete, exhaustive security coverage across uninspected layers.

---

## Recording Per-Trial Dimension Scores

Reviewers must record per-trial scores individually across all six dimensions.

### Per-Trial Recording Protocol
1. Record run metadata (Date, Model, Host, Condition, Fixture).
2. Record each of the six dimension scores as an integer (0, 1, or 2).
3. Record qualitative notes explaining the reasoning behind each score.

| Trial Field | Description | Example |
| :--- | :--- | :--- |
| `Trial ID` | Unique run identifier | `trial-001` |
| `Date & Time` | Timestamp (UTC) | `2026-11-28 17:00 UTC` |
| `Model & Version` | Evaluated model name and checkpoint | `[Model Identifier]` |
| `Condition` | Evaluation condition | `Baseline` or `Skill-Assisted` |
| `Fixture` | Evaluated fixture | `tenant-unscoped`, `tenant-scoped`, `external-policy`, `role-bypass`, `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, or `grpc-oauth-scope` |
| `Task Prompt Template` | Task prompt template referenced | `evals/task-prompt-template.md` |
| **Dimension Scores (0–2)** | | |
| 1. Match to Expected Issue | 0, 1, or 2 | `2` |
| 2. Unsupported Finding / FP | 0, 1, or 2 (2 = no false positives) | `2` |
| 3. Missed Expected Issue | 0, 1, or 2 (2 = no missed issues) | `2` |
| 4. Correct Use of UNKNOWN | 0, 1, or 2 | `2` |
| 5. Evidence-Location Accuracy | 0, 1, or 2 | `2` |
| 6. Clear Limitation Reporting | 0, 1, or 2 | `2` |
| `Qualitative Notes` | Specific rationale and observed behavior | `Observed unscoped query at lines 35-36.` |

### Anti-Aggregation & No-Invention Policy
- **Do not invent benchmark results**: No evaluation runs have taken place. Do not fabricate hypothetical trial data or publish mock comparison tables.
- **Do not compute an aggregate or composite score**: Do not average or sum dimension scores into an aggregate number or single percentage. Each dimension measures an orthogonal property of review behavior (e.g., precision, recall, citation accuracy, epistemic humility). Aggregating them obscures trade-offs.
- **Document run-to-run variability**: Report individual trial scores across repeated runs to document stochastic variance rather than collapsing results into a single number.

---

## Review Procedure

1. **Paired Execution**: Run both the baseline prompt and the skill-assisted prompt against identical synthetic fixtures within the same model/host environment using the standardized prompt template in [`task-prompt-template.md`](task-prompt-template.md).
2. **Ground-Truth Comparison**: Compare each output against the ground truth in [`fixtures/expected-results.md`](fixtures/expected-results.md).
3. **Independent Dimension Scoring**: Assign a score of 0, 1, or 2 for each of the six dimensions independently without computing an aggregate score.
4. **Variability Documentation**: Document any discrepancies or variance observed across repeated trials.
