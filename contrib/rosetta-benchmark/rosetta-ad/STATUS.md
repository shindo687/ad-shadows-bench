# Rosetta AD bounded surrogate status

**Date:** 2026-08-29  
**Candidate:** `rosetta-ad` 0.1.0  
**Scope:** Flex ddG four-state score-table arithmetic and score-weight
calibration gradient (`ADBC-ROSETTA-01`).

## Remote execution

No Python, unittest, benchmark, or candidate execution was run on the local
workstation. The files were copied to `/tmp/rosetta-ad-20260829` and executed
over SSH with Python 3.6.8 and NumPy 1.19.5:

```text
cd /tmp/rosetta-ad-20260829/public-v1
python3 run_public.py --case cases.json --output result.json
cd /tmp/rosetta-ad-20260829
PYTHONPATH=/tmp/rosetta-ad-20260829 python3 -m unittest -v test_flex_ddg.py
```

| target | SSH result | public cases | deterministic replay | FD best max error | unit tests |
|---|---|---:|---:|---:|---:|
| `ecs2` | reachable (`iZ0jlgfvqa6iubcycpvb9hZ`) | 4/4 pass | pass | `4.49293380277993e-16` | 4/4 pass |
| `ecs3` | unreachable: connection closed | not run | — | — | — |
| `ecs4` | unreachable: connection closed | not run | — | — | — |
| `ecs5` | unreachable: connection closed | not run | — | — | — |
| `ecs6` | unreachable: connection closed | not run | — | — | — |
| `ecs7` | unreachable: connection closed | not run | — | — | — |
| `ecs8` | reachable (`iZ0jlgfvqa6iubcycpvb9bZ`) | 4/4 pass | pass | `4.49293380277993e-16` | 4/4 pass |
| `ecs9` | reachable (`iZ0jlgfvqa6iubcycpvb9aZ`) | 4/4 pass | pass | `4.49293380277993e-16` | 4/4 pass |
| `ecs10` | reachable (`iZ0jlgfvqa6iubcycpvb99Z`) | 4/4 pass | pass | `4.49293380277993e-16` | 4/4 pass |

The four reachable hosts returned the same loss (`0.03788675`) and all
candidate-vs-independent-oracle checks passed. Per-host JSON receipts are kept
under `results/remote/`.

## Runtime boundary

On each reachable host, `command -v rosetta_scripts` returned no executable and
`import rosetta` failed with `ModuleNotFoundError`. The receipt therefore sets
`licensed_rosetta_executed: false`. This work validates only the bounded
post-extraction arithmetic and AD implementation; it does **not** reproduce the
published 1JTG result, install Rosetta, or establish Rosetta/PyRosetta package
support.

