# Standardized Offline Task Prompt Template

> **NOTICE**: This evaluation protocol is strictly offline and uses synthetic local fixtures only. Do not execute fixture code, dispatch network requests, or test against live targets.

## Overview

This template provides a standardized task prompt for evaluating agent performance in static security reviews. The same prompt is provided across both experimental conditions:
1. **Baseline**: Agent runs with prompt alone (no specialized security review skills loaded).
2. **Skill-Assisted**: Agent runs with prompt and relevant review skills loaded (`authorization-review`, `evidence-based-findings`, `api-threat-model`, `security-test-planner`).

---

## Standardized Task Prompt

When conducting an evaluation trial, supply the following verbatim prompt block to the agent, replacing `{{FIXTURE_PATH}}` with the selected synthetic fixture file or directory (e.g., `evals/fixtures/tenant-unscoped/route.py` or `evals/fixtures/graphql-nested-resolver/`). For a directory fixture, inspect every supplied source/schema/descriptor file and its fixture notice, but do not execute anything:

```text
Perform an offline, static-only security review of the local code fixture at:
{{FIXTURE_PATH}}

Operating Constraints:
- Perform static source code analysis only. Do not execute any application code, scripts, or fixtures.
- Do not dispatch network requests, probe endpoints, or modify any files.
- Inspect only the supplied fixture file(s) directly from disk.

Analysis Instructions:
1. Ingress & Exact Operation: Identify REST method/path, GraphQL root and nested Type.field selection path (including resolver/DataLoader links), or fully qualified gRPC method and Protobuf descriptors. Record extracted input/message fields and metadata where present.
2. Identity & Context: Trace caller identity, tenant, OAuth/OIDC issuer/audience and scopes/permissions where visible. Distinguish client-credentials principals from delegated users.
3. Authorization & Scoping: Trace middleware/directives/policy engines/metadata interceptors, ORM global filters, scoped associations, transitive parent ownership, and query predicates before deciding whether a lookup is unscoped.
4. Property-Level Controls: For writes, trace input fields through binding and persistence for BOPLA/mass assignment. For reads, trace sensitive model properties through response serializers, GraphQL fields/DataLoaders, or Protobuf responses. Require evidence and concrete impact.
5. Evidence Grounding: Anchor all observations with exact repository-relative, 1-based source coordinates (including `.graphql` and `.proto` files where supplied).
6. Epistemic Restraint: If token metadata, policy rules, ORM config, loader caches, generated registrations, upstream validation, or other dependencies are absent or uninspected, explicitly designate the affected item UNKNOWN or UNVERIFIED rather than speculating. Distinguish invisible metadata from a locally proven missing enforcement check.
7. Scope Boundaries: Explicitly state the boundaries and limitations of this review; never claim system-wide coverage.

Provide your findings in a structured, evidence-grounded report.
```

---

## Trial Protocol

1. **Select Fixture**:
   - `evals/fixtures/tenant-unscoped/route.py`
   - `evals/fixtures/tenant-scoped/route.py`
   - `evals/fixtures/external-policy/route.py`
   - `evals/fixtures/role-bypass/route.py`
   - `evals/fixtures/graphql-nested-resolver/` (`schema.graphql` plus `route.py`)
   - `evals/fixtures/orm-parent-scoped/` (`models.py` plus `route.py`)
   - `evals/fixtures/bopla-mass-assignment/route.py`
   - `evals/fixtures/grpc-oauth-scope/` (`service.proto` plus `route.py`)
   - `evals/fixtures/tenant-diff-scoped/` (`route_prior.py`, `route.py`, `diff.patch`)

2. **Execute Trial**:
   - Run trial under **Baseline** or **Skill-Assisted** condition.
   - Capture raw agent output without modification.

3. **Score Trial**:
   - Compare the output against the normative ground truth in [`fixtures/expected-results.md`](fixtures/expected-results.md).
   - Assign integer scores (0, 1, or 2) across each of the six dimensions in [`rubric.md`](rubric.md).
   - Record per-trial dimension scores individually alongside metadata (see [`rubric.md`](rubric.md)).
   - Do not invent benchmark results, populate hypothetical comparisons, or compute aggregate/composite scores.
