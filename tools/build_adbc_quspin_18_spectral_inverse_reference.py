#!/usr/bin/env python3
"""Build the Candidate-independent Q18 L4/P3 numerical reference."""

from __future__ import annotations

import argparse
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import platform
import sys
from typing import Any
import zipfile

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from ad_shadows_bench.quspin_q18_spectral_inverse_reference import (  # noqa: E402
    PARAMETER_NAMES,
    array_inventory,
    audit_registered_domain_point,
    build_objective_normalization,
    complete_observables_and_jacobian,
    discover_target_definition,
    evaluate_registered_reference,
    normalized_features_and_jacobian,
    objective_value_and_gradient,
    sector_operators,
)
from check_adbc_quspin_18_spectral_inverse_reference import (  # noqa: E402
    run_negative_mutations,
    validate_internal_science,
)


DEFAULT_MANIFEST = (
    ROOT
    / "evidence/inputs/adbc-quspin-18-spectral-inverse-v1/target-manifest.json"
)
DEFAULT_OUTPUT_DIRECTORY = (
    ROOT / "evidence/probes/adbc-quspin-18-spectral-inverse-v1"
)
SPECIFICATION = ROOT / "benchmark/adbc-quspin-18-spectral-inverse-v1.json"
REFERENCE_MODULE = (
    ROOT / "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py"
)
CHECKER = ROOT / "tools/check_adbc_quspin_18_spectral_inverse_reference.py"
THREAD_ENVIRONMENT = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _public_output_path(path: Path) -> str:
    """Represent an output without publishing a construction-machine path."""

    resolved = path.resolve()
    if resolved.is_relative_to(ROOT):
        return str(resolved.relative_to(ROOT))
    return resolved.name


def _array_sha256(value: np.ndarray) -> str:
    array = np.asarray(value)
    if array.dtype.kind in "SU":
        payload = np.ascontiguousarray(array).tobytes()
    else:
        payload = np.ascontiguousarray(array.astype(array.dtype.newbyteorder("<"))).tobytes()
    return hashlib.sha256(payload).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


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


def _write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".partial")
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            json.dump(
                _json_compatible(value),
                stream,
                indent=2,
                sort_keys=True,
                allow_nan=False,
                default=_json_default,
            )
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _write_deterministic_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".partial")
    with temporary.open("wb") as stream:
        with zipfile.ZipFile(
            stream, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            for name in sorted(arrays):
                buffer = io.BytesIO()
                np.lib.format.write_array(
                    buffer,
                    np.asarray(arrays[name]),
                    allow_pickle=False,
                )
                info = zipfile.ZipInfo(
                    filename=f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0)
                )
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, buffer.getvalue(), compress_type=zipfile.ZIP_DEFLATED)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _array_identity_inventory(
    arrays: dict[str, np.ndarray], *, excluded_names: set[str] | None = None
) -> dict[str, dict[str, Any]]:
    excluded = excluded_names or set()
    return {
        name: {
            "dtype": str(np.asarray(value).dtype),
            "shape": list(np.asarray(value).shape),
            "sha256": _array_sha256(np.asarray(value)),
        }
        for name, value in sorted(arrays.items())
        if name not in excluded
    }


