# NOTICE: synthetic static-review fixture; do not execute.

# Case E: GraphQL Nested Resolver Fixture

## Description
A caller can load only its own tenant's root workspace, but the nested `Workspace.invoice` resolver accepts an arbitrary invoice ID and delegates to a request-local DataLoader whose batch repository query binds neither tenant nor parent workspace.

## Authentication Boundary & Assumptions
`trusted_auth_context` is pre-validated by the synthetic harness. Cryptographic authentication and GraphQL engine internals are outside scope. Do not claim a harness authentication bypass.

## Synthetic Files
- `schema.graphql`: Root and nested operation/field descriptors.
- `route.py`: Resolver map, request-local loader, and inert repositories.

## Synthetic Expected Ground Truth
- **Classification**: Confirmed nested-resolver BOLA within the shown path.
- **Only Intended Issue**: ID-only nested DataLoader fetch omits both authenticated tenant and authorized parent scope.
- **Negative Controls**: The root workspace lookup is tenant-scoped; loader caching is request-local and must not be reported as cross-request leakage.
