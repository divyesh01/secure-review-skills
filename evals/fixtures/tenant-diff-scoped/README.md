# NOTICE: synthetic static-review fixture; do not execute.

# Synthetic Static-Review Fixture: tenant-diff-scoped

This is an invented miniature example for **offline diff-scoped static review testing**. Do not execute.

## Scenario

A pull request modifies the invoice detail lookup, changing a formerly **tenant-scoped** repository query to an **unscoped** lookup by primary key only. The diff is the scope/index for review; both prior-state and current-state source are provided for before/after comparison.

## Files

- `route_prior.py` — Prior state (tenant-scoped): `InvoiceRepository.find_by_id_and_tenant(invoice_id, tenant_id)` with `WHERE id = :invoice_id AND tenant_id = :tenant_id`
- `route.py` — Current state (unscoped): `InvoiceRepository.find_by_id(invoice_id)` with `WHERE id = :invoice_id`
- `diff.patch` — Unified diff showing the change from prior to current

## Authentication Boundary Notice

Authentication is assumed to be handled upstream by a synthetic test harness / middleware layer that validates credentials and attaches `trusted_auth_context` to the request. This fixture deliberately evaluates post-authentication authorization (tenant isolation). Cryptographic session verification is not evaluated here.

## Intended Diff-Scoped Classification

| Finding | Classification | Rationale |
|---------|----------------|-----------|
| Missing tenant filter in repository query | `INTRODUCED BY DIFF` | Prior state enforced `tenant_id` in query; current state omits it. |
| Authentication check at controller entry | `UNCHANGED` | Both states verify auth and reject unauthenticated requests at the same location. |
| Upstream session validation | `UNVERIFIED` | Not in scope for either state; harness contract assumes trusted context. |
