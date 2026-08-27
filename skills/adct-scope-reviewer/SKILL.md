---
name: adct-scope-reviewer
description: Use when a Solver's AUDIT.md and slice evidence need review before scope freeze or after an insufficient-scope finding.
---

# ADCT Scope Reviewer

## Modes

**Default — Solver self-check**: invoked in a fresh independent context, either a subagent or separate reviewer session, with only exact artifact paths; advisory; the Solver iterates until the report is clean and attaches it to the `scope_frozen` commit. **Tripwire — external gate**: after an Engineering gate on the same software line has returned `INSUFFICIENT_SCOPE`, the Orchestrator runs this skill externally on later `scope_frozen` commits of that line, and its verdict is binding. The checks are identical in both modes.

## Inputs

The exact `AUDIT.md` and slice evidence, read-only; the exact `problem_ready` commit; the pinned Host checkout.

## Do

- Survey the Host's public documentation, test suite, and example structure at capability-family level; list families evident there that are missing from `AUDIT.md`.
- Check that each deferred or unsuitable row has a specific, checkable reason, and that each included row has a kernel–technique match, sources for parameters and observables, and a reuse decision.
- Check that `non_goals` in `problem.toml` are narrow and were not used to skip auditing adjacent families.
- Run the slice; confirm it demonstrates the chosen route with independent verification rather than a toy.
- Time-box the review; report what was not checked instead of extending.

## Anchor

The audit section and scope-sufficiency rule of Problem README.md; the Host's own public material is the completeness reference.

## Do not

- Use private chat or unstated Solver rationale; accept a summary in place of the artifacts.
- Impose an interface count, full Host coverage, a preferred language or route, or API signatures.
- Implement, approve the Candidate MR, or judge the final implementation.

## Output

`APPROVE`, `MUST_REVISE` with a primary reason (`scope_insufficient`, `audit_incomplete`, `route_unjustified`, `slice_inconclusive`), or `BLOCKED_INPUT`, bound to the exact commit. A self-check verdict is advisory and changes no state; a tripwire gate `APPROVE` is required before the Solver may proceed. Neither proves implementation correctness or makes the audit immutable; the role ends with its verdict.
