#!/usr/bin/env python3
"""Compare a fresh FiPy run with the preserved source output."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
OBSERVATIONAL_FIELDS = frozenset({"wall_seconds", "max_rss_kib"})


def compare(stored: object, fresh: object, path: str = "$") -> None:
    if isinstance(stored, dict) and isinstance(fresh, dict):
        stored_keys = set(stored) - OBSERVATIONAL_FIELDS
        fresh_keys = set(fresh) - OBSERVATIONAL_FIELDS
        if stored_keys != fresh_keys:
            raise AssertionError(f"{path}: key mismatch: {stored_keys ^ fresh_keys}")
        for key in sorted(stored_keys):
            compare(stored[key], fresh[key], f"{path}.{key}")
        return
    if isinstance(stored, list) and isinstance(fresh, list):
        if len(stored) != len(fresh):
            raise AssertionError(f"{path}: length {len(fresh)} != {len(stored)}")
        for index, (stored_item, fresh_item) in enumerate(zip(stored, fresh)):
            compare(stored_item, fresh_item, f"{path}[{index}]")
        return
    if (
        isinstance(stored, (int, float))
        and not isinstance(stored, bool)
        and isinstance(fresh, (int, float))
        and not isinstance(fresh, bool)
    ):
        if not math.isclose(float(stored), float(fresh), rel_tol=1e-12, abs_tol=1e-12):
            raise AssertionError(f"{path}: {fresh!r} != {stored!r}")
        return
    if stored != fresh:
        raise AssertionError(f"{path}: {fresh!r} != {stored!r}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", type=Path, required=True)
    parser.add_argument("--stored", type=Path, default=HERE / "fresh-output.json")
    args = parser.parse_args()
    stored = json.loads(args.stored.read_text())
    fresh = json.loads(args.fresh.read_text())
    compare(stored, fresh)
    if fresh["candidate_imports"] != 0 or fresh["candidate_calls"] != 0:
        raise AssertionError("Candidate access is not 0/0")
    print("stored-output regression PASS: 1/1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
