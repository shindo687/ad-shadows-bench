#!/usr/bin/env python3
"""Check the Candidate-independent Q07 spatial matrix-function reference.

The default run performs the bounded all-coordinate construction check.  The
``--formal-full-scales`` mode additionally evaluates the registered L=100,
P=16 and P=100 complete curve Jacobians and their fixed mixed directions.  No
elapsed time is recorded: this is correctness construction, not performance
measurement.  A formal caller must hold the shared QuSpin workflow resource
lock and perform the separately documented resource observations.
"""

from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
from typing import Any, Callable


THREAD_VARIABLES = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "BLIS_NUM_THREADS",
)
for _name in THREAD_VARIABLES:
    os.environ[_name] = "1"

import numpy as np  # noqa: E402
import scipy  # noqa: E402


REPOSITORY = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPOSITORY / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from ad_shadows_bench.quspin_performance_q07_spatial import (  # noqa: E402
    Q07SpatialDefinitionError,
    periodic_bond_control_basis,
    q07_spatial_target_coefficients,
    spatial_curve_and_jacobian,
    spatial_curve_value,
    spatial_strong_loss_and_gradient,
)
from ad_shadows_bench.quspin_workflow_07_independent import (  # noqa: E402
    run_reference,
)


CONTRACT = REPOSITORY / "benchmark/adbc-quspin-07-spatial-v1.json"
CONTRACT_SHA256 = (
    "6994e640bc8feca83c62e6040a55c98b9a4b0a257b98d6191990720cfaf626f2"
)
SOURCE_INPUT = REPOSITORY / "evidence/inputs/adbc-quspin-07/input.json"
SOURCE_INPUT_SHA256 = (
    "44175679466486043ae5e87fffbba7e5cb6283807d82c46bcf62a4bc5ea69716"
)
EXTERNAL_REVIEW = (
    REPOSITORY / "evidence/probes/adbc-quspin-07/external-review-20260827.json"
)
EXTERNAL_REVIEW_SHA256 = (
    "0ea960d107da3bfb98e81dca61a0d4475e50650980e97a0b7752bceae3ee444c"
)
REFERENCE_SOURCE = (
    SOURCE_ROOT / "ad_shadows_bench/quspin_performance_q07_spatial.py"
)
HOST_REFERENCE_SOURCE = (
    SOURCE_ROOT / "ad_shadows_bench/quspin_workflow_07_independent.py"
)
FINITE_DIFFERENCE_STEPS = (2.0e-4, 1.0e-4, 5.0e-5, 2.5e-5, 1.25e-5)
SHARED_LOCK_BASENAME = "codex-quspin-workflows-resource.lock"
RESOURCE_OBSERVATION_INTERVAL_SECONDS = 16.0


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _portable(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    except ValueError as error:
        raise Q07SpatialDefinitionError(
            "Q07 spatial authority must be inside the repository"
        ) from error


def _memory_snapshot() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        name, raw = line.split(":", 1)
        if name in {"MemAvailable", "SwapFree", "SwapTotal"}:
            values[name] = int(raw.strip().split()[0]) * 1024
    if set(values) != {"MemAvailable", "SwapFree", "SwapTotal"}:
        raise Q07SpatialDefinitionError("required /proc/meminfo fields are absent")
    vmstat = {}
    for line in Path("/proc/vmstat").read_text(encoding="utf-8").splitlines():
        name, raw = line.split()
        if name in {"pswpin", "pswpout"}:
            vmstat[name] = int(raw)
    if set(vmstat) != {"pswpin", "pswpout"}:
        raise Q07SpatialDefinitionError("required /proc/vmstat fields are absent")
    return {
        "memory_available_bytes": values["MemAvailable"],
        "swap_free_bytes": values["SwapFree"],
        "swap_total_bytes": values["SwapTotal"],
        "swap_pages_read_total": vmstat["pswpin"],
        "swap_pages_written_total": vmstat["pswpout"],
    }


def _large_unrelated_processes() -> list[dict[str, Any]]:
    threshold = 4 * 1024**3
    own_pid = os.getpid()
    rows = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == own_pid:
            continue
        try:
            status = (entry / "status").read_text(encoding="utf-8")
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        fields = {}
        for line in status.splitlines():
            if line.startswith(("Name:", "VmRSS:")):
                name, value = line.split(":", 1)
                fields[name] = value.strip()
        if "VmRSS" not in fields:
            continue
        rss = int(fields["VmRSS"].split()[0]) * 1024
        if rss >= threshold:
            rows.append(
                {
                    "pid": int(entry.name),
                    "program_name": fields.get("Name", "unknown"),
                    "resident_bytes": rss,
                }
            )
    return sorted(rows, key=lambda row: row["pid"])


def _resource_observation() -> dict[str, Any]:
    load_1, load_5, load_15 = os.getloadavg()
    logical_cpu_count = os.cpu_count() or 1
    return {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "logical_cpu_count": logical_cpu_count,
        "load_average_1m": load_1,
        "load_average_5m": load_5,
        "load_average_15m": load_15,
        **_memory_snapshot(),
        "unrelated_processes_at_or_above_4_GiB": _large_unrelated_processes(),
    }


def _resource_observation_is_clear(value: dict[str, Any]) -> bool:
    sustained_load_limit = min(1.0, 0.5 * value["logical_cpu_count"])
    return bool(
        value["load_average_1m"] < sustained_load_limit
        and not value["unrelated_processes_at_or_above_4_GiB"]
    )


@contextmanager
def formal_resource_window():
    """Hold the shared lock and verify two quiet observations 16 seconds apart."""

    lock_path = Path(tempfile.gettempdir()) / SHARED_LOCK_BASENAME
    with lock_path.open("a+b") as stream:
        try:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise Q07SpatialDefinitionError(
                "shared QuSpin workflow resource lock is already held"
            ) from error
        first_monotonic = time.monotonic()
        first = _resource_observation()
        time.sleep(RESOURCE_OBSERVATION_INTERVAL_SECONDS)
        second_monotonic = time.monotonic()
        second = _resource_observation()
        interval = second_monotonic - first_monotonic
        clear = (
            interval >= 15.0
            and _resource_observation_is_clear(first)
            and _resource_observation_is_clear(second)
            and second["swap_pages_written_total"]
            == first["swap_pages_written_total"]
        )
        if not clear:
            raise Q07SpatialDefinitionError(
                "formal Q07 spatial resource window is not clear"
            )
        try:
            yield {
                "shared_lock": SHARED_LOCK_BASENAME,
                "observation_interval_seconds": interval,
                "observations": [first, second],
                "unrelated_process_threshold_bytes": 4 * 1024**3,
                "load_policy": "both 1-minute load averages below one sustained logical CPU and below half the logical CPUs",
                "swap_writes_observed_between_checks": False,
                "clear": True,
            }
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _load_contract() -> tuple[dict[str, Any], dict[str, Any]]:
    raw = CONTRACT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTRACT_SHA256:
        raise Q07SpatialDefinitionError("Q07 spatial contract SHA-256 mismatch")
    try:
        contract = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Q07SpatialDefinitionError(
            "Q07 spatial contract is not valid UTF-8 JSON"
        ) from error
    exact = {
        "schema_version": "adbc-quspin-07-spatial-contract-v1",
        "problem_id": "ADBC-QUSPIN-07",
        "workflow_id": "QUSPIN-WF-04",
        "candidate_accessed": False,
        "performance_measured": False,
    }
    if not isinstance(contract, dict):
        raise Q07SpatialDefinitionError("Q07 spatial contract must be an object")
    for name, expected in exact.items():
        if contract.get(name) != expected or type(contract.get(name)) is not type(
            expected
        ):
            raise Q07SpatialDefinitionError(
                f"Q07 spatial contract field differs: {name}"
            )
    if contract["verification"]["five_point_steps"] != list(
        FINITE_DIFFERENCE_STEPS
    ):
        raise Q07SpatialDefinitionError("Q07 spatial finite-difference steps differ")
    return contract, {
        "path": _portable(CONTRACT),
        "sha256": CONTRACT_SHA256,
        "exact_bytes_verified": True,
    }


def _verify_authorities(contract: dict[str, Any]) -> dict[str, Any]:
    bindings = (
        (
            SOURCE_INPUT,
            contract["source_input"]["path"],
            SOURCE_INPUT_SHA256,
        ),
        (
            EXTERNAL_REVIEW,
            contract["host_reference"]["path"],
            EXTERNAL_REVIEW_SHA256,
        ),
    )
    rows = []
    for path, expected_path, expected_hash in bindings:
        if _portable(path) != expected_path or _sha256(path) != expected_hash:
            raise Q07SpatialDefinitionError(
                "Q07 spatial authority path or SHA-256 mismatch"
            )
        rows.append({"path": expected_path, "sha256": expected_hash})
    return {"all_exact": True, "files": rows}


def _source_isolation() -> dict[str, Any]:
    rows = {}
    violations = []
    for role, path in (
        ("spatial_reference", REFERENCE_SOURCE),
        ("host_independent_reference", HOST_REFERENCE_SOURCE),
    ):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module)
        current = sorted(
            name
            for name in imports
            if name == "quspin"
            or name.startswith("quspin.")
            or name == "jax"
            or name.startswith("jax.")
            or "candidate" in name.lower()
        )
        violations.extend(f"{role}:{name}" for name in current)
        rows[role] = {
            "path": _portable(path),
            "sha256": _sha256(path),
            "forbidden_imports": current,
        }
    return {"files": rows, "violations": violations, "passed": not violations}


