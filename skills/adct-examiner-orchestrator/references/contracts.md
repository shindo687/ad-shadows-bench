# Examiner Orchestrator contracts

## Boundary

The lane begins from an **exact issued public Task** and ends at
`EXAMINER_EVIDENCE_READY`. Builder/Reviewer/calibration Phase A is
**Candidate-free**: Builder must not inspect the real Candidate. Do not search
historical custody or sibling lanes for requirements. Older evidence may be
consulted only when its public-safe bytes are explicitly supplied with the
current defect. A named custody locator is not access authority and must not be
followed. Never reuse or rebind an older Examiner identity; any allowed public
design evidence must be re-materialized against the current Task.

Peer Reviewer, Editor, and registration are outside this Orchestrator. The later
Peer Reviewer reads frozen Examiner/Candidate evidence; Editor decides whether
that evidence satisfies journal/register policy.

## State machine

| State | Required evidence | Next state |
|---|---|---|
| `EXAMINER_PREFLIGHT` | exact Task commit/tree, issuance, handoff, host pin, closed entry/product/workflow sets | build or `TASK_DEFECT` |
| `EXAMINER_BUILDING` | private pack/runner/expected results bound to current Task | `EXAMINER_REVIEW_PENDING` |
| `EXAMINER_REVIEW_PENDING` | frozen Builder subject and Fresh Reviewer receipt | `CALIBRATION_READY`, `TASK_DEFECT`, `EXAMINER_DEFECT`, or `ENVIRONMENT_DEFECT` |
| `CALIBRATION_READY` | accepted subject plus repeatable zero-control-dispatch environment preflight | `CALIBRATION_RUNNING` |
| `CALIBRATION_RUNNING` | unique run identity; control dispatch observations | `CALIBRATION_PASS`, `TASK_DEFECT`, `EXAMINER_DEFECT`, or `ENVIRONMENT_DEFECT` |
| `CALIBRATION_PASS` | immutable control receipt proving correct pass and no-AD/targeted-error rejection | `CANDIDATE_INTAKE` |
| `CANDIDATE_INTAKE` | exact engineering-accepted Candidate commit/tree, durable artifact digest, Engineering Review receipt | `QUALIFICATION_PREFLIGHT` or `CANDIDATE_INTAKE_REJECTED` |
| `QUALIFICATION_PREFLIGHT` | exact artifact/hash/route/attempt checks without untrusted execution | `QUALIFICATION_READY`, `CANDIDATE_INTAKE_REJECTED`, or a defect state |
| `QUALIFICATION_READY` | accepted preflight; no Candidate byte dispatched and no attempt consumed | `QUALIFICATION_RUNNING` on first Candidate-byte dispatch |
| `QUALIFICATION_RUNNING` | unique run identity and official attempt; sealed runner has begun Candidate build/install/import/execution | valid pass/fail evidence or a defect state |
| `EXAMINER_EVIDENCE_READY` | base G0/L1/L2/L3/L4 receipt plus optional separate Utility receipts | external Peer Reviewer |

Terminal returns are `TASK_DEFECT`, `EXAMINER_DEFECT`, `ENVIRONMENT_DEFECT`,
and `CANDIDATE_INTAKE_REJECTED`. They are diagnoses with bounded public-safe
evidence, not requests for owner scientific choices when the frozen Task already
determines the answer. The complete machine transition set is
[`state-contract.json`](state-contract.json).

## Minimum qualification design

- G0: immutable intake, build/install/import, required public surface and
  truthful declaration checks.
- G0/L1/L2: independent host/reference values, declared derivative products,
  invalid domains, typed producer-to-consumer execution, direct product scoring,
  and final scientific consumer outcomes.
- L3/L4: only the Task-frozen feasibility/scaling and declaration obligations.
- Utility evidence is append-only and does not block base qualification. A slow
  or incomplete paired benchmark remains an optional receipt, not a correctness
  bypass and not a reason to delay Candidate qualification.

The generic engine supplies only current host-blind mechanisms actually needed
by the first package: immutable intake, isolation, dispatch, aggregation, and
receipts. Host science stays in the pack. Do not add a DSL, service, database,
backend marketplace, or universal container system without an observed current
requirement.

## Review and calibration

