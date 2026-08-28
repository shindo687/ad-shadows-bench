"""Strict-JSON codec for saved OpenPNM paper-workflow snapshots.

JSON has no representation for IEEE-754 non-finite values.  The only
non-finite value in the committed reference snapshots is positive infinity,
which is represented on disk by ``{\"$openpnm_nonfinite_float\":
\"positive-infinity\"}``.  Readers recover ``math.inf`` so comparisons retain
the original physical/result semantics rather than substituting a finite
sentinel.

This module enforces the encoding contract only: standard JSON syntax, unique
object keys, and the single positive-infinity tag below.  It deliberately does
not validate ``snapshot-schema.json``.  Repository verification applies that
separate schema to the committed paper-workflow snapshots.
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


def _decode_object_pairs(pairs: list[tuple[str, Any]]) -> Any:
    """Reject duplicate keys before decoding a special-float object."""

    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate object key: {key}")
        value[key] = item
    return _decode_special_float(value)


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
    """Read duplicate-free strict JSON and restore the positive-infinity tag.

    This codec reader does not claim snapshot-schema validation; the shipped
    repository verification test performs that check on committed snapshots.
    """

    return json.loads(
        path.read_text(encoding="utf-8"),
        parse_constant=_reject_nonstandard_constant,
        object_pairs_hook=_decode_object_pairs,
    )


def write_snapshot(path: Path, payload: Any) -> None:
    """Write a strict-JSON snapshot, preserving positive infinity exactly."""

    encoded = _encode_special_float(payload)
    path.write_text(
        json.dumps(encoded, allow_nan=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
