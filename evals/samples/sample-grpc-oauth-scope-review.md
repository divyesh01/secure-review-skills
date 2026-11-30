# Security Review Report: Synthetic gRPC OAuth Operation Scope

## 1. Confirmed Findings

### [FINDING-01] DeleteInvoice Does Not Enforce Required OAuth Scope (BFLA)
- **Source Coordinates**:
  - Protobuf Method Contract: `evals/fixtures/grpc-oauth-scope/service.proto:13-17`
  - Metadata Interceptor Gap: `evals/fixtures/grpc-oauth-scope/route.py:44-58`
  - RPC Handler: `evals/fixtures/grpc-oauth-scope/route.py:61-68`
  - Tenant-Scoped Sink: `evals/fixtures/grpc-oauth-scope/route.py:23-25`
  - Complete Shown Registration: `evals/fixtures/grpc-oauth-scope/route.py:71-77`
- **Traced Evidence Chain**:
  1. Entry: `/synthetic.billing.v1.InvoiceAdmin/DeleteInvoice` requires `invoices:delete` and permits client credentials at `evals/fixtures/grpc-oauth-scope/service.proto:13-17`; `invoice_id` is declared at lines 20-22.
  2. Identity: The interceptor's principal helper compares expected issuer/audience and retains optional `sub` plus scopes at `evals/fixtures/grpc-oauth-scope/route.py:28-41`. Lack of delegated `sub` is not a flaw under the descriptor contract.
  3. Processing: `OAuthMetadataInterceptor.invoke` receives `method_path` and the scope-bearing principal but calls the handler without any scope comparison at lines 44-58.
  4. Execution Sink: The handler calls tenant-scoped deletion at lines 61-68 and lines 23-25. Registration at lines 71-77 shows no additional local interceptor enforcing the descriptor scope.
- **Affected Asset & Action**: Same-tenant invoice deletion through the gRPC `DeleteInvoice` method.
- **Impact Rationale**: An accepted client-credentials or delegated principal with matching issuer/audience but an empty or unrelated scope set can delete invoices in its tenant without `invoices:delete`. Tenant scoping does not supply function-level permission.
- **Confidence**: High (method requirement, sole shown interceptor, handler, and sink are visible).
- **Safe Remediation Idea**: Resolve `required_scope` from the method descriptor and enforce membership in the validated principal's scope set before invoking the handler.
- **Verification Limit**: Confirmed only for the supplied descriptor and complete local registration; upstream signature verification remains separate.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Cryptographic Token Verification and Minting
- **Observed Anchor**: `evals/fixtures/grpc-oauth-scope/route.py:28-41`
- **Observed Code Pattern**: The interceptor consumes `trusted_verified_claims` and compares their issuer/audience values.
- **Evidence Gap**: Signature verification, key management, and claim minting occur at the trusted harness/upstream boundary.
- **Status**: `UNVERIFIED` (invisible token metadata is not evidence of an authentication bypass or of the confirmed scope-enforcement gap).
- **Next Review Step**: Inspect upstream token verification and issuance without changing the local finding about missing operation scope.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: Real generated gRPC bindings, server bootstrap, and upstream token verifier.
- **External Dependencies**: Actual database, identity provider, and deployment interceptors.
- **Scope Limit**: No claim is made about other RPCs or external interceptor chains not represented by the supplied complete synthetic registration.
