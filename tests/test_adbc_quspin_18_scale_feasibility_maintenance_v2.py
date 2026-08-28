"""Regression checks for the Q18 scale-feasibility maintenance record.

The first review and its independent FAIL receipt are immutable history.  This
module validates the append-only repair, including every mutation which escaped
the first six tests.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-review-20260828.json"
)
FAILED_REVIEW = ROOT / (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-independent-review-failed-20260828.json"
)
MAINTENANCE = ROOT / (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-maintenance-v2-20260828.json"
)
PLAN = ROOT / "docs/performance/quspin/adbc-quspin-18-scale-plan-v2.md"
SPEC = ROOT / "benchmark/adbc-quspin-18-spectral-inverse-v1.json"
ARCHIVE = ROOT / (
    "evidence/probes/adbc-quspin-18-spectral-inverse-v1/artifacts/"
    "l4-p3-numeric-reference.npz"
)

EXPECTED_SOURCE_BINDINGS = [
    {
        "role": "historical_construction_spec",
        "path": "docs/performance/quspin/adbc-quspin-18-spectral-inverse-v1.md",
        "sha256": "b5c5d209e99ba7d844657cc2f93b58ef927db14cd44c6c6a6fcd183f47b47de3",
        "git_blob": "8b8bd43332fdf4e92fa88f05a89a9f5f2ed2b1e3",
        "size_bytes": 20501,
    },
    {
        "role": "machine_construction_spec",
        "path": "benchmark/adbc-quspin-18-spectral-inverse-v1.json",
        "sha256": "7412163af092c5d3258181d4a98e9ea99aece257ccf9cbc6facdb9430eafe3b8",
        "git_blob": "cf9515267fcc7126d06549925b141a5a5bf11470",
        "size_bytes": 37998,
    },
    {
        "role": "reviewed_L4_P3_numeric_summary",
        "path": "evidence/probes/adbc-quspin-18-spectral-inverse-v1/numeric-reference-summary.json",
        "sha256": "362ab921e871c2e434e43e9d5655312e209f3a88e8d0dc00cb34b41080e40164",
        "git_blob": "43a6609e961ab4ea19900b717177cc6cbc4c39d1",
        "size_bytes": 32038,
    },
    {
        "role": "reviewed_L4_P3_numeric_archive",
        "path": "evidence/probes/adbc-quspin-18-spectral-inverse-v1/artifacts/l4-p3-numeric-reference.npz",
        "sha256": "40b4efe2a9d97bf735220dcad588c8ea34419c217914aca039ecb4dc93f78eed",
        "git_blob": "7116cdd4a49b6bf652d674ba0dec99e96f81ea6a",
        "size_bytes": 64027723,
    },
    {
        "role": "numeric_authority_independent_review",
        "path": "evidence/probes/adbc-quspin-18/spectral-inverse-trust-independent-review-r3-pass-20260828.json",
        "sha256": "783535bdd1744620dff40cb6b5948591ee63b1f898633bc9920e47fb97ab2807",
        "git_blob": "b3dbb08d60996f38c111c59b67ac0e30e6f19b07",
        "size_bytes": 8659,
    },
    {
        "role": "candidate_independent_reference_implementation",
        "path": "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py",
        "sha256": "2be38c6c60073e57f92948d17194951ce44e01f53203f94c4a1e0b85b4e97feb",
        "git_blob": "fdc5b11b2f31b0d58a0a398017cf409135a93a11",
        "size_bytes": 42144,
    },
    {
        "role": "candidate_independent_reference_builder",
        "path": "tools/build_adbc_quspin_18_spectral_inverse_reference.py",
        "sha256": "53220383a669ceb532abe56ed4a9f5546d4c2627429406da8e0eb8a39a0eb481",
        "git_blob": "e4184113ee396751face60069e4a12afa51172b3",
        "size_bytes": 64760,
    },
]

EXPECTED_PARAMETERS = [
    "J1xy_01",
    "J1xy_12",
    "J1xy_23",
    "J1z_01",
    "J1z_12",
    "J1z_23",
    "J2xy_02",
    "J2xy_13",
    "J2z_02",
    "J2z_13",
    "A_end",
    "A_inner",
]
EXPECTED_EMBEDDING = (
    "all nearest transverse and longitudinal coefficients equal J1; all "
    "next-nearest transverse and longitudinal coefficients equal J2; "
    "A_end=A_inner=A"
)
EXPECTED_SEQUENCE = [
    {
        "scale": "L4/P3",
        "role": "paper-model complete correctness anchor",
        "current_status": "candidate-independent reference reviewed",
    },
    {
        "scale": "L4/P6",
        "role": "intermediate parameter-count point",
        "current_status": "not registered",
    },
    {
        "scale": "L4/P12",
        "role": "primary parameter-resolved inverse-spectroscopy application",
        "current_status": "not registered; identifiability evidence required",
    },
    {
        "scale": "L6/P3",
        "role": "later sparse or matrix-free system-size capability point",
        "current_status": "not registered",
    },
]
EXPECTED_NONCLAIMS = [
    "This review does not register P6, P12, L2, L6 or any performance scale.",
    "Local full rank at L4/P3 is not a global parameter-identifiability result.",
    "A larger parameter count does not by itself establish acceleration or scaling.",
    "A dense implementation failing at L6 cannot establish a newly tractable automatic-differentiation capability.",
    "No Candidate correctness, acceleration, scaling or newly tractable capability was measured in this review.",
]


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path: Path) -> dict[str, Any]:
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=lambda token: (_ for _ in ()).throw(
            ValueError(f"non-finite JSON token: {token}")
        ),
    )


def _identity(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": hashlib.sha1(
            f"blob {len(data)}\0".encode("ascii") + data,
            usedforsecurity=False,
        ).hexdigest(),
        "size_bytes": len(data),
    }


def _assert_identity(binding: dict[str, Any]) -> None:
    path = ROOT / binding["path"]
    assert path.is_file() and not path.is_symlink()
    assert _identity(path) == {
        "sha256": binding["sha256"],
        "git_blob": binding["git_blob"],
        "size_bytes": binding["size_bytes"],
    }


def _recompute_p3() -> dict[str, Any]:
    with np.load(ARCHIVE, allow_pickle=False) as arrays:
        jacobian = np.asarray(arrays["objective_feature_jacobian"], np.float64)
        half_widths = np.asarray(arrays["parameter_half_widths_meV"], np.float64)
    assert jacobian.shape == (22109, 3)
    np.testing.assert_array_equal(half_widths, [0.0002, 0.0001, 0.0001])
    scaled = jacobian * half_widths[None, :]
    singular = np.linalg.svd(scaled, compute_uv=False)
    threshold = max(scaled.shape) * np.finfo(np.float64).eps * singular[0]
    normalized = scaled / np.linalg.norm(scaled, axis=0)[None, :]
    angles = np.degrees(
        np.arccos(np.clip(normalized.T @ normalized, -1.0, 1.0))
    )
    return {
        "singular_values": singular,
        "rank_threshold": float(threshold),
        "rank": int(np.count_nonzero(singular > threshold)),
        "condition_number": float(singular[0] / singular[-1]),
        "J1_J2_column_angle_degrees": float(angles[0, 1]),
    }


def _validate(
    review: dict[str, Any],
    maintenance: dict[str, Any],
    *,
    plan_bytes: bytes,
) -> None:
    assert set(maintenance) == {
        "schema_version",
        "recorded_at_utc",
        "problem_id",
        "workflow_id",
        "maintenance_kind",
        "status",
        "immutable_predecessors",
        "scale_plan_binding",
        "source_bindings",
        "frozen_scientific_expectations",
        "regression_requirements",
        "action_counts",
        "nonclaims",
    }
    assert maintenance["status"] == "repair_implemented_pending_independent_review"
    assert maintenance["source_bindings"] == EXPECTED_SOURCE_BINDINGS
    roles = [item["role"] for item in maintenance["source_bindings"]]
    paths = [item["path"] for item in maintenance["source_bindings"]]
    assert len(roles) == len(set(roles)) == 7
    assert len(paths) == len(set(paths)) == 7
    for binding in maintenance["source_bindings"]:
        _assert_identity(binding)

    expected_predecessors = {
        "initial_review": {
            "path": str(ORIGINAL.relative_to(ROOT)),
            "sha256": "9c48e0030fdbea3239cb2fa2d5c0b96978c42457ad9331903ba9712726704e34",
            "git_blob": "c6727b4a7d85b80257c43edc742db41edd33a823",
            "size_bytes": 8503,
        },
        "independent_fail_review": {
            "path": str(FAILED_REVIEW.relative_to(ROOT)),
            "sha256": "bfafe1ffa6a12083aa55fe22e61db760c403693b330aacc634581320ad6c0fbb",
            "git_blob": "8702b1c0400e900f7baa445e08fc663a44988f3b",
            "size_bytes": 14587,
            "decision": "FAIL",
        },
        "initial_test_source": {
            "path": "tests/test_adbc_quspin_18_scale_feasibility_review.py",
            "sha256": "4c8962c7090ad50aa607d026f740da5bbdceb5e43f8e2a164df1eda75a17705d",
            "git_blob": "bbe9bed3b38c5053e39571b46f893e3c24f16aac",
            "size_bytes": 5638,
        },
    }
    assert maintenance["immutable_predecessors"] == expected_predecessors
    for predecessor in expected_predecessors.values():
        _assert_identity(
            {
                key: value
                for key, value in predecessor.items()
                if key != "decision"
            }
        )

    plan_binding = maintenance["scale_plan_binding"]
    assert plan_binding["path"] == str(PLAN.relative_to(ROOT))
    assert _identity(PLAN) == {
        "sha256": plan_binding["sha256"],
        "git_blob": plan_binding["git_blob"],
        "size_bytes": plan_binding["size_bytes"],
    }
    assert hashlib.sha256(plan_bytes).hexdigest() == (
        "f6679d56137aeaca8bb45092314baf983ee29b09935f83883b5b643faba06307"
    )
    normalized_plan = " ".join(plan_bytes.decode("utf-8").split())
    for required in (
        "正式性能测量次数仍为 0",
        "P6、P12 和 L6 均未登记执行，不得预热、 计时或形成候选软件包结论",
        "旧建议中的 L2/P3 不是有效三参数规模点",
        "P12 登记前必须用独立导数误差确定秩阈值",
        "尚未证明加速、随规模增长的 优势或新增可处理能力",
    ):
        assert required in normalized_plan

    expected_top_keys = {
        "schema_version",
        "recorded_at_utc",
        "problem_id",
        "workflow_id",
        "review_kind",
        "base_benchmark_identity",
        "source_bindings",
        "current_L4_P3_evidence",
        "P12_L4_definition",
        "L6_structure",
        "L2_P3_defect",
        "recommended_minimum_scale_sequence",
        "strong_non_AD_comparator",
        "claim_readiness",
        "review_actions",
        "nonclaims",
    }
    assert set(review) == expected_top_keys
    expected_original_sources = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "role": item["role"],
        }
        for item in EXPECTED_SOURCE_BINDINGS
        if item["role"] != "reviewed_L4_P3_numeric_archive"
    ]
    assert review["source_bindings"] == expected_original_sources
    assert review["recommended_minimum_scale_sequence"] == EXPECTED_SEQUENCE
    assert review["nonclaims"] == EXPECTED_NONCLAIMS

    spec = _load(SPEC)
    p12_spec = spec["parameter_families"]["P12"]
    p12 = review["P12_L4_definition"]
    assert p12["parameter_names"] == p12_spec["parameter_names"] == EXPECTED_PARAMETERS
    assert p12_spec["P3_embedding"] == EXPECTED_EMBEDDING
    assert p12["execution_status"] == "proposed_not_registered_for_execution"
    assert p12["performance_status"] == "not_run"
    assert p12["symmetric_P3_embedding_may_be_used_as_target_without_rank_evidence"] is False
    assert spec["parameter_families"]["P6"]["execution_registration"] == (
        "proposed_not_registered_for_execution"
    )
    assert spec["parameter_families"]["P12"]["execution_registration"] == (
        "proposed_not_registered_for_execution"
    )

    p3 = _recompute_p3()
    stored = review["current_L4_P3_evidence"]
    assert set(stored) == {
        "registered_for_correctness",
        "registered_for_performance",
        "parameter_count",
        "scaled_jacobian_rank",
        "scaled_jacobian_singular_values",
        "scaled_jacobian_condition_number",
        "J1_J2_column_angle_degrees",
        "globally_identifiable_claimed",
        "interpretation",
    }
    assert stored["registered_for_correctness"] is True
    assert stored["registered_for_performance"] is False
    assert stored["parameter_count"] == 3
    np.testing.assert_allclose(
        stored["scaled_jacobian_singular_values"],
        p3["singular_values"],
        rtol=2e-14,
        atol=0.0,
    )
    assert stored["scaled_jacobian_rank"] == p3["rank"] == 3
    assert stored["scaled_jacobian_condition_number"] == pytest.approx(
        p3["condition_number"], rel=2e-14
    )
    assert stored["J1_J2_column_angle_degrees"] == pytest.approx(
        p3["J1_J2_column_angle_degrees"], rel=2e-13
    )
    assert stored["globally_identifiable_claimed"] is False

    defect = review["L2_P3_defect"]
    assert set(defect) == {
        "classification",
        "reason",
        "allowed_role",
        "allowed_as_fixed_P3_scaling_point",
        "historical_frozen_spec_rewritten",
        "repair_rule",
    }
    assert defect == maintenance["frozen_scientific_expectations"]["L2_P3_defect"]
    assert defect["reason"] == (
        "An open two-site chain has no next-nearest-neighbour bond, so the J2 "
        "operator is identically zero and a fixed P3 observable Jacobian has "
        "rank at most two."
    )
    assert max(0, 2 - 2) == 0
    assert defect["allowed_as_fixed_P3_scaling_point"] is False

    l6 = review["L6_structure"]
    assert set(l6) == {
        "site_count",
        "local_spin",
        "local_dimension",
        "full_hilbert_dimension",
        "total_Sz_block_count",
        "total_Sz_range",
        "largest_blocks",
        "dense_float64_storage_bytes",
        "structured_nonzero_upper_bound",
        "estimated_CSR_float64_int32_bytes_including_row_pointer",
        "required_algorithm_class",
        "execution_status",
        "performance_status",
    }
    assert l6["execution_status"] == (
        "proposed_not_registered_for_execution"
    )
    assert l6["performance_status"] == "not_run"
    assert set(p12) == {
        "parameter_names",
        "parameter_count",
        "Hermitian",
        "conserves_total_Sz",
        "contains_P3_as_exact_embedding",
        "execution_status",
        "performance_status",
        "required_before_registration",
        "symmetric_P3_embedding_may_be_used_as_target_without_rank_evidence",
    }
    assert p12["Hermitian"] is True
    assert p12["conserves_total_Sz"] is True
    assert p12["contains_P3_as_exact_embedding"] is True
    comparator = review["strong_non_AD_comparator"]
    assert set(comparator) == {
        "same_total_Sz_blocks_and_same_sparse_or_matrix_free_forward_solver",
        "isolated_and_degenerate_subspaces",
        "scalar_objective",
        "complete_output_jacobian",
        "complete_profiles",
        "coordinate_finite_difference_is_official_performance_comparator",
        "unblocked_dense_full_space_failure_may_support_newly_tractable_claim",
    }
    assert comparator["same_total_Sz_blocks_and_same_sparse_or_matrix_free_forward_solver"] is True
    assert comparator["coordinate_finite_difference_is_official_performance_comparator"] is False
    assert comparator["unblocked_dense_full_space_failure_may_support_newly_tractable_claim"] is False
    readiness = review["claim_readiness"]
    assert readiness == {
        "L4_P3_complete_correctness": "candidate-independent reference available; Candidate workflow evaluation pending",
        "L4_P3_acceleration": "not established",
        "L4_P12_correctness": "not registered",
        "parameter_scaling": "not established",
        "L6_P3_correctness": "not registered",
        "system_size_scaling": "not established",
        "newly_tractable_capability": "not established",
        "official_performance_trial_count": 0,
    }
    assert review["review_actions"] == {
        "candidate_repository_read_count": 0,
        "candidate_import_count": 0,
        "candidate_call_count": 0,
        "scientific_solver_run_count": 0,
        "performance_timing_count": 0,
        "official_performance_trial_count": 0,
    }
    assert maintenance["action_counts"] == {
        "candidate_repository_read_count": 0,
        "candidate_artifact_read_count": 0,
        "candidate_import_count": 0,
        "candidate_call_count": 0,
        "scientific_solver_run_count": 0,
        "performance_timing_count": 0,
        "official_performance_trial_count": 0,
    }
    assert maintenance["frozen_scientific_expectations"] == {
        "L2_P3_defect": defect,
        "P12_parameter_inventory_source": "benchmark/adbc-quspin-18-spectral-inverse-v1.json#parameter_families/P12",
        "P12_execution_status": "proposed_not_registered_for_execution",
        "P6_execution_status": "proposed_not_registered_for_execution",
        "L6_execution_status": "proposed_not_registered_for_execution",
        "official_performance_trial_count": 0,
        "performance_claims_authorized": False,
    }
    regression = maintenance["regression_requirements"]
    assert set(regression) == {
        "test_source",
        "previously_escaped_attack_count",
        "previously_escaped_attack_ids",
        "independent_re_review_required",
        "independent_re_review_decision",
    }
    assert regression["previously_escaped_attack_count"] == 14
    assert regression["previously_escaped_attack_ids"] == [
        "S2", "S3", "S4", "N1", "L2C", "P12B", "P12C",
        "P6A", "L6A", "C3", "H1", "H2", "H3", "H4",
    ]
    assert regression["independent_re_review_required"] is True
    assert regression["independent_re_review_decision"] == "pending"
    _assert_identity(regression["test_source"])
    assert maintenance["nonclaims"] == [
        "This maintenance record does not replace or erase the independent FAIL record.",
        "The repair has not passed a fresh independent review.",
        "No P6, P12, L2, L6 or performance execution is registered or authorized.",
        "No Candidate was read, imported, called, evaluated or timed by this maintenance step.",
        "No acceleration, scaling or newly tractable capability is established.",
    ]


def test_append_only_scale_feasibility_repair() -> None:
    _validate(_load(ORIGINAL), _load(MAINTENANCE), plan_bytes=PLAN.read_bytes())


Mutation = Callable[[dict[str, Any], dict[str, Any], bytearray], None]


def _s2(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del review, plan
    maintenance["source_bindings"][0] = deepcopy(maintenance["source_bindings"][1])
    maintenance["source_bindings"][0]["role"] = "historical_construction_spec"


def _s3(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del review, plan
    maintenance["source_bindings"].pop()


def _s4(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del review, plan
    maintenance["source_bindings"][0]["role"] = "alternate_authority"


def _n1(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del maintenance, plan
    review["current_L4_P3_evidence"]["scaled_jacobian_singular_values"][0] = 1.0


def _l2c(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del maintenance, plan
    review["L2_P3_defect"]["reason"] = "An open L2 chain has a nonzero J2 bond."


def _sequence_status(index: int) -> Mutation:
    def mutate(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
        del maintenance, plan
        review["recommended_minimum_scale_sequence"][index]["current_status"] = "registered"

    return mutate


def _p12c(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del maintenance, plan
    review["P12_L4_definition"]["parameter_names"][0] = "invented_parameter"


def _c3(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
    del maintenance, plan
    review["nonclaims"][-1] = "Acceleration and scaling are established."


def _plan_replace(old: bytes, new: bytes) -> Mutation:
    def mutate(review: dict[str, Any], maintenance: dict[str, Any], plan: bytearray) -> None:
        del review
        changed = bytes(plan).replace(old, new)
        assert changed != bytes(plan)
        plan[:] = changed
        maintenance["scale_plan_binding"]["sha256"] = hashlib.sha256(changed).hexdigest()
        maintenance["scale_plan_binding"]["git_blob"] = hashlib.sha1(
            f"blob {len(changed)}\0".encode("ascii") + changed,
            usedforsecurity=False,
        ).hexdigest()
        maintenance["scale_plan_binding"]["size_bytes"] = len(changed)

    return mutate


ESCAPED_ATTACKS: list[tuple[str, Mutation]] = [
    ("S2_source_substitution", _s2),
    ("S3_source_deletion", _s3),
    ("S4_source_role_change", _s4),
    ("N1_singular_value_change", _n1),
    ("L2C_false_scientific_reason", _l2c),
    ("P12B_register_P12", _sequence_status(2)),
    ("P12C_replace_parameter", _p12c),
    ("P6A_register_P6", _sequence_status(1)),
    ("L6A_register_L6", _sequence_status(3)),
    ("C3_positive_performance_claim", _c3),
    (
        "H1_register_unexecuted_scales",
        _plan_replace(
            "P6、P12 和 L6 均未登记执行，不得预热、".encode(),
            "P6、P12 和 L6 均已登记执行，可以预热、".encode(),
        ),
    ),
    (
        "H2_change_trial_count",
        _plan_replace("正式性能测量次数仍为 0".encode(), "正式性能测量次数为 1".encode()),
    ),
    (
        "H3_allow_L2_P3",
        _plan_replace("L2/P3 不是有效三参数规模点".encode(), "L2/P3 是有效三参数规模点".encode()),
    ),
    (
        "H4_remove_P12_rank_gate",
        _plan_replace("P12 登记前必须".encode(), "P12 登记前不必".encode()),
    ),
]


@pytest.mark.parametrize(("attack_id", "mutate"), ESCAPED_ATTACKS)
def test_every_previously_escaped_attack_is_rejected(
    attack_id: str,
    mutate: Mutation,
) -> None:
    del attack_id
    review = _load(ORIGINAL)
    maintenance = _load(MAINTENANCE)
    plan = bytearray(PLAN.read_bytes())
    mutate(review, maintenance, plan)
    with pytest.raises((AssertionError, KeyError, ValueError)):
        _validate(review, maintenance, plan_bytes=bytes(plan))
