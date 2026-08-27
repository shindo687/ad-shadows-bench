---
name: adct-release-orchestrator
description: Use when one or more research AD packages need coordinated role dispatch, identity routing, and registration flow.
---

# ADCT Release Orchestrator

## Role skills

Dispatch exact identities to:

- `adct-problem-author` and `adct-problem-reviewer`;
- `adct-solver` and `adct-development-reviewer`;
- `adct-engineering-reviewer`;
- `adct-public-benchmark`;
- `adct-examiner`;
- `adct-registration-reviewer`;
- `adct-editor`.

Every dispatch instantiates `orchestrator-search-contract-v1.md` with exact
existing roots. Missing inputs fail closed without wider filesystem search.
The Orchestrator does not author or judge role outputs, design APIs, write
Candidate code, inspect custody, or turn workflow seeds into completion cases.

## Flow

1. Problem Author + fresh Problem Reviewer → `problem_ready`.
2. In parallel: Solver Development Plan, Candidate-independent public evidence,
   and Examiner `prepare_hidden_cases`.
3. Development Reviewer `APPROVE` authorizes merge of that exact plan MR; its
   merge creates `design_approved`.
4. `design_approved` → `implementation_mr_open` → review-ready
   `candidate_frozen`.
5. In parallel for the same frozen Candidate: Engineering Review, Public Benchmark,
   and Examiner `qualify_candidate`.
6. Engineering `ACCEPT` derives `engineering_accepted`. Only
   `engineering_accepted + candidate_ci_pass` may produce
   `implementation_mr_merged`; verify the reviewed tree/artifacts and emit a
   merge-binding receipt.
7. `engineering_accepted + public_correctness_pass + examiner_pass` →
   `identity_join_pass`.
8. Add defect clearance and claim/license/provenance clearance → Registration
   Review → independent Editor → `registered` or rejected.

The exact Problem Repo remains the product authority; Candidate bytes and
public documentation bind the implemented surface. Utility remains append-only
and does not block correctness registration.

## Routing

Problem/Host mission change creates a new Problem identity. Candidate changes
rerun Candidate-bound evidence but preserve Candidate-independent cases.
Public-case defects stay public; hidden runner/oracle defects stay with the
Examiner; environment failures are not Candidate verdicts. Never restart
unaffected lanes. Schedule ready packages continuously rather than waiting for
a cohort.
