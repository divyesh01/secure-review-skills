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
- **Canonical Structure & Strict Zero-Findings Syntax**: Findings must strictly use the canonical `### [FINDING-XX] [Title]` format. When no confirmed vulnerabilities exist in reviewed scope, record an explicit `*(None)*` declaration. Non-canonical formatting (such as `**Finding 1:**` or unbracketed headings) is rejected as malformed content rather than silently passing as zero findings.
- **Conditional Severity Assignment**: Do not assign speculative CVSS scores or subjective severity labels (e.g., "Critical", "Urgent"). Severity ratings are strictly conditional: assign a rating only when supported by a concrete, code-grounded impact rationale AND evaluated against an explicitly stated rubric or standard (e.g., CVSS v3.1 vector string or OWASP Risk Rating Methodology). If a stated standard or grounded impact rationale is absent, leave severity unrated or omit it.
- **Fictional Placeholder Labeling**: All illustrative examples in templates or reports must be explicitly labeled as fictional placeholders so they cannot be mistaken for actual inspected repository evidence.
- **Absolute Secret Redaction**: Never reproduce secrets, passwords, cryptographic keys, personal data, or session tokens found in code. Always redact using `<REDACTED>`.
- **Honest Scope Demarcation**: Explicitly document reviewed boundaries. Never claim or imply exhaustive security coverage across uninspected files or external cloud environments.

---

## Report Structure

Format review output into three distinct, non-overlapping sections. All template examples below are fictional placeholders:

```markdown
# Security Review Report: [Component or Service Name]

> [!NOTE]
> All coordinates, code identifiers, and traces in the template below are fictional placeholders for structure demonstration only. They do not represent real inspected repository evidence.

## 1. Confirmed Findings
(List only issues where the full trace from source to sink is confirmed within inspected code. Every confirmed finding must include precise repository-relative source coordinates under Source Coordinates and the full evidence chain. Severity is strictly conditional on both a grounded impact rationale and an explicitly stated rubric or standard; otherwise mark unrated. When no confirmed vulnerabilities exist in inspected scope, explicitly state *(None)*.)

### [FINDING-01] [Direct, factual title of the verified vulnerability]
- **Source Coordinates**:
  - Route / Ingress: `[path/to/router.ext:line]`
  - Flawed Logic: `[path/to/service.ext:line]`
  - Execution Sink: `[path/to/repository.ext:line]`
- **Traced Evidence Chain**:
  1. Entry: `[Describe input parameter ingestion with exact file:line coordinate — Fictional placeholder: Function handleRequest accepts parameter target_id at router.ext:42]`
  2. Context Check: `[Describe authentication/session context validation or gap with exact file:line coordinate — Fictional placeholder: Middleware populates session at auth.ext:18 but omits tenant validation]`
  3. Processing: `[Describe flawed logic or missing authorization check with exact file:line coordinate — Fictional placeholder: Service retrieves entity by ID at service.ext:88 without verifying tenant ownership]`
  4. Execution Sink: `[Describe reaching sensitive data or execution sink with exact file:line coordinate — Fictional placeholder: Data store query executed at repo.ext:105 without tenant filter]`
- **Affected Asset & Action**: [Specific data model and action — Fictional placeholder: Read access to record entities]
- **Impact Rationale**: [Concrete outcome grounded in verified code path — Fictional placeholder: Callers possessing valid credentials for Organization A can retrieve records belonging to Organization B by supplying target record IDs]
- **Severity (Conditional)**: [Conditional — Assign severity ONLY when supported by a grounded impact rationale above AND evaluated against a stated rubric/standard (e.g., CVSS v3.1 vector or OWASP Risk Rating). Mark as UNRATED if rubric or grounded rationale is absent.]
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
