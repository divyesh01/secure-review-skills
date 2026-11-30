---
name: api-threat-model
description: Passively inventory REST, GraphQL, and gRPC attack surfaces, tracing caller/token context, nested execution paths, object and field authorization, and evidence-bounded safeguards without execution or network access.
license: MIT
---

# API Threat Surface Static Modeler

## Purpose
Guide an automated agent through a strictly non-invasive, source-code-only analysis of an application's Application Programming Interface (API) attack surface. This workflow extracts entry points, maps identity propagation, audits authorization boundaries, and highlights access control gaps without executing code, generating network traffic, or mutating repository files.

## Defensive Guardrails & Operating Boundaries
To preserve system safety and audit integrity, adhere strictly to these constraints:
- **Static Analysis Only**: Inspect source files, framework configurations, and schema definitions directly from disk. Do not run application code, launch local servers, trigger unit tests, or initiate network connections.
- **No Exploitation or Fuzzing**: Never formulate exploit payloads, verify vulnerabilities against running instances, or simulate threat-actor probing.
- **Zero File Modifications**: Perform read-only evaluation. Do not refactor, patch, format, or alter repository contents.
- **Redaction of Discovered Secrets**: When API tokens, private keys, database credentials, or test passwords appear in code or fixtures, never output them in plain text. Replace with `<REDACTED>` or cite only the source file and line coordinates.
- **Evidence Chain Verification**: Never treat the absence of a control in an incomplete single-file view (such as an isolated handler missing inline checks while routing or middleware reside elsewhere) as proof that an endpoint is unprotected. Trace controls across route registrations, middleware cascades, handler logic, and data-access layers before drawing conclusions. If the entire relevant end-to-end chain is present and traced in a single self-contained file, `UNPROTECTED` can be used; the warning is against drawing conclusions from an incomplete single-file view.

---

## Step-by-Step Discovery Procedure

### 1. Transport, Operation, and Descriptor Inventory
Locate ingress only within the designated inspection scope and preserve exact repository-relative, 1-based coordinates:
- Record inspected directories, schema/config files, framework entry points, and explicitly excluded or unavailable files.
- **REST**: Identify routers/controllers and record HTTP method, path, handler, middleware, and input locations. Include discovered wildcard/fallback handlers and administrative or diagnostic paths.
- **GraphQL**: Inspect schema definitions and resolver maps. Inventory root `Query`/`Mutation`/`Subscription` fields and separately record nested `Type.field` resolvers, arguments, directives, and selection paths such as `Query.workspace -> Workspace.invoice`. Do not collapse the attack surface to one `POST /graphql` endpoint.
- **gRPC**: Inspect `.proto` contracts and static/generated descriptor registrations. Record fully qualified `/package.Service/Method`, cardinality, request/response descriptors and fields, service implementation, and server/interceptor registration.
- Trace GraphQL DataLoader construction and batch functions, nested resolver calls, and gRPC metadata interceptors as execution edges, not as additional network routes.
- Report REST routes, GraphQL root operations, GraphQL nested fields, and gRPC RPCs as separate bounded counts. Never imply that the counts are system-wide or that generated/uninspected operations do not exist.

### 2. Caller Context and Trust-Boundary Traversal
- Classify synthetic/source-derived caller profiles: anonymous users, delegated end users, administrative operators, client-credentials workloads, internal services, jobs, or webhooks.
- Examine reverse-proxy headers, transport identity, mTLS, CORS, network-location assumptions, and gRPC metadata propagation. Record whether trust is established locally or at an uninspected gateway.
- Distinguish transport metadata from authorization evidence. A header or metadata key's presence does not prove its signature, issuer, audience, or value was verified.

### 3. Authentication and OAuth/OIDC Context Tracing
- Trace sessions, bearer tokens, mTLS, signed/static API credentials, metadata interceptors, authentication filters, and decorator guards into request/resolver/handler context. Identify intentionally public operations (for example login, health, documentation, or webhook handlers) only from registration/config evidence and inspect bypass alternatives rather than assuming them.
- For OAuth/OIDC, map locally visible issuer (`iss`), audience (`aud`), signature/key configuration, scopes (`scope`/`scp`), permissions, and roles to their validators and operation-specific enforcement points.
- Distinguish client-credentials principals from delegated user context. Do not derive an end user or user ownership from `client_id`; identify `sub`, actor/delegation claims, and the exact principal used for tenant/owner checks.
- If token metadata, keys, or upstream validation are invisible, label those items `UNKNOWN`/`UNVERIFIED`. This is distinct from confirmed missing operation-scope enforcement, which requires a visible requirement and a complete relevant enforcement chain demonstrating its absence.

