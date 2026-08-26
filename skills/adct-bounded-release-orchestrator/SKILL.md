---
name: adct-bounded-release-orchestrator
description: Use when a scientific AD package may qualify a declared host subset for the bounded public release campaign.
---

# ADCT Bounded Release Orchestrator

## Purpose

Produce a bounded Candidate beside a collaborator workflow without replacing
route-open or full-package qualification. Follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1.md)
without strict-skill state.

**REQUIRED SEARCH CONTRACT:** Use
[`orchestrator-search-contract-v1.md`](../../templates/orchestrator-search-contract-v1.md).

v1.1 uses `docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md`.

## Authority and scope

Start from a candidate-independent per-package Lean Problem Repo, never the
Candidate repository or a benchmark result branch. An upstream strict Task is
optional; RELEASE_SCOPE itself is the lean frozen Task. A ten-workflow pool is
not a prerequisite to scope freeze.

Use a canonical HTTPS repository URI: lowercase host, no aliases or port,
userinfo, query, fragment, dot segments, trailing slash, or percent encoding;
the path must end in `.git`. Use no network lookup.

Scope is not a workflow-minimal interface set and has no fixed interface count.
An evidence-budgeted eligibility preflight inventories every relevant public
numerical family and runs a host-value first pass. Include all interfaces that
pass capability, continuous-WRT, semantics/domain/topology, value, oracle, route,
and scientific-use checks. Budget bounds investigation, not eligibility; budget
exhaustion alone means `deferred` or `feasibility_unknown`, never `out_of_scope`.
Only affirmative evidence supports `out_of_scope`. Later versions may promote
deferrals; give concise reasons. No maximal coverage proof.

Before Candidate construction, a fresh read-only Reviewer assesses **scientific
scope adequacy**: reconstruct the host-wide denominator; identify primary
scientific capability families; challenge high-impact continuous deferrals;
detect aliases and facades. Return `MUST_EXPAND` for an omitted feasible core
family and `MUST_FIX` for wrong semantics/evidence. No fixed coverage ratio,
interface count, or maximal coverage proof.

The Candidate author cannot access protected tests or Examiner material.

## Workflow

1. **Explore and prototype.** Screen interfaces, oracles, feasibility, seeds,
   and optional workflows. Prototypes are not release evidence.
2. **Freeze and review RELEASE_SCOPE.** Bind Problem Repo commit/tree, scope
   digest, interface semantics, seeds, and optional Task.
   `workflow_pool_identity` is forbidden. Run the verifier below, then require
   scope-review `ACCEPT`; `MUST_FIX` or `MUST_EXPAND` returns to exploration.
3. **Start parallel lanes.** Candidate construction may start after scope
   freeze. Workflow collaborators may start before final scope from pinned host
   callables and capability seeds without release interface IDs; workflow
   discovery is not blocked by Problem Repo completion. After freeze, the
   orchestrator maps accepted workflow records to exported interface IDs. Spawn
   a separate workflow author when fewer than ten runnable workflows exist.
   Discover from official examples and documentation, then direct papers and
   author code. When that coverage is sparse and `bohrium-lkm` is available,
   use it as noncanonical discovery.
   Confirm each retained workflow through a direct paper or official source and
   a minimal public host runtime probe. If LKM is unavailable or returns no
   result, record that status and continue with direct public search. There is
   no query quota, and this path adds no new workflow schema or DSL.
4. **Build once.** Build one final Candidate artifact; bind source commit/tree,
   durable locator, and digest. Changed bytes form a new identity.
5. **Run public CI.** Test the exact artifact's install/import, surface,
   packaging, public correctness, and workflow execution. Failure cannot be waived.
6. **Freeze the candidate-independent workflow pool.** Require at least ten
   runnable paired workflows. Workflow-only changes do not invalidate scope;
   a workflow revealing a needed interface or semantic change returns to
   exploration. The final benchmark pool binds the frozen scope through
   `release_tuple_sha256`. Problem Repo and pool source must have distinct
   canonical repository identities before any Candidate timing.
7. **Run the paired gate.** Each same-model workflow has at least seven warmed
   paired repetitions and inline `[ad_seconds, no_ad_seconds]` samples. Recompute
   medians and require scientific equivalence plus `speedup > 1` for every case.
8. **Delegate fresh Engineering Review.** Without Candidate reasoning, the
   fresh Engineering Reviewer rebuilds and attacks the frozen tuple's fidelity
   and fairness.
9. On review pass, hand the exact tuple to `adct-lean-release-examiner`. Missing
   evidence, mismatch, or non-pass must fail closed. Editor/register is later.

`candidate_tuple_sha256` binds scope plus Candidate artifact;
`release_tuple_sha256` adds the pool. Public CI binds the Candidate tuple; later
public evidence binds the release tuple. Editor/register validates the final
record and materialized public receipts with the fixed canonical schema:

```text
python tools/verify_bounded_scope_registration_v1.py RELEASE_SCOPE.json \
  --receipt-manifest PUBLIC_RECEIPTS.json
```

Do not claim Examiner pass, registration, full-host coverage, or external
acceptance. No attempt ledger, multi-seal custody, maximal-coverage proof, or
Docker attestation chain is required.
