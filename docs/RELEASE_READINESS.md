# Release Readiness & Launch Gates

## Overview

This document tracks the execution status of the 10-step launch plan from initial concept to the tagged `v0.1.0` public release of **Secure Review Skills**.

> [!IMPORTANT]
> **Candid Status Summary**:
> As of **2026-11-30**, the **verified implementation snapshot** is commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` (pushed to `main`); the **current docs HEAD** is commit `b3ac4e082b1cb4df03eca5df676fd501983915d3`. Remote CI evidence:
> - **Implementation snapshot CI**: [GitHub Actions run `46523494831`](https://github.com/divyesh01/secure-review-skills/actions/runs/46523494831) passed validation and unit-test jobs on Ubuntu, macOS, and Windows on commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`.
> - **Docs-only CI**: [GitHub Actions run `46528521517`](https://github.com/divyesh01/secure-review-skills/actions/runs/46528521517) on commit `b3ac4e082b1cb4df03eca5df676fd501983915d3` completed success.
> Local `python -m unittest discover -s tests` on the implementation snapshot ran 146 tests OK with 7 platform-dependent skips; all 4 skills and fixtures pass validation; batch validation is 11/11 in default and diff-scoped modes.
> **Step 4 is `DONE`**; **Step 6 is `PARTIAL`** (nine fixtures, expected results, a task prompt, a rubric, and a structural report evaluator exist, but no human-scored paired trials or empirical scores exist); **Step 7 is `DONE`** for the pushed implementation snapshot `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` — remote CI passed on that commit; **Step 8 is `PARTIAL`** (one verified Codex synthetic smoke test on 2026-11-30: installer placed all four skills into `.agents/skills/`, authenticated Codex CLI v0.171.0-alpha.13.2 ran `codex exec --sandbox read-only`, invoked `$authorization-review` against `GET /tenants/{tenantId}/records/{id}`, authenticated the principal, returned a global record by ID leaving `tenant_id` unused, exit code 0, host reported skill available and identified the expected cross-tenant object-access flaw while noting no source file/coordinates supplied; this proves skill discovery and behavior for one synthetic Codex smoke only — not a paired benchmark, broad semantic evaluation, or verification of other hosts; Claude Code and Copilot remain `NOT VERIFIED`; the two-host gate, paired trials, external feedback, and v0.1.0 release gates remain open); **Step 9 is `PENDING`** (external developer feedback has not been collected; [issue #1](https://github.com/divyesh01/secure-review-skills/issues/1) is an open synthetic-only request for independent testers with no feedback/comments yet); and **Step 10 is `PENDING`** (no `v0.1.0` release exists; nothing has been tagged or published; `git ls-remote --tags origin` returns no tags).

---

## 10-Step Idea-to-v0.1 Plan Status

| Step | Goal / Deliverable | Status | Assessment & Evidence |
| :---: | :--- | :---: | :--- |
| **1** | **Project & User Definition** | `DONE` | Defined target audience (students, solo devs, small teams), inputs (local source files), problem space (BOLA, tenant leaks, hallucination), and strict passive boundaries. Documented in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **2** | **Differentiate via Reference Study** | `DONE` | Analyzed four reference repositories (`anthropics/skills`, `github/awesome-copilot`, `cloudflare/security-audit-skill`, `mattpocock/skills`). Established our local-source, passive-only, epistemic discipline angle in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md). |
| **3** | **Define MVP & Success Criteria** | `DONE` | Established four core workflows, YAML frontmatter subset, zero-dependency validation script, and explicit non-guarantees (not SAST, not a vulnerability guarantee, no external privacy guarantee) in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md). |
| **4** | **Repository Structure, MIT License & Public Pre-Release Repo** | `DONE` | Created the project structure and MIT license, then published [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills). The repository was pushed to `main` at commit `5a28cfd` (verified 2026-11-30). |
| **5** | **Author & Review Four Skills** | `DONE` | Authored four modular `SKILL.md` files conforming to the Agent Skills Specification: `api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`. |
| **6** | **Synthetic Evaluation Fixtures & Trials** | `PARTIAL` | Nine synthetic fixtures (`tenant-unscoped`, `tenant-scoped`, `external-policy`, `role-bypass`, `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, `grpc-oauth-scope`, `tenant-diff-scoped`) and nine samples were published to `main` at `5a28cfd`, alongside expected results, an offline task prompt, a six-dimension rubric, and a structural report evaluator. Still `PARTIAL` because no human-scored baseline-vs-skill-assisted paired trials or empirical scores exist; semantic vulnerability correctness is not machine-scored. |
| **7** | **Validator & Automated CI** | `DONE` | Local `python -m unittest discover -s tests` ran 146 tests OK with 7 platform-dependent skips; all 4 skills and fixtures pass validation; batch validation 11/11 in default and diff-scoped modes. Remote CI passed on commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`: [GitHub Actions run `46523494831`](https://github.com/divyesh01/secure-review-skills/actions/runs/46523494831) passed on Ubuntu, macOS, and Windows. Step 7 is `DONE` for the pushed implementation snapshot at `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`. |
| **8** | **Test in Two Agent Hosts** | `PARTIAL` | One verified Codex synthetic smoke test on 2026-11-30: installer placed all four skills into `.agents/skills/`, authenticated Codex CLI v0.171.0-alpha.13.2 ran `codex exec --sandbox read-only`, invoked `$authorization-review` against `GET /tenants/{tenantId}/records/{id}`, authenticated the principal, returned a global record by ID leaving `tenant_id` unused, exit code 0, host reported skill available and identified the expected cross-tenant object-access flaw while noting no source file/coordinates supplied. This proves skill discovery and behavior for one synthetic Codex smoke only — not a paired benchmark, broad semantic evaluation, or verification of other hosts. Claude Code and Copilot remain `NOT VERIFIED`; the two-host gate remains unmet. |
| **9** | **Gather Developer Feedback & Revise** | `PENDING` | Created standardized feedback template in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md). No external user or community feedback has been gathered yet. Revisions pending tester submissions. |
| **10** | **Publish Official v0.1.0 Release** | `PENDING` | Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until prior release gates (Steps 6, 8, and 9) are fully satisfied. No release tag exists; `git ls-remote --tags origin` returns no tags. |

---

## Detailed Step Analysis

### Steps 1–3, 5: Completed Local Foundations (`DONE`)
All conceptual, architectural, and procedural skill deliverables are fully implemented on the local filesystem:
- **Step 1 (Project & User Definition)**: Defined target audience, inputs, problem space, and passive boundaries in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 2 (Reference Study)**: Analyzed four reference repositories and established local epistemic discipline in [`REFERENCE_STUDY.md`](REFERENCE_STUDY.md).
- **Step 3 (MVP & Success Criteria)**: Defined core workflows, validator constraints, and explicit non-guarantees in [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).
- **Step 5 (Author Four Skills)**: Authored four modular `SKILL.md` workflows conforming to the Agent Skills Specification (`api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`).

### Step 4: Repository Structure, MIT License & Public Pre-Release Repo (`DONE`)
The local layout, MIT license, contribution/security guidance, and changelog are in place. The public repository [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills) exists; the verified implementation snapshot is commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` (pushed to `main`); the current docs HEAD is commit `b3ac4e082b1cb4df03eca5df676fd501983915d3`.

**Discoverability Metadata Evidence (2026-11-30)**: `PARTIAL`. The repository is public, MIT-licensed, has its description set, and carries 16 relevant topics. The social-preview image (`assets/social-preview.png`, 1280px wide, referenced in `README.md:10`) exists in the repo but is **not yet uploaded** in GitHub Settings > General > Social preview; the settings UI still shows only an upload prompt. No tags or releases exist; v0.1.0 remains pending earlier gates (paired human evaluation, supported-host runtime verification, external tester feedback).

### Step 6: Synthetic Evaluation Fixtures & Agent Trials (`PARTIAL`)
The evaluation infrastructure was published to `main` at `5a28cfd` under `evals/`:
- **Fixtures (nine)**: `tenant-unscoped/route.py` (missing tenant predicate), `tenant-scoped/route.py` (properly scoped lookup), `external-policy/route.py` (external engine requiring `UNKNOWN`), and `role-bypass/route.py` (role check applied inconsistently across actions); additional cases are `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, `grpc-oauth-scope`, and `tenant-diff-scoped` (see `evals/fixtures/` for the authoritative list).
- **Samples (nine)**: present under `evals/`; recorded here as a count only, since this tracker does not track sample filenames.
- **Ground Truth**: `evals/fixtures/expected-results.md`.
- **Protocol, Rubric & Structural Evaluator**: Standardized prompt template in `evals/task-prompt-template.md`, six-dimension 0/1/2 scoring scale in `evals/rubric.md`, and `scripts/evaluate_review.py` for structure, coordinate, and epistemic checks. Fixture selection is context only; semantic correctness requires human scoring.
- **Trial & Score Status**: Step 6 is marked `PARTIAL`. While fixtures, expected results, prompt template, rubric, and structural evaluator exist, no baseline-vs-skill-assisted agent trials or empirical scores exist yet.

### Step 7: Validation Tooling & CI Pipeline (`DONE` for pushed implementation snapshot `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`)
- **Local Components** (verified 2026-11-30 at commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`):
  - `python scripts/validate_skills.py` verifies all skill directories, frontmatter headers, and local relative markdown links.
  - `python scripts/validate_skills.py --check-fixtures` validates the skills and all fixtures; skill and fixture validation passes.
  - `python -m unittest discover -s tests` executed 146 tests: all OK, with 7 platform-dependent skips.
  - Batch validation: 11/11 fixtures pass in both default and diff-scoped modes.
  - Least-privilege GitHub Actions workflow configured in `.github/workflows/validate.yml`; action refs have been updated to v7 after the first run's Node.js 20 deprecation warning.
- **Remote CI Verification**:
  - **Historical evidence (superseded)**: [GitHub Actions run `46297191361`](https://github.com/divyesh01/secure-review-skills/actions/runs/46297191361) passed the validator and unit-test job on `main` at commit `0b0306e09973f12eb89c110e172b8d369ac0a238`. That run is historical only; it predates and does not validate the current state.
  - **Historical evidence (superseded)**: [GitHub Actions run `46345067139`](https://github.com/divyesh01/secure-review-skills/actions/runs/46345067139) passed on `main` at commit `3c1be3fa2e8deddc8e1115df4b929293b640a1e2`. That commit is no longer the `main` head, so this run is historical only and is not current evidence for remote `main`.
  - **Historical evidence (superseded)**: [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) passed on `main` at commit `4aa17d2`. That commit is no longer the `main` head, so this run is historical only.
  - **Historical evidence (superseded)**: [GitHub Actions run `46499103977`](https://github.com/divyesh01/secure-review-skills/actions/runs/46499103977) passed validation and unit-test jobs on Ubuntu, macOS, and Windows on commit `6d638bdcbc056cf828be25c1645cc46a70452e60`. That commit is no longer the `main` head, so this run is historical only.
  - **Verified implementation snapshot evidence (2026-11-30)**: [GitHub Actions run `46523494831`](https://github.com/divyesh01/secure-review-skills/actions/runs/46523494831) passed validation and unit-test jobs on Ubuntu, macOS, and Windows on commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`.
- **Implementation Snapshot CI Status — CLOSED**: The implementation snapshot was pushed to `main` at `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` and has a passing remote CI run on that commit. Step 7 is `DONE` for the pushed implementation snapshot at `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`.

### Step 8: Multi-Host Runtime Smoke Tests (`PARTIAL`)
- **Codex CLI (0.171.0-alpha.13.2) — 2026-11-28**: An initial attempt and a fresh isolated retry failed due to shell runtime provisioning issues; neither could read the skill instructions or fixture source.
- **Claude Code (2.1.266) — 2026-11-28**: Failed due to unauthenticated CLI state (`Not logged in`).
- **GitHub Copilot CLI — 2026-11-28**: Not installed locally.
- **Supplemental OpenCode Smoke Test — 2026-11-28**: Passed (offline structural validation and skill discovery only; not an officially supported host).
- **Codex CLI (0.171.0-alpha.13.2) — Verified Smoke Test 2026-11-30**: From a clean scratch Git project, the installer command `python scripts/install_skills.py --host codex --project-dir <scratch>` installed and validated all four skills into the project's `.agents/skills/`; no files were installed into user directories. Codex CLI v0.171.0-alpha.13.2 was already authenticated. A read-only Codex CLI run `codex exec --sandbox read-only -C <scratch> --json -- '<prompt>'` invoked `$authorization-review` against one synthetic handler: `GET /tenants/{tenantId}/records/{id}`. The skill authenticated the principal, returned a global record by ID, and left `tenant_id` unused. Exit code 0. The host reported the `authorization-review` skill available and identified the expected cross-tenant object-access flaw, while noting no source file or coordinates were supplied.
- **Scope of Verification**: This proves skill discovery and behavior for **one synthetic Codex smoke only**. It is **not** a paired benchmark, broad semantic evaluation, or verification of other hosts.
- **Current Runtime Status**: **Codex: `SMOKE VERIFIED (1 synthetic)`** as of 2026-11-30; **Claude Code and Copilot remain `NOT VERIFIED`**. The two-host gate for v0.1.0 release remains unmet. See [`COMPATIBILITY.md`](COMPATIBILITY.md) for full diagnostic breakdown.

### Step 9: Developer Feedback & Community Review (`PENDING`)
- A standardized feedback template has been authored in [`FEEDBACK_TEMPLATE.md`](FEEDBACK_TEMPLATE.md).
- No external testers have submitted feedback as of 2026-11-30. [Issue #1](https://github.com/divyesh01/secure-review-skills/issues/1) is an open synthetic-only request for independent testers; it has no feedback/comments yet. Feedback collection is pending tester submissions. Step 9 requires gathering tester feedback before the v0.1 release.

### Step 10: Official v0.1.0 Tag & Release (`PENDING`)
- The last verified code baseline is the implementation snapshot commit `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` (GitHub Actions run `46523494831` passed on Ubuntu/macOS/Windows); no `v0.1.0` tag or release exists as of 2026-11-30. `git ls-remote --tags origin` returns no tags.
- Tagging `v0.1.0` and publishing official release notes on GitHub remain pending until all prior release gates (Steps 6, 8, and 9) are fully satisfied.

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
- [x] Push `main`; verify that remote `refs/heads/main` tracks the latest published commit after each push. The repository was pushed to `main` at commit `5a28cfd` (verified 2026-11-30).
- [x] Mark Step 4 complete after verifying the public repo and published commit.

### Gate 2: Remote CI Verification (Step 7)
- [x] Remote repository exists (Gate 1 complete).
- [x] Historical evidence (superseded): [GitHub Actions run `46297191361`](https://github.com/divyesh01/secure-review-skills/actions/runs/46297191361) passed the validator and unit-test job on `main` at commit `0b0306e09973f12eb89c110e172b8d369ac0a238`; retained for history only.
- [x] Historical evidence (superseded): [GitHub Actions run `46345067139`](https://github.com/divyesh01/secure-review-skills/actions/runs/46345067139) passed the validator and unit-test job on `main` at commit `3c1be3fa2e8deddc8e1115df4b929293b640a1e2`; that commit is no longer the `main` head, so it is retained for history only.
- [x] Historical evidence (superseded): [GitHub Actions run `46362605021`](https://github.com/divyesh01/secure-review-skills/actions/runs/46362605021) passed the validator and unit-test job on `main` at commit `4aa17d2`. That commit is no longer the `main` head, so it is retained for history only.
- [x] Commit `5a28cfd` verified green: [GitHub Actions run `46469934503`](https://github.com/divyesh01/secure-review-skills/actions/runs/46469934503) succeeded on that commit (verified 2026-11-30); retained for history only.
- [x] Commit `6d638bdcbc056cf828be25c1645cc46a70452e60` verified green: [GitHub Actions run `46499103977`](https://github.com/divyesh01/secure-review-skills/actions/runs/46499103977) passed validation and unit-test jobs on Ubuntu, macOS, and Windows on that commit (verified 2026-11-30).
- [x] Historical Step 7 candidate `6d638bdcbc056cf828be25c1645cc46a70452e60` was pushed to `main`; it has since been superseded.
- [x] Verified implementation snapshot `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85` passed the validator and unit-test jobs on Ubuntu, Windows, and macOS: [GitHub Actions run `46523494831`](https://github.com/divyesh01/secure-review-skills/actions/runs/46523494831) completed successfully on 2026-11-30. The first macOS attempt was cancelled while queued; a targeted retry passed.
- [x] Mark Step 7 complete for the verified implementation snapshot `8109d1042cc86b7fb6d3547b13d0dd0cfdb03a85`. No separate candidate branch exists; that snapshot was pushed to `main`.

### Gate 3: Multi-Host Runtime Verification (Step 8)
- [x] **Codex**: Verified synthetic smoke test (2026-11-30) — installer placed skills into `.agents/skills/`, authenticated Codex CLI v0.171.0-alpha.13.2 ran read-only exec, invoked `$authorization-review` against synthetic handler `GET /tenants/{tenantId}/records/{id}`, authenticated principal, returned global record by ID leaving `tenant_id` unused, exit code 0, host reported skill available and identified expected cross-tenant object-access flaw (no source file/coordinates supplied). Proves skill discovery and behavior for one synthetic Codex smoke only.
- [ ] Resolve local environment/auth blockers for **Claude Code** (e.g., authenticated session).
- [ ] Resolve local environment/auth blockers for **GitHub Copilot** (e.g., CLI installed and authenticated).
- [ ] Execute smoke tests in at least one additional host with skills loaded into their respective project folders (`.claude/skills/` or `.github/skills/`).
- [ ] Verify that the assistant discovers each skill, reads `SKILL.md`, and produces an evidence-grounded review without crashing or rejecting syntax.
- [ ] Update [`COMPATIBILITY.md`](COMPATIBILITY.md) with logged runtime execution traces.
- [ ] Two-host gate: verified runtime execution in **at least two** assistant hosts prior to v0.1 release.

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
- [ ] Verify `git ls-remote --tags origin` shows the new tag.

---

## First-Visitor Audit: Ten Project Rules

Compact, evidence-grounded snapshot for a first-time visitor. Statuses are `DONE`, `PARTIAL`, or `INCOMPLETE`. Human-dependent gates (stars, feedback, compatibility, releases, promotion) are noted without claiming satisfaction.

| Rule | Status | Concise Evidence / Gap |
| :--- | :---: | :--- |
| **1. Problem/value** | `DONE` | Four skills (`api-threat-model`, `authorization-review`, `security-test-planner`, `evidence-based-findings`) implement local-source, passive-only review for REST, GraphQL, and gRPC; no active scanning or external calls. |
| **2. Name** | `DONE` | Repository name and all public references use `secure-review-skills`; matches scope and intent. |
| **3. README** | `PARTIAL` | `README.md` has value statement, install paths, runnable sample command/output, tech/docs, roadmap, MIT, star CTA, and a branded social-preview illustration (`assets/social-preview.png`); the illustration is not a product screenshot or animated GIF of the tool in action. |
| **4. Demo** | `PARTIAL` | README includes an accessible terminal-style SVG (`assets/sample-report-check.svg`) and the exact runnable sample command/output (`python scripts/evaluate_review.py evals/samples/sample-diff-scoped-review.md --repo-root . --fixture tenant-diff-scoped --diff-scoped`, exit code 0). The SVG depicts structure and cited source/hunk coordinate validation, not semantic vulnerability correctness. No animated GIF, video embed, or live demo page exists. |
| **5. Installation** | `PARTIAL` | Python installer (`scripts/install_skills.py`) tested safely: Codex selective install verified (2026-11-30: installed all four skills into `.agents/skills/` in a scratch project, no user-dir writes), `--check` recognized identical skills, overwrite refusal verified, and dry-runs passed for all three host mappings (Codex/Claude/Copilot) in both project and user scopes. Actual supported-host runtime execution for Claude/Copilot, manual copy path, and `gh skill` route remain unverified; `gh` CLI unavailable in this environment. |
| **6. Code quality/security** | `DONE` | On verified implementation snapshot `8109d104`: 146 unit tests pass (7 platform skips), batch validation passes 11/11, and Ubuntu, Windows, and macOS CI jobs pass in run `46523494831` (2026-11-30; macOS passed on a targeted retry after its first queued attempt was cancelled). Later commits update this readiness document only. |
| **7. Trust files** | `DONE` | All seven files exist at repo root (README, MIT LICENSE, CONTRIBUTING, SECURITY, CHANGELOG, CODE_OF_CONDUCT, .gitignore); project uses no secrets or config requiring `.env.example`. |
| **8. Discoverability** | `PARTIAL` | Description and 16 relevant topics configured; `assets/social-preview.png` exists in repo and is linked in README; GitHub Settings > Social preview upload not yet configured; no release/tag pending earlier gates. |
| **9. Community** | `PARTIAL` | Issue forms, roadmap, and issue #1 (tester request) exist; zero external feedback/comments received. |
| **10. Promotion** | `INCOMPLETE` | Star CTA in README; zero external promotion posts published (Reddit/HN/Product Hunt/LinkedIn/X/Dev.to/Discord); issue #1 is internal tracker only. |

## Changelog

- **2026-11-30**: Verified Codex synthetic smoke test recorded in `COMPATIBILITY.md` and `RELEASE_READINESS.md`: installer placed all four skills into `.agents/skills/`, authenticated Codex CLI v0.171.0-alpha.13.2 ran read-only exec, invoked `$authorization-review` against `GET /tenants/{tenantId}/records/{id}`, authenticated principal, returned global record by ID leaving `tenant_id` unused, exit code 0, host reported skill available and identified expected cross-tenant object-access flaw (no source file/coordinates supplied). Proves skill discovery and behavior for one synthetic Codex smoke only; not a paired benchmark, broad semantic evaluation, or verification of other hosts. Two-host gate, paired trials, external feedback, and v0.1.0 release gates remain open. Rule 5 kept honest about Claude/Copilot and manual/gh paths.
- **2026-11-30**: First-visitor audit (Ten Project Rules) added to `RELEASE_READINESS.md` with evidence-grounded statuses and gaps.
- **2026-11-30**: Public-preview notice and security advisory (GHSA-qcwj-mr2r-2cx7) for `gh skill` commands added to `README.md`; recommends `gh` 2.102.0+ for interactive search; `gh skill preview` and `gh skill install` unaffected.