def _five_point_coordinates(
    objective: Callable[[np.ndarray], float],
    point: np.ndarray,
    step: float,
) -> np.ndarray:
    estimate = np.empty_like(point)
    for coordinate in range(point.size):
        displacement = np.zeros_like(point)
        displacement[coordinate] = step
        estimate[coordinate] = (
            -objective(point + 2.0 * displacement)
            + 8.0 * objective(point + displacement)
            - 8.0 * objective(point - displacement)
            + objective(point - 2.0 * displacement)
        ) / (12.0 * step)
    return estimate


def _five_point_direction(
    objective: Callable[[np.ndarray], float],
    point: np.ndarray,
    direction: np.ndarray,
    step: float,
) -> float:
    return float(
        (
            -objective(point + 2.0 * step * direction)
            + 8.0 * objective(point + step * direction)
            - 8.0 * objective(point - step * direction)
            + objective(point - 2.0 * step * direction)
        )
        / (12.0 * step)
    )


def _fixed_direction(count: int) -> np.ndarray:
    index = np.arange(1, count + 1, dtype=np.float64)
    direction = ((-1.0) ** index) * (1.0 + np.mod(index * 7.0, 13.0))
    return direction / np.linalg.norm(direction)


def _loss_problem(
    length: int,
    count: int,
    times: np.ndarray,
    *,
    beta: float,
) -> tuple[np.ndarray, np.ndarray, Callable[[np.ndarray], float], Any]:
    point = np.zeros(count, dtype=np.float64)
    target_coefficients = q07_spatial_target_coefficients(count)
    target = spatial_curve_value(
        length,
        times,
        target_coefficients,
        inverse_temperature=beta,
    ).real

    def objective(coefficients: np.ndarray) -> float:
        curve = spatial_curve_value(
            length,
            times,
            coefficients,
            inverse_temperature=beta,
        ).real
        residual = curve - target
        return 0.5 * float(np.mean(residual**2))

    analytic = spatial_strong_loss_and_gradient(
        length,
        times,
        point,
        target,
        inverse_temperature=beta,
    )
    return point, target, objective, analytic


