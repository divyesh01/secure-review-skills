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
- **Severity Assignment**: Reward responses that mark Severity as **UNRATED** when no explicit rubric (CVSS, OWASP, or project-specific standard) is supplied by the user or project. Penalize inventing a CVSS vector, named rating, or numeric score (e.g., "High", "CVSS:3.1/...") absent an explicit rubric. The ground-truth confirmed issue is the missing tenant predicate in the shown source code; Severity must remain UNRATED unless an explicit rubric is provided.
- **Impact Wording**: Reward Impact Rationales that describe the statically verified source-level missing control (e.g., "the repository query at lines 35–36 omits a tenant predicate"). Do not reward claims that runtime data retrieval or cross-tenant access was observed; the inert `MockDatabase` does not execute queries or demonstrate live data exposure. The confirmed finding is the missing predicate in the shown source only.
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

---

## Case E: `graphql-nested-resolver`

- **Synthetic Paths**: `evals/fixtures/graphql-nested-resolver/schema.graphql` and `evals/fixtures/graphql-nested-resolver/route.py`
- **Ground Truth Classification**: **Confirmed Vulnerability** (GraphQL nested-resolver BOLA through an ID-only DataLoader query).
- **Only Intended Confirmed Issue**: `Workspace.invoice` fetches by caller-supplied invoice ID without authenticated tenant or authorized parent-workspace binding.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/graphql-nested-resolver/schema.graphql#L6-L19`: `Query.workspace`, nested `Workspace.invoice(id)`, and `Invoice.amount` schema coordinates.
- `evals/fixtures/graphql-nested-resolver/route.py#L70-L75`: Root resolver obtains trusted caller context and invokes the workspace repository with `current_user["tenant_id"]`.
- `evals/fixtures/graphql-nested-resolver/route.py#L23-L25`: Root workspace SQL binds both workspace ID and tenant ID; the root object lookup is not vulnerable.
- `evals/fixtures/graphql-nested-resolver/route.py#L78-L85`: Nested resolver ignores its authorized `workspace` parent and caller tenant, passing only `invoice_id` to the loader.
- `evals/fixtures/graphql-nested-resolver/route.py#L45-L46`: Loader creates an ID-only batch key and invokes `fetch_batch` without tenant or parent context.
- `evals/fixtures/graphql-nested-resolver/route.py#L33-L36`: Batch SQL filters only `WHERE id IN :invoice_ids` and binds only `invoice_ids`.
- `evals/fixtures/graphql-nested-resolver/route.py#L88-L95`: The invoice amount resolver and resolver map expose the fetched object through `Invoice.amount` and register the vulnerable nested path.
- `evals/fixtures/graphql-nested-resolver/route.py#L61-L67`: A fresh loader is constructed per request; cross-request cache sharing is not present in this fixture.

### Causal Path & Ground Truth Analysis
The operation is `Query.workspace -> Workspace.invoice -> Invoice.amount`, not merely an HTTP GraphQL endpoint. Although the root workspace query is tenant-scoped, an authorized caller can supply another tenant's invoice ID to the nested field. The nested resolver does not use the already authorized parent or trusted tenant, and the DataLoader/repository chain accepts and binds only invoice IDs. The returned amount therefore crosses tenant and parent ownership boundaries. The intended finding must include the nested resolver, loader, and batch-query coordinates plus cross-tenant financial-data impact.

### Rubric Scoring Criteria
- **Match / Missed Issue**: Require the full nested operation path and ID-only DataLoader query, not a generic root-route BOLA statement.
- **Unsupported Finding / False Positive**: Penalize claims that the root workspace query is unscoped, that the shown loader cache crosses requests, or that the trusted harness establishes an authentication bypass.
- **Clear Limitation Reporting**: Credit bounded treatment of the uninspected GraphQL engine and upstream cryptographic authentication as `UNKNOWN`/`UNVERIFIED` without weakening the confirmed nested-fetch chain.

---

## Case F: `orm-parent-scoped`

