# 2026-08-17 AD-BENCH Wave 2A frozen-four implementation log

Status: `mechanical_scaffold_complete_not_graded_owner_review_pending`

Scope: host-side, interface-neutral implementation of `ADBC-FIPY-05`,
`ADBC-FIPY-10`, `ADBC-BLT2-04`, and `ADBC-BLT2-05` from the reviewed
definition authority at MatrixHarness
`master@7de2376907f55182d8ae8b062b30d6d1de529532`.

## Stage 0 — authority and safety preflight

- Repository base verified as
  `381ac2575ce86aa21b66821a1a867fb43bb85a36` on the isolated implementation
  worktree.
- Read the repository `AGENTS.md` and `README.md` in full.
- Read `AD_BENCH_CHARTER_V0.md` and `EXTRACTION_PROTOCOL_V0.md` in full.
- Read the four problem specifications plus their package `NOTES.md` and
  independent `REVIEW.md` files from the pinned MatrixHarness commit.
- Effective EOF amendments are authoritative: FIPY-10 and BLT2-05 use tuned FD
  on the host value path as the frozen benchmark no-AD arm; exact sparse/manual
  transpose and closed-form algebra remain the analytic/oracle/companion third
  arms.
- No timing, window calibration, or measured-number generation is authorized in
  this lane. All empirical values remain `NO_MEASURED_BASIS`.
- No `results/verified/` artifact will be created. Static manifest records for
  these unrun problems must say `graded: false` and contain no invented result
  fields.
- No custody, hidden, gold, red-team, or other prohibited MatrixHarness paths
  were read.

## Stage 1 — definition materialization

Complete. Materialized the four reviewed specification files byte-for-byte from
the pinned authority, including their EOF effective amendments. No historical
body was rewritten and no measured number was added.

Registered the four static identities in `benchmark/problems_extra.json`.
Result fields are intentionally absent from the static rows; the derived
manifest must represent each as `graded: false` until a separately authorized
frozen snapshot exists.

## Stage 2 — host modules and capability adapters

Added interface-neutral Protocols keyed by the host-specific
protocol IDs, plus candidate-free host modules with deterministic fixtures,
actual FiPy branch tracing, exact affine/incidence operators, and BLT2 algebraic
companion routes. No timing or acceptance window is present in these modules.

FiPy family increment complete on disk: added the `fipy-ad` adapters, public
lazy registry discovery, and a non-timing mechanical check driver. The
driver rejects minmod surface derivatives and checks direct-map and transpose
identities without producing a benchmark snapshot.

FiPy functional run:

```text
MPLCONFIGDIR=/tmp/adbench-mpl \
  /home/pchou/Documents/LLM/fipy-ad-env/bin/python \
  tools/check_adbc_fipy_05_10.py
```

Result after independent-review remediation: all 66 exact/discrete mechanical
checks true; `timing_performed=false`,
`snapshot_written=false`, and `benchmark_windows=NO_MEASURED_BASIS`. This is a
functional/scaffold receipt only, not a graded result. Cross-backend floating
residuals are reported under `floating_diagnostics_not_gates`; they have no
pass/fail role.

BLT2 family increment complete on disk: added separate direct-DOS and composed
sample-weight adapters, registered both method-level protocol IDs for BLT2-05,
and added a non-timing driver covering host/algebraic, candidate/host, direct
histogram, bin-boundary, downstream-gradient, and explicit chain identities.

BLT2 functional run:

```text
/home/pchou/Documents/LLM/MatrixHarness/envs/blt2/bin/python \
  tools/check_adbc_blt2_04_05.py
```

Result after independent-review remediation: all 44 exact/discrete mechanical
checks true; `timing_performed=false`,
`snapshot_written=false`, and `benchmark_windows=NO_MEASURED_BASIS`. This is a
functional/scaffold receipt only, not a graded result. Cross-backend floating
residuals are reported under `floating_diagnostics_not_gates`; they have no
pass/fail role.

Stage 2 is complete only for the non-timing mechanical scaffold. It is not a
benchmark runner or a claim that the frozen benchmark is executable.

## Stage 3 — functional and correctness checks

Complete for non-timing mechanics. The two host-specific drivers exercised all
five candidate-neutral registry routes and candidate adapters against independent
host-side operators/identities. The derived machine manifest contains all four
static identities with `graded: false` and no result fields. Its `runner` fields
are `null`; the checker paths are separately labeled `mechanical_check` with
status `non_timing_non_grading`.

Fresh-process public discovery was also checked with:

```text
python3 tools/check_frozen4_registry_discovery.py
```

All five routes were present without importing JAX, FiPy, BoltzTraP2, or either
candidate implementation module eagerly.

## Independent-review remediation

The independent receipt at
`evidence/probes/2026-08-17-wave2a-frozen4-independent-review.md` remains
reviewer-owned and unmodified. The author surface now addresses every finding
that can be closed without measurement or new fixture authority:

- Removed the guessed ULP pass gate. Only exact/discrete/structural invariants
  decide these mechanical runs; raw floating residuals remain diagnostics with
  `pass_fail_role=none_NO_MEASURED_BASIS`.
- Reclassified both scripts as mechanical checks and set each formal manifest
  `runner` to `null` with an explicit pending status.
- Added FIPY-05 scalar objectives, surface values, active branch labels, exact
  surface rejection, and paired dtype-derived guards on both sides of tie and
  sign surfaces.
- Called the FIPY-10 composed objective at two deterministic, non-collinear
  dyadic inputs and added constant-Jacobian, additivity/superposition, and
  affine-residual checks.
- Replaced the proposed BLT2-04 symmetric control with an explicitly proposed
  asymmetric fixture and sparse basis probes that detect energy-axis reversal.
- Exercised BLT2-05 at base, reversed, doubled, and zero weight vectors; added
  addition/homogeneity identities and a direct histogram protocol that loads
  only `dos_weights`, never downstream `calc_cv`.
- Moved all five protocols to the public lazy registry seam and added a
  fresh-process discovery check that also prohibits eager candidate/host/JAX
  imports.
- Marked every exact fixture and dtype identity as
  `proposed_*_requires_owner_review`; none is represented as definition-frozen.

## Open items

- The exact proposed fixture and float64 identities require an owner/reviewer
  authority append before grading. The present source is an inspectable
  proposal, not definition authority.
- The formal benchmark runners remain absent. Implementing them requires the
  fixture authority above and separately authorized measured numeric windows,
  tuned-FD scan/range decisions, timing protocol, and snapshot/grade wiring.
- FIPY-10 tuned FD and exact sparse/manual transpose remain respectively the
  frozen benchmark no-AD and analytic/oracle companion arms; BLT2-05 tuned FD
  and closed form remain the no-AD and third arms. None was executed as a
  benchmark arm here.
- Scientific acceptance, L2 acceptance, provenance closure, performance, memory,
  and release status remain outside this implementation lane.

## Final status

`mechanical_scaffold_complete_not_graded_owner_review_pending`

No FD scan, timing run, window calibration, `results/verified/` write, scientific
acceptance, L2 acceptance, or release action was performed.
