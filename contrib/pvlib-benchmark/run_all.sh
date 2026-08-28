#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
python_bin="${PYTHON_BIN:-$root/environment/.venv/bin/python}"

export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export PYTHONDONTWRITEBYTECODE=1

cd "$root/task-repo"
"$python_bin" route-open-v0.4/verify_scope_v0_4.py --scope PACKAGE_SCOPE.json
"$python_bin" route-open-v0.4/verify_route_contract.py \
  --scope PACKAGE_SCOPE.json --policy ROUTE_POLICY.json --task-only
"$python_bin" validate_public_authoring.py
"$python_bin" -m unittest discover -s tests -v
"$python_bin" verify_manifest.py

cd "$root"
"$python_bin" api/build_inventory.py --upstream upstream --output API_INVENTORY.json

cd "$root/upstream"
PYTHONPATH="$root/api" \
PVLIB_API_INVENTORY="$root/API_INVENTORY.json" \
PVLIB_API_TRACE_OUTPUT="$root/results/upstream-api-trace.json" \
"$python_bin" -m pytest -q -p no:cacheprovider -p api_trace_plugin \
  --disable-warnings --maxfail=20 | tee "$root/results/upstream-tests.log"

cd "$root"
PYTHONPATH="$root/api" \
PVLIB_API_INVENTORY="$root/API_INVENTORY.json" \
PVLIB_API_TRACE_OUTPUT="$root/results/gap-api-trace.json" \
"$python_bin" -m pytest -q -p no:cacheprovider -p api_trace_plugin \
  api/test_gap_closers.py

"$python_bin" api/build_coverage_ledger.py \
  --inventory API_INVENTORY.json \
  --official-trace results/upstream-api-trace.json \
  --gap-trace results/gap-api-trace.json \
  --output COVERAGE_LEDGER.json

"$python_bin" integration/task-entry/runtests.py \
  --output integration/task-entry/fresh-output.json
"$python_bin" integration/official-workflows/runtests.py \
  --expected integration/official-workflows/expected.json \
  --output integration/official-workflows/fresh-output.json
