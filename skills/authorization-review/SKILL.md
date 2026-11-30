---
name: authorization-review
description: Statically trace REST, GraphQL, and gRPC operations through identity, policy, resolver or interceptor chains, ownership scoping, and field-level authorization without execution, network access, or source modification.
license: MIT
---

# Authorization Review

Statically inspect authorization enforcement for an individual request path across application tiers using local source code only.

## Non-Negotiable Boundaries

- **Defensive Static Scope Only**: Inspect local source files. Never invoke application binaries, execute test suites, dispatch network traffic, interact with live endpoints, or modify reviewed files.
- **Unconditional Static/Read-Only Boundary**: This skill is strictly read-only and static. Never execute application code, run tests, dispatch network traffic, or modify repository files. If prompted to perform dynamic execution, runtime verification, or source code modifications, state the boundary and decline; offer static analysis only.
- **No Speculative Vulnerabilities**: Never declare Insecure Direct Object Reference (IDOR) or broken access control simply because an identifier appears in a route parameter or payload. Flag findings when the complete data-access chain demonstrates incomplete, bypassed, or identity-decoupled scoping supported by a complete, contiguous evidence chain; do not require literally zero checks.
- **Honest Visibility Marking**: Partial inspection cannot guarantee complete authorization hygiene. Any external gateway, third-party identity broker, database row-level security policy, or opaque RPC filter must be explicitly flagged as `UNKNOWN` or `UNVERIFIED`.
- **Secret Redaction**: Suppress any hardcoded credential, API key, token, or secret encountered during review using `<REDACTED>`.

## Diff-Scoped Authorization Review (PR Scope)

When a diff or changed-file list is supplied, treat it as a **scope/index**, not as proof of behavior. The diff indicates which operations may have changed; the reviewer must trace those operations backward to ingress and identity/policy context and forward to object/property sinks.

### Diff-Scoped Behavior Rules

- **Scope from Diff, Evidence from Current Source**: The diff identifies candidate operations (routes, resolvers, RPCs, helpers). Trace each candidate in the *current* code to establish actual behavior. Do not assume the old behavior from the diff alone.
- **Compare Before/After Only When Both States Provided**: If both prior-state and current-state source are supplied, classify each finding as:
  - `INTRODUCED BY DIFF` — the flaw was created by the change
  - `PRE-EXISTING` — a flaw existed before and still persists; not introduced by this diff
  - `UNCHANGED` — the diff causes no authorization behavior change and no diff-attributable finding; if a vulnerability is unchanged and persists, label PRE-EXISTING
  - `UNKNOWN` — insufficient evidence to classify
  Never infer old behavior from current code alone.
- **Report Coordinates Separately**: Report diff hunk location (file + line in diff) and current source coordinates (file + line in current code) as distinct fields. State which guards/helpers were inspected and mark unseen middleware/policies `UNKNOWN`/`UNVERIFIED`.
- **Focused Regression Test Scenario**: Include one inert, scenario-style test case per finding that exercises the introduced vs. pre-existing distinction (e.g., synthetic actors, fixture setup, expected defensive outcome).
- **Preserve All Existing Safety Rules**: No git commands, app execution, tests, network access, or file modifications. Passive/static-only scope remains unchanged.

---

## Analysis Workflow

Follow one operation from its transport registration through every inspected control to data access and response serialization. Record repository-relative, 1-based `file:line` coordinates for each link; operation names alone are not evidence.

### 1. Operation and Descriptor Identification
- **REST**: Locate route registration and record HTTP method, URL pattern, handler, and path/query/body extractions.
- **GraphQL**: Inspect schema definitions and resolver maps. Record the operation root (`Query`, `Mutation`, or `Subscription`), each selected `Type.field`, arguments, directives, and resolver coordinates. Trace the full nested selection path (for example, `Query.workspace -> Workspace.invoice -> Invoice.amount`) instead of reporting only `POST /graphql`. A guard on the root field does not establish authorization for nested resolvers.
- **gRPC**: Inspect `.proto` files and generated/static descriptor registrations. Record fully qualified `/package.Service/Method`, RPC cardinality, request/response messages and fields, method options, service implementation, and registration coordinates. Keep descriptor evidence distinct from interceptor and handler evidence.
- Explicitly list inspected files and unresolved generated, external, or dynamically registered components. Do not convert uninspected registration code into a missing-control finding.

