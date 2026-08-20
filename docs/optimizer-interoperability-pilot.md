# SciPy-only optimizer interoperability pilot

Status: `public_pilot_non_authoritative`

This consumer-side pilot proves only that two existing public value/gradient
capabilities can drive one community optimizer through a small shared result
shape. It does not add an optimizer to `adshadow`, define a benchmark, or create
an optimizer platform.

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
and result records `second_order: not_used`; C-8 metadata does not select the
backend.

## Fixed public cases

### QuSpin

| Field | Frozen pilot value |
|---|---|
| Existing public problem | `ADBC-QUSPIN-02` |
| Existing capability | `pulse_control_gradient` |
| Objective | Piecewise-constant pulse infidelity |
| Parameter coordinate | Eight float64 controls `u` in time-slice order |
| Host setup | Public `q2_build()`, `L=5`, `T=6`, `P=8`, `dt=0.75` |
| `x0` | Public `q2_control_pi(P=8)` |
| Bounds / constraints | `None` / empty tuple |
| Optimizer | SciPy `L-BFGS-B` |
| Stopping | `maxiter=100`, `ftol=1e-12`, `gtol=1e-8`, `tol=None` |
| Environment | Python 3.12.13; NumPy 2.5.2; SciPy 1.18.0; JAX/JAXlib 0.11.0; QuSpin 1.0.1; quspin-extensions 0.1.8; parallel-sparse-tools 0.2.5 |

### FiPy

| Field | Frozen pilot value |
|---|---|
| Existing public problem | `ADBC-FIPY-01` |
| Existing capability | `block_diffusivity_solve` |
| Objective | Half summed squared observation misfit |
| Host parameter coordinate | Eight positive block diffusivities `p` in mesh-block order |
| Optimizer coordinate | `q=log(p)`, with `p=exp(q)` and the chain rule in the host case builder |
| `x0` | Public `log(params_start_01(8))` |
| Bounds / constraints | `None` / empty tuple; positivity is the public log parameterization |
| Optimizer | SciPy `L-BFGS-B` |
| Stopping | `maxiter=200`, `ftol=1e-14`, `gtol=1e-12`, `tol=None` |
| Host solver controls | `LIN_TOL=1e-14`, `LIN_ITER=5000`, still owned by `fipy_fixture.py` |
| Environment | Python 3.12.8; NumPy 2.5.2; SciPy 1.18.0; JAX/JAXlib 0.11.0; FiPy 4.0.3 |

The public adapter/objective source is pinned to bench commit
`2d0448e577789ecc70d2a0abbbcf6e127da804c3`; the candidate package sources are
QuSpin `05f9b4c616ea81da7e0fdf09a7bd16eceb3b7a09` and FiPy
`7bfcb0ab53e25f65fa9e2ce0fa87ef55dcc40c0c`. The C-8 core baseline is
`b75abcab9e51452e582d31dfdc773e96b7bd0785` and is not used for optimizer
selection or second-order routing.

## Ownership boundary

Host-specific objective construction, parameter packing, constraints, optimizer
stopping controls, and solver tolerances live in
`optimizer_pilot_cases.py` or the existing public fixture/adapter modules. The
generic interoperability module has no QuSpin/FiPy imports or constants. Nothing
is added to `adshadow` core, a registry, or a plugin system.

## Public commands

Run each case in its own pinned host environment. Outputs must stay outside the
repository:

```bash
PYTHONPATH="$PWD:$PWD/src" \
QUSPIN_AD_ROOT=/home/pchou/Documents/LLM/quspin-ad \
/home/pchou/Documents/LLM/quspin-ad-env/bin/python \
  tools/run_optimizer_pilot.py --case quspin --out /tmp/quspin-optimizer-pilot.json

MPLCONFIGDIR=/tmp/mplconfig-p7-fipy \
PYTHONPATH="$PWD:$PWD/src" \
FIPY_AD_ROOT=/home/pchou/Documents/LLM/fipy-ad \
/home/pchou/Documents/LLM/fipy-ad-env/bin/python \
  tools/run_optimizer_pilot.py --case fipy --out /tmp/fipy-optimizer-pilot.json
```

The CLI resolves symlinks and refuses to write inside the repository. It emits
a non-authoritative record with normalized fields and a JSON-compatible
rendering of the original SciPy result; the in-process
`OptimizationResult.raw_result` remains the actual SciPy `OptimizeResult`
object.

## Nonclaims

- No hidden, custody, grading, benchmark-window, verified-result, or registry
  input is read or run.
- Normal termination establishes interoperability mechanics only, not numerical
  correctness, scientific validity, performance, benchmark status, acceptance,
  or release readiness.
- These two cases do not justify a new repository, multiple backends, plugin
  discovery, or optimizer policy in the registry.
- No second-order capability is exercised or used for backend selection.
