"""Thin exact-wheel transport adapter for the QuSpin v1 public-unit evaluator.

This module owns artifact hashing, top-level module loading, public-surface
enumeration, fixture transport, return-value transport, and error capture.  It
does not contain scientific fixtures, references, tolerances, verdict logic,
repairs, or timing.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

import numpy as np


EXPECTED_WHEEL_SHA256 = (
    "41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af"
)
EXPECTED_VERSION = "0.1.0"
TOP_LEVEL_MODULE = "quspin_ad"

_ARRAY_DTYPES = {
    "bool": np.bool_,
    "int64": np.int64,
    "float64": np.float64,
    "complex128": np.complex128,
}


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 of an artifact without opening it as an archive."""

    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_exact_wheel(
    path: str | Path,
    expected_sha256: str = EXPECTED_WHEEL_SHA256,
) -> dict[str, str]:
    """Verify only the byte identity of the supplied wheel path."""

    artifact = Path(path)
    if not artifact.is_file():
        raise FileNotFoundError(f"wheel is not a regular file: {artifact}")
    actual = sha256_file(artifact)
    if actual != expected_sha256:
        raise ValueError(
            f"wheel SHA-256 mismatch: expected {expected_sha256}, observed {actual}"
        )
    return {"path": str(artifact.resolve()), "sha256": actual}


def import_top_level_candidate() -> ModuleType:
    """Import the one permitted Candidate module."""

    return importlib.import_module(TOP_LEVEL_MODULE)


def validate_public_surface(
    module: ModuleType,
    expected_all: Sequence[str],
    expected_version: str = EXPECTED_VERSION,
) -> dict[str, Any]:
    """Validate the exact top-level denominator without invoking an entry."""

    raw_all = getattr(module, "__all__", None)
    if not isinstance(raw_all, (list, tuple)):
        raise TypeError("top-level __all__ must be a list or tuple")
    observed_all = list(raw_all)
    if len(observed_all) != len(set(observed_all)):
        raise ValueError("top-level __all__ contains duplicate names")
    expected = list(expected_all)
    missing = sorted(set(expected) - set(observed_all))
    unexpected = sorted(set(observed_all) - set(expected))
    if len(observed_all) != 24 or missing or unexpected:
        raise ValueError(
            "top-level public surface mismatch: "
            f"count={len(observed_all)}, missing={missing}, unexpected={unexpected}"
        )
    observed_version = getattr(module, "__version__", None)
    if observed_version != expected_version:
        raise ValueError(
            f"version mismatch: expected {expected_version!r}, observed {observed_version!r}"
        )
    noncallable = sorted(name for name in expected if not callable(getattr(module, name, None)))
    if noncallable:
        raise TypeError(f"public entries are not callable: {noncallable}")
    return {
        "module": TOP_LEVEL_MODULE,
        "observed_all": observed_all,
        "all_count": len(observed_all),
        "observed_version": observed_version,
        "metadata_count": 1,
        "total_count": len(observed_all) + 1,
    }


def _validate_shape(shape: Any) -> tuple[int, ...]:
    if not isinstance(shape, list) or any(
        isinstance(item, bool) or not isinstance(item, int) or item < 0
        for item in shape
    ):
        raise ValueError("array shape must be a list of nonnegative integers")
    return tuple(shape)


def _validate_batch_axes(batch_axes: Any, ndim: int) -> tuple[int, ...]:
    if batch_axes is None:
        return ()
    if not isinstance(batch_axes, list) or any(
        isinstance(axis, bool) or not isinstance(axis, int) for axis in batch_axes
    ):
        raise ValueError("batch_axes must be a list of integers")
    normalized = tuple(axis if axis >= 0 else ndim + axis for axis in batch_axes)
    if len(set(normalized)) != len(normalized) or any(
        axis < 0 or axis >= ndim for axis in normalized
    ):
        raise ValueError("batch_axes contain duplicates or out-of-range axes")
    return normalized


