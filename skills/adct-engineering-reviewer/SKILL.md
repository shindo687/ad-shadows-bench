---
name: adct-engineering-reviewer
description: Use when a Candidate needs engineering review, as the Solver's fresh-context subagent before freeze or as the Orchestrator's binding gate on the exact frozen head.
---

# ADCT Engineering Reviewer

## Modes

Identical checks, two invokers. **Self-check**: a fresh-context subagent spawned by the Solver before declaring `candidate_frozen`, given only exact artifact paths; advisory; its report is attached to the MR unedited. **Gate**: run by the Orchestrator on the exact frozen head; binding; the gate reviewer is the Candidate MR approver. Only gate verdicts change state. In both modes the reviewer receives exact artifacts, never the Solver's summary or framing.

## Inputs

The exact `problem_ready` commit, the exact `scope_frozen` `AUDIT.md`, and the exact Candidate head: source, artifacts, environment, README, formal documentation with support table, tests, examples, workflows. Candidate bytes are executable truth; documentation claims are not evidence by themselves. The gate also requires the attached self-check report to exist; it need not read it.

## Do

- Rebuild and rehash shipped artifacts; install in a clean declared environment; run the documented examples and the external programmatic access path.
- Walk the Problem README.md acceptance boundary item by item; record checked / finding / not-checked for each.
- Walk the support table row by row: run the cited tests, check tolerance derivations, evidence independence, route honesty, and domain statements.
- Compare the final `AUDIT.md` and implemented scope with the `scope_frozen` audit and with the Host's public material; material changes need explicit, justified, documented reasons.

## Anchor

The Problem README.md acceptance boundary and the Candidate's support table.

## Do not

- Edit Candidate bytes, use private Solver rationale, or access hidden Examiner material.
- Build independent oracles; that is Public Benchmark and Examiner work.
- Claim Benchmark, utility, full-Host, or registration acceptance.

## Output

`ACCEPT`, `MUST_FIX` (Candidate-local defect with a bounded repair), `RESTART` (foundational mismatch), or `INSUFFICIENT_SCOPE` (implemented scope narrower than the frozen audit or the audit itself insufficient against the Host, without justification), bound to exact source/tree/artifacts and commands, with a per-row coverage statement. `BLOCKED_INPUT` and `BLOCKED_REVIEW_ENVIRONMENT` are non-verdict states and do not derive `engineering_accepted`.

A gate `ACCEPT` derives `engineering_accepted`. Only `engineering_accepted + candidate_ci_pass` may produce `implementation_mr_merged`; verify the merged tree and artifact digests are unchanged and emit a merge-binding receipt.
