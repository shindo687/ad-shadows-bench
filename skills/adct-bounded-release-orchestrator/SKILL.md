---
name: adct-bounded-release-orchestrator
description: Use when a scientific AD package may qualify a declared host subset for the bounded public release campaign.
---

# ADCT Bounded Release Orchestrator

## Purpose

Produce one engineering-accepted bounded Candidate tuple while an independent
collaborator workflow lane builds the later pool. This additive path does not
replace route-open or full-package qualification. Follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1.md)
without importing strict-skill state.

## Authority and scope

Start from a candidate-independent per-package Lean Problem Repo with
`authority_role=candidate_independent_problem_repo`, never the Candidate
repository or a benchmark result branch. An upstream strict Task is optional;
RELEASE_SCOPE itself is the lean frozen Task otherwise. A ten-workflow pool is
not a prerequisite to scope freeze.

Use one canonical HTTPS repository URI: lowercase host, no port/userinfo/query/
fragment, normalized non-percent-encoded path without dot segments or trailing
slash, and the path must end in `.git`. Reject aliases; use no network lookup.

Scope is not a workflow-minimal interface set and has no fixed interface count.
Use an evidence-budgeted eligibility preflight: give every relevant public
numerical interface family an inventory and host-value first pass, then include
all interfaces that pass host numerical capability, continuous WRT, complete
semantics/domain/topology, executable value, independent oracle, feasible AD
route, and scientific use or capability seed. The budget bounds investigation,
not eligibility or scientific value. Budget exhaustion alone records an
unresolved item as `deferred` or `feasibility_unknown`, never `out_of_scope`;
only affirmative semantic or scientific evidence supports `out_of_scope`.
Later scope versions may promote deferred items. Give every disposition a
concise reason; no maximal coverage proof.

The Candidate author cannot access protected tests, held-out truth, controls,
mutants, private receipts, or Examiner logs.

## Workflow

1. **Explore and prototype.** Screen public interfaces using the host audit,
   independent oracles, feasibility, value seeds, and optional workflows.
   Prototype bytes and timings are not release evidence.
2. **Freeze RELEASE_SCOPE.** Bind the Problem Repo commit/tree, scope digest,
   complete exported-interface semantics, consumption seeds, and optional Task.
   `workflow_pool_identity` is forbidden. Run
   `tools/verify_bounded_scope_registration_v1.py` on this projection.
3. **Start parallel lanes.** Candidate construction may start after scope
   freeze. Workflow collaborators may start before final scope from pinned host
   callables and capability seeds without release interface IDs; workflow
   discovery is not blocked by Problem Repo completion. After freeze, the
   orchestrator maps accepted workflow records to exported interface IDs. Spawn
   a separate workflow author when fewer than ten runnable workflows exist.
   Discover from official examples and documentation, then direct papers and
   author code. When that coverage is sparse and `bohrium-lkm` is available,
   use it as noncanonical discovery; MatrixLab/LCM is optional enrichment.
   Confirm each retained workflow through a direct paper or official source and
   a minimal public host runtime probe. If LKM is unavailable or returns no
   result, record that status and continue with direct public search. There is
   no query quota, and this path adds no new workflow schema or DSL.
4. **Build once.** Build and optimize one final Candidate artifact. Bind its
   source commit/tree, durable immutable locator, and digest. Changed bytes form
   a new identity.
5. **Run public CI.** Test install/import, declared surface, packaging, public
   correctness, and workflow execution on the exact artifact. Failure cannot be
   waived.
6. **Freeze the candidate-independent workflow pool.** Require at least ten
   runnable paired workflows. Workflow-only changes do not invalidate scope;
   a workflow revealing a needed interface or semantic change returns to
   exploration. The final benchmark pool binds the frozen scope through
   `release_tuple_sha256`.
7. **Run the paired gate.** Each same-model workflow has at least seven warmed
   paired repetitions and inline `[ad_seconds, no_ad_seconds]` samples. Recompute
   medians and require scientific equivalence plus `speedup > 1` for every case.
8. **Delegate fresh Engineering Review.** The fresh Engineering Reviewer gets
   the frozen public tuple without Candidate reasoning and independently
   rebuilds, rehashes, and attacks scope fidelity and benchmark fairness.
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
