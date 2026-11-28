# Security Policy

## Nature of This Repository

Secure Review Skills provides reference instructions and prompt workflows for coding assistants and LLM agents performing passive, local source code inspection.

This repository is **not** a vulnerability scanner, automated dynamic testing suite, or static application security testing (SAST) tool. It does not provide any security guarantee, certification, or warranty regarding the absence of vulnerabilities in inspected codebases.

The skills in this repository are designed strictly to:
- Guide passive text and structural analysis of local source code files already on disk.
- Never execute user code, run test runners, or invoke build tooling.
- Never dispatch network requests, probe remote endpoints, or scan live targets.
- Never extract, exfiltrate, or publicly reveal sensitive credentials, tokens, or confidential data.

## Authorized Usage

Users must only deploy these skills to inspect codebases and repositories they are explicitly authorized to review. Do not use these workflows to evaluate third-party software, proprietary systems, or environments without prior written authorization from the rightful owner.

## Reporting a Vulnerability

If you identify a security defect or vulnerability within the materials, prompts, or configuration of this repository:

1. **GitHub Private Vulnerability Reporting**: If private vulnerability reporting is enabled on this repository, please submit your report directly via GitHub under the **Security > Report a vulnerability** tab.
2. **Private Channel Request**: If private vulnerability reporting is not available, please request a private communication channel with the repository maintainers without posting exploit details, proof-of-concept code, or sensitive data in public issues, pull requests, or discussions.

Please wait for an established private channel before sharing technical vulnerability details.
