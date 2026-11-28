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