def decode_fixture(value: Any) -> Any:
    """Map a JSON fixture value to Python/NumPy without scientific changes."""

    if not isinstance(value, dict) or "kind" not in value:
        return value
    kind = value["kind"]
    if kind == "python_scalar":
        scalar_type = value.get("scalar_type")
        raw = value.get("value")
        if scalar_type == "bool":
            if not isinstance(raw, bool):
                raise ValueError("bool scalar requires a JSON boolean")
            return raw
        if scalar_type == "int":
            if isinstance(raw, bool) or not isinstance(raw, int):
                raise ValueError("int scalar requires a JSON integer")
            return raw
        if scalar_type == "float":
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                raise ValueError("float scalar requires a JSON number")
            return float(raw)
        if scalar_type == "complex":
            if (
                not isinstance(raw, list)
                or len(raw) != 2
                or any(isinstance(part, bool) or not isinstance(part, (int, float)) for part in raw)
            ):
                raise ValueError("complex scalar requires [real, imag]")
            return complex(raw[0], raw[1])
        raise ValueError(f"unsupported scalar_type: {scalar_type!r}")
    if kind == "array":
        if value.get("device", "default") != "default":
            raise ValueError("Stage A transport supports only the declared default device")
        dtype_name = value.get("dtype")
        dtype = _ARRAY_DTYPES.get(dtype_name)
        if dtype is None:
            raise ValueError(f"unsupported fixture dtype: {dtype_name!r}")
        shape = _validate_shape(value.get("shape"))
        _validate_batch_axes(value.get("batch_axes"), len(shape))
        if dtype_name == "complex128":
            real = np.asarray(value.get("real"), dtype=np.float64)
            imag = np.asarray(value.get("imag"), dtype=np.float64)
            if real.size != imag.size:
                raise ValueError("complex fixture real/imag lengths differ")
            flat = real + 1j * imag
        else:
            flat = np.asarray(value.get("data"), dtype=dtype)
        expected_size = int(np.prod(shape, dtype=np.int64))
        if flat.size != expected_size:
            raise ValueError(
                f"fixture size {flat.size} does not match shape {shape} ({expected_size})"
            )
        return np.asarray(flat, dtype=dtype).reshape(shape)
    if kind == "sequence":
        sequence_type = value.get("sequence_type")
        items = [decode_fixture(item) for item in value.get("items", [])]
        if sequence_type == "list":
            return items
        if sequence_type == "tuple":
            return tuple(items)
        raise ValueError(f"unsupported sequence_type: {sequence_type!r}")
    if kind == "mapping":
        items = value.get("items")
        if not isinstance(items, dict):
            raise ValueError("mapping fixture requires an items object")
        return {key: decode_fixture(item) for key, item in items.items()}
    raise ValueError(f"unsupported fixture kind: {kind!r}")


def _flat_list(array: np.ndarray) -> list[Any]:
    return array.reshape(-1).tolist()


def encode_observation(value: Any) -> Any:
    """Map a returned value to strict JSON transport without judging it."""

    if hasattr(value, "_asdict") and callable(value._asdict):
        return {
            "kind": "mapping",
            "items": {
                str(key): encode_observation(item)
                for key, item in value._asdict().items()
            },
        }
    if isinstance(value, Mapping):
        return {
            "kind": "mapping",
            "items": {str(key): encode_observation(item) for key, item in value.items()},
        }
    if isinstance(value, (list, tuple)):
        return {
            "kind": "sequence",
            "sequence_type": "tuple" if isinstance(value, tuple) else "list",
            "items": [encode_observation(item) for item in value],
        }
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, complex):
        return {"kind": "complex_scalar", "real": value.real, "imag": value.imag}
    array = np.asarray(value)
    payload: dict[str, Any] = {
        "kind": "array",
        "dtype": str(array.dtype),
        "shape": list(array.shape),
        "device": "observed_by_numpy_transfer",
    }
    if np.iscomplexobj(array):
        payload["real"] = _flat_list(array.real)
        payload["imag"] = _flat_list(array.imag)
    else:
        payload["data"] = _flat_list(array)
    return payload


@dataclass(frozen=True)
class PublicUnitAdapter:
    """Public-name dispatcher with no scientific or verdict policy."""

    module: ModuleType
    allowed_entries: frozenset[str]

    def resolve(self, entry: str) -> Any:
        if entry not in self.allowed_entries:
            raise KeyError(f"entry is outside the exact public denominator: {entry}")
        return getattr(self.module, entry)

    def invoke(
        self,
        entry: str,
        args: Sequence[Any] = (),
        kwargs: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        function = self.resolve(entry)
        decoded_args = [decode_fixture(arg) for arg in args]
        decoded_kwargs = {
            key: decode_fixture(value) for key, value in (kwargs or {}).items()
        }
        try:
            returned = function(*decoded_args, **decoded_kwargs)
        except Exception as error:  # transport the Candidate error; do not classify it here
            return {
                "status": "raised",
                "error_type": type(error).__name__,
                "message": str(error),
            }
        return {"status": "returned", "value": encode_observation(returned)}

