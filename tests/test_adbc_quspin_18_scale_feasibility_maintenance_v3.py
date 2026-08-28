"""Append-only closure for the Q18 scale-feasibility v2 review failure."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
REVIEW_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-review-20260828.json"
)
PLAN_RELATIVE = "docs/performance/quspin/adbc-quspin-18-scale-plan-v2.md"
FIRST_TEST_RELATIVE = "tests/test_adbc_quspin_18_scale_feasibility_review.py"
FIRST_FAIL_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-independent-review-failed-20260828.json"
)
V2_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-maintenance-v2-20260828.json"
)
V2_TEST_RELATIVE = "tests/test_adbc_quspin_18_scale_feasibility_maintenance_v2.py"
V2_FAIL_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-maintenance-v2-independent-review-failed-20260828.json"
)
V3_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "spectral-inverse-scale-feasibility-maintenance-v3-20260828.json"
)
V3_TEST_RELATIVE = "tests/test_adbc_quspin_18_scale_feasibility_maintenance_v3.py"

REVIEW = ROOT / REVIEW_RELATIVE
PLAN = ROOT / PLAN_RELATIVE
V2 = ROOT / V2_RELATIVE
V2_TEST = ROOT / V2_TEST_RELATIVE
V3 = ROOT / V3_RELATIVE

EXPECTED_IDENTITIES = {
    REVIEW_RELATIVE: {
        "sha256": "9c48e0030fdbea3239cb2fa2d5c0b96978c42457ad9331903ba9712726704e34",
        "git_blob": "c6727b4a7d85b80257c43edc742db41edd33a823",
        "size_bytes": 8503,
    },
    PLAN_RELATIVE: {
        "sha256": "f6679d56137aeaca8bb45092314baf983ee29b09935f83883b5b643faba06307",
        "git_blob": "9201e0ae71aaa04e2a0825010f3131c53a308c2e",
        "size_bytes": 3995,
    },
    FIRST_TEST_RELATIVE: {
        "sha256": "4c8962c7090ad50aa607d026f740da5bbdceb5e43f8e2a164df1eda75a17705d",
        "git_blob": "bbe9bed3b38c5053e39571b46f893e3c24f16aac",
        "size_bytes": 5638,
    },
    FIRST_FAIL_RELATIVE: {
        "sha256": "bfafe1ffa6a12083aa55fe22e61db760c403693b330aacc634581320ad6c0fbb",
        "git_blob": "8702b1c0400e900f7baa445e08fc663a44988f3b",
        "size_bytes": 14587,
    },
    V2_RELATIVE: {
        "sha256": "c620e36fe362de3de30d2ff93c9d0fe5ffad6b4559dca397b922cb51abbc24f5",
        "git_blob": "8b343bfda2e23953b08d69a94e64c6b7a8711b07",
        "size_bytes": 6320,
    },
    V2_TEST_RELATIVE: {
        "sha256": "3e634cddb6ee75ac8224c4085d5f198674e7b9690d517e20c3acae256ff91862",
        "git_blob": "e28cc9046ba3beef658676817c35458651361648",
        "size_bytes": 22873,
    },
    V2_FAIL_RELATIVE: {
        "sha256": "77f777aaf51a2c6182a3a35d72e8a3e01d2d43a8a421137de408fd5188d6f36c",
        "git_blob": "8782dcb5da31e163d444ba2b399744c717c835f2",
        "size_bytes": 12632,
    },
}
EXPECTED_ALGORITHMS = [
    "sparse or matrix-free Hamiltonian action",
    "block Lanczos, block Krylov or an equivalent low-energy eigensubspace method",
    "proof that the registered energy window contains no omitted states",
    "Krylov, Chebyshev or error-bounded rational matrix-function action for complete broadened profiles",
    "rotation-invariant low-rank subspace evidence instead of dense projector storage",
    "analytic adjoint or matrix-function Frechet derivatives",
]


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AssertionError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=lambda token: (_ for _ in ()).throw(
            AssertionError(f"non-finite JSON token: {token}")
        ),
    )
    assert isinstance(value, dict)
    return value


def _identity(data: bytes) -> dict[str, Any]:
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": hashlib.sha1(
            f"blob {len(data)}\0".encode("ascii") + data,
            usedforsecurity=False,
        ).hexdigest(),
        "size_bytes": len(data),
    }


def _assert_file(relative: str, expected: dict[str, Any]) -> None:
    token = PurePosixPath(relative)
    assert not token.is_absolute() and ".." not in token.parts
    path = ROOT / relative
    assert path.is_file() and not path.is_symlink()
    assert _identity(path.read_bytes()) == expected


def _binding(relative: str) -> dict[str, Any]:
    return {"path": relative, **EXPECTED_IDENTITIES[relative]}


def _load_v2_module() -> ModuleType:
    specification = importlib.util.spec_from_file_location(
        "q18_scale_maintenance_v2_frozen", V2_TEST
    )
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _validate_frozen_v2(
    review: dict[str, Any],
    maintenance: dict[str, Any],
) -> None:
    assert maintenance["schema_version"] == (
        "adbc-quspin-18-spectral-inverse-scale-feasibility-maintenance-v2"
    )
    assert maintenance["recorded_at_utc"] == "2026-08-28T06:31:45Z"
    assert maintenance["problem_id"] == "ADBC-QUSPIN-18"
    assert maintenance["workflow_id"] == "QUSPIN-WF-15"
    assert maintenance["maintenance_kind"] == (
        "append_only_test_and_evidence_binding_repair_after_independent_fail"
    )
    assert maintenance["status"] == "repair_implemented_pending_independent_review"
    assert maintenance["scale_plan_binding"] == _binding(PLAN_RELATIVE)
    test_binding = maintenance["regression_requirements"]["test_source"]
    assert test_binding == _binding(V2_TEST_RELATIVE)
    assert review["L6_structure"]["required_algorithm_class"] == EXPECTED_ALGORITHMS

    module = _load_v2_module()
    module._validate(review, maintenance, plan_bytes=PLAN.read_bytes())


def _validate_v3(
    record: dict[str, Any],
    *,
    review: dict[str, Any],
    maintenance: dict[str, Any],
) -> None:
    assert set(record) == {
        "schema_version",
        "recorded_at_utc",
        "problem_id",
        "workflow_id",
        "maintenance_kind",
        "validation_state",
        "base_benchmark_identity",
        "append_only_chain",
        "immutable_file_bindings",
        "validation_contract",
        "action_counts",
        "nonclaims",
    }
    assert record["schema_version"] == (
        "adbc-quspin-18-spectral-inverse-scale-feasibility-maintenance-v3"
    )
    assert record["recorded_at_utc"] == "2026-08-28T06:46:06Z"
    assert record["problem_id"] == "ADBC-QUSPIN-18"
    assert record["workflow_id"] == "QUSPIN-WF-15"
    assert record["maintenance_kind"] == (
        "append_only_exact_identity_and_closed_status_successor"
    )
    assert record["validation_state"] == "repair_implemented_pending_independent_review"
    assert record["base_benchmark_identity"] == {
        "commit": "9f42cdab00dcf809be6780833947c9c3871efd8b",
        "tree": "219b751c241f96af4bbcaa0a22473dadfc845fef",
    }
    chain = record["append_only_chain"]
    assert set(chain) == {
        "predecessor",
        "predecessor_independent_review",
        "predecessor_authority",
        "historical_records_rewritten",
        "resolution_order",
        "current_authority",
    }
    assert chain["predecessor"] == _binding(V2_RELATIVE)
    assert chain["predecessor_independent_review"] == {
        **_binding(V2_FAIL_RELATIVE),
        "decision": "FAIL",
    }
    assert chain["predecessor_authority"] == "rejected_validation_predecessor"
    assert chain["historical_records_rewritten"] is False
    assert chain["resolution_order"] == [V2_RELATIVE, V3_RELATIVE]
    assert chain["current_authority"] == {
        "path": V3_RELATIVE,
        "scope": "Q18_scale_feasibility_status_only",
        "independent_review": "pending",
    }
    expected_immutable = {
        role: _binding(relative)
        for role, relative in {
            "scale_review": REVIEW_RELATIVE,
            "scale_plan": PLAN_RELATIVE,
            "initial_test": FIRST_TEST_RELATIVE,
            "initial_fail_review": FIRST_FAIL_RELATIVE,
            "v2_maintenance": V2_RELATIVE,
            "v2_test": V2_TEST_RELATIVE,
            "v2_fail_review": V2_FAIL_RELATIVE,
        }.items()
    }
    assert record["immutable_file_bindings"] == expected_immutable
    for relative, expected in EXPECTED_IDENTITIES.items():
        _assert_file(relative, expected)

    contract = record["validation_contract"]
    assert set(contract) == {
        "all_immutable_inputs_exactly_bound",
        "v2_top_level_identity_fields_closed",
        "plan_binding_closed",
        "test_source_binding_closed",
        "L6_algorithm_class_exact",
        "required_regression_attack_ids",
        "regression_test_binding",
    }
    assert contract["all_immutable_inputs_exactly_bound"] is True
    assert contract["v2_top_level_identity_fields_closed"] is True
    assert contract["plan_binding_closed"] is True
    assert contract["test_source_binding_closed"] is True
    assert contract["L6_algorithm_class_exact"] is True
    assert contract["required_regression_attack_ids"] == [
        "BIND-PLAN",
        "BIND-TEST",
        "L6-ALGORITHM",
        "SCHEMA",
        "PROBLEM",
        "WORKFLOW",
        "KIND",
        "TIMESTAMP",
    ]
    test_binding = contract["regression_test_binding"]
    assert set(test_binding) == {"path", "sha256", "git_blob", "size_bytes"}
    assert test_binding["path"] == V3_TEST_RELATIVE
    _assert_file(
        V3_TEST_RELATIVE,
        {key: test_binding[key] for key in ("sha256", "git_blob", "size_bytes")},
    )
    assert record["action_counts"] == {
        "candidate_repository_read_count": 0,
        "candidate_artifact_read_count": 0,
        "candidate_import_count": 0,
        "candidate_call_count": 0,
        "scientific_solver_run_count": 0,
        "performance_timing_count": 0,
        "official_performance_trial_count": 0,
    }
    assert record["nonclaims"] == [
        "The first review, both maintenance attempts and both independent FAIL reviews remain immutable history.",
        "This v3 repair has not passed a fresh independent review.",
        "Only L4/P3 correctness has a reviewed numeric reference; P6, P12 and L6 remain unregistered and not run.",
        "No Candidate was read, imported, called, evaluated or timed by this maintenance step.",
        "No acceleration, scaling or newly tractable capability is established or authorized.",
    ]
    _validate_frozen_v2(review, maintenance)


def test_v3_append_only_scale_repair() -> None:
    _validate_v3(_load(V3), review=_load(REVIEW), maintenance=_load(V2))


def _mutated_v2(field: str, value: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    review = _load(REVIEW)
    maintenance = _load(V2)
    maintenance[field] = value
    return review, maintenance


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "forged-schema"),
        ("problem_id", "ADBC-QUSPIN-99"),
        ("workflow_id", "QUSPIN-WF-99"),
        ("maintenance_kind", "performance_authorization"),
        ("recorded_at_utc", "2099-01-01T00:00:00Z"),
    ],
)
def test_v2_identity_field_changes_are_rejected(field: str, value: Any) -> None:
    review, maintenance = _mutated_v2(field, value)
    with pytest.raises(AssertionError):
        _validate_v3(_load(V3), review=review, maintenance=maintenance)


def test_unknown_plan_or_test_binding_authorization_is_rejected() -> None:
    for key_path in ("scale_plan_binding", "test_source"):
        review = _load(REVIEW)
        maintenance = _load(V2)
        if key_path == "scale_plan_binding":
            target = maintenance[key_path]
        else:
            target = maintenance["regression_requirements"][key_path]
        target["performance_and_acceleration_authorized"] = True
        with pytest.raises(AssertionError):
            _validate_v3(_load(V3), review=review, maintenance=maintenance)


def test_dense_full_matrix_L6_substitution_is_rejected() -> None:
    review = _load(REVIEW)
    maintenance = _load(V2)
    review["L6_structure"]["required_algorithm_class"] = [
        "dense full-matrix diagonalization"
    ]
    with pytest.raises(AssertionError):
        _validate_v3(_load(V3), review=review, maintenance=maintenance)


def test_unknown_v3_authority_or_claim_is_rejected() -> None:
    for section, key in (
        ("append_only_chain", "alternate_authority"),
        ("validation_contract", "performance_authorized"),
        ("action_counts", "hidden_performance_trials"),
    ):
        record = deepcopy(_load(V3))
        record[section][key] = True
        with pytest.raises(AssertionError):
            _validate_v3(record, review=_load(REVIEW), maintenance=_load(V2))

