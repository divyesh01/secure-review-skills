# Release Readiness & Launch Gates

## Overview

This document tracks the execution status of the 10-step launch plan from initial concept to the tagged `v0.1.0` public release of **Secure Review Skills**.

> [!IMPORTANT]
> **Candid Status Summary**:
> As of **2026-11-30**, the public MIT pre-release repository is live on `main` at commit `4aa17d2`. Remote CI on public `main` is verified: [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) succeeded on that exact `main` commit. The current pre-release candidate is local branch `improve-first-run-installer-20261130`, which carries 9 fixtures plus 9 samples; on that candidate, local `python -m unittest discover -s tests` ran 142 tests OK with 6 platform skips, skill and fixture validation passes, and batch validation is 11/11 in default and diff-scoped modes. **Candidate remote CI is pending as of 2026-11-30.** **Step 4 is `DONE`**; **Step 6 is `PARTIAL`** (nine fixtures, expected results, a task prompt, a rubric, and a structural report evaluator exist, but no human-scored paired trials or empirical scores exist); **Step 7 is `PARTIAL`** for the release candidate — remote CI passed on public `main` at `4aa17d2`, but candidate `improve-first-run-installer-20261130` still awaits remote CI; **Step 8 is `PENDING`** (runtime hosts are not verified); **Step 9 is `PENDING`** (external developer feedback has not been collected); and **Step 10 is `PENDING`** (no `v0.1.0` release exists; nothing has been tagged or published).

---

## 10-Step Idea-to-v0.1 Plan Status

