---
name: adct-bounded-release-orchestrator
description: Use when a scientific AD package may qualify a declared host subset for the bounded public release campaign.
---

# ADCT Bounded Release Orchestrator

## Purpose

Produce one engineering-accepted bounded Candidate tuple while an independent
collaborator workflow lane builds its later pool. This path is additive and does
not replace route-open or full-package qualification. Follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1.md)
and its `RELEASE_SCOPE` schema; do not import or update strict-skill state.

## Inputs and role boundary

Start from an exact scope-definition source identity. Select scope from a bounded
host API/scientific-semantic audit, independent oracle/domain/output-topology
evidence, feasibility prototypes, scientific-value/use-case seeds, and optional
existing workflows. A complete ten-workflow pool is not a prerequisite to scope
freeze. An upstream strict Task is optional. RELEASE_SCOPE itself is the lean
frozen Task when no full Task exists.

Keep the Candidate author away from protected tests, held-out truth,
calibration controls, mutants, private receipts, and Examiner logs. Public
workflows and public CI remain visible.

## Workflow

1. **Explore and prototype.** Screen public interfaces against the host audit,
   independent oracles, domains, topology, feasibility, value seeds, and any
   optional workflows. Record gaps. Prototype bytes and timings are not release
   evidence.
2. **Freeze `RELEASE_SCOPE`.** Materialize a schema-valid `scope_frozen`
   projection binding the scope-definition repository/commit/tree, declared
   scope digest, complete exported-interface semantics, lightweight scientific
   consumption seeds, and optional upstream strict Task. Public re-exports count.
   `workflow_pool_identity` is forbidden here. Run
   `tools/verify_bounded_scope_registration_v1.py` on the frozen projection.
3. **Start parallel lanes.** Candidate construction may start after scope freeze.
   In parallel, collaborators author candidate-independent workflows. If fewer
   than ten runnable workflows exist, spawn a separate workflow author. The
   workflow author cannot edit Candidate bytes or grant acceptance.
4. **Build once.** Build and optimize one final Candidate artifact. Bind source
   commit/tree and a durable immutable artifact locator and digest. A byte change
   creates a new Candidate identity.
5. **Run public CI.** Test install/import, declared surface, packaging, public
   correctness, and workflow executability on the exact artifact. Failure
   routes to a new artifact; it cannot be waived.
6. **Freeze the candidate-independent workflow pool.** Freeze its exact identity
   only after it contains at least ten runnable paired workflows. Workflow-pool
   changes do not invalidate scope when exported interface semantics stay fixed;
   a workflow revealing a needed interface or semantic change returns to
   exploration.
7. **Run the paired campaign gate.** On a dedicated runner, execute at least ten
   distinct same-model AD versus no-AD scientific workflows. For each, bind at
   least seven warmed paired repetitions and inline ordered samples. Every pair
   is `[ad_seconds, no_ad_seconds]`; digest-only timing evidence is insufficient.
   Recompute both medians and speedup, gate scientific equivalence separately,
   and require `speedup > 1` for every workflow. Bind exact pool, runner,
   environment, machine, artifact, and receipt identities. Campaign size is
   context, never a register cap or ordinal.
8. **Delegate fresh Engineering Review.** Give a fresh Engineering Reviewer the
   frozen public tuple without Candidate reasoning. Require independent rebuild,
   durable-byte rehash, scope-fidelity and fairness attacks, and a closed
   receipt. The orchestrator and Candidate author cannot accept their work.
9. On review pass, hand the exact tuple to `adct-lean-release-examiner`. On any
   missing identity, mismatch, or non-pass verdict, fail closed. Editor/register
   occurs only after protected Examiner evidence and is outside this skill.

`candidate_tuple_sha256` binds the frozen scope and exact Candidate artifact.
`release_tuple_sha256` adds the frozen workflow pool. Public CI binds the
candidate tuple; benchmark and Engineering Review bind the release tuple. The
later Examiner and Editor bind that same release tuple. Editor/register must run
the validator on the final record plus materialized public receipts:

```text
python tools/verify_bounded_scope_registration_v1.py RELEASE_SCOPE.json \
  --receipt-manifest PUBLIC_RECEIPTS.json
```

The repository canonical schema is fixed; no schema override is accepted.

## Output

Return exact scope-definition source, optional upstream Task, Candidate source
and artifact, public-CI, pool, benchmark, and Engineering Review identities plus
explicit bounded nonclaims.
Do not claim Examiner pass, registration, full-host coverage, or acceptance by
an external reviewer. No attempt ledger, multi-seal custody, maximal-coverage
proof, or Docker attestation chain is required; an environment lock is optional.
