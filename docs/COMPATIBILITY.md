# Host Compatibility & Runtime Status

## Overview & Verification Policy

This document records the documented filesystem installation paths, vendor specifications, and current empirical runtime verification status for Secure Review Skills across major AI coding assistant environments.

> [!IMPORTANT]
> **No Unverified Support Claims**:
> As of **2026-11-28**, while all skill metadata and directory structures pass our offline format validator, **runtime compatibility across all assistant hosts remains `NOT VERIFIED`**. We make no claims of verified execution, prompt alignment, or host feature support beyond the vendor-documented file paths listed below.

---

## Host Specification & Status Table

The following table details documented skill folder paths and current empirical runtime status across supported host platforms:

| Host Environment | Project-Level Scope | User-Wide Scope | Official Documentation | Runtime Status |
| :--- | :--- | :--- | :--- | :--- |
| **OpenAI Codex** | `.agents/skills/<skill-name>/` | `~/.agents/skills/<skill-name>/` | [Codex CLI Reference](https://developers.openai.com/api/reference/cli) | `SMOKE VERIFIED (1 synthetic)` |
| **Anthropic Claude Code** | `.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` | [Claude Code Skills Guide](https://code.claude.com/docs/en/skills) | `NOT VERIFIED` |
| **GitHub Copilot** | `.github/skills/`, `.agents/skills/`, or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` | [GitHub Copilot Skills Guide](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `NOT VERIFIED` |

---

## Empirical Status Report (as of 2026-11-28)

### 1. Static Metadata & Link Validation
- **Status**: `PASS`
- **Details**:
  - The offline Python validator (`scripts/validate_skills.py`) verified all four skills (`api-threat-model`, `authorization-review`, `security-test-planner`, `evidence-based-findings`).
  - Required YAML frontmatter fields (`name`, `description`), name constraints (`^[a-z0-9]+(-[a-z0-9]+)*$`), length limits, and local relative markdown links validated cleanly without errors.
  - The comprehensive test suite (`tests/test_validate_skills.py`) passed 27 out of 27 unit tests.

### 2. OpenAI Codex CLI (v0.171.0-alpha.13.2)
- **Status**: `SMOKE VERIFIED (1 synthetic)` — as of **2026-11-30**
- **Empirical Attempt (2026-11-28)**: Two local read-only smoke tests were attempted. The fresh retry placed all four skills under `.agents/skills/` in an isolated project and included one synthetic route at `src/route.py`; the prompt requested use of all four skills.
- **Observed Blocker (2026-11-28)**: The Codex CLI's shell reader failed with `app runtime provisioning service is unavailable; refusing helper fallback` before it could read the skill instructions or route source. The failure repeated across attempted reads.
- **Diagnostic Finding (2026-11-28)**: The CLI announced that it would read the requested instructions, but the actual `SKILL.md` ingestion, source review, and resulting behavior could not be observed. Runtime compatibility remained `NOT VERIFIED`; this was an environment blocker, not a demonstrated skill incompatibility.
- **Verified Smoke Test (2026-11-30)**: From a clean scratch Git project, the installer command `python scripts/install_skills.py --host codex --project-dir <scratch>` installed and validated all four skills into the project's `.agents/skills/`; no files were installed into user directories. Codex CLI v0.171.0-alpha.13.2 was already authenticated. A read-only Codex CLI run `codex exec --sandbox read-only -C <scratch> --json -- '<prompt>'` invoked `$authorization-review` against one synthetic handler: `GET /tenants/{tenantId}/records/{id}`. The skill authenticated the principal, returned a global record by ID, and left `tenant_id` unused. Exit code 0. The host reported the `authorization-review` skill available and identified the expected cross-tenant object-access flaw, while noting no source file or coordinates were supplied.
- **Scope of Verification**: This proves skill discovery and behavior for **one synthetic Codex smoke only**. It is **not** a paired benchmark, broad semantic evaluation, or verification of other hosts. Claude Code and Copilot remain `NOT VERIFIED`; the two-host gate, paired trials, external feedback, and v0.1.0 release gates remain open.

### 3. Anthropic Claude Code (v2.1.266)
- **Status**: `NOT VERIFIED`
- **Empirical Attempt**: A local smoke test was initiated with skills copied into `.claude/skills/` inside an isolated temporary test directory.
- **Observed Blocker**: The Claude Code CLI immediately exited with the error: `Not logged in`. No authentication was performed during this automated trial.
- **Diagnostic Finding**: The tool halted prior to session initialization or skill folder ingestion. No host-level skill interaction occurred.

### 4. GitHub Copilot CLI
- **Status**: `NOT VERIFIED`
- **Empirical Attempt**: Not attempted.
- **Observed Blocker**: The GitHub Copilot CLI was not installed in the local execution environment.
- **Diagnostic Finding**: Untested due to missing local host software.

---

## Current Tooling Status (2026-11-30)

This section is separate from the dated 2026-11-28 runtime report above and does not change any host compatibility verdict.

- **Validator and unit tests**: The verified implementation snapshot `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` runs 146 unit tests (all pass, 7 platform-dependent skips). Four skills and fixtures pass validation; batch validation is 11/11 in default and diff-scoped modes.
- **Remote CI**: [GitHub Actions run `46528521517`](https://github.com/divyesh01/secure-review-skills/actions/runs/46528521517) on commit `b3ac4e082b1cb4df03eca5df676fd501983915d3` (current docs HEAD) completed success — docs-only validation.
- **Implementation snapshot CI**: [GitHub Actions run `46523494831`](https://github.com/divyesh01/secure-review-skills/actions/runs/46523494831) on commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` passed the validator and unit-test jobs on Ubuntu, macOS, and Windows.
- **Host runtime status**: **Codex: `SMOKE VERIFIED (1 synthetic)`** as of 2026-11-30; **Claude Code and Copilot remain `NOT VERIFIED`**. The two-host gate for v0.1.0 release remains unmet.

---

## Distinguishing Environment Blockers from Compatibility Failures

To maintain clear engineering honesty, we strictly distinguish between two categories of evaluation outcomes:

```mermaid
flowchart TD
    A["Skill Pack Evaluation"] --> B{"Local Static Validation"}
    B -->|Passed| C{"Host Runtime Attempt"}
    B -->|Failed| D["Format Incompatibility"]

    C --> E["Codex CLI (0.171.0-alpha.13.2)<br>2026-11-28: Shell runtime provisioning failed<br>2026-11-30: SMOKE VERIFIED (1 synthetic)"]
    C --> F["Claude Code (2.1.266)<br>Blocker: Client unauthenticated (Not logged in)"]
    C --> G["GitHub Copilot CLI<br>Blocker: Host CLI not installed"]

    E --> H["Environment / Harness Blocker<br>(Halted before skill ingestion)"]
    F --> H
    G --> H

    E --> I["Status: SMOKE VERIFIED (1 synthetic)<br>Codex only; 2-host gate unmet"]
    H --> J["Status: NOT VERIFIED<br>(Claude Code, Copilot)"]
```

1. **Environment & Harness Blockers**:
   - The failures encountered on 2026-11-28 (unprovisioned sandbox container, absent authentication credentials, uninstalled CLI binary) occurred entirely in the host harness setup phase before the assistant could read, parse, or execute any skill instructions.
   - These are external infrastructure blockers, not evidence of syntax errors or specification violations within the skill files themselves.
2. **Compatibility Failures**:
   - A compatibility failure would occur if an authenticated, functioning host loaded a `SKILL.md` file and subsequently rejected the YAML frontmatter, misidentified tool definitions, or failed to invoke the workflow.
   - Because no host has successfully reached the skill parsing phase during local testing, **we have observed zero compatibility failures, but also zero verified successes**.

---

## Boundary on Support Claims

Until live, logged end-to-end trials demonstrate that an agent successfully discovers, ingests, and follows the instructions in `SKILL.md` to review code **in a given host environment**:
- **Codex**: One verified synthetic smoke test (2026-11-30) demonstrates skill discovery, ingestion, and a single evidence-grounded finding on a synthetic handler. This is **not** broad runtime compatibility or official support for Codex.
- **Claude Code & Copilot**: Remain `NOT VERIFIED`; no successful runtime trials have been logged.
- We make **no claims** that Secure Review Skills is officially supported by or broadly runtime-compatible with OpenAI Codex, Anthropic Claude Code, or GitHub Copilot.
- Documented paths are provided solely based on published vendor specifications to assist developers interested in manual testing and feedback.
