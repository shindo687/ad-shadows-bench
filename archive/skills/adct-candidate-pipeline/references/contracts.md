# Candidate pipeline contracts

## Minimal machine state

Persist one closed record with:

```text
task_repository / task_commit / task_tree / scope_sha256
issuance_review_repository / issuance_review_commit / issuance_review_tree
candidate_repository / candidate_commit / candidate_tree
artifact kind / durable immutable locator outside ephemeral `/tmp` / sha256
candidate_test_receipt locator / sha256 / bound task-candidate-artifact tuple
review_repository / review_commit / review_tree / verdict
generation / predecessor_candidate / state / explicit nonclaims
```

Recommended states:

```text
task_ready -> candidate_authored -> engineering_review_pending
engineering_review_pending -> engineering_accepted
engineering_review_pending -> candidate_must_fix
candidate_must_fix -> candidate_authored
engineering_review_pending -> restart_clean
engineering_review_pending -> blocked_task_defect
```

No state called `package_built`, `registered`, or `official_attempt` belongs here.

## Reviewed artifact byte gate

Before `engineering_accepted`, every reviewed shipped artifact exists at its
durable immutable locator outside ephemeral `/tmp`; digest-only evidence is
insufficient. The fresh Reviewer must retrieve the exact bytes from that
locator, rehash them, and bind the readback result to the reviewed artifact. If
exact bytes are unavailable, state remains pending or blocked. Rebuilding to a
different digest cannot satisfy the old artifact identity. The same bytes may
be reprovisioned with an additive locator/readback receipt; changed bytes
invalidate artifact review.

Artifact provisioning is a first-class pipeline state. If the review result is
otherwise acceptable but the immutable locator is absent or unreadable,
engineering_accepted remains withheld. A later additive artifact-locator
commit does not replace Candidate identity, source review, or artifact digest;
it must bind and expose the same bytes, then receive its own fresh remote
readback receipt before the existing Candidate tuple can advance.

## Invalidation

| Change | Required action |
|-|-|
| Candidate commit/tree/artifact | invalidate engineering review; review exact successor |
| Task science, route, workflow, products, domain, or ready identity | invalidate Candidate binding; return to task authoring |
| Reviewer evidence only | candidate bytes remain unchanged; publish additive receipt |
| Generated status/index only | no technical evidence invalidation |

## Closed failure classification

| Verdict | Use only when | Next action |
|-|-|-|
| `MUST_FIX_NARROW` | Candidate lineage and production source are trusted; frozen task science/route/workflow/product/domain remain valid; findings are bounded candidate implementation, state, packaging, test, provenance, or declaration defects | Original Solver repairs in a new writable location from the exact rejected commit; Reviewer input stays unchanged |
| `RESTART_CLEAN` | Candidate lineage/artifact is contaminated or untrusted, source-to-binary identity is not recoverable, the selected route needs fundamental replacement, or the owner explicitly requires clean-room reconstruction | New Solver context and candidate-only repository from task inputs; no rejected candidate path/content access |
| `BLOCKED_TASK_DEFECT` | Frozen task is contradictory, underspecified, unexecutable, or must change science, required entries/products/workflows/domain/route policy | Stop Candidate lane; return a public task-defect receipt; any corrected task gets a new ready identity |

The parent must not downgrade one class to another for speed or sunk cost.

## Solver prompt ingredients

- Exact ready task and issuance identities.
- Candidate-only output repository.
- Allowed public upstream sources and forbidden candidate/custody inputs.
- Required installable forms, research API, thin adapter, route and workflow obligations.
- Required tests and nonclaims.
- A self-test receipt whose digest binds exact task, candidate commit/tree, artifacts, commands, environment identity, results, and file inventory.
- No push, acceptance, examiner, final, or registration authority unless separately authorized.

For a narrow repair, add the exact rejected candidate and review receipt. For a clean build, explicitly forbid every rejected candidate path and omit their content.

## Reviewer prompt ingredients

- Exact task/issuance and committed candidate identities.
- Separate review repository and read-only candidate subject.
- Requirement to distrust candidate tests and rebuild full public evidence.
- Applicability-based attacks grounded in the frozen task.
- Closed verdict and additive machine receipt.
- No candidate edits, custody access, official final, or acceptance beyond public engineering.

The same independent Reviewer may rereview a successor. It must bind the new identity and rerun every affected attack; prior positive evidence carries only when exact unchanged bytes and task semantics justify it.
