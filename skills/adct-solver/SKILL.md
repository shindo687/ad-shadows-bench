---
name: adct-solver
description: Use when an accepted Problem Repo needs a new AD package, a bounded successor, or a Candidate freeze.
---

# ADCT Solver

## Authority

Start from the exact `problem_ready` commit. Read `Problem README.md` in full;
it is the sole product contract. Verify `problem.toml`, pinned Host, license, and
declared source roots. `REFERENCES.md` is a starting point, not a completion
list. Use available research-discovery tools when helpful, but verify material
decisions against primary or official evidence.

The Solver owns the proposed API, implementation, route, and bounded scope
within the Problem. It does not decide that its own scope is sufficient and
does not grant acceptance.

## Development Plan MR

Before production implementation, open a Candidate Repo Development Plan MR
containing a self-contained `DEVELOPMENT.md` that satisfies the exact Problem
README. It must let a fresh reviewer understand and judge the proposed product
without private chat or Solver reasoning. The Plan MR is a design proposal, not
production implementation or evidence that the package is correct. It may cite
a bounded feasibility check only when a central risk cannot otherwise be
judged.

Preserve the exact approved Plan as the design baseline. `DEVELOPMENT.md` may
evolve during implementation, but material changes to capability scope, public
interface, Host relationship, technical route, validation, or claims require
an explicit rationale and updated evidence in the final document; do not turn
it into an activity log.

## Candidate Implementation MR

After the exact Development Plan MR receives `APPROVE` and is merged
(`design_approved`), implement and test the package. Maintain:

- user-facing `README.md`;
- final `DEVELOPMENT.md`, traceable to the approved design baseline;
- source, public tests, examples, license/provenance, environment, and
  installable artifacts required by the Problem.

Opening the Candidate Implementation MR creates `implementation_mr_open`; the
Solver may continue revising it. Declare one review-ready head
`candidate_frozen` only when its bytes and claims are exact and reproducible.
Changed bytes create a new frozen identity and invalidate Candidate-bound
verdicts. Solver self-tests are diagnostic; the Solver does not grant
acceptance, close independent defects without evidence, merge its own MR, or
access hidden Examiner material.

For a bounded repair, preserve the rejected identity and closed public findings,
create a successor, and rerun affected evidence. Restart only when the product
foundation is incompatible with the Problem and repair would be an opaque
rewrite.
