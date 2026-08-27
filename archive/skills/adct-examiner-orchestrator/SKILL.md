---
name: adct-examiner-orchestrator
description: Use when an exact issued scientific AD package Task needs private Examiner construction, calibration, Candidate qualification, evidence production, or bounded Examiner repair.
---

# ADCT Examiner Orchestrator

## Purpose

Coordinate one private Examiner lane from an **exact issued public Task** to
`EXAMINER_EVIDENCE_READY`. The parent coordinates identities and role boundaries;
it does not self-approve Builder work. Prefer the shortest scientifically
discriminating path over a complete generic platform.

## Authority and discovery boundary

Start only from the supplied Task commit/tree, issuance evidence, public
`EXAMINER_HANDOFF`, pinned host, and approved public probes. Do not search
historical custody, sibling lanes, old Candidates, or private receipts to
discover what to build. Historical evidence may be used only when its public-safe
bytes are explicitly supplied with the current defect; a named custody locator
is not access authority and must not be followed. Never use history to define
current expected results.

Pack authoring and controls-only calibration are **Candidate-free**. Builder
must not inspect the real Candidate, its source, artifact, review, logs, or
observed outputs. Never reuse or rebind an older Examiner identity to a new Task.
Hidden cases, values, tolerances, mutants, and full receipts remain in custody.

## Lean execution path

1. Validate that the exact Task/handoff can represent every required entry,
   product, workflow binding, and prepared input. This is a bounded preflight,
   not another host-wide Task review.
2. Builder authors the minimum qualification pack: G0/L1/L2 first, then only the
   Task-frozen L3/L4 obligations. G0/L1/L2 correctness and integration are the
   base result. Utility evidence is append-only and does not block base
   qualification.
3. Freeze the exact Builder subject. A **Fresh Reviewer** independently attacks
   scientific coverage, evaluator discrimination, isolation, identities, and
   receipt projection. The author cannot supply acceptance.
4. After `ACCEPT`, complete repeatable preflight, then begin one controls-only
   calibration with an independent correct control, no-AD/NOP control, and the
   smallest targeted-error set that proves each gate discriminates. Calibration
   begins at first control dispatch; same-identity retry is forbidden after that.
5. On calibration `PASS`, intake only the **exact engineering-accepted Candidate**
   commit/tree, artifact digest, and Engineering Review receipt. Run the sealed
   base qualification under the Task attempt policy. Candidate code runs in an
   untrusted sandbox that cannot read the pack, hidden cases, expected values,
   controls, thresholds, private receipts, or controller logs. Run any ready
   Utility suite separately and append its receipt without changing the base
   verdict.
6. Freeze sanitized and private receipts and return
   `EXAMINER_EVIDENCE_READY`. Peer Reviewer, Editor, and registration are outside
   this Orchestrator.

Without custody, Builder may freeze only a public-safe skeleton. It remains
`calibration_ready=false` with `EXAMINER_ARTIFACT_NOT_PROVISIONED`; it is useful
for coverage and leakage review but cannot be promoted to calibration.

## Repair and stop decisions

- `TASK_DEFECT`: the issued contract cannot represent a required scientific
  operation or workflow. Return a public-safe reproducer to Task Orchestrator.
- `EXAMINER_DEFECT`: the pack, evaluator, runner, or receipt is wrong. Preserve
  the failed receipt; repair only the affected current authority, create a new
  immutable identity, obtain fresh review, and recalibrate.
- `ENVIRONMENT_DEFECT`: provisioning cannot execute the sealed contract. Repair
  environment scope only; a changed authority gets a new immutable identity.
- Candidate failure after valid qualification execution is a Candidate verdict,
  not a reason to change expected results.

Examiner authority identity binds Task+pack+engine+environment. Each calibration
or qualification invocation has a distinct run identity; Candidate execution
also binds the Task's official attempt number. Preflight may repeat before any
control or Candidate dispatch. Every defect terminates the current invocation.
Any repair or independently attributed transient renewal starts a fresh
invocation bound to the prior defect receipt; unchanged authority permits at most
one transient renewal, while changed authority requires a new immutable identity,
Fresh Reviewer, and calibration. Never change expected to observed, silently
widen Task scope, or build general infrastructure without current demonstrated
need.

For exact states, evidence fields, invalidation, and role prompts, read
[references/contracts.md](references/contracts.md).
