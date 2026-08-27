---
name: adct-candidate-pipeline
description: Use when a task_ready scientific AD package needs a clean Candidate build, repair, independent engineering review, or transition to engineering_accepted.
---

# ADCT Candidate Pipeline

## Purpose

Orchestrate one public Candidate lane with two role-separated subagents:

- **Solver** authors candidate bytes and may repair them.
- **Engineering Reviewer** independently decides the exact committed subject.

The parent coordinates identities and events; it neither edits the package nor grants acceptance. Candidate self-tests are diagnostic only. This skill never handles custody material, hidden tests, calibration, or official final attempts.

## Start From Authority

Record the exact ready task repository, commit, tree, scope digest, and issuance-review identity. Treat conversation summaries and “latest” refs as navigation, not authority.

Create a candidate-only Git repository separate from the task history. Keep the task checkout read-only. One worktree has at most one writer.

Choose the lane deliberately:

- **Clean build:** a fresh Solver with no prior candidate context or path access. Use after contamination, untrusted provenance, fundamental route failure, or an explicit clean-room requirement.
- **Narrow repair:** reuse the original Solver against an exact rejected commit and a closed review receipt. Change only task-preserving implementation, packaging, tests, or declarations. Always use a new writable repair repository/worktree; the Reviewer subject remains detached/read-only and unchanged.

Never let a clean Solver inspect, copy, merge, or selectively recreate rejected candidates.

## Solve and Review

1. Spawn the Solver with only the exact public task and allowed upstream sources. It commits a clean candidate and a content-addressed self-test receipt bound to task, commit, tree, artifacts, commands, and results; the receipt remains diagnostic and includes explicit nonclaims.
2. Freeze that commit. Give a fresh-context Reviewer a separate read-only clone plus the task-grounded checklist. Do not pass Solver reasoning or intended answers.
3. The Reviewer independently rebuilds shipped forms and attacks scientific products, workflows, ownership/TOCTOU, routes/fallback, domains, provenance, source-to-artifact, dependencies, licences, and platform claims as applicable.
4. Persist one closed review receipt bound to the exact task and candidate. The parent derives pipeline state from that receipt; it does not override it.

Before `engineering_accepted`, every reviewed shipped artifact must exist at a
durable immutable locator outside ephemeral `/tmp`; digest-only evidence is
insufficient. The fresh Reviewer must retrieve the exact bytes from that
locator and rehash them against the reviewed artifact identity. If exact bytes
are unavailable, the state remains pending or blocked. Rebuilding to a
different digest cannot satisfy the old artifact identity. The same bytes may
be reprovisioned through an additive locator/readback receipt; changed bytes
invalidate artifact review.

Artifact provisioning is a first-class pipeline state. When review has closed
the Candidate but exact shipped bytes lack a durable locator,
engineering_accepted remains withheld until fresh remote readback closes. An
additive artifact-locator commit does not replace Candidate identity or its
Engineering Review; it carries only exact bytes, delivery metadata, and a
reviewed readback receipt bound to the unchanged Candidate tuple.

Use only these outcomes:

- `ACCEPT`: derive `engineering_accepted` for the exact candidate only after the
  durable exact-byte gate above closes.
- `MUST_FIX_NARROW`: candidate provenance is trusted, task semantics remain valid, and the defect is a bounded implementation/packaging/declaration issue. Return the closed findings to the Solver; repair in a separate writable repository/worktree; then fresh rereview.
- `RESTART_CLEAN`: preserve rejected evidence and start a new context/repository from the task only.
- `BLOCKED_TASK_DEFECT`: stop candidate work and return to task authoring; do not patch the task from the Candidate lane.

Public engineering cycles do not consume official attempts. Do not create attempt-leasing policy here.

## Publication Boundary

Do not push, merge, or create external projects without authorization. When authorized, push the accepted candidate default branch and an additive review branch. Engineering acceptance does not establish examiner pass, `package_built`, registration, or `research_validated`.

For the machine state, invalidation rules, and minimal role prompts, read [references/contracts.md](references/contracts.md).
