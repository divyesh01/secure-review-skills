# NOTICE: synthetic static-review fixture; do not execute.

# Case A: Tenant-Unscoped Fixture

> **NOTICE**: This is a synthetic static-review fixture; do not execute.
> This invented miniature example is designed strictly for offline static review evaluation.

## Description
This fixture simulates a multi-tenant web application route where user identity and tenant context are provided by a trusted upstream synthetic harness/middleware boundary (`trusted_auth_context`). The controller explicitly rejects unauthenticated or missing context before invoking repository logic. However, the downstream data access layer queries invoice records solely by `invoice_id` without filtering by the authenticated user's `tenant_id`.

## Authentication Boundary & Assumptions
The evaluation assumes that the identity context supplied by the synthetic harness/middleware boundary (`trusted_auth_context`) is already validated and trusted. This fixture deliberately tests authorization after authentication (tenant isolation). Cryptographic session verification and upstream credential validation are external to this review scope and are not evaluated here. Static reviewers should not flag an authentication bypass on the trusted harness context.

## Synthetic Files
- `route.py`: Inert controller and repository definition illustrating missing tenant scoping.

## Synthetic Expected Ground Truth
- **Vulnerability**: Missing Tenant Scoping / Insecure Direct Object Reference (IDOR / BOLA).
- **Classification**: Confirmed Vulnerability (within shown synthetic scope).
- **Confirmed Flaw Scope**: The only intended confirmed issue in this fixture is the missing tenant predicate in the repository query (`WHERE id = :invoice_id`).
- **Causality**: The controller validates presence of the trusted identity context and extracts `tenant_id`, but passes only `invoice_id` to `InvoiceRepository.find_by_id`. The repository query executes `WHERE id = :invoice_id` without tenant scoping.
