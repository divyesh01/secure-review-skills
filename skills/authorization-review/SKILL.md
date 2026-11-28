---
name: authorization-review
description: Statically trace a single request pathway from endpoint routing through authentication, authorization policy guards, object retrieval, and ownership scoping without dynamic execution or network access.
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

---

## Analysis Workflow

Follow an isolated request trajectory from endpoint registration to data persistence:

### 1. Route Ingress Identification
- Locate the router declaration (e.g., controller mapping, framework route decorator, dispatcher entry).
- Note HTTP method, URL pattern, and parameter extractions (path tokens, query arguments, body payloads).

### 2. Identity Context Propagation
- Trace how caller identity is extracted from request context (session stores, token decoders, security headers).
- Determine whether identity context is trusted (server-minted claims) or client-supplied.
- If identity extraction relies on upstream web-tier headers not validated within local source, mark identity context validation as `UNVERIFIED`.

### 3. Middleware & Policy Interceptors
- Inspect middleware pipelines, route guards, decorators, and interceptor classes applied to the target route.
- Confirm whether interceptors perform broad authentication checks (is the user logged in?) versus granular authorization checks (does the caller have the required permission/role for this specific resource?).

### 4. Identifier Extraction vs. Identity Context
- Isolate the exact source of target resource IDs (e.g., `req.params.id`, `body.organization_id`).
- Compare the resource identifier against trusted identity attributes (e.g., `req.user.account_id`, `jwt.sub`).
- Note whether the identifier is accepted unconditionally from untrusted user input without cross-referencing tenant or user affiliation.

### 5. Data Access & Scoping Verification
- Inspect repository queries, ORM calls, or raw SQL statements executing the fetch or mutation.
- Check whether query predicates bind to both the requested resource identifier AND the authenticated caller's tenant/ownership token:
  - *Well-scoped example*: `WHERE id = :resource_id AND tenant_id = :authenticated_tenant`
  - *Unscoped example*: `WHERE id = :resource_id`
- Evaluate read versus write boundaries: verify if mutative operations (PUT, POST, DELETE, PATCH) enforce stricter permission thresholds than read queries.

---

## Trace Reporting Template

Produce structured findings following this concise format:

```markdown
### Authorization Trace: [METHOD] [Path]

**Source Route**: `[file:line]` -> Controller method / handler name

#### Pathway Chronology
1. **Routing**: `[path/to/file:line]` - Route registration and parameter extraction.
2. **Authentication**: `[path/to/file:line]` - Caller identity resolution (`req.user`).
3. **Guard / Interceptor**: `[path/to/file:line]` - Policy or role enforcement (`HasRole`, `Authorize`).
4. **Identifier Sourcing**: `[path/to/file:line]` - Resource identifier extracted from untrusted input (`[param_name]`).
5. **Persistence / Scoping**: `[path/to/file:line]` - Data query and scoping predicates.

#### Identifier & Context Comparison
- Untrusted Parameter: `<param>` (Source: Path/Body/Query)
- Trusted Anchor: `<identity_property>` (Source: Session/Token/Context)
- Scoping Correlation: [Correlated in query | Decoupled | UNVERIFIED]

#### Boundary Assessment
- Operation Privilege Level: [Read-Only | Mutative State Change]
- Role/Permission Check: [Explicitly verified | Missing | UNVERIFIED]
- Ownership/Tenant Binding: [Enforced | Missing | UNVERIFIED]

#### Unresolved Links & Unknowns
- List any unresolved external calls, uninspected middleware handlers, microservice authorizations, or unverified database triggers as `UNKNOWN` or `UNVERIFIED`.
```
