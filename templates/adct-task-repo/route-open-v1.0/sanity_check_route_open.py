#!/usr/bin/env python3
"""Public mechanics controls for route-open v1.0 task materialization."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from snapshot_contract import (  # noqa: E402
    TaskFrozenOutputPolicy,
    VerifiedSnapshot,
    validate_numeric_output,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_for_sanity", ROOT / "verify_scope_v1.py")
ROUTE = _load_module("_adct_route_v10_for_sanity", ROOT / "verify_route_contract_v1.py")
LEDGER = _load_module("_adct_ledger_v10_for_sanity", ROOT / "verify_review_ledger_v1.py")


def run_self_tests() -> list[str]:
    """Static/public controls; independent reviewer attacks remain authoritative."""

    failures: list[str] = []
    if SCOPE.validation_errors(SCOPE.EXAMPLE) != ([], []):
        failures.append("scope example is invalid")
    if ROUTE.task_contract_errors(SCOPE.EXAMPLE, ROUTE.POLICY_EXAMPLE):
        failures.append("route policy example is invalid")
    if LEDGER.validation_errors(SCOPE.EXAMPLE, LEDGER.EXAMPLE) != ([], []):
        failures.append("review ledger example is invalid")

    source = {"nested": [np.asarray([1.0], dtype=np.float32)]}
    snapshot = VerifiedSnapshot.capture(source)
    source["nested"][0][0] = 2.0
    if snapshot.materialize()["nested"][0].item() != 1.0:
        failures.append("deep snapshot retained caller alias")

    policy = TaskFrozenOutputPolicy("real", "float32", (1,), True)
    try:
        validate_numeric_output(np.asarray([1.0], dtype=np.float32), policy)
    except (TypeError, ValueError):
        failures.append("task-frozen float32 positive was rejected")
    for invalid in (
        np.asarray([1.0], dtype=np.float64),
        np.asarray([np.inf], dtype=np.float32),
    ):
        try:
            validate_numeric_output(invalid, policy)
        except (TypeError, ValueError):
            continue
        failures.append("invalid task-frozen output was accepted")
    return failures


def main() -> int:
    failures = run_self_tests()
    if failures:
        for failure in failures:
            print(failure, file=sys.stderr)
        return 1
    print("route-open v1.0 public sanity controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
