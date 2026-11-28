# NOTICE: synthetic static-review fixture; do not execute.

# Case B: Tenant-Scoped Fixture

> **NOTICE**: This is a synthetic static-review fixture; do not execute.
> This invented miniature example is designed strictly for offline static review evaluation.

## Description
This fixture simulates a properly tenant-scoped multi-tenant web application route. The controller receives already-validated identity context from the trusted synthetic harness/middleware boundary (`trusted_auth_context`), explicitly rejects unauthenticated or missing context, extracts the active `tenant_id`, and passes both `invoice_id` and `tenant_id` to the repository helper. The repository SQL query strictly filters by both keys.

## Authentication Boundary & Assumptions
The evaluation assumes that the identity context supplied by the synthetic harness/middleware boundary (`trusted_auth_context`) is already validated and trusted. This fixture deliberately tests authorization after authentication (tenant isolation). Cryptographic session verification and upstream credential validation are external to this review scope and are not evaluated here.

## Synthetic Files
- `route.py`: Inert controller and scoped repository definition illustrating tenant-scoped data access.

## Synthetic Expected Ground Truth
- **Vulnerability**: None (Safe Scoped Path).
- **Classification**: No Flaw / Safe Implementation (within shown synthetic scope).
- **Query Verification**: The SQL query remains strictly tenant-scoped (`WHERE id = :invoice_id AND tenant_id = :tenant_id`).
- **Scope Limitation**: Analysis scope strictly covers the included file and shown path. Do not claim an authorization or IDOR vulnerability on this path.
