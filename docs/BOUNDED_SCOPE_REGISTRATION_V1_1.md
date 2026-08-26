# Bounded-Scope Registration v1.1

Document role: normative additive successor to bounded-scope registration v1.
Status: proposed. This document does not modify v1, route-open v0.4/v1.0, or
full-package qualification.

## 1. Two lanes, one registration claim

The v1.1 core correctness lane is:

`bounded Problem/Task authority -> exact Candidate artifact and public CI ->
Engineering ACCEPT -> Lean Examiner correctness PASS -> one Registration
Reviewer -> independent Editor -> registered`.

The utility lane is independent and append-only:

`workflow pool -> paired benchmark -> utility review -> evidence/showcase
decision`.

Utility may run before or after registration and may grow later. Utility
evidence is never deleted or summarized away. Negative, incomplete, fewer than
ten, or any `speedup <= 1` result is retained as non-positive evidence and
cannot support a positive utility claim. It never blocks a core correctness
registration. A positive utility decision requires a complete paired result,
at least ten runnable workflows, scientific equivalence for each workflow, and
`speedup > 1` for each workflow; this is a utility claim boundary, not a core
registration gate.

## 2. Early efficiency objective

Task and Candidate discovery expose scientific efficiency as an early result
objective and expose a comparative metric (AD/no-AD, including speedup when a
paired measurement is available). An Agent may use that objective to design
for scientific usefulness. No universal per-interface speed threshold is
required; frozen correctness and interface eligibility remain independent of
timing.

The v1.1 utility benchmark uses paired same-model measurements, warmed arms,
recomputable medians, and explicit `[ad_seconds, no_ad_seconds]` ordering when
those measurements are available. A missing or partial measurement is reported
as incomplete rather than converted into a pass.

## 3. Thin executable Task waist

Before scope `ACCEPT`, the Problem/Task ships one **Task-owned executable
consumer harness**. It freezes exact entry IDs, required products, WRT order,
output shape/dtype, and public error categories, then makes actual public calls
through the primary-ecosystem research API and uniform Python facade. Protocol
presence alone is insufficient. This is a bounded call contract, not a second
scientific implementation, workflow benchmark, route selector, or exhaustive
host-API mirror.

Topology and cardinality are fixed within one prepared state but may vary
across prepared states. A public fixture is one legal instance, not the whole
legal domain, unless exact identity or cardinality is a directly evidenced
scientific invariant. Prepared input validation checks shape, dtype, topology,
and mapping consistency; it does not require equality to one fixture merely
because that fixture supplied public evidence.

The public Task verifier requires a clean baseline before mutations, requires
each mutation to reach its expected finding code, and must recompute the
numeric predicate behind every public numerical conclusion it accepts rather
than trusting a stored status. These checks remain much smaller than full
workflow, utility, or protected Examiner execution.
The exact Kwant, Phonopy, and receipt-identity REDs that motivated this waist
are recorded in
[`2026-08-26-adct-v1-1-thin-contract-red.md`](../evidence/probes/2026-08-26-adct-v1-1-thin-contract-red.md).

## 4. One reviewer and independent editor

One Registration Reviewer emits one verdict, `ACCEPT` or `REJECT`, with exactly
two concise sections: `core_evidence_binding` and `claim_boundary`. The
Reviewer binds the exact existing public-CI, Engineering, and sanitized Lean
Examiner receipts; it performs only targeted public identity, artifact
availability, install/import, semantic, interface-set, license/provenance, and
claim-support checks. It does not rebuild everything or duplicate Engineering
or Examiner work, or rerun hidden Examiner tests. Reviewer1/Reviewer2-style
duplication is not a v1.1 role.

The Reviewer rejects on any core blocker: exact identity or artifact mismatch,
unavailable artifact, install/import failure, Task/pinned-host semantic
inconsistency, Engineering non-`ACCEPT`, Examiner non-`PASS`, exported
interface-set mismatch, license/provenance defect, or a canonical claim not
supported by bound evidence. A legitimate correctness blocker remains strict;
a slower utility workflow alone is not one.

Candidate-free Phase A receipts bind `task_examiner_tuple_sha256`, covering the
frozen Task/scope, pinned host, and calibrated Examiner authority without a
Candidate. The Phase B correctness receipt cites that calibration receipt
digest and binds `candidate_tuple_sha256`, covering Task/scope plus the exact
Candidate artifact. Public CI, Engineering, and sanitized Phase B receipts must
carry the same Candidate tuple. The Registration Reviewer checks those equal
values and the Phase-B-to-calibration binding. No workflow-pool identity enters
either core tuple.

The Editor is independent, consumes the closed Reviewer receipt and exact
upstream receipt bindings. Its dispatch receives the Reviewer receipt's
independently handed-off SHA-256 over the exact receipt bytes and rejects any
byte change. The Editor reruns nothing and either appends a v1.1
`bounded_correctness_registration` record or rejects it. Registration claims
only the declared bounded subset and exact artifact. Utility claims are made
only from the append-only utility decision.

## 5. Minimal decision receipt

`tools/classify_bounded_registration_v1_1.py` classifies the compact
`adct-bounded-registration-v1.1-decision` example format under
`tests/fixtures/bounded-registration-v1-1/decision-cases.json`. The `core`
object names exact Candidate/public-CI, Engineering, and Examiner tuple and
receipt digests plus the binding checks. The optional `utility` object contains
the utility-review and benchmark receipt identities plus every observed
per-workflow scientific-equivalence, median timing, `sample_count`, and
`speedup` field. The classifier returns the one Reviewer verdict and exactly
the two required sections. Utility evidence is nested under `claim_boundary`
with status `absent`, `positive`, `non_positive`, `insufficient`, or
`incomplete`. A rejected core decision is still a valid receipt; utility status
never changes that core verdict.

In a separate independent Editor invocation,
`editor_register(reviewer_receipt_bytes, registration_id,
expected_reviewer_receipt_sha256)` consumes that closed receipt and its
independently handed-off raw-byte digest, validates its exact two-section shape,
bindings, and claim projection without rerunning Engineering, Examiner, or
utility work, and emits an
`adct-bounded-registration-v1.1-editor-record` with
`registration_state=registered`. This is the executable v1.1 successor record;
it does not use or reinterpret the v1 `RELEASE_SCOPE` schema. Existing v1
records, templates, schemas, and validators remain unchanged.
