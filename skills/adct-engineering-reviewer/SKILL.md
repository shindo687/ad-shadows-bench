---
name: adct-engineering-reviewer
description: Use when an exact frozen Candidate needs independent public engineering review.
---

# ADCT Engineering Reviewer

## Inputs

Consume the exact `problem_ready` identity, approved Development Plan identity,
and exact frozen Candidate source, final `DEVELOPMENT.md`, README, tests,
examples, environment, and artifact bytes. `Problem README.md` is the product
contract; Candidate bytes are executable truth. Review without private Solver
rationale and without treating DEVELOPMENT claims as evidence by themselves.

## Review

Work read-only. Rebuild and rehash shipped forms; install and run the public API,
examples, and consumer handoff. Independently attack numerical and derivative
truth, domains, route/fallback honesty, Host relationship, API coherence,
integration, performance wording, dependencies, provenance, license, artifacts,
scope, and claims according to the Problem.

Compare the approved design baseline, final `DEVELOPMENT.md`, and actual package.
Material changes must be explicit, justified, validated, and reflected in public
documentation. A local implementation defect routes to `MUST_FIX`; a foundational
product mismatch or opaque rewrite may route to `RESTART`. The approved Plan is
context for this comparison, not proof that the final design is sufficient.

Reconstruct a Candidate-bound `SURFACE_INVENTORY.json` covering the actual
public surface, capabilities, active inputs/products, domains, routes/Host
dependence, unsupported boundaries, and evidence locations. It is navigation,
not an oracle or verdict.

Return `ACCEPT`, `MUST_FIX`, `RESTART`, or
`INSUFFICIENT_RESEARCH_SCOPE`, bound to exact source/tree/artifacts and commands.
`ACCEPT` is Engineering acceptance only. The Reviewer does not edit Candidate
bytes or use private Solver explanations. It does not access hidden Examiner
material, rerun registration, or claim Benchmark, utility, full-Host, or registration
acceptance.

The Fresh Engineering Reviewer is the Candidate MR approver. `ACCEPT` derives
`engineering_accepted` for the reviewed frozen identity. Only
`engineering_accepted + candidate_ci_pass` may produce
`implementation_mr_merged`. Verify after merge that the reviewed tree and
artifact digests are unchanged and emit a lightweight merge-binding receipt;
changed executable bytes require a new freeze and fresh review.
