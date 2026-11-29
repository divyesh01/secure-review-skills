# Reference Study: Structural Lessons for Agent Skills

## Purpose & Scope

This document analyzes high-level architectural patterns, file conventions, and modularity lessons observed across four prominent public agent skill repositories:
- [`anthropics/skills`](https://github.com/anthropics/skills)
- [`github/awesome-copilot`](https://github.com/github/awesome-copilot)
- [`cloudflare/security-audit-skill`](https://github.com/cloudflare/security-audit-skill)
- [`mattpocock/skills`](https://github.com/mattpocock/skills)

> [!NOTE]
> **Design Study Notice**:
> This document is an architectural and structural design study, **not a license audit or legal evaluation**. All analysis herein represents original structural synthesis. Secure Review Skills is an independent, MIT-licensed project; no content, prompt text, or code has been copied from these reference repositories, and no affiliation, endorsement, or sponsorship is implied.

---

## Architectural Context

The emerging agent skills ecosystem, guided by open formats such as the [Agent Skills Specification](https://agentskills.io/specification), allows developer tools and coding assistants to discover and execute specialized workflows on demand. To construct a reliable, friction-free security review pack for local APIs, we examined how existing projects solve key challenges around directory layout, taxonomy separation, evidence verification, and multi-host deployment.

---

## Reference Repository Analysis

### 1. `anthropics/skills` — Self-Contained Units & Installation Clarity
- **Repository**: [github.com/anthropics/skills](https://github.com/anthropics/skills)
- **Core Structural Pattern**: Standardized, self-contained `SKILL.md` entry points paired with explicit installation guidance.
- **Key Lessons Observed**:
  - Packaging each capability inside its own folder containing a dedicated `SKILL.md` ensures that coding assistants can index, inspect, and load skills in isolation without requiring complex global manifest registries.
  - Using standardized frontmatter metadata (specifically simple `name` and `description` headers) allows host agent runtimes to index available actions dynamically.
  - Direct, unambiguous instructions showing users where to copy folders for user-wide versus workspace-level configurations significantly lower adoption hurdles.
- **Application in Secure Review Skills**:
  - We organize our workflows as discrete subdirectories under `skills/` (`api-threat-model`, `authorization-review`, `security-test-planner`, `evidence-based-findings`), each containing an autonomous `SKILL.md`.
  - We validate standard frontmatter fields via a standard-library Python validator without relying on heavy external parsers.

---

### 2. `github/awesome-copilot` — Taxonomy & Resource Separation
- **Repository**: [github.com/github/awesome-copilot](https://github.com/github/awesome-copilot)
- **Core Structural Pattern**: Clean taxonomy separating procedural skills, system instructions, and specialized agents.
- **Key Lessons Observed**:
  - Agent repositories often degrade in usability when conversational personas, system prompts, specific task instructions, and multi-step skills are blended into a single unstructured directory.
  - Explicit taxonomic boundaries enable human developers and automated tooling to immediately recognize whether a file is a standalone procedural skill, a global configuration, or an evaluation artifact.
- **Application in Secure Review Skills**:
  - We enforce strict separation of concerns across our directory tree:
    - `skills/`: Strictly houses actionable, procedural review workflows conforming to the Agent Skills Specification.
    - `evals/`: Isolates static evaluation protocol, rubric criteria, and synthetic fixtures from production skills.
    - `scripts/` & `tests/`: Confines tooling and test suites to standard engineering directories.
    - `docs/`: Dedicated home for architectural, compatibility, and readiness documentation.

---

### 3. `cloudflare/security-audit-skill` — Phased Evidence & Structured Reporting
- **Repository**: [github.com/cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill)
- **Core Structural Pattern**: Multi-stage review workflows, explicit evidence grounding, and partitioned outputs.
- **Key Lessons Observed**:
  - Unstructured, single-pass security reviews by AI agents are prone to hallucinating severe vulnerabilities or missing foundational issues.
  - Reliable audits require phased execution: first mapping attack surfaces and boundaries, subsequently inspecting logic paths, and finally validating evidence.
  - Separating verifiable findings from uncertain observations through defined reporting partitions prevents assistants from asserting unproven claims.
- **Application in Secure Review Skills**:
  - We decompose API authorization review into a four-stage sequential pipeline:
    1. `api-threat-model`: Ingress inventory and boundary mapping.
    2. `authorization-review`: Deep tracing of request handling and data persistence queries.
    3. `security-test-planner`: Declarative test matrix design.
    4. `evidence-based-findings`: Partitioned reporting strictly segregating verified findings from uninspected areas.
  - **Intentional Local Boundary Difference**: While enterprise audit skills may invoke active scanners, cloud APIs, or dynamic tools, Secure Review Skills **intentionally remains static, local-source, and passive-only**. Our skills never execute target code, invoke cloud endpoints, or mutate source files.

---

### 4. `mattpocock/skills` — Granular Composability & Host-Specific Docs
- **Repository**: [github.com/mattpocock/skills](https://github.com/mattpocock/skills)
- **Core Structural Pattern**: Small, composable, single-purpose skills with explicit multi-host installation documentation.
- **Key Lessons Observed**:
  - Monolithic skills attempting to handle an entire domain in one massive prompt quickly overwhelm an agent's context window and degrade reasoning accuracy.
  - Breaking complex tasks into small, composable units allows users to run only the specific phase they need (e.g., threat modeling without test planning).
  - Providing explicit folder path mappings across multiple agent hosts (Codex, Claude Code, GitHub Copilot) ensures users understand how to install skills across different development environments.
- **Application in Secure Review Skills**:
  - Each of our four skills can be executed standalone or linked sequentially, giving users granular control over their review depth.
  - We provide explicit host mapping tables documenting project-level and user-level paths across supported agent environments.

---

## Synthesis & Comparison

The table below summarizes how structural insights from these repositories informed the design of Secure Review Skills:

| Design Dimension | Reference Repository Insight | Secure Review Skills Implementation |
| :--- | :--- | :--- |
| **Skill Encapsulation** | Self-contained `SKILL.md` with simple frontmatter (`anthropics/skills`) | Each workflow is an autonomous folder under `skills/` validated by automated CI checks. |
| **Taxonomy & Layout** | Distinct separation of skills, instructions, and tests (`github/awesome-copilot`) | Strict tree partitioning: `skills/` (workflows), `evals/` (benchmarks), `scripts/` (tooling), `docs/` (planning). |
| **Audit Methodology** | Phased review and structured verification outputs (`cloudflare/security-audit-skill`) | Four-stage pipeline; mandatory source line coordinates; partitioned findings separating verified issues from `UNKNOWN`. |
| **Composability & Install** | Granular, composable workflows with host-specific docs (`mattpocock/skills`) | Single-purpose modular skills; clear mapping tables for Codex, Claude Code, and Copilot. |
| **Execution Boundary** | Often leverages active execution or external tools | **Strictly static & passive**: zero code execution, zero network requests, zero source mutation. |

---

## Focused Comparison: Adjacent Projects (2026-11-29)

### Scope, method, and limitations

This section is a **documentation-focused comparison** appended on 2026-11-29. It compares Secure Review Skills with four adjacent public projects:

- [`cloudflare/security-audit-skill`](https://github.com/cloudflare/security-audit-skill)
- [`mukul975/Anthropic-Cybersecurity-Skills`](https://github.com/mukul975/Anthropic-Cybersecurity-Skills)
- [`prompt-security/clawsec`](https://github.com/prompt-security/clawsec)
- [`wshobson/agents`](https://github.com/wshobson/agents)

**Method and limitations (read before interpreting):**

- Comparison is based on **public documentation and selected files only** (READMEs and, for `cloudflare/security-audit-skill`, `skills/security-audit/SKILL.md`). **No competitor software was executed**, installed, or benchmarked.
- No star counts, download counts, or "top list" rankings are used. This is **not** a definitive or globally ranked list; it is a bounded inspection of four adjacent projects plus our own repository.
- README-reported counts and feature lists are time-sensitive and may drift; avoid hardcoding counts. Re-verify against current upstream documentation before quoting.
- License details are stated only where the bounded evidence supports them (e.g., `prompt-security/clawsec` is AGPL per its README). Other projects' licenses were not verified in this inspection and are not asserted here.
- Secure Review Skills' own status claims are limited to verified facts: public MIT pre-release, four passive skills, local static source review, offline structural evaluator, four synthetic fixtures plus human rubric, no published model benchmark, host paths documented but runtime compatibility NOT VERIFIED.

### Sources inspected (selected files)

| Project | Files inspected |
| --- | --- |
| `cloudflare/security-audit-skill` | `README.md`; `skills/security-audit/SKILL.md` |
| `mukul975/Anthropic-Cybersecurity-Skills` | `README.md` |
| `prompt-security/clawsec` | `README.md` |
| `wshobson/agents` | `README.md` |

### How each project differs from Secure Review Skills

#### `cloudflare/security-audit-skill` — broad phased security audit skill

- **Focus:** one broad phased security audit skill covering reconnaissance, hunting, and validation/reporting, rather than API authorization specifically.
- **Execution model:** source-first, but can use an OS sandbox for target-controlled code. Secure Review Skills is strictly passive: no target execution, tests, network traffic, or mutation.
- **Evaluation/testing:** repository contains a coverage ledger and finding validators/tests. Secure Review Skills has synthetic fixtures, a rubric, and an offline structural evaluator that checks report structure and source coordinates only (not semantic correctness).
- **Portability:** Agent Skills-style skill; documented host paths are not detailed in the inspected files.
- **Maturity:** published skill with validators/tests; no runtime-host verification claim is made here.

#### `mukul975/Anthropic-Cybersecurity-Skills` — broad cybersecurity skill catalog

- **Focus:** broad framework-mapped cybersecurity skill catalog across many domains. Its README describes an API Security domain covering GraphQL, REST, OWASP API Top 10, and WAF bypass. Secure Review Skills is narrower: four skills focused on API authorization review.
- **Execution model:** numerous playbooks direct users to active security tools. Secure Review Skills never dispatches network traffic or runs target code/tests.
- **Evaluation/testing:** not described in the inspected README; no claim made.
- **Portability:** skill catalog; multi-host details not specified in the inspected README.
- **Maturity:** community catalog; README-reported counts can drift, so counts are intentionally not hardcoded here.

#### `prompt-security/clawsec` — OpenClaw-family runtime protection suite

- **Focus:** OpenClaw-family security suite with hooks, integrity/drift checks, install safeguards, and a signed advisory feed. This is a distinct runtime protection product, not a passive source-review skill pack.
- **Execution model:** runtime protection and advisory-feed oriented, distinct from static local source review.
- **Evaluation/testing:** not described in the inspected README; no claim made.
- **Portability:** OpenClaw-family.
- **Maturity:** distinct runtime protection product; license is AGPL per its README.

#### `wshobson/agents` — general plugin/skill catalog

- **Focus:** general plugin/skill catalog with multi-harness adapters and evaluation tooling, not security-specific. Secure Review Skills is security/API-authorization specific.
- **Execution model:** general agent tooling rather than a passive security review methodology.
- **Evaluation/testing:** evaluation tooling is present; "Verified" is a paid layer separate from the core OSS.
- **Portability:** multi-harness adapters.
- **Maturity:** large catalog; README counts are time-sensitive.

### Comparison table

| Dimension | Secure Review Skills (ours) | `cloudflare/security-audit-skill` | `mukul975/Anthropic-Cybersecurity-Skills` | `prompt-security/clawsec` | `wshobson/agents` |
| --- | --- | --- | --- | --- | --- |
| **Focus** | Passive API authorization review (BOLA/IDOR/tenant scoping) via 4 skills | Broad phased security audit skill | Broad framework-mapped cybersecurity catalog; README includes API Security coverage such as GraphQL, REST, OWASP API Top 10, and WAF bypass | OpenClaw-family security suite (hooks, drift, advisories) | General plugin/skill catalog with eval tooling |
| **Execution model** | Static source inspection only; no target execution, tests, network, or mutation | Source-first; can use OS sandbox for target-controlled code | Many playbooks direct users to active security tools | Runtime protection product | General agent tooling |
| **Evaluation/testing** | Synthetic fixtures + rubric + offline structural evaluator; no published scores | Coverage ledger + finding validators/tests | Not described in inspected README | Not described in inspected README | Eval tooling present; paid "Verified" layer separate from core OSS |
| **Portability** | Documented paths for Codex/Claude/Copilot; runtime NOT VERIFIED | Agent Skills style; host paths not detailed in inspected files | Catalog; multi-host details not specified in inspected README | OpenClaw-family | Multi-harness adapters |
| **Maturity** | Public pre-release (v0.1.0 pending); MIT; single contributor | Published skill with validators/tests | Community catalog; counts drift | Runtime protection product; AGPL | Large catalog; time-sensitive counts |

### What is genuinely distinctive about Secure Review Skills

- **Passive-only boundary:** no target code execution, no test execution, no network traffic, no source mutation. This is an intentional scope choice, not a missing feature.
- **API authorization specificity:** four composable skills focused on API authorization (ingress inventory -> pathway tracing -> non-executed test planning -> partitioned reporting), rather than a general security audit or catalog.
- **Epistemic discipline:** every confirmed finding requires exact file:line evidence; uninspected tiers must be marked `UNKNOWN`/`UNVERIFIED`; safe, well-scoped paths are acknowledged rather than manufactured into findings.
- **Partitioned reporting:** confirmed findings are separated from unverified concerns and out-of-scope areas.
- **Offline structural evaluator:** `scripts/evaluate_review.py` checks report structure and cited source coordinates only; it does not determine semantic vulnerability correctness, and no benchmark results are published.
- **Explicit non-guarantees:** documented as not SAST, no vulnerability guarantee, and no external privacy guarantee (see `docs/PROJECT_BRIEF.md`).

### Honest gaps and practical next steps

- **Human-scored evaluation results are missing (Step 6 PARTIAL):** run paired baseline-vs-skill-assisted trials on all four fixtures in at least one verified host, score with `evals/rubric.md`, and record host/model/prompt/condition/evidence before any accuracy/coverage claim.
- **Runtime host verification is pending (Step 8 PENDING):** smoke tests in at least two agent hosts remain NOT VERIFIED for Codex, Claude Code, and Copilot.
- **Single contributor and no external feedback yet (Step 9 PENDING):** community feedback collection has not started.
- **No published model benchmark or accuracy/coverage results:** do not claim outperformance or measured accuracy until trials are run and scored.
- **Counts/features may change:** re-verify competitor documentation before quoting any counts or features; do not hardcode drift-prone numbers.

### Documentation structure observations (separate from the project comparison)

An earlier 50-README benchmark (a high-star sample from eight GitHub searches, not a globally ranked top 50; 25 long READMEs were read by opening/headings rather than exhaustively) observed that strong documentation tends to lead with a clear promise, quick start, catalog, proof links, explicit limits, and a contribution path. These observations informed Secure Review Skills' README structure. They are **not** a ranking of the projects above and are not treated as a definitive top list.
