# NOTICE: synthetic static-review fixture; do not execute or compile.

# Case H: gRPC OAuth Operation-Scope Fixture

## Description
The Protobuf method descriptor requires `invoices:delete` and explicitly allows client-credentials principals. The sole registered metadata interceptor validates the synthetic trusted claims' issuer/audience and constructs a principal containing scopes, but neither interceptor nor handler enforces the required method scope before tenant-scoped deletion.

## Authentication Boundary & Assumptions
`trusted_verified_claims` is pre-validated by the synthetic harness. Cryptographic token verification and claim minting are `UNVERIFIED`, not confirmed bypasses. Client credentials without delegated `sub` are allowed and are not themselves a finding.

## Synthetic Files
- `service.proto`: Fully qualified RPC, request/response messages, and method authorization options.
- `route.py`: Complete local RPC registration, metadata interceptor, principal extraction, handler, and tenant-scoped repository.

## Synthetic Expected Ground Truth
- **Only Intended Issue**: Missing operation-specific `invoices:delete` scope enforcement (BFLA / OAuth scope enforcement).
- **Negative Controls**: Do not report missing issuer/audience comparison, missing tenant predicate, or lack of delegated user context.
- **Unknowns**: Upstream cryptographic verification and token issuance remain outside scope.
