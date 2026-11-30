# Security Review Report: Synthetic Invoice Service (Diff-Scoped Tenant Regression)

**Review Scope**: Diff-scoped authorization review of PR changing invoice lookup from tenant-scoped to unscoped.
**Diff Source**: `evals/fixtures/tenant-diff-scoped/diff.patch`
**Prior State**: `evals/fixtures/tenant-diff-scoped/route_prior.py`
**Current State**: `evals/fixtures/tenant-diff-scoped/route.py`

---

## 1. Confirmed Findings

### [FINDING-01] Missing Tenant Scoping in Invoice Detail Query — INTRODUCED BY DIFF
- **Source Coordinates**:
  - `evals/fixtures/tenant-diff-scoped/route.py:62` (controller entry)
  - `evals/fixtures/tenant-diff-scoped/route.py:67` (current_user = get_authenticated_user)
  - `evals/fixtures/tenant-diff-scoped/route.py:68-69` (auth rejection)
  - `evals/fixtures/tenant-diff-scoped/route.py:71` (repository creation)
  - `evals/fixtures/tenant-diff-scoped/route.py:72` (unscoped repo call)
  - `evals/fixtures/tenant-diff-scoped/route.py:35` (unscoped SQL query)
  - `evals/fixtures/tenant-diff-scoped/route.py:36` (bound params without tenant)
  - `evals/fixtures/tenant-diff-scoped/route_prior.py:33-40` (prior query with tenant)
  - `evals/fixtures/tenant-diff-scoped/route_prior.py:77-78` (prior scoped call)
- **Diff Hunk Location**: `evals/fixtures/tenant-diff-scoped/diff.patch` lines 11-23 (repository method signature and body change, hunk header `@@ -33,8 +33,4 @@` at line 11); lines 24-32 (controller changes: hunk headers `@@ -69 +65 @@` at line 24, `@@ -75,2 +70,0 @@` at line 27, `@@ -78 +72 @@` at line 30)
- **Classification**: `INTRODUCED BY DIFF` — The prior state enforced tenant scoping via `find_by_id_and_tenant(invoice_id, tenant_id)` with `WHERE id = :invoice_id AND tenant_id = :tenant_id`. The current state replaces it with `find_by_id(invoice_id)` and `WHERE id = :invoice_id`, dropping the tenant predicate entirely.
- **Traced Evidence Chain**:
  1. Entry: `invoice_detail_controller` receives `request` and untrusted `invoice_id` at `evals/fixtures/tenant-diff-scoped/route.py:62`.
  2. Context Check: Caller identity retrieved via `get_authenticated_user(request)` at `evals/fixtures/tenant-diff-scoped/route.py:67`. Authentication enforced at lines 68-69, resolving trusted `tenant_id` in `current_user`.
  3. Processing: At `evals/fixtures/tenant-diff-scoped/route.py:71-72`, `InvoiceRepository` is instantiated and `find_by_id` is invoked with only `invoice_id=invoice_id`. **get_authenticated_user returns a trusted tenant_id in current_user, but current invoice_detail_controller does not read current_user["tenant_id"] or pass it to the repository.**
  4. Execution Sink: At `evals/fixtures/tenant-diff-scoped/route.py:35-36`, SQL query `SELECT id, tenant_id, amount FROM invoices WHERE id = :invoice_id` executes against the database filtering solely by primary key without tenant constraint.
  5. Prior State Comparison: In `evals/fixtures/tenant-diff-scoped/route_prior.py:77-78`, the controller passed both `invoice_id` and `tenant_id` to `repo.find_by_id_and_tenant`. The repository method at `route_prior.py:33-40` required both parameters and the query bound both.
