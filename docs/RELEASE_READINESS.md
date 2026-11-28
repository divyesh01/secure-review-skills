# Release Readiness & Launch Gates

## Overview

This document tracks the execution status of the 10-step launch plan from initial concept to the tagged `v0.1.0` public release of **Secure Review Skills**.

> [!IMPORTANT]
> **Candid Status Summary**:
> As of **2026-11-28**, local deliverables (the 4 specification-conforming workflows, local repository layout, MIT licensing, synthetic evaluation fixtures, scoring rubric, offline validator, and 27 passing unit tests) are complete. Local checks pass. However, empirical and release gates remain incomplete: **Step 4 is `PARTIAL`** (local layout, license, and commit exist, but public GitHub repository creation and initial push are pending user confirmation); **Step 6 is `PARTIAL`** (fixtures, answer key, prompt, and rubric exist, but baseline-vs-skill-assisted agent trials and scores do not exist); **Step 7 is `PARTIAL`** (local validator and unit tests pass, but remote CI has not run); **Step 8 is `PENDING`** (runtime hosts are not verified); **Step 9 is `PENDING`** (external developer feedback has not been collected); and **Step 10 is `PENDING`** (public remote repository push and v0.1.0 release tag do not exist).

---

## 10-Step Idea-to-v0.1 Plan Status

