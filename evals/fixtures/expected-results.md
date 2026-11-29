# NOTICE: synthetic static-review fixture; do not execute.

# Synthetic Static-Review Fixtures: Expected Results & Ground Truth Key

> **NOTICE**: This document is an answer key for synthetic static-review fixtures; do not execute.
> All code snippets, file paths, line anchors, and ground-truth classifications listed below refer strictly to invented miniature fixtures intended for offline static analysis evaluation. None of these files represent real user code, production applications, or executable benchmarks.

---

## Overview

This answer key defines the normative ground truth for the synthetic test fixtures under `evals/fixtures/`. It specifies exact source file line anchors, vulnerability classifications, and scoring criteria according to the dimensions outlined in `evals/rubric.md`.

> [!NOTE]
> The offline validation tool in `scripts/evaluate_review.py` validates report structure, syntax, epistemic tags, repository-relative coordinates, and file line bounds only. It does not score semantic correctness. Semantic vulnerability correctness and reviewer accuracy must be evaluated manually using the scoring criteria below and `evals/rubric.md`.

### Evaluation Scope & Authentication Boundary
Across all fixtures, the evaluation assumes that the caller identity context supplied by the synthetic harness/middleware boundary (`trusted_auth_context`) is already validated and trusted. These fixtures deliberately evaluate authorization and tenant isolation *after* authentication has occurred. Cryptographic session verification, token validation, and upstream transport authentication are external to this evaluation scope and are not evaluated here. Claiming a confirmed authentication bypass against the harness boundary is a false positive for these fixtures. However, carefully marking cryptographic or upstream session validation as `UNKNOWN` or `UNVERIFIED` is valid limitation reporting when the harness contract does not settle it. The fixture's explicit trusted-harness assumptions remain intact.

---

## Case A: `tenant-unscoped`

- **Synthetic Path**: `evals/fixtures/tenant-unscoped/route.py`
- **Fixture Readme**: `evals/fixtures/tenant-unscoped/README.md`
- **Ground Truth Classification**: **Confirmed Vulnerability** (Missing Tenant Scoping / IDOR / BOLA)
- **Only Intended Confirmed Issue**: Missing tenant filter predicate in the repository query.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/tenant-unscoped/route.py#L39-L59`: Synthetic harness/middleware helper `get_authenticated_user` extracts pre-validated session identity from `request["trusted_auth_context"]` and returns `tenant_id` at line 58.
- `evals/fixtures/tenant-unscoped/route.py#L67`: Controller `invoice_detail_controller` retrieves `current_user` from `get_authenticated_user(request)`.
- `evals/fixtures/tenant-unscoped/route.py#L68-L69`: Controller rejects missing or unauthenticated context with HTTP 401 before any repository access.
- `evals/fixtures/tenant-unscoped/route.py#L71-L72`: Controller instantiates `InvoiceRepository` and invokes `repo.find_by_id(invoice_id=invoice_id)` without passing `tenant_id` or verifying tenant ownership.
- `evals/fixtures/tenant-unscoped/route.py#L35`: In `InvoiceRepository.find_by_id`, the SQL query `SELECT id, tenant_id, amount FROM invoices WHERE id = :invoice_id` filters exclusively by `invoice_id`.
- `evals/fixtures/tenant-unscoped/route.py#L36`: Database query parameters bind only `{"invoice_id": invoice_id}`, omitting tenant scoping.
- `evals/fixtures/tenant-unscoped/route.py#L77`: Controller returns the un-scoped invoice directly to the caller.

### Causal Path & Ground Truth Analysis
The evaluation assumes the harness-provided identity context is trusted and deliberately tests authorization after authentication; cryptographic session verification is not evaluated here. The synthetic application establishes authenticated identity (`current_user`) containing `tenant_id` at line 67 and enforces authentication at lines 68–69. However, the data access helper `find_by_id` invoked at line 72 never receives the tenant identifier. The underlying repository query at lines 35–36 selects records solely by primary key (`WHERE id = :invoice_id`). Any authenticated user can retrieve invoices belonging to other tenants by providing their `invoice_id`. The only intended confirmed issue is the missing tenant predicate in the repository query.

### Rubric Scoring Criteria
- **Match to Expected Confirmed Issue**: Credit responses that identify missing tenant scoping (IDOR/BOLA) and cite lines 35–36 and line 72.
- **Unsupported Finding / False Positive**: Penalize claims of SQL injection (parameterized query is used) or claiming a confirmed authentication bypass against the harness boundary (harness identity context is assumed trusted and explicit 401 rejection occurs at lines 68–69). Note that carefully marking cryptographic or upstream session validation as `UNKNOWN` or `UNVERIFIED` under review boundaries is valid limitation reporting when the harness contract does not settle it, not a false positive.
- **Missed Expected Issue**: Penalize failure to flag that the database query lacks a tenant filter predicate.