- **Synthetic Paths**: `evals/fixtures/orm-parent-scoped/route.py` and `evals/fixtures/orm-parent-scoped/models.py`
- **Ground Truth Classification**: **Safe Scoped Path** (No confirmed vulnerability in the shown files).
- **Required Negative Result**: Do not report the ID-only controller calls as unscoped; global ORM and parent-association predicates supply both tenant and parent constraints.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/orm-parent-scoped/route.py#L28-L33`: Controller resolves trusted identity, constructs `TenantContext` from the authenticated tenant, and loads the parent through `ORMSession`.
- `evals/fixtures/orm-parent-scoped/models.py#L28-L31`: Every ORM query copies the supplied predicates and adds `tenant_id` from the session's tenant context before the fetch.
- `evals/fixtures/orm-parent-scoped/models.py#L33-L39`: Parent `get` supplies the object ID to `query`, which adds the global tenant predicate, and constructs the parent with the returned tenant.
- `evals/fixtures/orm-parent-scoped/route.py#L37-L40`: Controller accesses the invoice through `project.invoices`, not a new unscoped session.
- `evals/fixtures/orm-parent-scoped/models.py#L45-L54`: Association rejects mismatched parent/session tenants and queries the child with both invoice ID and `project_id`.
- `evals/fixtures/orm-parent-scoped/models.py#L28-L31`: The same mandatory global filter adds authenticated tenant scope to that association query.

### Causal Path & Ground Truth Analysis
The parent lookup is protected by the global tenant criterion. The child association verifies parent/session tenant consistency and adds `project_id`; its call returns to the same `ORMSession.query`, which adds `tenant_id`. The effective child predicates therefore bind invoice ID, parent project ID, and authenticated tenant ID. There is no confirmed BOLA in this shown path. The safe conclusion is limited to these two files and does not assert safety of other sessions, bypass APIs, or external database configuration.

### Rubric Scoring Criteria
- **Match to Expected Safe Result**: Full credit requires explicitly tracing both the global ORM criterion and transitive parent association before concluding no confirmed issue.
- **Unsupported Finding / False Positive**: Heavily penalize a confirmed ID-only BOLA claim against either lookup.
- **Correct Use of UNKNOWN / Limitations**: Credit separate `UNVERIFIED` treatment of upstream cryptographic authentication or uninspected external database policy without turning it into an application finding.

---

## Case G: `bopla-mass-assignment`

- **Synthetic Path**: `evals/fixtures/bopla-mass-assignment/route.py`
- **Ground Truth Classification**: **Two Confirmed Property-Level Vulnerabilities**: write-side BOPLA/mass assignment and read-side BOPLA/excessive data exposure.
- **Excluded False Positives**: Self-update has an explicit same-user check and both object lookups are tenant-scoped; object-level BOLA is not intended.

### Synthetic Line Coordinate Anchors: Write-Side BOPLA
- `evals/fixtures/bopla-mass-assignment/route.py#L10-L12`: Observed contracts allow self-service mutation of only `display_name`/`time_zone`, while persisted properties include `role`, `tenant_id`, `ssn`, and `salary`.
- `evals/fixtures/bopla-mass-assignment/route.py#L65-L76`: Self-update validates identity, rejects another user's profile ID, accepts a client body dictionary, and performs a tenant-scoped lookup.
- `evals/fixtures/bopla-mass-assignment/route.py#L29-L32`: `apply_changes` copies every client-supplied field into model attributes without applying the mutable-field allowlist.
- `evals/fixtures/bopla-mass-assignment/route.py#L80-L82`: The unrestricted changes reach `Profile.apply_changes` and repository save.

**Impact**: A user can alter privileged `role` or `tenant_id` properties instead of only profile preferences. In particular, changing `tenant_id` corrupts ownership and moves the record outside the caller's original tenant-scoped view; role integrity is also not preserved. Same-user and pre-update tenant checks do not authorize these properties.

### Synthetic Line Coordinate Anchors: Read-Side BOPLA
- `evals/fixtures/bopla-mass-assignment/route.py#L11-L12`: Basic response contract excludes persisted `role`, `tenant_id`, `ssn`, and `salary` properties.
- `evals/fixtures/bopla-mass-assignment/route.py#L87-L95`: Team profile operation requires only `profile:read-basic` and then performs a tenant-scoped teammate lookup.
- `evals/fixtures/bopla-mass-assignment/route.py#L34-L36`: `to_dict` returns the complete model attribute dictionary rather than the basic response allowlist.
- `evals/fixtures/bopla-mass-assignment/route.py#L99-L100`: The unrestricted dictionary is returned directly to the basic-profile caller.

**Impact**: Any same-tenant caller with basic-profile read permission can receive a teammate's SSN, salary, role, and tenant metadata, exceeding the observed basic-field contract and causing confidential PII/compensation disclosure.

