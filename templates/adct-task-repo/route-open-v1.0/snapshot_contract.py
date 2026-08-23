"""Reference ownership and task-frozen output controls for route-open v1.0.

The snapshot object stores a private frozen representation.  Every materialization
is newly allocated, so caller mutation and re-enabling NumPy write flags cannot
alter the verified identity or a later materialization.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np


@dataclass(frozen=True)
class FileMaterial:
    """Captured file bytes, detached from the source path."""

    name: str
    content: bytes
    sha256: str


@dataclass(frozen=True)
class TaskFrozenOutputPolicy:
    """Generic task-owned numeric boundary; no dtype is globally preferred."""

    numeric_type: str
    dtype: str
    shape: tuple[int, ...]
    finite: bool = True

    def __post_init__(self) -> None:
        if self.numeric_type not in {"real", "complex", "integer"}:
            raise ValueError("numeric_type must be real, complex, or integer")
        if not self.dtype:
            raise ValueError("dtype must be task-frozen")
        if any(not isinstance(item, int) or item < 0 for item in self.shape):
            raise ValueError("shape dimensions must be non-negative integers")
        if self.finite is not True:
            raise ValueError("route-open v1.0 outputs must require finiteness")


def _freeze(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        material = np.array(value, copy=True, order="C")
        return (
            "ndarray",
            material.dtype.str,
            tuple(material.shape),
            material.tobytes(order="C"),
        )
    if isinstance(value, np.generic):
        return _freeze(np.asarray(value))
    if isinstance(value, Path):
        content = value.read_bytes()
        return (
            "file",
            value.name,
            hashlib.sha256(content).hexdigest(),
            content,
        )
    if isinstance(value, Mapping):
        frozen_items = tuple((str(key), _freeze(item)) for key, item in value.items())
        if len({key for key, _ in frozen_items}) != len(frozen_items):
            raise ValueError("snapshot mapping keys are ambiguous after string conversion")
        return ("mapping", frozen_items)
    if isinstance(value, list):
        return ("list", tuple(_freeze(item) for item in value))
    if isinstance(value, tuple):
        return ("tuple", tuple(_freeze(item) for item in value))
    if isinstance(value, set):
        frozen = [_freeze(item) for item in value]
        frozen.sort(key=_identity_bytes)
        return ("set", tuple(frozen))
    if isinstance(value, frozenset):
        frozen = [_freeze(item) for item in value]
        frozen.sort(key=_identity_bytes)
        return ("frozenset", tuple(frozen))
    snapshotter = getattr(value, "__adshadow_snapshot__", None)
    if callable(snapshotter):
        material = snapshotter()
        if material is value:
            raise ValueError("opaque snapshot must not return the original handle")
        return ("opaque", _freeze(material))
    if value is None or isinstance(value, (bool, int, str, bytes)):
        return (type(value).__name__, value)
    if isinstance(value, float):
        if not np.isfinite(value):
            raise ValueError("non-finite snapshot scalar is forbidden")
        return ("float", value)
    if isinstance(value, complex):
        if not np.isfinite(value.real) or not np.isfinite(value.imag):
            raise ValueError("non-finite snapshot scalar is forbidden")
        return ("complex", value.real, value.imag)
    raise TypeError(
        "mutable or opaque call input must implement __adshadow_snapshot__"
    )


def _identity_value(value: Any) -> Any:
    tag = value[0]
    if tag == "ndarray":
        return [tag, value[1], list(value[2]), value[3].hex()]
    if tag == "file":
        return [tag, value[1], value[2], value[3].hex()]
    if tag == "mapping":
        return [tag, [[key, _identity_value(item)] for key, item in value[1]]]
    if tag in {"list", "tuple", "set", "frozenset"}:
        return [tag, [_identity_value(item) for item in value[1]]]
    if tag == "opaque":
        return [tag, _identity_value(value[1])]
    if tag == "bytes":
        return [tag, value[1].hex()]
    return list(value)


def _identity_bytes(value: Any) -> bytes:
    return json.dumps(
        _identity_value(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _materialize(value: Any) -> Any:
    tag = value[0]
    if tag == "ndarray":
        result = np.frombuffer(value[3], dtype=np.dtype(value[1])).copy()
        return result.reshape(value[2])
    if tag == "file":
        return FileMaterial(name=value[1], sha256=value[2], content=bytes(value[3]))
    if tag == "mapping":
        return {key: _materialize(item) for key, item in value[1]}
    if tag == "list":
        return [_materialize(item) for item in value[1]]
    if tag == "tuple":
        return tuple(_materialize(item) for item in value[1])
    if tag == "set":
        return {_materialize(item) for item in value[1]}
    if tag == "frozenset":
        return frozenset(_materialize(item) for item in value[1])
    if tag == "opaque":
        return _materialize(value[1])
    if tag == "NoneType":
        return None
    if tag == "bytes":
        return bytes(value[1])
    if tag == "complex":
        return complex(value[1], value[2])
    return value[1]


@dataclass(frozen=True)
class VerifiedSnapshot:
    """Candidate-owned identity with defensive rematerialization."""

    _frozen: Any
    sha256: str

    @classmethod
    def capture(cls, value: Any) -> "VerifiedSnapshot":
        frozen = _freeze(value)
        return cls(frozen, hashlib.sha256(_identity_bytes(frozen)).hexdigest())

    def materialize(self) -> Any:
        return _materialize(self._frozen)


def capture_prepared_state(value: Any) -> VerifiedSnapshot:
    """Capture candidate-owned prepared state before it can be observed."""

    return VerifiedSnapshot.capture(value)


def capture_call_inputs(
    *,
    x: Any,
    tangent: Any = None,
    cotangent: Any = None,
    nested_buffers: Any = None,
    files: Any = None,
    opaque_handle_material: Any = None,
) -> VerifiedSnapshot:
    """Capture all call inputs before a lock, dispatch, callback, await, or gap."""

    return VerifiedSnapshot.capture(
        {
            "x": x,
            "declared_tangent": tangent,
            "declared_cotangent": cotangent,
            "nested_buffers": nested_buffers,
            "files": files,
            "opaque_handle_material": opaque_handle_material,
        }
    )


def validate_numeric_output(
    value: Any, policy: TaskFrozenOutputPolicy
) -> np.ndarray:
    """Fail closed on type, dtype, shape, or finiteness before user exposure."""

    if not isinstance(value, (np.ndarray, np.generic)):
        raise TypeError("output must be an explicit numeric array or scalar")
    material = np.asarray(value)
    if material.dtype != np.dtype(policy.dtype):
        raise TypeError(
            f"output dtype {material.dtype} differs from task-frozen {policy.dtype}"
        )
    if material.shape != policy.shape:
        raise ValueError(
            f"output shape {material.shape} differs from task-frozen {policy.shape}"
        )
    if policy.numeric_type == "real" and material.dtype.kind != "f":
        raise TypeError("output numeric type differs from task-frozen real")
    if policy.numeric_type == "complex" and material.dtype.kind != "c":
        raise TypeError("output numeric type differs from task-frozen complex")
    if policy.numeric_type == "integer" and material.dtype.kind not in "iu":
        raise TypeError("output numeric type differs from task-frozen integer")
    if policy.finite and not bool(np.all(np.isfinite(material))):
        raise ValueError("output contains non-finite values")
    return material
