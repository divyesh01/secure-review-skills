# Security Review Report: Synthetic BOPLA and Mass Assignment

## 1. Confirmed Findings

### [FINDING-01] Self-Update Mass-Assigns Privileged Properties (Write BOPLA)
- **Source Coordinates**:
  - Field Contracts: `evals/fixtures/bopla-mass-assignment/route.py:10-12`
  - Untrusted Body and Call Site: `evals/fixtures/bopla-mass-assignment/route.py:65-82`
  - Unrestricted Assignment: `evals/fixtures/bopla-mass-assignment/route.py:29-32`
- **Traced Evidence Chain**:
  1. Entry: `update_own_profile_controller` reads the client body at lines 65-73. The same-user guard at lines 69-70 and tenant-scoped lookup at lines 75-78 prevent unrelated object-level access.
  2. Contract: Only `display_name` and `time_zone` are self-service mutable, while persisted properties include `role` and `tenant_id` (lines 10-12).
  3. Processing: Lines 80-81 pass the entire body to `apply_changes`, which copies every field without the allowlist at lines 29-32.
  4. Execution Sink: `repository.save(profile)` persists the unrestricted model at line 82.
- **Affected Asset & Action**: Self-service mutation of authorization and tenant-ownership properties.
- **Impact Rationale**: A caller can modify `tenant_id` and corrupt record ownership, moving the profile outside its original tenant-scoped view, and can tamper with stored `role` integrity despite the same-user object check.
- **Confidence**: High (body-to-model-to-save chain and observed field contract are local).
- **Safe Remediation Idea**: Bind a self-update DTO and allow only `SELF_SERVICE_MUTABLE_FIELDS`; reject or ignore every other property before model mutation.
- **Verification Limit**: Impact is confined to the shown persisted profile fields; downstream role consumption is not assumed.

### [FINDING-02] Basic Team Read Exposes Sensitive Profile Properties (Read BOPLA)
- **Source Coordinates**:
  - Response Contract and Sensitive Fields: `evals/fixtures/bopla-mass-assignment/route.py:11-12`
  - Basic Permission and Response Sink: `evals/fixtures/bopla-mass-assignment/route.py:87-100`
  - Unrestricted Serializer: `evals/fixtures/bopla-mass-assignment/route.py:34-36`
- **Traced Evidence Chain**:
  1. Entry: `team_profile_controller` requires `profile:read-basic` and loads a same-tenant profile at lines 87-95.
  2. Contract: `BASIC_PROFILE_RESPONSE_FIELDS` excludes persisted `role`, `tenant_id`, `ssn`, and `salary` at lines 11-12.
  3. Processing: `to_dict` returns all model attributes at lines 34-36 without the response allowlist.
  4. Execution Sink: Line 100 returns that unrestricted dictionary to the basic-read caller.
- **Affected Asset & Action**: Basic team-profile read of teammate PII, compensation, role, and tenant metadata.
- **Impact Rationale**: A same-tenant caller with basic-read permission receives a teammate's SSN and salary, exceeding the observed basic-field contract and disclosing confidential information.
- **Confidence**: High (sensitive model fields and direct response chain are explicit).
- **Safe Remediation Idea**: Serialize a basic-profile response DTO containing only `BASIC_PROFILE_RESPONSE_FIELDS`; use separate privileged serializers for broader contracts.
- **Verification Limit**: Tenant isolation is present and no cross-tenant BOLA is asserted.

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)

### [CONCERN-01] Upstream Authentication Context Minting
- **Observed Anchor**: `evals/fixtures/bopla-mass-assignment/route.py:52-62`
- **Observed Code Pattern**: Both operations consume synthetic pre-validated identity and permission claims.
- **Evidence Gap**: Cryptographic verification and permission issuance are outside the fixture.
- **Status**: `UNVERIFIED` (trusted by contract; not a confirmed bypass).
- **Next Review Step**: Inspect real authentication and permission-issuance controls separately.

---

## 3. Out-of-Scope Areas

- **Uninspected Files**: Real HTTP bindings, authentication middleware, and persistent database implementation.
- **Runtime Environment**: Deployment and audit infrastructure.
- **Scope Limit**: Only the two shown operations and field contracts are evaluated; no other endpoint is covered.