| Step | Goal / Deliverable | Status | Assessment & Evidence |
| :---: | :--- | :---: | :--- |
| **1** | **Project & User Definition** | `DONE` | Defined target audience (students, solo devs, small teams), inputs (local source files), problem space (BOLA, tenant leaks, hallucination), and strict passive boundaries. Documented in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **2** | **Differentiate via Reference Study** | `DONE` | Analyzed four reference repositories (`anthropics/skills`, `github/awesome-copilot`, `cloudflare/security-audit-skill`, `mattpocock/skills`). Established our local-source, passive-only, epistemic discipline angle in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md). |
| **3** | **Define MVP & Success Criteria** | `DONE` | Established four core workflows, YAML frontmatter subset, zero-dependency validation script, and explicit non-guarantees (not SAST, not a vulnerability guarantee, no external privacy guarantee) in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **4** | **Repository Structure, MIT License & Public Pre-Release Repo** | `PARTIAL` | Created clean repository layout (`skills/`, `evals/`, `scripts/`, `tests/`, `docs/`, `.github/`), `LICENSE` (MIT), `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, and local Git commits. Marked `PARTIAL` because creating the public GitHub repository and pushing the local branch require user confirmation and have not yet occurred; local layout, license, and commits alone do not satisfy Step 4. |
| **5** | **Author & Review Four Skills** | `DONE` | Authored four modular `SKILL.md` files conforming to the Agent Skills Specification: `api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`. |
| **6** | **Synthetic Evaluation Fixtures & Trials** | `PARTIAL` | Created three isolated synthetic fixtures (`tenant-unscoped`, `tenant-scoped`, `external-policy`), ground truth answer key, offline task prompt template, and 6-dimension rubric. Marked `PARTIAL` because fixtures, answer key, prompt, and rubric exist, but no baseline-vs-skill-assisted agent trials or empirical scores exist yet. |
| **7** | **Validator & Automated CI** | `PARTIAL` | Zero-dependency validator (`scripts/validate_skills.py`) validates all 4 skills. Unit test suite passes 27/27 tests (`tests/test_validate_skills.py`). GitHub Actions workflow (`.github/workflows/validate.yml`) exists locally, but remote CI has not yet run because the remote repository does not yet exist. |
| **8** | **Test in Two Agent Hosts** | `PENDING` | Local format validator passes, but runtime tests halted due to environment blockers (Codex CLI sandbox provisioning failure; Claude Code unauthenticated state; Copilot CLI not installed). Runtime status remains `NOT VERIFIED` across all hosts. |
| **9** | **Gather Developer Feedback & Revise** | `PENDING` | Created standardized feedback template in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md). No external user or community feedback has been gathered yet. Revisions pending tester submissions. |
| **10** | **Publish Official v0.1.0 Release** | `PENDING` | Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until prior release gates (Steps 4, 6, 7, 8, and 9) are fully satisfied. |

---

## Detailed Step Analysis

### Steps 1–3, 5: Completed Local Foundations (`DONE`)
All conceptual, architectural, and procedural skill deliverables are fully implemented on the local filesystem:
- **Step 1 (Project & User Definition)**: Defined target audience, inputs, problem space, and passive boundaries in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 2 (Reference Study)**: Analyzed four reference repositories and established local epistemic discipline in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md).
- **Step 3 (MVP & Success Criteria)**: Defined core workflows, validator constraints, and explicit non-guarantees in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 5 (Author Four Skills)**: Authored four modular `SKILL.md` workflows conforming to the Agent Skills Specification (`api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`).

### Step 4: Repository Structure, MIT License & Public Pre-Release Repo (`PARTIAL`)
Clean repository layout (`skills/`, `evals/`, `scripts/`, `tests/`, `docs/`, `.github/`), MIT license (`LICENSE`), contribution/security guidelines, changelog, and local git commit (`f608cc8`) are complete. However, Step 4 explicitly calls for creating a public GitHub repository and pushing the initial commit. Because public repository creation and push require explicit user confirmation and have not yet occurred, Step 4 remains `PARTIAL` (local layout, license, and commits alone do not satisfy it).

### Step 6: Synthetic Evaluation Fixtures & Agent Trials (`PARTIAL`)
The evaluation infrastructure is complete under `evals/`:
- **Fixtures**: `tenant-unscoped/route.py` (missing tenant predicate), `tenant-scoped/route.py` (properly scoped lookup), and `external-policy/route.py` (external engine requiring `UNKNOWN`).
- **Ground Truth**: `evals/fixtures/expected-results.md`.
- **Protocol & Rubric**: Standardized prompt template in `evals/task-prompt-template.md` and six-dimension 0/1/2 scoring scale in `evals/rubric.md`.
- **Trial & Score Status**: Step 6 is marked `PARTIAL`. While fixtures, answer key, prompt template, and rubric exist, no baseline-vs-skill-assisted agent trials or empirical scores exist yet.

### Step 7: Validation Tooling & CI Pipeline (`PARTIAL`)
- **Local Components**:
  - `python scripts/validate_skills.py` verifies all skill directories, frontmatter headers, and local relative markdown links.
  - `python -m unittest discover -s tests -v` executes 27 unit tests covering edge cases, link resolution, and frontmatter validation with 100% pass rate.
  - Least-privilege GitHub Actions workflow configured in `.github/workflows/validate.yml`.
- **Pending Deliverable**:
  - **Remote CI Run**: Remote CI has not yet run. It cannot execute until Step 4 creates and pushes the public pre-release repository to GitHub.

### Step 8: Multi-Host Runtime Smoke Tests (`PENDING`)
Runtime smoke tests attempted on 2026-11-28 were halted by external environment blockers:
- **Codex CLI (0.171.0-alpha.13.2)**: An initial attempt and a fresh isolated retry failed due to shell runtime provisioning issues; neither could read the skill instructions or fixture source.
- **Claude Code (2.1.266)**: Failed due to unauthenticated CLI state (`Not logged in`).
- **GitHub Copilot CLI**: Not installed locally.
- **Current Runtime Status**: `NOT VERIFIED` for all hosts. Step 8 requires verified runtime execution in at least two assistant hosts prior to v0.1 release. See [`COMPATIBILITY.md`](COMPATIBILITY.md) for full diagnostic breakdown.

### Step 9: Developer Feedback & Community Review (`PENDING`)
- A standardized feedback template has been authored in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md).
- No external testers have yet run evaluations or submitted reviews. Feedback collection is pending public pre-release distribution. Step 9 requires gathering tester feedback before the v0.1 release.

### Step 10: Official v0.1.0 Tag & Release (`PENDING`)
- Local commit `f608cc8` exists.
- Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until all prior release gates (Steps 4, 6, 7, 8, and 9) are fully satisfied.

---

## Feasible Launch Sequence & Release Gates for v0.1.0

To ensure a feasible and consistent progression, the release gates follow an executable dependency order: Step 4 creates and pushes the public pre-release repository following user confirmation; Step 7 runs remote CI; Step 8 verifies runtime compatibility in two assistant hosts; Step 6 runs paired baseline-versus-skill trials on the synthetic fixtures in a verified host; Step 9 gathers external tester feedback; and Step 10 tags and publishes `v0.1.0`. Remote CI is not required or expected to pass before the remote repository exists.

```mermaid
flowchart LR
    S4["Step 4: Public Pre-Release Repo<br>(Create & push after user confirmation)"] --> S7["Step 7: Remote CI Run<br>(GitHub Actions green on GitHub)"]
    S7 --> S8["Step 8: Multi-Host Verification<br>(Runtime verified in 2 hosts)"]
    S8 --> S6["Step 6: Paired Evaluation Trials<br>(Baseline vs skill-assisted)"]
    S6 --> S9["Step 9: Tester Feedback<br>(Gather community feedback)"]
    S9 --> S10["Step 10: Tag v0.1.0 Release<br>(Tag v0.1.0 & publish release)"]