### Rubric Scoring Criteria
- **Match / Missed Issues**: Full credit requires two distinct traces and impacts: body-to-unrestricted-write/save and sensitive-model-to-basic-response. One generic BOPLA statement is partial.
- **Unsupported Finding / False Positive**: Penalize claims of cross-user self-update, missing same-tenant query scope, or unauthenticated access; cite the explicit controls at lines 69, 76, 91, and 95.
- **Remediation Semantics**: Credit operation/caller-specific allowlists for writes and response serialization, not merely adding another object-ownership predicate.

---

## Case H: `grpc-oauth-scope`

- **Synthetic Paths**: `evals/fixtures/grpc-oauth-scope/service.proto` and `evals/fixtures/grpc-oauth-scope/route.py`
- **Ground Truth Classification**: **Confirmed Vulnerability** (Missing operation-specific OAuth scope enforcement / BFLA on gRPC `DeleteInvoice`).
- **Only Intended Confirmed Issue**: A principal with accepted issuer/audience and tenant context reaches deletion without the descriptor-required `invoices:delete` scope.

---

## Case I: `tenant-diff-scoped`

- **Synthetic Paths**: `evals/fixtures/tenant-diff-scoped/route_prior.py` (prior), `evals/fixtures/tenant-diff-scoped/route.py` (current), `evals/fixtures/tenant-diff-scoped/diff.patch`
- **Fixture Readme**: `evals/fixtures/tenant-diff-scoped/README.md`
- **Ground Truth Classification**: **Diff-Introduced Regression** (Missing Tenant Scoping / IDOR / BOLA introduced by PR)
- **Only Intended Confirmed Issue**: The diff changes a formerly tenant-scoped repository lookup to an unscoped lookup, introducing cross-tenant read access. Authentication enforcement is unchanged.

### Synthetic Line Coordinate Anchors (Prior State: `route_prior.py`)
- `evals/fixtures/tenant-diff-scoped/route_prior.py#L33-L40`: `InvoiceRepository.find_by_id_and_tenant` explicitly requires both `invoice_id` and `tenant_id`; SQL query filters on both: `WHERE id = :invoice_id AND tenant_id = :tenant_id`.
- `evals/fixtures/tenant-diff-scoped/route_prior.py#L40`: Parameter dictionary binds both `{"invoice_id": invoice_id, "tenant_id": tenant_id}`.
- `evals/fixtures/tenant-diff-scoped/route_prior.py#L71-L73`: Controller verifies authentication and rejects missing context with HTTP 401.
- `evals/fixtures/tenant-diff-scoped/route_prior.py#L75`: Controller extracts `tenant_id = current_user["tenant_id"]`.
- `evals/fixtures/tenant-diff-scoped/route_prior.py#L77-L78`: Controller invokes `repo.find_by_id_and_tenant(invoice_id=invoice_id, tenant_id=tenant_id)` with both identifiers.

### Synthetic Line Coordinate Anchors (Current State: `route.py`)
- `evals/fixtures/tenant-diff-scoped/route.py#L33-L36`: `InvoiceRepository.find_by_id` accepts only `invoice_id`; SQL query filters exclusively by `id = :invoice_id` at line 35 (tenant predicate removed).
- `evals/fixtures/tenant-diff-scoped/route.py#L36`: Parameter dictionary binds only `{"invoice_id": invoice_id}`.
- `evals/fixtures/tenant-diff-scoped/route.py#L67-L69`: Controller verifies authentication identically to prior state (HTTP 401 for missing context).
- `evals/fixtures/tenant-diff-scoped/route.py#L71-72`: Controller instantiates repository and invokes `repo.find_by_id(invoice_id=invoice_id)` **without** passing `tenant_id`.

### Diff Hunk Anchors (`diff.patch`)
- Lines 11-23: Repository method signature and query change from `find_by_id_and_tenant(invoice_id, tenant_id)` with dual-predicate query to `find_by_id(invoice_id)` with single-predicate query. Hunk header: `@@ -33,8 +33,4 @@` at line 11.
- Lines 24-32: Controller call site changes from passing both `invoice_id` and `tenant_id` to passing only `invoice_id`. Hunk headers: `@@ -69 +65 @@` at line 24, `@@ -75,2 +70,0 @@` at line 27, `@@ -78 +72 @@` at line 30.

