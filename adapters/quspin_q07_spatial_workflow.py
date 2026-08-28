"""Candidate-independent Q07 spatial inverse-workflow evaluator.

The benchmark owns the physical cases, target curves, independent matrix-
function reference, acceptance windows, and failure classification.  A
version-specific adapter may call only a Candidate's documented public API and
returns raw results through :class:`Q07CandidateResult`.  This module never
imports an AD Candidate and never measures execution time.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Callable, Mapping, Protocol

import numpy as np

from ad_shadows_bench.quspin_performance_q07_spatial import (
    periodic_bond_control_basis,
    q07_spatial_target_coefficients,
    spatial_curve_value,
    spatial_hamiltonian_directions,
    spatial_strong_loss_and_gradient,
)
from ad_shadows_bench.quspin_workflow_07_independent import (
    build_site_hamiltonian,
)


Array = np.ndarray
PUBLIC_OPERATIONS = ("OperatorFamily", "OperatorFamily.matrix", "eigensystem")
EXECUTION_MODES = ("eager", "jit")
CASE_IDS = (
    "q07-l16-p16-bounded",
    "q07-l100-p16-smooth",
    "q07-l100-p100-bondwise",
)


class Q07CandidateCorrectnessError(RuntimeError):
    """Raised when the neutral evaluator or Candidate mapping is invalid."""


@dataclass(frozen=True)
class Q07Case:
    """One immutable Q07 inverse-problem input and independent reference."""

    case_id: str
    site_count: int
    control_count: int
    times: Array
    coefficients: Array
    target_coefficients: Array
    target_curve: Array
    weights: Array
    constant_hamiltonian: Array
    hamiltonian_directions: Array
    mean_hopping: float
    dimerisation: float
    staggered_potential: float
    inverse_temperature: float
    reference_objective: float
    reference_gradient: Array
    reference_curve: Array
    reference_energies: Array
    minimum_adjacent_eigenvalue_gap: float


@dataclass(frozen=True)
class Q07CandidateResult:
    """Raw public Candidate outputs for one case and execution mode."""

    case_id: str
    execution_mode: str
    objective: Any
    gradient: Any
    correlation_curve: Any
    energies: Any
    public_operations_used: tuple[str, ...]
    public_call_counts: Mapping[str, int]


class Q07CandidateAdapter(Protocol):
    """Narrow mapping supplied independently for each Candidate release."""

    adapter_id: str

    def artifact_identity(self) -> Mapping[str, Any]:
        """Return immutable source and artifact identity fields."""

    def evaluate(
        self, case: Q07Case, *, execution_mode: str
    ) -> Q07CandidateResult:
        """Evaluate the complete full-curve objective and gradient."""

    def call_counts(self) -> Mapping[str, int]:
        """Return actual documented-public-operation dispatch counts."""


def _readonly(array: Any, *, dtype: Any) -> Array:
    result = np.array(array, dtype=dtype, copy=True, order="C")
    result.flags.writeable = False
    return result


def _case_definition(case_id: str) -> tuple[int, int, Array]:
    if case_id == "q07-l16-p16-bounded":
        return 16, 16, np.linspace(0.0, 6.0, 61, dtype=np.float64)
    if case_id == "q07-l100-p16-smooth":
        return 100, 16, np.linspace(0.0, 90.0, 901, dtype=np.float64)
    if case_id == "q07-l100-p100-bondwise":
        return 100, 100, np.linspace(0.0, 90.0, 901, dtype=np.float64)
    raise Q07CandidateCorrectnessError(f"unknown Q07 case: {case_id}")


@lru_cache(maxsize=len(CASE_IDS))
def build_case(case_id: str) -> Q07Case:
    """Construct one case without reading or importing any Candidate."""

    site_count, control_count, times = _case_definition(case_id)
    coefficients = np.zeros(control_count, dtype=np.float64)
    target_coefficients = q07_spatial_target_coefficients(control_count)
    target_curve = np.real(
        spatial_curve_value(
            site_count,
            times,
            target_coefficients,
            mean_hopping=1.0,
            dimerisation=0.1,
            staggered_potential=0.5,
            inverse_temperature=100.0,
        )
    )
    weights = np.full(times.size, 1.0 / times.size, dtype=np.float64)
    reference = spatial_strong_loss_and_gradient(
        site_count,
        times,
        coefficients,
        target_curve,
        weights=weights,
        mean_hopping=1.0,
        dimerisation=0.1,
        staggered_potential=0.5,
        inverse_temperature=100.0,
    )
    basis = periodic_bond_control_basis(site_count, control_count)
    directions = spatial_hamiltonian_directions(basis)
    constant = build_site_hamiltonian(site_count, 1.0, 0.1, 0.5)
    gaps = np.diff(reference.energies)
    minimum_gap = float(np.min(np.abs(gaps)))
    return Q07Case(
        case_id=case_id,
        site_count=site_count,
        control_count=control_count,
        times=_readonly(times, dtype=np.float64),
        coefficients=_readonly(coefficients, dtype=np.float64),
        target_coefficients=_readonly(target_coefficients, dtype=np.float64),
        target_curve=_readonly(target_curve, dtype=np.float64),
        weights=_readonly(weights, dtype=np.float64),
        constant_hamiltonian=_readonly(constant, dtype=np.float64),
        hamiltonian_directions=_readonly(directions, dtype=np.float64),
        mean_hopping=1.0,
        dimerisation=0.1,
        staggered_potential=0.5,
        inverse_temperature=100.0,
        reference_objective=float(reference.objective),
        reference_gradient=_readonly(reference.gradient, dtype=np.float64),
        reference_curve=_readonly(reference.correlation_curve, dtype=np.float64),
        reference_energies=_readonly(reference.energies, dtype=np.float64),
        minimum_adjacent_eigenvalue_gap=minimum_gap,
    )


def build_cases() -> tuple[Q07Case, ...]:
    """Construct all three frozen correctness cases in registered order."""

    return tuple(build_case(case_id) for case_id in CASE_IDS)


def _raw_array(value: Any) -> Array | None:
    try:
        return np.asarray(value)
    except Exception:
        return None


def _error(array: Array, expected: Array) -> float:
    if array.shape != expected.shape or not np.all(np.isfinite(array)):
        return float("inf")
    return float(np.max(np.abs(array - expected))) if array.size else 0.0


def _normalise_call_counts(value: Any) -> tuple[dict[str, int], bool]:
    """Return a schema-safe count map plus whether the source map was valid."""

    if not isinstance(value, Mapping) or set(value) != set(PUBLIC_OPERATIONS):
        return {name: 0 for name in PUBLIC_OPERATIONS}, False
    result: dict[str, int] = {}
    valid = True
    for name in PUBLIC_OPERATIONS:
        count = value[name]
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            result[name] = 0
            valid = False
        else:
            result[name] = int(count)
    return result, valid


def grade_result(
    case: Q07Case,
    result: Q07CandidateResult,
    *,
    requested_execution_mode: str,
    observed_public_call_counts: Mapping[str, int],
    observed_call_counts_valid: bool,
) -> dict[str, Any]:
    """Grade every output coordinate and retain an explicit failure class."""

    checks: list[dict[str, Any]] = []

    def add(check_id: str, passed: bool, classification: str | None = None, **metrics: Any) -> None:
        clean_metrics = {
            key: (
                None
                if isinstance(value, (float, np.floating))
                and not np.isfinite(value)
                else value
            )
            for key, value in metrics.items()
        }
        checks.append(
            {
                "check_id": check_id,
                "outcome": "pass" if passed else "fail",
                "failure_classification": None if passed else classification,
                "metrics": clean_metrics,
            }
        )

    add(
        "result.case_id",
        result.case_id == case.case_id,
        "interface_engineering_error",
    )
    add(
        "result.execution_mode",
        requested_execution_mode in EXECUTION_MODES
        and result.execution_mode == requested_execution_mode,
        "interface_engineering_error",
        requested_execution_mode=requested_execution_mode,
        observed_execution_mode=result.execution_mode,
    )
    add(
        "public_operations.exact_set",
        tuple(result.public_operations_used) == PUBLIC_OPERATIONS,
        "interface_engineering_error",
    )
    declared_counts, declared_counts_valid = _normalise_call_counts(
        result.public_call_counts
    )
    observed_counts, normalised_observed_valid = _normalise_call_counts(
        observed_public_call_counts
    )
    counts_valid = (
        declared_counts_valid
        and observed_call_counts_valid
        and normalised_observed_valid
        and declared_counts == observed_counts
        and all(observed_counts[name] > 0 for name in PUBLIC_OPERATIONS)
    )
    add(
        "public_operations.actual_call_counts",
        counts_valid,
        "interface_engineering_error",
        declared_counts=declared_counts,
        observed_counts=observed_counts,
    )

    expected = {
        "objective": ((), np.dtype(np.float64)),
        "gradient": ((case.control_count,), np.dtype(np.float64)),
        "correlation_curve": ((case.times.size,), np.dtype(np.float64)),
        "energies": ((case.site_count,), np.dtype(np.float64)),
    }
    raw = {
        name: _raw_array(getattr(result, name)) for name in expected
    }
    for name, (shape, dtype) in expected.items():
        array = raw[name]
        add(
            f"{name}.array",
            array is not None,
            "interface_engineering_error",
        )
        if array is None:
            continue
        add(
            f"{name}.shape",
            array.shape == shape,
            "interface_engineering_error",
            expected_shape=list(shape),
            observed_shape=list(array.shape),
        )
        add(
            f"{name}.dtype",
            array.dtype == dtype,
            "interface_engineering_error",
            expected_dtype=dtype.str,
            observed_dtype=array.dtype.str,
        )
        add(
            f"{name}.finite",
            bool(np.all(np.isfinite(array))),
            "scientific_workflow_domain_or_numerical_failure",
        )

    objective = raw["objective"]
    gradient = raw["gradient"]
    curve = raw["correlation_curve"]
    energies = raw["energies"]
    objective_error = (
        abs(float(objective) - case.reference_objective)
        if objective is not None
        and objective.shape == ()
        and np.all(np.isfinite(objective))
        else float("inf")
    )
    curve_error = (
        _error(curve, case.reference_curve)
        if curve is not None
        else float("inf")
    )
    gradient_error = (
        _error(gradient, case.reference_gradient)
        if gradient is not None
        else float("inf")
    )
    energy_error = (
        _error(energies, case.reference_energies)
        if energies is not None
        else float("inf")
    )
    gradient_window = 2.0e-8 if case.site_count == 16 else 5.0e-8
    add(
        "objective.independent_reference",
        objective_error <= 5.0e-11,
        "scientific_numerical_error",
        maximum_absolute_error=objective_error,
        absolute_window=5.0e-11,
    )
    add(
        "correlation_curve.independent_reference",
        curve_error <= 5.0e-11,
        "scientific_numerical_error",
        maximum_absolute_error=curve_error,
        absolute_window=5.0e-11,
    )
    add(
        "gradient.complete_independent_reference",
        gradient_error <= gradient_window,
        "scientific_numerical_error",
        maximum_absolute_error=gradient_error,
        absolute_window=gradient_window,
        compared_coordinate_count=case.control_count,
    )
    add(
        "energies.independent_reference",
        energy_error <= 5.0e-12,
        "scientific_numerical_error",
        maximum_absolute_error=energy_error,
        absolute_window=5.0e-12,
    )
    failed = [item for item in checks if item["outcome"] == "fail"]
    classifications = sorted(
        {
            str(item["failure_classification"])
            for item in failed
            if item["failure_classification"] is not None
        }
    )
    return {
        "case_id": case.case_id,
        "execution_mode": requested_execution_mode,
        "outcome": "pass" if not failed else "fail",
        "check_count": len(checks),
        "failed_check_count": len(failed),
        "failure_classifications": classifications,
        "reference_minimum_adjacent_eigenvalue_gap": (
            case.minimum_adjacent_eigenvalue_gap
        ),
        "metrics": {
            "objective_maximum_absolute_error": (
                objective_error if np.isfinite(objective_error) else None
            ),
            "curve_maximum_absolute_error": (
                curve_error if np.isfinite(curve_error) else None
            ),
            "complete_gradient_maximum_absolute_error": (
                gradient_error if np.isfinite(gradient_error) else None
            ),
            "energy_maximum_absolute_error": (
                energy_error if np.isfinite(energy_error) else None
            ),
            "nonfinite_gradient_coordinate_count": (
                int(np.size(gradient) - np.count_nonzero(np.isfinite(gradient)))
                if gradient is not None
                else case.control_count
            ),
        },
        "public_call_counts": observed_counts,
        "checks": checks,
    }


def _execute_candidate_correctness(
    adapter_loader: Callable[[], Q07CandidateAdapter],
) -> tuple[dict[str, Any], dict[str, Array]]:
    cases = build_cases()
    adapter = adapter_loader()
    identity = dict(adapter.artifact_identity())
    records: list[dict[str, Any]] = []
    raw_arrays: dict[str, Array] = {}
    for case in cases:
        for mode in EXECUTION_MODES:
            before_counts, before_valid = _normalise_call_counts(
                adapter.call_counts()
            )
            try:
                result = adapter.evaluate(case, execution_mode=mode)
                after_counts, after_valid = _normalise_call_counts(
                    adapter.call_counts()
                )
                deltas = {
                    name: after_counts[name] - before_counts[name]
                    for name in PUBLIC_OPERATIONS
                }
                deltas_valid = (
                    before_valid
                    and after_valid
                    and all(deltas[name] >= 0 for name in PUBLIC_OPERATIONS)
                )
                record = grade_result(
                    case,
                    result,
                    requested_execution_mode=mode,
                    observed_public_call_counts=deltas,
                    observed_call_counts_valid=deltas_valid,
                )
                for field in (
                    "objective",
                    "gradient",
                    "correlation_curve",
                    "energies",
                ):
                    raw_arrays[f"{case.case_id}.{mode}.{field}"] = np.array(
                        np.asarray(getattr(result, field)), copy=True, order="C"
                    )
            except Exception as error:
                after_counts, after_valid = _normalise_call_counts(
                    adapter.call_counts()
                )
                deltas = {
                    name: max(after_counts[name] - before_counts[name], 0)
                    for name in PUBLIC_OPERATIONS
                }
                record = {
                    "case_id": case.case_id,
                    "execution_mode": mode,
                    "outcome": "fail",
                    "check_count": 1,
                    "failed_check_count": 1,
                    "failure_classifications": ["interface_engineering_error"],
                    "exception_type": type(error).__name__,
                    "exception_message_recorded": False,
                    "metrics": {
                        "nonfinite_gradient_coordinate_count": None,
                    },
                    "public_call_counts": deltas,
                    "checks": [
                        {
                            "check_id": "candidate.public_workflow_execution",
                            "outcome": "fail",
                            "failure_classification": "interface_engineering_error",
                            "metrics": {},
                        }
                    ],
                }
            records.append(record)
    expected_pairs = [
        (case.case_id, mode) for case in cases for mode in EXECUTION_MODES
    ]
    observed_pairs = [
        (record["case_id"], record["execution_mode"]) for record in records
    ]
    if observed_pairs != expected_pairs or len(set(observed_pairs)) != len(
        expected_pairs
    ):
        raise Q07CandidateCorrectnessError(
            "Q07 execution inventory is not the exact registered case/mode product"
        )
    total_counts, total_counts_valid = _normalise_call_counts(adapter.call_counts())
    summed_counts = {
        name: sum(record["public_call_counts"][name] for record in records)
        for name in PUBLIC_OPERATIONS
    }
    aggregate_counts_valid = total_counts_valid and total_counts == summed_counts
    aggregate_check = {
        "check_id": "public_operations.aggregate_call_counts",
        "outcome": "pass" if aggregate_counts_valid else "fail",
        "failure_classification": (
            None if aggregate_counts_valid else "interface_engineering_error"
        ),
        "metrics": {
            "summed_per_execution_counts": summed_counts,
            "observed_aggregate_counts": total_counts,
        },
    }
    records[0]["checks"].append(aggregate_check)
    records[0]["check_count"] += 1
    if not aggregate_counts_valid:
        records[0]["failed_check_count"] += 1
        records[0]["outcome"] = "fail"
        records[0]["failure_classifications"] = sorted(
            set(records[0]["failure_classifications"])
            | {"interface_engineering_error"}
        )
    failures = [record for record in records if record["outcome"] == "fail"]
    classifications = sorted(
        {
            classification
            for record in failures
            for classification in record["failure_classifications"]
        }
    )
    receipt = {
        "schema_version": "adbc-quspin-07-spatial-candidate-result-v1",
        "problem_id": "ADBC-QUSPIN-07",
        "workflow_id": "QUSPIN-WF-04",
        "evaluation_kind": "workflow_correctness_only",
        "outcome": "pass" if not failures else "fail",
        "candidate_conclusion_available": True,
        "candidate": identity,
        "evaluated_case_count": len(cases),
        "required_execution_count": len(cases) * len(EXECUTION_MODES),
        "completed_execution_count": len(records),
        "failed_execution_count": len(failures),
        "failure_classifications": classifications,
        "records": records,
        "public_call_counts": total_counts,
        "candidate_accessed": True,
        "candidate_imported": True,
        "candidate_executed": True,
        "performance_measured": False,
        "performance_trial_count": 0,
        "duration_recorded": False,
        "nonclaims": [
            "This is a workflow correctness result, not a performance result.",
            "No acceleration, scaling advantage, optimization success, or newly tractable capability is established.",
            "A failure at an exactly degenerate Hamiltonian is a scientific-workflow domain or numerical failure; Candidate-specific documentation must be reviewed separately before calling it a formula error inside the package's declared domain.",
        ],
    }
    return receipt, raw_arrays


def run_candidate_correctness(
    adapter_loader: Callable[[], Q07CandidateAdapter],
) -> dict[str, Any]:
    """Evaluate exactly three cases in eager and compiled modes, without time."""

    receipt, _ = _execute_candidate_correctness(adapter_loader)
    return receipt


def run_candidate_correctness_with_arrays(
    adapter_loader: Callable[[], Q07CandidateAdapter],
) -> tuple[dict[str, Any], dict[str, Array]]:
    """Return the receipt plus complete raw arrays for an evidence archive."""

    return _execute_candidate_correctness(adapter_loader)


__all__ = [
    "CASE_IDS",
    "EXECUTION_MODES",
    "PUBLIC_OPERATIONS",
    "Q07CandidateAdapter",
    "Q07CandidateCorrectnessError",
    "Q07CandidateResult",
    "Q07Case",
    "build_case",
    "build_cases",
    "grade_result",
    "run_candidate_correctness",
    "run_candidate_correctness_with_arrays",
]