A Fresh Reviewer receives the exact Builder subject, exact public Task, and a
closed checklist, but not Builder reasoning. It independently checks pack/Task
set equality, oracle independence, evaluator sensitivity, operation binding,
sandbox separation, negative cases, and sanitized receipt leakage.

A public-safe skeleton produced before custody remains
`calibration_ready=false` with `EXAMINER_ARTIFACT_NOT_PROVISIONED`. Every public
lock and sanitized receipt is schema-first: the runner executes the exact JSON
Schema before semantic checks. Public maps use an exact allowlist, schemas
reject unknown top-level and nested fields, and public projections reject
Candidate, custody, hidden, tolerance, or log markers even when their values
are empty, zero, or otherwise harmless. A public-skeleton review can close only
mechanics and leakage boundaries; it cannot return calibration or Examiner
acceptance.

Controls-only calibration uses a correct engineering control, no-AD/NOP, and a
minimal targeted-error set spanning applicable G0/L1/L2/L3/L4 categories. The
real Candidate remains inaccessible. Repeatable provisioning checks occur before
the first control dispatch. Once any control runs, same-identity retry is
forbidden. Never change expected to observed.

Examiner authority identity binds exact Task, pack, engine, and environment.
Calibration and qualification each receive a new invocation/run identity.
Qualification additionally binds the Task official attempt. A completed or
partially executed run is never resumed in place. Every defect state terminates
the current invocation. A repair or independently attributed external transient
starts a fresh invocation carrying `parent_invocation_id` and the prior public-
safe defect receipt digest. Byte-identical authority permits at most one such
transient renewal; recurrence remains terminal. A sealed-authority change starts
a fresh invocation with new immutable identity, Fresh Reviewer, and calibration.

`TASK_DEFECT` returns to Task Orchestrator. `EXAMINER_DEFECT` or
`ENVIRONMENT_DEFECT` preserves the failed receipt and produces a new immutable
identity, Fresh Reviewer decision, and new calibration only when affected sealed
authority changes.

## Candidate execution and receipts

Calibration `PASS` authorizes intake review, not Candidate correctness. Intake
requires the exact engineering-accepted Candidate identity and independently
reviewed durable artifact bytes. Before execution, identity/hash mismatch yields
`CANDIDATE_INTAKE_REJECTED` and consumes no attempt. Successful preflight enters
`QUALIFICATION_READY`; the attempt starts only on its
`first_candidate_byte_dispatched` transition, when the sealed runner first
builds, installs, imports, or executes untrusted Candidate bytes. Candidate
crash, malformed output, timeout, or scientific mismatch under
a valid runner is a valid Candidate `FAIL` and produces evidence. A proven Task,
Examiner, or environment defect is an invalid execution: preserve a non-consuming
defect receipt and do not return `EXAMINER_EVIDENCE_READY` until a valid run.

The Candidate sandbox receives only minimal opaque operation inputs and a
writable result channel. It has no readable path, mount, environment value,
argument, network route, or log channel exposing the pack, hidden cases,
expected values, controls, thresholds, private receipts, or controller logs.
Expected comparison occurs in the custody controller outside the Candidate
process. The sealed qualification run produces:

- a private receipt with case observations, comparisons, thresholds, resources,
  exceptions, and exact identities;
- a sanitized receipt with task/candidate/examiner/environment identities,
  category verdicts, counts, defect/attempt status, and explicit nonclaims;
- optional Utility receipts kept separate from the base verdict.

The Orchestrator returns `EXAMINER_EVIDENCE_READY` after evidence closure whether
the valid Candidate verdict is pass or fail. It does not perform Peer Review,
Editor judgment, release, or registration.

## Minimal role prompts

Builder: "From only this exact Task/handoff and pinned public host evidence,
author the smallest Candidate-free pack that discriminates all frozen required
science. Do not inspect Candidate or historical custody."

Fresh Reviewer: "Independently attack this exact frozen Builder subject against
the exact Task. Return `ACCEPT`, `TASK_DEFECT`, `EXAMINER_DEFECT`, or
`ENVIRONMENT_DEFECT` with bounded evidence; use a fresh context with no Builder
reasoning and do not run calibration or Candidate."

Runner: "After accepted review and clean preflight, run the immutable
controls-only calibration once; after PASS and exact intake, run the sealed base
qualification under the attempt policy. Candidate cannot read custody truth.
Preserve receipts and do not repair in place."
