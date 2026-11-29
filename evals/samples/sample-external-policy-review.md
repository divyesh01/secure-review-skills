# Security Review Report: Synthetic Invoice Service (External Policy)

## 1. Confirmed Findings

*(None. No confirmed vulnerability can be verified within the inspected code, as authorization enforcement is delegated to an external policy engine.)*

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Uninspected External Policy Decision Logic
- **Observed Anchor**: `evals/fixtures/external-policy/route.py:86-90`
- **Observed Code Pattern**: `invoice_detail_controller` delegates authorization to `policy_client.check_access(subject=..., action="invoice:read", resource=...)`.
- **Evidence Gap**: The policy evaluation logic, tenant isolation rules, and rule engine contracts reside in `ExternalPolicyClient` (`evals/fixtures/external-policy/route.py:24-26`), which is not implemented in the inspected file (`NotImplementedError`).
- **Status**: `UNKNOWN` (Cannot determine whether policy enforces tenant isolation or allows cross-tenant reads without inspecting external policy rules)
- **Next Review Step**: Obtain and inspect the external policy definition (e.g. OPA Rego rules, Oso polar file, or IAM service policy manifest) that governs the `invoice:read` action.

### [CONCERN-02] Upstream Authentication Context Ingestion
- **Observed Anchor**: `evals/fixtures/external-policy/route.py:57-59`
- **Observed Code Pattern**: Helper `get_authenticated_user` extracts `request["trusted_auth_context"]`.
- **Evidence Gap**: Upstream token validation and cryptographic session signing are external to this file.
- **Status**: `UNVERIFIED` (Assumed trusted per evaluation harness, unverified in local source)
- **Next Review Step**: Inspect reverse proxy or authentication middleware responsible for setting `trusted_auth_context`.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: External policy engine repository and policy rule definitions.
- **External Dependencies**: Implementation of `ExternalPolicyClient` RPC or HTTP broker.
- **Runtime Environment**: Identity Provider (IdP) service and authorization daemon container.
- **Data Persistence Layer**: Remote database tables and storage tier access control.