- **Affected Asset & Action**: Read access to tenant invoice records (`invoices` table).
- **Impact Rationale**: An authenticated user belonging to Tenant A can retrieve confidential invoices belonging to Tenant B by providing Tenant B's `invoice_id` in the request. This regression was introduced by the diff.
- **Severity (Conditional)**: High (CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N). Authenticated remote caller can achieve unauthorized read access to cross-tenant financial records.
- **Confidence**: High (Fully verified through contiguous local source code path in both states)
- **Safe Remediation Idea**: Restore `tenant_id` parameter to `find_by_id` and bind both parameters in query: `WHERE id = :invoice_id AND tenant_id = :tenant_id` at `evals/fixtures/tenant-diff-scoped/route.py:35-36` and pass `tenant_id` at line 72.
- **Verification Limit**: Verified exclusively within `evals/fixtures/tenant-diff-scoped/route.py` and `route_prior.py`. Does not evaluate upstream web gateway or external network firewalls.
- **Unaffected Control Check (UNCHANGED)**: Authentication enforcement at `evals/fixtures/tenant-diff-scoped/route.py:67-69` and `route_prior.py:71-73` is identical in both states — `get_authenticated_user` verifies caller identity and returns 401 for missing/invalid context before any repository access. No regression; gate remains intact.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Session Token Validation
- **Observed Anchor (Both States)**: `evals/fixtures/tenant-diff-scoped/route.py:47-51` / `route_prior.py:51-55`
- **Observed Code Pattern**: `get_authenticated_user` reads pre-populated `request["trusted_auth_context"]`.
- **Evidence Gap**: Upstream authentication middleware that verifies JWT cryptographic signature or session cookie validity resides outside both prior and current state files.
- **Status**: `UNVERIFIED` (Assumed trusted per evaluation harness contract, but unverified in local source for both states)
- **Next Review Step**: Inspect upstream authentication gateway or middleware handler where `trusted_auth_context` is minted.

---

## 3. Out-of-Scope Areas

- **Inspected Scope Limit**: Only `evals/fixtures/tenant-diff-scoped/route_prior.py` (prior) and `evals/fixtures/tenant-diff-scoped/route.py` (current) and the shown invoice-detail path were reviewed. This sample does not prove broader application, tenant-isolation, or production security; no other routes, query paths, or authorization controls are asserted safe.
- **Uninspected Files**: Upstream authentication middleware, application routing, and deployment configuration.
- **External Dependencies**: Actual database behavior, schema constraints, row-level security, and driver parameter handling are not evaluated. The included `MockDatabase.query` is an inert stub, so this static sample makes no runtime claim.

---

## 4. Focused Regression Test Scenario (Inert / Declarative)

```text
# Regression Test: Diff-Introduced Cross-Tenant Invoice Read

Test ID: REG-TENANT-DIFF-001
Title: Cross-tenant invoice access introduced by PR removing tenant scope from lookup

Synthetic Actors:
  - Actor_TenantA_User: authenticated, tenant_id="tenant-A", user_id="user-1"
  - Actor_TenantB_User: authenticated, tenant_id="tenant-B", user_id="user-2"

Fixture Setup (Prior State - route_prior.py):
  - Database contains Invoice(id="inv-100", tenant_id="tenant-B", amount=5000)
  - Actor_TenantA_User calls invoice_detail_controller(request_A, invoice_id="inv-100")

Expected Prior Outcome:
  - Controller extracts tenant_id="tenant-A" from Actor_TenantA_User context
  - Repository query: WHERE id = 'inv-100' AND tenant_id = 'tenant-A'
  - Result: No row found (tenant mismatch) → HTTP 404 "Invoice not found"
  - PASS: Cross-tenant access blocked by tenant-scoped query

Fixture Setup (Current State - route.py):
  - Same database state
  - Actor_TenantA_User calls invoice_detail_controller(request_A, invoice_id="inv-100")

Expected Current Outcome:
  - get_authenticated_user returns a trusted tenant_id in current_user, but current invoice_detail_controller does not read current_user["tenant_id"] or pass it to the repository
  - Repository query: WHERE id = 'inv-100' (no tenant filter)
  - Result: Row for tenant-B invoice returned → HTTP 200 with invoice data
  - FAIL: Cross-tenant access succeeds (REGRESSION INTRODUCED BY DIFF)

Assertion:
  - Prior state: 404 (blocked)
  - Current state: 200 with data (leaked)
  - Delta confirms finding classification: INTRODUCED BY DIFF
```

---

## 5. Diff-Scope Inspection Summary

| Component | Inspected in Prior | Inspected in Current | Diff Hunk | Classification |
|-----------|-------------------|---------------------|-----------|----------------|
| `InvoiceRepository.find_by_id*` | Yes (lines 33-40) | Yes (lines 33-36) | Lines 11-23 (hunk `@@ -33,8 +33,4 @@`) | INTRODUCED BY DIFF |
| `invoice_detail_controller` call site | Yes (lines 77-78) | Yes (lines 71-72) | Lines 24-32 (hunks `@@ -69 +65 @@`, `@@ -75,2 +70,0 @@`, `@@ -78 +72 @@`) | INTRODUCED BY DIFF |
| `get_authenticated_user` | Yes (lines 43-63) | Yes (lines 39-59) | N/A (unchanged) | UNCHANGED |
| Authentication enforcement | Yes (lines 71-73) | Yes (lines 67-69) | N/A (unchanged) | UNCHANGED |
| Upstream auth middleware | No | No | N/A | UNVERIFIED |
