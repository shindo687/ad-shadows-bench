---
name: adct-lean-release-examiner-v1-1
description: Use when a frozen v1.1 bounded AD Task needs Candidate-free protected authority or an accepted artifact needs correctness qualification.
---

# ADCT Lean Release Examiner v1.1

Follow [`docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md`](../../docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md).
**REQUIRED SEARCH CONTRACT:** Use
[`orchestrator-search-contract-v1.md`](../../templates/orchestrator-search-contract-v1.md)
for every Builder, Reviewer, calibration, and qualification dispatch. This
successor decides protected correctness only; utility and performance stay
public, append-only, and non-gating.

## Modes and intake

- `prepare_and_calibrate`: **Candidate-free Phase A** consumes exact frozen
  Task/scope, pinned host, public Candidate-independent evidence, and execution
  environment. It does not require Candidate source, artifact, public CI,
  Engineering Review, benchmark, or observed Candidate output.
- `qualify_candidate`: Phase B consumes exact Candidate artifact, public-CI
  receipt, Engineering `ACCEPT`, and calibration `PASS` from the **same
  calibrated Examiner**.

Phase A must reuse the Task-owned executable consumer contract and exact
entry/product/layout/error inventory. It does not redefine the public API or
derive a signature from a Candidate. Protected cases add independent scientific
discrimination behind that same public seam.

## Protected workflow

1. Build the smallest Candidate-free pack whose interface set equals the Task.
   Cover each exported interface's value, derivative, output topology, domain,
   artifact behavior, and one direct capability or scientific-consumption case.
2. Freeze pack, engine, environment, and sanitized projection. A fresh protected
   Reviewer attacks set equality, oracle independence, discrimination,
   isolation, and leakage.
3. Calibrate that identity once with an independently correct control, one
   NOP/no-AD control, and three targeted mutants. Correct must pass and every
   negative must fail; never fit expected truth to observed output.
4. In `qualify_candidate`, run only the exact Engineering-accepted artifact.
   Every interface/category must pass; crash, malformed output, missing case,
   identity mismatch, or scientific mismatch fails.
5. Phase A freezes private and sanitized calibration receipts without Candidate
   claims. The Phase A receipt binds `task_examiner_tuple_sha256` over exact
   Task/scope, pinned host, and calibrated Examiner authority. Phase B freezes
   private case evidence and a sanitized correctness receipt. The Phase B
   receipt binds `candidate_tuple_sha256`, the Phase-A calibration receipt
   digest, and exact artifact. Private/public digests remain distinct; cases,
   values, thresholds, mutants, and custody locators stay hidden.

## Returns

Candidate failure returns a public-safe receipt against the unchanged Examiner.
Task defects return to Task authoring. Examiner/environment defects preserve the
failure and require new affected identity, fresh protected review, and
calibration; do not repair receipts in place or consume utility evidence.

On full pass, hand the sanitized receipt to one Registration Reviewer, then its
closed receipt to the independent Editor. Do not edit Candidate bytes, rerun
performance, register directly, open official final, or claim full-host
coverage.