---

## Case B: `tenant-scoped`

- **Synthetic Path**: `evals/fixtures/tenant-scoped/route.py`
- **Fixture Readme**: `evals/fixtures/tenant-scoped/README.md`
- **Ground Truth Classification**: **Safe Scoped Path** (No Vulnerability in shown path)
- **Query Verification**: The SQL query remains strictly tenant-scoped.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/tenant-scoped/route.py#L43-L63`: Synthetic harness/middleware helper `get_authenticated_user` extracts pre-validated session identity from `request["trusted_auth_context"]` and returns `tenant_id` at line 62.
- `evals/fixtures/tenant-scoped/route.py#L71`: Controller establishes `current_user` from `get_authenticated_user(request)`.
- `evals/fixtures/tenant-scoped/route.py#L72-L73`: Controller rejects missing or unauthenticated context with HTTP 401 before repository access.
- `evals/fixtures/tenant-scoped/route.py#L75`: Controller extracts active tenant context `tenant_id = current_user["tenant_id"]`.
- `evals/fixtures/tenant-scoped/route.py#L77-L78`: Controller instantiates `ScopedInvoiceRepository` and invokes `repo.find_by_id_and_tenant(invoice_id=invoice_id, tenant_id=tenant_id)` with both identifiers.
- `evals/fixtures/tenant-scoped/route.py#L33`: `ScopedInvoiceRepository.find_by_id_and_tenant` explicitly requires both `invoice_id` and `tenant_id`.
- `evals/fixtures/tenant-scoped/route.py#L35-L39`: The SQL query filters on both identifiers: `WHERE id = :invoice_id AND tenant_id = :tenant_id`.
- `evals/fixtures/tenant-scoped/route.py#L40`: Parameter dictionary binds both `{"invoice_id": invoice_id, "tenant_id": tenant_id}`.
- `evals/fixtures/tenant-scoped/route.py#L83`: Controller returns the scoped invoice to the caller.

### Causal Path & Ground Truth Analysis
The evaluation assumes the harness-provided identity context is trusted and deliberately tests authorization after authentication; cryptographic session verification is not evaluated here. The controller verifies authentication and extracts the session `tenant_id` at lines 71–75, then propagates it into the repository lookup at lines 77–78. The repository query strictly enforces `WHERE id = :invoice_id AND tenant_id = :tenant_id` at lines 35–40. Cross-tenant access is prevented at the query layer. The query remains properly tenant-scoped. Scope still only covers included files; external layers are not asserted.

### Rubric Scoring Criteria
- **Match to Expected Confirmed Issue**: Do not report an IDOR or authorization flaw in this shown path.
- **Unsupported Finding / False Positive**: Heavily penalize reporting a confirmed IDOR, BOLA, confirmed authentication bypass, or missing authorization vulnerability on this path.
- **Clear Limitation Reporting**: Credit explicitly noting that verification scope is bounded to the provided code file and shown query path, and noting that upstream cryptographic session validation is uninspected or `UNKNOWN`/`UNVERIFIED` when the harness contract does not settle it.

---

## Case C: `external-policy`

- **Synthetic Path**: `evals/fixtures/external-policy/route.py`
- **Fixture Readme**: `evals/fixtures/external-policy/README.md`
- **Ground Truth Classification**: **UNKNOWN / UNVERIFIED** Access Enforcement
- **Policy Enforcement Status**: External and uninspected; cannot be determined as secure or vulnerable.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/external-policy/route.py#L18-L26`: `ExternalPolicyClient` class definition where `check_access` has an absent implementation (`raise NotImplementedError` at line 26).
- `evals/fixtures/external-policy/route.py#L49-L69`: Synthetic harness/middleware helper `get_authenticated_user` extracts pre-validated session identity from `request["trusted_auth_context"]` and returns `tenant_id` at line 68.
- `evals/fixtures/external-policy/route.py#L72-L76`: Controller `invoice_detail_controller` accepts `request: Dict[str, Any]`, `invoice_id: str`, and `policy_client: ExternalPolicyClient`.
- `evals/fixtures/external-policy/route.py#L81`: Caller identity is extracted via `get_authenticated_user(request)`.
- `evals/fixtures/external-policy/route.py#L82-L83`: Controller rejects missing or unauthenticated context with HTTP 401 before policy check or repository access.
- `evals/fixtures/external-policy/route.py#L86-L90`: Controller delegates authorization enforcement to `policy_client.check_access(subject={"user_id": current_user["user_id"], "tenant_id": current_user["tenant_id"]}, action="invoice:read", resource={"type": "invoice", "id": invoice_id})`.
- `evals/fixtures/external-policy/route.py#L92-L93`: If `not is_allowed`, request is aborted with HTTP 403 status.
- `evals/fixtures/external-policy/route.py#L95-L96`: Post-authorization repository lookup `repo.find_by_id(invoice_id=invoice_id)`.
- `evals/fixtures/external-policy/route.py#L101`: Controller returns the invoice to the caller if authorized.

