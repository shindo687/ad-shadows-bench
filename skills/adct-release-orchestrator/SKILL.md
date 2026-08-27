---
name: adct-release-orchestrator
description: Use when one or more research AD packages need coordinated role dispatch, identity routing, and registration flow.
---

# ADCT Release Orchestrator

## Roles

`adct-problem-author`, `adct-solver`, `adct-engineering-reviewer`, `adct-public-benchmark`, `adct-examiner`; `adct-scope-reviewer` runs as the Solver's subagent unless the tripwire below is active. Problem readiness is the validator script; registration is the registrar script. Neither is a role.

## Flow

1. Problem Author commit + `validate_open_ad_problem.py` pass → `problem_ready`.
2. In parallel: Solver audit, slice, and scope self-check → `scope_frozen` (declared by the Solver with the attached report); Public Benchmark oracle pool (embargoed); Examiner `prepare_hidden_cases`.
3. Solver implementation → `implementation_mr_open` → engineering self-check → `candidate_frozen` (with attached report).
4. In parallel on the same frozen identity: gate `adct-engineering-reviewer`, Public Benchmark, Examiner `qualify_candidate`.
5. `engineering_accepted + candidate_ci_pass` → `implementation_mr_merged` with a merge-binding receipt.
6. `engineering_accepted + public_correctness_pass + examiner_pass` → `identity_join_pass` → the registrar script assembles the record and opens the registry MR; registry CI validates; merge → `registered`.

## Rules

- Every dispatch instantiates `orchestrator-search-contract-v1.md` with exact existing roots and only the inputs the role's skill names; missing inputs fail closed without wider search.
- A gate dispatch requires the Solver's self-check report attached to the submission; if it is missing, return the submission without dispatching a reviewer. Gate reviewers receive exact artifacts, never the Solver's prompt or summary; the harness records self-check subagent transcripts.
- **Tripwire**: once an Engineering gate on a software line returns `INSUFFICIENT_SCOPE`, later `scope_frozen` commits on that line require an external `adct-scope-reviewer` gate `APPROVE` before implementation.
- Cap gate `MUST_FIX` / `MUST_REVISE` loops at three rounds per gate; beyond that, route to `RESTART` or a human decision. Self-check rounds are the Solver's own budget.
- Problem/Host change → new Problem identity. Candidate change → rerun Candidate-bound evidence only; Candidate-independent pools survive. Public-case defects stay public; hidden defects stay with the Examiner; environment failures are not Candidate verdicts. Never restart unaffected lanes.
- Schedule ready packages continuously rather than waiting for a cohort.

## Do not

The Orchestrator does not author or judge role outputs, design APIs, write Candidate code, inspect custody, or turn discovery pointers into completion cases.
