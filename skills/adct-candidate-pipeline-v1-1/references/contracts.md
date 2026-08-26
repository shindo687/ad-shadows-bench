# Candidate pipeline v1.1 contracts

## Minimal public state

Persist exact Task/scope/host identities; Candidate repository, commit and
tree; final artifact kind, durable locator and SHA-256; environment and
self-test receipt; diagnostic preflight status; Engineering Review identity and
verdict; predecessor/generation; and explicit nonclaims.

The lifecycle is:

```text
task_ready -> candidate_authored -> engineering_review_pending
engineering_review_pending -> engineering_accepted | candidate_must_fix
candidate_must_fix -> candidate_authored
engineering_review_pending -> restart_clean | blocked_task_defect
```

`utility non-pass` is evidence attached to the Candidate, not a replacement for
these correctness states. `package_built`, `registered`, and official attempts
do not belong here.

## Artifact byte gate

Before `engineering_accepted`, the reviewed artifact must exist at a durable
immutable locator outside ephemeral `/tmp`. The Reviewer retrieves the exact
bytes, rehashes them, and binds the readback to the Candidate. Digest-only or
rebuilt-different bytes do not close the gate. Reprovisioning unchanged bytes is
an additive locator/readback receipt; changed bytes require fresh review.

## Solver dispatch

Provide exact Task/scope/host identities, Candidate-only output root, allowed
public sources, installable forms, scientific API/facade, products, workflows,
route constraints, tests, licences, and nonclaims. Include the Task's
**scientific efficiency objective**.

After the **first end-to-end correct** implementation and **before freezing**,
the Solver compares each primary consumer class or **representative workflow**
against a baseline doing the **same scientific work**. It retains **warmed**
loop time and **host evaluation** count, with **cold** preparation, compilation,
copying, and memory as diagnostics. Structural overhead triggers **profile and
repair**. **Do not delete** slow workflows or weaken parity. Retain unresolved
results as `utility non-pass`. Performance alone does not withhold Engineering
acceptance without a pre-issued hard bound; this is **not an official
benchmark** or correctness substitute.

For a clean build, omit all rejected Candidate content. For a narrow repair,
provide the exact predecessor and closed review receipt.

## Reviewer dispatch

Provide an exact read-only Candidate subject, Task/scope, durable artifact and
public diagnostic evidence. Require independent rebuild/readback, scientific
and engineering attacks, one closed verdict, and no Candidate edit. The
Reviewer checks comparison fidelity but does not turn the diagnostic into
utility acceptance or impose a universal speed threshold.

## Invalidation

| Change | Required action |
|-|-|
| Candidate source/artifact | fresh Engineering Review and later Candidate qualification |
| Task science/scope/domain/product | return to Task; Candidate rebind required |
| Diagnostic/utility evidence only | append evidence; Candidate correctness identity unchanged |
| Calibrated Examiner with unchanged Task | reusable for later exact Candidate qualification |
