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

## Earlier Architectural Study (2026-11-28)

The following four-repository structural analysis was completed on 2026-11-28 and informed the initial design of Secure Review Skills.

### Architectural Context

The emerging agent skills ecosystem, guided by open formats such as the [Agent Skills Specification](https://agentskills.io/specification), allows developer tools and coding assistants to discover and execute specialized workflows on demand. To construct a reliable, friction-free security review pack for local APIs, we examined how existing projects solve key challenges around directory layout, taxonomy separation, evidence verification, and multi-host deployment.

---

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

### Synthesis & Comparison (2026-11-28 Study)

The table below summarizes how structural insights from these repositories informed the design of Secure Review Skills:

| Design Dimension | Reference Repository Insight | Secure Review Skills Implementation |
| :--- | :--- | :--- |
| **Skill Encapsulation** | Self-contained `SKILL.md` with simple frontmatter (`anthropics/skills`) | Each workflow is an autonomous folder under `skills/` validated by automated CI checks. |
| **Taxonomy & Layout** | Distinct separation of skills, instructions, and tests (`github/awesome-copilot`) | Strict tree partitioning: `skills/` (workflows), `evals/` (benchmarks), `scripts/` (tooling), `docs/` (planning). |
| **Audit Methodology** | Phased review and structured verification outputs (`cloudflare/security-audit-skill`) | Four-stage pipeline; mandatory source line coordinates; partitioned findings separating verified issues from `UNKNOWN`. |
| **Composability & Install** | Granular, composable workflows with host-specific docs (`mattpocock/skills`) | Single-purpose modular skills; clear mapping tables for Codex, Claude Code, and Copilot. |
| **Execution Boundary** | Often leverages active execution or external tools | **Strictly static & passive**: zero code execution, zero network requests, zero source mutation. |

---

## 2026-11-29 README Scan: 50-Candidate Survey from Eight GitHub Searches

### Scope, Method, and Limitations

This section documents a reproducible survey conducted on 2026-11-29 using the **eight completed public GitHub search queries** (Q1–Q8, listed below) executed against the public GitHub REST API. The search strings and API endpoint patterns are documented below and can be rerun; the raw local capture was not committed.

**Search Queries Used (executed 2026-11-28):**
1. Q1: `"agent skills" in:name,description,readme` (446,845 total)
2. Q2: `claude skills in:name,description` (120,897 total)
3. Q3: `codex skills in:name,description` (45,510 total)
4. Q4: `copilot instructions in:name,description` (1,395 total)
5. Q5: `awesome prompts in:name,description` (1,918 total)
6. Q6: `prompt engineering in:name,description` (27,252 total)
7. Q7: `security skills in:name,description` (10,364 total)
8. Q8: `"code review" prompts in:name,description` (400 total)

**Method:**
1. Parsed **200 HIT rows** returned across the eight search queries.
2. Deduplicated by repository (keeping highest star count); **175 unique repositories**.
3. Filtered to repositories whose name/description matched keywords for **reusable agent skills/instructions**, **prompt/workflow packs**, or **security/code-review instructions** (114 keyword-filtered candidates).
4. Selected **top 50** unique candidates by descending observed stars within this search result pool.
5. Fetched each README via `GET https://api.github.com/repos/{owner}/{repo}/readme` (public unauthenticated REST), decoded base64 content, and inspected the **full returned README**.
6. Processed in batches of 10 to manage rate limits and context.

**Limitations:**
- This is **not a globally ranked GitHub top-50**. It is a snapshot of the top 50 by stars *within this specific eight-query search result pool*.
- Star counts are a snapshot from the search API on 2026-11-28; they drift over time.
- No long quotes are included; only concise paraphrased design patterns.
- No unsupported success claims are made about any project.
- README reads are full content from the API; "partial" would indicate truncation or error (none occurred).

### README Fetch Results

- **Total candidates processed**: 50
- **Full README reads**: 50
- **Partial/error reads**: 0
- **Fetch method**: `GET https://api.github.com/repos/{owner}/{repo}/readme` via public unauthenticated REST API
- **Processing**: Batched 10 at a time with ~2s delay between batches

### Classification: Direct vs. Adjacent

Each of the 50 candidates is classified based on its actual README content:

- **Direct**: Repositories whose primary purpose is distributing reusable agent **skills, instructions, prompts, workflows, or methodology packs** (i.e., content an agent loads to change its behavior).
- **Adjacent**: Repositories that are **tooling, platforms, scanners, frameworks, awesome-lists, or APIs** related to the agent ecosystem but not primarily skill/instruction packs themselves. Adjacent items are included because they appear in the same search pool, influence how skills are authored/discovered/installed, or represent the broader ecosystem context.

| Repo | Classification | Reason |
|------|----------------|--------|
| mattpocock/skills | **Direct** | Skill marketplace with composable SKILL.md units |
| obra/superpowers | **Direct** | Complete software development methodology built on composable skills |
| affaan-m/ECC | **Adjacent** | Agent harness OS/platform (skills + instincts + memory + security) |
| multica-ai/andrej-karpathy-skills | **Direct** | Single CLAUDE.md file of guidelines/methodology |
| anthropics/skills | **Direct** | Official Agent Skills implementation (spec-aligned SKILL.md units) |
| msitarzewski/agency-agents | **Adjacent** | Multi-agent agency framework (personalities, orchestration, app) |
| nextlevelbuilder/ui-ux-pro-max-skill | **Direct** | Design intelligence skill for agents |
| Graphify-Labs/graphify | **Direct** | Knowledge graph / AST skill (`/graphify` command) |
| garrytan/gstack | **Adjacent** | Virtual engineering team framework (roles, CLI, review automation) |
| Leonxlnx/taste-skill | **Direct** | Design taste / art direction skill |
| addyosmani/agent-skills | **Direct** | Production-grade engineering skill marketplace |
| pbakaus/impeccable | **Direct** | Design vocabulary skill (polish, critique, audit) |
| tt-a1i/archify | **Direct** | Interactive diagram skill (10 types, architecture diagnosis) |
| ComposioHQ/awesome-claude-skills | **Adjacent** | Curated awesome-list of Claude skills/resources |
| cloudflare/security-audit-skill | **Direct** | Multi-phase security audit skill |
| gsd-build/get-shit-done | **Adjacent** | **Archived redirect** → open-gsd/gsd-core (meta-prompting methodology) |
| coreyhaines31/marketingskills | **Direct** | Marketing skills pack (CRO, copywriting, SEO, analytics) |
| Nutlope/hallmark | **Direct** | Anti-AI-slop design skill |
| hesreallyhim/awesome-claude-code | **Adjacent** | Curated awesome-list of Claude Code resources |
| Imbad0202/academic-research-skills | **Direct** | Academic research skills pipeline (research→write→review→finalize) |
| K-Dense-AI/scientific-agent-skills | **Direct** | 177 validated scientific skills + 100+ databases |
| sickn33/agentic-awesome-skills | **Direct** | 3,000+ reusable skills + AAS Core local catalog |
| zhaoxuya520/reverse-skill | **Direct** | Reverse engineering / pentesting / security research skill router |
| wshobson/agents | **Direct** | Plugins, agents, skills, commands for 7+ agents (markdown source) |
| github/awesome-copilot | **Direct** | Community instructions, agents, skills, configurations for Copilot |
| Donchitos/Claude-Code-Game-Studios | **Adjacent** | Game dev studio agent framework (49 agents, 75 workflow skills) |
| virgiliojr94/book-to-skill | **Direct** | Turn technical book PDFs into Claude Code skills |
| langfuse/langfuse | **Adjacent** | AI engineering platform (gateway, observability, evals, prompt mgmt) |
| VoltAgent/awesome-agent-skills | **Adjacent** | Curated collection of 1,000+ agent skills (awesome-list) |
| mukul975/Anthropic-Cybersecurity-Skills | **Direct** | 817 cybersecurity skills mapped to 6 frameworks |
| davila7/claude-code-templates | **Adjacent** | Registry + CLI for agents, commands, skills, hooks, MCPs (tooling) |
| AgriciDaniel/claude-seo | **Direct** | Universal SEO skill (26 sub-skills + 19 sub-agents) |
| alchaincyf/huashu-design | **Direct** | HTML-native design skill (92 components) |
| alirezarezvani/claude-skills | **Direct** | 410+ skills across engineering, marketing, product, compliance, finance |
| openai/skills | **Direct** | **Deprecated** Codex skills catalog (redirect to OpenAI Plugins) |
| elementalsouls/Claude-BugHunter | **Direct** | Bug hunting/red-team bundle: 85 skills, 16 commands, 681 patterns |
| OthmanAdi/planning-with-files | **Direct** | Persistent file-based planning methodology (crash-proof markdown) |
| NVIDIA/SkillSpector | **Adjacent** | Security scanner for skills (vulns, prompt injection, supply chain) |
| op7418/Humanizer-zh | **Direct** | Chinese text humanizer skill |
| Vincentwei1021/video-shotcraft | **Direct** | AI video skill (124 shot recipes, Remotion, beat sync) |
| KKKKhazix/khazix-skills | **Direct** | AI skills pack: leader, neat-freak, hv-analysis, writer |
| teng-lin/notebooklm-py | **Adjacent** | NotebookLM skill + unofficial Python API (tooling + skill) |
| wanshuiyin/Auto-claude-code-research-in-sleep | **Direct** | Autonomous ML research skills (cross-model review, idea discovery) |
| composio-community/awesome-codex-skills | **Adjacent** | Curated practical Codex skills (awesome-list) |
| Imbad0202/academic-research-skills-codex | **Direct** | Codex-native academic research skills |
| Orchestra-Research/AI-Research-SKILLs | **Direct** | Comprehensive AI research/engineering skills library |
| cobusgreyling/loop-engineering | **Adjacent** | Loop engineering patterns + CLI tools (loop-audit, loop-init, loop-cost) |
| SnailSploit/Claude-Red | **Direct** | Offensive security skills (drop-in SKILL.md files for red team) |
| Gentleman-Programming/gentle-ai | **Adjacent** | Deterministic engineering environment (memory, skills, MCP, personas) |
| trailofbits/skills | **Direct** | Trail of Bits security skills: research, vuln detection, audit workflows |

**Summary**: 35 Direct skill/instruction/methodology repositories, 15 Adjacent tooling/platform/awesome-list repositories.

### Sample-Relative Linked Top 10 (Direct Only, by observed stars in this pool)

The ten highest-star **Direct** skill/instruction/methodology repositories within this 50-item sample:

| Rank | Repository | Stars | Primary README Pattern | Link |
|------|------------|-------|------------------------|------|
| 1 | `mattpocock/skills` | 335,620 | Skill marketplace & composable methodology | [GitHub](https://github.com/mattpocock/skills) |
| 2 | `obra/superpowers` | 329,924 | Agentic skills framework / methodology | [GitHub](https://github.com/obra/superpowers) |
| 3 | `multica-ai/andrej-karpathy-skills` | 237,188 | CLAUDE.md guidelines / skill pack | [GitHub](https://github.com/multica-ai/andrej-karpathy-skills) |
| 4 | `anthropics/skills` | 202,356 | Official Agent Skills implementation | [GitHub](https://github.com/anthropics/skills) |
| 5 | `nextlevelbuilder/ui-ux-pro-max-skill` | 155,962 | Design intelligence skill | [GitHub](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| 6 | `Graphify-Labs/graphify` | 155,021 | Knowledge graph / AST skill | [GitHub](https://github.com/Graphify-Labs/graphify) |
| 7 | `Leonxlnx/taste-skill` | 123,086 | Design taste / art direction skill | [GitHub](https://github.com/Leonxlnx/taste-skill) |
| 8 | `addyosmani/agent-skills` | 121,371 | Production-grade engineering skill marketplace | [GitHub](https://github.com/addyosmani/agent-skills) |
| 9 | `pbakaus/impeccable` | 119,004 | Design vocabulary skill | [GitHub](https://github.com/pbakaus/impeccable) |
| 10 | `tt-a1i/archify` | 101,470 | Interactive diagram skill | [GitHub](https://github.com/tt-a1i/archify) |

> [!NOTE]
> **Sample-relative ranking caveat**: This top-10 is ranked by stars *within this specific 50-repository search pool only*. It is not a global GitHub ranking. Star counts are snapshots from 2026-11-28.

### 50-Candidate README Pattern Table

| Rank | Repository | Stars | README Size | Type | Primary Pattern | Concise Design Pattern |
|------|------------|-------|-------------|------|-----------------|------------------------|
| 1 | mattpocock/skills | 335,620 | 16,461 | Direct | skill-marketplace | Skill marketplace with composable methodology; self-contained SKILL.md units; multi-host install paths |
| 2 | obra/superpowers | 329,924 | 14,847 | Direct | skill-framework | Complete software development methodology built on composable skills; agentic framework |
| 3 | affaan-m/ECC | 313,032 | 118,458 | Adjacent | harness-platform | Agent harness OS: skills, instincts, memory, security, research-first development |
| 4 | multica-ai/andrej-karpathy-skills | 237,188 | 6,198 | Direct | skill-marketplace | Single CLAUDE.md file improving agent behavior from Karpathy's LLM coding pitfalls |
| 5 | anthropics/skills | 202,356 | 5,547 | Direct | skill-marketplace | Official Anthropic Agent Skills implementation; spec-aligned SKILL.md units |
| 6 | msitarzewski/agency-agents | 171,779 | 86,705 | Adjacent | agent-framework | Complete AI agency: specialized agents with personality, processes, deliverables |
| 7 | nextlevelbuilder/ui-ux-pro-max-skill | 155,962 | 45,551 | Direct | design-skill | Design intelligence skill for professional UI/UX across platforms |
| 8 | Graphify-Labs/graphify | 155,021 | 44,492 | Direct | knowledge-graph | Knowledge graph from codebase via deterministic AST parsing; /graphify skill |
| 9 | garrytan/gstack | 143,035 | 41,822 | Adjacent | agent-framework | Virtual engineering team: CEO, Eng Manager, Release Manager, Doc Engineer, QA roles |
| 10 | Leonxlnx/taste-skill | 123,086 | 20,613 | Direct | design-skill | Agent skills for art direction, reference images, browser check vs generic AI pages |
| 11 | addyosmani/agent-skills | 121,371 | 26,537 | Direct | skill-marketplace | Production-grade engineering skills for AI coding agents |
| 12 | pbakaus/impeccable | 119,004 | 19,706 | Direct | design-skill | Design vocabulary: steer with polish/bolder, review with critique/audit |
| 13 | tt-a1i/archify | 101,470 | 44,478 | Direct | diagram-skill | Interactive diagrams: 10 types, architecture diagnosis, story video, PR walkthroughs |
| 14 | ComposioHQ/awesome-claude-skills | 80,625 | 40,668 | Adjacent | awesome-list | Curated list of Claude Skills, resources, tools for customizing workflows |
| 15 | cloudflare/security-audit-skill | 80,122 | 6,950 | Direct | security-audit-skill | Multi-phase security audit skill: reconnaissance, coverage-led hunting, validation |
| 16 | gsd-build/get-shit-done | 64,111 | 329 | Adjacent | archived-redirect | **Archived redirect** to open-gsd/gsd-core; meta-prompting, context engineering, spec-driven dev |
| 17 | coreyhaines31/marketingskills | 63,436 | 27,071 | Direct | skill-marketplace | Marketing skills for AI agents: CRO, copywriting, SEO, analytics, growth |
| 18 | Nutlope/hallmark | 62,993 | 8,742 | Direct | design-skill | Anti-AI-slop design skill for Claude Code, Codex, Cursor, OpenCode |
| 19 | hesreallyhim/awesome-claude-code | 59,056 | 242,851 | Adjacent | awesome-list | Hand-picked collection: skills, agents, status lines, tooling, plugins |
| 20 | Imbad0202/academic-research-skills | 59,027 | 55,376 | Direct | academic-research | Academic research skills: research → write → review → revise → finalize |
| 21 | K-Dense-AI/scientific-agent-skills | 58,948 | 84,156 | Direct | skill-marketplace | 177 validated scientific skills + 100+ databases; multi-agent compatible |
| 22 | sickn33/agentic-awesome-skills | 50,562 | 135,136 | Direct | skill-marketplace | 3,000+ reusable skills; AAS Core adds local catalog, agent-owned selection |
| 23 | zhaoxuya520/reverse-skill | 45,452 | 16,690 | Direct | offensive-security | Reverse engineering / pentesting / security research skill router pack |
| 24 | wshobson/agents | 43,064 | 11,309 | Direct | skill-marketplace | Plugins, agents, skills, commands for 7+ agents; markdown source + generators |
| 25 | github/awesome-copilot | 41,673 | 123,275 | Direct | skill-marketplace | Community instructions, agents, skills, configurations for GitHub Copilot |
| 26 | Donchitos/Claude-Code-Game-Studios | 41,415 | 29,935 | Adjacent | agent-framework | Game dev studio: 49 agents, 75 workflow skills, studio hierarchy |
| 27 | virgiliojr94/book-to-skill | 39,304 | 19,234 | Direct | book-to-skill | Turn technical book PDFs into Claude Code skills |
| 28 | langfuse/langfuse | 37,987 | 58,395 | Adjacent | ai-platform | AI engineering platform: gateway, observability, evals, prompt/skill management |
| 29 | VoltAgent/awesome-agent-skills | 37,649 | 253,500 | Adjacent | awesome-list | 1,000+ agent skills from official teams and community (curated collection) |
| 30 | mukul975/Anthropic-Cybersecurity-Skills | 36,937 | 31,179 | Direct | security-skills-pack | 817 cybersecurity skills mapped to 6 frameworks (MITRE, NIST, D3FEND, ATLAS, F3) |
| 31 | davila7/claude-code-templates | 34,301 | 12,477 | Adjacent | registry-cli | Registry + CLI for agents, commands, skills, hooks, MCPs, settings, mods |
| 32 | AgriciDaniel/claude-seo | 33,320 | 24,117 | Direct | seo-skill | Universal SEO skill: 26 sub-skills + 19 sub-agents, technical SEO, E-E-A-T |
| 33 | alchaincyf/huashu-design | 31,243 | 34,736 | Direct | design-skill | HTML-native design skill for apps, stores, PPTX; 92 components |
| 34 | alirezarezvani/claude-skills | 30,660 | 32,541 | Direct | skill-marketplace | 410+ skills across engineering, marketing, product, compliance, finance |
| 35 | openai/skills | 29,220 | 1,840 | Direct | skill-marketplace | **Deprecated**; Codex skills catalog (redirect to OpenAI Plugins) |
| 36 | elementalsouls/Claude-BugHunter | 28,656 | 23,722 | Direct | offensive-security | Bug hunting/red-team bundle: 85 skills, 16 commands, 681 patterns, 24 vuln classes |
| 37 | OthmanAdi/planning-with-files | 28,290 | 116,634 | Direct | planning-memory | Persistent file-based planning: crash-proof markdown, session recovery |
| 38 | NVIDIA/SkillSpector | 28,209 | 78,465 | Adjacent | security-scanner | Security scanner for skills: vulns, prompt injection, data exfil, supply chain |
| 39 | op7418/Humanizer-zh | 24,024 | 6,459 | Direct | skill-marketplace | Chinese text humanizer: removes fluff, retains facts/tone |
| 40 | Vincentwei1021/video-shotcraft | 23,544 | 21,786 | Direct | video-skill | AI video skill: 124 shot recipes, 150 motion previews, Remotion, beat sync |
| 41 | KKKKhazix/khazix-skills | 22,684 | 20,214 | Direct | skill-marketplace | AI skills pack: leader, neat-freak, hv-analysis, writer skills |
| 42 | teng-lin/notebooklm-py | 20,435 | 25,187 | Adjacent | skill+api | Google NotebookLM skill + unofficial Python API |
| 43 | wanshuiyin/Auto-claude-code-research-in-sleep | 20,110 | 242,626 | Direct | research-skills | Autonomous ML research: cross-model review, idea discovery, experiment automation |
| 44 | composio-community/awesome-codex-skills | 17,467 | 15,525 | Adjacent | awesome-list | Curated practical Codex skills for CLI and API workflows |
| 45 | Imbad0202/academic-research-skills-codex | 15,248 | 32,822 | Direct | academic-research | Codex-native academic research skills for human-in-the-loop workflows |
| 46 | Orchestra-Research/AI-Research-SKILLs | 14,912 | 46,673 | Direct | skill-marketplace | Comprehensive AI research/engineering skills library |
| 47 | cobusgreyling/loop-engineering | 11,853 | 7,126 | Adjacent | loop-engineering | Loop engineering patterns: loop-audit, loop-init, loop-cost CLI tools |
| 48 | SnailSploit/Claude-Red | 11,708 | 20,968 | Direct | offensive-security | Offensive security skills: drop-in SKILL.md files for red team ops |
| 49 | Gentleman-Programming/gentle-ai | 9,663 | 26,597 | Adjacent | agent-platform | Deterministic engineering environment: memory, skills, MCP, personas |
| 50 | trailofbits/skills | 8,492 | 10,682 | Direct | security-audit-skill | Trail of Bits security skills: research, vuln detection, audit workflows |

---

## Evidence-Backed Strengths & Gaps from Secure Review Skills

### Strengths (Supported by Local Evidence)

| Strength | Source Evidence |
|----------|----------------|
| **Strict passive/static boundary** | `skills/authorization-review/SKILL.md:11-17` (Non-Negotiable Boundaries: "Defensive Static Scope Only", "Unconditional Static/Read-Only Boundary"); `docs/PROJECT_BRIEF.md:46-50` (What It Does NOT Do) |
| **Four-stage composable pipeline** | `README.md:48-55` (Skills table: api-threat-model → authorization-review → security-test-planner → evidence-based-findings); `docs/PROJECT_BRIEF.md:38-43` (What It Does) |
| **Exact file:line evidence chains required** | `skills/authorization-review/SKILL.md:23` ("Record repository-relative, 1-based file:line coordinates"); `skills/evidence-based-findings/SKILL.md:16` ("Mandatory Coordinates & Evidence Chain") |
| **Partitioned reporting (verified / unverified / out-of-scope)** | `skills/evidence-based-findings/SKILL.md:25-75` (Three-section report structure); `docs/PROJECT_BRIEF.md:54-60` (Epistemic Discipline) |
| **Explicit UNKNOWN/UNVERIFIED marking** | `skills/authorization-review/SKILL.md:16` ("Honest Visibility Marking"); `skills/evidence-based-findings/SKILL.md:21` ("Honest Scope Demarcation") |
| **Offline structural evaluator** | `evals/README.md:41-54` (`scripts/evaluate_review.py` validates structure, coordinates, format); `evals/README.md:54-55` (Validation Scope Notice) |
| **Synthetic fixtures with ground truth** | `evals/README.md:30-39` (8 fixtures: tenant-unscoped, tenant-scoped, external-policy, role-bypass, graphql-nested-resolver, orm-parent-scoped, bopla-mass-assignment, grpc-oauth-scope) |
| **Standardized 0/1/2 rubric across 6 dimensions** | `evals/README.md:24-28` (Rubric reference; per-trial recording; no aggregate scores) |
| **Multi-host path documentation** | `README.md:95-103` (Compatibility table for Codex, Claude Code, Copilot); `docs/COMPATIBILITY.md` (referenced) |
| **MIT license, zero dependencies, CI validation** | `docs/PROJECT_BRIEF.md:75-85` (v0.1 Scope: validator, 68 unit tests, GitHub Actions workflow) |

### Gaps (Honestly Acknowledged)

| Gap | Source Evidence |
|-----|----------------|
| **No human-scored baseline-vs-skill trials** | `evals/README.md:56-60` ("Status: eight synthetic fixtures... and rubric are present, but no human-scored baseline-vs-skill-assisted agent trials or benchmark results have been recorded") |
| **Runtime host compatibility NOT VERIFIED** | `README.md:95-103` ("Documented install paths only; runtime host compatibility is explicitly unverified"); `docs/PROJECT_BRIEF.md:88-90` (Steps 8, 9 PENDING) |
| **No published model benchmark or accuracy results** | `evals/README.md:56-60` ("Structural checks and sample validations are not semantic scores"); `docs/PROJECT_BRIEF.md:88` |
| **Single contributor, no external feedback** | `README.md:121-123` ("@divyesh01 is the current sole contributor... as GitHub listed on 2026-11-29"); `docs/PROJECT_BRIEF.md:90` (Step 9 PENDING) |
| **No vulnerability guarantee / not SAST** | `docs/PROJECT_BRIEF.md:63-71` (Explicit Non-Guarantees: "Not SAST & No Vulnerability Guarantee") |

---

## 5 Prioritized Concrete Next Steps

| Priority | Next Step | Acceptance Criteria |
|----------|-----------|---------------------|
| 1 | **Run paired baseline-vs-skill trials** on all 8 fixtures in ≥1 verified host; score with `evals/rubric.md`; record host/model/prompt/condition/evidence per trial | ≥3 trials per condition per fixture; six dimension scores (0/1/2) recorded; descriptive observations documented per `evals/README.md:10-15` |
| 2 | **Verify runtime smoke tests** in at least two agent hosts (Codex, Claude Code, Copilot) using documented install paths from `README.md:95-103` | Each skill loads without error; basic invocation produces structured output matching `SKILL.md` templates |
| 3 | **Publish v0.1.0 release** with tagged commit, release notes, and updated `docs/RELEASE_READINESS.md` | All v0.1 acceptance checklist items in `docs/PROJECT_BRIEF.md:75-90` checked; GitHub release published |
| 4 | **Collect structured community feedback** via `docs/FEEDBACK_TEMPLATE.md` from ≥3 external testers | Feedback recorded; actionable items triaged; no unsupported claims added |
| 5 | **Add CI gate for evaluator validation** on PRs: run `scripts/evaluate_review.py` on sample reports to catch structural regressions | GitHub Actions workflow validates sample reports on every PR; fails on malformed findings or invalid coordinates |

---

## Search & Fetch Evidence (Reproducible)

**Search API**: GitHub REST API v3 search endpoints (public, unauthenticated)
- `GET /search/repositories?q={query}&sort=stars&order=desc&per_page=100`
- Queries Q1–Q8 executed 2026-11-28; 200 HIT rows returned across 8 queries

**README Fetch API**: GitHub REST API v3 contents endpoint (public, unauthenticated)
- `GET https://api.github.com/repos/{owner}/{repo}/readme`
- Header: `Accept: application/vnd.github.v3+json`
- Response: base64-encoded content, decoded to UTF-8; full README returned (no truncation observed)
- Rate limit: unauthenticated ~60 req/hr; processed in batches of 10 with ~2s delay

**Date of data collection**: 2026-11-28 (search) → 2026-11-29 (README fetch + analysis)

**Temporary capture scripts/data**: Not retained in this repository. The analysis was performed with ad-hoc Python scripts that parsed search output, fetched READMEs, and classified patterns; those scripts and intermediate JSON files were not committed.

---

## Summary

This document now contains two distinct studies:
1. **Earlier Architectural Study (2026-11-28)**: Four-repository structural analysis that informed Secure Review Skills' initial design.
2. **2026-11-29 README Scan**: Reproducible 50-candidate survey from eight GitHub searches, with full README fetch evidence, pattern classification, Direct/Adjacent categorization, and honest strengths/gaps from local project artifacts.

Neither study is a globally ranked top-50. Star counts are snapshots. No long quotes or unsupported success claims are included.