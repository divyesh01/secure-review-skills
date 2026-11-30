---
name: evidence-based-findings
description: Compile compact, evidence-grounded security findings separating statically verified flaws, unverified concerns, and uninspected scope with exact source coordinates and zero speculative ratings.
license: MIT
---

# Evidence-Based Findings

Structure and communicate code-level security review outcomes using verifiable evidence chains. Every finding must be anchored directly in local source code without speculative severity inflation or dynamic code execution.

## Core Rules & Guardrails

- **Static Evidence Mandate**: Base every conclusion exclusively on static review of local repository files. Never execute code, trigger network traffic, probe live targets, or alter the inspected codebase.
- **Unconditional Static/Read-Only Boundary**: This skill operates strictly under an unconditional static and read-only boundary. Never perform active probing, script execution, or code patching. If directed to validate findings through active probing, execute verification scripts, or patch code, state the boundary and refuse; formulate static, code-grounded findings only.
- **Strict Evidence Sufficiency**: If an issue cannot be traced from input ingress through processing to the sink within local code, never classify it as a confirmed finding. Mark it as an unverified concern tagged with `UNKNOWN` or `UNVERIFIED`.
- **Mandatory Coordinates & Evidence Chain**: Every confirmed finding must document precise, repository-relative source coordinates (Route / Ingress, Flawed Logic, Execution Sink with repo-relative paths and 1-based line or range numbers strictly under `- **Source Coordinates**`) and a complete step-by-step traced evidence chain from entry to sink. Absolute host or drive-qualified paths and malformed line ranges are rejected. If the contiguous path cannot be fully traced in local code, classify it as an unverified concern instead.
- **Conditional Diff-Scoped Classification Fields**: For pull request or diff-scoped reviews, every confirmed finding must additionally carry the two conditional fields `Classification` and `Diff Hunk Location`, exactly as defined in the diff-scoped contract below. Both fields are required for PR/diff-scoped reviews and must be omitted for whole-file reviews; they are never required outside diff scope. Classification records change provenance only.
- **Canonical Structure & Strict Zero-Findings Syntax**: Findings must strictly use the canonical `### [FINDING-XX] [Title]` format. When no confirmed vulnerabilities exist in reviewed scope, record an explicit `*(None)*` declaration. Non-canonical formatting (such as `**Finding 1:**` or unbracketed headings) is rejected as malformed content rather than silently passing as zero findings.
- **Conditional Severity Assignment**: Do not assign speculative CVSS scores or subjective severity labels (e.g., "Critical", "Urgent"). Severity ratings are strictly conditional: assign a rating only when supported by a concrete, code-grounded impact rationale AND evaluated against an explicitly stated rubric or standard (e.g., CVSS v3.1 vector string or OWASP Risk Rating Methodology) that the user or project has explicitly supplied or requested. If no such rubric is explicitly provided, severity MUST be marked UNRATED; no CVSS vector, named rating, or numeric score may be invented or inferred from examples in this skill. Examples of CVSS/OWASP in this instruction are for structural illustration only and do not authorize selecting a standard.
- **Severity Final Check**: Before finalizing any finding, verify: if an explicit rubric was not supplied by the user or project, the Severity field MUST read `UNRATED`. Any other value is a violation.
- **Fictional Placeholder Labeling**: All illustrative examples in templates or reports must be explicitly labeled as fictional placeholders so they cannot be mistaken for actual inspected repository evidence.
- **Impact Wording for Synthetic/Inert Fixtures**: When reviewing synthetic or inert fixtures (e.g., fixtures with a `MockDatabase` that does not execute queries), the Impact Rationale must describe the statically verified source-level missing control (e.g., "the repository query omits a tenant predicate"), not claim that runtime data retrieval or cross-tenant access actually occurred. Do not state or imply that the inert fixture demonstrates live data exposure; the confirmed finding is the missing control in the shown source code only.
- **Absolute Secret Redaction**: Never reproduce secrets, passwords, cryptographic keys, personal data, or session tokens found in code. Always redact using `<REDACTED>`.
- **Honest Scope Demarcation**: Explicitly document reviewed boundaries. Never claim or imply exhaustive security coverage across uninspected files or external cloud environments.

---

## Diff-Scoped Review Contract (Conditional)

Applies only when the review is scoped to a specific pull request or diff. Treat a supplied diff or changed-file list as a **scope/index**, not as proof of behavior: actual behavior is established by tracing the operations it touches in the current source, not from the diff alone.

- **Conditional Fields**: Every confirmed finding in a PR/diff-scoped review must carry `- **Classification**:` and `- **Diff Hunk Location**:`. For whole-file reviews, omit both fields entirely; they are never required outside diff scope.
- **Classification Labels**: Use exactly one leading label per finding:
  - `INTRODUCED BY DIFF` — the flaw was created by the change
  - `PRE-EXISTING` — a flaw existed before and still persists; not introduced by this diff
  - `UNCHANGED` — the diff causes no behavior change and no diff-attributable finding; if a vulnerability is unchanged and persists, label it `PRE-EXISTING`
  - `UNKNOWN` — insufficient evidence to classify