| Step | Goal / Deliverable | Status | Assessment & Evidence |
| :---: | :--- | :---: | :--- |
| **1** | **Project & User Definition** | `DONE` | Defined target audience (students, solo devs, small teams), inputs (local source files), problem space (BOLA, tenant leaks, hallucination), and strict passive boundaries. Documented in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **2** | **Differentiate via Reference Study** | `DONE` | Analyzed four reference repositories (`anthropics/skills`, `github/awesome-copilot`, `cloudflare/security-audit-skill`, `mattpocock/skills`). Established our local-source, passive-only, epistemic discipline angle in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md). |
| **3** | **Define MVP & Success Criteria** | `DONE` | Established four core workflows, YAML frontmatter subset, zero-dependency validation script, and explicit non-guarantees (not SAST, not a vulnerability guarantee, no external privacy guarantee) in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **4** | **Repository Structure, MIT License & Public Pre-Release Repo** | `DONE` | Created the project structure and MIT license, then published [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills). Verify that remote `main` matches each newly published commit; do not pin the moving branch to an old SHA here. |
| **5** | **Author & Review Four Skills** | `DONE` | Authored four modular `SKILL.md` files conforming to the Agent Skills Specification: `api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`. |
| **6** | **Synthetic Evaluation Fixtures & Trials** | `PARTIAL` | Candidate branch `improve-first-run-installer-20261130` carries nine synthetic fixtures (`tenant-unscoped`, `tenant-scoped`, `external-policy`, `role-bypass`, `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, `grpc-oauth-scope`, `tenant-diff-scoped`) and nine samples, alongside expected results, an offline task prompt, a six-dimension rubric, and a structural report evaluator. Still `PARTIAL` because no human-scored baseline-vs-skill-assisted paired trials or empirical scores exist; semantic vulnerability correctness is not machine-scored. |
| **7** | **Validator & Automated CI** | `PARTIAL` | On candidate branch `improve-first-run-installer-20261130` (verified 2026-11-30): local `python -m unittest discover -s tests` ran 142 tests OK with 6 platform skips; skill and fixture validation passes; batch validation 11/11 in default and diff-scoped modes. Remote CI is green on public `main` at commit `4aa17d2`: [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) succeeded on that exact `main` commit. Still `PARTIAL` for the release candidate: candidate branch `improve-first-run-installer-20261130` has no remote CI result yet — candidate remote CI is pending as of 2026-11-30. |
| **8** | **Test in Two Agent Hosts** | `PENDING` | Local format validator passes, but runtime tests halted due to environment blockers (Codex CLI sandbox provisioning failure; Claude Code unauthenticated state; Copilot CLI not installed). Runtime status remains `NOT VERIFIED` across all hosts. |
| **9** | **Gather Developer Feedback & Revise** | `PENDING` | Created standardized feedback template in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md). No external user or community feedback has been gathered yet. Revisions pending tester submissions. |
| **10** | **Publish Official v0.1.0 Release** | `PENDING` | Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until prior release gates (Steps 6, 8, and 9) are fully satisfied. |

---

## Detailed Step Analysis

### Steps 1–3, 5: Completed Local Foundations (`DONE`)
All conceptual, architectural, and procedural skill deliverables are fully implemented on the local filesystem:
- **Step 1 (Project & User Definition)**: Defined target audience, inputs, problem space, and passive boundaries in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 2 (Reference Study)**: Analyzed four reference repositories and established local epistemic discipline in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md).
- **Step 3 (MVP & Success Criteria)**: Defined core workflows, validator constraints, and explicit non-guarantees in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 5 (Author Four Skills)**: Authored four modular `SKILL.md` workflows conforming to the Agent Skills Specification (`api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`).

### Step 4: Repository Structure, MIT License & Public Pre-Release Repo (`DONE`)
The local layout, MIT license, contribution/security guidance, and changelog are in place. The public repository [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills) is created. Verify that remote `main` matches the latest published commit after each push.

### Step 6: Synthetic Evaluation Fixtures & Agent Trials (`PARTIAL`)
The evaluation infrastructure is complete under `evals/`:
- **Fixtures (nine, on candidate branch `improve-first-run-installer-20261130`)**: `tenant-unscoped/route.py` (missing tenant predicate), `tenant-scoped/route.py` (properly scoped lookup), `external-policy/route.py` (external engine requiring `UNKNOWN`), and `role-bypass/route.py` (role check applied inconsistently across actions); additional cases are `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, `grpc-oauth-scope`, and `tenant-diff-scoped` (see `evals/fixtures/` for the authoritative list).
- **Samples (nine, on candidate branch `improve-first-run-installer-20261130`)**: present under `evals/`; recorded here as a count only, since this tracker does not track sample filenames.
- **Ground Truth**: `evals/fixtures/expected-results.md`.
- **Protocol, Rubric & Structural Evaluator**: Standardized prompt template in `evals/task-prompt-template.md`, six-dimension 0/1/2 scoring scale in `evals/rubric.md`, and `scripts/evaluate_review.py` for structure, coordinate, and epistemic checks. Fixture selection is context only; semantic correctness requires human scoring.
- **Trial & Score Status**: Step 6 is marked `PARTIAL`. While fixtures, expected results, prompt template, rubric, and structural evaluator exist, no baseline-vs-skill-assisted agent trials or empirical scores exist yet.

### Step 7: Validation Tooling & CI Pipeline (`PARTIAL` for release candidate; `DONE` for public `main`)
- **Local Components** (verified 2026-11-30 on candidate branch `improve-first-run-installer-20261130`):
  - `python scripts/validate_skills.py` verifies all skill directories, frontmatter headers, and local relative markdown links.
  - `python scripts/validate_skills.py --check-fixtures` validates the skills and all fixtures; skill and fixture validation passes on the candidate.
  - `python -m unittest discover -s tests` executed 142 tests on the candidate: all OK, with 6 platform skips.
  - Batch validation on the candidate: 11/11 fixtures pass in both default and diff-scoped modes.
  - Least-privilege GitHub Actions workflow configured in `.github/workflows/validate.yml`; action refs have been updated to v7 after the first run's Node.js 20 deprecation warning.
- **Remote CI Verification**:
  - **Historical evidence (superseded)**: [GitHub Actions run `46297191361`](https://github.com/divyesh01/secure-review-skills/actions/runs/46297191361) passed the validator and unit-test job on `main` at commit `0b0306e09973f12eb89c110e172b8d369ac0a238`. That run is historical only; it predates and does not validate the current state.
  - **Historical evidence (superseded)**: [GitHub Actions run `46345067139`](https://github.com/divyesh01/secure-review-skills/actions/runs/46345067139) passed on `main` at commit `3c1be3fa2e8deddc8e1115df4b929293b640a1e2`. That commit is no longer the `main` head, so this run is historical only and is not current evidence for remote `main`.
  - **Current evidence (2026-11-30)**: public remote `main` head is commit `4aa17d2`, and [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) succeeded on that exact `main` commit.
- **Candidate CI Status — OPEN**: candidate branch `improve-first-run-installer-20261130` has not been pushed and has **no remote CI result yet — candidate remote CI is pending as of 2026-11-30**. No GitHub Actions result may be attributed to the candidate branch; Step 7 therefore stays `PARTIAL` until the candidate has its own passing remote CI run.

### Step 8: Multi-Host Runtime Smoke Tests (`PENDING`)
Runtime smoke tests attempted on 2026-11-28 were halted by external environment blockers:
- **Codex CLI (0.171.0-alpha.13.2)**: An initial attempt and a fresh isolated retry failed due to shell runtime provisioning issues; neither could read the skill instructions or fixture source.
- **Claude Code (2.1.266)**: Failed due to unauthenticated CLI state (`Not logged in`).
- **GitHub Copilot CLI**: Not installed locally.
- **Current Runtime Status**: `NOT VERIFIED` for all hosts. Step 8 requires verified runtime execution in at least two assistant hosts prior to v0.1 release. See [`COMPATIBILITY.md`](COMPATIBILITY.md) for full diagnostic breakdown.

### Step 9: Developer Feedback & Community Review (`PENDING`)
- A standardized feedback template has been authored in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md).
- No external testers have submitted feedback as of 2026-11-30. Feedback collection is pending tester submissions. Step 9 requires gathering tester feedback before the v0.1 release.

### Step 10: Official v0.1.0 Tag & Release (`PENDING`)
- The public repository and pushed `main` branch exist; no `v0.1.0` tag or release exists as of 2026-11-30.
- Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until all prior release gates (Steps 6, 8, and 9) are fully satisfied.
- The exact release commit must also have its own green remote CI run; as of 2026-11-30 candidate branch `improve-first-run-installer-20261130` has no remote CI result, so tagging is additionally blocked on candidate CI passing.

---

## Feasible Launch Sequence & Release Gates for v0.1.0

To ensure a feasible and consistent progression, the release gates follow an executable dependency order: Step 4 publishes the pre-release repository; Step 7 runs remote CI; Step 8 verifies runtime compatibility in two assistant hosts; Step 6 runs paired baseline-versus-skill trials on the synthetic fixtures in a verified host; Step 9 gathers external tester feedback; and Step 10 tags and publishes `v0.1.0`. Remote CI is not required or expected to pass before the remote repository exists.

```mermaid
flowchart LR
    S4["Step 4: Public Pre-Release Repo<br>(Created and pushed)"] --> S7["Step 7: Remote CI Run<br>(GitHub Actions green on GitHub)"]
    S7 --> S8["Step 8: Multi-Host Verification<br>(Runtime verified in 2 hosts)"]
    S8 --> S6["Step 6: Paired Evaluation Trials<br>(Baseline vs skill-assisted)"]
    S6 --> S9["Step 9: Tester Feedback<br>(Gather community feedback)"]
    S9 --> S10["Step 10: Tag v0.1.0 Release<br>(Tag v0.1.0 & publish release)"]
```

### Gate 1: Public Pre-Release Repository Creation & Push (Step 4)
- [x] Create the public repository [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills).
- [x] Push `main`; verify that remote `refs/heads/main` tracks the latest published commit after each push.
- [x] Mark Step 4 complete after verifying the public repo and remote head.

### Gate 2: Remote CI Verification (Step 7)
- [x] Remote repository exists (Gate 1 complete).
- [x] Historical evidence (superseded): [GitHub Actions run `46297191361`](https://github.com/divyesh01/secure-review-skills/actions/runs/46297191361) passed the validator and unit-test job on `main` at commit `0b0306e09973f12eb89c110e172b8d369ac0a238`; retained for history only.
- [x] Historical evidence (superseded): [GitHub Actions run `46345067139`](https://github.com/divyesh01/secure-review-skills/actions/runs/46345067139) passed the validator and unit-test job on `main` at commit `3c1be3fa2e8deddc8e1115df4b929293b640a1e2`; that commit is no longer the `main` head, so it is retained for history only.
- [x] Public remote `main` verified green at commit `4aa17d2`: [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) succeeded on that exact `main` commit (verified 2026-11-30).
- [x] Mark Step 7 complete for public `main` at `4aa17d2`.
- [ ] Push/verify the release candidate branch (`improve-first-run-installer-20261130`) on GitHub and confirm a passing remote CI run on the candidate itself. Until this box is checked, Step 7 remains `PARTIAL` for the release candidate, even though public `main` CI has passed.

### Gate 3: Multi-Host Runtime Verification (Step 8)
- [ ] Resolve local environment/auth blockers for at least two target hosts (e.g., authenticated Claude Code session and functional Codex runtime environment).
- [ ] Execute smoke tests in both hosts with skills loaded into their respective project folders (`.agents/skills/` and `.claude/skills/`).
- [ ] Verify that the assistant discovers each skill, reads `SKILL.md`, and produces an evidence-grounded review without crashing or rejecting syntax.
- [ ] Update [`COMPATIBILITY.md`](COMPATIBILITY.md) with logged runtime execution traces.

### Gate 4: Paired Evaluation Trials (Step 6)
- [ ] In at least one verified host, run the same task prompt against all nine synthetic fixtures both without skills and with the relevant skills loaded.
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
