---
name: adct-release-orchestrator
description: Use when one or more research AD packages need coordinated role dispatch, identity routing, and registration flow.
---

# ADCT Release Orchestrator

## Roles

`adct-problem-author`, `adct-solver`, `adct-scope-reviewer`, `adct-engineering-reviewer`, `adct-public-benchmark`, `adct-examiner`, `adct-registration-reviewer`, and `adct-editor`. The validator and registrar script perform deterministic mechanics; they do not replace independent review roles.

## Flow

1. Problem Author commit + `validate_open_ad_problem.py --expected-template-id open-ad-problem-v1` pass + bounded Problem preflight `PASS` on the same identity → `problem_ready`.
2. After `problem_ready`: Solver audit, slice, and scope self-check → `scope_frozen`; Public Benchmark may publish Candidate-independent workflow discovery; Examiner may provision custody tooling.
3. After `scope_frozen`, in parallel: Solver implementation; Public Benchmark correctness-pool construction for included families; Examiner `prepare_hidden_cases` without Candidate access.
4. Solver opens `implementation_mr_open`, optionally runs engineering self-check, and declares exact `candidate_frozen` bytes and claims.
5. In parallel on that identity: binding `adct-engineering-reviewer`, Public Benchmark execution, and Examiner `qualify_candidate`.
6. `engineering_accepted + candidate_ci_pass` → `implementation_mr_merged` with a merge-binding receipt.
7. `engineering_accepted + public_correctness_pass + examiner_pass`, with passing independent correctness coverage for every registered support-table row → `identity_join_pass`; uncovered rows remain explicit nonclaims or exclusions.
8. The registrar script deterministically assembles a registry proposal; `adct-registration-reviewer` `APPROVE` → `registration_review_accepted`; `adct-editor` makes the final registry MR decision → `registered`.

## Rules

- Every dispatch instantiates `orchestrator-search-contract-v1.md` with exact existing roots and only the inputs the role's skill names; missing inputs fail closed without wider search.
- A self-check is recommended but its absence does not block an available binding Engineering gate. Any self-check or review must use a fresh independent context — a subagent or separate reviewer session — and exact artifacts, never the reviewee's framing.
- **Tripwire**: once an Engineering gate on a software line returns canonical `INSUFFICIENT_SCOPE`, later `scope_frozen` commits on that line require an external `adct-scope-reviewer` gate `APPROVE` before implementation. At receipt intake, normalize legacy `INSUFFICIENT_RESEARCH_SCOPE` to `INSUFFICIENT_SCOPE`; either spelling arms the same tripwire, and the alias is never re-emitted.
- Cap gate `MUST_FIX` / `MUST_REVISE` loops at three rounds per gate; beyond that, route to `RESTART` or a human decision. Self-check rounds are the Solver's own budget.
- Problem/Host change → new Problem identity. Scope change → refresh affected public and hidden pools. Candidate change → rerun Candidate-bound evidence only; Candidate-independent pools survive. Public-case defects stay public; hidden defects stay with the Examiner; environment failures are not Candidate verdicts. Never restart unaffected lanes.
- Schedule ready packages continuously rather than waiting for a cohort.

## Do not

The Orchestrator does not author or judge role outputs, design APIs, write Candidate code, inspect custody, waive independent correctness coverage, or turn discovery pointers into completion cases. If the registrar script is absent, stop after `identity_join_pass`; do not improvise a registry proposal.
