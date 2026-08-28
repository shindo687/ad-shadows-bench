"""Thin exact-wheel transport adapter for the QuSpin v1 public-unit evaluator.

This module owns artifact hashing, top-level module loading, public-surface
enumeration, fixture transport, return-value transport, and error capture.  It
does not contain scientific fixtures, references, tolerances, verdict logic,
repairs, or timing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from email.parser import BytesParser
import hashlib
from importlib import machinery, util
import math
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import Any, Mapping, Sequence
import zipfile

import numpy as np


EXPECTED_WHEEL_SHA256 = (
    "41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af"
)
EXPECTED_VERSION = "0.1.0"
TOP_LEVEL_MODULE = "quspin_ad"
EXPECTED_DISTRIBUTION = "quspin-ad"
BOUND_INSTALLATION_STATE = "wheel_bytes_installed_distribution_module_origin_bound"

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


def _normalized_distribution_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _safe_wheel_member(name: str) -> Path:
    member = Path(name)
    if member.is_absolute() or ".." in member.parts or not member.parts:
        raise ValueError(f"unsafe wheel member path: {name!r}")
    return member


def _payload_manifest_sha256(rows: Sequence[Mapping[str, Any]]) -> str:
    digest = hashlib.sha256()
    for row in rows:
        digest.update(str(row["path"]).encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(row["sha256"]).encode("ascii"))
        digest.update(b"\0")
        digest.update(str(row["size"]).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def verify_installed_distribution(
    wheel_path: str | Path,
    site_packages_root: str | Path,
    *,
    expected_sha256: str = EXPECTED_WHEEL_SHA256,
    expected_distribution: str = EXPECTED_DISTRIBUTION,
    expected_version: str = EXPECTED_VERSION,
) -> dict[str, Any]:
    """Bind exact wheel payload bytes to a controlled installed tree.

    Every regular wheel member must exist byte-for-byte below the supplied
    site-packages root.  Distribution metadata and the top-level module origin
    are then bound to that same payload.  Installers may add files, but added
    files are not part of this receipt.
    """

    artifact = verify_exact_wheel(wheel_path, expected_sha256)
    root = Path(site_packages_root).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"site-packages root is not a directory: {root}")

    payload_rows: list[dict[str, Any]] = []
    metadata_rows: list[tuple[str, bytes]] = []
    module_member = f"{TOP_LEVEL_MODULE}/__init__.py"
    with zipfile.ZipFile(artifact["path"], "r") as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if not infos:
            raise ValueError("wheel contains no regular payload members")
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise ValueError("wheel contains duplicate member paths")
        if module_member not in names:
            raise ValueError(f"wheel lacks top-level module origin {module_member}")
        for info in sorted(infos, key=lambda item: item.filename):
            relative = _safe_wheel_member(info.filename)
            wheel_bytes = archive.read(info)
            installed = root / relative
            if installed.is_symlink() or not installed.is_file():
                raise FileNotFoundError(
                    f"wheel payload member is not a regular installed file: {relative}"
                )
            resolved = installed.resolve()
            try:
                resolved.relative_to(root)
            except ValueError as error:
                raise ValueError(f"installed payload escapes controlled root: {relative}") from error
            installed_digest = sha256_file(resolved)
            wheel_digest = hashlib.sha256(wheel_bytes).hexdigest()
            if installed_digest != wheel_digest or resolved.stat().st_size != len(wheel_bytes):
                raise ValueError(f"installed payload differs from exact wheel member: {relative}")
            payload_rows.append(
                {
                    "path": relative.as_posix(),
                    "sha256": wheel_digest,
                    "size": len(wheel_bytes),
                }
            )
            if relative.name == "METADATA" and relative.parent.name.endswith(".dist-info"):
                metadata_rows.append((relative.as_posix(), wheel_bytes))

    if len(metadata_rows) != 1:
        raise ValueError(f"wheel must contain exactly one dist-info METADATA, found {len(metadata_rows)}")
    metadata_path, metadata_bytes = metadata_rows[0]
    metadata = BytesParser().parsebytes(metadata_bytes)
    observed_distribution = metadata.get("Name")
    observed_version = metadata.get("Version")
    if _normalized_distribution_name(observed_distribution or "") != _normalized_distribution_name(
        expected_distribution
    ):
        raise ValueError(
            f"distribution mismatch: expected {expected_distribution!r}, observed {observed_distribution!r}"
        )
    if observed_version != expected_version:
        raise ValueError(
            f"installed distribution version mismatch: expected {expected_version!r}, observed {observed_version!r}"
        )

    origin = (root / module_member).resolve()
    origin_row = next(row for row in payload_rows if row["path"] == module_member)
    return {
        "binding_state": BOUND_INSTALLATION_STATE,
        "wheel": artifact,
        "site_packages_root": str(root),
        "distribution": {
            "name": observed_distribution,
            "normalized_name": _normalized_distribution_name(observed_distribution or ""),
            "version": observed_version,
            "metadata_path": metadata_path,
            "metadata_sha256": hashlib.sha256(metadata_bytes).hexdigest(),
        },
        "payload": {
            "wheel_member_count": len(payload_rows),
            "verified_member_count": len(payload_rows),
            "manifest_sha256": _payload_manifest_sha256(payload_rows),
        },
        "module": {
            "name": TOP_LEVEL_MODULE,
            "origin": str(origin),
            "origin_relative_path": module_member,
            "origin_sha256": origin_row["sha256"],
        },
    }


@dataclass(frozen=True)
class BoundTopLevelModule:
    module: ModuleType
    installation_binding: Mapping[str, Any]


def load_bound_top_level_candidate(
    wheel_path: str | Path,
    site_packages_root: str | Path,
    *,
    expected_sha256: str = EXPECTED_WHEEL_SHA256,
    expected_distribution: str = EXPECTED_DISTRIBUTION,
    expected_version: str = EXPECTED_VERSION,
) -> BoundTopLevelModule:
    """Load only the top-level module from a byte-verified installed tree."""

    binding = verify_installed_distribution(
        wheel_path,
        site_packages_root,
        expected_sha256=expected_sha256,
        expected_distribution=expected_distribution,
        expected_version=expected_version,
    )
    if TOP_LEVEL_MODULE in sys.modules:
        raise RuntimeError(
            f"refusing provenance-ambiguous preloaded module: {TOP_LEVEL_MODULE}"
        )
    root = binding["site_packages_root"]
    spec = machinery.PathFinder.find_spec(TOP_LEVEL_MODULE, [root])
    if spec is None or spec.loader is None or spec.origin is None:
        raise ImportError(f"cannot resolve top-level module below controlled root: {root}")
    if str(Path(spec.origin).resolve()) != binding["module"]["origin"]:
        raise ImportError(
            f"resolved module origin differs from wheel-bound origin: {spec.origin}"
        )
    module = util.module_from_spec(spec)
    sys.modules[TOP_LEVEL_MODULE] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(TOP_LEVEL_MODULE, None)
        raise
    loaded_origin = Path(getattr(module, "__file__", "")).resolve()
    if str(loaded_origin) != binding["module"]["origin"]:
        sys.modules.pop(TOP_LEVEL_MODULE, None)
        raise ImportError(
            f"imported module origin differs from wheel-bound origin: {loaded_origin}"
        )
    if sha256_file(loaded_origin) != binding["module"]["origin_sha256"]:
        sys.modules.pop(TOP_LEVEL_MODULE, None)
        raise ImportError("imported module origin changed after installation binding")
    return BoundTopLevelModule(module=module, installation_binding=binding)


def _observe_version(module: ModuleType) -> dict[str, Any]:
    try:
        value = getattr(module, "__version__")
    except AttributeError:
        return {"state": "missing"}
    except Exception as error:
        return {
            "state": "access_error",
            "error_type": type(error).__name__,
        }
    if value is None:
        return {"state": "json_scalar", "json_type": "null", "value": None}
    if isinstance(value, bool):
        return {"state": "json_scalar", "json_type": "boolean", "value": value}
    if isinstance(value, int):
        return {"state": "json_scalar", "json_type": "integer", "value": value}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"state": "json_scalar", "json_type": "number", "value": value}
        return {
            "state": "nonfinite_number",
            "value": "nan" if math.isnan(value) else "inf" if value > 0 else "-inf",
        }
    if isinstance(value, str):
        return {"state": "json_scalar", "json_type": "string", "value": value}
    value_type = type(value)
    return {
        "state": "unsupported_type",
        "python_type": f"{value_type.__module__}.{value_type.__qualname__}",
    }


def observe_public_surface(module: ModuleType) -> dict[str, Any]:
    """Transport the top-level surface without deciding whether it is correct."""

    raw_all = getattr(module, "__all__", None)
    observed_all = list(raw_all) if isinstance(raw_all, (list, tuple)) else None
    return {
        "module": TOP_LEVEL_MODULE,
        "observed_all": observed_all,
        "observed_version": _observe_version(module),
    }


def validate_public_surface(
    module: ModuleType,
    expected_all: Sequence[str],
    expected_version: str = EXPECTED_VERSION,
) -> dict[str, Any]:
    """Validate the exact top-level denominator without invoking an entry."""

    observation = observe_public_surface(module)
    observed_all = observation["observed_all"]
    if observed_all is None:
        raise TypeError("top-level __all__ must be a list or tuple")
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
    version_observation = observation["observed_version"]
    observed_version = (
        version_observation.get("value")
        if version_observation.get("state") == "json_scalar"
        and version_observation.get("json_type") == "string"
        else None
    )
    if observed_version != expected_version:
        raise ValueError(
            f"version mismatch: expected {expected_version!r}, "
            f"observed {version_observation!r}"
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


@dataclass
class PublicUnitAdapter:
    """Wheel-bound public dispatcher with deterministic call accounting."""

    module: ModuleType
    allowed_entries: frozenset[str]
    installation_binding: Mapping[str, Any]
    _entry_invocations: dict[str, int] = field(init=False, repr=False)
    _calls: list[dict[str, Any]] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.installation_binding.get("binding_state") != BOUND_INSTALLATION_STATE:
            raise ValueError("adapter requires a wheel/install/module-origin binding receipt")
        module_origin = Path(getattr(self.module, "__file__", "")).resolve()
        if str(module_origin) != self.installation_binding["module"]["origin"]:
            raise ValueError("adapter module origin differs from installation binding")
        if sha256_file(module_origin) != self.installation_binding["module"]["origin_sha256"]:
            raise ValueError("adapter module bytes differ from installation binding")
        self._entry_invocations = {
            entry: 0 for entry in sorted(self.allowed_entries)
        }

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
        ordinal = len(self._calls) + 1
        self._entry_invocations[entry] += 1
        call_id = f"call-{ordinal:06d}"
        try:
            function = self.resolve(entry)
            decoded_args = [decode_fixture(arg) for arg in args]
            decoded_kwargs = {
                key: decode_fixture(value) for key, value in (kwargs or {}).items()
            }
            returned = function(*decoded_args, **decoded_kwargs)
        except Exception as error:  # transport the Candidate error; do not classify it here
            event = {
                "call_id": call_id,
                "ordinal": ordinal,
                "entry": entry,
                "entry_invocation": self._entry_invocations[entry],
                "outcome": "raised",
            }
            self._calls.append(event)
            return {
                "status": "raised",
                "error_type": type(error).__name__,
                "message": str(error),
                "call_accounting": dict(event),
            }
        event = {
            "call_id": call_id,
            "ordinal": ordinal,
            "entry": entry,
            "entry_invocation": self._entry_invocations[entry],
            "outcome": "returned",
        }
        self._calls.append(event)
        return {
            "status": "returned",
            "value": encode_observation(returned),
            "call_accounting": dict(event),
        }

    def accounting_receipt(self) -> dict[str, Any]:
        """Return deterministic counts/events with no clocks or verdict fields."""

        return {
            "schema_version": "quspin-v1-call-accounting-v1",
            "total_invocations": len(self._calls),
            "entry_invocations": [
                {"entry": entry, "count": self._entry_invocations[entry]}
                for entry in sorted(self._entry_invocations)
            ],
            "calls": [dict(event) for event in self._calls],
        }
