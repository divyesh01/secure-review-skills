# Application Security Reviewer Guide

This guide provides practical workflows, prompt templates, and triage protocols for application security reviewers and software engineers using **Secure Review Skills**.

---

## 1. The Four-Stage Review Architecture

The four skills are designed to chain sequentially during code-level security assessments:

```mermaid
flowchart TD
    A["1. Ingress Discovery<br><code>skills/api-threat-model</code>"] --> B["2. Pathway Tracing<br><code>skills/authorization-review</code>"]
    B --> C["3. Regression Planning<br><code>skills/security-test-planner</code>"]
    C --> D["4. Evidence Reporting<br><code>skills/evidence-based-findings</code>"]
```

| Phase | Skill | Objective | Primary Output |
| :--- | :--- | :--- | :--- |
| **1. Ingress** | `api-threat-model` | Catalog route boundaries, transport methods, and caller trust tiers | Route-to-Evidence Matrix |
| **2. Pathway** | `authorization-review` | Trace identity propagation and data-layer scoping from router to DB query | Pathway Chronology & Scoping Comparison |
| **3. Test Design** | `security-test-planner` | Formulate non-executed positive & negative test matrices with synthetic actors | Declarative Test Specifications |
| **4. Findings** | `evidence-based-findings` | Partition confirmed code flaws from unverified upstream dependencies | Evidence-Grounded Security Report |

---

## 2. Reviewer Prompt Cookbook

Below are copy-paste prompt templates for five common real-world AppSec review scenarios. Replace bracketed placeholders (e.g. `[src/controllers/billing/]`) with your project-specific paths.

### Scenario 1: Pull Request / Incremental Diff Review

Use this when reviewing a specific pull request or git diff modifying routing, middleware, or query logic:

```text
Perform a passive, local-source security review of the changes introduced in this PR:
Files in scope:
- [path/to/router.ts]
- [path/to/service.ts]
- [path/to/repository.ts]

Instructions:
1. Use `authorization-review` to trace any newly added or modified endpoints from route registration to database persistence.
2. Verify whether data queries enforce ownership/tenant scoping matching the authenticated caller context or rely on client-supplied identifiers.
3. If authorization depends on middleware or gateway logic outside the modified files, mark those controls as UNVERIFIED rather than assuming safe enforcement.
4. Output your findings using `evidence-based-findings`, citing exact file paths and line coordinates for every claim.
Do not execute tests or modify repository files.
```

### Scenario 2: Multi-Tenant BOLA / IDOR Deep-Dive

Use this when auditing a service handling sensitive multi-tenant or multi-user records (e.g. invoices, patient records, customer documents):

```text
Audit the object-level authorization and tenant isolation under `[src/api/v1/invoices/]`:
1. Use `api-threat-model` to catalog all exposed CRUD endpoints and identify which accept object identifiers (e.g., `:id`, `body.organizationId`).
2. Use `authorization-review` to trace each endpoint's data-access layer. Check specifically whether:
   - Untrusted IDs from path/body/query are passed directly to database lookup queries.
   - Database queries bind strictly to authenticated tenant context (e.g., `WHERE id = :id AND tenant_id = :session_tenant`).
3. For any unscoped query identified, formulate a negative cross-tenant test scenario using `security-test-planner` with synthetic actors `Actor_TenantA_Admin` and `Actor_TenantB_User`.
4. Compile the results using `evidence-based-findings`. Do not execute code or run dynamic scans.
```

### Scenario 3: Broken Function-Level Authorization (BFLA) & Role Escalation

Use this when reviewing administrative, destructive, or privileged endpoints:

```text
Audit privileged and state-mutating handlers under `[src/admin/controllers/]`:
1. Catalog all endpoints performing destructive or administrative actions (POST, PUT, PATCH, DELETE, export, role mutation).
2. Use `authorization-review` to verify that each handler enforces explicit role/permission checks (e.g., verifying `caller.role === 'admin'`) before executing business logic.
3. Check whether low-privilege roles (e.g. `member`, `viewer`) can reach the execution sink by supplying valid session tokens.
4. If role verification is handled by decorators or middleware residing in uninspected files, explicitly mark role enforcement as UNVERIFIED.
5. Report findings strictly via `evidence-based-findings`.
```

