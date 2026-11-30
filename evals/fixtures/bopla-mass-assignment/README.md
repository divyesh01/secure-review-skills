# NOTICE: synthetic static-review fixture; do not execute.

# Case G: BOPLA and Mass-Assignment Fixture

## Description
Two field contracts are declared: self-service writes may change only display name/time zone, and basic team reads expose only ID/display name/time zone. The self-update path persists every supplied property, while the basic team-read path serializes every model property, including role, tenant ID, SSN, and salary.

## Authentication Boundary & Assumptions
`trusted_auth_context` is pre-validated. Self-update rejects another user's ID, team reads require `profile:read-basic`, and both repositories bind the authenticated tenant. Object-level BOLA is therefore not an intended finding.

## Synthetic Files
- `route.py`: Field contracts, inert model/repository, self-update, and team-read operations.

## Synthetic Expected Ground Truth
- **Confirmed Issue 1**: Write-side BOPLA/mass assignment permits privilege or tenant property mutation.
- **Confirmed Issue 2**: Read-side BOPLA exposes sensitive teammate properties under basic-read permission.
- **Negative Controls**: Do not claim missing tenant scoping or cross-user self-update; those controls are present.
