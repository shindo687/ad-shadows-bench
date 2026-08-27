---
name: adct-solver
description: Use when an accepted Problem Repo needs a new AD package, a bounded successor, or a Candidate freeze.
---

# ADCT Solver

## Inputs

The exact `problem_ready` commit, the pinned Host checkout, and the declared search roots. Problem README.md is the sole product contract; `REFERENCES.md` is a discovery lead, not a completion list.

A **self-check** uses a fresh independent context — a subagent or separate reviewer session — with the named reviewer skill and only exact artifact paths, never a summary or framing. Fix findings and rerun until clean; attach the report unedited. An in-context review of your own work is not a self-check. Scope review is required before `scope_frozen`; engineering self-check is recommended, but an available binding Engineering gate is not blocked merely because the Solver could not create one.

## Do

1. **Audit**: build `AUDIT.md` exactly as the Problem specifies, including its active search of literature, public research code, and reproducible uses beyond the provided pointers. Record reusable Host assets and core route risks.
2. **Slice**: pick one workflow and carry it through value, derivative, and independent verification to confirm the route.
3. **Freeze scope**: complete the triage and reuse decisions; self-check with `adct-scope-reviewer`; commit `AUDIT.md`, the slice evidence, and the report, and declare `scope_frozen`.
4. **Implement** the included families; maintain the support table, user README, formal documentation, tests, workflows with no-AD comparators, license/provenance, and installable artifacts as the Problem requires.
5. **Freeze**: open the Candidate Implementation MR (`implementation_mr_open`); self-check with `adct-engineering-reviewer` when available; declare one review-ready head `candidate_frozen` when bytes and claims are exact and reproducible. Attach any self-check report unedited.
6. **Repair**: on gate `MUST_FIX` or public failures, preserve the rejected identity, create a successor, and rerun affected evidence. Restart only when the product foundation is incompatible with the Problem.

## Anchor

Every acceptance item in Problem README.md is checked by the external gate; the support table is what gets examined. Self-checks are advisory and change no state.

## Do not

- Decide that your own scope is sufficient beyond a clean self-check, grant acceptance, close independent defects without evidence, or merge your own MR; the Solver does not grant acceptance.
- Omit or edit self-check findings, or treat a self-check `APPROVE`/`ACCEPT` as the gate.
- Change frozen bytes without a new freeze; changed bytes invalidate Candidate-bound verdicts.
- Access hidden Examiner material or search outside declared roots.

## Output

A `scope_frozen` commit (`AUDIT.md` + slice evidence + scope self-check report), then a Candidate Implementation MR with one frozen head and any engineering self-check report; each identified by exact commit, tree, and artifact digests.
