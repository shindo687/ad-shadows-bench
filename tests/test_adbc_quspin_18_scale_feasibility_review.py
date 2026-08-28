"""Static and combinatorial checks for the Q18 scale-feasibility append."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = (
    ROOT
    / "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-review-20260828.json"
)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load() -> dict[str, object]:
    return json.loads(
        REVIEW.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=lambda token: (_ for _ in ()).throw(
            ValueError(f"non-finite JSON token: {token}")
        ),
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _spin_seven_halves_block_dimensions(site_count: int) -> dict[int, int]:
    coefficients = [1]
    for _ in range(site_count):
        updated = [0] * (len(coefficients) + 7)
        for degree, value in enumerate(coefficients):
            for local_index in range(8):
                updated[degree + local_index] += value
        coefficients = updated
    maximum_total_sz = 7 * site_count // 2
    return {
        maximum_total_sz - degree: dimension
        for degree, dimension in enumerate(coefficients)
    }


def test_review_sources_are_exact_and_candidate_independent() -> None:
    review = _load()
    assert review["base_benchmark_identity"] == {
        "commit": "9f42cdab00dcf809be6780833947c9c3871efd8b",
        "tree": "219b751c241f96af4bbcaa0a22473dadfc845fef",
    }
    for binding in review["source_bindings"]:
        assert _sha256(ROOT / binding["path"]) == binding["sha256"]
    assert review["review_actions"] == {
        "candidate_repository_read_count": 0,
        "candidate_import_count": 0,
        "candidate_call_count": 0,
        "scientific_solver_run_count": 0,
        "performance_timing_count": 0,
        "official_performance_trial_count": 0,
    }


def test_L6_block_dimensions_and_dense_storage_are_recomputed() -> None:
    review = _load()
    structure = review["L6_structure"]
    dimensions = _spin_seven_halves_block_dimensions(6)
    assert len(dimensions) == 43
    assert sum(dimensions.values()) == 8**6 == structure["full_hilbert_dimension"]
    assert dimensions[0] == 18152
    expected_largest = {
        (row["total_Sz"], row["dimension"])
        for row in structure["largest_blocks"]
    }
    assert expected_largest == {
        (0, 18152),
        (1, 17892),
        (-1, 17892),
        (2, 17136),
        (-2, 17136),
        (3, 15946),
        (-3, 15946),
        (4, 14412),
        (-4, 14412),
    }
    storage = structure["dense_float64_storage_bytes"]
    assert storage["full_matrix"] == (8**6) ** 2 * 8
    assert storage["largest_single_block"] == dimensions[0] ** 2 * 8
    assert storage["all_blocks"] == sum(value**2 for value in dimensions.values()) * 8
    assert storage["nonnegative_total_Sz_blocks"] == sum(
        dimensions[total_sz] ** 2 for total_sz in range(22)
    ) * 8


def test_L6_sparse_upper_bound_is_recomputed() -> None:
    review = _load()
    structure = review["L6_structure"]
    nonzero_upper_bound = 8**6 + 9 * 2 * 7**2 * 8**4
    assert structure["structured_nonzero_upper_bound"] == nonzero_upper_bound
    expected_csr_bytes = nonzero_upper_bound * (8 + 4) + (8**6 + 1) * 4
    assert structure["estimated_CSR_float64_int32_bytes_including_row_pointer"] == (
        expected_csr_bytes
    )


def test_L2_P3_is_rejected_as_a_scientific_scaling_point() -> None:
    review = _load()
    defect = review["L2_P3_defect"]
    assert defect["classification"] == "scientific_scale_definition_error"
    assert defect["allowed_as_fixed_P3_scaling_point"] is False
    assert defect["historical_frozen_spec_rewritten"] is False
    scales = [row["scale"] for row in review["recommended_minimum_scale_sequence"]]
    assert scales == ["L4/P3", "L4/P6", "L4/P12", "L6/P3"]
    assert "L2/P3" not in scales


def test_P12_remains_unregistered_until_identifiability_is_proved() -> None:
    review = _load()
    p12 = review["P12_L4_definition"]
    assert p12["parameter_count"] == len(p12["parameter_names"]) == 12
    assert len(set(p12["parameter_names"])) == 12
    assert p12["execution_status"] == "proposed_not_registered_for_execution"
    assert p12["performance_status"] == "not_run"
    assert p12["symmetric_P3_embedding_may_be_used_as_target_without_rank_evidence"] is False
    p3 = review["current_L4_P3_evidence"]
    assert p3["scaled_jacobian_rank"] == 3
    assert p3["J1_J2_column_angle_degrees"] < 1.0
    assert p3["scaled_jacobian_condition_number"] > 100.0
    assert p3["globally_identifiable_claimed"] is False


def test_no_performance_or_capability_claim_is_opened() -> None:
    review = _load()
    readiness = review["claim_readiness"]
    assert readiness["official_performance_trial_count"] == 0
    for key in (
        "L4_P3_acceleration",
        "parameter_scaling",
        "system_size_scaling",
        "newly_tractable_capability",
    ):
        assert readiness[key] == "not established"
    assert review["strong_non_AD_comparator"][
        "coordinate_finite_difference_is_official_performance_comparator"
    ] is False
    assert review["strong_non_AD_comparator"][
        "unblocked_dense_full_space_failure_may_support_newly_tractable_claim"
    ] is False

