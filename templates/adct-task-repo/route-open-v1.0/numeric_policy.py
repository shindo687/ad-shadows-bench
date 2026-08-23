"""Closed numeric representations shared by v1.0 schema and runtime checks."""

from __future__ import annotations

from typing import Any

import numpy as np


OUTPUT_DTYPES = frozenset(
    {
        "int8",
        "int16",
        "int32",
        "int64",
        "uint8",
        "uint16",
        "uint32",
        "uint64",
        "float16",
        "float32",
        "float64",
        "complex64",
        "complex128",
    }
)
SNAPSHOT_ARRAY_DTYPES = OUTPUT_DTYPES | {"bool"}
NUMERIC_TYPE_KINDS = {
    "real": frozenset({"f"}),
    "complex": frozenset({"c"}),
    "integer": frozenset({"i", "u"}),
}


def resolve_output_dtype(numeric_type: str, dtype_name: Any) -> np.dtype:
    if numeric_type not in NUMERIC_TYPE_KINDS:
        raise ValueError("numeric_type must be real, complex, or integer")
    if not isinstance(dtype_name, str):
        raise TypeError("dtype must be a closed canonical string")
    if dtype_name not in OUTPUT_DTYPES:
        raise TypeError(f"unsupported task-frozen output dtype: {dtype_name!r}")
    dtype = np.dtype(dtype_name)
    if dtype.fields is not None or dtype.hasobject:
        raise TypeError(f"unsupported task-frozen output dtype: {dtype_name!r}")
    if dtype.kind not in NUMERIC_TYPE_KINDS[numeric_type]:
        raise ValueError(
            f"numeric_type {numeric_type!r} is incompatible with dtype {dtype_name!r}"
        )
    return dtype


def resolve_snapshot_array_dtype(dtype_like: Any) -> np.dtype:
    dtype = np.dtype(dtype_like)
    if (
        dtype.hasobject
        or dtype.fields is not None
        or dtype.subdtype is not None
        or dtype.name not in SNAPSHOT_ARRAY_DTYPES
    ):
        raise TypeError(f"unsupported ndarray dtype for snapshot: {dtype}")
    return dtype
