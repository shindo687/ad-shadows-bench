#!/usr/bin/env python3
"""Check the Candidate-independent Q18 L4/P3 numerical reference."""

from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ad_shadows_bench.quspin_q18_spectral_inverse_reference import (  # noqa: E402
    complete_observables_and_jacobian,
    normalized_features_and_jacobian,
    projector_weight,
    sector_operators,
)


DEFAULT_MANIFEST = (
    ROOT
    / "evidence/inputs/adbc-quspin-18-spectral-inverse-v1/target-manifest.json"
)
DEFAULT_REFERENCE = (
    ROOT
    / "evidence/probes/adbc-quspin-18-spectral-inverse-v1/artifacts/"
    "l4-p3-numeric-reference.npz"
)
DEFAULT_SUMMARY = (
    ROOT
    / "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
    "numeric-reference-summary.json"
)
DEFAULT_SPECIFICATION = ROOT / "benchmark/adbc-quspin-18-spectral-inverse-v1.json"
DEFAULT_CALIBRATION = (
    ROOT
    / "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
    "finite-difference-calibration.json"
)
DEFAULT_REFERENCE_MODULE = (
    ROOT / "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py"
)
DEFAULT_BUILDER = ROOT / "tools/build_adbc_quspin_18_spectral_inverse_reference.py"
DEFAULT_CHECKER = Path(__file__).resolve()

