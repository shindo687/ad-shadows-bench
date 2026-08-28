#!/usr/bin/env python3
"""Independent public-operation unit evaluator for one frozen QuSpin AD build.

The mathematical references and scientific cases are Candidate-independent;
the 15-operation public-surface denominator is explicitly QuSpin AD 0.1.2
specific.  This executable supplies the Candidate-specific identity and
adapter, computes reference values through
NumPy, SciPy, analytic identities, and exact QuSpin 1.0.1, and writes a new
append-only receipt.  It intentionally records no performance duration.

The module's contract-validation and result-aggregation functions import only
the Python standard library.  JAX, SciPy, QuSpin, and the Candidate are loaded
only by :func:`run_candidate_evaluation`.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.metadata
from importlib import import_module
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Iterable, Mapping, Sequence


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from adapters.quspin_public_unit import (  # noqa: E402
    ContractError,
    QuSpinPublicUnitAdapter,
    aggregate_interface_outcomes,
    build_adapter,
    expected_formal_checks_by_case,
    required_evidence_by_case,
    required_structural_protocol_ids,
    validate_contract,
    validate_contract_against_schema,
)


DEFAULT_CONTRACT = REPO_ROOT / "benchmark" / "quspin-ad-public-surface-v1.json"
DEFAULT_SCHEMA = REPO_ROOT / "benchmark" / "quspin-ad-public-surface-v1.schema.json"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class EvaluationError(RuntimeError):
    """Raised when an evaluation cannot be performed under its frozen inputs."""


def _read_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json_sha256(value: Any) -> str:
    """Hash one JSON value using the independent review's canonical form."""

    try:
        encoded = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise EvaluationError("review decision payload is not canonical JSON") from exc
    return hashlib.sha256(encoded).hexdigest()


def _git(repo: str | Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(Path(repo).resolve()), *arguments],
        check=True,
        text=True,
        capture_output=True,
    )
    return completed.stdout.strip()


def apply_fault_injection(
    case_results: Sequence[Mapping[str, Any]], case_id: str, check_id: str
) -> list[dict[str, Any]]:
    """Return a copy with one named check forced to fail for evaluator tests."""

    injected = deepcopy(list(case_results))
    matched = False
    for result in injected:
        if result.get("case_id") != case_id:
            continue
        for check in result.get("checks", ()):
            if check.get("check_id") == check_id:
                check["outcome"] = "fail"
                check["detail"] = "deliberate evaluator fault injection"
                result["outcome"] = "fail"
                matched = True
                break
    if not matched:
        raise ContractError(f"fault-injection target not found: {case_id}:{check_id}")
    return injected


