"""Shared strict-JSON and exact-environment support for public replays."""

from __future__ import annotations

import hashlib
from importlib import metadata
import json
import math
from pathlib import Path
import platform
import struct
import sys
from typing import Any


ROOT = Path(__file__).resolve().parent
LOCK_PATH = ROOT / "environment" / "replay-lock.json"
REQUIREMENTS_PATH = ROOT / "environment" / "requirements-replay.txt"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _reject_duplicate(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON token: {value}")


def _require_finite(value: Any, path: tuple[str, ...] = ()) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"non-finite JSON number at /{'/'.join(path)}")
    if isinstance(value, dict):
        for key, child in value.items():
            _require_finite(child, path + (key,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _require_finite(child, path + (str(index),))


def load_json_strict(path: Path) -> Any:
    value = json.loads(
        path.read_text(),
        object_pairs_hook=_reject_duplicate,
        parse_constant=_reject_constant,
    )
    _require_finite(value)
    return value


def dumps_strict(value: Any, **kwargs: Any) -> str:
    return json.dumps(value, allow_nan=False, **kwargs)


def verify_replay_environment(pvlib_module: Any) -> dict[str, Any]:
    lock = load_json_strict(LOCK_PATH)
    if sha256(REQUIREMENTS_PATH) != lock["requirements_sha256"]:
        raise AssertionError("requirements file hash differs from replay lock")
    expected_platform = lock["platform"]
    observed_platform = {
        "implementation": platform.python_implementation(),
        "machine": platform.machine(),
        "python_major_minor": f"{sys.version_info.major}.{sys.version_info.minor}",
        "system": platform.system(),
    }
    if observed_platform != expected_platform:
        raise AssertionError(
            f"replay platform mismatch: expected={expected_platform!r}, observed={observed_platform!r}"
        )
    observed_dependencies = {
        name: metadata.version(name) for name in lock["dependencies"]
    }
    expected_dependencies = {
        name: record["version"] for name, record in lock["dependencies"].items()
    }
    if observed_dependencies != expected_dependencies:
        raise AssertionError(
            "replay dependency mismatch: "
            f"expected={expected_dependencies!r}, observed={observed_dependencies!r}"
        )
    source = lock["pvlib_source"]
    if pvlib_module.__version__ != source["version"]:
        raise AssertionError("pinned original pvlib version mismatch")
    package_root = Path(pvlib_module.__file__).resolve().parent
    observed_modules = {
        name: sha256(package_root / name) for name in source["module_sha256"]
    }
    if observed_modules != source["module_sha256"]:
        raise AssertionError(
            "pinned pvlib module hash mismatch: "
            f"expected={source['module_sha256']!r}, observed={observed_modules!r}"
        )
    return {
        "environment": {
            "dependencies": expected_dependencies,
            "platform": expected_platform,
        },
        "source": {
            "distribution_artifact_sha256": source["distribution_artifact_sha256"],
            "module_sha256": source["module_sha256"],
            "replay_lock_sha256": sha256(LOCK_PATH),
            "source_archive_sha256": source["archive_sha256"],
            "source_commit_pin": source["source_commit_pin"],
            "source_tree_pin": source["source_tree_pin"],
            "version": source["version"],
        },
    }


def ulp_distance(left: float, right: float) -> int:
    if not math.isfinite(left) or not math.isfinite(right):
        raise ValueError("ULP comparison requires finite values")
    left_bits = struct.unpack(">Q", struct.pack(">d", left))[0]
    right_bits = struct.unpack(">Q", struct.pack(">d", right))[0]

    def ordered(bits: int) -> int:
        if bits & (1 << 63):
            return (~bits) & ((1 << 64) - 1)
        return bits | (1 << 63)

    return abs(ordered(left_bits) - ordered(right_bits))


def compare_reviewed_json(
    observed: Any,
    expected: Any,
    float_ulp_budgets: dict[tuple[str, ...], int],
    path: tuple[str, ...] = (),
) -> None:
    if type(observed) is not type(expected):
        raise AssertionError(
            f"JSON type mismatch at /{'/'.join(path)}: "
            f"observed={type(observed).__name__}, expected={type(expected).__name__}"
        )
    if isinstance(expected, dict):
        if observed.keys() != expected.keys():
            raise AssertionError(f"JSON keys differ at /{'/'.join(path)}")
        for key in expected:
            compare_reviewed_json(
                observed[key], expected[key], float_ulp_budgets, path + (key,)
            )
        return
    if isinstance(expected, list):
        if len(observed) != len(expected):
            raise AssertionError(f"JSON list length differs at /{'/'.join(path)}")
        for index, (left, right) in enumerate(zip(observed, expected, strict=True)):
            compare_reviewed_json(
                left, right, float_ulp_budgets, path + (str(index),)
            )
        return
    if isinstance(expected, float):
        pattern = tuple("*" if part.isdigit() else part for part in path)
        if pattern not in float_ulp_budgets:
            raise AssertionError(f"unreviewed float field at /{'/'.join(path)}")
        distance = ulp_distance(observed, expected)
        if distance > float_ulp_budgets[pattern]:
            raise AssertionError(
                f"float differs at /{'/'.join(path)}: {distance} ULP "
                f"> {float_ulp_budgets[pattern]} ULP"
            )
        return
    if observed != expected:
        raise AssertionError(
            f"exact JSON value differs at /{'/'.join(path)}: "
            f"observed={observed!r}, expected={expected!r}"
        )
