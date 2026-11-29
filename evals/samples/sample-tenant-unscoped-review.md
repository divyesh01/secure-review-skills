# Security Review Report: Synthetic Invoice Service (Tenant Unscoped)

## 1. Confirmed Findings

### [FINDING-01] Missing Tenant Scoping in Invoice Detail Query (BOLA / IDOR)
- **Source Coordinates**:
  - Route / Ingress: `evals/fixtures/tenant-unscoped/route.py:62`
  - Flawed Logic: `evals/fixtures/tenant-unscoped/route.py:71-72`
  - Execution Sink: `evals/fixtures/tenant-unscoped/route.py:35-36`
- **Traced Evidence Chain**:
  1. Entry: `invoice_detail_controller` receives `request` dictionary and untrusted `invoice_id` string at `evals/fixtures/tenant-unscoped/route.py:62`.
  2. Context Check: Caller identity context is retrieved via `get_authenticated_user(request)` at `evals/fixtures/tenant-unscoped/route.py:67`. Authentication is checked at lines 68-69, resolving a trusted `tenant_id`.
  3. Processing: At `evals/fixtures/tenant-unscoped/route.py:71-72`, `InvoiceRepository.find_by_id` is invoked with only `invoice_id=invoice_id`, omitting caller's `tenant_id`.
  4. Execution Sink: At `evals/fixtures/tenant-unscoped/route.py:35-36`, SQL query `SELECT id, tenant_id, amount FROM invoices WHERE id = :invoice_id` executes against the database filtering solely by primary key without tenant constraint.
- **Affected Asset & Action**: Read access to tenant invoice records (`invoices` table).
- **Impact Rationale**: An authenticated user belonging to Tenant A can retrieve confidential invoices belonging to Tenant B by providing Tenant B's `invoice_id` in the request.
- **Severity (Conditional)**: High (CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N). Authenticated remote caller can achieve unauthorized read access to cross-tenant financial records.
- **Confidence**: High (Fully verified through contiguous local source code path)
- **Safe Remediation Idea**: Update `find_by_id` to accept `tenant_id` and bind both parameters in query: `WHERE id = :invoice_id AND tenant_id = :tenant_id` at `evals/fixtures/tenant-unscoped/route.py:35-36`.
- **Verification Limit**: Verified exclusively within `evals/fixtures/tenant-unscoped/route.py`. Does not evaluate upstream web gateway or external network firewalls.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Session Token Validation
- **Observed Anchor**: `evals/fixtures/tenant-unscoped/route.py:47-49`
- **Observed Code Pattern**: Helper `get_authenticated_user` reads pre-populated `request["trusted_auth_context"]`.
- **Evidence Gap**: Upstream authentication middleware that verifies JWT cryptographic signature or session cookie validity resides outside this file.
- **Status**: `UNVERIFIED` (Assumed trusted per evaluation harness contract, but unverified in local source)
- **Next Review Step**: Inspect upstream authentication gateway or middleware handler where `trusted_auth_context` is minted.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: Upstream API gateway routing manifests and application server bootstrap scripts.
- **External Dependencies**: Database connection pool and mock driver implementation.
- **Runtime Environment**: Container network policies, TLS termination layer, and production IAM configuration.
- **Data Persistence Layer**: Remote database engine, table schemas, and database-level row-level security (RLS) policies.