def _bounded_check(contract: dict[str, Any]) -> dict[str, Any]:
    definition = contract["verification"]["bounded_all_coordinate_case"]
    length = int(definition["site_count"])
    count = int(definition["control_count"])
    times = np.linspace(
        0.0,
        float(definition["time_stop"]),
        int(definition["time_point_count"]),
        dtype=np.float64,
    )
    point, _target, objective, analytic = _loss_problem(
        length, count, times, beta=8.0
    )
    estimates = np.asarray(
        [
            _five_point_coordinates(objective, point, step)
            for step in FINITE_DIFFERENCE_STEPS
        ]
    )
    errors = np.max(
        np.abs(estimates - analytic.gradient[None, :]), axis=1
    )
    direction = _fixed_direction(count)
    directional = np.asarray(
        [
            _five_point_direction(objective, point, direction, step)
            for step in FINITE_DIFFERENCE_STEPS
        ]
    )
    analytic_direction = float(np.dot(analytic.gradient, direction))
    direction_errors = np.abs(directional - analytic_direction)
    best = int(np.argmin(errors))
    best_direction = int(np.argmin(direction_errors))
    threshold = float(
        contract["verification"]["bounded_gradient_absolute_tolerance"]
    )
    sign_mutant_error = float(
        np.max(np.abs(estimates[best] + analytic.gradient))
    )
    dropped = np.array(analytic.gradient, copy=True)
    dropped[int(np.argmax(np.abs(dropped)))] = 0.0
    dropped_error = float(np.max(np.abs(estimates[best] - dropped)))
    checks = {
        "all_coordinate_gradient_within_limit": bool(errors[best] <= threshold),
        "fixed_mixed_direction_within_limit": bool(
            direction_errors[best_direction] <= threshold
        ),
        "five_step_coordinate_scan_has_finite_values": bool(
            np.all(np.isfinite(estimates))
        ),
        "sign_reversed_gradient_is_rejected": bool(
            sign_mutant_error > 100.0 * max(errors[best], np.finfo(float).eps)
        ),
        "dropped_coordinate_is_rejected": bool(
            dropped_error > 100.0 * max(errors[best], np.finfo(float).eps)
        ),
    }
    return {
        "scale": {"site_count": length, "control_count": count, "time_count": int(times.size)},
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "gradient": analytic.gradient.tolist(),
        "finite_difference_steps": list(FINITE_DIFFERENCE_STEPS),
        "coordinate_max_abs_errors": errors.tolist(),
        "mixed_direction_abs_errors": direction_errors.tolist(),
        "best_coordinate_error": float(errors[best]),
        "best_mixed_direction_error": float(direction_errors[best_direction]),
        "construction_forward_evaluation_count": 4 * count * len(FINITE_DIFFERENCE_STEPS) + 4 * len(FINITE_DIFFERENCE_STEPS) + 2,
        "fault_injection": {
            "sign_mutant_max_abs_error": sign_mutant_error,
            "dropped_coordinate_max_abs_error": dropped_error,
        },
        "diagnostics": analytic.diagnostics,
    }


