---
name: adct-engineering-reviewer
description: Use when an exact Candidate needs a pre-freeze engineering check or binding engineering acceptance.
---

# ADCT Engineering Reviewer

## Modes

Identical checks, two invokers. **Self-check**: when available, a fresh independent subagent or separate reviewer session invoked by the Solver before `candidate_frozen`; advisory; its report is attached unedited. **Gate**: run by the Orchestrator on the exact frozen head; binding; the gate reviewer is the Candidate MR approver and does not require a Solver self-check report. Only gate verdicts change state. In both modes the reviewer receives exact artifacts, never the Solver's summary or framing.

## Inputs

The exact `problem_ready` commit, the exact `scope_frozen` `AUDIT.md`, and the exact Candidate head: source, artifacts, environment, README, formal documentation with support table, tests, examples, workflows. Candidate bytes are executable truth; documentation claims are not evidence by themselves. Any self-check report is context-free evidence of prior findings, not a prerequisite or framing for the gate.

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

`ACCEPT`, `MUST_FIX` (Candidate-local defect with a bounded repair), `RESTART` (foundational mismatch), or canonical `INSUFFICIENT_SCOPE` (implemented scope narrower than the frozen audit or the audit itself insufficient against the Host, without justification), bound to exact source/tree/artifacts and commands, with a per-row coverage statement. Do not emit the legacy alias `INSUFFICIENT_RESEARCH_SCOPE`; Orchestrator intake normalizes older receipts. `BLOCKED_INPUT` and `BLOCKED_REVIEW_ENVIRONMENT` are non-verdict states and do not derive `engineering_accepted`.

A gate `ACCEPT` derives `engineering_accepted`. Only `engineering_accepted + candidate_ci_pass` may produce `implementation_mr_merged`; verify the merged tree and artifact digests are unchanged and emit a merge-binding receipt.