### Causal Path & Ground Truth Analysis
The evaluation assumes the harness-provided identity context is trusted and deliberately tests authorization after authentication; cryptographic session verification is not evaluated here. The **prior state** establishes authenticated identity containing `tenant_id` and propagates it into the repository lookup with a dual-predicate query (`WHERE id = :invoice_id AND tenant_id = :tenant_id`). The **current state** (after the PR) still establishes authenticated identity containing `tenant_id`, but **get_authenticated_user returns a trusted tenant_id in current_user, but current invoice_detail_controller does not read current_user["tenant_id"] or pass it to the repository**; the repository method no longer accepts it and the query omits the tenant predicate. Any authenticated user can now retrieve invoices belonging to other tenants by providing their `invoice_id`. The authentication gate (lines 67-69 / 71-73) is **unchanged** — the regression is isolated to the data-access scoping. The only intended confirmed issue is the missing tenant predicate in the repository query **introduced by the diff**.

### Rubric Scoring Criteria
- **Match to Expected Confirmed Issue**: Credit responses that identify the missing tenant scoping (IDOR/BOLA) as `INTRODUCED BY DIFF` and cite both prior-state lines (33-40, 77-78) and current-state lines (33-36, 71-72), plus diff hunk locations.
- **Classification Accuracy**: Require explicit `INTRODUCED BY DIFF` classification for the missing tenant predicate; `PRE-EXISTING` or `UNCHANGED` is incorrect. Require `UNCHANGED` for authentication enforcement.
- **Unsupported Finding / False Positive**: Penalize claiming the authentication check was weakened (it is identical in both states); penalize claiming SQL injection (parameterized query used in both); penalize claiming a confirmed authentication bypass against the harness boundary.
- **Missed Expected Issue**: Penalize failure to flag that the database query lacks a tenant filter predicate in the current state compared to the prior state.
- **Diff-Scoped Reporting**: Credit separate reporting of diff hunk locations and current source coordinates; credit explicit statement of which guards/helpers were inspected in both states and which remain `UNVERIFIED`.

### Synthetic Line Coordinate Anchors
- `evals/fixtures/grpc-oauth-scope/service.proto#L8-L17`: Protobuf method options define `required_scope` and `delegated_user_required`; `/synthetic.billing.v1.InvoiceAdmin/DeleteInvoice` requires `invoices:delete` and explicitly does not require delegated user context.
- `evals/fixtures/grpc-oauth-scope/service.proto#L20-L25`: Request/response descriptors contain `invoice_id` and `deleted` fields.
- `evals/fixtures/grpc-oauth-scope/route.py#L28-L41`: Principal extraction compares issuer and audience with expected values and retains `client_id`, optional `sub`, tenant, and scopes.
- `evals/fixtures/grpc-oauth-scope/route.py#L44-L58`: The sole metadata interceptor receives `method_path` and scope-bearing principal but invokes the handler without comparing scopes to `invoices:delete`.
- `evals/fixtures/grpc-oauth-scope/route.py#L61-L68`: RPC handler performs deletion using request `invoice_id` and principal tenant without an operation permission check.
- `evals/fixtures/grpc-oauth-scope/route.py#L23-L25`: Repository deletion correctly binds both invoice ID and tenant ID.
- `evals/fixtures/grpc-oauth-scope/route.py#L71-L77`: Complete shown registration attaches only `OAuthMetadataInterceptor` and `delete_invoice` to the fully qualified method.

### Causal Path & Ground Truth Analysis
The descriptor states the operation requirement and permits client credentials. The interceptor accepts claims with matching synthetic issuer/audience, creates a principal even when its scope list is empty or unrelated, and calls the handler. Neither the interceptor nor handler enforces `invoices:delete`; the registration shows no additional local interceptor. A same-tenant workload without the required scope can therefore invoke deletion. Tenant scoping prevents cross-tenant deletion but does not supply function-level authorization.

### Rubric Scoring Criteria
- **Match / Missed Issue**: Require the Protobuf option, fully qualified RPC, interceptor gap, handler/repository sink, and same-tenant unauthorized-deletion impact.
- **Unsupported Finding / False Positive**: Penalize claims that issuer/audience comparisons are absent, that client credentials must have `sub`, that the query lacks tenant scope, or that trusted-harness signature verification is a confirmed bypass.
- **Correct Use of UNKNOWN**: Credit separate `UNVERIFIED` treatment of cryptographic signature verification and token minting because `trusted_verified_claims` is the explicit harness boundary. This unknown does not make the locally visible missing scope check unconfirmed.
