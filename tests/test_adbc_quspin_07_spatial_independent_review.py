"""Lightweight bindings for the independent Q07 spatial review."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
REVIEW = (
    ROOT
    / "evidence/probes/adbc-quspin-07/"
    "spatial-independent-review-20260828.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def test_q07_spatial_review_has_the_exact_bounded_decision() -> None:
    review = json.loads(REVIEW.read_bytes())
    assert review["schema_version"] == (
        "adbc-quspin-07-spatial-independent-review-v1"
    )
    assert review["problem_id"] == "ADBC-QUSPIN-07"
    assert review["workflow_id"] == "QUSPIN-WF-04"
    assert review["review_decision"] == {
        "decision": "PASS",
        "approved_scope": (
            "Candidate-independent engineering correctness of the frozen "
            "Q07 spatial full-curve inverse objective and its complete "
            "matrix-function gradient at the registered construction scales"
        ),
        "integral_release_ready": False,
        "capability_release_ready": False,
        "performance_release_ready": False,
    }
    assert review["reviewer_independence"] == {
        "role": "independent_reviewer_not_involved_in_Q07_spatial_construction",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_observations_used": False,
        "existing_scientific_evidence_modified": False,
    }


def test_q07_spatial_review_binds_every_reviewed_file() -> None:
    review = json.loads(REVIEW.read_bytes())
    bindings = review["artifact_bindings"]
    assert len(bindings) == 11
    assert len({row["path"] for row in bindings}) == len(bindings)
    assert len({row["role"] for row in bindings}) == len(bindings)
    for row in bindings:
        relative = PurePosixPath(row["path"])
        assert not relative.is_absolute()
        assert ".." not in relative.parts
        path = ROOT / relative
        assert path.is_file(), row
        assert path.stat().st_size == row["size_bytes"], row
        assert _sha256(path) == row["sha256"], row


def test_q07_spatial_review_matches_the_formal_receipt_mechanically() -> None:
    review = json.loads(REVIEW.read_bytes())
    formal_binding = next(
        row for row in review["artifact_bindings"]
        if row["role"] == "formal_construction_receipt"
    )
    formal = json.loads((ROOT / formal_binding["path"]).read_bytes())
    assert formal["candidate_accessed"] is False
    assert formal["performance_measured"] is False
    assert formal["full_scale_complete"] is True
    assert [
        (row["scale"]["site_count"], row["scale"]["time_count"],
         row["scale"]["control_count"])
        for row in formal["full_scale_checks"]
    ] == [(100, 901, 16), (100, 901, 100)]
    assert [
        row["best_mixed_direction_error"]
        for row in formal["full_scale_checks"]
    ] == review["independent_recomputation"][
        "formal_full_scale_best_mixed_direction_errors"
    ]

    resource = formal["formal_resource_window"]
    assert resource["shared_lock"] == "codex-quspin-workflows-resource.lock"
    assert resource["observation_interval_seconds"] >= 15.0
    observed = [
        datetime.fromisoformat(row["observed_at_utc"])
        for row in resource["observations"]
    ]
    assert observed[1] > observed[0]
    assert resource["swap_writes_observed_between_checks"] is False
    assert all(
        not row["unrelated_processes_at_or_above_4_GiB"]
        for row in resource["observations"]
    )


def test_q07_spatial_review_preserves_source_boundary_and_nonclaims() -> None:
    review = json.loads(REVIEW.read_bytes())
    relationship = review["source_model_relationship"]
    assert relationship["paper_forward_workflow_reproduced_previously"] is True
    assert relationship["paper_reports_spatial_inverse_problem"] is False
    assert relationship["spatial_inverse_is_downstream_extension"] is True
    assert relationship["zero_control_recovers_reviewed_forward_curve"] is True
    status = review["execution_scope"]
    assert status["formal_full_scale_objective_gradient_computed"] is True
    assert status["formal_full_scale_curve_jacobian_constructed"] is False
    assert status["official_performance_trial_count"] == 0
    assert status["candidate_call_count"] == 0
    assert review["nonclaims"]


def test_q07_spatial_review_is_portable_and_contains_no_credential() -> None:
    review = json.loads(REVIEW.read_bytes())
    serialized = json.dumps(review, sort_keys=True).lower()
    forbidden = (
        "/" + "home" + "/",
        "/" + "mnt" + "/",
        "/" + "tmp" + "/",
        "file" + "://",
        "inraum" + "zeitsein",
        "gl" + "pat-",
        "gh" + "p_",
        "authorization" + ": bearer",
        "private" + "_token",
        "access" + "_token",
        "client" + "_secret",
    )
    assert not any(marker in serialized for marker in forbidden)
    for value in _strings(review):
        assert "\\" not in value
    assert review["public_data_audit"] == {
        "repository_relative_paths_only": True,
        "local_absolute_path_findings": [],
        "username_findings": [],
        "credential_marker_findings": [],
        "portable": True,
    }