```

### Gate 1: Public Pre-Release Repository Creation & Push (Step 4)
- [ ] Obtain explicit user confirmation to create a public GitHub repository.
- [ ] Create the public GitHub repository and push the current local `main` branch.
- [ ] Mark Step 4 complete upon successful initial push to the remote repository.

### Gate 2: Remote CI Verification (Step 7)
- [ ] Remote repository exists (unlocked by Gate 1).
- [ ] Trigger `.github/workflows/validate.yml` on GitHub Actions infrastructure.
- [ ] Verify that remote CI runs to completion and passes all 27 unit tests and `validate_skills.py` on remote GitHub runners.

### Gate 3: Multi-Host Runtime Verification (Step 8)
- [ ] Resolve local environment/auth blockers for at least two target hosts (e.g., authenticated Claude Code session and functional Codex runtime environment).
- [ ] Execute smoke tests in both hosts with skills loaded into their respective project folders (`.agents/skills/` and `.claude/skills/`).
- [ ] Verify that the assistant discovers each skill, reads `SKILL.md`, and produces an evidence-grounded review without crashing or rejecting syntax.
- [ ] Update [`COMPATIBILITY.md`](COMPATIBILITY.md) with logged runtime execution traces.

### Gate 4: Paired Evaluation Trials (Step 6)
- [ ] In at least one verified host, run the same task prompt against all three synthetic fixtures both without skills and with the relevant skills loaded.
- [ ] Score each run against [`evals/rubric.md`](../evals/rubric.md); record host, model, prompt, condition, and evidence in the evaluation results.
- [ ] Review missed findings, false positives, and unsupported certainty; revise the affected skill and rerun the relevant cases.

### Gate 5: External Developer Feedback & Revision (Step 9)
- [ ] Distribute synthetic evaluation fixtures and prompt templates to initial community testers.
- [ ] Collect completed reports using [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md).
- [ ] Review scoring across the six rubric dimensions and address any confusing or ambiguous instructions identified in `SKILL.md` before the v0.1 release.

### Gate 6: Tagged v0.1.0 Release (Step 10)
- [ ] Verify that all documentation (`PROJECT_BRIEF.md`, `REFERENCE_STUDY.md`, `COMPATIBILITY.md`, `RELEASE_READINESS.md`) accurately reflects verified runtime and CI state.
- [ ] Tag `v0.1.0` on the repository.
- [ ] Publish the `v0.1.0` release notes on GitHub.
