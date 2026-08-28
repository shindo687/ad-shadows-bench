---
name: adct-scope-reviewer
description: Use when a Solver's AUDIT.md and slice evidence need review before scope freeze or after an insufficient-scope finding.
---

# ADCT Scope Reviewer

## Modes

**Default — Solver self-check**: invoked in a fresh independent context, either a subagent or separate reviewer session, with only exact artifact paths; advisory; the Solver iterates until the report is clean and attaches it to the `scope_frozen` commit. **Tripwire — external gate**: after the Orchestrator has armed the tripwire for a software line, it runs this skill externally on the later `scope_frozen` commit, and the verdict is binding. The checks are identical in both modes. The Scope Reviewer does not ingest or normalize Engineering receipts.

## Inputs

The exact `AUDIT.md` and slice evidence, read-only; the exact `problem_ready` commit; the pinned Host checkout. For tripwire mode, the normalized `INSUFFICIENT_SCOPE` tripwire state and exact successor `scope_frozen` identity are supplied by the Orchestrator.

## Do

- Survey the Host's public documentation, test suite, and example structure at capability-family level; list families evident there that are missing from `AUDIT.md`.
- Check that each deferred or unsuitable row has a specific, checkable reason, and that each included row has a kernel–technique match, sources for parameters and observables, and a reuse decision.
- Check that each included row maps to a planned public capability and planned verification or integration evidence. This is a delivery plan, not an API freeze or an implementation-prototype requirement.
- Check that `non_goals` in `problem.toml` are narrow and were not used to skip auditing adjacent families.
- Verify at least one workflow against a direct official, paper, or public-research source and its representative scale. Run the slice; confirm that it demonstrates the chosen route with independent verification rather than a toy.
- Time-box the review; report what was not checked instead of extending. If the required workflow source, scale, or included-row evidence mapping was not checked, the review cannot return `APPROVE`.

## Anchor

The audit section and scope-sufficiency rule of Problem README.md; the Host's own public material is the completeness reference.

## Do not

- Use private chat or unstated Solver rationale; accept a summary in place of the artifacts.
- Impose an interface count, full Host coverage, a preferred language or route, or API signatures.
- Implement, approve the Candidate MR, or judge the final implementation.

## Output

`APPROVE`, `MUST_REVISE` with a primary reason (`scope_insufficient`, `audit_incomplete`, `route_unjustified`, `slice_inconclusive`), or `BLOCKED_INPUT`, bound to the exact commit. A self-check verdict is advisory and changes no state; a tripwire gate `APPROVE` is required before the Solver may proceed. Neither proves implementation correctness or makes the audit immutable; the role ends with its verdict.