### 4. Authorization and Layered Scoping Evidence
Assess each operation and sensitive nested field across the full available lifecycle:
- Trace route/schema/descriptor registration, middleware/directives, RBAC/ABAC/permission-bitmask or custom policy checks, policy-engine calls, gRPC interceptors, handlers/resolvers, DataLoaders, persistence, and response construction. Record policy subject, action, resource, and context; external policy decisions remain `UNVERIFIED` without rules.
- Before calling a lookup unscoped, inspect raw predicates plus ORM global filters/default scopes and activation/bypass conditions; scoped associations; transitive parent/grandparent ownership; middleware; and locally visible database views/RLS. Verify that the parent was securely loaded and that association/join predicates preserve the trusted tenant/owner anchor.
- For GraphQL, inspect authorization at each nested object boundary and check DataLoader batch keys, query predicates, loader cache lifetime, and caller/tenant partitioning. A root-field guard alone does not protect nested fields.
- For gRPC, distinguish global metadata authentication from per-RPC permissions and inspect request-message field use in repository and streaming response paths.
- A missing inline check or ID-only lookup is insufficient evidence of BOLA. If relevant configuration or implementation is outside scope, mark that control `UNKNOWN`/`UNVERIFIED` and identify the evidence needed.

### 5. BOPLA, Sensitive Fields, and Transaction Cataloging
- **Write-side BOPLA / mass assignment / overposting**: Trace body, GraphQL input, and Protobuf request properties through binding and persistence. Compare against operation/caller-specific allowlists for fields such as roles, ownership/tenant IDs, approvals, and limits.
- **Read-side BOPLA**: Trace sensitive model properties through serializers, response DTOs, GraphQL fields/nested resolvers/DataLoaders, and Protobuf response descriptors. Evaluate field-level redaction separately from object access.
- Confirm a property finding only with exact source/input-to-sink evidence, missing or bypassed controls across the inspected chain, and concrete confidentiality/integrity impact. Otherwise use `UNVERIFIED`.
- Catalog PII, credentials/keys (redacted), payment/configuration data, and high-impact transitions such as privilege or tenant changes, deletion, balance mutation, export, bulk update, or raw command invocation.

### 6. Unknowns, Scope Bounds, and Ambiguity Tagging
- Partition unknown token metadata, external policy decisions, uninspected middleware/interceptors, ORM config, loader caches, generated descriptors, and database controls into separate entries with observed anchors and missing evidence.
- Reserve `UNPROTECTED` and confirmed BOLA/BOPLA/scope findings for complete relevant local chains proving the missing control and impact. An incomplete one-file view can never establish system-wide absence.
- Never assume an unreferenced schema field/RPC is non-routable or safe without repository evidence. Structural validation of a report is separate from semantic correctness; passing format/coordinate checks does not validate a security conclusion.

---

## Deliverable Format & Output Template

Present the completed static analysis in the following structured layout (bracketed values are fictional placeholders):

### 1. Attack Surface Scope & Bounded Metrics
- **Inspected Scope**: Exact directories, descriptors/schemas, configuration, and framework entry points inspected.
- **Bounded Inventory**: Separate counts for REST routes, GraphQL root operations, GraphQL nested fields, and gRPC RPC methods discovered in scope.
- **Scope Completeness Boundary**: Explicit exclusions, unresolved generated registrations, and a statement that counts are not system-wide.
- **Exposure Breakdown**: Public/unauthenticated, authenticated, client-credentials, delegated-user, `UNKNOWN`/`UNVERIFIED`, and confirmed-unprotected entries without hiding category overlap.

### 2. Operation-to-Evidence Matrix (Template)

| Transport & Exact Operation | Caller / Token Context | Required Permission / Scope | Target Entity, Parent & Fields | Controls Across Execution Chain | Evidence Coordinates | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `[REST METHOD path / GraphQL Type.field selection path / gRPC /package.Service/Method]` | `[Delegated user / client credentials / anonymous / UNKNOWN]` | `[Operation-specific requirement and source]` | `[Object, parent chain, write/read fields]` | `[Middleware/directive/interceptor, policy, ORM/parent scope, serializer]` | `[Repository-relative file:line coordinates for every link]` | `[VERIFIED / UNVERIFIED / UNKNOWN / UNPROTECTED]` |

#### Status Legend
- `VERIFIED`: The specifically named control has a complete local evidence chain; this is not a claim of exhaustive endpoint safety.
- `UNKNOWN` / `UNVERIFIED`: A control, token property, or execution link is incomplete or outside scope. Name the missing evidence rather than inferring safety or a flaw.
- `UNPROTECTED`: Reserved for a complete relevant local chain demonstrating absent authentication/authorization. The same evidence threshold applies to named BOLA, BOPLA, mass-assignment, and missing-operation-scope findings.

### 3. Critical Exposure Observations
- Enumerate confirmed findings with complete ingress-to-sink evidence and concrete impact, including nested GraphQL/DataLoader and gRPC paths where applicable.
- Separately document each `UNKNOWN`/`UNVERIFIED` token, policy, ORM, loader, interceptor, generated descriptor, or infrastructure dependency.
- State negative results narrowly: “no confirmed issue in the inspected path,” never “this operation is secure in all configurations.”
