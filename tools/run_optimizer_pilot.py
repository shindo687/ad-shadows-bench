#!/usr/bin/env python3
"""Run one public, non-authoritative SciPy optimizer interoperability case."""

from __future__ import annotations

import argparse
import json
import os
import sys


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from ad_shadows_bench.optimizer_pilot_cases import run_pilot_case  # noqa: E402


NONCLAIMS = [
    "non-authoritative public optimizer interoperability pilot only",
    "no benchmark, performance, scientific-correctness, acceptance, or release claim",
    "no second-order routing or backend selection; second_order is not_used",
    "no hidden, custody, grading, benchmark-window, verified-result, or registry input",
]


def _outside_repo(path: str) -> str:
    repo = os.path.realpath(REPO)
    target = os.path.realpath(os.path.abspath(path))
    if os.path.commonpath([repo, target]) == repo:
        raise ValueError("pilot output must be outside the repository")
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=("quspin", "fipy"), required=True)
    parser.add_argument("--out", help="optional output path outside the repository")
    args = parser.parse_args()

    run = run_pilot_case(args.case)
    record = {
        "record_kind": "non_authoritative_optimizer_interoperability_pilot_v0",
        "metadata": run["metadata"],
        "result": run["optimization_result"].to_record(),
        "nonclaims": NONCLAIMS,
    }
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
    if args.out:
        target = _outside_repo(args.out)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