EXTERNAL_OBSERVED_MODE = "external-observed-result"
FROZEN_REFERENCE_SELF_CHECK_MODE = "frozen-reference-self-check"
SELF_CHECK_ACKNOWLEDGEMENT = (
    "I_UNDERSTAND_FROZEN_REFERENCE_SELF_CHECK_IS_NOT_A_RELEASE_REVIEW"
)
EXPECTED_EXCLUDED_EXECUTIONS = ["L2_P3", "L4_P6", "L4_P12", "L6_P3"]
EXPECTED_REGISTERED_EXECUTION = {
    "scale": "L4_P3",
    "site_count": 4,
    "local_spin": "7/2",
    "hilbert_dimension": 4096,
    "parameter_names": ["J1_meV", "J2_meV", "A_meV"],
    "correctness_execution_enabled": True,
    "performance_timing_enabled": False,
}
AUTHORITY_RELATIVE_PATHS = {
    "specification": "benchmark/adbc-quspin-18-spectral-inverse-v1.json",
    "manifest": (
        "evidence/inputs/adbc-quspin-18-spectral-inverse-v1/target-manifest.json"
    ),
    "summary": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
        "numeric-reference-summary.json"
    ),
    "finite_difference_calibration": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
        "finite-difference-calibration.json"
    ),
    "reference": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/artifacts/"
        "l4-p3-numeric-reference.npz"
    ),
    "reference_module": (
        "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py"
    ),
    "builder": "tools/build_adbc_quspin_18_spectral_inverse_reference.py",
    "checker": "tools/check_adbc_quspin_18_spectral_inverse_reference.py",
}
CALLER_PINNED_AUTHORITY_NAMES = (
    "specification",
    "manifest",
    "summary",
    "finite_difference_calibration",
    "reference",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_nonstandard_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def _reject_duplicate_json_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_json_bytes(payload: bytes) -> dict[str, Any]:
    value = json.loads(
        payload.decode("utf-8"),
        parse_constant=_reject_nonstandard_json_constant,
        object_pairs_hook=_reject_duplicate_json_keys,
    )
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


class AuthorityGateError(ValueError):
    """A fail-closed error raised before any observed scientific array is read."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


def _authority_error(
    code: str,
    message: str,
    *,
    details: dict[str, Any] | None = None,
) -> None:
    raise AuthorityGateError(code, message, details=details)


@dataclass(frozen=True)
class FileSnapshot:
    """Immutable bytes and identity captured from one opened regular file."""

    path: Path
    data: bytes
    sha256: str
    device: int
    inode: int
    size: int

    def same_file_as(self, other: "FileSnapshot") -> bool:
        return (self.device, self.inode) == (other.device, other.inode)


def _lexical_absolute(path: Path) -> Path:
    """Normalize dot components without following symbolic links."""

    return Path(os.path.abspath(os.fspath(path)))


def _stable_stat_identity(value: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _read_stable_regular_file(path: Path, *, role: str) -> FileSnapshot:
    """Read and hash one non-symlink regular-file snapshot from one descriptor."""

    absolute = _lexical_absolute(path)
    try:
        path_stat = os.lstat(absolute)
    except OSError as error:
        _authority_error(
            "file_unavailable",
            "a required file is unavailable",
            details={"role": role, "error_type": type(error).__name__},
        )
    if stat.S_ISLNK(path_stat.st_mode):
        _authority_error(
            "symbolic_link_forbidden",
            "symbolic links are forbidden at the evaluator file boundary",
            details={"role": role},
        )
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        descriptor = os.open(absolute, flags)
    except OSError as error:
        _authority_error(
            "file_open_failed",
            "a required file could not be opened safely",
            details={"role": role, "error_type": type(error).__name__},
        )
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            _authority_error(
                "non_regular_file_forbidden",
                "only regular files are accepted at the evaluator boundary",
                details={"role": role},
            )
        if (path_stat.st_dev, path_stat.st_ino) != (before.st_dev, before.st_ino):
            _authority_error(
                "file_replaced_during_open",
                "the file path changed while the stable snapshot was opened",
                details={"role": role},
            )
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        payload = b"".join(chunks)
        if (
            _stable_stat_identity(before) != _stable_stat_identity(after)
            or len(payload) != before.st_size
        ):
            _authority_error(
                "unstable_file_snapshot",
                "the opened file changed while its bytes were captured",
                details={"role": role},
            )
    finally:
        os.close(descriptor)
    return FileSnapshot(
        path=absolute,
        data=payload,
        sha256=hashlib.sha256(payload).hexdigest(),
        device=before.st_dev,
        inode=before.st_ino,
        size=before.st_size,
    )


def _validated_sha256(value: str | None, name: str) -> str:
    if value is None:
        _authority_error(
            "missing_expected_sha256",
            f"caller did not provide the frozen expected SHA256 for {name}",
            details={"authority_name": name},
        )
    if re.fullmatch(r"[0-9a-f]{64}", value) is None:
        _authority_error(
            "invalid_expected_sha256",
            f"caller supplied an invalid expected SHA256 for {name}",
            details={"authority_name": name},
        )
    return value


def _nested_value(document: dict[str, Any], *keys: str) -> Any:
    value: Any = document
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            _authority_error(
                "missing_authority_field",
                "a required frozen authority field is missing",
                details={"field": ".".join(keys)},
            )
        value = value[key]
    return value


def _same_type_and_value(actual: Any, expected: Any) -> bool:
    """Compare JSON boundary values without Python's bool/int equivalence."""

    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            _same_type_and_value(actual[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_type_and_value(left, right)
            for left, right in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def _require_exact_authority_value(
    document: dict[str, Any], keys: tuple[str, ...], expected: Any
) -> None:
    actual = _nested_value(document, *keys)
    if not _same_type_and_value(actual, expected):
        _authority_error(
            "authority_boundary_mismatch",
            "a frozen boundary changed in type or value",
            details={
                "field": ".".join(keys),
                "expected": expected,
                "actual": actual,
                "expected_type": type(expected).__name__,
                "actual_type": type(actual).__name__,
            },
        )


def _validate_candidate_independent_boundaries(
    manifest: dict[str, Any],
    summary: dict[str, Any],
    calibration: dict[str, Any],
) -> None:
    manifest_values = {
        ("schema",): "adbc-quspin-18-spectral-inverse-target-manifest-v1",
        ("problem_id",): "ADBC-QUSPIN-18",
        ("workflow_id",): "QUSPIN-WF-15-SPECTRAL-INVERSE",
        ("candidate_accessed",): False,
        ("candidate_observations_used",): False,
        ("registered_execution",): EXPECTED_REGISTERED_EXECUTION,
        ("excluded_execution",): EXPECTED_EXCLUDED_EXECUTIONS,
        ("status", "candidate_access_count"): 0,
        ("status", "candidate_call_count"): 0,
        ("status", "formal_performance_measurement_count"): 0,
        ("status", "formal_scaling_registration_count"): 0,
        ("status", "performance_release_ready"): False,
    }
    for keys, expected in manifest_values.items():
        _require_exact_authority_value(manifest, keys, expected)

    summary_values = {
        ("schema",): "adbc-quspin-18-spectral-inverse-numeric-reference-v1",
        ("problem_id",): "ADBC-QUSPIN-18",
        ("workflow_id",): "QUSPIN-WF-15-SPECTRAL-INVERSE",
        ("candidate_accessed",): False,
        ("candidate_call_count",): 0,
        ("host_or_QuSpin_executed_by_this_step",): False,
        ("performance_timing_performed",): False,
        ("formal_performance_measurement_count",): 0,
        ("formal_scaling_registration_count",): 0,
        ("registered_execution_scale",): "L4_P3",
        ("excluded_execution",): EXPECTED_EXCLUDED_EXECUTIONS,
        ("readiness", "numeric_reference_constructed"): True,
        ("readiness", "performance_release_ready"): False,
    }
    for keys, expected in summary_values.items():
        _require_exact_authority_value(summary, keys, expected)

    calibration_values = {
        ("schema",): "adbc-quspin-18-spectral-inverse-finite-difference-v1",
        ("problem_id",): "ADBC-QUSPIN-18",
        ("candidate_accessed",): False,
        ("formal_performance_measurement_count",): 0,
        ("finite_difference_role",): (
            "correctness_only_not_performance_baseline"
        ),
    }
    for keys, expected in calibration_values.items():
        _require_exact_authority_value(calibration, keys, expected)

    if not _same_type_and_value(
        _nested_value(summary, "finite_difference"), calibration
    ):
        _authority_error(
            "calibration_summary_mismatch",
            "summary finite-difference evidence differs from the frozen calibration",
        )
    windows = _nested_value(summary, "candidate_independent_comparison_windows")
    inventory = _nested_value(summary, "array_inventory")
    if not isinstance(windows, dict) or not isinstance(inventory, dict):
        _authority_error(
            "invalid_window_inventory",
            "comparison windows and array inventory must both be JSON objects",
        )
    if set(windows) != set(inventory):
        _authority_error(
            "window_inventory_mismatch",
            "comparison windows do not cover exactly the frozen array inventory",
            details={
                "missing_windows": sorted(set(inventory) - set(windows)),
                "unexpected_windows": sorted(set(windows) - set(inventory)),
            },
        )
    invalid_windows = sorted(
        name
        for name, value in windows.items()
        if isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not np.isfinite(float(value))
        or float(value) < 0.0
    )
    if invalid_windows:
        _authority_error(
            "invalid_comparison_window",
            "every frozen comparison window must be a finite non-negative number",
            details={"arrays": invalid_windows},
        )


def validate_authority_gate(
    *,
    observed_path: Path,
    reference_path: Path,
    manifest_path: Path,
    summary_path: Path,
    specification_path: Path,
    calibration_path: Path,
    expected_sha256: dict[str, str | None],
    mode: str | None,
    acknowledgement: str | None,
    repository_root: Path = ROOT,
    reference_module_path: Path | None = None,
    builder_path: Path | None = None,
    checker_path: Path | None = None,
) -> dict[str, Any]:
    """Verify all frozen authorities before any observed NPZ array is loaded."""

    root = repository_root.resolve(strict=True)
    supplied_paths = {
        "specification": specification_path,
        "manifest": manifest_path,
        "summary": summary_path,
        "finite_difference_calibration": calibration_path,
        "reference": reference_path,
        "reference_module": reference_module_path
        or root / AUTHORITY_RELATIVE_PATHS["reference_module"],
        "builder": builder_path or root / AUTHORITY_RELATIVE_PATHS["builder"],
        "checker": checker_path or root / AUTHORITY_RELATIVE_PATHS["checker"],
    }
    canonical_paths: dict[str, Path] = {}
    for name, supplied in supplied_paths.items():
        canonical = _lexical_absolute(root / AUTHORITY_RELATIVE_PATHS[name])
        if _lexical_absolute(supplied) != canonical:
            _authority_error(
                "authority_path_rebound",
                f"caller rebound a frozen authority to a different path: {name}",
                details={
                    "authority_name": name,
                    "expected_repository_relative_path": AUTHORITY_RELATIVE_PATHS[name],
                },
            )
        canonical_paths[name] = canonical

    validated_expected = {
        name: _validated_sha256(expected_sha256.get(name), name)
        for name in CALLER_PINNED_AUTHORITY_NAMES
    }
    snapshots: dict[str, FileSnapshot] = {}
    actual_sha256: dict[str, str] = {}
    # Reference is deliberately last: most identity failures remain lightweight.
    for name in CALLER_PINNED_AUTHORITY_NAMES:
        snapshot = _read_stable_regular_file(
            canonical_paths[name], role=f"authority:{name}"
        )
        snapshots[name] = snapshot
        actual = snapshot.sha256
        actual_sha256[name] = actual
        if actual != validated_expected[name]:
            _authority_error(
                "authority_sha256_mismatch",
                f"frozen authority bytes differ from caller-provided identity: {name}",
                details={
                    "authority_name": name,
                    "expected_sha256": validated_expected[name],
                    "actual_sha256": actual,
                },
            )
    for name in ("reference_module", "builder", "checker"):
        snapshots[name] = _read_stable_regular_file(
            canonical_paths[name], role=f"authority:{name}"
        )

    if mode not in {EXTERNAL_OBSERVED_MODE, FROZEN_REFERENCE_SELF_CHECK_MODE}:
        _authority_error(
            "invalid_evaluation_mode",
            "evaluation mode must explicitly select external result or frozen self-check",
            details={"supplied_mode": mode},
        )
    if (
        mode == FROZEN_REFERENCE_SELF_CHECK_MODE
        and acknowledgement != SELF_CHECK_ACKNOWLEDGEMENT
    ):
        _authority_error(
            "missing_self_check_acknowledgement",
            "frozen-reference self-check requires the exact non-release acknowledgement",
        )

    try:
        manifest = _load_json_bytes(snapshots["manifest"].data)
        summary = _load_json_bytes(snapshots["summary"].data)
        calibration = _load_json_bytes(
            snapshots["finite_difference_calibration"].data
        )
    except (UnicodeError, json.JSONDecodeError, ValueError) as error:
        _authority_error(
            "authority_json_invalid",
            "a digest-verified authority document is not strict JSON",
            details={"error_type": type(error).__name__},
        )

    bound_actual_sha256 = {
        "archive": actual_sha256["reference"],
        "manifest": actual_sha256["manifest"],
        "specification": actual_sha256["specification"],
        "finite_difference_calibration": actual_sha256[
            "finite_difference_calibration"
        ],
        "reference_module": snapshots["reference_module"].sha256,
        "builder": snapshots["builder"].sha256,
        "checker": snapshots["checker"].sha256,
    }
    for binding_name, actual in bound_actual_sha256.items():
        expected_binding = {
            "path": AUTHORITY_RELATIVE_PATHS[
                "reference" if binding_name == "archive" else binding_name
            ],
            "sha256": actual,
        }
        binding = _nested_value(summary, "bindings", binding_name)
        if not _same_type_and_value(binding, expected_binding):
            _authority_error(
                "summary_cross_file_binding_mismatch",
                "summary cross-file binding differs from the verified file",
                details={
                    "binding": binding_name,
                    "expected": expected_binding,
                    "actual": binding,
                },
            )

    source_specification = _nested_value(manifest, "source_specification")
    expected_source_specification = {
        "path": AUTHORITY_RELATIVE_PATHS["specification"],
        "sha256": actual_sha256["specification"],
    }
    if type(source_specification) is not dict or any(
        key not in source_specification
        or not _same_type_and_value(source_specification[key], value)
        for key, value in expected_source_specification.items()
    ):
        _authority_error(
            "manifest_specification_binding_mismatch",
            "manifest no longer binds the verified specification bytes",
        )

    _validate_candidate_independent_boundaries(manifest, summary, calibration)
    observed_snapshot = _read_stable_regular_file(
        observed_path, role="observed_result"
    )
    reference_snapshot = snapshots["reference"]
    same_reference_file = observed_snapshot.same_file_as(reference_snapshot)
    if mode == EXTERNAL_OBSERVED_MODE:
        if same_reference_file:
            _authority_error(
                "external_observed_is_frozen_reference",
                "external-result mode forbids using the frozen reference as observed output",
            )
        if observed_snapshot.sha256 == reference_snapshot.sha256:
            _authority_error(
                "external_observed_matches_frozen_reference_sha256",
                "external-result mode forbids a byte-identical copy of the frozen reference",
            )
    if mode == FROZEN_REFERENCE_SELF_CHECK_MODE and not same_reference_file:
        _authority_error(
            "self_check_observed_is_not_frozen_reference",
            "frozen-reference self-check requires the exact frozen reference file",
        )
    return {
        "passed": True,
        "observed_scientific_arrays_loaded_during_gate": False,
        "mode": mode,
        "release_review_eligible": False,
        "external_result_comparison": mode == EXTERNAL_OBSERVED_MODE,
        "self_check_not_a_release_review": mode
        == FROZEN_REFERENCE_SELF_CHECK_MODE,
        "caller_pinned_sha256": validated_expected,
        "verified_cross_file_bindings": bound_actual_sha256,
        "stable_snapshot_contract": {
            "same_open_bytes_used_for_sha256_and_parse": True,
            "symbolic_links_forbidden": True,
            "regular_files_required": True,
        },
        # Private bytes and process-local values are removed before terminal JSON.
        "_observed_snapshot": observed_snapshot,
        "_reference_snapshot": reference_snapshot,
        "_manifest_document": manifest,
        "_summary_document": summary,
    }


def _public_authority_record(authority: dict[str, Any]) -> dict[str, Any]:
    """Remove process-local paths and loaded documents from public evidence."""

    return {
        key: value for key, value in authority.items() if not key.startswith("_")
    }


def _json_default(item: Any) -> Any:
    if isinstance(item, np.generic):
        return item.item()
    if isinstance(item, np.ndarray):
        return item.tolist()
    raise TypeError(
        f"Object of type {type(item).__name__} is not JSON serializable"
    )


def _json_compatible(item: Any) -> Any:
    if isinstance(item, np.generic):
        return _json_compatible(item.item())
    if isinstance(item, np.ndarray):
        return _json_compatible(item.tolist())
    if isinstance(item, dict):
        return {str(key): _json_compatible(value) for key, value in item.items()}
    if isinstance(item, (list, tuple)):
        return [_json_compatible(value) for value in item]
    if isinstance(item, float) and not np.isfinite(item):
        if np.isnan(item):
            kind = "nan"
        elif item > 0.0:
            kind = "positive_infinity"
        else:
            kind = "negative_infinity"
        return {"numeric_status": "nonfinite", "kind": kind}
    return item


def _json_text(value: Any, *, indent: int | None = None) -> str:
    return json.dumps(
        _json_compatible(value),
        indent=indent,
        sort_keys=True,
        allow_nan=False,
        default=_json_default,
    )


def _load_npz_bytes(payload: bytes) -> dict[str, np.ndarray]:
    with np.load(io.BytesIO(payload), allow_pickle=False) as archive:
        return {name: np.asarray(archive[name]) for name in archive.files}


def validate_reference_identity_metadata(
    reference: dict[str, np.ndarray], authority: dict[str, Any]
) -> dict[str, Any]:
    """Bind NPZ identity metadata to the already verified file authorities."""

    bindings = authority["verified_cross_file_bindings"]
    expected = {
        "problem_id": ("ADBC-QUSPIN-18", "<U14"),
        "workflow_id": ("QUSPIN-WF-15-SPECTRAL-INVERSE", "<U29"),
        "candidate_accessed": (False, "|b1"),
        "candidate_call_count": (0, "<i4"),
        "formal_performance_measurement_count": (0, "<i4"),
        "formal_scaling_registration_count": (0, "<i4"),
        "manifest_sha256": (bindings["manifest"], "<U64"),
        "specification_sha256": (bindings["specification"], "<U64"),
        "reference_module_sha256": (bindings["reference_module"], "<U64"),
        "checker_sha256": (bindings["checker"], "<U64"),
    }
    rows: dict[str, dict[str, Any]] = {}
    for name, (expected_value, expected_dtype) in expected.items():
        if name not in reference:
            rows[name] = {
                "passed": False,
                "status": "missing_identity_field",
            }
            continue
        value = np.asarray(reference[name])
        if value.shape != ():
            rows[name] = {
                "passed": False,
                "status": "identity_field_not_scalar",
                "shape": list(value.shape),
            }
            continue
        actual_dtype = value.dtype.str
        if actual_dtype != expected_dtype:
            rows[name] = {
                "passed": False,
                "status": "identity_field_dtype_mismatch",
                "expected_dtype": expected_dtype,
                "actual_dtype": actual_dtype,
                "shape": [],
            }
            continue
        actual = value.item()
        if isinstance(actual, np.generic):
            actual = actual.item()
        matches = _same_type_and_value(actual, expected_value)
        rows[name] = {
            "passed": matches,
            "status": "exact_match" if matches else "identity_field_value_mismatch",
            "expected": expected_value,
            "actual": actual,
            "expected_dtype": expected_dtype,
            "actual_dtype": actual_dtype,
            "shape": [],
        }
    return {
        "passed": bool(all(row["passed"] for row in rows.values())),
        "identity_field_count": len(expected),
        "fields": rows,
        "candidate_accessed": False,
        "observed_scientific_arrays_loaded": False,
    }


def _maximum_absolute(value: np.ndarray) -> float:
    array = np.asarray(value)
    if not array.size:
        return 0.0
    if array.dtype.kind not in "fciu" or not np.all(np.isfinite(array)):
        return float(np.finfo(np.float64).max)
    maximum = float(np.max(np.abs(array)))
    return maximum if np.isfinite(maximum) else float(np.finfo(np.float64).max)


class DifferenceResult(float):
    """Finite comparison magnitude plus an explicit machine-readable state."""

    status: str

    def __new__(cls, value: float, status: str) -> "DifferenceResult":
        finite = float(value)
        if not np.isfinite(finite):
            raise ValueError("DifferenceResult magnitude must be finite")
        result = float.__new__(cls, finite)
        result.status = status
        return result

    @property
    def magnitude_defined(self) -> bool:
        return self.status in {"finite", "exact_discrete_match"}

    def record(self) -> dict[str, Any]:
        record: dict[str, Any] = {
            "difference_status": self.status,
            "maximum_abs_difference_defined": self.magnitude_defined,
        }
        if self.magnitude_defined:
            record["maximum_abs_difference"] = float(self)
        else:
            record["finite_failure_sentinel"] = float(self)
        return record


def _maximum_difference(left: np.ndarray, right: np.ndarray) -> DifferenceResult:
    a = np.asarray(left)
    b = np.asarray(right)
    failure = float(np.finfo(np.float64).max)
    if a.shape != b.shape:
        return DifferenceResult(failure, "shape_mismatch")
    if a.dtype.kind in "SUbui" or b.dtype.kind in "SUbui":
        if np.array_equal(a, b):
            return DifferenceResult(0.0, "exact_discrete_match")
        return DifferenceResult(failure, "discrete_mismatch")
    try:
        finite_inputs = bool(np.all(np.isfinite(a)) and np.all(np.isfinite(b)))
    except TypeError:
        return DifferenceResult(failure, "unsupported_dtype")
    if not finite_inputs:
        return DifferenceResult(failure, "nonfinite_input")
    with np.errstate(over="ignore", invalid="ignore"):
        difference = a.astype(np.float64) - b.astype(np.float64)
    if not np.all(np.isfinite(difference)):
        return DifferenceResult(failure, "nonfinite_difference")
    return DifferenceResult(_maximum_absolute(difference), "finite")


def _profile_recomputation(
    arrays: dict[str, np.ndarray], *, low_only: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    omega = np.asarray(arrays["omega_grid_meV"], dtype=np.float64)
    fwhm = float(np.asarray(arrays["gaussian_fwhm_meV"]))
    sigma = fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
    energy = np.asarray(
        arrays["all_cluster_excitation_energies_meV"], dtype=np.float64
    )
    energy_gradient = np.asarray(
        arrays["all_cluster_excitation_energy_gradients"], dtype=np.float64
    )
    weights = np.asarray(arrays["all_cluster_raising_weights"], dtype=np.float64)
    weight_gradient = np.asarray(
        arrays["all_cluster_raising_weight_gradients"], dtype=np.float64
    )
    if low_only:
        positions = np.asarray(arrays["low_cluster_indices"], dtype=np.int64)
    else:
        positions = np.arange(energy.size, dtype=np.int64)
    delta = omega[None, :] - energy[positions, None]
    gaussian = np.exp(-0.5 * (delta / sigma) ** 2)
    derivative_gaussian = gaussian * delta / (sigma * sigma)
    profiles = weights[:, positions] @ gaussian
    profile_gradient = np.empty((3, 4, omega.size), dtype=np.float64)
    for parameter_index in range(3):
        profile_gradient[parameter_index] = (
            weight_gradient[parameter_index][:, positions] @ gaussian
            + (
                weights[:, positions]
                * energy_gradient[parameter_index, positions][None, :]
            )
            @ derivative_gaussian
        )
    return profiles, profile_gradient


def _definition_from_arrays(arrays: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {
        "all_cluster_abs_total_sz": arrays["all_cluster_abs_total_sz"],
        "all_cluster_sector_rank": arrays["all_cluster_sector_rank"],
        "all_cluster_multiplicity": arrays["all_cluster_multiplicity"],
        "low_cluster_indices": arrays["low_cluster_indices"],
    }


def _normalization_from_arrays(
    arrays: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    return {
        "energy_feature_cluster_index": arrays[
            "energy_feature_cluster_index"
        ],
        "energy_feature_trace_order": arrays["energy_feature_trace_order"],
        "energy_feature_multiplier": arrays["energy_feature_multiplier"],
        "low_cluster_weight_multiplier": arrays[
            "low_cluster_weight_multiplier"
        ],
        "profile_multiplier": arrays["profile_multiplier"],
        "family_weights": arrays["family_weights"],
    }


def validate_internal_science(
    arrays: dict[str, np.ndarray], manifest: dict[str, Any]
) -> dict[str, Any]:
    """Recompute invariant identities without consulting a Candidate."""

    required = {
        "theta_star_meV",
        "parameter_bounds_meV",
        "initial_points_meV",
        "x_grid",
        "omega_grid_meV",
        "gaussian_fwhm_meV",
        "all_cluster_abs_total_sz",
        "all_cluster_sector_rank",
        "all_cluster_multiplicity",
        "all_cluster_total_sz_label_count",
        "all_cluster_total_sz_labels",
        "all_cluster_excitation_energies_meV",
        "all_cluster_excitation_energy_gradients",
        "ground_projector_Sz0",
        "ground_projector_gradient_Sz0",
        "registered_low_projector_packed_values",
        "registered_low_projector_packed_gradients",
        "registered_low_projector_packed_offsets",
        "registered_low_projector_sector_dimensions",
        "registered_low_projector_cluster_indices",
        "registered_low_projector_representation",
        "low_cluster_indices",
        "low_cluster_trace_invariants",
        "low_cluster_trace_invariant_gradients",
        "low_cluster_trace_order_count",
        "all_cluster_raising_weights",
        "all_cluster_raising_weight_gradients",
        "raised_state_norms",
        "raised_state_norm_gradients",
        "registered_low_cluster_weight_sums",
        "registered_low_cluster_weight_sum_gradients",
        "complement_cluster_weight_sums",
        "complement_cluster_weight_sum_gradients",
        "broadened_profiles",
        "broadened_profile_gradients",
        "profile_source_cluster_count",
        "profile_uses_complement_weights",
        "objective_target_features",
        "objective_feature_jacobian",
        "complete_observable_values",
        "complete_observable_jacobian",
    }
    missing = sorted(required - set(arrays))
    forbidden = sorted(
        name
        for name in arrays
        if "per_eigenstate" in name.lower()
        or "ordered_eigenvector" in name.lower()
        or "eigenvector_derivative" in name.lower()
    )
    checks: dict[str, dict[str, Any]] = {}
    checks["required_arrays_present"] = {
        "passed": not missing,
        "missing": missing,
    }
    checks["forbidden_column_outputs_absent"] = {
        "passed": not forbidden,
        "forbidden": forbidden,
    }
    nonfinite_arrays = sorted(
        name
        for name, value in arrays.items()
        if np.asarray(value).dtype.kind in "fc"
        and not np.all(np.isfinite(np.asarray(value)))
    )
    checks["all_numeric_arrays_finite"] = {
        "passed": not nonfinite_arrays,
        "numeric_status": "finite" if not nonfinite_arrays else "nonfinite_input",
        "nonfinite_arrays": nonfinite_arrays,
    }
    if missing:
        return {
            "passed": False,
            "checks": checks,
            "candidate_accessed": False,
        }

    target = manifest["target"]
    x = np.asarray(arrays["x_grid"], dtype=np.float64)
    omega = np.asarray(arrays["omega_grid_meV"], dtype=np.float64)
    scale = float(target["E_scale_star_meV"])
    fwhm = float(np.asarray(arrays["gaussian_fwhm_meV"]))
    fixed_coordinate_error = max(
        _maximum_difference(
            x,
            np.linspace(
                target["dimensionless_x_grid"]["minimum"],
                target["dimensionless_x_grid"]["maximum"],
                target["dimensionless_x_grid"]["point_count"],
                dtype=np.float64,
            ),
        ),
        _maximum_difference(omega, x * scale),
        abs(fwhm - float(target["gaussian_fwhm_meV"])),
    )
    checks["fixed_grid_and_fwhm"] = {
        "passed": fixed_coordinate_error <= 8.0 * np.finfo(np.float64).eps,
        "maximum_abs_error": fixed_coordinate_error,
        "current_J1_used_for_scale": False,
    }

    abs_sz = np.asarray(arrays["all_cluster_abs_total_sz"], dtype=np.int64)
    multiplicity = np.asarray(arrays["all_cluster_multiplicity"], dtype=np.int64)
    label_count = np.asarray(
        arrays["all_cluster_total_sz_label_count"], dtype=np.int64
    )
    labels = np.asarray(arrays["all_cluster_total_sz_labels"], dtype=np.int64)
    expected_multiplicity = np.where(abs_sz == 0, 1, 2)
    expected_labels = np.column_stack((-abs_sz, abs_sz))
    expected_labels[abs_sz == 0] = 0
    cluster_identity_passed = bool(
        abs_sz.shape == (2220,)
        and np.array_equal(multiplicity, expected_multiplicity)
        and np.array_equal(label_count, expected_multiplicity)
        and np.array_equal(labels, expected_labels)
        and int(np.sum(multiplicity)) == 4096
    )
    checks["cluster_multiplicity_and_total_Sz"] = {
        "passed": cluster_identity_passed,
        "cluster_count": int(abs_sz.size),
        "state_count_with_multiplicity": int(np.sum(multiplicity)),
    }

    low = np.asarray(arrays["low_cluster_indices"], dtype=np.int64)
    low_count = manifest["cluster_registration"][
        "expected_registered_low_cluster_count"
    ]
    low_multiplicity = multiplicity[low]
    checks["registered_low_cluster_identity"] = {
        "passed": bool(
            np.array_equal(low, np.arange(low_count))
            and int(np.sum(low_multiplicity))
            == manifest["cluster_registration"][
                "expected_registered_low_state_count_with_multiplicity"
            ]
        ),
        "cluster_count": int(low.size),
        "state_count_with_multiplicity": int(np.sum(low_multiplicity)),
    }

    energy = np.asarray(
        arrays["all_cluster_excitation_energies_meV"], dtype=np.float64
    )
    energy_gradient = np.asarray(
        arrays["all_cluster_excitation_energy_gradients"], dtype=np.float64
    )
    traces = np.asarray(arrays["low_cluster_trace_invariants"], dtype=np.float64)
    trace_gradient = np.asarray(
        arrays["low_cluster_trace_invariant_gradients"], dtype=np.float64
    )
    order_count = np.asarray(
        arrays["low_cluster_trace_order_count"], dtype=np.int64
    )
    expected_traces = np.zeros_like(traces)
    expected_trace_gradient = np.zeros_like(trace_gradient)
    for cluster_index, count in enumerate(order_count):
        cluster_energy = energy[low[cluster_index]]
        for order in range(1, int(count) + 1):
            expected_traces[cluster_index, order - 1] = (
                low_multiplicity[cluster_index] * cluster_energy**order
            )
            expected_trace_gradient[:, cluster_index, order - 1] = (
                low_multiplicity[cluster_index]
                * order
                * cluster_energy ** (order - 1)
                * energy_gradient[:, low[cluster_index]]
            )
    trace_value_error = _maximum_difference(traces, expected_traces)
    trace_gradient_error = _maximum_difference(
        trace_gradient, expected_trace_gradient
    )
    checks["K_excitation_trace_invariants"] = {
        "passed": max(trace_value_error, trace_gradient_error) <= 2.0e-10,
        "value_max_abs_error": trace_value_error,
        "gradient_max_abs_error": trace_gradient_error,
        "ground_energy_derivative_required": True,
    }

    ground_projector = np.asarray(arrays["ground_projector_Sz0"], dtype=np.float64)
    ground_projector_gradient = np.asarray(
        arrays["ground_projector_gradient_Sz0"], dtype=np.float64
    )
    identity = np.eye(ground_projector.shape[0], dtype=np.float64)
    theta = np.asarray(arrays["theta_star_meV"], dtype=np.float64)
    ground_operators = sector_operators()[0].parameter_matrices
    hamiltonian = np.tensordot(theta, ground_operators, axes=(0, 0))
    projector_value_error = max(
        _maximum_difference(ground_projector, ground_projector.T),
        _maximum_difference(ground_projector @ ground_projector, ground_projector),
        abs(float(np.trace(ground_projector)) - 1.0),
        _maximum_absolute(hamiltonian @ ground_projector - ground_projector @ hamiltonian),
    )
    projector_gradient_error = 0.0
    ground_energy_gradient_error = 0.0
    for parameter_index, operator in enumerate(ground_operators):
        derivative = ground_projector_gradient[parameter_index]
        projector_gradient_error = max(
            projector_gradient_error,
            _maximum_difference(derivative, derivative.T),
            abs(float(np.trace(derivative))),
            _maximum_absolute(ground_projector @ derivative @ ground_projector),
            _maximum_absolute(
                (identity - ground_projector)
                @ derivative
                @ (identity - ground_projector)
            ),
            _maximum_absolute(
                operator @ ground_projector
                - ground_projector @ operator
                + hamiltonian @ derivative
                - derivative @ hamiltonian
            ),
        )
        ground_energy_gradient_error = max(
            ground_energy_gradient_error,
            abs(
                float(arrays["ground_energy_gradient"][parameter_index])
                - float(np.trace(ground_projector @ operator))
            ),
        )
    checks["ground_projector_and_response"] = {
        "passed": max(
            projector_value_error,
            projector_gradient_error,
            ground_energy_gradient_error,
        )
        <= 2.0e-10,
        "projector_value_max_abs_error": projector_value_error,
        "projector_gradient_max_abs_error": projector_gradient_error,
        "ground_energy_gradient_max_abs_error": ground_energy_gradient_error,
        "arbitrary_ground_state_sign_is_an_output": False,
    }

    packed_projectors = np.asarray(
        arrays["registered_low_projector_packed_values"], dtype=np.float64
    )
    packed_projector_gradients = np.asarray(
        arrays["registered_low_projector_packed_gradients"], dtype=np.float64
    )
    projector_offsets = np.asarray(
        arrays["registered_low_projector_packed_offsets"], dtype=np.int64
    )
    projector_dimensions = np.asarray(
        arrays["registered_low_projector_sector_dimensions"], dtype=np.int64
    )
    projector_cluster_indices = np.asarray(
        arrays["registered_low_projector_cluster_indices"], dtype=np.int64
    )
    representation = str(
        np.asarray(arrays["registered_low_projector_representation"]).item()
    )
    expected_offsets = np.zeros(low.size + 1, dtype=np.int64)
    expected_dimensions = np.asarray(
        [sector_operators()[int(abs_sz[index])].full_indices.size for index in low],
        dtype=np.int64,
    )
    expected_offsets[1:] = np.cumsum(
        expected_dimensions * (expected_dimensions + 1) // 2
    )
    projector_metadata_passed = bool(
        np.array_equal(projector_cluster_indices, low)
        and np.array_equal(projector_dimensions, expected_dimensions)
        and np.array_equal(projector_offsets, expected_offsets)
        and packed_projectors.shape == (int(expected_offsets[-1]),)
        and packed_projector_gradients.shape
        == (3, int(expected_offsets[-1]))
        and representation
        == "upper_triangle_of_nonnegative_total_Sz_representative;"
        "spin_inversion_partner_included_by_cluster_multiplicity"
    )
    projector_value_error = 0.0
    projector_gradient_error = 0.0
    projector_energy_gradient_error = 0.0
    finite_failure_sentinel = float(np.finfo(np.float64).max)
    ground_receipt_error = finite_failure_sentinel
    ground_receipt_status = "not_evaluated_due_to_projector_metadata_failure"
    projector_value_status = "finite"
    if projector_metadata_passed:
        for output_index, cluster_index in enumerate(low):
            dimension = int(projector_dimensions[output_index])
            triangle = np.triu_indices(dimension)
            start = int(projector_offsets[output_index])
            stop = int(projector_offsets[output_index + 1])
            projector = np.zeros((dimension, dimension), dtype=np.float64)
            projector[triangle] = packed_projectors[start:stop]
            projector[(triangle[1], triangle[0])] = projector[triangle]
            diagonal = np.diag(projector)
            pivot = int(np.argmax(diagonal))
            pivot_norm = float(np.sqrt(max(0.0, diagonal[pivot])))
            if (
                not np.all(np.isfinite(diagonal))
                or not np.isfinite(pivot_norm)
                or pivot_norm <= np.finfo(np.float64).tiny
            ):
                projector_value_error = finite_failure_sentinel
                projector_value_status = "invalid_or_zero_projector_pivot"
                break
            vector = projector[:, pivot] / pivot_norm
            reconstructed = np.outer(vector, vector)
            operator_record = sector_operators()[int(abs_sz[cluster_index])]
            operators = operator_record.parameter_matrices
            block_hamiltonian = np.tensordot(theta, operators, axes=(0, 0))
            absolute_energy = float(
                arrays["ground_energy_meV"]
                + energy[int(cluster_index)]
            )
            h_vector = block_hamiltonian @ vector
            projector_value_error = max(
                projector_value_error,
                _maximum_difference(projector, reconstructed),
                abs(float(np.dot(vector, vector)) - 1.0),
                _maximum_absolute(h_vector - absolute_energy * vector),
            )
            if output_index == 0:
                ground_receipt_error = _maximum_difference(
                    projector, ground_projector
                )
                ground_receipt_status = ground_receipt_error.status
            for parameter_index, operator in enumerate(operators):
                derivative = np.zeros((dimension, dimension), dtype=np.float64)
                derivative[triangle] = packed_projector_gradients[
                    parameter_index, start:stop
                ]
                derivative[(triangle[1], triangle[0])] = derivative[triangle]
                vector_derivative = derivative @ vector
                reconstructed_derivative = (
                    np.outer(vector_derivative, vector)
                    + np.outer(vector, vector_derivative)
                )
                b_vector = operator @ vector
                h_derivative_vector = block_hamiltonian @ vector_derivative
                differentiated_commutator = (
                    np.outer(b_vector, vector)
                    - np.outer(vector, b_vector)
                    + np.outer(h_derivative_vector, vector)
                    + np.outer(h_vector, vector_derivative)
                    - np.outer(vector_derivative, h_vector)
                    - np.outer(vector, h_derivative_vector)
                )
                projector_gradient_error = max(
                    projector_gradient_error,
                    _maximum_difference(derivative, derivative.T),
                    abs(float(np.trace(derivative))),
                    _maximum_difference(derivative, reconstructed_derivative),
                    _maximum_absolute(differentiated_commutator),
                )
                expected_excitation_gradient = (
                    float(np.dot(vector, b_vector))
                    - float(arrays["ground_energy_gradient"][parameter_index])
                )
                projector_energy_gradient_error = max(
                    projector_energy_gradient_error,
                    abs(
                        float(energy_gradient[parameter_index, cluster_index])
                        - expected_excitation_gradient
                    ),
                )
    checks["registered_low_projector_receipt_and_response"] = {
        "passed": bool(
            projector_metadata_passed
            and projector_value_status == "finite"
            and ground_receipt_status in {"finite", "exact_discrete_match"}
            and max(
                projector_value_error,
                projector_gradient_error,
                projector_energy_gradient_error,
                ground_receipt_error,
            )
            <= 2.0e-10
        ),
        "metadata_passed": projector_metadata_passed,
        "registered_projector_count": int(low.size),
        "packed_scalar_count": int(packed_projectors.size),
        "value_max_abs_error": projector_value_error,
        "value_status": projector_value_status,
        "gradient_max_abs_error": projector_gradient_error,
        "excitation_gradient_max_abs_error": projector_energy_gradient_error,
        "ground_projector_receipt_max_abs_error": ground_receipt_error,
        "ground_projector_receipt_status": ground_receipt_status,
        "full_space_partner_rule": "spin inversion plus registered multiplicity",
        "arbitrary_within_cluster_columns_saved": False,
    }

    weights = np.asarray(arrays["all_cluster_raising_weights"], dtype=np.float64)
    weight_gradient = np.asarray(
        arrays["all_cluster_raising_weight_gradients"], dtype=np.float64
    )
    norms = np.asarray(arrays["raised_state_norms"], dtype=np.float64)
    norm_gradient = np.asarray(
        arrays["raised_state_norm_gradients"], dtype=np.float64
    )
    low_sum = np.asarray(
        arrays["registered_low_cluster_weight_sums"], dtype=np.float64
    )
    low_sum_gradient = np.asarray(
        arrays["registered_low_cluster_weight_sum_gradients"], dtype=np.float64
    )
    complement = np.asarray(
        arrays["complement_cluster_weight_sums"], dtype=np.float64
    )
    complement_gradient = np.asarray(
        arrays["complement_cluster_weight_sum_gradients"], dtype=np.float64
    )
    weight_value_error = max(
        _maximum_difference(np.sum(weights, axis=1), norms),
        _maximum_difference(np.sum(weights[:, low], axis=1), low_sum),
        _maximum_difference(low_sum + complement, norms),
    )
    weight_gradient_error = max(
        _maximum_difference(np.sum(weight_gradient, axis=2), norm_gradient),
        _maximum_difference(
            np.sum(weight_gradient[:, :, low], axis=2), low_sum_gradient
        ),
        _maximum_difference(
            low_sum_gradient + complement_gradient, norm_gradient
        ),
    )
    checks["full_spectrum_weight_sum_rules"] = {
        "passed": max(weight_value_error, weight_gradient_error) <= 2.0e-8,
        "value_max_abs_error": weight_value_error,
        "gradient_max_abs_error": weight_gradient_error,
        "low_energy_sum_is_full_norm": False,
        "minimum_complement_weight": float(np.min(complement)),
    }

    recomputed_profiles, recomputed_profile_gradient = _profile_recomputation(
        arrays, low_only=False
    )
    low_only_profiles, _ = _profile_recomputation(arrays, low_only=True)
    profile_value_error = _maximum_difference(
        arrays["broadened_profiles"], recomputed_profiles
    )
    profile_gradient_error = _maximum_difference(
        arrays["broadened_profile_gradients"], recomputed_profile_gradient
    )
    tail_contribution = _maximum_difference(recomputed_profiles, low_only_profiles)
    checks["complete_unit_peak_height_Gaussian_profiles"] = {
        "passed": bool(
            profile_value_error <= 2.0e-8
            and profile_gradient_error <= 2.0e-6
            and int(np.asarray(arrays["profile_source_cluster_count"])) == 2220
            and bool(np.asarray(arrays["profile_uses_complement_weights"]))
        ),
        "value_max_abs_error": profile_value_error,
        "gradient_max_abs_error": profile_gradient_error,
        "maximum_omitted_tail_contribution_if_low_only": tail_contribution,
        "uses_all_2220_clusters": True,
        "unit_peak_height": True,
    }

    result_view = {
        name: arrays[name]
        for name in (
            "ground_energy_meV",
            "ground_energy_gradient",
            "all_cluster_excitation_energies_meV",
            "all_cluster_excitation_energy_gradients",
            "low_cluster_trace_invariants",
            "low_cluster_trace_invariant_gradients",
            "low_cluster_trace_order_count",
            "all_cluster_raising_weights",
            "all_cluster_raising_weight_gradients",
            "raised_state_norms",
            "raised_state_norm_gradients",
            "broadened_profiles",
            "broadened_profile_gradients",
        )
    }
    definition = _definition_from_arrays(arrays)
    normalization = _normalization_from_arrays(arrays)
    features, feature_jacobian, offsets = normalized_features_and_jacobian(
        result_view, definition, normalization
    )
    feature_error = _maximum_difference(
        features, arrays["objective_target_features"]
    )
    feature_jacobian_error = _maximum_difference(
        feature_jacobian, arrays["objective_feature_jacobian"]
    )
    checks["objective_feature_recomputation"] = {
        "passed": max(feature_error, feature_jacobian_error) <= 2.0e-10,
        "value_max_abs_error": feature_error,
        "jacobian_max_abs_error": feature_jacobian_error,
        "target_scalar_gradient_is_sufficient_evidence": False,
    }
    observable, observable_jacobian, observable_offsets, observable_names = (
        complete_observables_and_jacobian(result_view)
    )
    observable_error = _maximum_difference(
        observable, arrays["complete_observable_values"]
    )
    observable_jacobian_error = _maximum_difference(
        observable_jacobian, arrays["complete_observable_jacobian"]
    )
    observable_metadata_passed = bool(
        np.array_equal(observable_offsets, arrays["complete_observable_offsets"])
        and np.array_equal(
            np.asarray(observable_names), arrays["complete_observable_family_names"]
        )
    )
    checks["complete_observable_recomputation"] = {
        "passed": bool(
            max(observable_error, observable_jacobian_error) <= 2.0e-10
            and observable_metadata_passed
        ),
        "value_max_abs_error": observable_error,
        "jacobian_max_abs_error": observable_jacobian_error,
        "metadata_passed": observable_metadata_passed,
        "observable_count": int(observable.size),
    }
    passed = all(row["passed"] for row in checks.values())
    return {
        "passed": bool(passed),
        "checks": checks,
        "candidate_accessed": False,
    }


def compare_to_reference(
    observed: dict[str, np.ndarray],
    reference: dict[str, np.ndarray],
    windows: dict[str, float],
) -> dict[str, Any]:
    """Compare a neutral output archive to the frozen construction reference."""

    missing = sorted(set(reference) - set(observed))
    extra_forbidden = sorted(
        name
        for name in observed
        if "per_eigenstate" in name.lower()
        or "ordered_eigenvector" in name.lower()
        or "eigenvector_derivative" in name.lower()
    )
    rows: dict[str, dict[str, Any]] = {}
    for name, expected in reference.items():
        if name not in observed:
            continue
        value = np.asarray(observed[name])
        expected_array = np.asarray(expected)
        difference = _maximum_difference(value, expected_array)
        window = float(windows.get(name, 0.0))
        rows[name] = {
            "shape_matches": value.shape == expected_array.shape,
            "dtype_matches": value.dtype == expected_array.dtype,
            **difference.record(),
            "window": window,
            "passed": bool(
                value.shape == expected_array.shape
                and value.dtype == expected_array.dtype
                and difference.magnitude_defined
                and difference <= window
            ),
        }
    passed = bool(
        not missing
        and not extra_forbidden
        and all(row["passed"] for row in rows.values())
    )
    return {
        "passed": passed,
        "missing": missing,
        "forbidden": extra_forbidden,
        "arrays": rows,
    }


def _refresh_derived_arrays(arrays: dict[str, np.ndarray]) -> None:
    definition = _definition_from_arrays(arrays)
    normalization = _normalization_from_arrays(arrays)
    result = {
        name: arrays[name]
        for name in (
            "ground_energy_meV",
            "ground_energy_gradient",
            "all_cluster_excitation_energies_meV",
            "all_cluster_excitation_energy_gradients",
            "low_cluster_trace_invariants",
            "low_cluster_trace_invariant_gradients",
            "low_cluster_trace_order_count",
            "all_cluster_raising_weights",
            "all_cluster_raising_weight_gradients",
            "raised_state_norms",
            "raised_state_norm_gradients",
            "broadened_profiles",
            "broadened_profile_gradients",
        )
    }
    features, jacobian, _ = normalized_features_and_jacobian(
        result, definition, normalization
    )
    arrays["objective_target_features"] = features
    arrays["objective_feature_jacobian"] = jacobian
    observable, observable_jacobian, _, _ = complete_observables_and_jacobian(
        result
    )
    arrays["complete_observable_values"] = observable
    arrays["complete_observable_jacobian"] = observable_jacobian


def run_negative_mutations(
    reference: dict[str, np.ndarray],
    manifest: dict[str, Any],
    windows: dict[str, float],
) -> dict[str, Any]:
    """Inject registered scientific errors and require every one to fail."""

    baseline_internal = validate_internal_science(reference, manifest)
    baseline_compare = compare_to_reference(reference, reference, windows)
    mutations: dict[str, dict[str, Any]] = {}

    # A full-space doublet may be rotated, whereas its projector weight may not.
    angle = 0.371
    basis = np.eye(2, dtype=np.float64)
    rotation = np.asarray(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )
    state = np.asarray([0.8, -0.3], dtype=np.float64)
    invariant_before = projector_weight(basis, state)
    invariant_after = projector_weight(basis @ rotation, state)
    column_before = float((basis[:, 0] @ state) ** 2)
    column_after = float(((basis @ rotation)[:, 0] @ state) ** 2)
    mutations["rotated_degenerate_basis_column_output"] = {
        "projector_weight_abs_difference": abs(invariant_before - invariant_after),
        "single_column_weight_abs_difference": abs(column_before - column_after),
        "comparison_accepted": False,
        "passed": bool(
            abs(invariant_before - invariant_after) <= 1.0e-14
            and abs(column_before - column_after) > 1.0e-3
        ),
        "reason": "only the invariant projector weight is an allowed output",
    }

    missing_ground = copy.deepcopy(reference)
    wrong_excitation_gradient = np.asarray(
        reference["all_cluster_excitation_energy_gradients"], dtype=np.float64
    ) + np.asarray(reference["ground_energy_gradient"], dtype=np.float64)[:, None]
    missing_ground["all_cluster_excitation_energy_gradients"] = (
        wrong_excitation_gradient
    )
    low = np.asarray(reference["low_cluster_indices"], dtype=np.int64)
    multiplicity = np.asarray(reference["all_cluster_multiplicity"], dtype=np.int64)[
        low
    ]
    order_count = np.asarray(
        reference["low_cluster_trace_order_count"], dtype=np.int64
    )
    wrong_trace_gradient = np.zeros_like(
        reference["low_cluster_trace_invariant_gradients"]
    )
    energy = np.asarray(reference["all_cluster_excitation_energies_meV"])
    for cluster_index, count in enumerate(order_count):
        for order in range(1, int(count) + 1):
            wrong_trace_gradient[:, cluster_index, order - 1] = (
                multiplicity[cluster_index]
                * order
                * energy[low[cluster_index]] ** (order - 1)
                * wrong_excitation_gradient[:, low[cluster_index]]
            )
    missing_ground["low_cluster_trace_invariant_gradients"] = wrong_trace_gradient
    _, wrong_profile_gradient = _profile_recomputation(missing_ground)
    missing_ground["broadened_profile_gradients"] = wrong_profile_gradient
    _refresh_derived_arrays(missing_ground)
    missing_ground_internal = validate_internal_science(missing_ground, manifest)
    missing_ground_compare = compare_to_reference(
        missing_ground, reference, windows
    )
    mutations["missing_ground_energy_derivative_in_K"] = {
        "internal_consistency_passed": missing_ground_internal["passed"],
        "comparison_accepted": missing_ground_compare["passed"],
        "passed": not missing_ground_compare["passed"],
    }

    per_column = copy.deepcopy(reference)
    weights = np.array(reference["all_cluster_raising_weights"], copy=True)
    candidates = np.flatnonzero(
        (reference["all_cluster_multiplicity"] == 2) & (weights[0] > 0.0)
    )
    chosen = int(candidates[np.argmax(weights[0, candidates])])
    weights[0, chosen] *= 0.5
    per_column["all_cluster_raising_weights"] = weights
    _refresh_derived_arrays(per_column)
    per_column_internal = validate_internal_science(per_column, manifest)
    per_column_compare = compare_to_reference(per_column, reference, windows)
    mutations["one_rotated_column_reported_instead_of_cluster_weight"] = {
        "cluster_index": chosen,
        "internal_consistency_passed": per_column_internal["passed"],
        "comparison_accepted": per_column_compare["passed"],
        "passed": bool(
            not per_column_internal["passed"] and not per_column_compare["passed"]
        ),
    }

    moving_grid = copy.deepcopy(reference)
    scale = float(manifest["target"]["E_scale_star_meV"])
    scale_step = 1.0e-7
    scale_profiles: list[np.ndarray] = []
    for displaced_scale in (scale - scale_step, scale + scale_step):
        temporary = copy.deepcopy(reference)
        temporary["omega_grid_meV"] = (
            np.asarray(reference["x_grid"]) * displaced_scale
        )
        temporary["gaussian_fwhm_meV"] = np.asarray(0.02 * displaced_scale)
        profile, _ = _profile_recomputation(temporary)
        scale_profiles.append(profile)
    scale_derivative = (scale_profiles[1] - scale_profiles[0]) / (
        2.0 * scale_step
    )
    moving_grid_gradient = np.array(
        reference["broadened_profile_gradients"], copy=True
    )
    moving_grid_gradient[0] -= scale_derivative
    moving_grid["broadened_profile_gradients"] = moving_grid_gradient
    _refresh_derived_arrays(moving_grid)
    moving_grid_internal = validate_internal_science(moving_grid, manifest)
    moving_grid_compare = compare_to_reference(moving_grid, reference, windows)
    mutations["current_J1_moves_grid_and_fwhm"] = {
        "internal_consistency_passed": moving_grid_internal["passed"],
        "comparison_accepted": moving_grid_compare["passed"],
        "passed": bool(
            not moving_grid_internal["passed"] and not moving_grid_compare["passed"]
        ),
    }

    low_only = copy.deepcopy(reference)
    low_profile, low_profile_gradient = _profile_recomputation(
        reference, low_only=True
    )
    low_only["broadened_profiles"] = low_profile
    low_only["broadened_profile_gradients"] = low_profile_gradient
    low_only["profile_source_cluster_count"] = np.asarray(
        int(np.asarray(reference["low_cluster_indices"]).size), dtype=np.int32
    )
    low_only["profile_uses_complement_weights"] = np.asarray(False)
    _refresh_derived_arrays(low_only)
    low_internal = validate_internal_science(low_only, manifest)
    low_compare = compare_to_reference(low_only, reference, windows)
    mutations["only_18_low_clusters_used_for_complete_profile"] = {
        "internal_consistency_passed": low_internal["passed"],
        "comparison_accepted": low_compare["passed"],
        "passed": bool(not low_internal["passed"] and not low_compare["passed"]),
    }

    unit_area = copy.deepcopy(reference)
    sigma = float(reference["gaussian_fwhm_meV"]) / (
        2.0 * np.sqrt(2.0 * np.log(2.0))
    )
    normalization = 1.0 / (np.sqrt(2.0 * np.pi) * sigma)
    unit_area["broadened_profiles"] = (
        np.asarray(reference["broadened_profiles"]) * normalization
    )
    unit_area["broadened_profile_gradients"] = (
        np.asarray(reference["broadened_profile_gradients"]) * normalization
    )
    _refresh_derived_arrays(unit_area)
    area_internal = validate_internal_science(unit_area, manifest)
    area_compare = compare_to_reference(unit_area, reference, windows)
    mutations["unit_area_Gaussian_replaces_unit_peak_height"] = {
        "internal_consistency_passed": area_internal["passed"],
        "comparison_accepted": area_compare["passed"],
        "passed": bool(
            not area_internal["passed"] and not area_compare["passed"]
        ),
    }

    omitted_response = copy.deepcopy(reference)
    omitted_response["raised_state_norm_gradients"] = np.zeros_like(
        reference["raised_state_norm_gradients"]
    )
    omitted_response["ground_projector_gradient_Sz0"] = np.zeros_like(
        reference["ground_projector_gradient_Sz0"]
    )
    omitted_internal = validate_internal_science(omitted_response, manifest)
    omitted_compare = compare_to_reference(omitted_response, reference, windows)
    mutations["ground_state_response_omitted_from_raised_norms"] = {
        "internal_consistency_passed": omitted_internal["passed"],
        "comparison_accepted": omitted_compare["passed"],
        "passed": bool(
            not omitted_internal["passed"] and not omitted_compare["passed"]
        ),
    }
    return {
        "baseline_internal_passed": baseline_internal["passed"],
        "baseline_reference_comparison_passed": baseline_compare["passed"],
        "mutations": mutations,
        "mutation_count": len(mutations),
        "passed": bool(
            baseline_internal["passed"]
            and baseline_compare["passed"]
            and all(row["passed"] for row in mutations.values())
        ),
        "candidate_accessed": False,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observed", type=Path)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument(
        "--specification", type=Path, default=DEFAULT_SPECIFICATION
    )
    parser.add_argument(
        "--finite-difference-calibration",
        type=Path,
        default=DEFAULT_CALIBRATION,
    )
    parser.add_argument("--mode")
    parser.add_argument("--acknowledgement")
    parser.add_argument("--expected-specification-sha256")
    parser.add_argument("--expected-manifest-sha256")
    parser.add_argument("--expected-summary-sha256")
    parser.add_argument("--expected-finite-difference-calibration-sha256")
    parser.add_argument("--expected-reference-sha256")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    if args.observed is None:
        failure = AuthorityGateError(
            "missing_observed_path",
            "caller did not provide an observed result path",
        )
        result = {
            "schema": "adbc-quspin-18-spectral-inverse-authority-failure-v1",
            "problem_id": "ADBC-QUSPIN-18",
            "phase": "authority_gate",
            "authority_gate": {
                "passed": False,
                "failure_code": failure.code,
                "message": str(failure),
                "details": failure.details,
                "observed_scientific_arrays_loaded": False,
            },
            "candidate_accessed": False,
            "formal_performance_measurement_count": 0,
            "passed": False,
        }
        print(_json_text(result, indent=2))
        return 2
    try:
        authority = validate_authority_gate(
            observed_path=args.observed,
            reference_path=args.reference,
            manifest_path=args.manifest,
            summary_path=args.summary,
            specification_path=args.specification,
            calibration_path=args.finite_difference_calibration,
            expected_sha256={
                "specification": args.expected_specification_sha256,
                "manifest": args.expected_manifest_sha256,
                "summary": args.expected_summary_sha256,
                "finite_difference_calibration": (
                    args.expected_finite_difference_calibration_sha256
                ),
                "reference": args.expected_reference_sha256,
            },
            mode=args.mode,
            acknowledgement=args.acknowledgement,
        )
    except AuthorityGateError as error:
        result = {
            "schema": "adbc-quspin-18-spectral-inverse-authority-failure-v1",
            "problem_id": "ADBC-QUSPIN-18",
            "phase": "authority_gate",
            "authority_gate": {
                "passed": False,
                "failure_code": error.code,
                "message": str(error),
                "details": error.details,
                "observed_scientific_arrays_loaded": False,
            },
            "candidate_accessed": False,
            "formal_performance_measurement_count": 0,
            "passed": False,
        }
        print(_json_text(result, indent=2))
        return 2

    observed_snapshot = authority["_observed_snapshot"]
    reference_snapshot = authority["_reference_snapshot"]
    manifest = authority["_manifest_document"]
    summary = authority["_summary_document"]
    public_authority = _public_authority_record(authority)
    try:
        reference = _load_npz_bytes(reference_snapshot.data)
    except Exception as error:
        result = {
            "schema": "adbc-quspin-18-spectral-inverse-check-v2",
            "problem_id": "ADBC-QUSPIN-18",
            "phase": "frozen_reference_load",
            "authority_gate": public_authority,
            "candidate_accessed": False,
            "reference": {
                "repository_relative_path": AUTHORITY_RELATIVE_PATHS["reference"],
                "sha256": reference_snapshot.sha256,
                "status": "archive_load_error",
                "error_type": type(error).__name__,
            },
            "passed": False,
            "formal_performance_measurement_count": 0,
        }
        print(_json_text(result, indent=2))
        return 2
    reference_identity = validate_reference_identity_metadata(
        reference, public_authority
    )
    if not reference_identity["passed"]:
        result = {
            "schema": "adbc-quspin-18-spectral-inverse-check-v2",
            "problem_id": "ADBC-QUSPIN-18",
            "phase": "frozen_reference_identity",
            "authority_gate": public_authority,
            "reference_identity": reference_identity,
            "candidate_accessed": False,
            "observed_scientific_arrays_loaded": False,
            "formal_performance_measurement_count": 0,
            "passed": False,
        }
        print(_json_text(result, indent=2))
        return 2
    try:
        if public_authority["mode"] == FROZEN_REFERENCE_SELF_CHECK_MODE:
            observed = reference
        else:
            observed = _load_npz_bytes(observed_snapshot.data)
    except Exception as error:
        result = {
            "schema": "adbc-quspin-18-spectral-inverse-check-v2",
            "problem_id": "ADBC-QUSPIN-18",
            "phase": "observed_result_load",
            "authority_gate": public_authority,
            "candidate_accessed": False,
            "observed": {
                "file_name": observed_snapshot.path.name,
                "sha256": observed_snapshot.sha256,
                "status": "archive_load_error",
                "error_type": type(error).__name__,
            },
            "passed": False,
            "formal_performance_measurement_count": 0,
        }
        print(_json_text(result, indent=2))
        return 2
    try:
        internal = validate_internal_science(observed, manifest)
    except Exception as error:
        internal = {
            "passed": False,
            "status": "observed_science_validation_error",
            "error_type": type(error).__name__,
            "candidate_accessed": False,
        }
    try:
        comparison = compare_to_reference(
            observed,
            reference,
            summary["candidate_independent_comparison_windows"],
        )
    except Exception as error:
        comparison = {
            "passed": False,
            "status": "reference_comparison_error",
            "error_type": type(error).__name__,
        }
    result = {
        "schema": "adbc-quspin-18-spectral-inverse-check-v2",
        "problem_id": "ADBC-QUSPIN-18",
        "evaluation_mode": public_authority["mode"],
        "authority_gate": public_authority,
        "release_review_eligible": public_authority["release_review_eligible"],
        "external_result_comparison": public_authority[
            "external_result_comparison"
        ],
        "self_check_not_a_release_review": public_authority[
            "self_check_not_a_release_review"
        ],
        "candidate_accessed": False,
        "observed": {
            "file_name": observed_snapshot.path.name,
            "sha256": observed_snapshot.sha256,
        },
        "reference": {
            "repository_relative_path": AUTHORITY_RELATIVE_PATHS["reference"],
            "sha256": reference_snapshot.sha256,
        },
        "reference_identity": reference_identity,
        "internal_science": internal,
        "reference_comparison": comparison,
        "passed": bool(internal["passed"] and comparison["passed"]),
        "formal_performance_measurement_count": 0,
    }
    print(_json_text(result, indent=2))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