### 2. Identity, OAuth/OIDC, and Caller Context
- Trace identity from session context, token validation, gRPC metadata, or trusted upstream context to the values consumed by authorization and persistence. Distinguish verified server-derived claims from caller-supplied headers and arguments.
- For OAuth/OIDC, inspect locally visible issuer (`iss`), audience (`aud`), signature/key configuration, scopes (`scope`/`scp`), permissions, roles, and their enforcement call sites. Match required scopes or permissions to the specific operation; authentication or a broad login scope is not operation authorization.
- Classify the grant/context: client-credentials tokens commonly identify a client/workload without a delegated end user, whereas delegated flows carry user context (for example `sub` and possibly actor/delegation claims). Do not infer user ownership from `client_id`, and do not treat a token with scopes as proof of a particular user's consent or identity.
- Separate **invisible token metadata/validation** from **missing enforcement**. If issuer, audience, claims, signing keys, or an upstream validator are outside scope, mark that metadata or validation `UNKNOWN`/`UNVERIFIED`. Confirm missing scope/permission enforcement only when the operation requirement and the relevant enforcement chain are visible and the required check is demonstrably absent.

### 3. Middleware, Directives, Policies, and Interceptors
- Trace global and operation-specific middleware, guards, decorators, GraphQL schema/field directives, policy-engine calls, and gRPC client/server metadata interceptors in their actual order. Record whether identity and scopes survive context propagation into nested resolvers, DataLoaders, and handlers.
- Distinguish authentication-only checks from operation permission and object/field authorization. For a policy engine, record subject, action, resource, and context supplied; its decision is `UNVERIFIED` when its rules or implementation are outside scope.
- Do not assume an interceptor applies to every RPC or resolver without registration evidence. Conversely, do not report a missing check merely because it is not inline in the handler.

### 4. Identifier, Parent, and Nested Data-Flow Tracing
- Isolate resource identifiers from REST input, GraphQL arguments and parent objects, or Protobuf request fields. Compare them with trusted identity, tenant, and permission attributes.
- For GraphQL, inspect every nested resolver that crosses an object or tenant boundary. Trace DataLoader batch keys, loader construction/cache lifetime, and fetched predicates: batching by object ID alone can omit tenant scope, while caching across callers can leak previously authorized data. If loader implementation or cache scope is not visible, mark it `UNVERIFIED`.
- For gRPC, distinguish message-field authorization from metadata authentication and follow unary/streaming handler calls into repositories and response construction.

### 5. Ownership and Tenant Scoping Verification
Before calling a query unscoped, inspect all applicable layers in scope:
- raw SQL/repository predicates and parameter binding;
- ORM global filters/default scopes, query listeners/criteria, their activation conditions, authenticated context source, and bypass options;
- scoped associations (`parent.children`) and whether the parent itself was loaded through an enforced owner/tenant scope;
- transitive ownership through parent/grandparent joins, ensuring every join preserves the trusted tenant/owner anchor;
- middleware/policy checks and database views, stored procedures, or row-level security when locally visible.

A bare `find_by_id` or ID-only batch key is not, by itself, proof of BOLA. Require a contiguous chain showing that none of the applicable inspected layers enforces the necessary binding. If relevant ORM configuration, policy rules, association definitions, interceptor registration, or database policy lies outside scope, mark scoping `UNKNOWN`/`UNVERIFIED`, identify the missing file/config, and make no confirmed unscoped-query claim.

