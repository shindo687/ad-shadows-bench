"""Strict-JSON codec for saved OpenPNM paper-workflow snapshots.

JSON has no representation for IEEE-754 non-finite values.  The only
non-finite value in the committed reference snapshots is positive infinity,
which is represented on disk by ``{\"$openpnm_nonfinite_float\":
\"positive-infinity\"}``.  Readers recover ``math.inf`` so comparisons retain
the original physical/result semantics rather than substituting a finite
sentinel.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


NONFINITE_FLOAT_KEY = "$openpnm_nonfinite_float"
POSITIVE_INFINITY = "positive-infinity"


def _reject_nonstandard_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def _decode_special_float(value: dict[str, Any]) -> Any:
    if NONFINITE_FLOAT_KEY not in value:
        return value
    if set(value) != {NONFINITE_FLOAT_KEY}:
        raise ValueError("non-finite float tag must not contain other keys")
    if value[NONFINITE_FLOAT_KEY] != POSITIVE_INFINITY:
        raise ValueError("unsupported non-finite float tag")
    return math.inf


def _encode_special_float(value: Any) -> Any:
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        if math.isinf(value) and value > 0:
            return {NONFINITE_FLOAT_KEY: POSITIVE_INFINITY}
        raise ValueError("only positive infinity is permitted in a snapshot")
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("snapshot object keys must be strings")
        return {key: _encode_special_float(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_encode_special_float(item) for item in value]
    return value


def read_snapshot(path: Path) -> Any:
    """Read strict JSON and restore the explicit positive-infinity tag."""

    return json.loads(
        path.read_text(encoding="utf-8"),
        parse_constant=_reject_nonstandard_constant,
        object_hook=_decode_special_float,
    )


def write_snapshot(path: Path, payload: Any) -> None:
    """Write a strict-JSON snapshot, preserving positive infinity exactly."""

    encoded = _encode_special_float(payload)
    path.write_text(
        json.dumps(encoded, allow_nan=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