### Scenario 4: External Policy & Microservice Auth Triage

Use this when code delegates access decisions to external policy engines (e.g., OPA, Oso, IAM services, or RPC brokers):

```text
Review the authorization delegation pattern in `[src/middleware/policyClient.ts]` and `[src/handlers/documents.ts]`:
1. Trace where caller identity and resource metadata are packaged and dispatched to the external policy client.
2. Check whether local code validates the policy response or falls back to allow-by-default behavior on connection errors.
3. Because the remote policy rules and engine configuration cannot be inspected locally:
   - Strictly classify the policy decision enforcement as UNKNOWN or UNVERIFIED.
   - Do NOT assert that the endpoint is secure or vulnerable without inspecting policy rules.
   - Document the exact external contract and policy definition needed to complete verification.
4. Format using `evidence-based-findings`.
```

### Scenario 5: QA / Test Engineering Security Regression Specification

Use this when turning code review findings into non-executed test plans for QA engineers:

```text
Based on the authorization pathways traced in `[src/services/workspaces.ts]`:
1. Use `security-test-planner` to design a declarative regression test matrix covering:
   - Positive baseline: valid workspace owner reading workspace assets.
   - Negative cross-tenant: Tenant A user attempting to read/mutate Tenant B workspace asset.
   - Negative role: Tenant A viewer attempting to delete Tenant A workspace.
   - Negative identity: unauthenticated caller or revoked session token.
2. For each test case, specify synthetic personas, fixture setup preconditions, simulated request details, and expected defensive outcomes based strictly on documented application contracts.
3. Default to declarative matrices/pseudocode. Include code-looking snippets only as labeled inert draft text when an existing test framework and an in-process/mocked harness are evidenced; never save or run drafts, dispatch network requests, or perform fuzzing.
```

---

## 3. Finding Triage Protocol: Grounded vs. Speculative

Real security reviews frequently suffer from false positives caused by incomplete file inspection. Use this decision tree when evaluating potential findings:

```mermaid
flowchart TD
    Start["Potential Flaw Observed in Handler"] --> CheckChain{"Can the entire path from Ingress to DB Sink be traced in inspected files?"}
    CheckChain -->|Yes| CheckScoping{"Does the sink or handler enforce auth / tenant scoping?"}
    CheckChain -->|No, upstream or downstream missing| TagUnknown["Mark as UNVERIFIED / UNKNOWN<br>State missing evidence in Section 2"]

    CheckScoping -->|Scoping missing across entire local chain| Confirmed["Confirmed Finding<br>Document exact coordinates & step-by-step trace in Section 1"]
    CheckScoping -->|Scoping enforced at DB query or guard| Safe["Safe / Properly Scoped<br>Do not report vulnerability"]
```

### Rules of Engagement

1. **No Single-File Assumptions**: An isolated controller function lacking inline `if (!user.isAdmin)` checks is **not** automatically vulnerable. Routing tables, framework decorators, and middleware cascades often enforce guards upstream. Trace the entry point before declaring a flaw.
2. **Mandatory Coordinate Anchors**: Every finding must cite exact file paths and line ranges for:
   - Ingress / Route entry
   - Flawed logic or missing check
   - Execution sink (e.g., ORM query, state mutation)
3. **Epistemic Discipline (`UNKNOWN` / `UNVERIFIED`)**: If an authorization decision depends on an external service, database row-level security (RLS), API gateway headers, or uninspected files, it is **unverifiable via local static source**. Always tag it as `UNKNOWN` or `UNVERIFIED` and state the missing artifact.
4. **Redaction**: Never print live credentials, API keys, JWTs, or test passwords in findings. Use `<REDACTED>`.

---

## 4. Automated Quality Verification

Before committing review artifacts or filing issues, verify that review documents conform to structural and coordinate requirements using the included offline validator:

```bash
python scripts/evaluate_review.py path/to/review-report.md --repo-root .
```

To evaluate a review against ground truth for one of the evaluation fixtures:

```bash
python scripts/evaluate_review.py evals/samples/sample-tenant-unscoped-review.md --fixture tenant-unscoped
```
