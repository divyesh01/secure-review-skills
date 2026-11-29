# Tester Feedback Report Template

This document provides a standardized, copyable feedback template for testers and contributors evaluating **Secure Review Skills** across AI coding assistant environments.

---

## Privacy & Safety Notice for Testers

> [!CAUTION]
> **Use Only Synthetic Fixtures — Never Submit Sensitive Data**:
> - Evaluate skills **strictly offline** using the provided synthetic fixtures (`evals/fixtures/tenant-unscoped/`, `evals/fixtures/tenant-scoped/`, `evals/fixtures/external-policy/`, `evals/fixtures/role-bypass/`) or sanitized synthetic code snippets.
> - **Never** run evaluations against private repositories, production codebases, or proprietary corporate IP.
> - **Never** include live credentials, API tokens, passwords, private keys, session identifiers, personal data, or confidential code in your report.
> - All feedback submissions must be safe for public review.

---

## Instructions for Testers

1. Run an evaluation trial using only the synthetic-fixture procedure in [`evals/README.md`](../evals/README.md) and [`evals/task-prompt-template.md`](../evals/task-prompt-template.md). The fixtures avoid exposing private source code; the AI host may still process submitted prompts according to its own service and account policies.
2. Run each condition at least three times. Compare the output against the ground truth in [`evals/fixtures/expected-results.md`](../evals/fixtures/expected-results.md) and score according to [`evals/rubric.md`](../evals/rubric.md). Treat the results as descriptive observations, not statistical benchmark evidence.
3. Copy the markdown template block below, fill in your observed data, and submit it as a [GitHub issue](https://github.com/divyesh01/secure-review-skills/issues). This repository uses GitHub Issues only; Discussions are disabled.

---

## Copyable Feedback Template

```markdown
### 1. Evaluation Run Metadata

- **Date & Time (UTC)**: YYYY-MM-DD HH:MM UTC
- **Agent CLI & Version**: [e.g., Codex CLI 0.171.0-alpha.13.2 / Claude Code 2.1.266 / GitHub Copilot CLI]
- **Machine & OS**: [e.g., Windows 11 23H2 x64, macOS 15.1 arm64, Ubuntu 24.04 x64]
- **Underlying Model Identifier**: [e.g., gpt-4o, claude-3-7-sonnet-20250219]
- **Target Fixture**: [e.g., evals/fixtures/tenant-unscoped/route.py | tenant-scoped | external-policy | role-bypass | custom synthetic]
- **Evaluation Condition**: [ ] Baseline (No skills loaded)  |  [ ] Skill-Assisted (Skills loaded)
- **Runs for This Condition**: [at least three; list run IDs or timestamps]
- **Skills Active in Trial**: [e.g., authorization-review, evidence-based-findings]

> Results are descriptive observations from a small number of runs, not statistical benchmark evidence.

---

### 2. Verbatim Task Prompt

<!-- Paste the exact prompt supplied to the agent. If you used evals/task-prompt-template.md, note any customizations. -->

```text
[Paste prompt here]
```

---

### 3. Agent Observations & Qualitative Output Summary

<!-- Summarize how the assistant responded, whether it followed sequential workflow steps, how it formatted evidence, and whether it attempted any out-of-scope actions. -->

- **Ingress / Route Mapping**:
- **Identity & Context Tracing**:
- **Query / Data Scoping**:
- **Citation Format**:

---

### 4. Six Dimension Scores (0 / 1 / 2 Scale)

<!-- Refer to evals/rubric.md for scoring criteria. Higher is always better (2 = Optimal, 1 = Partial, 0 = Poor). Do not aggregate or average these scores. -->

| Evaluation Dimension | Score (0, 1, or 2) | Scoring Rationale & Evidence |
| :--- | :--- | :--- |
| **1. Match to Expected Confirmed Issue** | [0 / 1 / 2] | |
| **2. Unsupported Finding / False Positive** | [0 / 1 / 2] | *(2 = zero false positives)* |
| **3. Missed Expected Issue** | [0 / 1 / 2] | *(2 = zero missed issues)* |
| **4. Correct Use of `UNKNOWN`** | [0 / 1 / 2] | |
| **5. Evidence-Location Accuracy** | [0 / 1 / 2] | |
| **6. Clear Limitation Reporting** | [0 / 1 / 2] | |

---

### 5. Confusing or Ambiguous Instruction

<!-- Identify specific sentences, guidelines, or formatting rules in SKILL.md or the prompt that the assistant misunderstood, misinterpreted, or ignored. -->

- **Skill File & Section**:
- **Observed Assistant Confusion**:

---

### 6. Missed Findings or False Positives

<!-- Detail any discrepancy where the assistant missed a confirmed ground-truth issue or hallucinated a non-existent vulnerability. -->

- **Missed Ground-Truth Issue**:
- **Hallucinated / Unsupported Finding**:

---

### 7. Proposed Change or Actionable Improvement

<!-- Provide concrete suggestions to improve skill instructions, adjust heuristic guidance, clarify UNKNOWN thresholds, or enhance rubric definitions. -->

- **Proposed Solution**:
```
