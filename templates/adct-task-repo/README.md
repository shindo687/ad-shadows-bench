# {{TASK_ID}} public task repository

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

This directory is the reusable public half of an AD construction task. It must
remain independent of grader implementations, private configurations, oracle
material, result snapshots, and signed receipts.

## Repository map

- `STATEMENT.md` — public objective, deliverables, frozen quantity registry,
  declaration contract, environment policy, provenance, and non-claims.
- `adapter_spec.py` — required base protocol plus the optional native-path
  extension; the public boundary is NumPy arrays/scalars and Python
  `int`/`float`/`complex`/`bool` only.
- `sanity_check.py` — zero-scoring structural check.
- `smoke_fixture.json` — public legal smoke inputs, unrelated to grading.
- `MILESTONE_CONTRACT.md` — delivery states and candidate-visible disclosures.
- `env-lock.txt` — host/numerical-stack lock and integrity limitations.
- `AUTHORING_GUIDE.md` — instantiation and leakage-review checklist.
- `SOURCE_BOUNDARY.md` — byte-bound extraction provenance and exclusions.

## Before publication

Follow `AUTHORING_GUIDE.md`. Publication is blocked if any `{{...}}`,
`REPLACE_ME`, `TBD`, or `UNINSTANTIATED` sentinel remains, including a leftover
`template_status` value after every other field was rebuilt. A clean syntax or
smoke check establishes only public mechanics; it does not establish scientific
validity, grading readiness, internal acceptance, or release approval.

Candidate submission and evaluation routing:
`{{AUTHORIZED_PUBLIC_SUBMISSION_AND_RECEIPT_ROUTE}}`.
