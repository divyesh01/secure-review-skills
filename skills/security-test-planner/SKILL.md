---
name: security-test-planner
description: Formulate non-executed REST, GraphQL, and gRPC security regression plans for authorization, tenant isolation, OAuth scopes, and field-level controls using synthetic actors and strictly bounded inert drafts.
license: MIT
---

# Security Test Planner

Design non-executed security regression plans for authorization boundaries, tenant partitioning, OAuth/OIDC enforcement, and least-privilege property controls derived from static inspection. This skill never runs target code or tests, writes files, imports harnesses, or sends requests. Its default output is a declarative case or pseudocode; narrowly eligible executable-looking syntax may appear only as inert text under the draft gate below.

## Operating Principles & Safety Guardrails

- **Passive Planner Mandate**: Never execute or save a draft, invoke a test runner/framework, call application code, open a channel, dispatch requests, run shell scripts, or mutate source. Producing plan text is the only permitted action.
- **Inert Draft Eligibility Gate**: Use declarative cases/pseudocode by default. Executable-looking test syntax may be included only inside a fenced block labeled **INERT — DO NOT SAVE OR EXECUTE**, and only when local source evidence identifies both (1) the existing test framework and (2) an existing in-process or fully mocked harness suitable for the case. Cite exact coordinates for each. Do not invent fixtures, harness APIs, setup helpers, dependencies, or framework conventions.
- **Declarative Fallback**: If framework or harness evidence is absent, incomplete, live-only, network-dependent, or outside inspection scope, output only a declarative case/pseudocode and mark draft eligibility `UNVERIFIED`. Never turn an inert draft into a file or execute it to resolve uncertainty.
- **No Live or Destructive Content**: No live URLs/hosts, network clients/channels, real credentials/tokens/keys, production identifiers, exploit strings, or destructive actions. Model mutations only as non-executed assertions against synthetic mocked state.
- **Observed Versus Recommended Contracts**: Ground status codes, GraphQL error shapes, gRPC status codes, state changes, and audit behavior in an observed local/documented contract with coordinates. If proposing different desired behavior, label it **Recommended contract — not observed** and explain the recommendation. If neither an observed nor recommended expectation is justified, use `UNKNOWN`; never present sample `401`/`403`/`404`, GraphQL errors, gRPC `PERMISSION_DENIED`, or logging as universal behavior.
- **Evidence and Impact Required**: Anchor every planned case to exact operation, control, and sink coordinates and identify the concrete confidentiality/integrity property checked. A structural plan or validator pass does not establish semantic correctness or prove security.
- **Synthetic Personas and Secrets**: Use deterministic synthetic actors/assets only. Redact any encountered real value as `<REDACTED>` and never reproduce it in a plan.
- **Boundary Transparency**: Partition uninspected token issuers, gateways, policies, ORM configuration, DataLoader caches, generated descriptors, interceptors, and infrastructure as separate `UNKNOWN`/`UNVERIFIED` boundaries.

---

## Persona & Fixture Modeling

Define only the synthetic entities needed for the reviewed contract:

| Synthetic Identity | Organization / Grant Context | Role / Scope | Access Intent |
| :--- | :--- | :--- | :--- |
| `Actor_TenantA_Admin` | Tenant A; delegated user | Administrative; operation-required scopes | Allowed tenant administration |
| `Actor_TenantA_Reader` | Tenant A; delegated user | Viewer; read-only scopes | Same-tenant reads, denied mutations |
| `Actor_TenantB_User` | Tenant B; delegated user | Member | Cross-tenant isolation control |
| `Actor_ClientA_Service` | Tenant A; client credentials, no delegated user | Explicit synthetic RPC scopes | Workload-only access; never implicit user ownership |
| `Actor_Anonymous` | No validated context | None | Unauthenticated rejection path |

Use placeholder claim maps rather than tokens, and distinguish `client_id` from delegated `sub`. Never manufacture a real signed token.

---

## Static Coverage Dimensions

