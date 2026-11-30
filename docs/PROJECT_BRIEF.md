# Project Brief: Secure Review Skills

## Executive Summary

**Secure Review Skills** is an open-source, mostly-Markdown MIT-licensed Agent Skills pack designed to guide AI coding assistants through structured, passive, local-source authorization reviews of application programming interfaces (APIs). The pack provides four sequential, modular workflows (`api-threat-model`, `authorization-review`, `security-test-planner`, and `evidence-based-findings`) structured according to the [Agent Skills Specification](https://agentskills.io/specification).

Its core philosophy is local epistemic humility: inspecting source code directly on disk, requiring exact line-level evidence chains, and explicitly categorizing uninspected files or external tiers as `UNKNOWN` or `UNVERIFIED`.

---

## Target Audience

- **Students & Learners**: Individuals studying secure API design, web application security, and authorization patterns who need a structured, pedagogical review methodology without complex enterprise tooling.
- **Solo Developers**: Independent creators and open-source maintainers building web APIs who need a systematic second pair of eyes to audit route handlers and database queries for multi-tenant data leakage before shipping.
- **Small Engineering Teams**: Agile teams seeking repeatable authorization inspection routines embedded directly into their daily AI assistant workflows without configuring external scanners. Note that while the skills operate locally as passive instructions without calling external scanners or network services, data handling and code transmission are controlled by the chosen AI host/model and user or organization policy, rather than any skill-level privacy guarantee.

---

## Typical Input

- A local git checkout or a specified subset of local application source files (e.g., route registries, controller handlers, middleware filters, domain models, and ORM/database repository queries).
- Operates entirely on static files residing on the local filesystem.

---

## Problem Statement

Modern web APIs frequently encounter broken object-level authorization (BOLA) and multi-tenant data isolation failures when backend persistence queries fail to scope lookups to the caller's validated identity context. When developers ask general-purpose AI coding assistants for security guidance, assistants commonly exhibit four failure modes:
1. **Hallucination**: Inventing severe, non-existent vulnerabilities on benign, parameterized, or correctly scoped code.
2. **Omission**: Overlooking subtle unscoped database queries hidden beneath seemingly secure routing decorators or middleware.
3. **Speculation**: Making confident, unfounded assertions about upstream infrastructure (such as cloud API gateways, load balancers, or identity providers) whose enforcement logic is absent from the local checkout.
4. **Operational Overhead**: Requiring dynamic test harnesses, live network access, or heavy external scanner configurations that introduce high setup friction and operational risk.

---

## What the Pack Does and Does Not Do

### What It Does
- **Passive Local-Source Inspection**: Evaluates source files directly on disk through structured heuristic workflows.
- **Ingress Inventory**: Maps API entry points, HTTP verbs, parameters, and trust boundaries across local code (`api-threat-model`).
- **Pathway Tracing**: Follows requests from routing through authentication context to database queries to verify tenant/subject scoping (`authorization-review`).
- **Non-Executed Test Matrix Planning**: Designs declarative test matrices (positive access, negative boundaries, cross-tenant isolation) with synthetic identities without compiling or running tests (`security-test-planner`).
- **Partitioned, Evidence-Grounded Reporting**: Strictly separates verified findings (anchored by exact file paths and line ranges) from uninspected areas marked as `UNKNOWN` or `UNVERIFIED` (`evidence-based-findings`).

### What It Does NOT Do
- **Does NOT execute target code**: Never executes application scripts, compiles binaries, or starts runtime containers.
- **Does NOT execute tests**: Formulates declarative/pseudocode test matrices by default. Code-looking snippets may be included only as labeled inert draft text when an existing test framework and an in-process/mocked harness are evidenced; drafts are never written to files or run. The planner never runs unit test runners, integration suites, or fuzzers.
- **Does NOT dispatch network traffic**: Never generates HTTP requests, probes live endpoints, or interacts with remote services.
- **Does NOT modify source files**: Never mutates target code, applies automated refactorings, or generates unilateral patches.
- **Does NOT inspect invisible upstream tiers**: Cannot verify external API gateways, reverse proxies, cloud IAM policies, or third-party auth services not present in the local source tree.

---

## Distinct Angle: Epistemic Discipline & Explicit Uncertainty

Unlike typical security prompts that incentivize assistants to produce definitive verdicts regardless of missing context, Secure Review Skills enforces strict boundaries:
- **Full Evidence Chains**: Every confirmed finding must cite specific file coordinates and line number spans.
- **Explicit `UNKNOWN` / `UNVERIFIED` Reporting**: If a middleware filter, auth token verification, or external policy engine is omitted from the inspected files, the assistant must explicitly report the tier as `UNKNOWN` or `UNVERIFIED` rather than guessing.
- **Safe Path Recognition**: Correctly acknowledges well-scoped, safe query patterns rather than manufacturing false positives to appear thorough.

---

## Explicit Non-Guarantees: Not SAST, No Vulnerability Guarantee, No External Privacy Guarantee

> [!IMPORTANT]
> **Not SAST & No Vulnerability Guarantee**:
> Secure Review Skills is a collection of structured reasoning prompts and workflow guidelines for AI assistants, **not a deterministic Static Application Security Testing (SAST) engine** or formal verification system. It does not provide mathematical proofs, AST-level taint guarantees, or exhaustive vulnerability detection. Because language models exhibit stochastic behavior and non-deterministic reasoning, outputs cannot guarantee the presence or absence of security defects. This project is an assistive code review tool, not a substitute for professional penetration testing or comprehensive security audits.

> [!NOTE]
> **Data Handling & Transmission Notice**:
> The skills execute strictly as passive local instructions on static files on disk—they do not invoke external SaaS scanners, dispatch network traffic, or call third-party APIs. However, when using a cloud-hosted coding assistant (such as OpenAI Codex, Anthropic Claude Code, or GitHub Copilot), prompts and local source code excerpts may be transmitted to the assistant provider's servers according to the model and host environment in use. Data handling, code transmission, and retention are controlled by the chosen host/model and the user's or organization's policies, not by any skill-level privacy guarantee.

---

## v0.1 Scope & Acceptance Checklist

The v0.1 release focuses on establishing a reproducible local baseline and then validating it through remote CI, agent-host trials, and external feedback:

- [x] **Four Workflows**: Complete `SKILL.md` definitions in `skills/` conforming to the Agent Skills Specification.
- [x] **Synthetic Evaluation Fixtures**: Eight isolated synthetic fixtures (`tenant-unscoped`, `tenant-scoped`, `external-policy`, `role-bypass`, `graphql-nested-resolver`, `orm-parent-scoped`, `bopla-mass-assignment`, `grpc-oauth-scope`) with ground truth.
- [x] **Evaluation Protocol & Rubric**: Standardized task prompt template and six-dimension 0/1/2 evaluation rubric.
- [x] **Metadata & Link Validator**: Zero-dependency Python standard-library validator (`scripts/validate_skills.py`).
- [x] **Comprehensive Test Suite**: 68 tests run, 67 passed, 1 skipped (Windows symlink test).
- [x] **CI Configuration**: Least-privilege GitHub Actions workflow (`.github/workflows/validate.yml`).
- [x] **Open Source Licensing**: Permissive MIT License and contributing standards.
- [x] **Public Pre-Release Repository**: Created [divyesh01/secure-review-skills](https://github.com/divyesh01/secure-review-skills) and pushed `main` at commit `886e502`.
- [ ] **Remote CI Verification**: Initial run passed; verify the refreshed Node.js 24 action versions on the next push before marking this acceptance item complete.
- [ ] **Agent Benchmark Trials**: Baseline-vs-skill-assisted agent trials and empirical evaluation scores (pending execution).
- [ ] **Multi-Host Runtime Verification**: Verified smoke test execution in at least two agent hosts (pending environment resolution).
- [ ] **Community Feedback Collection**: Structured tester reviews gathered via feedback template (pending external distribution).
- [ ] **Public Release**: Tagged `v0.1.0` release published on GitHub.