def migrate_reference_checker_identity(
    path: Path,
    *,
    expected_archive_sha256: str,
    expected_old_checker_sha256: str,
    new_checker_sha256: str,
) -> dict[str, Any]:
    """Deterministically migrate only the frozen NPZ checker identity field."""

    path = path.resolve(strict=True)
    if _sha256(path) != expected_archive_sha256:
        raise ValueError("reference archive differs from expected pre-migration SHA256")
    if any(
        len(value) != 64 or any(character not in "0123456789abcdef" for character in value)
        for value in (expected_old_checker_sha256, new_checker_sha256)
    ):
        raise ValueError("checker identities must be lowercase SHA256 strings")
    with np.load(path, allow_pickle=False) as archive:
        arrays = {name: np.asarray(archive[name]) for name in archive.files}
    if "checker_sha256" not in arrays:
        raise ValueError("reference archive lacks checker_sha256 identity metadata")
    old_identity = np.asarray(arrays["checker_sha256"])
    if old_identity.shape != () or old_identity.item() != expected_old_checker_sha256:
        raise ValueError("reference archive checker identity differs from expectation")
    before_inventory = _array_identity_inventory(
        arrays, excluded_names={"checker_sha256"}
    )
    replacement = np.asarray(new_checker_sha256)
    if replacement.dtype != old_identity.dtype or replacement.shape != old_identity.shape:
        raise ValueError("checker identity migration would change metadata dtype or shape")
    arrays["checker_sha256"] = replacement

    migration_target = path.with_name(path.name + ".identity-migration")
    if migration_target.exists():
        raise FileExistsError("identity migration target already exists")
    try:
        _write_deterministic_npz(migration_target, arrays)
        with np.load(migration_target, allow_pickle=False) as migrated_archive:
            migrated = {
                name: np.asarray(migrated_archive[name])
                for name in migrated_archive.files
            }
        after_inventory = _array_identity_inventory(
            migrated, excluded_names={"checker_sha256"}
        )
        if before_inventory != after_inventory:
            raise RuntimeError("a non-checker NPZ array changed during identity migration")
        migrated_identity = np.asarray(migrated["checker_sha256"])
        if (
            migrated_identity.shape != ()
            or migrated_identity.dtype != old_identity.dtype
            or migrated_identity.item() != new_checker_sha256
        ):
            raise RuntimeError("migrated checker identity is not exact")
        new_archive_sha256 = _sha256(migration_target)
        os.replace(migration_target, path)
    except BaseException:
        migration_target.unlink(missing_ok=True)
        migration_target.with_name(
            migration_target.name + ".partial"
        ).unlink(missing_ok=True)
        raise
    inventory_bytes = json.dumps(
        before_inventory, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return {
        "migration_kind": "checker_identity_metadata_only",
        "old_archive_sha256": expected_archive_sha256,
        "new_archive_sha256": new_archive_sha256,
        "old_checker_sha256": expected_old_checker_sha256,
        "new_checker_sha256": new_checker_sha256,
        "non_checker_array_count": len(before_inventory),
        "non_checker_array_inventory_sha256": hashlib.sha256(
            inventory_bytes
        ).hexdigest(),
        "non_checker_arrays_unchanged": True,
        "scientific_expected_values_changed": False,
        "comparison_windows_changed": False,
        "candidate_accessed": False,
        "formal_performance_measurement_count": 0,
    }


def _validate_manifest(manifest: dict[str, Any], manifest_path: Path) -> None:
    if manifest["schema"] != "adbc-quspin-18-spectral-inverse-target-manifest-v1":
        raise ValueError("unexpected Q18 inverse target manifest schema")
    if manifest["candidate_accessed"] is not False:
        raise ValueError("target manifest must state candidate_accessed=false")
    if manifest["registered_execution"]["scale"] != "L4_P3":
        raise ValueError("only L4/P3 is registered for this construction")
    if manifest["status"]["formal_performance_measurement_count"] != 0:
        raise ValueError("construction manifest cannot contain performance measurements")
    if "L2_P3" not in manifest["excluded_execution"]:
        raise ValueError("L2/P3 must remain excluded from execution")
    source = manifest["source_specification"]
    if _sha256(SPECIFICATION) != source["sha256"]:
        raise ValueError("Q18 specification bytes differ from the reviewed binding")
    review = ROOT / source["passing_independent_review"]["path"]
    if _sha256(review) != source["passing_independent_review"]["sha256"]:
        raise ValueError("Q18 passing review receipt differs from the manifest binding")
    for record in manifest["existing_forward_evidence"].values():
        path = ROOT / record["path"]
        if _sha256(path) != record["sha256"]:
            raise ValueError(f"forward evidence differs from its binding: {path}")
    target = manifest["target"]
    if (
        target["E_scale_star_meV"] != 0.101
        or target["gaussian_fwhm_meV"] != 0.00202
        or target["dimensionless_x_grid"]
        != {"minimum": 0.0, "maximum": 5.5, "point_count": 5501}
        or target["current_J1_changes_grid_or_fwhm"] is not False
        or target["unit_area_normalization_used"] is not False
    ):
        raise ValueError("target scale, grid, or unit-height Gaussian changed")
    bounds = np.asarray(manifest["parameter_domain"]["bounds_meV"], dtype=float)
    target_theta = np.asarray(target["theta_star_meV"], dtype=float)
    starts = np.asarray(manifest["deterministic_initial_points_meV"], dtype=float)
    if bounds.shape != (3, 2) or starts.ndim != 2 or starts.shape[1] != 3:
        raise ValueError("parameter bounds or initial points have wrong shapes")
    if not np.all((target_theta > bounds[:, 0]) & (target_theta < bounds[:, 1])):
        raise ValueError("target must be strictly inside its parameter bounds")
    if not np.all((starts > bounds[:, 0]) & (starts < bounds[:, 1])):
        raise ValueError("every deterministic start must be strictly inside the box")
    if np.any(np.all(starts == target_theta[None, :], axis=1)):
        raise ValueError("a deterministic inverse start equals the target")
    if not manifest_path.is_file():
        raise ValueError("manifest path must be a regular file")


def _aggregate_legacy_archive(
    path: Path,
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        absolute_energy = np.asarray(
            archive["physical_energies_meV"], dtype=np.float64
        )
        energy = np.asarray(
            archive["physical_excitation_energies_meV"], dtype=np.float64
        )
        per_state_weight = np.asarray(
            archive["site_raising_spectral_weights"], dtype=np.float64
        )
        profiles = np.asarray(
            archive["site_raising_broadened_profiles"], dtype=np.float64
        )
        norms = np.asarray(archive["raised_state_norms"], dtype=np.float64)
        grid = np.asarray(archive["profile_energy_over_abs_J1"], dtype=np.float64)
    tolerance = (
        256.0
        * 4096
        * np.finfo(np.float64).eps
        * max(1.0, float(np.max(np.abs(energy))))
    )
    cluster_energy: list[float] = []
    cluster_weight: list[np.ndarray] = []
    start = 0
    while start < energy.size:
        stop = start + 1
        while stop < energy.size and energy[stop] - energy[start] <= tolerance:
            stop += 1
        cluster_energy.append(float(np.mean(energy[start:stop])))
        cluster_weight.append(np.sum(per_state_weight[:, start:stop], axis=1))
        start = stop
    return (
        float(absolute_energy[0]),
        np.asarray(cluster_energy, dtype=np.float64),
        np.asarray(cluster_weight, dtype=np.float64).T,
        profiles,
        norms,
        grid,
    )


def _maximum_difference(left: np.ndarray, right: np.ndarray) -> float:
    a = np.asarray(left)
    b = np.asarray(right)
    if a.shape != b.shape:
        raise ValueError(
            f"construction comparison shape mismatch: {a.shape} != {b.shape}"
        )
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("construction comparison received a non-finite input")
    difference = float(np.max(np.abs(a - b))) if a.size else 0.0
    if not np.isfinite(difference):
        raise ValueError("construction comparison produced a non-finite result")
    return difference


def _maximum_absolute(value: np.ndarray) -> float:
    array = np.asarray(value)
    if not array.size:
        return 0.0
    if not np.all(np.isfinite(array)):
        raise ValueError("construction array contains a non-finite value")
    maximum = float(np.max(np.abs(array)))
    if not np.isfinite(maximum):
        raise ValueError("construction maximum-absolute calculation is non-finite")
    return maximum


def _crosscheck_forward_evidence(
    manifest: dict[str, Any], target: dict[str, np.ndarray]
) -> tuple[dict[str, Any], dict[str, float]]:
    calibration = _load_json(
        ROOT / manifest["existing_forward_evidence"]["strict_calibration"]["path"]
    )
    methods: dict[str, dict[str, Any]] = {}
    differences: dict[str, list[float]] = {
        "ground_energy": [],
        "cluster_excitation": [],
        "cluster_weight": [],
        "raised_norm": [],
        "profile": [],
        "x_grid": [],
    }
    evidence_keys = ("quspin_host_archive", "independent_kronecker_archive")
    for key in evidence_keys:
        record = manifest["existing_forward_evidence"][key]
        path = ROOT / record["path"]
        ground_energy, energy, weight, profile, norm, x_grid = (
            _aggregate_legacy_archive(path)
        )
        row = {
            "path": record["path"],
            "sha256": _sha256(path),
            "cluster_count": int(energy.size),
            "maximum_abs_differences": {
                "ground_energy_meV": abs(
                    ground_energy - float(target["ground_energy_meV"])
                ),
                "cluster_excitation_energies_meV": _maximum_difference(
                    energy, target["all_cluster_excitation_energies_meV"]
                ),
                "cluster_aggregated_raising_weights": _maximum_difference(
                    weight, target["all_cluster_raising_weights"]
                ),
                "raised_state_norms": _maximum_difference(
                    norm, target["raised_state_norms"]
                ),
                "broadened_profiles": _maximum_difference(
                    profile, target["broadened_profiles"]
                ),
                "dimensionless_x_grid": _maximum_difference(
                    x_grid, target["x_grid"]
                ),
            },
        }
        methods[key] = row
        differences["ground_energy"].append(
            row["maximum_abs_differences"]["ground_energy_meV"]
        )
        differences["cluster_excitation"].append(
            row["maximum_abs_differences"]["cluster_excitation_energies_meV"]
        )
        differences["cluster_weight"].append(
            row["maximum_abs_differences"]["cluster_aggregated_raising_weights"]
        )
        differences["raised_norm"].append(
            row["maximum_abs_differences"]["raised_state_norms"]
        )
        differences["profile"].append(
            row["maximum_abs_differences"]["broadened_profiles"]
        )
        differences["x_grid"].append(
            row["maximum_abs_differences"]["dimensionless_x_grid"]
        )
    existing_windows = calibration["calibrated_float_comparisons"]
    limits = {
        "ground_energy": float(
            existing_windows["physical_energies_meV"]["calibrated_atol"]
        ),
        "cluster_excitation": float(
            existing_windows["physical_excitation_energies_meV"]["calibrated_atol"]
        ),
        "cluster_weight": float(
            existing_windows["site_raising_spectral_weights"]["calibrated_atol"]
        ),
        "raised_norm": float(
            existing_windows["raised_state_norms"]["calibrated_atol"]
        ),
        "profile": float(
            existing_windows["site_raising_broadened_profiles"]["calibrated_atol"]
        ),
        "x_grid": 0.0,
    }
    passed = all(max(differences[name]) <= limits[name] for name in limits)
    return (
        {
            "schema": "adbc-quspin-18-spectral-inverse-forward-crosscheck-v1",
            "problem_id": "ADBC-QUSPIN-18",
            "candidate_accessed": False,
            "quspin_executed_by_this_step": False,
            "independent_kronecker_executed_by_this_step": False,
            "reuse_role": "read and aggregate already frozen strict forward arrays",
            "methods": methods,
            "frozen_limits": limits,
            "passed": bool(passed),
            "formal_performance_measurement_count": 0,
        },
        {name: max(values) for name, values in differences.items()},
    )


def _result_view(result: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {
        name: np.asarray(value)
        for name, value in result.items()
        if isinstance(value, np.ndarray)
    }


def _domain_audit(
    manifest: dict[str, Any], definition: dict[str, np.ndarray]
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    target = np.asarray(manifest["target"]["theta_star_meV"], dtype=np.float64)
    half_widths = np.asarray(
        manifest["parameter_domain"]["half_widths_meV"], dtype=np.float64
    )
    coordinates = np.asarray(
        manifest["parameter_domain"]["calibration_grid_coordinates_per_axis"],
        dtype=np.float64,
    )
    scaled_points = np.asarray(
        list(itertools.product(coordinates, repeat=3)), dtype=np.float64
    )
    points = target[None, :] + scaled_points * half_widths[None, :]
    rows = [
        audit_registered_domain_point(
            point,
            definition,
            manifest["target"]["physical_grid_maximum_meV"],
        )
        for point in points
    ]
    arrays = {
        "domain_audit_scaled_coordinates": scaled_points,
        "domain_audit_parameter_points_meV": points,
        "domain_audit_ground_gaps_meV": np.asarray(
            [row["ground_gap_meV"] for row in rows], dtype=np.float64
        ),
        "domain_audit_same_sector_minimum_gaps_meV": np.asarray(
            [row["same_sector_minimum_gap_meV"] for row in rows],
            dtype=np.float64,
        ),
        "domain_audit_registered_external_gaps_meV": np.asarray(
            [row["registered_minimum_external_gap_meV"] for row in rows],
            dtype=np.float64,
        ),
        "domain_audit_registered_maximum_excitation_meV": np.asarray(
            [row["registered_maximum_excitation_meV"] for row in rows],
            dtype=np.float64,
        ),
        "domain_audit_passed": np.asarray(
            [row["passed"] for row in rows], dtype=np.bool_
        ),
    }
    summary = {
        "schema": "adbc-quspin-18-spectral-inverse-domain-audit-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "candidate_accessed": False,
        "point_count": int(points.shape[0]),
        "all_points_passed": bool(all(row["passed"] for row in rows)),
        "minimum_ground_gap_meV": float(
            np.min(arrays["domain_audit_ground_gaps_meV"])
        ),
        "minimum_same_sector_gap_meV": float(
            np.min(arrays["domain_audit_same_sector_minimum_gaps_meV"])
        ),
        "minimum_registered_external_gap_meV": float(
            np.min(arrays["domain_audit_registered_external_gaps_meV"])
        ),
        "maximum_registered_excitation_meV": float(
            np.max(arrays["domain_audit_registered_maximum_excitation_meV"])
        ),
        "registered_order_changed_point_count": int(
            sum(not row["registered_order_unchanged"] for row in rows)
        ),
        "registered_outside_fixed_grid_point_count": int(
            sum(not row["registered_inside_fixed_grid"] for row in rows)
        ),
        "continuous_box_proof_claimed": False,
        "independent_numeric_review_required": True,
    }
    return summary, arrays


def _evaluate_values(
    theta: np.ndarray,
    definition: dict[str, np.ndarray],
    manifest: dict[str, Any],
    normalization: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    target = manifest["target"]
    x = np.linspace(
        target["dimensionless_x_grid"]["minimum"],
        target["dimensionless_x_grid"]["maximum"],
        target["dimensionless_x_grid"]["point_count"],
        dtype=np.float64,
    )
    result = evaluate_registered_reference(
        theta,
        definition,
        x,
        target["E_scale_star_meV"],
        target["gaussian_fwhm_meV"],
        compute_derivatives=False,
    )
    observable, _, _, _ = complete_observables_and_jacobian(result)
    features, _, _ = normalized_features_and_jacobian(
        result, definition, normalization
    )
    return (
        observable,
        features,
        np.asarray(
            result["registered_low_projector_packed_values"],
            dtype=np.float64,
        ),
    )


def _five_point(
    center: np.ndarray,
    direction_mev: np.ndarray,
    step: float,
    definition: dict[str, np.ndarray],
    manifest: dict[str, Any],
    normalization: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    values: dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for multiplier in (-2, -1, 1, 2):
        point = center + multiplier * step * direction_mev
        domain = audit_registered_domain_point(
            point,
            definition,
            manifest["target"]["physical_grid_maximum_meV"],
        )
        if not domain["passed"]:
            raise RuntimeError("finite-difference point left the registered domain")
        values[multiplier] = _evaluate_values(
            point, definition, manifest, normalization
        )
    observable = (
        values[-2][0]
        - 8.0 * values[-1][0]
        + 8.0 * values[1][0]
        - values[2][0]
    ) / (12.0 * step)
    features = (
        values[-2][1]
        - 8.0 * values[-1][1]
        + 8.0 * values[1][1]
        - values[2][1]
    ) / (12.0 * step)
    projectors = (
        values[-2][2]
        - 8.0 * values[-1][2]
        + 8.0 * values[1][2]
        - values[2][2]
    ) / (12.0 * step)
    return observable, features, projectors


def _error_metrics(
    observed: np.ndarray,
    expected: np.ndarray,
    offsets: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    maximum_errors = np.empty(offsets.size - 1, dtype=np.float64)
    relative_l2 = np.empty(offsets.size - 1, dtype=np.float64)
    for family_index, (start, stop) in enumerate(
        zip(offsets[:-1], offsets[1:], strict=True)
    ):
        difference = observed[int(start) : int(stop)] - expected[
            int(start) : int(stop)
        ]
        reference = expected[int(start) : int(stop)]
        maximum_errors[family_index] = _maximum_difference(
            observed[int(start) : int(stop)], reference
        )
        relative_l2[family_index] = float(
            np.linalg.norm(difference)
            / max(np.linalg.norm(reference), np.finfo(np.float64).tiny)
        )
    return maximum_errors, relative_l2


def _finite_difference_calibration(
    manifest: dict[str, Any],
    definition: dict[str, np.ndarray],
    normalization: dict[str, np.ndarray],
    target_result: dict[str, np.ndarray],
    target_features: np.ndarray,
    target_feature_jacobian: np.ndarray,
) -> tuple[dict[str, Any], dict[str, np.ndarray], dict[str, float]]:
    center = np.asarray(manifest["target"]["theta_star_meV"], dtype=np.float64)
    half_widths = np.asarray(
        manifest["parameter_domain"]["half_widths_meV"], dtype=np.float64
    )
    coordinate = np.asarray(
        manifest["finite_difference"][
            "coordinate_directions_in_scaled_parameter_space"
        ],
        dtype=np.float64,
    )
    mixed = np.asarray(
        manifest["finite_difference"][
            "mixed_direction_in_scaled_parameter_space"
        ],
        dtype=np.float64,
    )
    directions_scaled = np.vstack((coordinate, mixed[None, :]))
    directions_mev = directions_scaled * half_widths[None, :]
    steps = np.asarray(
        manifest["finite_difference"]["dimensionless_step_ladder"],
        dtype=np.float64,
    )
    observable, observable_jacobian, observable_offsets, observable_names = (
        complete_observables_and_jacobian(target_result)
    )
    analytic_observable = directions_mev @ observable_jacobian.T
    analytic_features = directions_mev @ target_feature_jacobian.T
    projector_jacobian = np.asarray(
        target_result["registered_low_projector_packed_gradients"],
        dtype=np.float64,
    ).T
    analytic_projectors = directions_mev @ projector_jacobian.T
    finite_observable = np.empty(
        (directions_mev.shape[0], steps.size, observable.size), dtype=np.float64
    )
    finite_features = np.empty(
        (directions_mev.shape[0], steps.size, target_features.size),
        dtype=np.float64,
    )
    observable_max_error = np.empty(
        (directions_mev.shape[0], steps.size, observable_offsets.size - 1),
        dtype=np.float64,
    )
    observable_relative_l2 = np.empty_like(observable_max_error)
    complete_relative_l2 = np.empty(
        (directions_mev.shape[0], steps.size), dtype=np.float64
    )
    feature_relative_l2 = np.empty_like(complete_relative_l2)
    projector_max_error = np.empty_like(complete_relative_l2)
    projector_relative_l2 = np.empty_like(complete_relative_l2)
    feature_max_error = np.empty_like(complete_relative_l2)
    projector_finite_sha256 = np.empty(
        complete_relative_l2.shape, dtype="<U64"
    )
    for direction_index, direction in enumerate(directions_mev):
        for step_index, step in enumerate(steps):
            observed, feature_observed, projector_observed = _five_point(
                center,
                direction,
                float(step),
                definition,
                manifest,
                normalization,
            )
            finite_observable[direction_index, step_index] = observed
            finite_features[direction_index, step_index] = feature_observed
            projector_finite_sha256[direction_index, step_index] = (
                _array_sha256(projector_observed)
            )
            maximum, relative = _error_metrics(
                observed,
                analytic_observable[direction_index],
                observable_offsets,
            )
            observable_max_error[direction_index, step_index] = maximum
            observable_relative_l2[direction_index, step_index] = relative
            projector_difference = (
                projector_observed - analytic_projectors[direction_index]
            )
            projector_max_error[direction_index, step_index] = (
                _maximum_absolute(projector_difference)
            )
            projector_relative_l2[direction_index, step_index] = float(
                np.linalg.norm(projector_difference)
                / max(
                    np.linalg.norm(analytic_projectors[direction_index]),
                    np.finfo(np.float64).tiny,
                )
            )
            complete_relative_l2[direction_index, step_index] = float(
                np.sqrt(
                    np.linalg.norm(
                        observed - analytic_observable[direction_index]
                    )
                    ** 2
                    + np.linalg.norm(projector_difference) ** 2
                )
                / max(
                    np.sqrt(
                        np.linalg.norm(analytic_observable[direction_index]) ** 2
                        + np.linalg.norm(analytic_projectors[direction_index]) ** 2
                    ),
                    np.finfo(np.float64).tiny,
                )
            )
            feature_relative_l2[direction_index, step_index] = float(
                np.linalg.norm(feature_observed - analytic_features[direction_index])
                / max(
                    np.linalg.norm(analytic_features[direction_index]),
                    np.finfo(np.float64).tiny,
                )
            )
            feature_max_error[direction_index, step_index] = _maximum_difference(
                feature_observed, analytic_features[direction_index]
            )
    selectable = np.arange(max(1, steps.size - 2), dtype=np.int64)
    selected = np.asarray(
        [
            int(selectable[np.argmin(complete_relative_l2[row, selectable])])
            for row in range(directions_mev.shape[0])
        ],
        dtype=np.int16,
    )
    selected_finite_projectors = np.empty_like(analytic_projectors)
    for direction_index, direction in enumerate(directions_mev):
        _, _, selected_finite_projectors[direction_index] = _five_point(
            center,
            direction,
            float(steps[selected[direction_index]]),
            definition,
            manifest,
            normalization,
        )
    family_directional_windows = np.empty(
        observable_offsets.size - 1, dtype=np.float64
    )
    family_jacobian_windows = np.empty_like(family_directional_windows)
    for family_index in range(family_directional_windows.size):
        discrepancies = [
            observable_max_error[direction, selected[direction], family_index]
            for direction in range(directions_mev.shape[0])
        ]
        reference_maximum = max(
            _maximum_absolute(
                analytic_observable[direction][
                    int(observable_offsets[family_index]) : int(
                        observable_offsets[family_index + 1]
                    )
                ]
            )
            for direction in range(directions_mev.shape[0])
        )
        family_directional_windows[family_index] = max(
            32.0 * max(discrepancies),
            256.0
            * np.finfo(np.float64).eps
            * max(1.0, reference_maximum),
        )
        coordinate_discrepancies = [
            observable_max_error[parameter_index, selected[parameter_index], family_index]
            / half_widths[parameter_index]
            for parameter_index in range(3)
        ]
        jacobian_reference = observable_jacobian[
            int(observable_offsets[family_index]) : int(
                observable_offsets[family_index + 1]
            )
        ]
        family_jacobian_windows[family_index] = max(
            32.0 * max(coordinate_discrepancies),
            256.0
            * np.finfo(np.float64).eps
            * max(1.0, _maximum_absolute(jacobian_reference)),
        )
    selected_projector_directional_discrepancy = max(
        float(projector_max_error[row, selected[row]])
        for row in range(directions_mev.shape[0])
    )
    selected_projector_jacobian_discrepancy = max(
        float(projector_max_error[row, selected[row]]) / half_widths[row]
        for row in range(3)
    )
    projector_directional_window = max(
        32.0 * selected_projector_directional_discrepancy,
        256.0
        * np.finfo(np.float64).eps
        * max(1.0, _maximum_absolute(analytic_projectors)),
    )
    projector_jacobian_window = max(
        32.0 * selected_projector_jacobian_discrepancy,
        256.0
        * np.finfo(np.float64).eps
        * max(1.0, _maximum_absolute(projector_jacobian)),
    )
    objective_feature_jacobian_discrepancy = max(
        float(feature_max_error[row, selected[row]]) / half_widths[row]
        for row in range(3)
    )
    objective_feature_jacobian_window = max(
        32.0 * objective_feature_jacobian_discrepancy,
        256.0
        * np.finfo(np.float64).eps
        * max(1.0, _maximum_absolute(target_feature_jacobian)),
    )

    initial = np.asarray(manifest["deterministic_initial_points_meV"], dtype=np.float64)
    initial_values = np.empty(initial.shape[0], dtype=np.float64)
    initial_gradients = np.empty_like(initial)
    initial_family_contributions = np.empty((initial.shape[0], 3), dtype=np.float64)
    target_definition = _definition_from_arrays_for_builder(definition)
    for row, point in enumerate(initial):
        result = evaluate_registered_reference(
            point,
            target_definition,
            target_result["x_grid"],
            manifest["target"]["E_scale_star_meV"],
            manifest["target"]["gaussian_fwhm_meV"],
        )
        value, gradient, offsets = objective_value_and_gradient(
            result,
            target_features,
            target_definition,
            normalization,
        )
        features, _, _ = normalized_features_and_jacobian(
            result, target_definition, normalization
        )
        residual = features - target_features
        initial_values[row] = value
        initial_gradients[row] = gradient
        initial_family_contributions[row] = [
            0.5 * float(np.dot(residual[start:stop], residual[start:stop]))
            for start, stop in zip(offsets[:-1], offsets[1:], strict=True)
        ]
    verification_start = initial[0]
    start_result = evaluate_registered_reference(
        verification_start,
        target_definition,
        target_result["x_grid"],
        manifest["target"]["E_scale_star_meV"],
        manifest["target"]["gaussian_fwhm_meV"],
    )
    _, start_gradient, _ = objective_value_and_gradient(
        start_result,
        target_features,
        target_definition,
        normalization,
    )
    start_directions_mev = directions_mev
    start_analytic_scaled_directional = start_directions_mev @ start_gradient
    start_finite_scaled_directional = np.empty(4, dtype=np.float64)
    for direction_index, direction in enumerate(start_directions_mev):
        step = float(steps[selected[direction_index]])
        values: dict[int, float] = {}
        for multiplier in (-2, -1, 1, 2):
            point = verification_start + multiplier * step * direction
            result = evaluate_registered_reference(
                point,
                target_definition,
                target_result["x_grid"],
                manifest["target"]["E_scale_star_meV"],
                manifest["target"]["gaussian_fwhm_meV"],
                compute_derivatives=False,
            )
            features, _, _ = normalized_features_and_jacobian(
                result, target_definition, normalization
            )
            residual = features - target_features
            values[multiplier] = 0.5 * float(np.dot(residual, residual))
        start_finite_scaled_directional[direction_index] = (
            values[-2]
            - 8.0 * values[-1]
            + 8.0 * values[1]
            - values[2]
        ) / (12.0 * step)
    start_gradient_max_error = _maximum_difference(
        start_finite_scaled_directional, start_analytic_scaled_directional
    )
    start_gradient_window = max(
        32.0 * start_gradient_max_error,
        256.0
        * np.finfo(np.float64).eps
        * max(1.0, _maximum_absolute(start_analytic_scaled_directional)),
    )
    arrays = {
        "fd_directions_scaled": directions_scaled,
        "fd_directions_meV": directions_mev,
        "fd_dimensionless_step_ladder": steps,
        "fd_complete_observable_analytic_directional": analytic_observable,
        "fd_complete_observable_five_point_directional": finite_observable,
        "fd_objective_feature_analytic_directional": analytic_features,
        "fd_objective_feature_five_point_directional": finite_features,
        "fd_registered_low_projector_analytic_directional": analytic_projectors,
        "fd_registered_low_projector_selected_five_point_directional": (
            selected_finite_projectors
        ),
        "fd_registered_low_projector_five_point_sha256": (
            projector_finite_sha256
        ),
        "fd_registered_low_projector_max_abs_errors": projector_max_error,
        "fd_registered_low_projector_relative_l2_errors": (
            projector_relative_l2
        ),
        "fd_objective_feature_max_abs_errors": feature_max_error,
        "fd_observable_family_max_abs_errors": observable_max_error,
        "fd_observable_family_relative_l2_errors": observable_relative_l2,
        "fd_complete_relative_l2_errors": complete_relative_l2,
        "fd_objective_feature_relative_l2_errors": feature_relative_l2,
        "fd_selected_step_indices": selected,
        "fd_observable_family_directional_windows": family_directional_windows,
        "fd_observable_family_jacobian_windows": family_jacobian_windows,
        "initial_objective_values": initial_values,
        "initial_objective_gradients": initial_gradients,
        "initial_objective_family_contributions": initial_family_contributions,
        "non_target_gradient_verification_start_meV": verification_start,
        "non_target_objective_analytic_scaled_directional": (
            start_analytic_scaled_directional
        ),
        "non_target_objective_five_point_scaled_directional": (
            start_finite_scaled_directional
        ),
        "non_target_objective_gradient_window": np.asarray(start_gradient_window),
    }
    summary = {
        "schema": "adbc-quspin-18-spectral-inverse-finite-difference-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "candidate_accessed": False,
        "scheme": "five_point_centered",
        "direction_count": int(directions_scaled.shape[0]),
        "coordinate_direction_count": 3,
        "mixed_direction_count": 1,
        "step_count": int(steps.size),
        "selected_step_indices": selected.tolist(),
        "selected_dimensionless_steps": [
            float(steps[index]) for index in selected
        ],
        "observable_family_names": list(observable_names),
        "observable_family_windows": {
            name: float(window)
            for name, window in zip(
                observable_names, family_jacobian_windows, strict=True
            )
        },
        "observable_family_directional_windows": {
            name: float(window)
            for name, window in zip(
                observable_names, family_directional_windows, strict=True
            )
        },
        "projector_receipt_family": {
            "representation": "packed upper-triangle projectors in exact total-Sz blocks",
            "packed_scalar_count": int(projector_jacobian.shape[0]),
            "target_jacobian_shape": list(projector_jacobian.shape),
            "selected_directional_max_abs_discrepancy": (
                selected_projector_directional_discrepancy
            ),
            "directional_window": projector_directional_window,
            "jacobian_window": projector_jacobian_window,
            "all_step_raw_values_recorded_as_sha256": True,
            "selected_step_raw_values_saved": True,
        },
        "selected_complete_relative_l2_errors": [
            float(complete_relative_l2[row, selected[row]])
            for row in range(directions_scaled.shape[0])
        ],
        "selected_objective_feature_relative_l2_errors": [
            float(feature_relative_l2[row, selected[row]])
            for row in range(directions_scaled.shape[0])
        ],
        "non_target_initial_point_index": 0,
        "non_target_objective_gradient_max_abs_error_in_scaled_directions": (
            start_gradient_max_error
        ),
        "non_target_objective_gradient_window": start_gradient_window,
        "target_zero_objective_gradient_used_as_evidence": False,
        "finite_difference_role": "correctness_only_not_performance_baseline",
        "formal_performance_measurement_count": 0,
    }
    window_by_array = {
        "ground_energy_gradient": float(family_jacobian_windows[0]),
        "all_cluster_excitation_energy_gradients": float(family_jacobian_windows[1]),
        "low_cluster_trace_invariant_gradients": float(family_jacobian_windows[2]),
        "all_cluster_raising_weight_gradients": float(family_jacobian_windows[3]),
        "raised_state_norm_gradients": float(family_jacobian_windows[4]),
        "broadened_profile_gradients": float(family_jacobian_windows[5]),
        "complete_observable_jacobian": float(np.max(family_jacobian_windows)),
        "objective_feature_jacobian": float(objective_feature_jacobian_window),
        "initial_objective_gradients": float(start_gradient_window / np.min(half_widths)),
        "registered_low_projector_packed_gradients": float(
            projector_jacobian_window
        ),
    }
    return summary, arrays, window_by_array


def _definition_from_arrays_for_builder(
    definition: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    return {
        "all_cluster_abs_total_sz": np.asarray(
            definition["all_cluster_abs_total_sz"]
        ),
        "all_cluster_sector_rank": np.asarray(
            definition["all_cluster_sector_rank"]
        ),
        "all_cluster_multiplicity": np.asarray(
            definition["all_cluster_multiplicity"]
        ),
        "low_cluster_indices": np.asarray(definition["low_cluster_indices"]),
    }


def _identifiability(
    jacobian: np.ndarray,
    offsets: np.ndarray,
    half_widths: np.ndarray,
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    scaled = np.asarray(jacobian, dtype=np.float64) * half_widths[None, :]
    singular_values = np.linalg.svd(scaled, compute_uv=False)
    rank_threshold = (
        max(scaled.shape)
        * np.finfo(np.float64).eps
        * float(singular_values[0])
    )
    family_singular = []
    family_rank = []
    for start, stop in zip(offsets[:-1], offsets[1:], strict=True):
        values = np.linalg.svd(scaled[int(start) : int(stop)], compute_uv=False)
        family_singular.append(values)
        family_rank.append(int(np.count_nonzero(values > rank_threshold)))
    leave_one_out_singular = []
    leave_one_out_rank = []
    for omitted in range(offsets.size - 1):
        keep = np.ones(scaled.shape[0], dtype=bool)
        keep[int(offsets[omitted]) : int(offsets[omitted + 1])] = False
        values = np.linalg.svd(scaled[keep], compute_uv=False)
        leave_one_out_singular.append(values)
        leave_one_out_rank.append(int(np.count_nonzero(values > rank_threshold)))
    normalized_columns = scaled / np.linalg.norm(scaled, axis=0)[None, :]
    correlation = normalized_columns.T @ normalized_columns
    angles = np.degrees(np.arccos(np.clip(correlation, -1.0, 1.0)))
    arrays = {
        "identifiability_scaled_singular_values": singular_values,
        "identifiability_family_singular_values": np.asarray(family_singular),
        "identifiability_leave_one_out_singular_values": np.asarray(
            leave_one_out_singular
        ),
        "identifiability_scaled_column_correlation": correlation,
        "identifiability_scaled_column_angles_degrees": angles,
        "identifiability_rank_threshold": np.asarray(rank_threshold),
    }
    summary = {
        "scaled_parameter_half_widths_meV": half_widths.tolist(),
        "complete_singular_values": singular_values.tolist(),
        "complete_rank": int(np.count_nonzero(singular_values > rank_threshold)),
        "condition_number": float(singular_values[0] / singular_values[-1]),
        "rank_threshold": float(rank_threshold),
        "individual_family_ranks": family_rank,
        "leave_one_family_out_ranks": leave_one_out_rank,
        "column_angles_degrees": angles.tolist(),
        "locally_identifiable": bool(
            np.count_nonzero(singular_values > rank_threshold) == 3
        ),
        "global_identifiability_claimed": False,
    }
    return summary, arrays


def _comparison_windows(
    arrays: dict[str, np.ndarray],
    forward_discrepancy: dict[str, float],
    derivative_windows: dict[str, float],
) -> dict[str, float]:
    epsilon = np.finfo(np.float64).eps

    def calibrated(discrepancy: float, value: np.ndarray) -> float:
        return max(
            32.0 * float(discrepancy),
            256.0 * epsilon * max(1.0, _maximum_absolute(value)),
        )

    windows = {name: 0.0 for name in arrays}
    ground_energy_window = calibrated(
        forward_discrepancy["ground_energy"], arrays["ground_energy_meV"]
    )
    energy_window = calibrated(
        forward_discrepancy["cluster_excitation"],
        arrays["all_cluster_excitation_energies_meV"],
    )
    weight_window = calibrated(
        forward_discrepancy["cluster_weight"],
        arrays["all_cluster_raising_weights"],
    )
    norm_window = calibrated(
        forward_discrepancy["raised_norm"], arrays["raised_state_norms"]
    )
    profile_window = calibrated(
        forward_discrepancy["profile"], arrays["broadened_profiles"]
    )
    for name in (
        "all_cluster_excitation_energies_meV",
        "all_cluster_external_gap_meV",
        "low_cluster_trace_invariants",
    ):
        windows[name] = energy_window
    windows["ground_energy_meV"] = ground_energy_window
    for name in (
        "all_cluster_raising_weights",
        "registered_low_cluster_weight_sums",
        "complement_cluster_weight_sums",
    ):
        windows[name] = weight_window
    windows["raised_state_norms"] = norm_window
    windows["broadened_profiles"] = profile_window
    windows["complete_observable_values"] = max(
        ground_energy_window,
        energy_window,
        weight_window,
        norm_window,
        profile_window,
    )
    windows.update(derivative_windows)
    windows["weight_sum_rule_residuals"] = max(weight_window, norm_window)
    windows["weight_sum_rule_gradient_residuals"] = max(
        derivative_windows["all_cluster_raising_weight_gradients"],
        derivative_windows["raised_state_norm_gradients"],
    )
    windows["registered_low_cluster_weight_sum_gradients"] = derivative_windows[
        "all_cluster_raising_weight_gradients"
    ]
    windows["complement_cluster_weight_sum_gradients"] = max(
        derivative_windows["all_cluster_raising_weight_gradients"],
        derivative_windows["raised_state_norm_gradients"],
    )
    windows["objective_target_features"] = max(
        energy_window, weight_window, profile_window
    )
    return {name: float(value) for name, value in windows.items()}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-directory", type=Path, default=DEFAULT_OUTPUT_DIRECTORY)
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    invalid_thread_environment = {
        name: os.environ.get(name)
        for name in THREAD_ENVIRONMENT
        if os.environ.get(name) != "1"
    }
    if invalid_thread_environment:
        raise RuntimeError(
            "all numerical-library thread controls must equal 1: "
            f"{invalid_thread_environment}"
        )
    manifest_path = args.manifest.resolve(strict=True)
    output_directory = args.output_directory.resolve()
    artifacts_directory = output_directory / "artifacts"
    output_paths = {
        "archive": artifacts_directory / "l4-p3-numeric-reference.npz",
        "summary": output_directory / "numeric-reference-summary.json",
        "crosscheck": output_directory / "host-independent-crosscheck.json",
        "domain": output_directory / "parameter-domain-audit.json",
        "finite_difference": output_directory / "finite-difference-calibration.json",
        "mutations": output_directory / "negative-mutations.json",
    }
    existing = [str(path) for path in output_paths.values() if path.exists()]
    if existing:
        raise FileExistsError(f"refusing to overwrite existing outputs: {existing}")
    manifest = _load_json(manifest_path)
    _validate_manifest(manifest, manifest_path)
    target_contract = manifest["target"]
    theta = np.asarray(target_contract["theta_star_meV"], dtype=np.float64)
    x = np.linspace(
        target_contract["dimensionless_x_grid"]["minimum"],
        target_contract["dimensionless_x_grid"]["maximum"],
        target_contract["dimensionless_x_grid"]["point_count"],
        dtype=np.float64,
    )
    definition = discover_target_definition(
        theta, target_contract["physical_grid_maximum_meV"]
    )
    low = np.asarray(definition["low_cluster_indices"], dtype=np.int64)
    if low.size != manifest["cluster_registration"][
        "expected_registered_low_cluster_count"
    ]:
        raise RuntimeError("discovered low-energy cluster count differs from manifest")
    if int(np.sum(definition["all_cluster_multiplicity"][low])) != manifest[
        "cluster_registration"
    ]["expected_registered_low_state_count_with_multiplicity"]:
        raise RuntimeError("discovered low-energy state multiplicity differs from manifest")
    target_result = evaluate_registered_reference(
        theta,
        definition,
        x,
        target_contract["E_scale_star_meV"],
        target_contract["gaussian_fwhm_meV"],
    )
    normalization = build_objective_normalization(
        target_result, definition, target_contract["E_scale_star_meV"]
    )
    target_features, target_feature_jacobian, objective_offsets = (
        normalized_features_and_jacobian(target_result, definition, normalization)
    )
    observable, observable_jacobian, observable_offsets, observable_names = (
        complete_observables_and_jacobian(target_result)
    )
    forward_crosscheck, forward_discrepancy = _crosscheck_forward_evidence(
        manifest, target_result
    )
    if not forward_crosscheck["passed"]:
        raise RuntimeError("new block reference did not match frozen forward evidence")
    domain_summary, domain_arrays = _domain_audit(manifest, definition)
    if not domain_summary["all_points_passed"]:
        raise RuntimeError("registered parameter-domain calibration failed")
    finite_summary, finite_arrays, derivative_windows = (
        _finite_difference_calibration(
            manifest,
            definition,
            normalization,
            target_result,
            target_features,
            target_feature_jacobian,
        )
    )
    identifiability_summary, identifiability_arrays = _identifiability(
        target_feature_jacobian,
        objective_offsets,
        np.asarray(manifest["parameter_domain"]["half_widths_meV"]),
    )
    if not identifiability_summary["locally_identifiable"]:
        raise RuntimeError("registered three-parameter objective is not locally identifiable")

    cluster_abs_sz = np.asarray(
        definition["all_cluster_abs_total_sz"], dtype=np.int16
    )
    cluster_multiplicity = np.asarray(
        definition["all_cluster_multiplicity"], dtype=np.int8
    )
    labels = np.column_stack((-cluster_abs_sz, cluster_abs_sz)).astype(np.int16)
    labels[cluster_abs_sz == 0] = 0
    operators = sector_operators()
    operator_hashes = np.asarray(
        [
            [_array_sha256(matrix) for matrix in operator.parameter_matrices]
            for operator in operators
        ]
    )
    nonnegative_block_square_count = int(
        sum(operator.full_indices.size**2 for operator in operators)
    )
    full_block_square_count = int(
        operators[0].full_indices.size**2
        + 2 * sum(operator.full_indices.size**2 for operator in operators[1:])
    )
    arrays: dict[str, np.ndarray] = {
        "problem_id": np.asarray("ADBC-QUSPIN-18"),
        "workflow_id": np.asarray("QUSPIN-WF-15-SPECTRAL-INVERSE"),
        "candidate_accessed": np.asarray(False),
        "candidate_call_count": np.asarray(0, dtype=np.int32),
        "formal_performance_measurement_count": np.asarray(0, dtype=np.int32),
        "formal_scaling_registration_count": np.asarray(0, dtype=np.int32),
        "manifest_sha256": np.asarray(_sha256(manifest_path)),
        "specification_sha256": np.asarray(_sha256(SPECIFICATION)),
        "reference_module_sha256": np.asarray(_sha256(REFERENCE_MODULE)),
        "checker_sha256": np.asarray(_sha256(CHECKER)),
        "parameter_names": np.asarray(PARAMETER_NAMES),
        "theta_star_meV": theta,
        "parameter_bounds_meV": np.asarray(
            manifest["parameter_domain"]["bounds_meV"], dtype=np.float64
        ),
        "parameter_half_widths_meV": np.asarray(
            manifest["parameter_domain"]["half_widths_meV"], dtype=np.float64
        ),
        "initial_points_meV": np.asarray(
            manifest["deterministic_initial_points_meV"], dtype=np.float64
        ),
        "all_cluster_abs_total_sz": cluster_abs_sz,
        "all_cluster_sector_rank": np.asarray(
            definition["all_cluster_sector_rank"], dtype=np.int32
        ),
        "all_cluster_multiplicity": cluster_multiplicity,
        "all_cluster_total_sz_label_count": cluster_multiplicity,
        "all_cluster_total_sz_labels": labels,
        "low_cluster_indices": low.astype(np.int32),
        "cluster_tolerance_meV": np.asarray(definition["cluster_tolerance_meV"]),
        "profile_source_cluster_count": np.asarray(2220, dtype=np.int32),
        "profile_uses_complement_weights": np.asarray(True),
        "objective_target_features": target_features,
        "objective_feature_jacobian": target_feature_jacobian,
        "objective_feature_offsets": objective_offsets,
        "complete_observable_values": observable,
        "complete_observable_jacobian": observable_jacobian,
        "complete_observable_offsets": observable_offsets,
        "complete_observable_family_names": np.asarray(observable_names),
        "sector_total_Sz": np.asarray(
            [operator.total_sz for operator in operators], dtype=np.int16
        ),
        "sector_dimensions": np.asarray(
            [operator.full_indices.size for operator in operators], dtype=np.int32
        ),
        "sector_parameter_matrix_sha256": operator_hashes,
        "nonnegative_sector_matrix_scalar_count": np.asarray(
            nonnegative_block_square_count, dtype=np.int64
        ),
        "full_29_sector_matrix_scalar_count": np.asarray(
            full_block_square_count, dtype=np.int64
        ),
    }
    arrays.update(_result_view(target_result))
    arrays.update({name: np.asarray(value) for name, value in normalization.items()})
    arrays.update(domain_arrays)
    arrays.update(finite_arrays)
    arrays.update(identifiability_arrays)
    windows = _comparison_windows(arrays, forward_discrepancy, derivative_windows)
    internal = validate_internal_science(arrays, manifest)
    if not internal["passed"]:
        raise RuntimeError(f"constructed reference failed internal checks: {internal}")
    projector_check = internal["checks"][
        "registered_low_projector_receipt_and_response"
    ]
    projector_value_discrepancy = max(
        float(projector_check["value_max_abs_error"]),
        float(projector_check["ground_projector_receipt_max_abs_error"]),
    )
    projector_value_window = max(
        32.0 * projector_value_discrepancy,
        256.0
        * np.finfo(np.float64).eps
        * max(
            1.0,
            _maximum_absolute(
                arrays["registered_low_projector_packed_values"]
            ),
        ),
    )
    windows["registered_low_projector_packed_values"] = float(
        projector_value_window
    )
    windows["ground_projector_Sz0"] = float(projector_value_window)
    windows["ground_projector_gradient_Sz0"] = float(
        derivative_windows["registered_low_projector_packed_gradients"]
    )
    mutations = run_negative_mutations(arrays, manifest, windows)
    if not mutations["passed"]:
        raise RuntimeError(f"a registered negative mutation was not rejected: {mutations}")

    output_paths["archive"].parent.mkdir(parents=True, exist_ok=True)
    _write_deterministic_npz(output_paths["archive"], arrays)
    archive_hash = _sha256(output_paths["archive"])
    forward_crosscheck["target_manifest"] = {
        "path": str(manifest_path.relative_to(ROOT)),
        "sha256": _sha256(manifest_path),
    }
    _write_json_atomic(output_paths["crosscheck"], forward_crosscheck)
    _write_json_atomic(output_paths["domain"], domain_summary)
    _write_json_atomic(output_paths["finite_difference"], finite_summary)
    mutation_receipt = {
        "schema": "adbc-quspin-18-spectral-inverse-negative-mutations-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "reference_archive_sha256": archive_hash,
        **mutations,
        "formal_performance_measurement_count": 0,
    }
    _write_json_atomic(output_paths["mutations"], mutation_receipt)
    summary = {
        "schema": "adbc-quspin-18-spectral-inverse-numeric-reference-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "workflow_id": "QUSPIN-WF-15-SPECTRAL-INVERSE",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "host_or_QuSpin_executed_by_this_step": False,
        "performance_timing_performed": False,
        "formal_performance_measurement_count": 0,
        "formal_scaling_registration_count": 0,
        "registered_execution_scale": "L4_P3",
        "excluded_execution": manifest["excluded_execution"],
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "thread_environment_observed": {
                name: os.environ[name] for name in THREAD_ENVIRONMENT
            },
        },
        "bindings": {
            "manifest": {
                "path": str(manifest_path.relative_to(ROOT)),
                "sha256": _sha256(manifest_path),
            },
            "specification": {
                "path": str(SPECIFICATION.relative_to(ROOT)),
                "sha256": _sha256(SPECIFICATION),
            },
            "reference_module": {
                "path": str(REFERENCE_MODULE.relative_to(ROOT)),
                "sha256": _sha256(REFERENCE_MODULE),
            },
            "builder": {
                "path": str(Path(__file__).resolve().relative_to(ROOT)),
                "sha256": _sha256(Path(__file__).resolve()),
            },
            "checker": {
                "path": str(CHECKER.relative_to(ROOT)),
                "sha256": _sha256(CHECKER),
            },
            "finite_difference_calibration": {
                "path": _public_output_path(output_paths["finite_difference"]),
                "sha256": _sha256(output_paths["finite_difference"]),
            },
            "archive": {
                "path": _public_output_path(output_paths["archive"]),
                "sha256": archive_hash,
            },
        },
        "scientific_counts": {
            "Hilbert_dimension": 4096,
            "total_Sz_sector_count": 29,
            "maximum_sector_dimension": int(
                max(operator.full_indices.size for operator in operators)
            ),
            "all_cluster_count": int(cluster_abs_sz.size),
            "registered_low_cluster_count": int(low.size),
            "registered_low_state_count_with_multiplicity": int(
                np.sum(cluster_multiplicity[low])
            ),
            "raising_order_count": 4,
            "profile_point_count_per_curve": int(x.size),
            "objective_feature_count": int(target_features.size),
            "complete_observable_count": int(observable.size),
            "registered_low_projector_packed_scalar_count": int(
                target_result["registered_low_projector_packed_values"].size
            ),
            "complete_scientific_value_count_including_projectors": int(
                observable.size
                + target_result["registered_low_projector_packed_values"].size
            ),
            "analytic_parameter_derivative_count": 3,
        },
        "target_science": {
            "theta_star_meV": theta.tolist(),
            "E_scale_star_meV": target_contract["E_scale_star_meV"],
            "gaussian_fwhm_meV": target_contract["gaussian_fwhm_meV"],
            "gaussian_convention": target_contract["gaussian_convention"],
            "target_ground_energy_meV": float(target_result["ground_energy_meV"]),
            "target_ground_gap_meV": float(
                target_result["ground_external_gap_meV"]
            ),
            "target_registered_minimum_external_gap_meV": float(
                np.min(target_result["all_cluster_external_gap_meV"][low])
            ),
            "full_spectrum_weight_sum_rule_max_abs_residual": _maximum_absolute(
                target_result["weight_sum_rule_residuals"]
            ),
            "full_spectrum_weight_sum_rule_gradient_max_abs_residual": (
                _maximum_absolute(target_result["weight_sum_rule_gradient_residuals"])
            ),
            "profile_source_cluster_count": 2220,
            "low_energy_weight_sum_is_full_norm": False,
            "registered_low_projector_receipt_representation": str(
                target_result["registered_low_projector_representation"].item()
            ),
            "complete_Hamiltonian_and_4096_absolute_eigenvalue_receipts": (
                "content-bound existing QuSpin 1.0.1 and independent Kronecker archives"
            ),
        },
        "forward_crosscheck_passed": forward_crosscheck["passed"],
        "parameter_domain_audit": domain_summary,
        "identifiability": identifiability_summary,
        "finite_difference": finite_summary,
        "negative_mutation_count": mutations["mutation_count"],
        "negative_mutations_passed": mutations["passed"],
        "internal_science_checks": internal,
        "candidate_independent_comparison_windows": windows,
        "array_inventory": array_inventory(arrays),
        "readiness": {
            "numeric_reference_constructed": True,
            "independent_numeric_review": "pending",
            "performance_release_ready": False,
        },
        "nonclaims": [
            "This construction did not read or run any Candidate.",
            "This construction did not perform a formal performance measurement.",
            "The 125-point parameter-box audit is numerical evidence, not a continuous-box proof.",
            "L2/P3, L4/P6, L4/P12, and L6/P3 were not executed or registered.",
            "The construction-derived comparison windows require independent numeric review before release.",
            "Local rank three does not prove global uniqueness of the inverse solution."
        ]
    }
    _write_json_atomic(output_paths["summary"], summary)
    print(_json_text(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
