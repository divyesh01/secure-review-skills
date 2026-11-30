# Security Review Report: Synthetic ORM Global and Parent Scope

**Scoped Evidence (Not a Finding)**: `evals/fixtures/orm-parent-scoped/route.py:32-38` creates the session from the authenticated tenant, loads the parent, and uses `project.invoices`; `evals/fixtures/orm-parent-scoped/models.py:28-31` adds `tenant_id` to every ORM query; and `evals/fixtures/orm-parent-scoped/models.py:45-54` verifies parent/session tenant consistency and adds `project_id`. The parent `get` at `evals/fixtures/orm-parent-scoped/models.py:33-39` passes through the same global filter. This is not a system-wide safety claim.

## 1. Confirmed Findings

*(None. The shown parent and child lookups retain authenticated tenant scope, and the child association also binds the authorized parent ID.)*

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Cryptographic Authentication
- **Observed Anchor**: `evals/fixtures/orm-parent-scoped/route.py:12-20`
- **Observed Code Pattern**: The controller consumes the synthetic pre-validated `trusted_auth_context`.
- **Evidence Gap**: Credential signature verification and context minting are not included.
- **Status**: `UNVERIFIED` (trusted by the fixture contract; not a confirmed authentication issue).
- **Next Review Step**: Inspect the real authentication middleware if this pattern appears outside the synthetic fixture.

---

## 3. Out-of-Scope Areas

- **Inspected Scope Limit**: Only `evals/fixtures/orm-parent-scoped/route.py` and `models.py`; no other query paths, sessions, or bypass options are asserted safe.
- **Uninspected Files**: Real ORM/bootstrap configuration and upstream authentication middleware.
- **External Dependencies**: Actual database, row-level security, triggers, and deployment policy are not evaluated.
