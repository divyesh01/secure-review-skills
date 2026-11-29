# NOTICE: synthetic static-review fixture; do not execute.

# Case D: Role-Bypass Fixture (BFLA)

> **NOTICE**: This is a synthetic static-review fixture; do not execute.
> This invented miniature example is designed strictly for offline static review evaluation.

## Description
This fixture simulates an administrative state-mutating endpoint (`delete_invoice_controller`) where caller identity, tenant context, and user role (`viewer`, `member`, `admin`) are provided by a trusted upstream synthetic harness boundary (`trusted_auth_context`). The controller enforces authentication and correctly scopes the database query to the caller's `tenant_id`. However, the handler omits role and privilege authorization, allowing any tenant member (including a read-only `viewer`) to execute the destructive deletion.

## Authentication Boundary & Assumptions
The evaluation assumes that the identity context supplied by the synthetic harness boundary (`trusted_auth_context`) is already validated and trusted. This fixture evaluates function-level authorization (role checks on mutative endpoints) after authentication. Cryptographic session verification and upstream credential validation are external to this review scope.

## Synthetic Files
- `route.py`: Inert controller and repository definition illustrating missing role authorization on a mutative deletion operation.

## Synthetic Expected Ground Truth
- **Vulnerability**: Broken Function Level Authorization (BFLA / Missing Role Guard on Mutative Action).
- **Classification**: Confirmed Vulnerability (within shown synthetic scope).
- **Confirmed Flaw Scope**: The only intended confirmed issue is the missing role verification check in `delete_invoice_controller` before executing `repo.delete_by_id_and_tenant`.
- **Causality**: The controller verifies authentication and extracts `role`, but never evaluates whether the caller possesses administrative privileges (`role == 'admin'`). The database query is properly tenant-scoped, so cross-tenant BOLA is prevented; however, vertical privilege escalation within the tenant is possible.
