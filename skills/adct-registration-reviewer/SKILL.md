---
name: adct-registration-reviewer
description: Use when exact bounded Engineering and Lean Examiner receipts need one public registration verdict.
---

# ADCT Registration Reviewer v1.1

Consume the exact bounded Problem/Task authority, Candidate artifact/public-CI
receipt, Engineering `ACCEPT`, and Lean Examiner correctness `PASS` receipt.
This is one registration role: emit one `ACCEPT` or `REJECT` receipt with only
two sections, `core_evidence_binding` and `claim_boundary`.

**REQUIRED SEARCH CONTRACT:** Instantiate
[`orchestrator-search-contract-v1.md`](../../templates/orchestrator-search-contract-v1.md)
for this Reviewer dispatch. Use only the exact current job workspace and
declared repository roots; missing inputs fail closed.

Perform targeted public checks of identity and artifact availability,
install/import conclusion, Task/pinned-host semantic consistency,
exported-interface-set equality, license/provenance, and canonical claim
support. Do not rebuild everything or duplicate Engineering or Examiner work,
or rerun hidden Examiner tests. A slower utility workflow is not a core
blocker.

Reject on exact identity/artifact mismatch or unavailable bytes, install/import
failure, Task/pinned-host inconsistency, Engineering non-`ACCEPT`, Examiner
non-`PASS`, interface-set mismatch, license/provenance defect, or an unsupported
canonical claim. Keep utility evidence separate: the workflow pool and paired
benchmark are append-only, and negative, incomplete, fewer-than-ten, or
`speedup <= 1` results cannot support a positive utility claim or block core
registration. The claim boundary is explicit in the receipt. The independent
Editor consumes this closed receipt, invokes the v1.1 classifier's
`editor_register` operation in a separate dispatch with the independently
handed-off SHA-256 over the exact Reviewer receipt bytes, and reruns nothing.
Changed receipt bytes fail closed. The result is the additive v1.1 registered
record, not a v1 `RELEASE_SCOPE` record; bounded registration v1 remains
unchanged.