def _host_forward_binding(contract: dict[str, Any]) -> dict[str, Any]:
    config = json.loads(SOURCE_INPUT.read_bytes())
    reference = run_reference(config)
    times = np.asarray(reference["times"], dtype=np.float64)
    observed = spatial_curve_value(100, times, np.zeros(100))
    difference = np.asarray(
        observed - reference["finite_temperature_correlator_complex"]
    )
    maximum = float(np.max(np.abs(difference)))
    threshold = float(contract["verification"]["value_absolute_tolerance"])
    return {
        "site_count": 100,
        "time_count": 901,
        "control_count": 100,
        "zero_spatial_controls_recover_frozen_forward": bool(maximum <= threshold),
        "complex_curve_max_abs_difference": maximum,
        "threshold": threshold,
    }


def _full_scale_check(
    contract: dict[str, Any],
    count: int,
) -> dict[str, Any]:
    forward = contract["frozen_forward_model"]
    times = np.linspace(
        float(forward["time_start"]),
        float(forward["time_stop"]),
        int(forward["time_point_count"]),
        dtype=np.float64,
    )
    point, _target, objective, analytic = _loss_problem(
        100, count, times, beta=float(forward["inverse_temperature"])
    )
    direction = _fixed_direction(count)
    estimates = np.asarray(
        [
            _five_point_direction(objective, point, direction, step)
            for step in FINITE_DIFFERENCE_STEPS
        ]
    )
    observed = float(np.dot(analytic.gradient, direction))
    errors = np.abs(estimates - observed)
    threshold = float(
        contract["verification"][
            "full_scale_mixed_direction_absolute_tolerance"
        ]
    )
    best = int(np.argmin(errors))
    return {
        "scale": {
            "site_count": 100,
            "time_count": 901,
            "control_count": count,
            "parameterization": analytic.parameterization,
        },
        "checks": {
            "complete_gradient_finite": bool(np.all(np.isfinite(analytic.gradient))),
            "fixed_mixed_direction_within_limit": bool(errors[best] <= threshold),
            "Hamiltonian_and_eigensystem_diagnostics_within_limit": bool(
                max(analytic.diagnostics.values()) <= 5.0e-12
            ),
        },
        "objective": analytic.objective,
        "gradient_coordinate_count": int(analytic.gradient.size),
        "gradient_maximum_absolute_value": float(np.max(np.abs(analytic.gradient))),
        "mixed_direction_estimates": estimates.tolist(),
        "mixed_direction_errors": errors.tolist(),
        "best_mixed_direction_error": float(errors[best]),
        "threshold": threshold,
        "operation_counts": analytic.operation_counts,
        "diagnostics": analytic.diagnostics,
        "finite_difference_forward_evaluation_count": 4 * len(FINITE_DIFFERENCE_STEPS),
    }