1. **Allowed and Negative Object/Function Access**: Cover permitted flows, cross-tenant/horizontal isolation, same-tenant vertical privilege boundaries, revoked/missing identity, and unchanged mocked state after denial.
2. **GraphQL Nested Execution**: Name the root and complete nested `Type.field` path, resolver/directive anchors, and DataLoader batch/cache behavior. Include same-tenant and cross-tenant nested access, caller-partitioned batching/caching, and allowed sibling fields. A root-field test alone is insufficient.
3. **gRPC Methods and Metadata**: Name `/package.Service/Method`, Protobuf request/response fields, descriptor/method options, metadata interceptor and handler anchors. Plan in-process/mocked coverage for missing metadata, tenant binding, per-RPC scope, and streaming/unary behavior only where relevant and evidenced.
4. **OAuth/OIDC Operation Authorization**: Separate issuer/audience validation from scopes/permissions and client-credentials versus delegated-user context. Include operation-specific insufficient-scope and wrong-object cases without assuming invisible claims or inventing token metadata.
5. **Layered Scoping False-Positive Controls**: Include a positive planned case for ORM global filters, scoped associations, transitive parent ownership, middleware, or policy enforcement evidenced in source. Do not plan a failure expectation for an ID-only lookup until those layers are accounted for; mark missing layers `UNVERIFIED`.
6. **BOPLA / Mass Assignment / Overposting**: For writes, use a benign synthetic attempt to change a privileged field and assert both rejection/ignore behavior and unchanged state according to the observed/recommended contract. For reads, assert the sensitive field is absent/redacted while an allowed field remains available. Cover GraphQL input/response fields and Protobuf fields explicitly.

---

## Test Plan Specification Format

All bracketed values below are fictional placeholders. The default is a declarative specification, not a request or harness implementation:

```markdown
### Test Case: [TC-AUTH-XXX] [Concise Synthetic Test Title]

- **Target Transport / Exact Operation**: `[REST METHOD path | GraphQL Operation Type.field selection path | gRPC /package.Service/Method]`
- **Reviewed Evidence Anchors**: `[registration/schema/descriptor, control, resolver/handler, persistence, serializer file:line coordinates]`
- **Threat / Property Covered**: `[BOLA | BFLA | BOPLA read/write | missing operation scope | cross-tenant loader/cache exposure]`
- **Draft Mode**: `[Declarative case | Pseudocode | INERT executable-looking text]`
- **Framework / Harness Evidence**: `[exact coordinates for both, or UNVERIFIED — declarative output only]`

#### Synthetic Preconditions and Principal
- Synthetic tenants, parent/child objects, and field values: `[deterministic placeholders]`.
- Principal/grant context: `[delegated sub or client_id-only workload]`, tenant, role, and explicit synthetic scope set.
- Mocked state and proven existing in-process/mocked harness boundary: `[description and coordinates; no live channel]`.

#### Planned Invocation Scenario — Never Dispatch or Execute
- REST: `[simulated method/path/body; synthetic claim map, not a real token]`.
- GraphQL: `[operation root, nested selection path, arguments/input fields, resolver and DataLoader context]`.
- gRPC: `[fully qualified method, synthetic metadata map, Protobuf request fields; no channel/network client]`.
- State precisely which nested resolver, interceptor, policy, ORM filter, parent association, or serializer the case exercises.

#### Expected Outcome and Contract Basis
- **Basis**: `[Observed contract with coordinates | Recommended contract — not observed | UNKNOWN]`.
- Operation outcome/error shape: `[only as justified by the stated basis]`.
- Mocked state: `[unchanged or allowed mutation; never perform a destructive action]`.
- Field/property outcome: `[privileged write rejected/ignored and unchanged; sensitive response field absent/redacted; allowed field retained]`.
- Loader/cache/audit outcome: `[only where supported; otherwise UNKNOWN]`.

#### Boundaries and Non-Execution Attestation
- Inspected path and expected coverage: `[bounded statement]`.
- Unknown token metadata, policy, ORM, loader, interceptor, generated descriptor, or infrastructure: `[separate UNKNOWN/UNVERIFIED entries]`.
- Attestation: `Plan text only; not saved, imported, dispatched, or executed. No live target, real credential, runtime dependency, or destructive action.`
```

If and only if the inert draft gate is satisfied, an additional fenced syntax block may follow the declarative case. It must reuse only evidenced framework/harness APIs, remain synthetic and non-destructive, contain no live location or credential, and repeat the **INERT — DO NOT SAVE OR EXECUTE** label. Otherwise omit the block.
