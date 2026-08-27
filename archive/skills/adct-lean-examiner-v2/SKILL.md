---
name: adct-lean-examiner-v2
description: Use when an open-design research AD release needs private held-out correctness evaluation before or after Candidate freeze.
---

# ADCT Lean Examiner v2

## Outcome and terms

Test whether an exact Candidate generalizes beyond public evidence without
designing its API or rerunning public utility work.

- **Held-out case:** a model, input, parameter regime, or workflow variation
  unavailable to the Solver.
- **Independent oracle:** an expected result derived without Candidate output.
- **Custody:** a private location and execution identity inaccessible to the
  Candidate process.
- **Adapter:** data/batch/shape/dtype/device and error translation only; it may
  not compute domain results, repair outputs, or define Candidate API.

## Authority and runtime preflight

The Orchestrator must pre-provision exact Candidate-independent Problem, Host,
policy, and public-evidence inputs as declared roots with commit/tree or digest
identities. The Examiner verifies those roots are present, clean, and scoped;
it must not search parent directories, other jobs, logs, memory, or the wider
filesystem to discover missing authority. Missing or contaminated input stops
preparation before hidden truth is created.

Freeze verification must be read-only. A read-only verifier writes scratch and
reports outside the immutable bundle; it never creates a temporary directory,
cache, lock, or receipt inside frozen truth merely to verify it.

## `prepare_hidden_cases`

Consume the exact `problem_ready` brief, pinned Host, and public evidence—no
Candidate source or API. Create a small Candidate-independent, risk-weighted set
of hidden research variations and independent oracles. Prefer unseen parameters,
sizes or topologies, domain boundaries, and one end-to-end consumer variation.
Do not convert workflow seeds into an exhaustive interface checklist.

Keep cases, inputs, expected values, thresholds, and private paths in custody.
Freeze their bytes/digest and enough environment information to rerun them.
Validate the runner and oracle with one bounded known-good public/reference
fixture and one deliberately corrupted result per materially different result
kind. Require deterministic accounting; add no general calibration framework.

This mode returns a private case identity and a public-safe statement that cases
were prepared. It makes no Candidate claim.

## `qualify_candidate`

Consume exact frozen Candidate bytes, README, DEVELOPMENT, and public artifact
tests. When an exact Candidate-bound Reviewer `SURFACE_INVENTORY.json` is
already available, use it only as navigation and check it against Candidate
bytes; it is not an oracle or Engineering verdict. If Engineering Review is
still parallel, reconstruct the needed surface from frozen Candidate evidence
and compare inventories before the final join. Add a thin Adapter after freeze.
Follow the current user workflow: invoke the native package directly and test the secondary Python
handoff separately where claimed.

Run clean processes with the least isolation that protects custody; disable
network or use a container only when the threat or environment requires it.
Sample every major claimed capability family plus an end-to-end workflow by
risk. Public tests, Engineering Review, and Public Benchmark remain responsible
for the complete declared API; hidden sampling checks generalization.

Before the first Candidate process, run a non-consuming runtime preflight that
preserves the original wheel filename, installs or unpacks the exact artifact,
and checks declared dependency import plus required dynamic-loader, BLAS, device,
and shared-library availability in the same isolated view. This preflight may
not import Candidate code or see hidden case values. Only a passing runtime and
isolation preflight may start Candidate execution.

Candidate execution cannot read custody. Adapter or environment failure is not
a Candidate failure. Preserve the failed receipt, correct the
Examiner/environment under a new affected identity, and run a fresh check only
under the attempt policy; never rewrite the old verdict or expected truth.
Do not change hidden truth after observing the Candidate.

## Results

Return one state:

- `PASS`: all applicable hidden checks pass;
- `FAIL_CANDIDATE`: exact artifact fails domain or numerical truth;
- `INVALID_EXAMINER`: oracle, Adapter, runner, or case design is defective;
- `BLOCKED_ENVIRONMENT`: required execution cannot start reliably.

Keep per-case evidence private. A sanitized receipt binds Problem, Candidate,
Examiner, environment, and Adapter digests; reports broad checked families,
overall state, and nonclaims; and reveals no hidden inputs, values, thresholds,
or custody paths.

Candidate bytes change → rerun qualification with a new Candidate identity.
Problem mission/Host change → prepare new cases. Utility and performance remain
public, append-only Public Benchmark evidence and never alter correctness.
