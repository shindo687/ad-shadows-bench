# SciPy-only optimizer interoperability pilot

Status: `generic_interop_tested_host_runs_pending_candidate_visible_provider`

This is a consumer-side, first-order SciPy pilot. It proves only the generic
value/gradient wiring and result normalization. It does not add an optimizer to
the shared core, define a benchmark, or create an optimizer platform.

## Shared consumer surface

`src/ad_shadows_bench/optimizer_interop.py` contains exactly four public
abstractions:

- `ObjectiveOracle`: scalar value and same-coordinate gradient callbacks;
- `ParameterSpace`: optimizer-coordinate `x0`, bounds, constraints, and a
  parameterization label;
- `OptimizerAdapter`: a concrete `scipy.optimize.minimize` invocation using
  separate `fun` and `jac` callbacks;
- `OptimizationResult`: normalized `x`, objective, status,
  iterations/evaluations, plus the original SciPy `OptimizeResult`.

The optimizer adapter passes no Hessian or Hessian-vector product. Every case
and result records `second_order: not_used`; no second-order metadata selects a
backend.

## Pending public host cases

The consumer-side host case builder owns public parameterization, `x0`, bounds,
constraints, stopping controls, and host solver controls. The caller must
inject an installed, candidate-visible `ObjectiveOracle` built against the
public task contract. This repository never locates, imports, runs, or pins a
candidate implementation.

| Case | Required injected `objective_id` | Host-owned coordinate and start | Optimizer / stopping | Actual host run |
|---|---|---|---|---|
| QuSpin | `ADBC-QUSPIN-02:optimizer:u/P=8` | Eight float64 controls in time-slice order; `q2_control_pi(P=8)` | `L-BFGS-B`; `maxiter=100`, `ftol=1e-12`, `gtol=1e-8` | Pending installed candidate-visible provider |
| FiPy | `ADBC-FIPY-01:optimizer:q/N=8` | `q=log(p)` in eight-block host order; `log(params_start_01(8))` | `L-BFGS-B`; `maxiter=200`, `ftol=1e-14`, `gtol=1e-12` | Pending installed candidate-visible provider |

For FiPy, positivity remains the public log parameterization; the host builder
also retains the public solver controls. Neither case has an actual host-run
claim until an installed provider is supplied and its separate public receipt
records that run. Synthetic injection tests exercise wiring only and are not
host evidence. The case builder checks the injected `objective_id` before any
host import or environment check, so a provider for the other case or coordinate
fails closed rather than silently optimizing the wrong objective.

## Caller injection

An installed provider exposes a factory accepting the requested case name and
returning an `ObjectiveOracle` in that case's frozen coordinate:

```python
def build_oracle(case: str) -> ObjectiveOracle:
    ...
```

Run the public CLI with its importable factory:

```bash
PYTHONPATH="$PWD:$PWD/src" \
python tools/run_optimizer_pilot.py \
  --case quspin \
  --oracle-factory installed_candidate_oracle:build_oracle \
  --out /tmp/quspin-optimizer-pilot.json
```

The CLI resolves the factory only through the installed Python import system
and refuses to write output inside this repository. It emits a
non-authoritative record with normalized fields and a JSON-compatible rendering
of the original SciPy result; the in-process `OptimizationResult.raw_result`
remains the actual SciPy `OptimizeResult` object.

## Nonclaims

- No hidden, custody, grading, benchmark-window, verified-result, or registry
  input is read or run.
- Normal termination establishes interoperability mechanics only, not numerical
  correctness, scientific validity, performance, benchmark status, acceptance,
  or release readiness.
- Generic wiring tests and a synthetic provider do not establish a QuSpin or
  FiPy host run.
- These two case configurations do not justify a new repository, multiple
  backends, plugin discovery, or optimizer policy in the registry.
- No second-order capability is exercised or used for backend selection.
