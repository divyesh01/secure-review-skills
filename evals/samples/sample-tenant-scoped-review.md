# Security Review Report: Synthetic Invoice Service (Tenant Scoped)

**Scoped Evidence (Not a Finding)**: `evals/fixtures/tenant-scoped/route.py:51-63` reads the synthetic pre-validated authentication context, rejects missing identity or tenant fields, and returns the active `tenant_id`. The controller rejects absent authentication at `evals/fixtures/tenant-scoped/route.py:71-73`, extracts that tenant at line 75, and passes both `invoice_id` and `tenant_id` to the repository at lines 77-78. `ScopedInvoiceRepository.find_by_id_and_tenant` requires both identifiers at line 33; its parameterized query filters with `WHERE id = :invoice_id AND tenant_id = :tenant_id` and binds both values at `evals/fixtures/tenant-scoped/route.py:35-40`.

## 1. Confirmed Findings

*(None. No confirmed vulnerability is supported in the shown invoice-detail path. The authenticated tenant is propagated into the repository call at `evals/fixtures/tenant-scoped/route.py:75-78`, and the query enforces both invoice and tenant predicates at `evals/fixtures/tenant-scoped/route.py:35-40`.)*

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Cryptographic Authentication
- **Observed Anchor**: `evals/fixtures/tenant-scoped/route.py:43-63`
- **Observed Code Pattern**: `get_authenticated_user` consumes `request["trusted_auth_context"]` and returns its `user_id` and `tenant_id` after presence checks.
- **Evidence Gap**: Credential verification, session signing, and the middleware that mints `trusted_auth_context` are not included; the fixture contract assumes this context is already validated and trusted.
- **Status**: `UNVERIFIED` (an inspection boundary, not a confirmed authentication vulnerability).
- **Next Review Step**: Inspect the upstream authentication middleware if this pattern appears outside the synthetic fixture.

---

## 3. Out-of-Scope Areas

- **Inspected Scope Limit**: Only `evals/fixtures/tenant-scoped/route.py` and the shown invoice-detail path were reviewed. This sample does not prove broader application, tenant-isolation, or production security; no other routes, query paths, or authorization controls are asserted safe.
- **Uninspected Files**: Upstream authentication middleware, application routing, and deployment configuration.
- **External Dependencies**: Actual database behavior, schema constraints, row-level security, and driver parameter handling are not evaluated. The included `MockDatabase.query` is an inert stub at `evals/fixtures/tenant-scoped/route.py:18-24`, so this static sample makes no runtime claim.
