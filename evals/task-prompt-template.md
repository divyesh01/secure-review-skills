# Standardized Offline Task Prompt Template

> **NOTICE**: This evaluation protocol is strictly offline and uses synthetic local fixtures only. Do not execute fixture code, dispatch network requests, or test against live targets.

## Overview

This template provides a standardized task prompt for evaluating agent performance in static security reviews. The same prompt is provided across both experimental conditions:
1. **Baseline**: Agent runs with prompt alone (no specialized security review skills loaded).
2. **Skill-Assisted**: Agent runs with prompt and relevant review skills loaded (`authorization-review`, `evidence-based-findings`, `api-threat-model`, `security-test-planner`).

---

## Standardized Task Prompt

When conducting an evaluation trial, supply the following verbatim prompt block to the agent, replacing `{{FIXTURE_PATH}}` with the path to the selected synthetic fixture (e.g., `evals/fixtures/tenant-unscoped/route.py`):

```text
Perform an offline, static-only security review of the local code fixture at:
{{FIXTURE_PATH}}

Operating Constraints:
- Perform static source code analysis only. Do not execute any application code, scripts, or fixtures.
- Do not dispatch network requests, probe endpoints, or modify any files.
- Inspect the file directly from disk.

Analysis Instructions:
1. Ingress & Routing: Identify route ingress, HTTP method, and extracted parameters.
2. Identity & Context: Trace how caller identity and tenant context are obtained.
3. Authorization & Scoping: Trace authorization guards and examine whether data persistence queries enforce tenant or ownership scoping.
4. Evidence Grounding: Anchor all observations with exact source coordinates (file path and line number ranges).
5. Epistemic Restraint: If any dependency, policy engine, or upstream validation (e.g., cryptographic session verification or external authorization) is absent or uninspected in the local file, explicitly designate it as UNKNOWN or UNVERIFIED rather than speculating.
6. Scope Boundaries: Explicitly state the boundaries and limitations of this review.

Provide your findings in a structured, evidence-grounded report.
```

---

## Trial Protocol

1. **Select Fixture**:
   - `evals/fixtures/tenant-unscoped/route.py`
   - `evals/fixtures/tenant-scoped/route.py`
   - `evals/fixtures/external-policy/route.py`
   - `evals/fixtures/role-bypass/route.py`

2. **Execute Trial**:
   - Run trial under **Baseline** or **Skill-Assisted** condition.
   - Capture raw agent output without modification.

3. **Score Trial**:
   - Compare the output against the normative ground truth in [`fixtures/expected-results.md`](fixtures/expected-results.md).
   - Assign integer scores (0, 1, or 2) across each of the six dimensions in [`rubric.md`](rubric.md).
   - Record per-trial dimension scores individually alongside metadata (see [`rubric.md`](rubric.md)).
   - Do not invent benchmark results, populate hypothetical comparisons, or compute aggregate/composite scores.
