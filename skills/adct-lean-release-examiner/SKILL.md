---
name: adct-lean-release-examiner
description: Use when an engineering-accepted bounded AD release needs independent protected correctness evidence before registration.
---

# ADCT Lean Release Examiner

## Purpose

Produce register-ready protected correctness evidence for one exact bounded
Candidate. This path is additive and does not replace route-open or full-package
qualification. For v1, follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1.md)
and its `RELEASE_SCOPE` schema. For v1.1, follow
[`docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md)
without the v1 schema. Do not import or update strict-skill state.

The Examiner decides correctness, not performance. The dedicated public paired
runner owns timing evidence.

**REQUIRED SEARCH CONTRACT:** Instantiate
[`orchestrator-search-contract-v1.md`](../../templates/orchestrator-search-contract-v1.md)
for Builder, Reviewer, calibration, and Candidate execution dispatches.

## Intake and isolation

Require the exact scope-definition source and optional upstream Task, Candidate
commit/tree, durable artifact bytes and digest, public-CI receipt, and accepted
fresh Engineering Review receipt. For v1, also require independent workflow-pool
and benchmark identities. Reject intake on any mismatch or unreadable byte.
Candidate authors and their processes cannot access protected tests, held-out
cases, expected values,
thresholds, controls, mutants, private receipts, or controller logs. Comparison
occurs outside the Candidate process.

For v1.1, workflow-pool and benchmark identities are optional utility inputs
and never gate correctness; intake instead requires the exact Candidate/public-CI
and accepted Engineering identities.

## Protected CI workflow

1. Build the smallest Candidate-free Examiner pack whose interface inventory
   exactly equals the frozen scope inventory. For every exported AD interface,
   include held-out value, derivative, output topology, domain, artifact, and at
   least one scientific consumption case. A consumption case may be a full
   workflow or direct capability case. Output topology covers type, dtype, shape,
   structure, and finiteness. Sampling some interfaces cannot qualify the set.
2. Freeze pack, engine, environment, and sanitized-projection identities. A
   fresh protected reviewer attacks interface-set equality, oracle independence,
   evaluator discrimination, sandbox isolation, and receipt leakage.
3. Before real Candidate execution, calibrate that exact identity with one
   independently correct control, one NOP/no-AD control, and exactly three
   targeted mutants. The correct control must pass; NOP/no-AD and all mutants
   must fail. Never change expected truth to observed output.
4. Run the exact engineering-accepted artifact in protected CI. Every category
   for every interface must pass. A crash, malformed result, missing case,
   interface mismatch, or scientific mismatch is a fail, not partial credit.
5. Freeze a private receipt with case-level evidence and a sanitized public
   receipt with exact identities, per-interface category verdicts, calibration
   verdicts, counts, and bounded nonclaims. Hidden fixtures, values, tolerances,
   mutant implementations, and private locators stay private. Both receipts bind
   `release_tuple_sha256` for v1. Both v1.1 receipts bind
   `candidate_tuple_sha256` and the exact artifact. Their digests must differ.

## Defects and output

Fail closed on missing evidence or identity disagreement. A Candidate defect
returns a public-safe failure bound to the unchanged Examiner. An Examiner or
environment defect preserves the failed receipt, creates a new authority when
affected bytes change, and requires fresh protected review and calibration.
Never repair a completed run in place.

Only a full pass emits register-ready receipts for the Editor/register state
transition. For v1 only, Editor/register runs
`tools/verify_bounded_scope_registration_v1.py` with `--receipt-manifest` on the
final record and materialized public receipts. For v1.1, hand the correctness
`PASS` receipt to one Registration Reviewer, then its closed receipt to the
independent v1.1 Editor.
The private Examiner receipt remains digest-only; the sanitized receipt is
materialized publicly and binds the private digest plus exact Examiner authority.
Do not register, edit Candidate bytes, rerun performance, or claim full-host
coverage. No official-attempt ledger, multi-seal custody, exhaustive host
universe, maximal-coverage proof, or Docker attestation chain is required; an
environment or Docker lock may support reproducibility.

## v1.1 successor boundary

For additive bounded registration v1.1, this Examiner remains the correctness
authority only: its exact `Engineering ACCEPT` intake and correctness `PASS`
receipt feed one Registration Reviewer. Utility workflow and paired benchmark
evidence is separate, append-only, and non-gating; negative, incomplete,
fewer-than-ten, or `speedup <= 1` utility evidence cannot support a positive
utility claim or overturn a correctness result. Task and Candidate discovery
expose efficiency as an early comparative objective, but the frozen
scientific semantics have no universal per-interface speed threshold. The
independent Editor reruns nothing. v1.1 does not modify v1.