- **UNKNOWN and Lineage**: Use `UNKNOWN` whenever prior-state evidence is insufficient. Never infer lineage or prior behavior from current code alone; a before/after comparison requires the pre-change source or prior state to be actually supplied and inspected.
- **Coordinates Stay Distinct**: `Diff Hunk Location` reports where the change sits in the diff (diff artifact path plus a unified-diff hunk header such as `@@ -33,8 +33,4 @@` and/or physical diff-file line ranges). It is a separate field from `Source Coordinates`, which always describes current source coordinates. Never merge the two, and never substitute one for the other.
- **Provenance Only**: Classification is change provenance only. It does not establish semantic correctness, severity, exploitability, or whether a finding is valid; those conclusions come solely from the traced evidence chain and any explicitly stated severity rubric.

---

## Report Structure

Format review output into three distinct, non-overlapping sections. All template examples below are fictional placeholders:

```markdown
# Security Review Report: [Component or Service Name]

> [!NOTE]
> All coordinates, code identifiers, and traces in the template below are fictional placeholders for structure demonstration only. They do not represent real inspected repository evidence.

## 1. Confirmed Findings
(List only issues where the full trace from source to sink is confirmed within inspected code. Every confirmed finding must include precise repository-relative source coordinates under Source Coordinates and the full evidence chain. Severity is strictly conditional on both a grounded impact rationale and an explicitly stated rubric or standard; otherwise mark unrated. When no confirmed vulnerabilities exist in inspected scope, explicitly state *(None)*. In PR/diff-scoped reviews, every confirmed finding must additionally carry the conditional Classification and Diff Hunk Location fields defined above; omit both for whole-file reviews.)

### [FINDING-01] [Direct, factual title of the verified vulnerability]
- **Source Coordinates**:
  - Route / Ingress: `[path/to/router.ext:line]`
  - Flawed Logic: `[path/to/service.ext:line]`
  - Execution Sink: `[path/to/repository.ext:line]`
- **Diff Hunk Location**: `[path/to/change.patch]` lines 20-28 (hunk header `@@ -33,8 +33,4 @@` at line 20) — Fictional placeholder: diff coordinates only; never used as current-source evidence (diff-scoped reviews only; omit for whole-file reviews)
- **Classification**: `INTRODUCED BY DIFF` — Fictional placeholder: change provenance only; does not establish semantic correctness, severity, or whether this finding is valid. Choose exactly one allowed label from the diff-scoped list (`INTRODUCED BY DIFF`, `PRE-EXISTING`, `UNCHANGED`, `UNKNOWN`); diff-scoped reviews only, omit the field entirely for whole-file reviews
- **Traced Evidence Chain**:
  1. Entry: `[Describe input parameter ingestion with exact file:line coordinate — Fictional placeholder: Function handleRequest accepts parameter target_id at router.ext:42]`
  2. Context Check: `[Describe authentication/session context validation or gap with exact file:line coordinate — Fictional placeholder: Middleware populates session at auth.ext:18 but omits tenant validation]`
  3. Processing: `[Describe flawed logic or missing authorization check with exact file:line coordinate — Fictional placeholder: Service retrieves entity by ID at service.ext:88 without verifying tenant ownership]`
  4. Execution Sink: `[Describe reaching sensitive data or execution sink with exact file:line coordinate — Fictional placeholder: Data store query executed at repo.ext:105 without tenant filter]`
- **Affected Asset & Action**: [Specific data model and action — Fictional placeholder: Read access to record entities]
- **Impact Rationale**: [Concrete outcome grounded in verified code path — Fictional placeholder: Callers possessing valid credentials for Organization A can retrieve records belonging to Organization B by supplying target record IDs. For synthetic/inert fixtures, describe the statically verified missing control (e.g., "the repository query omits a tenant predicate"), not runtime data retrieval.]
- **Severity (Conditional)**: [Conditional — Assign severity ONLY when supported by a grounded impact rationale above AND evaluated against a stated rubric/standard (e.g., CVSS v3.1 vector or OWASP Risk Rating) that the user or project has explicitly supplied or requested. If no explicit rubric is provided, mark as UNRATED. No CVSS vector or named rating may be invented.]
- **Confidence**: High (Fully verified through contiguous local source code path)
- **Safe Remediation Idea**: [Grounded code change recommendation — Fictional placeholder: Append tenant scoping predicate to query sink at repo.ext:105]
- **Verification Limit**: [Specific boundary — Fictional placeholder: Does not evaluate upstream web application firewall rules or downstream database views]

---

## 2. Unverified Concerns (UNKNOWN / UNVERIFIED)
(Document ambiguous patterns, incomplete traces, or controls residing in uninspected modules.)

### [CONCERN-01] [Potential issue description]
- **Observed Anchor**: `[path/to/handler.ext:line]`
- **Observed Code Pattern**: [Describe observed code pattern — Fictional placeholder: Parameter ingested from request body without visible local authorization check]
- **Evidence Gap**: [Describe uninspected dependency or missing evidence — Fictional placeholder: Authorization appears delegated to RPC service whose implementation is not present in local source files]
- **Status**: `UNVERIFIED` (Requires inspection of external auth service contracts)
- **Next Review Step**: [Follow-up verification action — Fictional placeholder: Inspect implementation repository for external auth client or test API gateway route policies]

---

## 3. Out-of-Scope Areas
(Enumerate components, layers, and infrastructure not verified during this review.)

- **Uninspected Files**: List unreviewed directories, scripts, or legacy modules.
- **External Dependencies**: Third-party packages, SDKs, and container base images.
- **Runtime Environment**: Deployment infrastructure, reverse proxies, cloud IAM policies, and physical network topology.
- **Data Persistence Layer**: Remote database triggers, stored procedures, and cloud-managed row-level security policies.
```
