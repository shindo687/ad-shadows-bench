---
name: adct-bounded-release-orchestrator
description: Use when a scientific AD package may qualify a declared host subset for the bounded public release campaign.
---

# ADCT Bounded Release Orchestrator

## Purpose

Produce one engineering-accepted bounded Candidate tuple from an independent
workflow pool. This path is additive and does not replace route-open or
full-package qualification. Follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1.md)
and its `RELEASE_SCOPE` schema; do not import or update strict-skill state.

## Inputs and role boundary

Start from an exact scope-definition source identity plus a candidate-independent
collaborator workflow and benchmark pool. An upstream strict Task is optional.
RELEASE_SCOPE itself is the lean frozen Task when no full Task exists. Pool
entries define pinned scientific models, AD products, no-AD arms, equivalence
gates, domains, fairness, and provenance without Candidate source or observed
outputs. If fewer than at least ten eligible workflows exist, spawn a separate
workflow author before scope freeze. The workflow author cannot edit Candidate
bytes or grant acceptance.

Keep the Candidate author away from protected tests, held-out truth,
calibration controls, mutants, private receipts, and Examiner logs. Public
workflows and public CI remain visible.

## Workflow

1. **Explore and prototype.** Screen public interfaces and run disposable
   prototypes against the independent pool. Record gaps. Prototype bytes and
   timings are never release evidence.
2. **Freeze `RELEASE_SCOPE`.** Materialize a schema-valid `scope_frozen`
   projection binding the scope-definition repository/commit/tree, declared
   scope digest, included public modules, boundary rule, complete exported AD
   interface inventory, independent pool, and optional upstream strict Task.
   Public re-exports count. Later records append evidence without changing this
   projection. Any authority, pool, or interface change returns to exploration.
3. **Build once.** From the frozen scope, build and optimize one final Candidate
   artifact. Bind source commit/tree and a durable immutable artifact locator
   and digest. A byte change creates a new Candidate identity.
4. **Run public CI.** Test install/import, declared surface, packaging, public
   correctness, and workflow executability on the exact artifact. Failure
   routes to a new artifact; it cannot be waived.
5. **Run the paired campaign gate.** On a dedicated runner, execute at least ten
   distinct same-model AD versus no-AD scientific workflows. For each, bind at
   least seven warmed paired repetitions, median aggregation, and either inline
   samples or a raw-sample receipt digest. Recompute both medians and speedup,
   gate scientific equivalence separately, and require `speedup > 1` for every
   workflow. Bind exact pool, runner, environment, machine, artifact, and receipt
   identities. Campaign size is context, never a register cap or ordinal.
6. **Delegate fresh Engineering Review.** Give a fresh Engineering Reviewer the
   frozen public tuple without Candidate reasoning. Require independent rebuild,
   durable-byte rehash, scope-fidelity and fairness attacks, and a closed
   receipt. The orchestrator and Candidate author cannot accept their work.
7. On review pass, hand the exact tuple to `adct-lean-release-examiner`. On any
   missing identity, mismatch, or non-pass verdict, fail closed. Editor/register
   occurs only after protected Examiner evidence and is outside this skill.

## Output

Return exact scope-definition source, optional upstream Task, Candidate source
and artifact, public-CI, pool, benchmark, and Engineering Review identities plus
explicit bounded nonclaims.
Do not claim Examiner pass, registration, full-host coverage, or acceptance by
an external reviewer. No attempt ledger, multi-seal custody, maximal-coverage
proof, or Docker attestation chain is required; an environment lock is optional.
