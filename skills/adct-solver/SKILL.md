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
containing `DEVELOPMENT.md`. Record investigated workflows and Host behavior,
proposed public capabilities, active inputs and derivative products, domains,
route and Host relationship, validation and integration plan, performance
goals, and unsupported boundaries. A feasibility probe is optional unless an
unresolved central risk cannot otherwise be judged. The plan may evolve after
approval with documented rationale.

## Candidate Implementation MR

After the exact Development Plan MR receives `APPROVE` and is merged
(`design_approved`), implement and test the package. Maintain:

- user-facing `README.md`;
- canonical `DEVELOPMENT.md`;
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
