#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
venv_root="$root/environment/.venv"
if [[ -n "${PYTHON_BIN:-}" ]]; then
  python_bin="$PYTHON_BIN"
else
  bootstrap_python="${BOOTSTRAP_PYTHON:-python3}"
  "$bootstrap_python" "$root/environment/bootstrap_replay.py"
  python_bin="$venv_root/bin/python"
fi
output_root="${RUN_OUTPUT_DIR:-$venv_root/results}"
mkdir -p "$output_root"

export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}"

cd "$root"
"$python_bin" -m unittest -v integration/replay_contract_tests.py
"$python_bin" integration/task-entry/runtests.py \
  --output "$output_root/task-entry.json"
"$python_bin" integration/official-workflows/runtests.py \
  --expected integration/official-workflows/expected.json \
  --output "$output_root/official-workflows.json"
