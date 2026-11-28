# Contributing

Thank you for contributing to this project. We welcome focused additions and improvements that adhere to the guidelines below.

## Scope of Submissions
- Each submission must add one focused skill or improve a single existing workflow. Keep changes scoped, self-contained, and modular.
- All prose, guidelines, instructions, and examples must be original work authored directly by the contributor. Do not copy or adapt content from other projects.

## Security & Operational Boundaries
- Preserve passive local-source review boundaries at all times. Review skills must operate strictly on local source material without invoking external services or accessing live targets.
- Never include live credentials, proprietary secrets, production configurations, or real customer data. All references, mocks, and test cases must use synthetic data.

## Skill Requirements
Every skill definition must include:
- Valid YAML frontmatter containing `name` and `description` fields.
- A clearly defined output format specifying structure, expected sections, and report conventions.
- A synthetic evaluation case for new or changed skills, or an explicit explanation in the submission rationale describing why none is appropriate.

## Local Checks
Run these checks from the repository root before opening a pull request:
- `python scripts/validate_skills.py`
- `python -m unittest discover -s tests -v`

The validator uses only Python's standard library. The synthetic fixture files under `evals/fixtures/` are inert examples for static review; do not execute them.

## Verification Reporting
Every submission must report:
- Exactly what was checked and validated locally.
- What remains unverified or untested.
