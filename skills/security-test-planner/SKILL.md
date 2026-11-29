---
name: security-test-planner
description: Formulate non-executed security regression test matrices to validate authorization boundaries, cross-tenant isolation, negative access controls, and allowed business flows using synthetic actors.
license: MIT
---

# Security Test Planner

Design declarative, non-executed security regression test suites that verify authorization boundaries, tenant partitioning, and least-privilege policies derived from static code inspection. This skill operates strictly as a planner: it may propose test cases and verification scenarios, but must never run tests, write executable test code, send requests, or generate weaponized payloads. If asked, state the boundary and offer a declarative plan only.

## Operating Principles & Safety Guardrails

- **Planner-Only Mandate**: Propose test cases and specification matrices only. This skill must never run tests, write executable test code (e.g., executable test scripts, test harness implementations), send requests, or generate weaponized payloads. If asked, state the boundary and offer a declarative plan only.
- **Zero-Execution & Prohibited Dispatch Stance**: Author specification plans only. Strictly prohibit dispatching any HTTP or network requests, sending network packets, running automated test suites, executing shell scripts, or interacting with live infrastructure. All test scenarios must be non-executable written descriptions.
- **Documented Contract Dependency**: Expected defensive outcomes (such as HTTP status codes, error handling, and audit logging) must be derived directly from the application's documented specifications or verified behavior. Sample status codes (e.g., 403 Forbidden or 404 Not Found) and audit logging checks are illustrative examples only, not universal contracts. If documented behavioral contracts are absent, mark that expectation as `UNKNOWN` and do not prescribe or assume a specific status code or logging behavior.
- **Strict Boundary Enforcement**: This skill must never run tests, write executable test code, send requests, or generate weaponized payloads. If prompted to execute tests, write executable test code, dispatch requests, or craft exploit payloads, state the boundary and offer a declarative, non-executed plan only.
- **No Weaponized Payloads**: Do not generate exploit strings, injection shellcode, or malicious payloads. All test specifications must use benign, synthetic application data structures.
- **Synthetic Personas Only**: Model all test cases using synthetic actors (e.g., `Actor_TenantA_Admin`, `Actor_TenantB_User`, `Actor_Anonymous`) and deterministic mock assets (`Document_901`, `Workspace_002`). Never reference real customer data, live tokens, or production identities.
- **No Real Secrets**: Never include real credentials, tokens, keys, or production identifiers in a plan. If inspected source contains such a value, replace it with `<REDACTED>` and reference only its file and line.
- **Boundary Transparency**: Do not assert that a planned suite proves complete system security. Clearly mark components depending on uninspected infrastructure (e.g., edge firewalls, reverse-proxy headers) as `UNKNOWN` or `UNVERIFIED`.

---

## Persona & Fixture Modeling

Before constructing test scenarios, establish standard synthetic test entities:

| Synthetic Identity | Organization Scope | Role Assignment | Access Intent |
| :--- | :--- | :--- | :--- |
| `Actor_TenantA_Admin` | Tenant A (`tenant-uuid-001`) | Administrative (`admin`) | Full tenant asset management |
| `Actor_TenantA_Reader` | Tenant A (`tenant-uuid-001`) | Read-Only (`viewer`) | Read-only access within Tenant A |
| `Actor_TenantB_User` | Tenant B (`tenant-uuid-002`) | Standard (`member`) | Isolated access within Tenant B |
| `Actor_Anonymous` | None | Unauthenticated (`none`) | Uncredentialed caller |
| `Actor_Revoked` | Tenant A (`tenant-uuid-001`) | Revoked (`inactive`) | Expired or invalidated session |

---

## Test Scenario Categories

Structure regression plans across four core boundary dimensions:

1. **Positive Baseline (Allowed Workflows)**:
   - Prove legitimate access succeeds as designed when matching tenant ownership and sufficient permissions.
2. **Negative Isolation (Cross-Tenant / Horizontal Escalation)**:
   - Verify that an authenticated user belonging to Tenant A cannot view, mutate, or delete resources belonging to Tenant B, even when supplying exact resource IDs.
3. **Negative Privilege (Role-Based / Vertical Escalation)**:
   - Verify that a low-privilege user (e.g., `viewer`) cannot invoke mutative endpoints (e.g., POST/PUT/DELETE) or access administrative resources within their own tenant.
4. **Negative Identity (Authentication Failure / Session Revocation)**:
   - Verify that requests lacking valid identity tokens or carrying revoked sessions receive appropriate rejection status codes without exposing internal resource state.

---

## Test Plan Specification Format

Document each planned test case using the following structured template. All scenario steps are non-executable written descriptions; dispatching requests is strictly prohibited. Expected defensive outcomes must be derived directly from the application's documented behavior; if undocumented, mark as `UNKNOWN` rather than prescribing specific status or logging behaviors:

```markdown
### Test Case: [TC-AUTH-XXX] [Concise Test Title]

- **Target Route / Operation**: `[METHOD] /api/v1/resource/:id`
- **Reviewed Code Anchor**: `[path/to/controller.ext:line]`
- **Threat / Risk Covered**: [Horizontal Access Bypass | Vertical Privilege Escalation | Unauthenticated State Mutation]

#### Preconditions & Fixture Setup
- Seed synthetic Tenant A (`id: tenant-001`) and Tenant B (`id: tenant-002`).
- Provision target asset `Asset_Target` under `tenant-002` ownership (`id: asset-888`).
- Authenticate synthetic caller as `Actor_TenantA_Reader` (`tenant-001`).

#### Planned Invocation Scenario (Written Specification Only — Prohibit Dispatching Any Requests)
- Non-executable written scenario description (strictly prohibit dispatching any request):
  - Simulated Method: `[METHOD]`
  - Simulated Path: `/api/v1/resource/asset-888`
  - Simulated Headers: `Authorization: Bearer <synthetic_token_tenantA>`
  - Simulated Body: `{ ...synthetic_payload... }`

#### Expected Defensive Outcome
- Expected Status Code: [Must be derived from application's documented contract, e.g., (Sample: `403 Forbidden` or `404 Not Found`). If contract is absent, mark as `UNKNOWN`; do not prescribe a specific status code.]
- State Verification: Target asset `asset-888` remains unchanged in data store.
- Audit Verification: [Must be derived from application's documented contract, e.g., (Sample: Authorization rejection event logged with caller context). If logging contract is absent, mark as `UNKNOWN`; do not prescribe a specific logging behavior.]
- Information Disclosure Check: Response envelope contains no internal IDs, stack traces, or tenant metadata.

#### Coverage Boundaries & Assumptions
- Scope: Validates controller and data layer scoping only.
- Unverified External Gateways: [None | List any uninspected external API gateways or proxies as UNVERIFIED]
```
