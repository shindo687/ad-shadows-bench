# QuSpin v1 public-unit Stage A status

## Exact binding

- benchmark base: `646bf54adb48a19d3ed2ad8e967c4982ba894f23`, tree
  `80fe7d0d48e04eeab6a135112ba41861cc8b8845`
- Problem: `7e6401a954adaaf760b21d38c23478d8af20d0a0`, tree
  `1f4efe4e83715dc627e0ee2542ac583de79d7e2c`
- Candidate metadata only: package main
  `cca965beeb2c8a3d34f6a8ef89cee767070c585f`, tree
  `91ffd96cd636832f0aa8744924a0b1fa9e88ed5d`, version `0.1.0`, wheel
  SHA-256 `41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af`
- Host: QuSpin `1.0.1@f0a5bf4adeb84a12855760059ee20078d2aa0d63`,
  tree `ff0516a4ef8a97222c470569bc83a80d9a8f3cfb`
- author branch:
  `qualification/quspin-v1-cca965b-public-surface-stage-a-20260828`

## Stage A outputs

- exact public-surface contract and inventory: 24 top-level `__all__` exports
  plus `__version__`, denominator 25;
- 20 prepared cases: 2 release-surface, 12 Candidate-independent science, and
  6 documented error-boundary cases;
- schemas for the surface contract, case bundle, independent calibration, and
  later raw exact-wheel observations;
- a transport-only adapter that binds the verified wheel payload byte-for-byte
  to a controlled installed distribution and top-level module origin, imports
  only top-level `quspin_ad`, maps fixture/return/error representations, retains
  deterministic per-call/per-entry/total accounting, and owns no science,
  oracle, tolerance, verdict, repair, or timing logic;
- NumPy/SciPy/analytic references with per-case and whole-snapshot digests;
- mutation controls for missing/extra exports, wrong version, wrong artifact
  digest, altered references, forbidden Candidate submodule imports, and an
  invalid Stage A execution state.

## Author checks

- `python3 tools/check_quspin_v1_release_stage_a.py`: PASS; 25 surface items,
  20 cases, 7 negative controls, 0 Candidate executions.
- `pytest -q tests/test_quspin_v1_release_stage_a.py`: `13 passed`.
- `PYTHONPATH=.:src pytest -q`: `479 passed, 1 failed`.
- The single full-suite failure is
  `tests/test_quspin_performance_q07_spatial.py::test_frozen_formal_receipt_recomputes_every_recorded_scientific_field`:
  the frozen unrelated Q07 receipt records NumPy `2.3.3`, while the author
  environment has NumPy `2.1.2`.
- A clean detached worktree at the exact benchmark base reproduced the same
  single test failure and exact environment field mismatch.  This is recorded
  as `pre-existing_environment_identity_nonblocker`; no Q07 file, dependency,
  or receipt was changed.
- `git diff --check` and Python byte compilation of all four new Python modules
  pass.

## Boundary and next gate

`execution_authorized` remains `false`.  Candidate source, tests, examples,
evidence, artifacts, wheel contents, installed runtime, and prior QuSpin
v0.1.2 adapter/denominator/results were not read, reused, imported, installed,
or executed.  Error cases bind documented exception types/classification only,
not error messages.

The next valid action is a fresh Candidate-unseen source review of this exact
branch/MR.  Stage A does not authorize exact-wheel execution, create a
Candidate observation, or grant a Public Benchmark, Examiner, registration,
or release verdict.