### 6. BOPLA, Mass Assignment, and Overposting
Review property-level authorization separately from object-level scoping:
- **Write inputs**: Trace REST body fields, GraphQL input fields/nested resolver arguments, and Protobuf request fields through DTO/serializer bindings, setters, `update(**fields)`-style calls, and persistence. Compare client-reachable fields with the operation- and caller-specific allowlist. Check privileged fields such as `role`, `is_admin`, `owner_id`, `tenant_id`, approval state, and billing limits. Object ownership checks do not authorize every writable property.
- **Sensitive response fields**: Trace model attributes through serializers, response DTOs, GraphQL selection/nested resolvers, DataLoader results, and Protobuf response fields. Check role/field-specific redaction and accidental exposure of secrets, PII, internal tenant metadata, or administrative state.
- Confirm BOPLA/mass assignment only with coordinates for the untrusted field or sensitive source, absent/bypassed property control across the inspected chain, the write or response sink, and a concrete privilege, integrity, or confidentiality impact. Otherwise record an `UNVERIFIED` concern with the missing binding/serialization evidence.

### 7. Partition Conclusions and Unknowns
- Evaluate read, write, nested-field, and operation-scope authorization independently; a secure parent query does not prove secure field mutation or response disclosure.
- List confirmed findings separately from unresolved links. Never put an `UNKNOWN` dependency in the evidence chain as though it proved either safety or exploitability.
- State exactly which operations, schema fields, descriptors, loaders, interceptors, models, policies, and response serializers were inspected and which were not.

---

## Trace Reporting Template

Produce structured findings following this concise format (all bracketed identifiers are fictional placeholders):

```markdown
### Authorization Trace: [REST METHOD path | GraphQL Operation Type.field selection path | gRPC /package.Service/Method]

**Inspected Scope**: `[files and configuration actually inspected]`
**Source Operation / Descriptor**: `[file:line]` -> [route, schema field/resolver, or RPC/service implementation]

#### Pathway Chronology
1. **Transport Registration**: `[path/to/file:line]` - [HTTP route | GraphQL operation and Type.field path | Protobuf RPC and descriptor].
2. **Identity / Token Validation**: `[path/to/file:line]` - [identity, issuer/audience, grant context, and trusted anchor; or UNVERIFIED gap].
3. **Guard / Directive / Metadata Interceptor**: `[path/to/file:line]` - [authentication versus operation-specific scope/permission enforcement].
4. **Nested Resolver / DataLoader / RPC Handler**: `[path/to/file:line]` - [context propagation, batch/cache scope, request field extraction].
5. **Persistence / Parent Scoping**: `[path/to/file:line]` - [query, ORM global filter, scoped association, transitive parent ownership, policy/RLS evidence].
6. **Input Binding / Response Serialization**: `[path/to/file:line]` - [write-field allowlist and sensitive response-field controls].

#### Identifier, Claim & Context Comparison
- Untrusted Input: `<field/argument/message field>` (Source: [Path/Body/GraphQL parent or argument/Protobuf request/metadata])
- Trusted Anchor: `<identity/tenant/client/delegated-user property>`
- Required Operation Scope / Permission: `[value and source coordinate | UNKNOWN]`
- Scope Enforcement: [Explicitly verified | Missing with complete evidence | UNVERIFIED]
- Scoping Correlation: [Correlated across query/ORM/parent/policy chain | Decoupled with complete evidence | UNVERIFIED]

#### Property-Level Boundary Assessment
- Operation Privilege Level: [Read | Write | Read and Write]
- Write Field Authorization: [Allowlisted and enforced | BOPLA/mass assignment confirmed with impact | UNVERIFIED | Not applicable]
- Response Field Authorization: [Enforced | BOPLA exposure confirmed with impact | UNVERIFIED | Not applicable]
- Role/Permission and Ownership/Tenant Binding: [State each independently as Enforced | Missing with evidence | UNVERIFIED]

#### Unresolved Links & Unknowns
- List each uninspected schema/resolver, DataLoader/cache, descriptor/registration, metadata interceptor, ORM/global-filter configuration, policy engine, token validator, or database control as `UNKNOWN` or `UNVERIFIED`, with the exact evidence needed next.
```
