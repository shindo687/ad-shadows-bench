"""Candidate-isolated tests for the neutral Q07 workflow evaluator."""

from __future__ import annotations

from collections import Counter

import numpy as np

from adapters.quspin_q07_spatial_workflow import (
    CASE_IDS,
    EXECUTION_MODES,
    PUBLIC_OPERATIONS,
    Q07CandidateResult,
    build_case,
    build_cases,
    grade_result,
    run_candidate_correctness,
)


def _good_result(case, mode: str) -> Q07CandidateResult:
    return Q07CandidateResult(
        case_id=case.case_id,
        execution_mode=mode,
        objective=np.asarray(case.reference_objective, dtype=np.float64),
        gradient=np.array(case.reference_gradient, copy=True),
        correlation_curve=np.array(case.reference_curve, copy=True),
        energies=np.array(case.reference_energies, copy=True),
        public_operations_used=PUBLIC_OPERATIONS,
        public_call_counts={name: 1 for name in PUBLIC_OPERATIONS},
    )


def _grade(case, result, *, requested_mode: str | None = None):
    mode = result.execution_mode if requested_mode is None else requested_mode
    return grade_result(
        case,
        result,
        requested_execution_mode=mode,
        observed_public_call_counts={name: 1 for name in PUBLIC_OPERATIONS},
        observed_call_counts_valid=True,
    )


class _GoodAdapter:
    adapter_id = "candidate-isolated-good"

    def __init__(self) -> None:
        self.calls: Counter[str] = Counter()

    def artifact_identity(self):
        return {
            "adapter_id": self.adapter_id,
            "candidate_commit": "1" * 40,
            "candidate_tree": "2" * 40,
            "candidate_version": "test",
            "artifact_sha256": "3" * 64,
        }

    def evaluate(self, case, *, execution_mode):
        self.calls.update(PUBLIC_OPERATIONS)
        return _good_result(case, execution_mode)

    def call_counts(self):
        return {name: int(self.calls[name]) for name in PUBLIC_OPERATIONS}


def test_frozen_case_inventory_and_scales() -> None:
    cases = build_cases()
    assert tuple(case.case_id for case in cases) == CASE_IDS
    assert [case.site_count for case in cases] == [16, 100, 100]
    assert [case.control_count for case in cases] == [16, 16, 100]
    assert [case.times.size for case in cases] == [61, 901, 901]
    assert all(case.minimum_adjacent_eigenvalue_gap < 2.0e-15 for case in cases)
    assert all(np.all(np.isfinite(case.reference_gradient)) for case in cases)


def test_case_arrays_are_read_only_and_complete() -> None:
    case = build_case(CASE_IDS[0])
    for array in (
        case.times,
        case.coefficients,
        case.target_coefficients,
        case.target_curve,
        case.weights,
        case.constant_hamiltonian,
        case.hamiltonian_directions,
        case.reference_gradient,
        case.reference_curve,
        case.reference_energies,
    ):
        assert array.flags.writeable is False
        assert np.all(np.isfinite(array))
    assert case.hamiltonian_directions.shape == (16, 16, 16)
    assert case.reference_gradient.shape == (16,)


def test_exact_reference_result_passes_every_check() -> None:
    case = build_case(CASE_IDS[0])
    record = _grade(case, _good_result(case, "eager"))
    assert record["outcome"] == "pass"
    assert record["failed_check_count"] == 0
    assert record["metrics"]["complete_gradient_maximum_absolute_error"] == 0.0


def test_nonfinite_complete_gradient_is_a_scientific_workflow_failure() -> None:
    case = build_case(CASE_IDS[0])
    raw = _good_result(case, "eager")
    result = Q07CandidateResult(
        **{
            **raw.__dict__,
            "gradient": np.full(case.control_count, np.nan, dtype=np.float64),
        }
    )
    record = _grade(case, result)
    assert record["outcome"] == "fail"
    assert record["metrics"]["nonfinite_gradient_coordinate_count"] == 16
    assert "scientific_workflow_domain_or_numerical_failure" in record[
        "failure_classifications"
    ]


def test_one_wrong_gradient_coordinate_is_rejected() -> None:
    case = build_case(CASE_IDS[0])
    raw = _good_result(case, "jit")
    bad_gradient = np.array(raw.gradient, copy=True)
    bad_gradient[7] += 4.0e-8
    result = Q07CandidateResult(**{**raw.__dict__, "gradient": bad_gradient})
    record = _grade(case, result)
    assert record["outcome"] == "fail"
    assert "scientific_numerical_error" in record["failure_classifications"]


def test_wrong_shape_dtype_identity_and_public_set_are_rejected() -> None:
    case = build_case(CASE_IDS[0])
    raw = _good_result(case, "eager")
    result = Q07CandidateResult(
        case_id="wrong",
        execution_mode="eager",
        objective=np.asarray(raw.objective, dtype=np.float32),
        gradient=np.asarray(raw.gradient[:-1], dtype=np.float32),
        correlation_curve=raw.correlation_curve,
        energies=raw.energies,
        public_operations_used=("eigensystem",),
        public_call_counts={"eigensystem": 1},
    )
    record = _grade(case, result)
    assert record["outcome"] == "fail"
    assert "interface_engineering_error" in record["failure_classifications"]


def test_neutral_orchestration_covers_all_cases_and_modes() -> None:
    result = run_candidate_correctness(_GoodAdapter)
    assert result["outcome"] == "pass"
    assert result["evaluated_case_count"] == 3
    assert result["required_execution_count"] == 6
    assert result["completed_execution_count"] == 6
    assert result["failed_execution_count"] == 0
    assert {(item["case_id"], item["execution_mode"]) for item in result["records"]} == {
        (case_id, mode) for case_id in CASE_IDS for mode in EXECUTION_MODES
    }
    assert result["public_call_counts"] == {
        name: 6 for name in PUBLIC_OPERATIONS
    }
    assert result["performance_measured"] is False
    assert result["performance_trial_count"] == 0
    assert result["duration_recorded"] is False


def test_requested_jit_mode_cannot_be_relabelled_as_eager() -> None:
    case = build_case(CASE_IDS[0])
    record = _grade(
        case,
        _good_result(case, "eager"),
        requested_mode="jit",
    )
    assert record["outcome"] == "fail"
    check = next(
        item for item in record["checks"] if item["check_id"] == "result.execution_mode"
    )
    assert check["metrics"] == {
        "requested_execution_mode": "jit",
        "observed_execution_mode": "eager",
    }


def test_zero_aggregate_counts_cannot_override_positive_execution_claims() -> None:
    class FalseAggregateAdapter(_GoodAdapter):
        def call_counts(self):
            return {name: 0 for name in PUBLIC_OPERATIONS}

    result = run_candidate_correctness(FalseAggregateAdapter)
    assert result["outcome"] == "fail"
    assert result["failed_execution_count"] == 6
    assert result["public_call_counts"] == {
        name: 0 for name in PUBLIC_OPERATIONS
    }


def test_candidate_exception_is_sanitized_and_classified() -> None:
    class BrokenAdapter(_GoodAdapter):
        def evaluate(self, case, *, execution_mode):
            raise RuntimeError("local path or secret-like diagnostic must not escape")

    result = run_candidate_correctness(BrokenAdapter)
    assert result["outcome"] == "fail"
    assert result["failed_execution_count"] == 6
    for record in result["records"]:
        assert record["exception_type"] == "RuntimeError"
        assert record["exception_message_recorded"] is False
        assert "interface_engineering_error" in record["failure_classifications"]