def _derive_execution_claims(
    contract: Mapping[str, Any], case_results: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Derive protocol-completeness claims from recorded checks, never constants."""

    # Apply the neutral recomputation first.  This prevents callers of this
    # summary helper from bypassing member-ID/count and coordinate-partition
    # validation by skipping the main aggregation call.
    aggregate_interface_outcomes(contract, case_results)
    formal_checks = expected_formal_checks_by_case(contract)
    required = required_evidence_by_case(contract)
    checks = {
        result["case_id"]: {
            check["check_id"]: check for check in result.get("checks", ())
        }
        for result in case_results
    }
    ledger_complete = all(
        required_ids <= set(checks.get(case_id, {}))
        for case_id, required_ids in required.items()
    )
    all_checks = {
        check_id: check
        for by_id in checks.values()
        for check_id, check in by_id.items()
    }
    required_ids = required_structural_protocol_ids(contract)

    def structural_claim(suffix: str) -> tuple[int, int, bool]:
        expected_ids = {
            check_id for check_id in required_ids if check_id.endswith(suffix)
        }
        observed = [
            all_checks[check_id]
            for check_id in expected_ids
            if check_id in all_checks
            and all_checks[check_id].get("structural_coverage") is True
        ]
        complete = bool(expected_ids) and len(observed) == len(expected_ids) and all(
            check.get("structural_complete") is True for check in observed
        )
        return len(observed), len(expected_ids), complete

    partition_count, expected_partition_count, partitions_complete = structural_claim(
        ".protocol.active-coordinate-partition"
    )
    coordinate_count, expected_coordinate_count, coordinates_complete = structural_claim(
        ".protocol.all-coordinates-five-steps"
    )
    mixed_count, expected_mixed_count, mixed_complete = structural_claim(
        ".protocol.mixed-jvp-five-steps"
    )
    value_count, expected_value_count, value_complete = structural_claim(
        ".protocol.value"
    )
    vjp_count, expected_vjp_count, vjp_complete = structural_claim(
        ".protocol.vjp-all-coordinates-five-steps"
    )
    gradient_count, expected_gradient_count, gradient_complete = structural_claim(
        ".protocol.gradient-all-coordinates-five-steps"
    )
    jit_suffixes = (
        ".protocol.jit-value",
        ".protocol.jit-jvp",
        ".protocol.jit-vjp",
        ".protocol.jit-gradient",
    )
    expected_jit_ids = {
        check_id
        for check_id in required_ids
        if check_id.endswith(jit_suffixes)
    }
    observed_jit = [
        all_checks[check_id]
        for check_id in expected_jit_ids
        if check_id in all_checks
        and all_checks[check_id].get("structural_coverage") is True
    ]
    jit_complete = (
        bool(expected_jit_ids)
        and len(observed_jit) == len(expected_jit_ids)
        and all(check.get("structural_complete") is True for check in observed_jit)
    )
    all_structural_complete = all(
        (
            value_complete,
            partitions_complete,
            coordinates_complete,
            mixed_complete,
            vjp_complete,
            gradient_complete,
            jit_complete,
        )
    )
    return {
        "formal_result_check_manifest_complete": all(
            set(checks.get(case_id, {})) == expected_ids
            for case_id, expected_ids in formal_checks.items()
        ),
        "formal_result_check_count": sum(
            len(checks.get(case_id, {})) for case_id in formal_checks
        ),
        "formal_result_check_denominator": sum(
            len(expected_ids) for expected_ids in formal_checks.values()
        ),
        "required_evidence_ledger_complete": ledger_complete,
        "required_evidence_count": sum(len(item) for item in required.values()),
        "active_coordinate_partition_group_count": partition_count,
        "active_coordinate_partition_expected_group_count": expected_partition_count,
        "active_coordinate_partitions_complete": partitions_complete,
        "all_coordinate_five_step_group_count": coordinate_count,
        "all_coordinate_five_step_expected_group_count": expected_coordinate_count,
        "all_coordinate_five_step_groups_complete": coordinates_complete,
        "mixed_direction_five_step_group_count": mixed_count,
        "mixed_direction_five_step_expected_group_count": expected_mixed_count,
        "mixed_direction_five_step_groups_complete": mixed_complete,
        "value_protocol_group_count": value_count,
        "value_protocol_expected_group_count": expected_value_count,
        "value_protocol_groups_complete": value_complete,
        "vjp_all_coordinate_five_step_group_count": vjp_count,
        "vjp_all_coordinate_five_step_expected_group_count": expected_vjp_count,
        "vjp_all_coordinate_five_step_groups_complete": vjp_complete,
        "gradient_all_coordinate_five_step_group_count": gradient_count,
        "gradient_all_coordinate_five_step_expected_group_count": expected_gradient_count,
        "gradient_all_coordinate_five_step_groups_complete": gradient_complete,
        "jit_protocol_group_count": len(observed_jit),
        "jit_protocol_expected_group_count": len(expected_jit_ids),
        "jit_protocol_groups_complete": jit_complete,
        "all_required_structural_protocols_complete": all_structural_complete,
    }


def _derive_outcome_dimensions(
    contract: Mapping[str, Any], case_results: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Aggregate only the explicit per-check classifications in the contract.

    The overall operation aggregation remains strict: any required failure makes
    the formal result fail.  This second view prevents an interface-validation
    failure from being misreported as an incorrect scientific value or
    derivative.  Check names and execution-ledger requirement kinds are not
    classification inputs.
    """

    coverage = validate_contract(contract)
    by_case = {
        result["case_id"]: {
            check["check_id"]: check for check in result.get("checks", ())
        }
        for result in case_results
    }
    classification = contract["outcome_dimension_classification"]
    required_by_dimension: dict[str, set[tuple[str, str]]] = {
        dimension: set() for dimension in classification["allowed_dimensions"]
    }
    for row in classification["check_classifications"]:
        for dimension in row["dimensions"]:
            required_by_dimension[dimension].add(
                (row["case_id"], row["check_id"])
            )

    def summarize(required: set[tuple[str, str]]) -> dict[str, Any]:
        missing = sorted(
            f"{case_id}:{check_id}"
            for case_id, check_id in required
            if check_id not in by_case.get(case_id, {})
        )
        failed = sorted(
            f"{case_id}:{check_id}"
            for case_id, check_id in required
            if check_id in by_case.get(case_id, {})
            and by_case[case_id][check_id].get("outcome") != "pass"
        )
        return {
            "outcome": "pass" if not missing and not failed else "fail",
            "required_check_count": len(required),
            "missing_check_ids": missing,
            "failed_check_ids": failed,
        }

    return {
        "classification_policy": classification["policy"],
        "classification_sha256": coverage[
            "outcome_dimension_classification_sha256"
        ],
        "classified_unique_check_count": coverage[
            "outcome_dimension_classified_check_count"
        ],
        "scientific_numerical": summarize(
            required_by_dimension["scientific_numerical"]
        ),
        "public_interface_validation": summarize(
            required_by_dimension["public_interface_validation"]
        ),
    }


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _current_process_family() -> set[int]:
    family = {os.getpid()}
    current = os.getppid()
    while current > 1 and current not in family:
        family.add(current)
        try:
            status = Path(f"/proc/{current}/status").read_text(encoding="utf-8")
        except OSError:
            break
        match = re.search(r"^PPid:\s+(\d+)$", status, flags=re.MULTILINE)
        if match is None:
            break
        current = int(match.group(1))
    return family


def _resource_observation() -> dict[str, Any]:
    memory: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        key, value = line.split(":", 1)
        if key in {"MemAvailable", "SwapFree"}:
            memory[key] = int(value.strip().split()[0]) * 1024
    load = os.getloadavg()
    process_text = subprocess.run(
        ["ps", "-eo", "pid=,ppid=,comm=,rss=,pcpu="],
        check=True,
        text=True,
        capture_output=True,
    ).stdout
    task_related = _current_process_family()
    processes: list[dict[str, Any]] = []
    for line in process_text.splitlines():
        fields = line.split()
        if len(fields) == 5:
            pid = int(fields[0])
            processes.append(
                {
                    "pid": pid,
                    "parent_pid": int(fields[1]),
                    "command_name": fields[2],
                    "rss_bytes": int(fields[3]) * 1024,
                    "cpu_percent": float(fields[4]),
                    "task_related": pid in task_related,
                }
            )
    selected_by_pid = {
        item["pid"]: item
        for item in (
            sorted(processes, key=lambda item: item["rss_bytes"], reverse=True)[:30]
            + sorted(processes, key=lambda item: item["cpu_percent"], reverse=True)[:30]
        )
    }
    selected = sorted(
        selected_by_pid.values(),
        key=lambda item: max(
            item["rss_bytes"] / float(4 * 1024**3), item["cpu_percent"] / 100.0
        ),
        reverse=True,
    )
    return {
        "observed_at_utc": _utc_now(),
        "observed_at_monotonic_seconds": time.monotonic(),
        "logical_cpu_count": os.cpu_count(),
        "load_average_1_5_15": [float(value) for value in load],
        "memory_available_bytes": memory.get("MemAvailable"),
        "swap_free_bytes": memory.get("SwapFree"),
        "largest_or_busiest_processes": selected,
    }


def _resource_window_clear(
    observations: Sequence[Mapping[str, Any]], policy: Mapping[str, Any]
) -> bool:
    if len(observations) < 2:
        return False
    cpu_limit = float(policy["unrelated_process_cpu_percent_limit"])
    rss_limit = int(policy["unrelated_process_rss_bytes_limit"])
    load_fraction = float(policy["load_fraction_limit"])
    minimum_available = max(
        int(policy["minimum_available_memory_bytes"]),
        math.ceil(1.5 * int(policy["expected_peak_memory_bytes"])),
    )
    cpu_by_observation: list[set[int]] = []
    for observation in observations:
        available = observation.get("memory_available_bytes") or 0
        cpus = observation.get("logical_cpu_count") or 1
        load1 = observation.get("load_average_1_5_15", [math.inf])[0]
        unrelated = [
            item
            for item in observation.get("largest_or_busiest_processes", ())
            if not item.get("task_related", False)
        ]
        if available < minimum_available or load1 > load_fraction * cpus:
            return False
        if any(int(item.get("rss_bytes", 0)) >= rss_limit for item in unrelated):
            return False
        cpu_by_observation.append(
            {
                int(item["pid"])
                for item in unrelated
                if float(item.get("cpu_percent", 0.0)) >= cpu_limit
            }
        )
    if set.intersection(*cpu_by_observation):
        return False
    return True


@contextmanager
def formal_resource_window(
    lock_identifier: str,
    policy: Mapping[str, Any],
):
    """Wait under the shared lock until two consecutive observations are clear."""

    if (
        not lock_identifier
        or Path(lock_identifier).is_absolute()
        or Path(lock_identifier).name != lock_identifier
    ):
        raise EvaluationError("shared lock must be a portable basename")
    lock = Path(tempfile.gettempdir()) / lock_identifier
    lock.parent.mkdir(parents=True, exist_ok=True)
    queue_started_at_utc = _utc_now()
    queue_started_at_monotonic = time.monotonic()
    with lock.open("a+", encoding="utf-8") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        lock_acquired_at_utc = _utc_now()
        lock_acquired_at_monotonic = time.monotonic()
        gap = float(policy["observation_gap_seconds"])
        retry = float(policy["busy_retry_seconds"])
        maximum_wait = float(policy["maximum_wait_seconds"])
        started = time.monotonic()
        observations: list[dict[str, Any]] = []
        while True:
            first = _resource_observation()
            time.sleep(gap)
            second = _resource_observation()
            observations.extend((first, second))
            if _resource_window_clear((first, second), policy):
                break
            if time.monotonic() - started >= maximum_wait:
                raise EvaluationError(
                    "resource window remained busy until the registered wait limit; "
                    "no scientific run started"
                )
            time.sleep(retry)
        clear_pair = observations[-2:]
        clear_pair_interval = (
            clear_pair[1]["observed_at_monotonic_seconds"]
            - clear_pair[0]["observed_at_monotonic_seconds"]
        )
        yield {
            "queue_started_at_utc": queue_started_at_utc,
            "lock_acquired_at_utc": lock_acquired_at_utc,
            "lock_wait_monotonic_seconds": (
                lock_acquired_at_monotonic - queue_started_at_monotonic
            ),
            "clear_pair_monotonic_interval_seconds": clear_pair_interval,
            "interval_evidence_clock": "time.monotonic",
            "utc_timestamps_used_for_interval_proof": False,
            "observations": observations,
        }
        fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class CaseRecorder:
    """Collect auditable pass/fail checks without storing large arrays."""

    def __init__(self, case_id: str) -> None:
        self.case_id = case_id
        self.checks: list[dict[str, Any]] = []

    def predicate(self, check_id: str, condition: Any, detail: str) -> None:
        self.checks.append(
            {
                "check_id": check_id,
                "outcome": "pass" if bool(condition) else "fail",
                "detail": detail,
            }
        )

    def compare(
        self,
        check_id: str,
        observed: Any,
        expected: Any,
        *,
        np: Any,
        rtol: float,
        atol: float,
        equal_nan: bool = False,
    ) -> None:
        observed_array = np.asarray(observed)
        expected_array = np.asarray(expected)
        shape_equal = observed_array.shape == expected_array.shape
        if shape_equal:
            difference = np.abs(observed_array - expected_array)
            finite_difference = difference[np.isfinite(difference)]
            max_abs = float(np.max(finite_difference)) if finite_difference.size else 0.0
            scale = np.maximum(np.abs(expected_array), atol)
            relative = difference / scale
            finite_relative = relative[np.isfinite(relative)]
            max_rel = float(np.max(finite_relative)) if finite_relative.size else 0.0
            passed = bool(
                np.allclose(
                    observed_array,
                    expected_array,
                    rtol=rtol,
                    atol=atol,
                    equal_nan=equal_nan,
                )
            )
        else:
            max_abs = math.inf
            max_rel = math.inf
            passed = False
        self.checks.append(
            {
                "check_id": check_id,
                "outcome": "pass" if passed else "fail",
                "observed_shape": list(observed_array.shape),
                "expected_shape": list(expected_array.shape),
                "rtol": rtol,
                "atol": atol,
                "max_abs_error": max_abs,
                "max_relative_error": max_rel,
            }
        )

    def raises(
        self,
        check_id: str,
        function: Callable[[], Any],
        expected_exception: type[BaseException] | tuple[type[BaseException], ...],
    ) -> None:
        try:
            function()
        except expected_exception as exc:
            self.checks.append(
                {
                    "check_id": check_id,
                    "outcome": "pass",
                    "exception_type": type(exc).__name__,
                }
            )
        except Exception as exc:  # pragma: no cover - exercised by formal failures
            self.checks.append(
                {
                    "check_id": check_id,
                    "outcome": "fail",
                    "exception_type": type(exc).__name__,
                    "detail": "unexpected exception type",
                }
            )
        else:
            self.checks.append(
                {
                    "check_id": check_id,
                    "outcome": "fail",
                    "detail": "expected exception was not raised",
                }
            )

    def structural_group(
        self,
        check_id: str,
        member_check_ids: Sequence[str],
        *,
        expected_count: int,
        detail: str,
    ) -> None:
        """Prove a protocol group was actually executed, not self-reported."""

        requested = list(member_check_ids)
        observed = {
            check.get("check_id"): check
            for check in self.checks
            if isinstance(check.get("check_id"), str)
        }
        present = [item for item in requested if item in observed]
        complete = (
            len(requested) == expected_count
            and len(requested) == len(set(requested))
            and len(present) == expected_count
        )
        passed = complete and all(
            observed[item].get("outcome") == "pass" for item in requested
        )
        self.checks.append(
            {
                "check_id": check_id,
                "outcome": "pass" if passed else "fail",
                "structural_coverage": True,
                "structural_complete": complete,
                "expected_member_count": expected_count,
                "observed_member_count": len(present),
                "member_check_ids": requested,
                "detail": detail,
            }
        )

    def rejects_or_returns_nonfinite(
        self,
        check_id: str,
        function: Callable[[], Any],
        *,
        np: Any,
    ) -> None:
        """Check an outside-domain input cannot silently yield a finite result."""

        try:
            value = function()
        except Exception as exc:  # outside-domain policy accepts explicit rejection
            self.checks.append(
                {
                    "check_id": check_id,
                    "outcome": "pass",
                    "boundary_outcome": "rejected",
                    "exception_type": type(exc).__name__,
                }
            )
            return
        leaves = value if isinstance(value, (tuple, list)) else (value,)
        arrays = [np.asarray(leaf).reshape((-1,)) for leaf in leaves]
        contains_nonfinite = any(
            array.size and not bool(np.all(np.isfinite(array))) for array in arrays
        )
        self.checks.append(
            {
                "check_id": check_id,
                "outcome": "pass" if contains_nonfinite else "fail",
                "boundary_outcome": "nonfinite-result"
                if contains_nonfinite
                else "unexpected-finite-result",
                "detail": "outside-domain nonfinite input must be rejected or remain visibly nonfinite",
            }
        )

    def result(self) -> dict[str, Any]:
        passed = bool(self.checks) and all(
            check.get("outcome") == "pass" for check in self.checks
        )
        return {
            "case_id": self.case_id,
            "outcome": "pass" if passed else "fail",
            "checks": self.checks,
        }


def _five_point_derivative(
    function: Callable[[Any], Any], x: Any, direction: Any, step: float, np: Any
) -> Any:
    return (
        -np.asarray(function(x + 2.0 * step * direction))
        + 8.0 * np.asarray(function(x + step * direction))
        - 8.0 * np.asarray(function(x - step * direction))
        + np.asarray(function(x - 2.0 * step * direction))
    ) / (12.0 * step)


def _np_real_flat(value: Any, np: Any) -> Any:
    array = np.asarray(value)
    flat = array.reshape((-1,))
    if np.iscomplexobj(array):
        return np.concatenate((flat.real, flat.imag))
    return flat.astype(np.float64, copy=False)


def _jax_real_flat(value: Any, jnp: Any) -> Any:
    array = jnp.asarray(value)
    flat = array.reshape((-1,))
    if jnp.issubdtype(array.dtype, jnp.complexfloating):
        return jnp.concatenate((jnp.real(flat), jnp.imag(flat)))
    return flat


def _mixed_direction(dimension: int, np: Any) -> Any:
    values = np.asarray(
        [((-1.0) ** index) * (index + 1.0) for index in range(dimension)],
        dtype=np.float64,
    )
    return values / np.linalg.norm(values)


def _output_cotangent(dimension: int, np: Any) -> Any:
    values = np.asarray(
        [((index % 3) - 1.0) + 0.25 * (index + 1.0) for index in range(dimension)],
        dtype=np.float64,
    )
    if not np.any(values):
        values[0] = 1.0
    return values / np.linalg.norm(values)


def check_value_jvp_vjp(
    recorder: CaseRecorder,
    label: str,
    candidate_function: Callable[[Any], Any],
    reference_function: Callable[[Any], Any],
    x0: Any,
    *,
    steps: Sequence[float],
    value_rtol: float,
    value_atol: float,
    derivative_rtol: float,
    derivative_atol: float,
    active_coordinate_blocks: Mapping[str, Sequence[int]],
    scalar_output: bool,
    np: Any,
    jax: Any,
    jnp: Any,
) -> None:
    """Check value, every coordinate, fixed mixed JVP, VJP, and compiled forms."""

    if not isinstance(scalar_output, bool):
        raise EvaluationError(f"{label} scalar-output policy must be a Python bool")
    x_numpy = np.asarray(x0, dtype=np.float64)
    x_jax = jnp.asarray(x_numpy)
    candidate_flat = lambda x: _jax_real_flat(candidate_function(x), jnp)
    reference_calls = 0

    def reference_flat(x: Any) -> Any:
        nonlocal reference_calls
        reference_calls += 1
        return _np_real_flat(reference_function(x), np)

    candidate_value = np.asarray(candidate_flat(x_jax))
    reference_value = reference_flat(x_numpy)
    recorder.compare(
        f"{label}.value",
        candidate_value,
        reference_value,
        np=np,
        rtol=value_rtol,
        atol=value_atol,
    )
    recorder.predicate(
        f"{label}.finite-value",
        bool(np.all(np.isfinite(candidate_value))),
        "ordinary value must be finite on the declared valid-domain case",
    )
    value_members = [f"{label}.value", f"{label}.finite-value"]
    recorder.structural_group(
        f"{label}.protocol.value",
        value_members,
        expected_count=2,
        detail="ordinary value and valid-domain finiteness checks both executed",
    )

    candidate_jacobian = np.asarray(jax.jacfwd(candidate_flat)(x_jax))
    dimension = x_numpy.size
    fd_jacobians: list[Any] = []
    coordinate_check_ids: list[str] = []
    for step_index, step in enumerate(steps):
        columns = []
        for coordinate in range(dimension):
            direction = np.zeros(dimension, dtype=np.float64)
            direction[coordinate] = 1.0
            columns.append(
                _five_point_derivative(reference_flat, x_numpy, direction, step, np)
            )
        fd_jacobian = np.stack(columns, axis=1)
        fd_jacobians.append(fd_jacobian)
        check_id = f"{label}.all-coordinates.step-{step_index + 1}"
        recorder.compare(
            check_id,
            candidate_jacobian,
            fd_jacobian,
            np=np,
            rtol=derivative_rtol,
            atol=derivative_atol,
        )
        coordinate_check_ids.append(check_id)
    recorder.compare(
        f"{label}.finite-difference-stability",
        fd_jacobians[-1],
        fd_jacobians[-2],
        np=np,
        rtol=4.0 * derivative_rtol,
        atol=4.0 * derivative_atol,
    )
    recorder.structural_group(
        f"{label}.protocol.all-coordinates-five-steps",
        coordinate_check_ids,
        expected_count=len(steps),
        detail="every packed real coordinate was compared at every frozen step",
    )

    direction = _mixed_direction(dimension, np)
    candidate_jvp = np.asarray(
        jax.jvp(candidate_flat, (x_jax,), (jnp.asarray(direction),))[1]
    )
    mixed_check_ids: list[str] = []
    for step_index, step in enumerate(steps):
        expected_jvp = _five_point_derivative(
            reference_flat, x_numpy, direction, step, np
        )
        check_id = f"{label}.mixed-jvp.step-{step_index + 1}"
        recorder.compare(
            check_id,
            candidate_jvp,
            expected_jvp,
            np=np,
            rtol=derivative_rtol,
            atol=derivative_atol,
        )
        mixed_check_ids.append(check_id)
    recorder.structural_group(
        f"{label}.protocol.mixed-jvp-five-steps",
        mixed_check_ids,
        expected_count=len(steps),
        detail="the fixed mixed input direction was checked at every frozen step",
    )

    cotangent = _output_cotangent(candidate_value.size, np)
    _, pullback = jax.vjp(candidate_flat, x_jax)
    candidate_vjp = np.asarray(pullback(jnp.asarray(cotangent))[0])
    reference_scalar = lambda x: float(np.dot(cotangent, reference_flat(x)))
    vjp_check_ids: list[str] = []
    for step_index, step in enumerate(steps):
        expected_vjp = np.asarray(
            [
                _five_point_derivative(
                    reference_scalar,
                    x_numpy,
                    np.eye(dimension, dtype=np.float64)[coordinate],
                    step,
                    np,
                )
                for coordinate in range(dimension)
            ]
        )
        check_id = f"{label}.vjp.step-{step_index + 1}"
        recorder.compare(
            check_id,
            candidate_vjp,
            expected_vjp,
            np=np,
            rtol=derivative_rtol,
            atol=derivative_atol,
        )
        vjp_check_ids.append(check_id)
    recorder.structural_group(
        f"{label}.protocol.vjp-all-coordinates-five-steps",
        vjp_check_ids,
        expected_count=len(steps),
        detail="one fixed output cotangent was checked over every input coordinate and step",
    )

    gradient_check_ids: list[str] = []
    candidate_gradient = None
    if scalar_output:
        candidate_gradient = np.asarray(
            jax.grad(lambda x: candidate_flat(x)[0])(x_jax)
        )
        reference_first = lambda x: float(reference_flat(x)[0])
        identity = np.eye(dimension, dtype=np.float64)
        for step_index, step in enumerate(steps):
            expected_gradient = np.asarray(
                [
                    _five_point_derivative(
                        reference_first, x_numpy, identity[coordinate], step, np
                    )
                    for coordinate in range(dimension)
                ]
            )
            check_id = f"{label}.gradient.step-{step_index + 1}"
            recorder.compare(
                check_id,
                candidate_gradient,
                expected_gradient,
                np=np,
                rtol=derivative_rtol,
                atol=derivative_atol,
            )
            gradient_check_ids.append(check_id)
        recorder.structural_group(
            f"{label}.protocol.gradient-all-coordinates-five-steps",
            gradient_check_ids,
            expected_count=len(steps),
            detail="scalar reverse gradient was checked over every coordinate and step",
        )

    compiled_value = np.asarray(jax.jit(candidate_flat)(x_jax))
    compiled_jacobian = np.asarray(jax.jit(jax.jacfwd(candidate_flat))(x_jax))
    compiled_jvp = np.asarray(
        jax.jit(
            lambda x, tangent: jax.jvp(candidate_flat, (x,), (tangent,))[1]
        )(x_jax, jnp.asarray(direction))
    )
    compiled_vjp = np.asarray(
        jax.jit(
            lambda x, output_cotangent: jax.vjp(candidate_flat, x)[1](
                output_cotangent
            )[0]
        )(x_jax, jnp.asarray(cotangent))
    )
    recorder.compare(
        f"{label}.jit-value",
        compiled_value,
        candidate_value,
        np=np,
        rtol=0.0,
        atol=value_atol,
    )
    recorder.compare(
        f"{label}.jit-derivative",
        compiled_jacobian,
        candidate_jacobian,
        np=np,
        rtol=0.0,
        atol=derivative_atol,
    )
    recorder.compare(
        f"{label}.jit-jvp",
        compiled_jvp,
        candidate_jvp,
        np=np,
        rtol=0.0,
        atol=derivative_atol,
    )
    recorder.compare(
        f"{label}.jit-vjp",
        compiled_vjp,
        candidate_vjp,
        np=np,
        rtol=0.0,
        atol=derivative_atol,
    )
    recorder.structural_group(
        f"{label}.protocol.jit-value",
        [f"{label}.jit-value"],
        expected_count=1,
        detail="ordinary value was executed through JIT",
    )
    recorder.structural_group(
        f"{label}.protocol.jit-jvp",
        [f"{label}.jit-derivative", f"{label}.jit-jvp"],
        expected_count=2,
        detail="full forward Jacobian and direct JVP were executed through JIT",
    )
    recorder.structural_group(
        f"{label}.protocol.jit-vjp",
        [f"{label}.jit-vjp"],
        expected_count=1,
        detail="direct VJP was executed through JIT",
    )
    if candidate_gradient is not None:
        compiled_gradient = np.asarray(
            jax.jit(jax.grad(lambda x: candidate_flat(x)[0]))(x_jax)
        )
        recorder.compare(
            f"{label}.jit-gradient",
            compiled_gradient,
            candidate_gradient,
            np=np,
            rtol=0.0,
            atol=derivative_atol,
        )
        recorder.structural_group(
            f"{label}.protocol.jit-gradient",
            [f"{label}.jit-gradient"],
            expected_count=1,
            detail="scalar reverse gradient was executed through JIT",
        )

    normalized_blocks: dict[str, list[int]] = {}
    cursor = 0
    for input_name, bounds in active_coordinate_blocks.items():
        if len(bounds) != 2:
            raise EvaluationError(f"{label} active-coordinate bounds need start and stop")
        start, stop = int(bounds[0]), int(bounds[1])
        if start != cursor or stop <= start:
            raise EvaluationError(f"{label} active-coordinate blocks are not a partition")
        normalized_blocks[input_name] = [start, stop]
        cursor = stop
    partition_complete = cursor == dimension and bool(normalized_blocks)
    recorder.checks.append(
        {
            "check_id": f"{label}.protocol.active-coordinate-partition",
            "outcome": "pass" if partition_complete else "fail",
            "structural_coverage": True,
            "structural_complete": partition_complete,
            "active_coordinate_blocks": normalized_blocks,
            "active_real_coordinates": dimension,
            "detail": "named active inputs form an exact partition of packed real coordinates",
        }
    )
    recorder.checks.append(
        {
            "check_id": f"{label}.reference-call-accounting",
            "outcome": "pass",
            "independent_reference_calls": reference_calls,
            "active_real_coordinates": dimension,
            "finite_difference_step_count": len(steps),
        }
    )


def _complex_from_real(coordinates: Any, shape: tuple[int, ...], xp: Any) -> Any:
    size = math.prod(shape)
    return coordinates[:size].reshape(shape) + 1j * coordinates[size : 2 * size].reshape(shape)


def _complex_to_real(value: Any, np: Any) -> Any:
    array = np.asarray(value)
    return np.concatenate((array.real.reshape((-1,)), array.imag.reshape((-1,))))


def _hermitian_basis(dimension: int, np: Any) -> Any:
    basis: list[Any] = []
    for index in range(dimension):
        matrix = np.zeros((dimension, dimension), dtype=np.complex128)
        matrix[index, index] = 1.0
        basis.append(matrix)
    for row in range(dimension):
        for column in range(row + 1, dimension):
            real_matrix = np.zeros((dimension, dimension), dtype=np.complex128)
            real_matrix[row, column] = 1.0
            real_matrix[column, row] = 1.0
            basis.append(real_matrix)
            imaginary_matrix = np.zeros((dimension, dimension), dtype=np.complex128)
            imaginary_matrix[row, column] = 1j
            imaginary_matrix[column, row] = -1j
            basis.append(imaginary_matrix)
    return np.stack(basis)


def _hermitian_from_real(coordinates: Any, basis: Any, xp: Any) -> Any:
    return xp.tensordot(coordinates, xp.asarray(basis), axes=1)


def _normalise(vector: Any, xp: Any) -> Any:
    return vector / xp.sqrt(xp.real(xp.vdot(vector, vector)))


class ScientificContext:
    def __init__(
        self,
        *,
        adapter: QuSpinPublicUnitAdapter,
        contract: Mapping[str, Any],
        expected_version: str,
        quspin_repo: Path,
        expected_quspin_commit: str,
        expected_quspin_tree: str,
        np: Any,
        scipy_linalg: Any,
        scipy_sparse: Any,
        jax: Any,
        jnp: Any,
    ) -> None:
        self.adapter = adapter
        self.contract = contract
        self.expected_version = expected_version
        self.quspin_repo = quspin_repo
        self.expected_quspin_commit = expected_quspin_commit
        self.expected_quspin_tree = expected_quspin_tree
        self.np = np
        self.scipy_linalg = scipy_linalg
        self.scipy_sparse = scipy_sparse
        self.jax = jax
        self.jnp = jnp
        policy = contract["numerical_policy"]
        self.steps = tuple(float(value) for value in policy["finite_difference_steps"])
        self.value_rtol = float(policy["value_tolerance"]["rtol"])
        self.value_atol = float(policy["value_tolerance"]["atol"])
        self.derivative_rtol = float(policy["derivative_tolerance"]["rtol"])
        self.derivative_atol = float(policy["derivative_tolerance"]["atol"])

    def derivative_arguments(self) -> dict[str, Any]:
        return {
            "steps": self.steps,
            "value_rtol": self.value_rtol,
            "value_atol": self.value_atol,
            "derivative_rtol": self.derivative_rtol,
            "derivative_atol": self.derivative_atol,
            "np": self.np,
            "jax": self.jax,
            "jnp": self.jnp,
        }


def _family_fixture(np: Any) -> tuple[Any, Any]:
    terms = np.asarray(
        [
            [[1.0, 0.0, 0.0], [0.0, -0.4, 0.0], [0.0, 0.0, 0.2]],
            [
                [0.0, 0.35 + 0.20j, 0.0],
                [0.35 - 0.20j, 0.0, -0.15j],
                [0.0, 0.15j, 0.0],
            ],
            [
                [0.0, 0.0, -0.25 + 0.1j],
                [0.0, 0.3, 0.12],
                [-0.25 - 0.1j, 0.12, -0.3],
            ],
        ],
        dtype=np.complex128,
    )
    constant = np.asarray(
        [
            [0.2, 0.07j, 0.04],
            [-0.07j, -0.1, -0.06 + 0.03j],
            [0.04, -0.06 - 0.03j, 0.5],
        ],
        dtype=np.complex128,
    )
    return terms, constant


def _case_version(context: ScientificContext) -> dict[str, Any]:
    recorder = CaseRecorder("api.version")
    value = context.adapter.version()
    recorder.predicate("version.type", isinstance(value, str), "public version is str")
    recorder.predicate(
        "version.explicit-binding",
        value == context.expected_version,
        "public version equals the explicit Candidate-run argument",
    )
    distribution_version = context.adapter.distribution_version()
    recorder.predicate(
        "version.distribution-metadata",
        value == distribution_version,
        "public version equals installed distribution metadata",
    )
    recorder.predicate(
        "version.release-shape",
        bool(re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}(?:[A-Za-z0-9.+-]*)?", value)),
        "version is a nonempty release identifier",
    )
    artifact_identity = context.adapter.artifact_execution_identity()
    recorder.predicate(
        "version.adapter-artifact-identity",
        artifact_identity.get("executed_from_supplied_wheel") is True
        and artifact_identity.get("source_checkout_used_for_execution") is False
        and artifact_identity.get("distribution_version") == value,
        "adapter reports execution from the supplied wheel and not the source checkout",
    )
    recorder.predicate(
        "version.public-operation-mapping",
        tuple(context.adapter.public_names())
        == tuple(context.contract["coverage"]["operation_names"]),
        "adapter public-operation mapping exactly equals this release-specific contract",
    )
    return recorder.result()


def _case_operator_family(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("api.operator-family")
    terms, constant = _family_fixture(np)
    family = context.adapter.operator_family(
        terms, constant=constant, names=("diag", "xy", "edge")
    )
    recorder.compare(
        "family.terms",
        family.terms,
        terms,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.compare(
        "family.constant",
        family.constant,
        constant,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "family.metadata",
        family.dimension == 3
        and family.n_parameters == 3
        and tuple(family.names) == ("diag", "xy", "edge"),
        "dimension, parameter count, and ordered names are exact",
    )
    recorder.predicate(
        "family.dtype",
        np.asarray(family.terms).dtype == np.dtype(np.complex128),
        "complex128 fixed components preserve dtype in x64 mode",
    )

    real_terms = np.asarray(
        [
            np.diag([1.0, -0.4, 0.2]),
            [[0.0, 0.35, -0.1], [0.35, 0.0, 0.2], [-0.1, 0.2, 0.3]],
        ],
        dtype=np.float64,
    )
    real_constant = np.diag([0.2, -0.1, 0.5]).astype(np.float64)
    real_family = context.adapter.operator_family(
        real_terms, constant=real_constant, names=("diag", "coupling")
    )
    recorder.compare(
        "family.real-two-term-terms",
        real_family.terms,
        real_terms,
        np=np,
        rtol=0.0,
        atol=0.0,
    )
    recorder.compare(
        "family.real-two-term-constant",
        real_family.constant,
        real_constant,
        np=np,
        rtol=0.0,
        atol=0.0,
    )
    recorder.predicate(
        "family.real-two-term-metadata",
        real_family.dimension == 3
        and real_family.n_parameters == 2
        and tuple(real_family.names) == ("diag", "coupling")
        and np.asarray(real_family.terms).dtype == np.dtype(np.float64)
        and np.asarray(real_family.constant).dtype == np.dtype(np.float64),
        "the real-two-term stratum is an actual float64 P=2, N=3 family",
    )

    native_pytree = context.adapter.family_pytree(real_family)
    leaves, tree_definition = jax.tree_util.tree_flatten(native_pytree)
    roundtrip = jax.tree_util.tree_unflatten(tree_definition, leaves)
    coefficients = jnp.asarray([0.31, -0.27], dtype=jnp.float64)
    expected_matrix = real_constant + np.tensordot(
        np.asarray(coefficients), real_terms, axes=1
    )
    recorder.predicate(
        "family.pytree-leaves",
        len(leaves) >= 2
        and all(hasattr(leaf, "shape") and hasattr(leaf, "dtype") for leaf in leaves),
        "OperatorFamily exposes numerical JAX pytree leaves",
    )
    recorder.compare(
        "family.pytree-roundtrip",
        context.adapter.matrix_from_family_pytree(roundtrip, coefficients),
        expected_matrix,
        np=np,
        rtol=0.0,
        atol=2e-12,
    )
    compiled_with_family_argument = jax.jit(
        lambda dynamic_family, active_coefficients: context.adapter.matrix_from_family_pytree(
            dynamic_family, active_coefficients
        )
    )(roundtrip, coefficients)
    recorder.compare(
        "family.pytree-jit-argument",
        compiled_with_family_argument,
        expected_matrix,
        np=np,
        rtol=0.0,
        atol=2e-12,
    )
    recorder.raises(
        "family.immutable",
        lambda: setattr(native_pytree, "names", ("changed",)),
        AttributeError,
    )

    zero_terms = np.empty((0, 2, 2), dtype=np.complex128)
    constant_only = context.adapter.operator_family(
        zero_terms, constant=np.diag([0.3, -0.2]).astype(np.complex128)
    )
    recorder.predicate(
        "family.zero-parameter",
        constant_only.n_parameters == 0
        and constant_only.dimension == 2
        and tuple(constant_only.names) == (),
        "constant-only family accepts P=0 and positive N",
    )
    recorder.predicate(
        "family.zero-parameter-dtype",
        np.asarray(constant_only.terms).dtype == np.dtype(np.complex128)
        and np.asarray(constant_only.constant).dtype == np.dtype(np.complex128),
        "the complex128 zero-term family preserves both component dtypes",
    )

    recorder.raises(
        "family.bad-terms-shape",
        lambda: context.adapter.operator_family(np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "family.empty-dimension",
        lambda: context.adapter.operator_family(np.empty((1, 0, 0))),
        ValueError,
    )
    recorder.raises(
        "family.bad-constant-shape",
        lambda: context.adapter.operator_family(terms, constant=np.eye(2)),
        ValueError,
    )
    nonfinite = terms.copy()
    nonfinite[0, 0, 0] = np.inf
    recorder.raises(
        "family.nonfinite",
        lambda: context.adapter.operator_family(nonfinite),
        ValueError,
    )
    nonhermitian = terms.copy()
    nonhermitian[1, 0, 1] += 0.2
    recorder.raises(
        "family.nonhermitian",
        lambda: context.adapter.operator_family(nonhermitian),
        ValueError,
    )
    nonfinite_constant = constant.copy()
    nonfinite_constant[0, 0] = np.nan
    recorder.raises(
        "family.nonfinite-constant",
        lambda: context.adapter.operator_family(terms, constant=nonfinite_constant),
        ValueError,
    )
    nonhermitian_constant = constant.copy()
    nonhermitian_constant[0, 1] += 0.4
    recorder.raises(
        "family.nonhermitian-constant",
        lambda: context.adapter.operator_family(terms, constant=nonhermitian_constant),
        ValueError,
    )
    recorder.raises(
        "family.wrong-name-count",
        lambda: context.adapter.operator_family(terms, names=("one",)),
        ValueError,
    )
    recorder.raises(
        "family.empty-name",
        lambda: context.adapter.operator_family(terms, names=("a", "", "c")),
        ValueError,
    )
    recorder.raises(
        "family.duplicate-name",
        lambda: context.adapter.operator_family(terms, names=("a", "a", "c")),
        ValueError,
    )
    return recorder.result()


def _case_matrix(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.matrix")
    terms, constant = _family_fixture(np)
    family = context.adapter.operator_family(terms, constant=constant)
    x0 = np.asarray([0.37, -0.41, 0.23], dtype=np.float64)

    def candidate(coefficients: Any) -> Any:
        return context.adapter.matrix(family, coefficients)

    def reference(coefficients: Any) -> Any:
        return constant + np.tensordot(np.asarray(coefficients), terms, axes=1)

    check_value_jvp_vjp(
        recorder,
        "matrix.affine",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"coefficients": (0, 3)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "matrix.complex-family-output-dtype",
        np.asarray(candidate(context.jnp.asarray(x0))).dtype
        == np.dtype(np.complex128),
        "the complex-family stratum returns complex128",
    )
    analytic = np.stack(
        [_np_real_flat(term, np) for term in terms], axis=1
    )
    observed = np.asarray(
        context.jax.jacfwd(lambda c: _jax_real_flat(candidate(c), jnp))(
            jnp.asarray(x0)
        )
    )
    recorder.compare(
        "matrix.analytic-jacobian",
        observed,
        analytic,
        np=np,
        rtol=0.0,
        atol=2e-12,
    )
    recorder.raises(
        "matrix.complex-controls",
        lambda: candidate(np.asarray([0.1 + 0.2j, 0.3, 0.4])),
        TypeError,
    )
    recorder.raises(
        "matrix.bool-controls",
        lambda: candidate(np.asarray([True, False, True])),
        TypeError,
    )
    recorder.raises(
        "matrix.wrong-shape",
        lambda: candidate(np.zeros((3, 1))),
        ValueError,
    )
    recorder.raises(
        "matrix.wrong-length",
        lambda: candidate(np.zeros(2)),
        ValueError,
    )
    recorder.rejects_or_returns_nonfinite(
        "matrix.nonfinite-controls",
        lambda: candidate(np.asarray([0.1, np.nan, 0.2])),
        np=np,
    )
    return recorder.result()


def _case_matvec(context: ScientificContext) -> dict[str, Any]:
    np = context.np
    recorder = CaseRecorder("math.matvec")
    terms, constant = _family_fixture(np)
    family = context.adapter.operator_family(terms[:2], constant=constant)
    coefficients = np.asarray([0.31, -0.27])
    state = np.asarray([0.8 + 0.1j, -0.35 + 0.4j, 0.22 - 0.6j])
    x0 = np.concatenate((coefficients, _complex_to_real(state, np)))

    def unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        return x[:2], _complex_from_real(x[2:], (3,), xp)

    def candidate(x: Any) -> Any:
        values, vector = unpack(x, context.jnp)
        return context.adapter.matvec(family, values, vector)

    def reference(x: Any) -> Any:
        values, vector = unpack(np.asarray(x), np)
        matrix = constant + np.tensordot(values, terms[:2], axes=1)
        return matrix @ vector

    check_value_jvp_vjp(
        recorder,
        "matvec.vector",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"coefficients": (0, 2), "state": (2, 8)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "matvec.complex-vector-output-dtype",
        np.asarray(candidate(context.jnp.asarray(x0))).dtype
        == np.dtype(np.complex128),
        "the complex-vector stratum returns complex128",
    )
    real_state = np.asarray([0.7, -0.2, 0.45], dtype=np.float64)
    x_real = np.concatenate((coefficients, real_state))

    def real_candidate(x: Any) -> Any:
        return context.adapter.matvec(family, x[:2], x[2:5])

    def real_reference(x: Any) -> Any:
        matrix = constant + np.tensordot(np.asarray(x[:2]), terms[:2], axes=1)
        return matrix @ np.asarray(x[2:5])

    check_value_jvp_vjp(
        recorder,
        "matvec.real-vector",
        real_candidate,
        real_reference,
        x_real,
        active_coordinate_blocks={"coefficients": (0, 2), "state": (2, 5)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "matvec.real-vector-output-dtype",
        np.asarray(real_candidate(context.jnp.asarray(x_real))).dtype
        == np.dtype(np.complex128),
        "a float64 state with the complex128 family returns complex128",
    )
    columns = np.column_stack((state, np.asarray([0.1j, 0.7, -0.2 + 0.1j])))
    observed_columns = context.adapter.matvec(family, coefficients, columns)
    expected_columns = (
        constant + np.tensordot(coefficients, terms[:2], axes=1)
    ) @ columns
    recorder.compare(
        "matvec.columns",
        observed_columns,
        expected_columns,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "matvec.column-shape",
        tuple(np.asarray(observed_columns).shape) == (3, 2),
        "column input produces N by K output",
    )
    recorder.predicate(
        "matvec.complex-columns-output-dtype",
        np.asarray(observed_columns).dtype == np.dtype(np.complex128),
        "the complex-columns stratum returns complex128",
    )
    x_columns = np.concatenate(
        (coefficients, _complex_to_real(columns, np))
    )

    def column_candidate(x: Any) -> Any:
        values = x[:2]
        active_columns = _complex_from_real(x[2:], (3, 2), context.jnp)
        return context.adapter.matvec(family, values, active_columns)

    def column_reference(x: Any) -> Any:
        values = np.asarray(x[:2])
        active_columns = _complex_from_real(np.asarray(x[2:]), (3, 2), np)
        matrix = constant + np.tensordot(values, terms[:2], axes=1)
        return matrix @ active_columns

    check_value_jvp_vjp(
        recorder,
        "matvec.columns-derivative",
        column_candidate,
        column_reference,
        x_columns,
        active_coordinate_blocks={"coefficients": (0, 2), "state": (2, 14)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.raises(
        "matvec.bad-leading-dimension",
        lambda: context.adapter.matvec(family, coefficients, np.zeros((2,))),
        ValueError,
    )
    recorder.raises(
        "matvec.bad-rank",
        lambda: context.adapter.matvec(family, coefficients, np.zeros((3, 1, 1))),
        ValueError,
    )
    recorder.raises(
        "matvec.complex-controls",
        lambda: context.adapter.matvec(
            family, np.asarray([0.1 + 0.2j, 0.3]), state
        ),
        TypeError,
    )
    recorder.raises(
        "matvec.wrong-control-length",
        lambda: context.adapter.matvec(family, np.asarray([0.1]), state),
        ValueError,
    )
    recorder.rejects_or_returns_nonfinite(
        "matvec.nonfinite-controls",
        lambda: context.adapter.matvec(
            family, np.asarray([np.inf, 0.3]), state
        ),
        np=np,
    )
    nonfinite_state = state.copy()
    nonfinite_state[1] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "matvec.nonfinite-state",
        lambda: context.adapter.matvec(family, coefficients, nonfinite_state),
        np=np,
    )
    return recorder.result()


def _case_from_quspin(context: ScientificContext) -> dict[str, Any]:
    np = context.np
    recorder = CaseRecorder("host.from-quspin")
    import quspin
    from quspin.basis import spin_basis_1d
    from quspin.operators import hamiltonian, quantum_operator

    recorder.predicate(
        "from-quspin.version",
        quspin.__version__ == "1.0.1",
        "live Host reports exact required version",
    )
    host_commit = _git(context.quspin_repo, "rev-parse", "HEAD^{commit}")
    host_tree = _git(context.quspin_repo, "rev-parse", "HEAD^{tree}")
    recorder.predicate(
        "from-quspin.git-identity",
        host_commit == context.expected_quspin_commit
        and host_tree == context.expected_quspin_tree,
        "live Host checkout matches explicit commit and tree",
    )
    imported_path = Path(quspin.__file__).resolve()
    recorder.predicate(
        "from-quspin.import-path",
        context.quspin_repo.resolve() in imported_path.parents,
        "live QuSpin import resolves inside the explicit Host checkout",
    )
    host_status = _git(
        context.quspin_repo,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
        "--",
        "src",
    )
    recorder.predicate(
        "from-quspin.clean-source",
        not host_status,
        "the exact Host source directory has no uncommitted or untracked files",
    )

    length = 3
    basis = spin_basis_1d(length, pauli=False)
    zz = [[1.0, site, (site + 1) % length] for site in range(length)]
    x_sites = [[1.0, site] for site in range(length)]
    qop = quantum_operator(
        {"Jzz": [["zz", zz]], "hx": [["x", x_sites]]},
        basis=basis,
        dtype=np.float64,
    )
    constant = hamiltonian(
        [["z", [[0.17, site] for site in range(length)]]],
        [],
        basis=basis,
        dtype=np.float64,
    )
    family = context.adapter.from_quspin(
        qop, ("hx", "Jzz"), constant=constant
    )
    coefficients = np.asarray([-0.35, 0.8])
    observed = context.adapter.matrix(family, coefficients)
    expected = np.asarray(qop.toarray(pars={"hx": -0.35, "Jzz": 0.8}))
    expected = expected + np.asarray(constant.toarray())
    recorder.compare(
        "from-quspin.live-value",
        observed,
        expected,
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "from-quspin.live-output-dtype",
        np.asarray(observed).dtype == np.dtype(np.float64),
        "the real-valued live QuSpin stratum returns a float64 matrix",
    )
    recorder.predicate(
        "from-quspin.order-metadata",
        tuple(family.names) == ("hx", "Jzz") and family.dimension == basis.Ns,
        "parameter order and Hilbert-space dimension are preserved",
    )

    x = np.asarray([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    z = np.diag([1.0, -1.0]).astype(np.complex128)
    mapped = context.adapter.from_quspin(
        {
            "x": context.scipy_sparse.csr_matrix(x),
            "z": context.scipy_sparse.csc_matrix(z),
        },
        ("z", "x"),
        constant=0.25 * z,
    )
    mapped_observed = context.adapter.matrix(mapped, np.asarray([0.4, -0.2]))
    recorder.compare(
        "from-quspin.mapping-value",
        mapped_observed,
        0.65 * z - 0.2 * x,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "from-quspin.mapping-output-dtype",
        np.asarray(mapped_observed).dtype == np.dtype(np.complex128),
        "the complex sparse-mapping stratum returns a complex128 matrix",
    )
    recorder.raises(
        "from-quspin.names-required",
        lambda: context.adapter.from_quspin(qop),
        ValueError,
    )
    recorder.raises(
        "from-quspin.duplicate-names",
        lambda: context.adapter.from_quspin(qop, ("hx", "hx")),
        ValueError,
    )
    recorder.raises(
        "from-quspin.live-unknown-parameter",
        lambda: qop.get_operators("missing_parameter"),
        KeyError,
    )
    recorder.raises(
        "from-quspin.unknown-parameter-name",
        lambda: context.adapter.from_quspin(
            qop, ("hx", "missing_parameter")
        ),
        KeyError,
    )
    recorder.raises(
        "from-quspin.incomplete-mapping",
        lambda: context.adapter.from_quspin({"x": x, "z": z}, ("x",)),
        ValueError,
    )
    recorder.raises(
        "from-quspin.unsupported-object",
        lambda: context.adapter.from_quspin(object(), ("x",)),
        TypeError,
    )
    recorder.raises(
        "from-quspin.bad-constant",
        lambda: context.adapter.from_quspin({"x": x}, constant=np.eye(3)),
        ValueError,
    )
    recorder.raises(
        "from-quspin.empty-component",
        lambda: context.adapter.from_quspin({"x": np.empty((0, 0))}),
        ValueError,
    )
    recorder.raises(
        "from-quspin.nonsquare-component",
        lambda: context.adapter.from_quspin({"x": np.zeros((2, 3))}),
        ValueError,
    )
    recorder.raises(
        "from-quspin.mismatched-components",
        lambda: context.adapter.from_quspin({"x": x, "z": np.eye(3)}),
        ValueError,
    )
    nonfinite_component = x.copy()
    nonfinite_component[0, 0] = np.nan
    recorder.raises(
        "from-quspin.nonfinite-component",
        lambda: context.adapter.from_quspin({"x": nonfinite_component}),
        ValueError,
    )
    nonhermitian_component = x.copy()
    nonhermitian_component[0, 1] = 2.0
    recorder.raises(
        "from-quspin.nonhermitian-component",
        lambda: context.adapter.from_quspin({"x": nonhermitian_component}),
        ValueError,
    )
    nonfinite_constant = z.copy()
    nonfinite_constant[0, 0] = np.inf
    recorder.raises(
        "from-quspin.nonfinite-constant",
        lambda: context.adapter.from_quspin({"x": x}, constant=nonfinite_constant),
        ValueError,
    )
    nonhermitian_constant = z.copy()
    nonhermitian_constant[0, 1] = 0.2
    recorder.raises(
        "from-quspin.nonhermitian-constant",
        lambda: context.adapter.from_quspin({"x": x}, constant=nonhermitian_constant),
        ValueError,
    )
    return recorder.result()


def _case_eigensystem(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("math.eigensystem")
    basis = _hermitian_basis(3, np)
    x0 = np.asarray([-1.2, 0.3, 1.7, 0.21, -0.13, 0.17, 0.08, -0.09, 0.14])
    probes = np.asarray(
        [
            np.diag([0.7, -0.2, 0.4]),
            [[0.0, 0.2 + 0.1j, -0.1j], [0.2 - 0.1j, 0.1, 0.05], [0.1j, 0.05, -0.3]],
        ],
        dtype=np.complex128,
    )

    def features(values: Any, vectors: Any, xp: Any) -> Any:
        result = [values]
        for probe in probes:
            probe_array = xp.asarray(probe)
            result.append(
                xp.real(
                    xp.einsum(
                        "in,ij,jn->n", xp.conj(vectors), probe_array, vectors
                    )
                )
            )
        return xp.concatenate(result)

    def candidate(x: Any) -> Any:
        matrix = _hermitian_from_real(x, basis, jnp)
        values, vectors = context.adapter.eigensystem(matrix)
        return features(values, vectors, jnp)

    def reference(x: Any) -> Any:
        matrix = _hermitian_from_real(np.asarray(x), basis, np)
        values, vectors = np.linalg.eigh(matrix)
        return features(values, vectors, np)

    check_value_jvp_vjp(
        recorder,
        "eigensystem.gauge-invariant",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"matrix": (0, 9)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    matrix = _hermitian_from_real(x0, basis, np)
    values, vectors = context.adapter.eigensystem(matrix)
    values_np, vectors_np = np.asarray(values), np.asarray(vectors)
    recorder.predicate(
        "eigensystem.complex-simple-value-dtype",
        values_np.dtype == np.dtype(np.float64),
        "complex128 Hermitian input returns float64 eigenvalues",
    )
    recorder.predicate(
        "eigensystem.complex-simple-vector-dtype",
        vectors_np.dtype == np.dtype(np.complex128),
        "complex128 Hermitian input returns complex128 eigenvectors",
    )
    recorder.compare(
        "eigensystem.residual",
        matrix @ vectors_np,
        vectors_np * values_np[np.newaxis, :],
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.compare(
        "eigensystem.orthonormality",
        vectors_np.conj().T @ vectors_np,
        np.eye(3),
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "eigensystem.ascending-simple",
        bool(np.all(np.diff(values_np) > 0.1)),
        "reference case has an ascending well-separated simple spectrum",
    )
    observed_energy_jacobian = np.asarray(
        jax.jacfwd(
            lambda x: context.adapter.eigensystem(
                _hermitian_from_real(x, basis, jnp)
            )[0]
        )(jnp.asarray(x0))
    )
    expected_energy_jacobian = np.asarray(
        [
            [np.real(np.vdot(vectors_np[:, level], item @ vectors_np[:, level])) for item in basis]
            for level in range(3)
        ]
    )
    recorder.compare(
        "eigensystem.hellmann-feynman",
        observed_energy_jacobian,
        expected_energy_jacobian,
        np=np,
        rtol=2e-10,
        atol=2e-11,
    )
    degenerate_values, degenerate_vectors = context.adapter.eigensystem(np.eye(2))
    recorder.compare(
        "eigensystem.degenerate-value",
        degenerate_values,
        np.ones(2),
        np=np,
        rtol=0.0,
        atol=0.0,
    )
    recorder.predicate(
        "eigensystem.degenerate-vector-shape",
        tuple(np.asarray(degenerate_vectors).shape) == (2, 2),
        "value path remains defined at degeneracy; no derivative is asserted",
    )
    recorder.predicate(
        "eigensystem.degenerate-value-dtype",
        np.asarray(degenerate_values).dtype == np.dtype(np.float64),
        "the real degenerate stratum returns float64 eigenvalues",
    )
    recorder.predicate(
        "eigensystem.degenerate-vector-dtype",
        np.asarray(degenerate_vectors).dtype == np.dtype(np.float64),
        "the real degenerate stratum returns float64 eigenvectors",
    )
    recorder.raises(
        "eigensystem.nonsquare",
        lambda: context.adapter.eigensystem(np.zeros((2, 3))),
        ValueError,
    )
    nonfinite_matrix = np.eye(2, dtype=np.complex128)
    nonfinite_matrix[0, 0] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "eigensystem.nonfinite",
        lambda: context.adapter.eigensystem(nonfinite_matrix),
        np=np,
    )
    return recorder.result()


def _case_expectation(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.expectation")
    state = np.asarray([0.8 + 0.2j, -0.35 + 0.6j])
    operator = np.asarray(
        [[0.7 + 0.1j, -0.2 + 0.4j], [0.3 - 0.15j, -0.5 + 0.2j]]
    )
    x0 = np.concatenate((_complex_to_real(state, np), _complex_to_real(operator, np)))

    def pure_unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        return (
            _complex_from_real(x[:4], (2,), xp),
            _complex_from_real(x[4:], (2, 2), xp),
        )

    def pure_candidate(x: Any) -> Any:
        vector, observable = pure_unpack(x, jnp)
        return context.adapter.expectation(vector, observable)

    def pure_reference(x: Any) -> Any:
        vector, observable = pure_unpack(np.asarray(x), np)
        return np.vdot(vector, observable @ vector)

    check_value_jvp_vjp(
        recorder,
        "expectation.pure",
        pure_candidate,
        pure_reference,
        x0,
        active_coordinate_blocks={"state_or_density": (0, 4), "operator": (4, 12)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "expectation.pure-output-dtype",
        np.asarray(pure_candidate(jnp.asarray(x0))).dtype
        == np.dtype(np.complex128),
        "the pure-complex stratum returns complex128",
    )

    density = np.asarray(
        [[0.6 + 0.05j, 0.1 + 0.2j], [-0.05 + 0.1j, 0.4 - 0.02j]]
    )
    x_density = np.concatenate(
        (_complex_to_real(density, np), _complex_to_real(operator, np))
    )

    def density_unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        return (
            _complex_from_real(x[:8], (2, 2), xp),
            _complex_from_real(x[8:], (2, 2), xp),
        )

    def density_candidate(x: Any) -> Any:
        rho, observable = density_unpack(x, jnp)
        return context.adapter.expectation(rho, observable)

    def density_reference(x: Any) -> Any:
        rho, observable = density_unpack(np.asarray(x), np)
        return np.trace(rho @ observable)

    check_value_jvp_vjp(
        recorder,
        "expectation.density",
        density_candidate,
        density_reference,
        x_density,
        active_coordinate_blocks={"state_or_density": (0, 8), "operator": (8, 16)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "expectation.density-output-dtype",
        np.asarray(density_candidate(jnp.asarray(x_density))).dtype
        == np.dtype(np.complex128),
        "the density-complex stratum returns complex128",
    )
    recorder.raises(
        "expectation.wrong-vector-length",
        lambda: context.adapter.expectation(np.ones(3), np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "expectation.wrong-density-dimension",
        lambda: context.adapter.expectation(np.eye(3), np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "expectation.nonsquare-operator",
        lambda: context.adapter.expectation(state, np.zeros((2, 3))),
        ValueError,
    )
    recorder.raises(
        "expectation.bad-state-shape",
        lambda: context.adapter.expectation(np.zeros((2, 1)), np.eye(2)),
        ValueError,
    )
    return recorder.result()


def _case_variance(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.variance")
    basis = _hermitian_basis(2, np)
    state = np.asarray([0.72 + 0.18j, -0.31 + 0.57j])
    operator_coordinates = np.asarray([0.4, -0.6, 0.2, -0.15])
    x0 = np.concatenate((_complex_to_real(state, np), operator_coordinates))

    def pure_unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        vector = _normalise(_complex_from_real(x[:4], (2,), xp), xp)
        observable = _hermitian_from_real(x[4:], basis, xp)
        return vector, observable

    def pure_candidate(x: Any) -> Any:
        vector, observable = pure_unpack(x, jnp)
        return context.adapter.variance(vector, observable)

    def pure_reference(x: Any) -> Any:
        vector, observable = pure_unpack(np.asarray(x), np)
        first = np.vdot(vector, observable @ vector)
        second = np.vdot(vector, observable @ observable @ vector)
        return second - first * first

    check_value_jvp_vjp(
        recorder,
        "variance.normalized-pure",
        pure_candidate,
        pure_reference,
        x0,
        active_coordinate_blocks={"state_or_density": (0, 4), "operator": (4, 8)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "variance.normalized-pure-output-dtype",
        np.asarray(pure_candidate(jnp.asarray(x0))).dtype
        == np.dtype(np.complex128),
        "the normalized-pure stratum returns complex128",
    )

    sigma_x = np.asarray([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    sigma_y = np.asarray([[0.0, -1j], [1j, 0.0]], dtype=np.complex128)
    sigma_z = np.diag([1.0, -1.0]).astype(np.complex128)
    bloch_basis = np.stack((sigma_x, sigma_y, sigma_z))
    x_density = np.concatenate(
        (np.asarray([0.21, -0.17, 0.31]), operator_coordinates)
    )

    def density_unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        rho = 0.5 * (
            xp.eye(2, dtype=xp.complex128)
            + xp.tensordot(x[:3], xp.asarray(bloch_basis), axes=1)
        )
        observable = _hermitian_from_real(x[3:], basis, xp)
        return rho, observable

    def density_candidate(x: Any) -> Any:
        rho, observable = density_unpack(x, jnp)
        return context.adapter.variance(rho, observable)

    def density_reference(x: Any) -> Any:
        rho, observable = density_unpack(np.asarray(x), np)
        first = np.trace(rho @ observable)
        second = np.trace(rho @ observable @ observable)
        return second - first * first

    check_value_jvp_vjp(
        recorder,
        "variance.unit-trace-density",
        density_candidate,
        density_reference,
        x_density,
        active_coordinate_blocks={"state_or_density": (0, 3), "operator": (3, 7)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "variance.unit-trace-density-output-dtype",
        np.asarray(density_candidate(jnp.asarray(x_density))).dtype
        == np.dtype(np.complex128),
        "the unit-trace-density stratum returns complex128",
    )
    raw_operator = np.asarray(
        [[0.2 + 0.1j, -0.4 + 0.3j], [0.15 - 0.2j, -0.1 + 0.25j]],
        dtype=np.complex128,
    )
    x_raw = np.concatenate(
        (_complex_to_real(state, np), _complex_to_real(raw_operator, np))
    )

    def raw_unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        vector = _normalise(_complex_from_real(x[:4], (2,), xp), xp)
        observable = _complex_from_real(x[4:12], (2, 2), xp)
        return vector, observable

    def raw_candidate(x: Any) -> Any:
        vector, observable = raw_unpack(x, jnp)
        return context.adapter.variance(vector, observable)

    def raw_reference(x: Any) -> Any:
        vector, observable = raw_unpack(np.asarray(x), np)
        first = np.vdot(vector, observable @ vector)
        second = np.vdot(vector, observable @ observable @ vector)
        return second - first * first

    check_value_jvp_vjp(
        recorder,
        "variance.raw-complex-operator",
        raw_candidate,
        raw_reference,
        x_raw,
        active_coordinate_blocks={"state_or_density": (0, 4), "operator": (4, 12)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "variance.raw-complex-operator-output-dtype",
        np.asarray(raw_candidate(jnp.asarray(x_raw))).dtype
        == np.dtype(np.complex128),
        "the raw-complex-operator stratum returns complex128",
    )
    recorder.raises(
        "variance.wrong-vector-length",
        lambda: context.adapter.variance(np.ones(3), np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "variance.wrong-density-dimension",
        lambda: context.adapter.variance(np.eye(3), np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "variance.bad-state-shape",
        lambda: context.adapter.variance(np.zeros((2, 1)), np.eye(2)),
        ValueError,
    )
    recorder.raises(
        "variance.nonsquare-operator",
        lambda: context.adapter.variance(np.ones(2), np.zeros((2, 3))),
        ValueError,
    )
    return recorder.result()


def _case_fidelity(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("math.fidelity")
    state = np.asarray([0.8 + 0.2j, -0.35 + 0.6j, 0.17 - 0.4j])
    target = np.asarray([-0.1 + 0.7j, 0.55 - 0.2j, 0.31 + 0.05j])
    x0 = np.concatenate((_complex_to_real(state, np), _complex_to_real(target, np)))

    def unpack(x: Any, xp: Any) -> tuple[Any, Any]:
        return (
            _complex_from_real(x[:6], (3,), xp),
            _complex_from_real(x[6:], (3,), xp),
        )

    def candidate(x: Any) -> Any:
        vector, goal = unpack(x, jnp)
        return context.adapter.fidelity(vector, goal)

    def reference(x: Any) -> Any:
        vector, goal = unpack(np.asarray(x), np)
        numerator = abs(np.vdot(goal, vector)) ** 2
        denominator = np.real(np.vdot(vector, vector)) * np.real(
            np.vdot(goal, goal)
        )
        return numerator / denominator

    check_value_jvp_vjp(
        recorder,
        "fidelity.complex",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"state": (0, 6), "target": (6, 12)},
        scalar_output=True,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "fidelity.complex-nonorthogonal-output-dtype",
        np.asarray(candidate(jnp.asarray(x0))).dtype == np.dtype(np.float64),
        "the complex-nonorthogonal stratum returns float64",
    )
    base_value = context.adapter.fidelity(state, target)
    recorder.compare(
        "fidelity.phase-scale-invariance",
        context.adapter.fidelity(2.3j * state, -0.7 * target),
        base_value,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    zero_value = context.adapter.fidelity(np.zeros(3), target)
    zero_jit = jax.jit(lambda value: context.adapter.fidelity(value, jnp.asarray(target)))(
        jnp.zeros(3)
    )
    recorder.predicate(
        "fidelity.zero-norm-nan",
        bool(np.isnan(np.asarray(zero_value))) and bool(np.isnan(np.asarray(zero_jit))),
        "zero-norm input returns NaN in eager and compiled execution",
    )
    zero_target = context.adapter.fidelity(state, np.zeros(3))
    zero_target_jit = jax.jit(
        lambda value: context.adapter.fidelity(jnp.asarray(state), value)
    )(jnp.zeros(3))
    recorder.predicate(
        "fidelity.zero-target-nan",
        bool(np.isnan(np.asarray(zero_target)))
        and bool(np.isnan(np.asarray(zero_target_jit))),
        "zero-norm target returns NaN in eager and compiled execution",
    )
    nonfinite_state = state.copy()
    nonfinite_state[0] = np.nan
    nonfinite_target = target.copy()
    nonfinite_target[1] = np.inf
    recorder.predicate(
        "fidelity.nonfinite-input-nan",
        bool(np.isnan(np.asarray(context.adapter.fidelity(nonfinite_state, target))))
        and bool(np.isnan(np.asarray(context.adapter.fidelity(state, nonfinite_target)))),
        "nonfinite state or target returns NaN",
    )
    recorder.raises(
        "fidelity.mismatched-shape",
        lambda: context.adapter.fidelity(np.ones(2), np.ones(3)),
        ValueError,
    )
    recorder.raises(
        "fidelity.nonvector",
        lambda: context.adapter.fidelity(np.eye(2), np.eye(2)),
        ValueError,
    )
    return recorder.result()


def _partial_trace_reference(
    state: Any, subsystem: Sequence[int], dimensions: Sequence[int], np: Any
) -> Any:
    vector = np.asarray(state)
    vector = vector / np.linalg.norm(vector)
    subsystem_tuple = tuple(subsystem)
    complement = tuple(
        index for index in range(len(dimensions)) if index not in subsystem_tuple
    )
    tensor = vector.reshape(tuple(dimensions))
    tensor = np.transpose(tensor, subsystem_tuple + complement)
    left = math.prod(dimensions[index] for index in subsystem_tuple)
    matrix = tensor.reshape((left, vector.size // left))
    return matrix @ matrix.conj().T


def _case_reduced_density(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("math.reduced-density")
    state = np.asarray(
        [
            0.5 + 0.1j,
            -0.2 + 0.3j,
            0.4 - 0.25j,
            0.15 + 0.35j,
            -0.31 - 0.12j,
            0.22 + 0.27j,
        ]
    )
    x0 = _complex_to_real(state, np)

    def candidate(x: Any) -> Any:
        vector = _complex_from_real(x, (6,), jnp)
        return context.adapter.reduced_density_matrix(vector, (1,), (2, 3))

    def reference(x: Any) -> Any:
        vector = _complex_from_real(np.asarray(x), (6,), np)
        return _partial_trace_reference(vector, (1,), (2, 3), np)

    check_value_jvp_vjp(
        recorder,
        "reduced-density.nonuniform",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"state": (0, 12)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    reduced = np.asarray(candidate(jnp.asarray(x0)))
    recorder.predicate(
        "reduced-density.nonuniform-output-dtype",
        reduced.dtype == np.dtype(np.complex128),
        "the complex derivative fixture returns complex128",
    )
    recorder.compare(
        "reduced-density.trace",
        np.trace(reduced),
        1.0,
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.compare(
        "reduced-density.hermiticity",
        reduced,
        reduced.conj().T,
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )

    reordered_state = np.asarray(
        [
            0.23 + 0.11j,
            -0.17 + 0.31j,
            0.29 - 0.07j,
            0.13 + 0.37j,
            -0.41 - 0.05j,
            0.19 + 0.17j,
            0.07 - 0.27j,
            -0.11 + 0.09j,
            0.33 + 0.21j,
            -0.25 + 0.15j,
            0.05 + 0.43j,
            -0.09 - 0.35j,
        ],
        dtype=np.complex128,
    )
    reordered = np.asarray(
        context.adapter.reduced_density_matrix(
            reordered_state, (2, 0), (2, 3, 2)
        )
    )
    reordered_reference = _partial_trace_reference(
        reordered_state, (2, 0), (2, 3, 2), np
    )
    recorder.compare(
        "reduced-density.reordered-three-factor-value",
        reordered,
        reordered_reference,
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "reduced-density.reordered-three-factor-shape",
        tuple(reordered.shape) == (4, 4),
        "retained subsystem order (2,0) produces a 2*2 by 2*2 matrix",
    )
    recorder.predicate(
        "reduced-density.reordered-three-factor-output-dtype",
        reordered.dtype == np.dtype(np.complex128),
        "the three-factor reordered stratum returns complex128",
    )
    empty = context.adapter.reduced_density_matrix(state, (), (2, 3))
    recorder.compare(
        "reduced-density.empty-subsystem",
        empty,
        np.ones((1, 1)),
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "reduced-density.empty-output-dtype",
        np.asarray(empty).dtype == np.dtype(np.complex128),
        "the empty-subsystem stratum preserves complex128 output dtype",
    )
    zero = context.adapter.reduced_density_matrix(np.zeros(6), (0,), (2, 3))
    zero_jit = jax.jit(
        lambda value: context.adapter.reduced_density_matrix(value, (0,), (2, 3))
    )(jnp.zeros(6))
    recorder.predicate(
        "reduced-density.zero-state-nan",
        bool(np.all(np.isnan(np.asarray(zero))))
        and bool(np.all(np.isnan(np.asarray(zero_jit)))),
        "zero state yields all NaNs in eager and compiled execution",
    )
    recorder.raises(
        "reduced-density.nonvector",
        lambda: context.adapter.reduced_density_matrix(np.zeros((2, 3)), (0,), (2, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.product-mismatch",
        lambda: context.adapter.reduced_density_matrix(state, (0,), (2, 2)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.boolean-dimension",
        lambda: context.adapter.reduced_density_matrix(state, (0,), (2, True)),
        TypeError,
    )
    recorder.raises(
        "reduced-density.empty-dimensions",
        lambda: context.adapter.reduced_density_matrix(state, (), ()),
        ValueError,
    )
    recorder.raises(
        "reduced-density.zero-dimension",
        lambda: context.adapter.reduced_density_matrix(state, (0,), (0, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.negative-dimension",
        lambda: context.adapter.reduced_density_matrix(state, (0,), (-2, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.noninteger-dimension",
        lambda: context.adapter.reduced_density_matrix(state, (0,), (2.0, 3)),
        TypeError,
    )
    recorder.raises(
        "reduced-density.duplicate-subsystem",
        lambda: context.adapter.reduced_density_matrix(state, (0, 0), (2, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.out-of-range",
        lambda: context.adapter.reduced_density_matrix(state, (2,), (2, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.negative-subsystem",
        lambda: context.adapter.reduced_density_matrix(state, (-1,), (2, 3)),
        ValueError,
    )
    recorder.raises(
        "reduced-density.boolean-subsystem",
        lambda: context.adapter.reduced_density_matrix(state, (True,), (2, 3)),
        TypeError,
    )
    recorder.raises(
        "reduced-density.noninteger-subsystem",
        lambda: context.adapter.reduced_density_matrix(state, (0.0,), (2, 3)),
        TypeError,
    )
    return recorder.result()


def _entropy_reference(
    state: Any,
    subsystem: Sequence[int],
    dimensions: Sequence[int],
    truncation_eps: float,
    np: Any,
) -> Any:
    reduced = _partial_trace_reference(state, subsystem, dimensions, np)
    probabilities = np.linalg.eigvalsh(reduced)
    retained = probabilities > truncation_eps
    return -np.sum(probabilities[retained] * np.log(probabilities[retained]))


def _case_entanglement_entropy(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("math.entanglement-entropy")
    state = np.asarray([0.75 + 0.1j, 0.2 - 0.1j, -0.1 + 0.25j, 0.55 - 0.2j])
    x0 = _complex_to_real(state, np)
    threshold = 1e-8

    def candidate(x: Any) -> Any:
        vector = _complex_from_real(x, (4,), jnp)
        return context.adapter.entanglement_entropy(
            vector, (0,), (2, 2), truncation_eps=threshold
        )

    def reference(x: Any) -> Any:
        vector = _complex_from_real(np.asarray(x), (4,), np)
        return _entropy_reference(vector, (0,), (2, 2), threshold, np)

    check_value_jvp_vjp(
        recorder,
        "entropy.full-rank",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"state": (0, 8)},
        scalar_output=True,
        **context.derivative_arguments(),
    )
    recorder.predicate(
        "entropy.full-rank-output-dtype",
        np.asarray(candidate(jnp.asarray(x0))).dtype == np.dtype(np.float64),
        "the full-rank-two-qubit stratum returns float64",
    )
    probabilities = np.linalg.eigvalsh(
        _partial_trace_reference(state, (0,), (2, 2), np)
    )
    recorder.predicate(
        "entropy.smooth-domain",
        bool(np.min(np.abs(probabilities - threshold)) > 1e-3)
        and bool(np.min(probabilities) > 1e-3),
        "derivative fixture is full-rank and separated from the threshold",
    )

    product = jnp.asarray([1.0, 0.0, 0.0, 0.0])
    product_value = context.adapter.entanglement_entropy(product, (0,), (2, 2))
    product_gradient = jax.grad(
        lambda raw: context.adapter.entanglement_entropy(raw, (0,), (2, 2))
    )(product)
    product_jit_gradient = jax.jit(
        jax.grad(
            lambda raw: context.adapter.entanglement_entropy(raw, (0,), (2, 2))
        )
    )(product)
    recorder.compare(
        "entropy.rank-deficient-value",
        product_value,
        0.0,
        np=np,
        rtol=0.0,
        atol=2e-12,
    )
    recorder.predicate(
        "entropy.rank-deficient-output-dtype",
        np.asarray(product_value).dtype == np.dtype(np.float64),
        "the rank-deficient stratum returns float64",
    )
    zero_eps_value = context.adapter.entanglement_entropy(
        product, (0,), (2, 2), truncation_eps=0.0
    )
    recorder.compare(
        "entropy.zero-eps-zero-weight-value",
        zero_eps_value,
        0.0,
        np=np,
        rtol=0.0,
        atol=2e-12,
    )
    recorder.predicate(
        "entropy.rank-deficient-finite-gradient",
        bool(np.all(np.isfinite(np.asarray(product_gradient))))
        and bool(np.all(np.isfinite(np.asarray(product_jit_gradient)))),
        "discarded zero-weight branch has a finite eager and compiled state gradient",
    )

    # Equal unnormalised amplitudes give two exactly representable 0.5 Schmidt
    # weights after division by the exact norm-squared 2.  This probes equality
    # itself instead of landing on an implementation-dependent rounded side.
    threshold_state = np.asarray([1.0, 0.0, 0.0, 1.0])
    threshold_value = context.adapter.entanglement_entropy(
        threshold_state, (0,), (2, 2), truncation_eps=0.5
    )
    recorder.compare(
        "entropy.strict-threshold-value",
        threshold_value,
        0.0,
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "entropy.strict-threshold-output-dtype",
        np.asarray(threshold_value).dtype == np.dtype(np.float64),
        "the strict-threshold stratum returns float64",
    )
    invalid = context.adapter.entanglement_entropy(
        state, (0,), (2, 2), truncation_eps=-1e-3
    )
    invalid_jit = jax.jit(
        lambda eps: context.adapter.entanglement_entropy(
            jnp.asarray(state), (0,), (2, 2), truncation_eps=eps
        )
    )(jnp.asarray(-1e-3))
    recorder.predicate(
        "entropy.invalid-threshold-nan",
        bool(np.isnan(np.asarray(invalid))) and bool(np.isnan(np.asarray(invalid_jit))),
        "negative threshold yields NaN in eager and compiled execution",
    )
    nan_threshold = context.adapter.entanglement_entropy(
        state, (0,), (2, 2), truncation_eps=np.nan
    )
    infinite_threshold_jit = jax.jit(
        lambda eps: context.adapter.entanglement_entropy(
            jnp.asarray(state), (0,), (2, 2), truncation_eps=eps
        )
    )(jnp.asarray(np.inf))
    recorder.predicate(
        "entropy.nonfinite-threshold-nan",
        bool(np.isnan(np.asarray(nan_threshold)))
        and bool(np.isnan(np.asarray(infinite_threshold_jit))),
        "nonfinite threshold yields NaN in eager and compiled execution",
    )
    recorder.raises(
        "entropy.nonscalar-threshold",
        lambda: context.adapter.entanglement_entropy(
            state, (0,), (2, 2), truncation_eps=np.asarray([1e-12])
        ),
        ValueError,
    )
    zero = context.adapter.entanglement_entropy(np.zeros(4), (0,), (2, 2))
    recorder.predicate(
        "entropy.zero-state-nan",
        bool(np.isnan(np.asarray(zero))),
        "zero state has undefined entropy and returns NaN",
    )
    recorder.raises(
        "entropy.invalid-dimensions",
        lambda: context.adapter.entanglement_entropy(state, (0,), (2, 0)),
        ValueError,
    )
    recorder.raises(
        "entropy.invalid-subsystem",
        lambda: context.adapter.entanglement_entropy(state, (True,), (2, 2)),
        TypeError,
    )
    return recorder.result()


def _case_thermal_expectation(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.thermal-expectation")
    basis = _hermitian_basis(2, np)
    h_coordinates = np.asarray([-0.7, 0.9, 0.22, -0.17])
    o_coordinates = np.asarray([0.4, -0.2, -0.31, 0.11])
    beta = 0.73
    x0 = np.concatenate((h_coordinates, o_coordinates, np.asarray([beta])))

    def unpack(x: Any, xp: Any) -> tuple[Any, Any, Any]:
        return (
            _hermitian_from_real(x[:4], basis, xp),
            _hermitian_from_real(x[4:8], basis, xp),
            x[8],
        )

    def candidate(x: Any) -> Any:
        matrix, observable, inverse_temperature = unpack(x, jnp)
        return context.adapter.thermal_expectation(
            matrix, observable, inverse_temperature
        )

    def reference(x: Any) -> Any:
        matrix, observable, inverse_temperature = unpack(np.asarray(x), np)
        boltzmann = context.scipy_linalg.expm(-inverse_temperature * matrix)
        return np.trace(boltzmann @ observable) / np.trace(boltzmann)

    def eigenbasis_reference(matrix: Any, observable: Any, inverse_temperature: Any) -> Any:
        eigenvalues, eigenvectors = np.linalg.eigh(np.asarray(matrix))
        weights = np.exp(-float(inverse_temperature) * eigenvalues)
        diagonal_observable = np.diag(
            eigenvectors.conj().T @ np.asarray(observable) @ eigenvectors
        )
        return np.dot(weights, diagonal_observable) / np.sum(weights)

    check_value_jvp_vjp(
        recorder,
        "thermal.complex-hermitian",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"matrix": (0, 4), "operator": (4, 8), "beta": (8, 9)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    hermitian_matrix, hermitian_observable, hermitian_beta = unpack(x0, np)
    hermitian_candidate_value = np.asarray(candidate(jnp.asarray(x0)))
    recorder.compare(
        "thermal.complex-hermitian.numpy-eigenbasis-reference",
        hermitian_candidate_value,
        eigenbasis_reference(
            hermitian_matrix, hermitian_observable, hermitian_beta
        ),
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "thermal.complex-hermitian-output-dtype",
        hermitian_candidate_value.dtype == np.dtype(np.complex128),
        "the complex-Hermitian stratum returns complex128",
    )
    general_operator = np.asarray(
        [[0.4 + 0.15j, -0.3 + 0.2j], [0.1 - 0.4j, -0.2 + 0.05j]],
        dtype=np.complex128,
    )
    x_general = np.concatenate(
        (
            h_coordinates,
            _complex_to_real(general_operator, np),
            np.asarray([beta]),
        )
    )

    def general_unpack(x: Any, xp: Any) -> tuple[Any, Any, Any]:
        return (
            _hermitian_from_real(x[:4], basis, xp),
            _complex_from_real(x[4:12], (2, 2), xp),
            x[12],
        )

    def general_candidate(x: Any) -> Any:
        matrix, observable, inverse_temperature = general_unpack(x, jnp)
        return context.adapter.thermal_expectation(
            matrix, observable, inverse_temperature
        )

    def general_reference(x: Any) -> Any:
        matrix, observable, inverse_temperature = general_unpack(np.asarray(x), np)
        boltzmann = context.scipy_linalg.expm(-inverse_temperature * matrix)
        return np.trace(boltzmann @ observable) / np.trace(boltzmann)

    check_value_jvp_vjp(
        recorder,
        "thermal.general-complex-operator",
        general_candidate,
        general_reference,
        x_general,
        active_coordinate_blocks={"matrix": (0, 4), "operator": (4, 12), "beta": (12, 13)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    general_matrix, general_observable_value, general_beta = general_unpack(
        x_general, np
    )
    general_candidate_value = np.asarray(general_candidate(jnp.asarray(x_general)))
    recorder.compare(
        "thermal.general-complex-operator.numpy-eigenbasis-reference",
        general_candidate_value,
        eigenbasis_reference(
            general_matrix, general_observable_value, general_beta
        ),
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "thermal.general-complex-operator-output-dtype",
        general_candidate_value.dtype == np.dtype(np.complex128),
        "the general-complex-operator stratum returns complex128",
    )
    hamiltonian = _hermitian_from_real(h_coordinates, basis, np)
    observable = _hermitian_from_real(o_coordinates, basis, np)
    negative = context.adapter.thermal_expectation(hamiltonian, observable, -0.61)
    negative_expected = reference(
        np.concatenate((h_coordinates, o_coordinates, np.asarray([-0.61])))
    )
    recorder.compare(
        "thermal.negative-beta",
        negative,
        negative_expected,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.predicate(
        "thermal.negative-beta-output-dtype",
        np.asarray(negative).dtype == np.dtype(np.complex128),
        "the negative-beta stratum returns complex128",
    )
    recorder.compare(
        "thermal.beta-zero",
        context.adapter.thermal_expectation(hamiltonian, observable, 0.0),
        np.trace(observable) / 2.0,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    recorder.raises(
        "thermal.shape-mismatch",
        lambda: context.adapter.thermal_expectation(np.eye(2), np.eye(3), 0.4),
        ValueError,
    )
    recorder.raises(
        "thermal.nonsquare-hamiltonian",
        lambda: context.adapter.thermal_expectation(
            np.zeros((2, 3)), np.eye(2), 0.4
        ),
        ValueError,
    )
    recorder.raises(
        "thermal.nonsquare-operator",
        lambda: context.adapter.thermal_expectation(
            np.eye(2), np.zeros((2, 3)), 0.4
        ),
        ValueError,
    )
    recorder.raises(
        "thermal.complex-beta",
        lambda: context.adapter.thermal_expectation(np.eye(2), np.eye(2), 0.4j),
        TypeError,
    )
    recorder.raises(
        "thermal.nonscalar-beta",
        lambda: context.adapter.thermal_expectation(np.eye(2), np.eye(2), [0.4]),
        ValueError,
    )
    nonfinite_hamiltonian = np.eye(2)
    nonfinite_hamiltonian[0, 0] = np.nan
    nonfinite_operator = np.eye(2)
    nonfinite_operator[0, 0] = np.inf
    recorder.rejects_or_returns_nonfinite(
        "thermal.nonfinite-hamiltonian",
        lambda: context.adapter.thermal_expectation(
            nonfinite_hamiltonian, np.eye(2), 0.4
        ),
        np=np,
    )
    recorder.rejects_or_returns_nonfinite(
        "thermal.nonfinite-operator",
        lambda: context.adapter.thermal_expectation(
            np.eye(2), nonfinite_operator, 0.4
        ),
        np=np,
    )
    recorder.rejects_or_returns_nonfinite(
        "thermal.nonfinite-beta",
        lambda: context.adapter.thermal_expectation(np.eye(2), np.eye(2), np.nan),
        np=np,
    )
    return recorder.result()


def _case_evolve(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.evolve")
    basis = _hermitian_basis(2, np)
    h_coordinates = np.asarray([-0.8, 0.65, 0.24, -0.19])
    state = np.asarray([0.73 + 0.2j, -0.31 + 0.54j])
    times = np.asarray([0.37, -0.21, 0.0])
    x0 = np.concatenate(
        (h_coordinates, _complex_to_real(state, np), times)
    )

    def unpack(x: Any, xp: Any) -> tuple[Any, Any, Any]:
        return (
            _hermitian_from_real(x[:4], basis, xp),
            _complex_from_real(x[4:8], (2,), xp),
            x[8:11],
        )

    def candidate(x: Any) -> Any:
        matrix, vector, offsets = unpack(x, jnp)
        return context.adapter.evolve(matrix, vector, offsets)

    def reference(x: Any) -> Any:
        matrix, vector, offsets = unpack(np.asarray(x), np)
        return np.stack(
            [context.scipy_linalg.expm((-1j * value) * matrix) @ vector for value in offsets]
        )

    check_value_jvp_vjp(
        recorder,
        "evolve.unsorted-signed",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"matrix": (0, 4), "state": (4, 8), "times": (8, 11)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    trajectory = np.asarray(candidate(jnp.asarray(x0)))
    recorder.compare(
        "evolve.norm-conservation",
        np.sum(np.abs(trajectory) ** 2, axis=1),
        np.full(3, np.sum(np.abs(state) ** 2)),
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    recorder.predicate(
        "evolve.shape-dtype",
        trajectory.shape == (3, 2) and trajectory.dtype == np.dtype(np.complex128),
        "trajectory has (times,N) shape and complex128 dtype",
    )
    recorder.raises(
        "evolve.nonsquare-matrix",
        lambda: context.adapter.evolve(np.zeros((2, 3)), state, times),
        ValueError,
    )
    recorder.raises(
        "evolve.wrong-state",
        lambda: context.adapter.evolve(np.eye(2), np.ones(3), times),
        ValueError,
    )
    recorder.raises(
        "evolve.complex-times",
        lambda: context.adapter.evolve(np.eye(2), state, np.asarray([0.2j])),
        TypeError,
    )
    recorder.raises(
        "evolve.times-rank",
        lambda: context.adapter.evolve(np.eye(2), state, np.zeros((2, 1))),
        ValueError,
    )
    nonfinite_matrix = np.eye(2, dtype=np.complex128)
    nonfinite_matrix[0, 0] = np.nan
    nonfinite_state = state.copy()
    nonfinite_state[0] = np.inf
    recorder.rejects_or_returns_nonfinite(
        "evolve.nonfinite-matrix",
        lambda: context.adapter.evolve(nonfinite_matrix, state, times),
        np=np,
    )
    recorder.rejects_or_returns_nonfinite(
        "evolve.nonfinite-state",
        lambda: context.adapter.evolve(np.eye(2), nonfinite_state, times),
        np=np,
    )
    recorder.rejects_or_returns_nonfinite(
        "evolve.nonfinite-times",
        lambda: context.adapter.evolve(np.eye(2), state, np.asarray([np.nan])),
        np=np,
    )
    return recorder.result()


def _piecewise_reference(
    terms: Any,
    constant: Any,
    controls: Any,
    state: Any,
    durations: Any,
    *,
    return_trajectory: bool,
    np: Any,
    scipy_linalg: Any,
) -> Any:
    controls_array = np.asarray(controls)
    durations_array = np.asarray(durations)
    if durations_array.ndim == 0:
        durations_array = np.full(controls_array.shape[0], durations_array)
    current = np.asarray(state)
    states = [current]
    for control, duration in zip(controls_array, durations_array):
        hamiltonian = constant + np.tensordot(control, terms, axes=1)
        current = scipy_linalg.expm((-1j * duration) * hamiltonian) @ current
        states.append(current)
    return np.stack(states) if return_trajectory else current


def _case_piecewise_evolve(context: ScientificContext) -> dict[str, Any]:
    np, jnp = context.np, context.jnp
    recorder = CaseRecorder("math.piecewise-evolve")
    sigma_x = np.asarray([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    sigma_y = np.asarray([[0.0, -1j], [1j, 0.0]], dtype=np.complex128)
    sigma_z = np.diag([1.0, -1.0]).astype(np.complex128)
    terms = np.stack((sigma_x, sigma_z))
    constant = 0.13 * sigma_y
    family = context.adapter.operator_family(
        terms, constant=constant, names=("drive", "detuning")
    )
    controls = np.asarray([[0.31, -0.27], [-0.18, 0.42]])
    state = np.asarray([0.82 + 0.11j, -0.24 + 0.49j])
    durations = np.asarray([0.23, 0.37])
    x0 = np.concatenate(
        (controls.reshape((-1,)), _complex_to_real(state, np), durations)
    )

    def unpack(x: Any, xp: Any) -> tuple[Any, Any, Any]:
        return (
            x[:4].reshape((2, 2)),
            _complex_from_real(x[4:8], (2,), xp),
            x[8:10],
        )

    def candidate(x: Any) -> Any:
        schedule, initial, widths = unpack(x, jnp)
        return context.adapter.piecewise_evolve(
            family,
            schedule,
            initial,
            widths,
            return_trajectory=True,
        )

    def reference(x: Any) -> Any:
        schedule, initial, widths = unpack(np.asarray(x), np)
        return _piecewise_reference(
            terms,
            constant,
            schedule,
            initial,
            widths,
            return_trajectory=True,
            np=np,
            scipy_linalg=context.scipy_linalg,
        )

    check_value_jvp_vjp(
        recorder,
        "piecewise.noncommuting",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"controls": (0, 4), "state": (4, 8), "durations": (8, 10)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    trajectory = np.asarray(candidate(jnp.asarray(x0)))
    recorder.predicate(
        "piecewise.trajectory-shape-dtype",
        trajectory.shape == (3, 2) and trajectory.dtype == np.dtype(np.complex128),
        "trajectory includes the initial state and preserves complex128",
    )
    recorder.compare(
        "piecewise.trajectory-initial",
        trajectory[0],
        state,
        np=np,
        rtol=0.0,
        atol=0.0,
    )
    final_only = context.adapter.piecewise_evolve(
        family, controls, state, durations, return_trajectory=False
    )
    recorder.compare(
        "piecewise.final-selector",
        final_only,
        trajectory[-1],
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )

    signed_durations = np.asarray([0.0, -0.19])
    signed_observed = context.adapter.piecewise_evolve(
        family, controls, state, signed_durations, return_trajectory=True
    )
    signed_expected = _piecewise_reference(
        terms,
        constant,
        controls,
        state,
        signed_durations,
        return_trajectory=True,
        np=np,
        scipy_linalg=context.scipy_linalg,
    )
    recorder.compare(
        "piecewise.zero-negative-durations",
        signed_observed,
        signed_expected,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    scalar_observed = context.adapter.piecewise_evolve(
        family, controls, state, 0.17, return_trajectory=True
    )
    scalar_expected = _piecewise_reference(
        terms,
        constant,
        controls,
        state,
        0.17,
        return_trajectory=True,
        np=np,
        scipy_linalg=context.scipy_linalg,
    )
    recorder.compare(
        "piecewise.scalar-duration",
        scalar_observed,
        scalar_expected,
        np=np,
        rtol=context.value_rtol,
        atol=context.value_atol,
    )
    empty_controls = np.empty((0, 2), dtype=np.float64)
    empty_result = context.adapter.piecewise_evolve(
        family, empty_controls, state, np.empty((0,)), return_trajectory=True
    )
    recorder.compare(
        "piecewise.empty-schedule",
        empty_result,
        state[np.newaxis, :],
        np=np,
        rtol=0.0,
        atol=0.0,
    )
    recorder.predicate(
        "piecewise.inverse-zero-empty-output-dtype",
        np.asarray(signed_observed).dtype == np.dtype(np.complex128)
        and np.asarray(scalar_observed).dtype == np.dtype(np.complex128)
        and np.asarray(empty_result).dtype == np.dtype(np.complex128),
        "inverse, zero-duration, scalar-duration, and empty schedules preserve complex128",
    )
    mixed_terms = np.stack(
        (sigma_x.real.astype(np.float32), sigma_z.real.astype(np.float32))
    )
    mixed_family = context.adapter.operator_family(
        mixed_terms, constant=np.zeros((2, 2), dtype=np.float32)
    )
    mixed_controls = jnp.asarray(controls, dtype=jnp.float32)
    mixed_state = jnp.asarray(state, dtype=jnp.complex64)
    mixed_durations = jnp.asarray(durations, dtype=jnp.float64)

    def mixed_value(active_controls: Any) -> Any:
        return context.adapter.piecewise_evolve(
            mixed_family, active_controls, mixed_state, mixed_durations
        )

    mixed_eager = mixed_value(mixed_controls)
    mixed_compiled = context.jax.jit(mixed_value)(mixed_controls)
    mixed_reference = _piecewise_reference(
        mixed_terms.astype(np.complex128),
        np.zeros((2, 2), dtype=np.complex128),
        np.asarray(mixed_controls, dtype=np.float64),
        np.asarray(mixed_state, dtype=np.complex128),
        np.asarray(mixed_durations, dtype=np.float64),
        return_trajectory=False,
        np=np,
        scipy_linalg=context.scipy_linalg,
    )
    recorder.compare(
        "piecewise.mixed-dtype-value",
        mixed_eager,
        mixed_reference,
        np=np,
        rtol=2e-9,
        atol=2e-10,
    )
    recorder.compare(
        "piecewise.mixed-dtype-jit",
        mixed_compiled,
        mixed_eager,
        np=np,
        rtol=0.0,
        atol=2e-11,
    )
    recorder.predicate(
        "piecewise.mixed-dtype-promotion",
        np.asarray(mixed_eager).dtype == np.dtype(np.complex128),
        "float64 durations promote a float32/complex64 schedule to complex128",
    )
    mixed_gradient = context.jax.grad(
        lambda active: jnp.real(mixed_value(active)[0])
    )(mixed_controls)
    mixed_gradient_jit = context.jax.jit(
        context.jax.grad(lambda active: jnp.real(mixed_value(active)[0]))
    )(mixed_controls)
    recorder.compare(
        "piecewise.mixed-dtype-gradient-jit",
        mixed_gradient_jit,
        mixed_gradient,
        np=np,
        rtol=2e-7,
        atol=2e-8,
    )
    recorder.raises(
        "piecewise.non-family",
        lambda: context.adapter.piecewise_evolve(
            object(), controls, state, durations
        ),
        TypeError,
    )
    recorder.raises(
        "piecewise.bad-control-shape",
        lambda: context.adapter.piecewise_evolve(
            family, np.zeros((2, 3)), state, durations
        ),
        ValueError,
    )
    recorder.raises(
        "piecewise.bad-state-shape",
        lambda: context.adapter.piecewise_evolve(
            family, controls, np.ones(3), durations
        ),
        ValueError,
    )
    recorder.raises(
        "piecewise.complex-controls",
        lambda: context.adapter.piecewise_evolve(
            family, controls.astype(np.complex128), state, durations
        ),
        TypeError,
    )
    recorder.raises(
        "piecewise.bad-duration-shape",
        lambda: context.adapter.piecewise_evolve(
            family, controls, state, np.ones(3)
        ),
        ValueError,
    )
    recorder.raises(
        "piecewise.complex-durations",
        lambda: context.adapter.piecewise_evolve(
            family, controls, state, durations.astype(np.complex128)
        ),
        TypeError,
    )
    nonfinite_controls = controls.copy()
    nonfinite_controls[0, 0] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "piecewise.nonfinite-controls",
        lambda: context.adapter.piecewise_evolve(
            family, nonfinite_controls, state, durations
        ),
        np=np,
    )
    recorder.rejects_or_returns_nonfinite(
        "piecewise.nonfinite-durations",
        lambda: context.adapter.piecewise_evolve(
            family, controls, state, np.asarray([0.2, np.inf])
        ),
        np=np,
    )
    nonfinite_state = state.copy()
    nonfinite_state[0] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "piecewise.nonfinite-state",
        lambda: context.adapter.piecewise_evolve(
            family, controls, nonfinite_state, durations
        ),
        np=np,
    )
    return recorder.result()


def _liouvillian_reference(
    hamiltonian: Any, jumps: Any, rates: Any, np: Any
) -> Any:
    dimension = hamiltonian.shape[0]
    identity = np.eye(dimension, dtype=np.complex128)
    generator = -1j * (
        np.kron(hamiltonian, identity) - np.kron(identity, hamiltonian.T)
    )
    for jump, rate in zip(jumps, rates):
        norm = jump.conj().T @ jump
        generator = generator + rate * (
            np.kron(jump, jump.conj())
            - 0.5 * np.kron(norm, identity)
            - 0.5 * np.kron(identity, norm.T)
        )
    return generator


def _lindblad_reference(
    terms: Any,
    constant: Any,
    controls: Any,
    density: Any,
    durations: Any,
    jumps: Any,
    rates: Any,
    *,
    return_trajectory: bool,
    np: Any,
    scipy_linalg: Any,
) -> Any:
    controls_array = np.asarray(controls)
    durations_array = np.asarray(durations)
    if durations_array.ndim == 0:
        durations_array = np.full(controls_array.shape[0], durations_array)
    current = np.asarray(density).reshape((-1,))
    states = [current]
    for control, duration in zip(controls_array, durations_array):
        hamiltonian = constant + np.tensordot(control, terms, axes=1)
        generator = _liouvillian_reference(hamiltonian, jumps, rates, np)
        current = scipy_linalg.expm(duration * generator) @ current
        states.append(current)
    shaped = np.stack(states).reshape((-1, density.shape[0], density.shape[1]))
    return shaped if return_trajectory else shaped[-1]


def _case_lindblad_evolve(context: ScientificContext) -> dict[str, Any]:
    np, jnp, jax = context.np, context.jnp, context.jax
    recorder = CaseRecorder("math.lindblad-evolve")
    sigma_x = np.asarray([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    sigma_z = np.diag([1.0, -1.0]).astype(np.complex128)
    lower = np.asarray([[0.0, 1.0], [0.0, 0.0]], dtype=np.complex128)
    terms = sigma_x[np.newaxis, :, :]
    constant = 0.17 * sigma_z
    family = context.adapter.operator_family(terms, constant=constant, names=("drive",))
    controls = np.asarray([[0.23], [-0.31]])
    state = _normalise(np.asarray([0.8 + 0.1j, -0.2 + 0.45j]), np)
    density = np.outer(state, state.conj())
    durations = np.asarray([0.19, 0.27])
    rates = np.asarray([0.38])
    x0 = np.concatenate(
        (
            controls.reshape((-1,)),
            _complex_to_real(density, np),
            durations,
            rates,
        )
    )

    def unpack(x: Any, xp: Any) -> tuple[Any, Any, Any, Any]:
        return (
            x[:2].reshape((2, 1)),
            _complex_from_real(x[2:10], (2, 2), xp),
            x[10:12],
            x[12:13],
        )

    def candidate(x: Any) -> Any:
        schedule, rho, widths, active_rates = unpack(x, jnp)
        return context.adapter.lindblad_evolve(
            family,
            schedule,
            rho,
            widths,
            jump_operators=(jnp.asarray(lower),),
            rates=active_rates,
            return_trajectory=True,
        )

    def reference(x: Any) -> Any:
        schedule, rho, widths, active_rates = unpack(np.asarray(x), np)
        return _lindblad_reference(
            terms,
            constant,
            schedule,
            rho,
            widths,
            (lower,),
            active_rates,
            return_trajectory=True,
            np=np,
            scipy_linalg=context.scipy_linalg,
        )

    check_value_jvp_vjp(
        recorder,
        "lindblad.driven-damping",
        candidate,
        reference,
        x0,
        active_coordinate_blocks={"controls": (0, 2), "density_matrix": (2, 10), "durations": (10, 12), "rates": (12, 13)},
        scalar_output=False,
        **context.derivative_arguments(),
    )
    trajectory = np.asarray(candidate(jnp.asarray(x0)))
    recorder.predicate(
        "lindblad.trajectory-shape-dtype",
        trajectory.shape == (3, 2, 2)
        and trajectory.dtype == np.dtype(np.complex128),
        "trajectory includes initial density and preserves complex128",
    )
    recorder.compare(
        "lindblad.trace-preservation",
        np.trace(trajectory, axis1=1, axis2=2),
        np.ones(3),
        np=np,
        rtol=2e-10,
        atol=2e-11,
    )
    recorder.compare(
        "lindblad.hermiticity",
        trajectory,
        trajectory.conj().swapaxes(1, 2),
        np=np,
        rtol=2e-10,
        atol=2e-11,
    )
    eigenvalues = np.concatenate([np.linalg.eigvalsh(item) for item in trajectory])
    recorder.predicate(
        "lindblad.positivity",
        bool(np.min(eigenvalues) >= -2e-11),
        "physical fixture remains positive semidefinite",
    )

    zero_family = context.adapter.operator_family(
        np.empty((0, 2, 2), dtype=np.complex128),
        constant=np.zeros((2, 2), dtype=np.complex128),
    )
    excited = np.asarray([[0.0, 0.0], [0.0, 1.0]], dtype=np.complex128)
    analytic_rate = 0.4
    analytic_duration = 0.6
    analytic = context.adapter.lindblad_evolve(
        zero_family,
        np.empty((1, 0)),
        excited,
        analytic_duration,
        jump_operators=(lower,),
        rates=np.asarray([analytic_rate]),
    )
    recorder.compare(
        "lindblad.amplitude-damping-population",
        np.asarray(analytic)[1, 1],
        math.exp(-analytic_rate * analytic_duration),
        np=np,
        rtol=2e-11,
        atol=2e-12,
    )
    analytic_gradient = jax.grad(
        lambda rate: jnp.real(
            context.adapter.lindblad_evolve(
                zero_family,
                jnp.empty((1, 0)),
                jnp.asarray(excited),
                analytic_duration,
                jump_operators=(jnp.asarray(lower),),
                rates=jnp.asarray([rate]),
            )[1, 1]
        )
    )(jnp.asarray(analytic_rate))
    recorder.compare(
        "lindblad.amplitude-damping-gradient",
        analytic_gradient,
        -analytic_duration * math.exp(-analytic_rate * analytic_duration),
        np=np,
        rtol=2e-10,
        atol=2e-11,
    )

    negative_rate = context.adapter.lindblad_evolve(
        family,
        controls,
        density,
        durations,
        jump_operators=(lower,),
        rates=np.asarray([-0.1]),
    )
    negative_duration = context.adapter.lindblad_evolve(
        family,
        controls,
        density,
        np.asarray([0.1, -0.2]),
        jump_operators=(lower,),
        rates=rates,
    )
    infinite_rate_jit = jax.jit(
        lambda rate: context.adapter.lindblad_evolve(
            family,
            jnp.asarray(controls),
            jnp.asarray(density),
            jnp.asarray(durations),
            jump_operators=(jnp.asarray(lower),),
            rates=jnp.asarray([rate]),
        )
    )(jnp.asarray(np.inf))
    nan_rate = context.adapter.lindblad_evolve(
        family,
        controls,
        density,
        durations,
        jump_operators=(lower,),
        rates=np.asarray([np.nan]),
    )
    nan_duration = context.adapter.lindblad_evolve(
        family,
        controls,
        density,
        np.asarray([0.1, np.nan]),
        jump_operators=(lower,),
        rates=rates,
    )
    infinite_duration_jit = jax.jit(
        lambda duration: context.adapter.lindblad_evolve(
            family,
            jnp.asarray(controls),
            jnp.asarray(density),
            jnp.asarray([0.1, duration]),
            jump_operators=(jnp.asarray(lower),),
            rates=jnp.asarray(rates),
        )
    )(jnp.asarray(np.inf))
    recorder.predicate(
        "lindblad.invalid-domain-nan",
        bool(np.all(np.isnan(np.asarray(negative_rate))))
        and bool(np.all(np.isnan(np.asarray(negative_duration))))
        and bool(np.all(np.isnan(np.asarray(infinite_rate_jit))))
        and bool(np.all(np.isnan(np.asarray(nan_rate))))
        and bool(np.all(np.isnan(np.asarray(nan_duration))))
        and bool(np.all(np.isnan(np.asarray(infinite_duration_jit)))),
        "negative/nonfinite rates or durations return all NaNs in eager and JIT",
    )
    recorder.predicate(
        "lindblad.invalid-domain-output-dtype",
        all(
            np.asarray(value).dtype == np.dtype(np.complex128)
            for value in (
                negative_rate,
                negative_duration,
                infinite_rate_jit,
                nan_rate,
                nan_duration,
                infinite_duration_jit,
            )
        ),
        "all invalid-domain eager and JIT branches preserve complex128 output dtype",
    )
    mixed_family = context.adapter.operator_family(
        terms.real.astype(np.float32),
        constant=constant.real.astype(np.float32),
    )
    mixed_controls = jnp.asarray(controls, dtype=jnp.float32)
    mixed_density = jnp.asarray(density, dtype=jnp.complex64)
    mixed_durations = jnp.asarray(durations, dtype=jnp.float64)
    mixed_jump = jnp.asarray(lower, dtype=jnp.complex64)
    mixed_rates = jnp.asarray(rates, dtype=jnp.float32)

    def mixed_value(active_controls: Any) -> Any:
        return context.adapter.lindblad_evolve(
            mixed_family,
            active_controls,
            mixed_density,
            mixed_durations,
            jump_operators=(mixed_jump,),
            rates=mixed_rates,
        )

    mixed_eager = mixed_value(mixed_controls)
    mixed_compiled = jax.jit(mixed_value)(mixed_controls)
    mixed_reference = _lindblad_reference(
        terms.astype(np.complex128),
        constant.astype(np.complex128),
        np.asarray(mixed_controls, dtype=np.float64),
        np.asarray(mixed_density, dtype=np.complex128),
        np.asarray(mixed_durations, dtype=np.float64),
        (np.asarray(mixed_jump, dtype=np.complex128),),
        np.asarray(mixed_rates, dtype=np.float64),
        return_trajectory=False,
        np=np,
        scipy_linalg=context.scipy_linalg,
    )
    recorder.compare(
        "lindblad.mixed-dtype-value",
        mixed_eager,
        mixed_reference,
        np=np,
        rtol=2e-9,
        atol=2e-10,
    )
    recorder.compare(
        "lindblad.mixed-dtype-jit",
        mixed_compiled,
        mixed_eager,
        np=np,
        rtol=0.0,
        atol=2e-11,
    )
    recorder.predicate(
        "lindblad.mixed-dtype-promotion",
        np.asarray(mixed_eager).dtype == np.dtype(np.complex128),
        "float64 durations promote float32/complex64 active arrays to complex128",
    )
    mixed_gradient = jax.grad(
        lambda active: jnp.real(mixed_value(active)[0, 0])
    )(mixed_controls)
    mixed_gradient_jit = jax.jit(
        jax.grad(lambda active: jnp.real(mixed_value(active)[0, 0]))
    )(mixed_controls)
    recorder.compare(
        "lindblad.mixed-dtype-gradient-jit",
        mixed_gradient_jit,
        mixed_gradient,
        np=np,
        rtol=2e-7,
        atol=2e-8,
    )
    recorder.raises(
        "lindblad.bad-density-shape",
        lambda: context.adapter.lindblad_evolve(
            family, controls, np.eye(3), durations, jump_operators=(lower,), rates=rates
        ),
        ValueError,
    )
    recorder.raises(
        "lindblad.non-family",
        lambda: context.adapter.lindblad_evolve(
            object(), controls, density, durations, jump_operators=(lower,), rates=rates
        ),
        TypeError,
    )
    recorder.raises(
        "lindblad.bad-control-shape",
        lambda: context.adapter.lindblad_evolve(
            family,
            np.zeros((2, 2)),
            density,
            durations,
            jump_operators=(lower,),
            rates=rates,
        ),
        ValueError,
    )
    recorder.raises(
        "lindblad.complex-controls",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls.astype(np.complex128),
            density,
            durations,
            jump_operators=(lower,),
            rates=rates,
        ),
        TypeError,
    )
    nonfinite_controls = controls.copy()
    nonfinite_controls[0, 0] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "lindblad.nonfinite-controls",
        lambda: context.adapter.lindblad_evolve(
            family,
            nonfinite_controls,
            density,
            durations,
            jump_operators=(lower,),
            rates=rates,
        ),
        np=np,
    )
    recorder.raises(
        "lindblad.bad-jump-shape",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            durations,
            jump_operators=(np.eye(3),),
            rates=rates,
        ),
        ValueError,
    )
    nonfinite_jump = lower.copy()
    nonfinite_jump[0, 1] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "lindblad.nonfinite-jump",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            durations,
            jump_operators=(nonfinite_jump,),
            rates=rates,
        ),
        np=np,
    )
    recorder.raises(
        "lindblad.bad-rate-count",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            durations,
            jump_operators=(lower,),
            rates=np.asarray([]),
        ),
        ValueError,
    )
    recorder.raises(
        "lindblad.complex-rates",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            durations,
            jump_operators=(lower,),
            rates=np.asarray([0.2j]),
        ),
        TypeError,
    )
    recorder.raises(
        "lindblad.bad-duration-shape",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            np.ones(3),
            jump_operators=(lower,),
            rates=rates,
        ),
        ValueError,
    )
    recorder.raises(
        "lindblad.complex-durations",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            density,
            durations.astype(np.complex128),
            jump_operators=(lower,),
            rates=rates,
        ),
        TypeError,
    )
    nonfinite_density = density.copy()
    nonfinite_density[0, 0] = np.nan
    recorder.rejects_or_returns_nonfinite(
        "lindblad.nonfinite-density",
        lambda: context.adapter.lindblad_evolve(
            family,
            controls,
            nonfinite_density,
            durations,
            jump_operators=(lower,),
            rates=rates,
        ),
        np=np,
    )
    return recorder.result()


CASE_FUNCTIONS: dict[str, Callable[[ScientificContext], dict[str, Any]]] = {
    "api.version": _case_version,
    "api.operator-family": _case_operator_family,
    "math.matrix": _case_matrix,
    "math.matvec": _case_matvec,
    "host.from-quspin": _case_from_quspin,
    "math.eigensystem": _case_eigensystem,
    "math.expectation": _case_expectation,
    "math.variance": _case_variance,
    "math.fidelity": _case_fidelity,
    "math.reduced-density": _case_reduced_density,
    "math.entanglement-entropy": _case_entanglement_entropy,
    "math.thermal-expectation": _case_thermal_expectation,
    "math.evolve": _case_evolve,
    "math.piecewise-evolve": _case_piecewise_evolve,
    "math.lindblad-evolve": _case_lindblad_evolve,
}


def _failed_case(
    case_id: str, exc: BaseException, planned_check_ids: Sequence[str]
) -> dict[str, Any]:
    """Represent a Candidate case exception over its full predeclared manifest."""

    message = re.sub(
        r"(^|[\s=:\"'({\[])" r"/(?!/)[^\s,;)\]}\"']+",
        r"\1<local-path>",
        str(exc),
    )
    message = re.sub(
        r"(^|[\s=:\"'({\[])[A-Za-z]:[\\/][^\s,;)\]}\"']+",
        r"\1<local-path>",
        message,
    )
    return {
        "case_id": case_id,
        "outcome": "fail",
        "candidate_case_terminated_early": True,
        "checks": [
            {
                "check_id": check_id,
                "outcome": "fail",
                "detail": "case terminated before this planned formal check completed",
            }
            for check_id in sorted(set(planned_check_ids))
        ],
        "exception": {
            "type": type(exc).__name__,
            "message": message,
        },
    }


def run_candidate_evaluation(
    *,
    contract: Mapping[str, Any],
    adapter_id: str,
    candidate_repo: Path,
    wheel_path: Path,
    expected_candidate_commit: str,
    expected_candidate_tree: str,
    expected_candidate_version: str,
    quspin_repo: Path,
    expected_quspin_commit: str,
    expected_quspin_tree: str,
) -> tuple[list[dict[str, Any]], QuSpinPublicUnitAdapter, dict[str, str]]:
    """Run every operation case; no case may be skipped."""

    formal_checks_by_case = expected_formal_checks_by_case(contract)
    import jax
    import jax.numpy as jnp
    import numpy as np
    import scipy
    import scipy.linalg
    import scipy.sparse

    jax.config.update("jax_enable_x64", True)
    if not bool(jax.config.jax_enable_x64):
        raise EvaluationError("JAX 64-bit mode is not active")

    operation_names = tuple(contract["coverage"]["operation_names"])
    adapter = build_adapter(
        adapter_id,
        operation_names,
        candidate_repo=candidate_repo,
        wheel_path=wheel_path,
        expected_commit=expected_candidate_commit,
        expected_tree=expected_candidate_tree,
        expected_version=expected_candidate_version,
    )

    context = ScientificContext(
        adapter=adapter,
        contract=contract,
        expected_version=expected_candidate_version,
        quspin_repo=quspin_repo,
        expected_quspin_commit=expected_quspin_commit,
        expected_quspin_tree=expected_quspin_tree,
        np=np,
        scipy_linalg=scipy.linalg,
        scipy_sparse=scipy.sparse,
        jax=jax,
        jnp=jnp,
    )

    expected_case_ids = [
        case_id
        for interface in contract["interfaces"]
        for case_id in interface["evaluator_case_ids"]
    ]
    if set(CASE_FUNCTIONS) != set(expected_case_ids):
        raise EvaluationError("executable case identifiers do not match the contract")

    results: list[dict[str, Any]] = []
    for expected_case_id in expected_case_ids:
        function = CASE_FUNCTIONS[expected_case_id]
        try:
            result = function(context)
            if result.get("case_id") != expected_case_id:
                raise EvaluationError(
                    f"case function returned {result.get('case_id')}, expected {expected_case_id}"
                )
        except Exception as exc:  # keep testing remaining public operations
            result = _failed_case(
                expected_case_id,
                exc,
                sorted(formal_checks_by_case[expected_case_id]),
            )
        results.append(result)

    dependencies = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "jax": jax.__version__,
        "jaxlib": importlib.metadata.version("jaxlib"),
        "jsonschema": importlib.metadata.version("jsonschema"),
        "quspin": importlib.metadata.version("quspin"),
        "quspin-ad": adapter.distribution_version(),
    }
    return results, adapter, dependencies


def _validate_hex(value: str, length: int, label: str) -> None:
    expression = HEX40 if length == 40 else HEX64
    if expression.fullmatch(value) is None:
        raise EvaluationError(f"{label} must contain exactly {length} lowercase hex digits")


def _verify_artifact_bytes(
    path: Path,
    *,
    kind: str,
    expected_filename: str,
    expected_size_bytes: int,
    expected_sha256: str,
) -> dict[str, Any]:
    """Open and rehash one immutable release artifact before Candidate import."""

    artifact = path.expanduser().resolve()
    if not artifact.is_file():
        raise EvaluationError(f"{kind} artifact is absent")
    if artifact.name != expected_filename:
        raise EvaluationError(f"{kind} filename differs from the frozen identity")
    observed_size = artifact.stat().st_size
    if observed_size != expected_size_bytes:
        raise EvaluationError(
            f"{kind} size mismatch: expected {expected_size_bytes}, found {observed_size}"
        )
    observed_sha256 = _sha256(artifact)
    if observed_sha256 != expected_sha256:
        raise EvaluationError(f"{kind} SHA-256 mismatch")
    return {
        "kind": kind,
        "filename": expected_filename,
        "size_bytes": observed_size,
        "sha256": observed_sha256,
        "bytes_opened_and_rehashed_in_this_run": True,
    }


def _verify_artifact_manifest(
    path: Path, expected_contract: Mapping[str, Any]
) -> dict[str, Any]:
    """Read and exactly bind the reviewed GitLab job artifact manifest."""

    manifest_path = path.expanduser().resolve()
    if not manifest_path.is_file() or manifest_path.name != "artifact-manifest.json":
        raise EvaluationError("job artifact manifest is absent or has the wrong basename")
    expected_size = int(expected_contract["manifest_size_bytes"])
    expected_sha256 = str(expected_contract["manifest_sha256"])
    raw = manifest_path.read_bytes()
    if len(raw) != expected_size:
        raise EvaluationError("job artifact manifest size mismatch")
    observed_sha256 = hashlib.sha256(raw).hexdigest()
    if observed_sha256 != expected_sha256:
        raise EvaluationError("job artifact manifest SHA-256 mismatch")

    def unique_object(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise EvaluationError(f"job artifact manifest duplicates key {key}")
            result[key] = value
        return result

    try:
        manifest = json.loads(raw, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvaluationError("job artifact manifest is not valid UTF-8 JSON") from exc
    expected_payload = {
        key: deepcopy(value)
        for key, value in expected_contract.items()
        if key not in {"manifest_sha256", "manifest_size_bytes"}
    }
    expected_payload["artifacts"] = list(expected_payload["artifacts"])
    if manifest != expected_payload:
        raise EvaluationError(
            "job artifact manifest fields differ from the reviewed job 913 identity"
        )
    return {
        "filename": manifest_path.name,
        "size_bytes": len(raw),
        "sha256": observed_sha256,
        "bytes_opened_and_rehashed_in_this_run": True,
        "schema_version": manifest["schema_version"],
        "package": manifest["package"],
        "version": manifest["version"],
        "source": manifest["source"],
        "gitlab": manifest["gitlab"],
        "build": manifest["build"],
        "artifacts": manifest["artifacts"],
    }


def _validate_formal_environment(contract: Mapping[str, Any]) -> dict[str, str]:
    required = dict(contract["numerical_policy"]["thread_variables"])
    mismatched = {
        name: os.environ.get(name)
        for name, expected in required.items()
        if os.environ.get(name) != expected
    }
    if mismatched:
        raise EvaluationError(
            f"six-thread-variable policy is not active: mismatches={mismatched}"
        )
    if os.environ.get("JAX_ENABLE_X64", "").lower() not in {"1", "true", "yes"}:
        raise EvaluationError("JAX_ENABLE_X64=1 is required before importing JAX")
    return required


def _problem_binding(
    problem_repo: Path,
    *,
    old_commit: str,
    old_tree: str,
    new_commit: str,
    new_tree: str,
) -> dict[str, Any]:
    actual_head = _git(problem_repo, "rev-parse", "HEAD^{commit}")
    actual_tree = _git(problem_repo, "rev-parse", "HEAD^{tree}")
    resolved_old_commit = _git(problem_repo, "rev-parse", f"{old_commit}^{{commit}}")
    resolved_old_tree = _git(problem_repo, "rev-parse", f"{old_commit}^{{tree}}")
    resolved_new_commit = _git(problem_repo, "rev-parse", f"{new_commit}^{{commit}}")
    resolved_new_tree = _git(problem_repo, "rev-parse", f"{new_commit}^{{tree}}")
    observed = (
        actual_head,
        actual_tree,
        resolved_old_commit,
        resolved_old_tree,
        resolved_new_commit,
        resolved_new_tree,
    )
    expected = (new_commit, new_tree, old_commit, old_tree, new_commit, new_tree)
    if observed != expected:
        raise EvaluationError(
            f"Problem identity mismatch: expected={expected}, observed={observed}"
        )
    ancestry = subprocess.run(
        ["git", "-C", str(problem_repo), "merge-base", "--is-ancestor", old_commit, new_commit],
        text=True,
        capture_output=True,
    )
    if ancestry.returncode != 0:
        raise EvaluationError("old Problem authority is not an ancestor of the new authority")
    diff_lines = _git(problem_repo, "diff", "--name-status", old_commit, new_commit)
    changed_files = [line for line in diff_lines.splitlines() if line]
    return {
        "old": {"commit": old_commit, "tree": old_tree},
        "new": {"commit": new_commit, "tree": new_tree},
        "old_is_ancestor_of_new": True,
        "changed_files": changed_files,
        "change_interpretation": [
            "The change modifies the Chinese and English task descriptions.",
            "It strengthens design, JAX interoperability, validation, and non-toy capability requirements.",
            "It does not turn Candidate output into a unit-test reference; this operation contract remains independently defined.",
        ],
    }


def validate_public_receipt_hygiene(receipt: Mapping[str, Any]) -> None:
    """Reject local paths and common credential material before publication."""

    def reject_absolute_paths(value: Any) -> None:
        if isinstance(value, Mapping):
            for child in value.values():
                reject_absolute_paths(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                reject_absolute_paths(child)
        elif isinstance(value, str):
            posix_path = re.search(
                r"(^|[\s=:\"'({\[])" r"/(?!/)[^\s,;)\]}\"']+", value
            )
            windows_path = re.search(
                r"(^|[\s=:\"'({\[])[A-Za-z]:[\\/][^\s,;)\]}\"']+", value
            )
            if posix_path or windows_path or value.startswith("\\\\"):
                raise EvaluationError(
                    "receipt contains forbidden local absolute path"
                )

    reject_absolute_paths(receipt)
    serialized = json.dumps(receipt, sort_keys=True).lower()
    forbidden = (
        "/" + "home/",
        "/" + "mnt/",
        "glpat" + "-",
        "private" + "-token",
        "authorization:" + " bearer",
        '"authorization": "' + "bearer",
        "authorization=",
        "password=",
        "passwd=",
        "access" + "_token=",
        "refresh" + "_token=",
        "private" + "_token=",
        "client" + "_secret=",
        '"password":',
        '"access_token":',
        '"refresh_token":',
        '"private_' + 'token":',
        '"client_secret":',
    )
    present = [marker for marker in forbidden if marker in serialized]
    if re.search(r"://[^/\s\"]+@", serialized):
        present.append("URL user information")
    if present:
        raise EvaluationError(f"receipt contains forbidden local/credential markers: {present}")


def _repository_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise EvaluationError(
            "formal contract, schema, and adapter evidence must reside inside the benchmark repository"
        ) from exc


def _read_bound_repository_json(
    relative_path: str, expected_sha256: str, *, label: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Open one repository-relative JSON record and bind its exact bytes."""

    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or not relative_path:
        raise EvaluationError(f"{label} path must be a portable repository-relative path")
    resolved = (REPO_ROOT / path).resolve()
    observed_relative = _repository_relative(resolved)
    if observed_relative != path.as_posix() or not resolved.is_file():
        raise EvaluationError(f"{label} is absent or resolves outside its declared path")
    raw = resolved.read_bytes()
    observed_sha256 = hashlib.sha256(raw).hexdigest()
    if observed_sha256 != expected_sha256:
        raise EvaluationError(f"{label} SHA-256 mismatch")

    def unique_object(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise EvaluationError(f"{label} duplicates JSON key {key}")
            value[key] = item
        return value

    try:
        payload = json.loads(raw, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvaluationError(f"{label} is not valid UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise EvaluationError(f"{label} must contain a JSON object")
    return payload, {
        "path": observed_relative,
        "sha256": observed_sha256,
        "size_bytes": len(raw),
        "bytes_opened_and_rehashed": True,
    }


def _verify_calibration_evidence(readiness: Mapping[str, Any]) -> dict[str, Any]:
    """Verify the calibration receipt and its independent approval before import."""

    binding = readiness.get("calibration_receipt")
    if not isinstance(binding, Mapping):
        raise EvaluationError("calibrated contract lacks a calibration_receipt binding")
    for field in (
        "path",
        "sha256",
        "independent_review_path",
        "independent_review_sha256",
    ):
        if not isinstance(binding.get(field), str) or not binding[field]:
            raise EvaluationError(f"calibration_receipt lacks {field}")
    calibration, calibration_bytes = _read_bound_repository_json(
        binding["path"], binding["sha256"], label="calibration receipt"
    )
    expected_calibration_fields = {
        "schema_version": "quspin-ad-public-unit-calibration-receipt-v1",
        "definition_status": "candidate_independent_calibration_passed_review_pending",
        "case_failures": [],
        "blocking_reasons": [],
    }
    mismatched = {
        key: calibration.get(key)
        for key, expected in expected_calibration_fields.items()
        if calibration.get(key) != expected
        or type(calibration.get(key)) is not type(expected)
    }
    if calibration.get("candidate_accessed") is not False:
        mismatched["candidate_accessed"] = calibration.get("candidate_accessed")
    for key, expected in (
        ("candidate_call_count", 0),
        ("candidate_import_count", 0),
        ("case_count_required", 18),
        ("case_count_completed", 18),
    ):
        if type(calibration.get(key)) is not int or calibration.get(key) != expected:
            mismatched[key] = calibration.get(key)
    if mismatched:
        raise EvaluationError(
            f"calibration receipt does not establish a complete Candidate-independent calibration: {sorted(mismatched)}"
        )

    independent_review, review_bytes = _read_bound_repository_json(
        binding["independent_review_path"],
        binding["independent_review_sha256"],
        label="calibration independent review",
    )
    if independent_review.get("schema_version") != (
        "quspin-ad-public-unit-calibration-independent-review-v1"
    ):
        raise EvaluationError("calibration independent review schema is not recognized")
    if independent_review.get("candidate_accessed") is not False:
        raise EvaluationError("calibration independent review must be Candidate-independent")
    payload = independent_review.get("review_decision_payload")
    payload_digest_verified = False
    construction_authority_verified = False
    immutable_binding_verified = False
    if not isinstance(payload, Mapping):
        raise EvaluationError(
            "formal calibration independent review lacks its decision payload"
        )
    expected_payload_digest = independent_review.get(
        "review_decision_payload_sha256"
    )
    observed_payload_digest = _canonical_json_sha256(payload)
    if expected_payload_digest != observed_payload_digest:
        raise EvaluationError(
            "calibration independent review decision-payload SHA-256 differs"
        )
    payload_digest_verified = True
    decision = payload.get("decision")
    if not isinstance(decision, str) or decision != "PASS":
        raise EvaluationError("calibration independent review is not an exact PASS")
    if (
        payload.get("candidate_accessed") is not False
        or independent_review.get("candidate_accessed") is not False
    ):
        raise EvaluationError("calibration independent review records Candidate access")
    for field in ("candidate_call_count", "candidate_import_count"):
        if (
            type(payload.get(field)) is not int
            or payload.get(field) != 0
            or type(independent_review.get(field)) is not int
            or independent_review.get(field) != 0
        ):
            raise EvaluationError(
                "calibration independent review records Candidate access"
            )
    exact_authority = payload.get("exact_authority")
    if not isinstance(exact_authority, Mapping) or (
        exact_authority.get("construction_receipt") != binding["sha256"]
    ):
        raise EvaluationError(
            "calibration independent review exact authority does not bind the construction receipt"
        )
    construction_authority_verified = True
    immutable_bindings = independent_review.get("immutable_source_bindings")
    if not isinstance(immutable_bindings, list):
        raise EvaluationError(
            "calibration independent review lacks immutable source bindings"
        )
    construction_bindings = [
        item
        for item in immutable_bindings
        if isinstance(item, Mapping)
        and item.get("role") == "construction_receipt"
    ]
    if len(construction_bindings) != 1:
        raise EvaluationError(
            "calibration independent review must contain one immutable construction receipt binding"
        )
    reviewed_binding = construction_bindings[0]
    if (
        reviewed_binding.get("path") != binding["path"]
        or reviewed_binding.get("sha256") != binding["sha256"]
        or reviewed_binding.get("size_bytes") != calibration_bytes["size_bytes"]
    ):
        raise EvaluationError(
            "calibration independent review immutable binding differs from the construction receipt"
        )
    immutable_binding_verified = True
    return {
        "calibration_receipt": calibration_bytes,
        "independent_review": review_bytes,
        "calibration_receipt_bytes_opened_and_rehashed": True,
        "independent_review_bytes_opened_and_rehashed": True,
        "candidate_accessed": False,
        "case_count_verified": 18,
        "review_decision": decision,
        "review_decision_payload_sha256_verified": payload_digest_verified,
        "construction_receipt_authority_verified": construction_authority_verified,
        "construction_receipt_immutable_binding_verified": immutable_binding_verified,
    }


def _verify_engineering_review_binding(
    candidate_repo: Path,
    *,
    expected_repository: str,
    supplied_repository: str,
    expected_contract: Mapping[str, Any],
    reviewed_source_commit: str,
    candidate_tree: str,
    supplied_authority: str,
) -> dict[str, Any]:
    """Bind an engineering-review record stored at the reviewed Git commit."""

    if supplied_repository != expected_repository:
        raise EvaluationError("Candidate repository URL differs from the reviewed adapter")
    review_path = expected_contract.get("path")
    if (
        not isinstance(review_path, str)
        or not review_path
        or Path(review_path).is_absolute()
        or ".." in Path(review_path).parts
        or supplied_authority != review_path
    ):
        raise EvaluationError("engineering-review authority differs from the reviewed adapter")
    if (
        expected_contract.get("reviewed_source_commit") != reviewed_source_commit
        or expected_contract.get("source_tree") != candidate_tree
    ):
        raise EvaluationError("engineering-review source identity differs from the Candidate")
    review_commit = expected_contract.get("review_commit")
    review_tree = expected_contract.get("review_tree")
    review_blob = expected_contract.get("review_blob")
    review_sha256 = expected_contract.get("sha256")
    review_size_bytes = expected_contract.get("size_bytes")
    if not isinstance(review_commit, str) or HEX40.fullmatch(review_commit) is None:
        raise EvaluationError("engineering-review commit identity is invalid")
    if not isinstance(review_tree, str) or HEX40.fullmatch(review_tree) is None:
        raise EvaluationError("engineering-review tree identity is invalid")
    if not isinstance(review_blob, str) or HEX40.fullmatch(review_blob) is None:
        raise EvaluationError("engineering-review blob identity is invalid")
    if not isinstance(review_sha256, str) or HEX64.fullmatch(review_sha256) is None:
        raise EvaluationError("engineering-review SHA-256 identity is invalid")
    if (
        isinstance(review_size_bytes, bool)
        or not isinstance(review_size_bytes, int)
        or review_size_bytes <= 0
    ):
        raise EvaluationError("engineering-review byte size is invalid")
    try:
        observed_review_commit = _git(
            candidate_repo, "rev-parse", f"{review_commit}^{{commit}}"
        )
        observed_review_tree = _git(
            candidate_repo, "rev-parse", f"{review_commit}^{{tree}}"
        )
    except subprocess.CalledProcessError as exc:
        raise EvaluationError("independent engineering-review commit is absent") from exc
    if observed_review_commit != review_commit or observed_review_tree != review_tree:
        raise EvaluationError("independent engineering-review commit or tree differs")
    ancestry = subprocess.run(
        [
            "git",
            "-C",
            str(candidate_repo.resolve()),
            "merge-base",
            "--is-ancestor",
            reviewed_source_commit,
            review_commit,
        ],
        capture_output=True,
    )
    if ancestry.returncode != 0:
        raise EvaluationError(
            "independent engineering review is not descended from the reviewed source"
        )
    object_specification = f"{review_commit}:{review_path}"
    completed = subprocess.run(
        ["git", "-C", str(candidate_repo.resolve()), "show", object_specification],
        capture_output=True,
    )
    if completed.returncode != 0 or not completed.stdout:
        raise EvaluationError("engineering-review record is absent at the reviewed commit")
    try:
        text = completed.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvaluationError("engineering-review record is not UTF-8 text") from exc
    if not text.strip():
        raise EvaluationError("engineering-review record is empty")
    try:
        blob = _git(candidate_repo, "rev-parse", object_specification)
    except subprocess.CalledProcessError as exc:
        raise EvaluationError("engineering-review record lacks a Git blob") from exc
    if blob != review_blob:
        raise EvaluationError("engineering-review Git blob identity differs")
    observed_sha256 = hashlib.sha256(completed.stdout).hexdigest()
    if observed_sha256 != review_sha256:
        raise EvaluationError("engineering-review content SHA-256 differs")
    if len(completed.stdout) != review_size_bytes:
        raise EvaluationError("engineering-review content byte size differs")
    if reviewed_source_commit not in text or candidate_tree not in text:
        raise EvaluationError(
            "engineering-review body does not bind the Candidate source commit and tree"
        )
    return {
        "candidate_repository": expected_repository,
        "path": review_path,
        "reviewed_source_commit": reviewed_source_commit,
        "source_tree": candidate_tree,
        "review_commit": review_commit,
        "review_tree": review_tree,
        "git_blob": blob,
        "sha256": observed_sha256,
        "size_bytes": review_size_bytes,
        "bytes_read_from_independent_review_git_commit": True,
        "review_body_binds_candidate_source": True,
    }


def _write_receipt_exclusive(path: Path, receipt: Mapping[str, Any]) -> None:
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise EvaluationError(f"receipt already exists and will not be overwritten: {path}")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise EvaluationError(f"receipt appeared concurrently: {path}") from exc
    finally:
        temporary.unlink(missing_ok=True)


def _benchmark_worktree_identity() -> dict[str, Any]:
    """Bind repository HEAD, or mark the evaluator source as uncommitted."""

    head_commit = _git(REPO_ROOT, "rev-parse", "HEAD^{commit}")
    head_tree = _git(REPO_ROOT, "rev-parse", "HEAD^{tree}")
    dirty = bool(
        _git(REPO_ROOT, "status", "--porcelain=v1", "--untracked-files=all")
    )
    return {
        "head_commit": head_commit,
        "head_tree": head_tree,
        "working_tree_clean": not dirty,
        "benchmark_commit_binding_status": (
            "bound-to-clean-head" if not dirty else "pending-uncommitted-worktree"
        ),
    }


def _normalized_formal_command(args: argparse.Namespace) -> dict[str, Any]:
    """Represent the exact invocation without publishing machine-local paths."""

    command = [
        "<evaluation-python>",
        "tools/check_quspin_ad_v012_unit.py",
        "--formal-run",
        "--contract",
        _repository_relative(args.contract),
        "--schema",
        _repository_relative(args.schema),
        "--adapter-module",
        args.adapter_module,
        "--adapter-id",
        args.adapter_id,
        "--candidate-repo",
        "<candidate-source-checkout>",
        "--candidate-repository",
        args.candidate_repository,
        "--candidate-commit",
        args.candidate_commit,
        "--candidate-tree",
        args.candidate_tree,
        "--candidate-version",
        args.candidate_version,
        "--reviewed-source-commit",
        args.reviewed_source_commit,
        "--artifact-manifest",
        "<job-913-artifact-manifest>",
        "--wheel-path",
        "<verified-wheel>",
        "--wheel-filename",
        args.wheel_filename,
        "--wheel-sha256",
        args.wheel_sha256,
        "--wheel-size-bytes",
        str(args.wheel_size_bytes),
        "--sdist-path",
        "<verified-sdist>",
        "--sdist-filename",
        args.sdist_filename,
        "--sdist-sha256",
        args.sdist_sha256,
        "--sdist-size-bytes",
        str(args.sdist_size_bytes),
        "--artifact-authority",
        args.artifact_authority,
        "--problem-repo",
        "<problem-checkout>",
        "--problem-old-commit",
        args.problem_old_commit,
        "--problem-old-tree",
        args.problem_old_tree,
        "--problem-new-commit",
        args.problem_new_commit,
        "--problem-new-tree",
        args.problem_new_tree,
        "--quspin-repo",
        "<host-checkout>",
        "--quspin-commit",
        args.quspin_commit,
        "--quspin-tree",
        args.quspin_tree,
        "--output",
        "<new-exclusive-unit-receipt>",
    ]
    if args.inject_failure:
        command.extend(("--inject-failure", args.inject_failure))
    return {
        "argv": command,
        "path_normalization": {
            "<candidate-source-checkout>": "verified Candidate Git checkout",
            "<job-913-artifact-manifest>": "verified manifest basename and digest",
            "<verified-wheel>": "verified wheel basename and digest",
            "<verified-sdist>": "verified sdist basename and digest",
            "<problem-checkout>": "verified Problem Git checkout",
            "<host-checkout>": "verified QuSpin Git checkout",
            "<new-exclusive-unit-receipt>": "exclusive receipt destination",
            "<evaluation-python>": "recorded Python environment",
        },
    }


def _parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--formal-run", action="store_true", help="required safety acknowledgement")
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--candidate-repo", type=Path, required=True)
    parser.add_argument("--candidate-repository", required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--candidate-tree", required=True)
    parser.add_argument("--candidate-version", required=True)
    parser.add_argument(
        "--adapter-module",
        default="adapters.candidates.quspin_ad_v012",
        help="reviewed public adapter module under adapters.candidates",
    )
    parser.add_argument(
        "--adapter-id",
        default="quspin-ad-v012-wheel",
        help="registered adapter identity exported by --adapter-module",
    )
    parser.add_argument("--reviewed-source-commit", required=True)
    parser.add_argument("--artifact-manifest", type=Path, required=True)
    parser.add_argument("--wheel-path", type=Path, required=True)
    parser.add_argument("--wheel-filename", required=True)
    parser.add_argument("--wheel-sha256", required=True)
    parser.add_argument("--wheel-size-bytes", type=int, required=True)
    parser.add_argument("--sdist-path", type=Path, required=True)
    parser.add_argument("--sdist-filename", required=True)
    parser.add_argument("--sdist-sha256", required=True)
    parser.add_argument("--sdist-size-bytes", type=int, required=True)
    parser.add_argument("--artifact-authority", required=True)
    parser.add_argument("--problem-repo", type=Path, required=True)
    parser.add_argument("--problem-old-commit", required=True)
    parser.add_argument("--problem-old-tree", required=True)
    parser.add_argument("--problem-new-commit", required=True)
    parser.add_argument("--problem-new-tree", required=True)
    parser.add_argument("--quspin-repo", type=Path, required=True)
    parser.add_argument("--quspin-commit", required=True)
    parser.add_argument("--quspin-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--inject-failure",
        metavar="CASE_ID:CHECK_ID",
        help="deliberate evaluator negative control; never use for an acceptance receipt",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_arguments(argv)
    if not args.formal_run:
        raise EvaluationError("--formal-run is required; Candidate execution is never skipped")

    for label, value in (
        ("candidate commit", args.candidate_commit),
        ("candidate tree", args.candidate_tree),
        ("reviewed source commit", args.reviewed_source_commit),
        ("Problem old commit", args.problem_old_commit),
        ("Problem old tree", args.problem_old_tree),
        ("Problem new commit", args.problem_new_commit),
        ("Problem new tree", args.problem_new_tree),
        ("QuSpin commit", args.quspin_commit),
        ("QuSpin tree", args.quspin_tree),
    ):
        _validate_hex(value, 40, label)
    _validate_hex(args.wheel_sha256, 64, "wheel SHA-256")
    _validate_hex(args.sdist_sha256, 64, "sdist SHA-256")
    if args.wheel_size_bytes <= 0 or args.sdist_size_bytes <= 0:
        raise EvaluationError("artifact sizes must be positive")
    artifact_authority_path = Path(args.artifact_authority)
    if (
        artifact_authority_path.is_absolute()
        or ".." in artifact_authority_path.parts
        or not args.artifact_authority
    ):
        raise EvaluationError("artifact authority must be a portable relative reference")
    validate_public_receipt_hygiene(
        {
            "candidate_repository": args.candidate_repository,
            "artifact_authority": args.artifact_authority,
        }
    )

    contract = _read_json(args.contract)
    schema = _read_json(args.schema)
    validate_contract_against_schema(contract, schema)
    coverage_receipt = validate_contract(contract)
    if coverage_receipt["readiness_status"] != "calibrated":
        raise EvaluationError(
            "unit contract is pending Candidate-independent finite-difference "
            "and tolerance calibration; no formal Candidate run may start"
        )
    calibration_evidence_receipt = _verify_calibration_evidence(
        contract["readiness"]
    )
    thread_environment = _validate_formal_environment(contract)
    if args.problem_new_commit != contract["problem_authority"]["commit"]:
        raise EvaluationError("new Problem commit differs from operation contract authority")
    if args.problem_new_tree != contract["problem_authority"]["tree"]:
        raise EvaluationError("new Problem tree differs from operation contract authority")
    if args.quspin_commit != contract["host_binding"]["commit"]:
        raise EvaluationError("QuSpin commit differs from operation contract authority")
    if args.quspin_tree != contract["host_binding"]["tree"]:
        raise EvaluationError("QuSpin tree differs from operation contract authority")

    # Import only the reviewed adapter mapping and immutable artifact contract.
    # The Candidate package itself remains unimported until after all checks and
    # the resource lock have succeeded.
    if re.fullmatch(r"adapters\.candidates\.[a-z0-9_]+", args.adapter_module) is None:
        raise EvaluationError("adapter module must be a reviewed adapters.candidates module")
    adapter_module = import_module(args.adapter_module)
    if getattr(adapter_module, "ADAPTER_ID", None) != args.adapter_id:
        raise EvaluationError("adapter module identity differs from --adapter-id")
    registration = getattr(adapter_module, "register_public_unit_adapter", None)
    if not callable(registration):
        raise EvaluationError("adapter module lacks register_public_unit_adapter")
    manifest_contract = getattr(adapter_module, "ARTIFACT_MANIFEST_CONTRACT", None)
    if not isinstance(manifest_contract, Mapping):
        raise EvaluationError("adapter module lacks the reviewed artifact manifest contract")
    candidate_repository_contract = getattr(
        adapter_module, "CANDIDATE_REPOSITORY_CONTRACT", None
    )
    engineering_review_contract = getattr(
        adapter_module, "ENGINEERING_REVIEW_CONTRACT", None
    )
    if not isinstance(candidate_repository_contract, str) or not isinstance(
        engineering_review_contract, Mapping
    ):
        raise EvaluationError(
            "adapter module lacks Candidate repository or engineering-review authority"
        )
    adapter_source_path = Path(adapter_module.__file__).resolve()
    adapter_relative_path = _repository_relative(adapter_source_path)

    artifact_manifest_receipt = _verify_artifact_manifest(
        args.artifact_manifest, manifest_contract
    )
    if args.candidate_version != artifact_manifest_receipt["version"]:
        raise EvaluationError("Candidate version differs from job 913 manifest")
    if args.reviewed_source_commit != artifact_manifest_receipt["source"]["commit"]:
        raise EvaluationError("reviewed source commit differs from job 913 manifest")
    if args.candidate_tree != artifact_manifest_receipt["source"]["tree"]:
        raise EvaluationError("Candidate tree differs from job 913 manifest source tree")
    artifact_rows = {
        row["basename"]: row for row in artifact_manifest_receipt["artifacts"]
    }
    expected_cli_artifacts = (
        (args.wheel_filename, args.wheel_sha256, args.wheel_size_bytes),
        (args.sdist_filename, args.sdist_sha256, args.sdist_size_bytes),
    )
    for filename, sha256, size_bytes in expected_cli_artifacts:
        if artifact_rows.get(filename) != {
            "basename": filename,
            "sha256": sha256,
            "size": size_bytes,
        }:
            raise EvaluationError(
                "command-line artifact identity differs from job 913 manifest"
            )

    wheel_receipt = _verify_artifact_bytes(
        args.wheel_path,
        kind="wheel",
        expected_filename=args.wheel_filename,
        expected_size_bytes=args.wheel_size_bytes,
        expected_sha256=args.wheel_sha256,
    )
    sdist_receipt = _verify_artifact_bytes(
        args.sdist_path,
        kind="sdist",
        expected_filename=args.sdist_filename,
        expected_size_bytes=args.sdist_size_bytes,
        expected_sha256=args.sdist_sha256,
    )

    problem = _problem_binding(
        args.problem_repo.resolve(),
        old_commit=args.problem_old_commit,
        old_tree=args.problem_old_tree,
        new_commit=args.problem_new_commit,
        new_tree=args.problem_new_tree,
    )
    reviewed_commit = _git(
        args.candidate_repo, "rev-parse", f"{args.reviewed_source_commit}^{{commit}}"
    )
    reviewed_tree = _git(
        args.candidate_repo, "rev-parse", f"{args.reviewed_source_commit}^{{tree}}"
    )
    if reviewed_commit != args.reviewed_source_commit or reviewed_tree != args.candidate_tree:
        raise EvaluationError(
            "reviewed Candidate source commit is absent or does not share the evaluated tree"
        )
    engineering_review_receipt = _verify_engineering_review_binding(
        args.candidate_repo,
        expected_repository=candidate_repository_contract,
        supplied_repository=args.candidate_repository,
        expected_contract=engineering_review_contract,
        reviewed_source_commit=args.reviewed_source_commit,
        candidate_tree=args.candidate_tree,
        supplied_authority=args.artifact_authority,
    )

    benchmark_identity = _benchmark_worktree_identity()
    lock_identifier = contract["numerical_policy"]["shared_lock"]
    resource_policy = contract["numerical_policy"]["resource_policy"]
    registration()
    with formal_resource_window(
        lock_identifier, resource_policy
    ) as resource_window_receipt:
        evaluation_started_at_utc = _utc_now()
        case_results, adapter, dependencies = run_candidate_evaluation(
            contract=contract,
            adapter_id=args.adapter_id,
            candidate_repo=args.candidate_repo.resolve(),
            wheel_path=args.wheel_path.resolve(),
            expected_candidate_commit=args.candidate_commit,
            expected_candidate_tree=args.candidate_tree,
            expected_candidate_version=args.candidate_version,
            quspin_repo=args.quspin_repo.resolve(),
            expected_quspin_commit=args.quspin_commit,
            expected_quspin_tree=args.quspin_tree,
        )
        evaluation_completed_at_utc = _utc_now()

    fault_injection = None
    if args.inject_failure:
        if ":" not in args.inject_failure:
            raise ContractError("--inject-failure must be CASE_ID:CHECK_ID")
        case_id, check_id = args.inject_failure.split(":", 1)
        case_results = apply_fault_injection(case_results, case_id, check_id)
        fault_injection = {"case_id": case_id, "check_id": check_id}

    interface_outcomes = aggregate_interface_outcomes(contract, case_results)
    execution_claims = _derive_execution_claims(contract, case_results)
    outcome_dimensions = _derive_outcome_dimensions(contract, case_results)
    all_passed = (
        all(item["outcome"] == "pass" for item in interface_outcomes)
        and execution_claims["formal_result_check_manifest_complete"]
        and execution_claims["required_evidence_ledger_complete"]
        and execution_claims["all_required_structural_protocols_complete"]
    )
    check_count = sum(len(item.get("checks", ())) for item in case_results)
    reference_calls = sum(
        int(check.get("independent_reference_calls", 0))
        for case in case_results
        for check in case.get("checks", ())
    )
    adapter_counts = adapter.call_counts()
    mapped_call_denominator = sum(count > 0 for count in adapter_counts.values())
    formal_outcome = (
        ("pass" if all_passed else "fail")
        if benchmark_identity["working_tree_clean"]
        else "pending"
    )
    scientific_outcome = outcome_dimensions["scientific_numerical"]["outcome"]
    interface_validation_outcome = outcome_dimensions[
        "public_interface_validation"
    ]["outcome"]
    exit_status = 0 if formal_outcome == "pass" else (1 if formal_outcome == "fail" else 2)
    stdout_summary = {
        "outcome": formal_outcome,
        "scientific_outcome": scientific_outcome,
        "interface_validation_outcome": interface_validation_outcome,
        "receipt": args.output.name,
        "operations_passed": sum(
            item["outcome"] == "pass" for item in interface_outcomes
        ),
        "operations_failed": sum(
            item["outcome"] != "pass" for item in interface_outcomes
        ),
        "checks": check_count,
        "exit_status": exit_status,
    }
    stdout_line = json.dumps(stdout_summary, sort_keys=True, separators=(",", ":"))

    receipt = {
        "schema_version": "quspin-ad-v012-unit-evaluation-receipt-v1",
        "evaluation_kind": "entry-level-scientific-correctness",
        "created_at": _utc_now(),
        "evaluation_started_at_utc": evaluation_started_at_utc,
        "evaluation_completed_at_utc": evaluation_completed_at_utc,
        "outcome": formal_outcome,
        "scientific_outcome": scientific_outcome,
        "interface_validation_outcome": interface_validation_outcome,
        "outcome_dimensions": outcome_dimensions,
        "candidate": {
            "repository": args.candidate_repository,
            "commit": args.candidate_commit,
            "tree": args.candidate_tree,
            "version": args.candidate_version,
            "reviewed_source_commit_with_same_tree": args.reviewed_source_commit,
            "artifact_manifest": artifact_manifest_receipt,
            "artifacts": [
                {
                    **wheel_receipt,
                    "executed_package": True,
                },
                {
                    **sdist_receipt,
                    "executed_package": False,
                    "execution_status": "bytes-verified-only",
                },
            ],
            "artifact_authority": args.artifact_authority,
            "engineering_review": engineering_review_receipt,
            "artifact_bytes_rehashed_in_this_run": True,
            "wheel_execution": adapter.artifact_execution_identity(),
            "source_checkout_verified_clean_for_src_and_pyproject": True,
            "source_checkout_used_for_execution": False,
        },
        "operation_contract": {
            "path": _repository_relative(args.contract),
            "sha256": _sha256(args.contract),
            "schema_path": _repository_relative(args.schema),
            "schema_sha256": _sha256(args.schema),
            "denominator_candidate_specific": True,
            "mathematical_references_candidate_independent": True,
            "mechanical_coverage": coverage_receipt,
            "calibration_evidence": calibration_evidence_receipt,
        },
        "benchmark_repository": benchmark_identity,
        "adapter": {
            "adapter_id": args.adapter_id,
            "module": args.adapter_module,
            "path": adapter_relative_path,
            "sha256": _sha256(adapter_source_path),
            "access_policy": "documented package exports and public OperatorFamily methods only",
            "mapped_operation_count": coverage_receipt["operation_denominator"],
        },
        "evaluator": {
            "path": "tools/check_quspin_ad_v012_unit.py",
            "sha256": _sha256(REPO_ROOT / "tools/check_quspin_ad_v012_unit.py"),
            "neutral_core": {
                "path": "adapters/quspin_public_unit.py",
                "sha256": _sha256(REPO_ROOT / "adapters/quspin_public_unit.py"),
            },
            "aggregate_case_count": len(CASE_FUNCTIONS),
        },
        "problem_authorities": {
            "repository": contract["problem_authority"]["repository"],
            **problem,
        },
        "host": {
            "name": "QuSpin",
            "version": "1.0.1",
            "repository": contract["host_binding"]["repository"],
            "commit": args.quspin_commit,
            "tree": args.quspin_tree,
            "live_from_quspin_case_required_and_run": True,
        },
        "environment": {
            "platform": platform.platform(),
            "python_implementation": platform.python_implementation(),
            "dependencies": dependencies,
            "jax_enable_x64": True,
            "thread_variables": thread_environment,
            "jax_platforms": os.environ.get("JAX_PLATFORMS"),
            "python_dont_write_bytecode": os.environ.get("PYTHONDONTWRITEBYTECODE"),
        },
        "resource_control": {
            "shared_lock": lock_identifier,
            "policy": resource_policy,
            **resource_window_receipt,
            "window_clear": True,
        },
        "execution": {
            "normalized_command": _normalized_formal_command(args),
            "task_process_id": os.getpid(),
            "exit_status": exit_status,
            "raw_stdout_summary": {
                "encoding": "canonical-json-utf8-one-line",
                "payload": stdout_summary,
                "sha256": hashlib.sha256(stdout_line.encode("utf-8")).hexdigest(),
            },
            "performance_timing_performed": False,
            "performance_trial_count": 0,
            "finite_difference_formula": contract["numerical_policy"][
                "finite_difference_formula"
            ],
            "finite_difference_steps": contract["numerical_policy"][
                "finite_difference_steps"
            ],
            **execution_claims,
            "reference_separation_policy": "Candidate callables and NumPy/SciPy/QuSpin or analytic reference callables are passed separately to the frozen evaluator helper.",
            "candidate_source_checkout_clean": True,
            "case_count": len(case_results),
            "check_count": check_count,
            "independent_reference_evaluation_calls": reference_calls,
            "candidate_public_adapter_calls": adapter_counts,
            "candidate_public_call_count_semantics": (
                "Counts are incremented only after neutral input unwrapping and "
                "immediately before invoking the Candidate public callable."
            ),
            "candidate_public_operations_called": mapped_call_denominator,
            "fault_injection": fault_injection,
        },
        "interface_outcomes": interface_outcomes,
        "case_results": case_results,
        "summary": {
            "operation_denominator": coverage_receipt["operation_denominator"],
            "operations_evaluated": len(interface_outcomes),
            "operations_passed": sum(
                item["outcome"] == "pass" for item in interface_outcomes
            ),
            "operations_failed": sum(
                item["outcome"] != "pass" for item in interface_outcomes
            ),
            "no_omissions": len(interface_outcomes)
            == coverage_receipt["operation_denominator"]
            and execution_claims["formal_result_check_manifest_complete"]
            and execution_claims["required_evidence_ledger_complete"]
            and execution_claims["all_required_structural_protocols_complete"],
        },
        "nonclaims": [
            "This receipt is not a workflow-reproduction or capability-improvement result.",
            "No performance timing or speedup claim was produced.",
            "The exact wheel and sdist bytes were opened and rehashed; only the wheel was executed.",
            "The source checkout was verified for Git provenance but was not imported as the evaluated package.",
            "A passing result applies only to the exact Candidate commit/tree and environment recorded here.",
        ],
    }
    validate_public_receipt_hygiene(receipt)
    _write_receipt_exclusive(args.output, receipt)
    print(stdout_line)
    return exit_status


if __name__ == "__main__":
    raise SystemExit(main())
