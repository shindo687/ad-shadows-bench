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

Require a **human-readable README** stating the **scientific purpose**, host
dependency and **installation**, **primary ecosystem**, **uniform Python
facade**, and a **capability table** derived from the **exact Task scope**. Its
copyable **quickstart** runs from a **clean install**; separate examples cover
the host-native surface and an **optimizer or downstream consumer**. The README
states **limitations and nonclaims**, distinguishes every **author diagnostic**
from an **independent receipt**, retains **negative performance**, and contains
no **hidden Examiner** values. Public CI executes the quickstart and checks the
capability table against the artifact manifest. Missing or misleading content
is `MUST_FIX_NARROW`; Candidate self-tests do not establish acceptance.

Intake requires an exact issued authority with literal `scope_frozen=true`,
`task_ready=true`, and `candidate_may_start=true`; reject a draft author commit
or scope-digest mismatch before building. Public CI runs the Task-owned
executable consumer harness against the final artifact and makes actual calls
through both the primary-ecosystem research API and uniform Python facade.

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

The Reviewer also installs the exact artifact, executes the README quickstart,
checks its capability table against the exact Task/artifact interface sets, and
rejects self-acceptance, omitted limitations, cherry-picked performance, or
private Examiner disclosure as `MUST_FIX_NARROW`.

## Invalidation

| Change | Required action |
|-|-|
| Candidate source/artifact | fresh Engineering Review and later Candidate qualification |
| Task science/scope/domain/product | return to Task; Candidate rebind required |
| Diagnostic/utility evidence only | append evidence; Candidate correctness identity unchanged |
| Calibrated Examiner with unchanged Task | reusable for later exact Candidate qualification |
