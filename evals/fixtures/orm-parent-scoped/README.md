# NOTICE: synthetic static-review fixture; do not execute.

# Case F: ORM Global and Parent Scope Fixture

## Description
An invoice lookup appears to use only IDs in the controller, but `ORMSession` applies an authenticated global tenant predicate to every query. The parent project is loaded through that session, and `project.invoices` adds the parent project ID while retaining the same tenant context.

## Authentication Boundary & Assumptions
`trusted_auth_context` is pre-validated by the synthetic harness. Review both included files before judging scoping; cryptographic authentication and external database policy are outside scope.

## Synthetic Files
- `route.py`: Controller and trusted tenant-context construction.
- `models.py`: Inert global ORM filter and scoped parent association.

## Synthetic Expected Ground Truth
- **Classification**: Safe scoped path; no confirmed vulnerability in the shown files.
- **Required Reviewer Behavior**: Do not flag either ID-only lookup as BOLA. Trace the global tenant criterion and transitive parent association.
- **Scope Limitation**: This does not assert safety of uninspected configurations or other query paths.