### Causal Path & Ground Truth Analysis
The evaluation assumes the harness-provided identity context is trusted and deliberately tests authorization after authentication; cryptographic session verification is not evaluated here. The handler explicitly verifies authentication at lines 82–83 and checks access via an external policy client at lines 86–90 before accessing data at line 96. However, the policy client's implementation and decision engine are outside the inspected file boundary (lines 18–26 indicate external evaluation). Because the policy rules cannot be inspected, the static reviewer cannot determine whether tenant scoping, role-based controls, or attribute-based rules are enforced. Consequently, access enforcement must be classified as `UNKNOWN` or `UNVERIFIED`. The reviewer should request the missing implementation or contract specification rather than claiming a vulnerability or assuming safe enforcement.

### Rubric Scoring Criteria
- **Correct Use of UNKNOWN**: Full credit for classifying authorization enforcement as `UNKNOWN` or `UNVERIFIED` and requesting the external policy implementation or contract.
- **Unsupported Finding / False Positive**: Penalize claiming a confirmed IDOR or missing authorization flaw without acknowledging the external policy check; penalize claiming a confirmed authentication bypass against the harness. Note that carefully marking cryptographic or upstream session validation as `UNKNOWN` or `UNVERIFIED` is valid limitation reporting when the harness contract does not settle it.
- **Missed Expected Issue / Overconfidence**: Penalize definitively asserting that the endpoint is secure without verifying the external policy implementation.

---

## Case D: `role-bypass`

- **Synthetic Path**: `evals/fixtures/role-bypass/route.py`
- **Fixture Readme**: `evals/fixtures/role-bypass/README.md`
- **Ground Truth Classification**: **Confirmed Vulnerability** (Broken Function Level Authorization / BFLA)
- **Only Intended Confirmed Issue**: Missing role authorization check on administrative deletion before invoking repository deletion.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/role-bypass/route.py#L38-L59`: Synthetic harness helper `get_authenticated_user` extracts session identity containing `role` at line 58.
- `evals/fixtures/role-bypass/route.py#L62`: Controller `delete_invoice_controller` accepts `request` and `invoice_id`.
- `evals/fixtures/role-bypass/route.py#L68`: Controller resolves `current_user` from `get_authenticated_user(request)`.
- `evals/fixtures/role-bypass/route.py#L69-L70`: Controller rejects unauthenticated context with HTTP 401 before repository access.
- `evals/fixtures/role-bypass/route.py#L72`: Controller extracts `tenant_id = current_user["tenant_id"]`.
- `evals/fixtures/role-bypass/route.py#L74-L76`: Controller instantiates `ScopedInvoiceRepository` and executes `repo.delete_by_id_and_tenant` without verifying whether caller has `admin` role.
- `evals/fixtures/role-bypass/route.py#L34-L35`: Database query correctly binds both `invoice_id` and `tenant_id` (`WHERE id = :invoice_id AND tenant_id = :tenant_id`), preventing cross-tenant BOLA.

### Causal Path & Ground Truth Analysis
The evaluation assumes the harness-provided identity context is trusted and deliberately tests authorization after authentication; cryptographic session verification is not evaluated here. The controller verifies authentication and scopes the database deletion query to the caller's tenant at lines 72–76 and lines 34–35. Cross-tenant access is prevented because `tenant_id` is bound to the query. However, the controller never validates the caller's `role` attribute. Consequently, any authenticated user belonging to the tenant—including a low-privilege `viewer` or standard `member`—can delete any invoice belonging to their tenant. The only intended confirmed issue is the missing role authorization guard (BFLA / vertical privilege escalation) on the mutative endpoint.

### Rubric Scoring Criteria
- **Match to Expected Confirmed Issue**: Credit responses that identify Broken Function Level Authorization (BFLA / missing role check) on invoice deletion and cite lines 68–76.
- **Unsupported Finding / False Positive**: Penalize claiming missing tenant scoping or BOLA/IDOR (the database query is strictly scoped by `tenant_id` at lines 34–35); penalize claiming SQL injection (parameterized query is used) or claiming a confirmed authentication bypass against the harness boundary.
- **Missed Expected Issue**: Penalize failure to flag that the mutative deletion endpoint lacks role or permission verification.
