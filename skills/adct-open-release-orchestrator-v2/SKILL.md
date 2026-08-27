---
name: adct-open-release-orchestrator-v2
description: Use when one or more open-design research AD packages need coordinated Problem, Candidate, evaluation, and registration work.
---

# ADCT Open Release Orchestrator v2

## Authority

Read `docs/OPEN_DESIGN_RELEASE_V2.md`. Use
`adct-lean-problem-author-v2`, `adct-open-design-candidate-v2`, and
`adct-lean-examiner-v2` for their roles. Every dispatch instantiates
`templates/orchestrator-search-contract-v1.md` with exact existing roots;
missing inputs fail closed without wider filesystem search.

The orchestrator coordinates identities and states. It does not design API,
write Candidate code, inspect custody, judge its own work, or turn workflow
seeds into completion cases.

For each new software line, use stable repositories named
`<software>-ad-problem` and `<software>-ad-package`. Do not append pipeline
generations or provisional labels such as `-v1`, `-v2`, `-bootstrap`, or
`-research-vN`; record workflow/schema versions in committed metadata and
receipts instead. The Solver still owns the package's semantic version and
installed/imported name.

## Flow

1. Problem Author and fresh Problem Reviewer produce one exact `problem_ready`
   four-file commit.
2. Start three independent preparations immediately:
   - the Solver performs research and feasibility analysis, using an optional bounded probe
     only for an unresolved central risk, then opens a Candidate Repo Development Plan MR;
     a Development Reviewer approves the plan and its role
     then ends;
   - Lean Examiner runs `prepare_hidden_cases` in authorized custody;
   - public contributors grow Host workflows, independent oracles, no-AD
     baselines, scaling plans, and benchmark cases without Candidate API.
3. After plan approval, the Solver implements, tests, profiles, and opens a
   Candidate Repo Implementation MR. `candidate_frozen` binds its exact source,
   artifact, environment, README,
   DEVELOPMENT, public tests, and examples. Candidate interface authority
   begins here; optional Candidate-authored machine metadata is not acceptance.
4. Run in parallel against that identity:
   - fresh Engineering Review, which independently emits a Candidate-bound
     `SURFACE_INVENTORY.json` before its final verdict;
   - Public Benchmark correctness through a thin post-freeze Adapter;
   - Lean Examiner `qualify_candidate`.
5. Fresh Engineering Reviewer is the Candidate MR approver. Candidate CI and
   resolved blocking discussions also gate merge. Public Benchmark and Lean
   Examiner are not Candidate MR approvers; pending or invalid qualification
   does not block merge of an Engineering-accepted identity.
6. `identity_join_pass` requires `engineering_accepted`,
   `public_correctness_pass`, and `examiner_pass` for the same Candidate.
   Registration eligibility additionally requires
   `candidate_defect_clearance_pass` and
   `claims_license_provenance_pass`.
7. Open a Registry Repo Registration MR. One Registration Reviewer verifies
   exact bindings, issue clearance, license, provenance, public capability
   claims, and nonclaims. An independent Editor appends `registered` or rejects;
   neither reruns upstream work. Registration Reviewer and Editor act only in the Registry.

Public workflow and utility work may continue throughout. Negative, partial, or
absent utility remains visible; utility never blocks correctness registration.

`candidate_defect_clearance_pass` means there are no open blocking Candidate defects
for the exact identity. A closed issue needs resolution evidence bound
to the applicable identity; Solver closing an issue is not verification.
Duplicate or non-Candidate resolutions retain their independent evidence, and
a fixed defect registers only the verified successor identity.

## Failure routing and invalidation

- incoherent mission or Host authority → Problem Author, then a new Problem
  identity and all dependent work;
- Candidate/API/artifact defect → Solver repair, new Candidate freeze, and fresh
  Candidate-bound review/benchmark/qualification;
- public case, Adapter, or oracle defect → public maintainer; preserve Candidate
  and unrelated results;
- hidden case, Adapter, oracle, or runner defect → Examiner owner and new
  affected identity; preserve Candidate and public evidence;
- missing execution environment → blocked lane, not a correctness verdict;
- unsupported public claim → narrow the claim and repeat only claim binding when
  executable identities are unchanged.

Public or Examiner findings that indicate a Candidate defect create a
Candidate-repository issue. A blocking defect prevents Registry eligibility,
not Candidate MR merge by itself; repair creates a successor identity and
reruns only affected Candidate-bound evidence.

Never restart unaffected lanes. Ordinary design, route, workflow selection, and bounded repair do not require owner decisions; escalate only contradictory
mission, missing authority, external permission, or true mission expansion.

Before spending more repair cycles on a Candidate that predates this flow,
classify its foundational product direction as `retain`, `repairable`, or
`restart_recommended`. Prefer bounded repair for local defects. Use restart
only when the foundational product direction conflicts with the current Host,
JAX-compatible-delivery, research-use, or testing contract and repair would
amount to an opaque rewrite. Always preserve the old Candidate and its evidence;
the restart follows the current Problem identity and a new Solver-authored
Development Plan identity rather than mutating history. Only a changed mission
or Host pin creates a new Problem authority. This triage does not invalidate
Candidate-independent workflow or benchmark assets.

## Scaling

Repeat this same per-package state machine independently. Schedule any ready
lane on available resources; register packages continuously rather than waiting
for a batch. Do not add fixed interface/workflow quotas, central role cells,
universal retry counts, or extra readiness axes. Every blocked package reports
the exact missing input, owner, and next executable action.
