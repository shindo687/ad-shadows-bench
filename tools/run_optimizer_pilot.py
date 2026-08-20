#!/usr/bin/env python3
"""Run one caller-injected, non-authoritative SciPy optimizer pilot."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from ad_shadows_bench.optimizer_interop import ObjectiveOracle  # noqa: E402
from ad_shadows_bench.optimizer_pilot_cases import run_pilot_case  # noqa: E402


NONCLAIMS = [
    "non-authoritative public optimizer interoperability pilot only",
    "no benchmark, performance, scientific-correctness, acceptance, or release claim",
    "no second-order routing or backend selection; second_order is not_used",
    "no hidden, custody, grading, benchmark-window, verified-result, or registry input",
    "synthetic wiring does not establish host-run evidence",
]


def _outside_repo(path: str) -> str:
    repo = os.path.realpath(REPO)
    target = os.path.realpath(os.path.abspath(path))
    if os.path.commonpath([repo, target]) == repo:
        raise ValueError("pilot output must be outside the repository")
    return target


def _load_oracle(factory_spec: str, case: str) -> ObjectiveOracle:
    module_name, separator, attribute = factory_spec.partition(":")
    if not separator or not module_name or not attribute:
        raise ValueError("--oracle-factory must be MODULE:CALLABLE")
    factory = getattr(importlib.import_module(module_name), attribute)
    if not callable(factory):
        raise TypeError("--oracle-factory target must be callable")
    oracle = factory(case)
    if not isinstance(oracle, ObjectiveOracle):
        raise TypeError("--oracle-factory must return an ObjectiveOracle")
    return oracle


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=("quspin", "fipy"), required=True)
    parser.add_argument(
        "--oracle-factory",
        required=True,
        help="installed candidate-visible MODULE:CALLABLE returning ObjectiveOracle(case)",
    )
    parser.add_argument("--out", help="optional output path outside the repository")
    args = parser.parse_args()

    target = _outside_repo(args.out) if args.out else None
    oracle = _load_oracle(args.oracle_factory, args.case)
    run = run_pilot_case(args.case, oracle)
    record = {
        "record_kind": "non_authoritative_optimizer_interoperability_pilot_v0",
        "metadata": run["metadata"],
        "result": run["optimization_result"].to_record(),
        "nonclaims": NONCLAIMS,
    }
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
    if target:
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
