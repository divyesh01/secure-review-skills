# Security Review Report: Synthetic GraphQL Nested Resolver

## 1. Confirmed Findings

### [FINDING-01] Nested Invoice DataLoader Omits Tenant and Parent Scope (BOLA)
- **Source Coordinates**:
  - Nested Field Descriptor: `evals/fixtures/graphql-nested-resolver/schema.graphql:10-19`
  - Flawed Nested Resolver: `evals/fixtures/graphql-nested-resolver/route.py:78-85`
  - ID-Only Loader: `evals/fixtures/graphql-nested-resolver/route.py:45-46`
  - Execution Sink: `evals/fixtures/graphql-nested-resolver/route.py:33-36`
- **Traced Evidence Chain**:
  1. Entry: `Query.workspace -> Workspace.invoice -> Invoice.amount` is declared at `evals/fixtures/graphql-nested-resolver/schema.graphql:6-19` and registered at `evals/fixtures/graphql-nested-resolver/route.py:92-95`.
  2. Root Control: `Query.workspace` correctly binds workspace ID and authenticated tenant at `evals/fixtures/graphql-nested-resolver/route.py:23-25` and lines 70-75.
  3. Nested Processing: `resolve_workspace_invoice` ignores the authorized parent and caller tenant, passing only the supplied invoice ID to a loader whose batch key is ID-only (lines 45-46 and 78-85).
  4. Execution Sink: `fetch_batch` executes `WHERE id IN :invoice_ids` with only `invoice_ids` at lines 33-36; the resulting invoice amount is returned by the resolver at lines 88-89.
- **Affected Asset & Action**: Read access to invoice amounts through an authorized workspace's nested GraphQL field.
- **Impact Rationale**: A caller authorized for its own workspace can supply another tenant's invoice ID and retrieve that invoice's amount because neither tenant nor parent workspace constrains the nested fetch.
- **Confidence**: High (complete synthetic resolver-to-query chain in the supplied files).
- **Safe Remediation Idea**: Include the authenticated tenant and authorized parent workspace in loader batch keys and repository predicates; reject invoices not belonging to that parent.
- **Verification Limit**: Limited to the supplied schema, resolver map, request-local loader, and inert repositories. No claim is made about other fields or GraphQL engine configuration.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Authentication and GraphQL Engine Internals
- **Observed Anchor**: `evals/fixtures/graphql-nested-resolver/route.py:50-67`
- **Observed Code Pattern**: The fixture consumes `trusted_auth_context` and constructs a fresh loader per request.
- **Evidence Gap**: Cryptographic authentication and GraphQL engine execution internals are not included.
- **Status**: `UNVERIFIED` (the harness identity is trusted by contract; no authentication bypass is asserted).
- **Next Review Step**: Inspect upstream authentication and engine directives if reviewing a real service; no cross-request cache finding is supported by this request-local fixture.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: GraphQL server bootstrap, executable-schema construction, and upstream authentication middleware.
- **External Dependencies**: Real database driver and any external policy engine (none is present in the supplied resolver chain).
- **Runtime Environment**: Transport, deployment, and production cache configuration.