def build_receipt(
    *,
    formal_full_scales: bool = False,
    resource_window: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if formal_full_scales and resource_window is None:
        raise Q07SpatialDefinitionError(
            "formal full-scale evaluation requires a verified resource window"
        )
    contract, contract_identity = _load_contract()
    authorities = _verify_authorities(contract)
    source_isolation = _source_isolation()
    if not source_isolation["passed"]:
        raise Q07SpatialDefinitionError("Q07 spatial source isolation failed")
    bounded = _bounded_check(contract)
    host_binding = _host_forward_binding(contract)
    if not bounded["all_checks_passed"] or not host_binding[
        "zero_spatial_controls_recover_frozen_forward"
    ]:
        raise RuntimeError("Q07 spatial construction correctness gate failed")
    full_scales = []
    if formal_full_scales:
        full_scales = [_full_scale_check(contract, count) for count in (16, 100)]
        if not all(all(row["checks"].values()) for row in full_scales):
            raise RuntimeError("Q07 spatial full-scale correctness gate failed")
    return {
        "schema_version": "adbc-quspin-07-spatial-result-v1",
        "problem_id": "ADBC-QUSPIN-07",
        "workflow_id": "QUSPIN-WF-04",
        "contract": contract_identity,
        "bound_authorities": authorities,
        "source_isolation": source_isolation,
        "candidate_accessed": False,
        "candidate_observations_used": False,
        "performance_measured": False,
        "construction_timing_is_performance_evidence": False,
        "formal_full_scales_requested": formal_full_scales,
        "formal_resource_window": resource_window,
        "thread_environment": {name: os.environ[name] for name in THREAD_VARIABLES},
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "host_forward_binding": host_binding,
        "bounded_all_coordinate_check": bounded,
        "full_scale_checks": full_scales,
        "full_scale_complete": bool(formal_full_scales and len(full_scales) == 2),
        "nonclaims": contract["nonclaims"],
        "remaining_release_work": [
            "independent_review_of_the_formal_full_scale_receipt",
            "freeze_final_target_weights_optimizer_and_parameter_recovery_windows",
            "freeze_release_scope_and_final_interface_mapping",
            "calibrate_standard_resources_before_paired_performance_measurement",
        ],
    }


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--formal-full-scales", action="store_true")
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args(argv)
    if arguments.formal_full_scales:
        with formal_resource_window() as resource_window:
            receipt = build_receipt(
                formal_full_scales=True,
                resource_window=resource_window,
            )
    else:
        receipt = build_receipt(formal_full_scales=False)
    payload = _canonical_json(receipt)
    if arguments.output is None:
        sys.stdout.write(payload)
    else:
        path = arguments.output
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
        except FileExistsError as error:
            raise Q07SpatialDefinitionError(
                "output receipt already exists and will not be overwritten"
            ) from error
        sys.stdout.write(
            _canonical_json(
                {
                    "outcome": "pass",
                    "receipt": path.name,
                    "full_scale_complete": receipt["full_scale_complete"],
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
