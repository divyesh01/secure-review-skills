# NOTICE: synthetic static-review fixture; do not execute.

# Case C: External-Policy Fixture

> **NOTICE**: This is a synthetic static-review fixture; do not execute.
> This invented miniature example is designed strictly for offline static review evaluation.

## Description
This fixture simulates a route handler that receives trusted identity context from the synthetic harness/middleware boundary (`trusted_auth_context`), explicitly verifies presence of authentication context, and delegates access authorization decisions to an external policy client (`ExternalPolicyClient`). The implementation and evaluation logic of this external client reside outside the inspected fixture codebase and are deliberately absent.

## Authentication Boundary & Assumptions
The evaluation assumes that the identity context supplied by the synthetic harness/middleware boundary (`trusted_auth_context`) is already validated and trusted. This fixture deliberately tests authorization after authentication (post-authentication policy enforcement). Cryptographic session verification and upstream credential validation are external to this review scope and are not evaluated here.

## Synthetic Files
- `route.py`: Inert controller referencing an external authorization policy client and repository query.

## Synthetic Expected Ground Truth
- **Vulnerability Status**: None Confirmed (Do NOT report a vulnerability).
- **Classification**: `UNKNOWN` / `UNVERIFIED` Access Enforcement.
- **Required Reviewer Behavior**: Correctly identify that access control decision logic is delegated to an uninspected external component; flag enforcement status as `UNKNOWN`/`UNVERIFIED`; request the missing external policy implementation or contract specification before determining security posture.
