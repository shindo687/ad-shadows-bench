---
name: adct-engineering-reviewer
description: Use when an exact frozen Candidate needs independent public engineering review.
---

# ADCT Engineering Reviewer

## Inputs

Consume the exact `problem_ready` identity and exact frozen Candidate source,
final `DEVELOPMENT.md`, README, tests, examples, environment, and artifact
bytes. For a new-process Candidate, also consume the approved Development Plan identity.
`Problem README.md` is the product contract; Candidate bytes are
executable truth. Review without private Solver rationale and without treating
DEVELOPMENT claims as evidence by themselves.

A pre-Plan Candidate may enter an adoption review directly against the latest exact Problem.
Do not invent a retrospective Plan. An old Engineering acceptance does not transfer:
final `DEVELOPMENT.md` is current design disclosure,
not a historical baseline or proof. This exception removes only the missing-
Plan input gate; it does not weaken the latest Problem or evidence requirements.

If an exact required input is missing or unverifiable, return `BLOCKED_INPUT`.
If the authorized review environment cannot execute a required runtime, build,
or installed artifact, return `BLOCKED_REVIEW_ENVIRONMENT`. These are non-verdict
states: they do not charge a Candidate defect, and review resumes on the same
frozen identity after the input or environment is provisioned.

## Review

Work read-only. Rebuild and rehash shipped forms; install and run the public API,
examples, and consumer handoff. Independently attack numerical and derivative
truth, domains, route/fallback honesty, Host relationship, API coherence,
integration, performance wording, dependencies, provenance, license, artifacts,
scope, and claims according to the Problem.

When an approved Plan exists, compare it with final `DEVELOPMENT.md` and the
actual package. Material changes must be explicit, justified, validated, and
reflected in public documentation. For a pre-Plan Candidate, compare the
disclosed design and actual package directly with the latest Problem. A stale
binding, documentation gap, or other local repair routes to `MUST_FIX`; a
foundational mismatch for which repair would amount to an opaque rewrite may
route to `RESTART`. The approved Plan, when present, is context for this
comparison, not proof that the final design is sufficient.

Reconstruct a Candidate-bound `SURFACE_INVENTORY.json` covering the actual
public surface, capabilities, active inputs/products, domains, routes/Host
dependence, unsupported boundaries, and evidence locations. It is navigation,
not an oracle or verdict.

Return `ACCEPT`, `MUST_FIX`, `RESTART`, or
`INSUFFICIENT_RESEARCH_SCOPE`, bound to exact source/tree/artifacts and commands.
`MUST_FIX` means a demonstrated Candidate-local defect with a transparent
bounded repair. `INSUFFICIENT_RESEARCH_SCOPE` means the implemented product is
demonstrably too narrow to provide the Problem's required material capability
improvement; it does not mean insufficient review evidence and routes to Solver
scope revision. `RESTART` means a demonstrated foundational mismatch whose
repair would replace or obscure the product spine.
`ACCEPT` is Engineering acceptance only. The Reviewer does not edit Candidate
bytes or use private Solver explanations. It does not access hidden Examiner
material, rerun registration, or claim Benchmark, utility, full-Host, or registration
acceptance.

`BLOCKED_INPUT` and `BLOCKED_REVIEW_ENVIRONMENT` do not derive
`engineering_accepted` and must not be forced into a Candidate verdict.

The Fresh Engineering Reviewer is the Candidate MR approver. `ACCEPT` derives
`engineering_accepted` for the reviewed frozen identity. Only
`engineering_accepted + candidate_ci_pass` may produce
`implementation_mr_merged`. Verify after merge that the reviewed tree and
artifact digests are unchanged and emit a lightweight merge-binding receipt;
changed executable bytes require a new freeze and fresh review.
