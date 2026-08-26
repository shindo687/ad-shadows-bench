"""Classify additive bounded registration v1.1 evidence without changing v1."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any


SCHEMA_VERSION = "adct-bounded-registration-v1.1-decision"
EDITOR_RECORD_VERSION = "adct-bounded-registration-v1.1-editor-record"
_ABSENT = object()
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise ValueError(f"non-finite JSON constant: {value}")


def _parse_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"non-finite JSON number: {value}")
    return number


def _loads_json_strict(source: str) -> Any:
    return json.loads(
        source,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
        parse_float=_parse_float,
    )


def load_json_strict(path: str | Path) -> Any:
    return _loads_json_strict(Path(path).read_text(encoding="utf-8"))


def _finite_positive(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return False
    return math.isfinite(number) and number > 0


def _finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _status(value: Any, accepted: set[Any]) -> bool:
    return any(type(value) is type(item) and value == item for item in accepted)


def _core_field_pass(field: str, value: Any, accepted: set[Any]) -> bool:
    if field == "candidate_artifact" and isinstance(value, dict):
        return value.get("exact_identity") is True and value.get("available") is True
    return _status(value, accepted)


def classify_utility(evidence: Any = _ABSENT) -> dict[str, Any]:
    """Return a visible, non-gating utility classification."""
    if evidence is _ABSENT or evidence is None:
        return {
            "status": "absent",
            "positive_claim_supported": False,
            "workflow_count": 0,
            "workflow_results": [],
            "observed_workflows": [],
            "non_positive_workflow_ids": [],
        }
    if not isinstance(evidence, dict):
        return {
            "status": "incomplete",
            "positive_claim_supported": False,
            "workflow_count": 0,
            "workflow_results": [],
            "observed_workflows": [],
            "non_positive_workflow_ids": [],
            "reason": "utility evidence is not an object",
        }

    allowed_fields = {
        "complete",
        "workflows",
        "benchmark_receipt_sha256",
        "utility_review",
        "utility_review_receipt_sha256",
    }
    unknown_fields = set(evidence) - allowed_fields
    if unknown_fields:
        raise ValueError(f"unknown utility fields: {sorted(unknown_fields)}")
    benchmark_receipt = evidence.get("benchmark_receipt_sha256")
    utility_review = evidence.get("utility_review")
    utility_review_receipt = evidence.get("utility_review_receipt_sha256")
    rows = evidence.get("workflows")
    if not isinstance(rows, list):
        rows = []
        malformed = True
    else:
        complete_flag = evidence.get("complete", True)
        malformed = complete_flag is not True

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    non_positive: list[str] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("workflow_id"), str):
            malformed = True
            results.append(
                {
                    "workflow_id": f"<invalid-{index}>",
                    "scientific_equivalence": (
                        row.get("scientific_equivalence")
                        if isinstance(row, dict)
                        else None
                    ),
                    "sample_count": row.get("sample_count")
                    if isinstance(row, dict)
                    else None,
                    "speedup": row.get("speedup") if isinstance(row, dict) else None,
                    "complete": False,
                }
            )
            continue
        workflow_id = row["workflow_id"]
        if workflow_id in seen:
            malformed = True
        seen.add(workflow_id)
        equivalence = row.get("scientific_equivalence")
        sample_count = row.get("sample_count")
        ad_median = row.get("ad_median_seconds")
        no_ad_median = row.get("no_ad_median_seconds")
        speedup = row.get("speedup")
        recomputable = (
            _finite_positive(ad_median)
            and _finite_positive(no_ad_median)
            and _finite_positive(speedup)
            and math.isclose(
                float(speedup), float(no_ad_median) / float(ad_median), rel_tol=1e-12
            )
        )
        complete = (
            equivalence == "pass"
            and isinstance(sample_count, int)
            and not isinstance(sample_count, bool)
            and sample_count >= 7
            and recomputable
        )
        if not complete:
            malformed = True
        if _finite_number(speedup) and float(speedup) <= 1:
            non_positive.append(workflow_id)
        results.append(
            {
                "workflow_id": workflow_id,
                "scientific_equivalence": equivalence,
                "sample_count": sample_count,
                "ad_median_seconds": ad_median,
                "no_ad_median_seconds": no_ad_median,
                "speedup": speedup,
                "complete": complete,
            }
        )

    if malformed:
        status = "incomplete"
    elif non_positive:
        status = "non_positive"
    elif len(rows) < 10:
        status = "insufficient"
    elif (
        utility_review != "ACCEPT"
        or not isinstance(benchmark_receipt, str)
        or not _SHA256.fullmatch(benchmark_receipt)
        or not isinstance(utility_review_receipt, str)
        or not _SHA256.fullmatch(utility_review_receipt)
    ):
        status = "incomplete"
    else:
        status = "positive"
    return {
        "status": status,
        "positive_claim_supported": status == "positive",
        "workflow_count": len(rows),
        "workflow_results": results,
        "observed_workflows": rows,
        "non_positive_workflow_ids": non_positive,
        "benchmark_receipt_sha256": benchmark_receipt,
        "utility_review": utility_review,
        "utility_review_receipt_sha256": utility_review_receipt,
    }


_CORE_RULES: tuple[tuple[str, str, set[Any]], ...] = (
    (
        "problem_task_binding",
        "Problem/Task authority is not exactly bound",
        {True, "pass", "PASS"},
    ),
    (
        "candidate_artifact",
        "exact Candidate identity/artifact mismatch or unavailable artifact",
        {"exact_available"},
    ),
    ("install_import", "install/import failure", {"pass", "PASS", True}),
    (
        "task_pinned_host_semantics",
        "Task/pinned-host semantic inconsistency",
        {"pass", "PASS", True},
    ),
    ("engineering_review", "Engineering review is not ACCEPT", {"ACCEPT"}),
    ("examiner_correctness", "Lean Examiner correctness is not PASS", {"PASS"}),
    ("exported_interface_set", "exported interface set mismatch", {"match", "pass", True}),
    ("license_provenance", "license/provenance defect", {"pass", "PASS", True}),
    (
        "canonical_claim_binding",
        "canonical claim is not supported by bound evidence",
        {"pass", "PASS", True},
    ),
)


def _receipt_bindings_pass(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    required = (
        "candidate_tuple_sha256",
        "public_ci_candidate_tuple_sha256",
        "engineering_candidate_tuple_sha256",
        "examiner_candidate_tuple_sha256",
        "phase_a_task_examiner_tuple_sha256",
        "phase_b_task_examiner_tuple_sha256",
        "phase_a_calibration_receipt_sha256",
        "phase_b_calibration_receipt_sha256",
        "public_ci_receipt_sha256",
        "engineering_review_receipt_sha256",
        "examiner_receipt_sha256",
        "artifact_sha256",
    )
    if set(value) != set(required) or not all(
        isinstance(value.get(field), str) and _SHA256.fullmatch(value[field])
        for field in required
    ):
        return False
    candidate_tuple = value["candidate_tuple_sha256"]
    candidate_binding = all(
        value[field] == candidate_tuple
        for field in (
            "public_ci_candidate_tuple_sha256",
            "engineering_candidate_tuple_sha256",
            "examiner_candidate_tuple_sha256",
        )
    )
    calibration_binding = (
        value["phase_a_task_examiner_tuple_sha256"]
        == value["phase_b_task_examiner_tuple_sha256"]
        and value["phase_a_calibration_receipt_sha256"]
        == value["phase_b_calibration_receipt_sha256"]
    )
    return candidate_binding and calibration_binding


def _core_binding(core: Any) -> dict[str, Any]:
    if not isinstance(core, dict):
        core = {}
    known_fields = {field for field, _, _ in _CORE_RULES} | {"receipt_bindings"}
    unknown_fields = set(core) - known_fields
    if unknown_fields:
        raise ValueError(f"unknown core fields: {sorted(unknown_fields)}")
    blockers = [
        message
        for field, message, accepted in _CORE_RULES
        if not _core_field_pass(field, core.get(field), accepted)
    ]
    if not _receipt_bindings_pass(core.get("receipt_bindings")):
        blockers.append("exact upstream receipt/tuple bindings are missing or invalid")
    return {
        "status": "pass" if not blockers else "blocked",
        "blockers": blockers,
        "source_receipts": ["public_ci", "engineering_review", "examiner_sanitized"],
        "receipt_bindings": core.get("receipt_bindings"),
        "targeted_public_checks": [
            "exact identities and artifact availability",
            "install/import conclusion",
            "Task/pinned-host semantics",
            "exported interface-set equality",
            "license/provenance",
            "canonical claim support",
        ],
    }


def classify(decision: Any) -> dict[str, Any]:
    if not isinstance(decision, dict):
        raise ValueError("decision must be a JSON object")
    if decision.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}")
    reviewer_count = decision.get("registration_reviewer_count")
    allowed_fields = {
        "schema_version",
        "registration_reviewer_count",
        "core",
        "utility",
    }
    unknown_fields = set(decision) - allowed_fields
    if unknown_fields:
        raise ValueError(f"unknown decision fields: {sorted(unknown_fields)}")
    if (
        not isinstance(reviewer_count, int)
        or isinstance(reviewer_count, bool)
        or reviewer_count != 1
    ):
        raise ValueError("registration_reviewer_count must be exactly one")

    core = _core_binding(decision.get("core"))
    utility = classify_utility(decision.get("utility", _ABSENT))
    verdict = "ACCEPT" if not core["blockers"] else "REJECT"
    claim_boundary = {
        "registration_claim": "declared bounded subset of the exact Candidate artifact",
        "utility": utility,
        "nonclaims": [
            "full-host coverage",
            "universal per-interface speed",
            "utility performance when evidence is non-positive or incomplete",
        ],
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "receipt_kind": "registration_reviewer",
        "registration_reviewer_count": 1,
        "verdict": verdict,
        "sections": ["core_evidence_binding", "claim_boundary"],
        "core_evidence_binding": core,
        "claim_boundary": claim_boundary,
    }


def _utility_projection_valid(utility: Any) -> bool:
    if not isinstance(utility, dict):
        return False
    required = {
        "status",
        "positive_claim_supported",
        "workflow_count",
        "workflow_results",
        "observed_workflows",
        "non_positive_workflow_ids",
    }
    allowed = required | {
        "benchmark_receipt_sha256",
        "utility_review",
        "utility_review_receipt_sha256",
        "reason",
    }
    if not required <= set(utility) <= allowed:
        return False
    status = utility.get("status")
    if status not in {
        "absent",
        "positive",
        "non_positive",
        "insufficient",
        "incomplete",
    }:
        return False
    if utility.get("positive_claim_supported") is not (status == "positive"):
        return False
    observed = utility.get("observed_workflows")
    results = utility.get("workflow_results")
    count = utility.get("workflow_count")
    if (
        not isinstance(observed, list)
        or not isinstance(results, list)
        or not isinstance(count, int)
        or isinstance(count, bool)
        or count != len(observed)
        or count != len(results)
    ):
        return False
    if status == "absent":
        return utility == classify_utility()
    if "reason" in utility:
        return utility == classify_utility("invalid utility evidence")

    evidence = {
        "complete": status != "incomplete",
        "workflows": observed,
        "benchmark_receipt_sha256": utility.get("benchmark_receipt_sha256"),
        "utility_review": utility.get("utility_review"),
        "utility_review_receipt_sha256": utility.get(
            "utility_review_receipt_sha256"
        ),
    }
    return utility == classify_utility(evidence)


def editor_register(
    reviewer_receipt_bytes: bytes,
    registration_id: str,
    expected_reviewer_receipt_sha256: str,
) -> dict[str, Any]:
    """Append a v1.1 core registration from one closed Reviewer receipt."""
    if not isinstance(registration_id, str) or not _IDENTIFIER.fullmatch(
        registration_id
    ):
        raise ValueError("registration_id is invalid")
    if not isinstance(reviewer_receipt_bytes, bytes):
        raise ValueError("Reviewer receipt must be supplied as exact bytes")
    if (
        not isinstance(expected_reviewer_receipt_sha256, str)
        or not _SHA256.fullmatch(expected_reviewer_receipt_sha256)
        or hashlib.sha256(reviewer_receipt_bytes).hexdigest()
        != expected_reviewer_receipt_sha256
    ):
        raise ValueError("closed Reviewer receipt digest mismatch")
    try:
        reviewer_receipt = _loads_json_strict(reviewer_receipt_bytes.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise ValueError("Reviewer receipt is not UTF-8") from exc
    if not isinstance(reviewer_receipt, dict):
        raise ValueError("Reviewer receipt must be a JSON object")
    expected_fields = {
        "schema_version",
        "receipt_kind",
        "registration_reviewer_count",
        "verdict",
        "sections",
        "core_evidence_binding",
        "claim_boundary",
    }
    if set(reviewer_receipt) != expected_fields:
        raise ValueError("Reviewer receipt has missing or extra fields")
    if reviewer_receipt.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Reviewer receipt schema_version mismatch")
    if reviewer_receipt.get("receipt_kind") != "registration_reviewer":
        raise ValueError("Reviewer receipt kind mismatch")
    reviewer_count = reviewer_receipt.get("registration_reviewer_count")
    if (
        not isinstance(reviewer_count, int)
        or isinstance(reviewer_count, bool)
        or reviewer_count != 1
    ):
        raise ValueError("Editor requires exactly one Registration Reviewer")
    if reviewer_receipt.get("sections") != [
        "core_evidence_binding",
        "claim_boundary",
    ]:
        raise ValueError("Reviewer receipt must contain exactly two sections")
    core = reviewer_receipt.get("core_evidence_binding")
    claim_boundary = reviewer_receipt.get("claim_boundary")
    if (
        reviewer_receipt.get("verdict") != "ACCEPT"
        or not isinstance(core, dict)
        or core.get("status") != "pass"
        or core.get("blockers") != []
    ):
        raise ValueError("Editor cannot register a non-ACCEPT core receipt")
    bindings = core.get("receipt_bindings")
    if not _receipt_bindings_pass(bindings):
        raise ValueError("Reviewer receipt bindings are invalid")
    expected_claim = "declared bounded subset of the exact Candidate artifact"
    expected_nonclaims = [
        "full-host coverage",
        "universal per-interface speed",
        "utility performance when evidence is non-positive or incomplete",
    ]
    if (
        not isinstance(claim_boundary, dict)
        or set(claim_boundary) != {"registration_claim", "utility", "nonclaims"}
        or claim_boundary.get("registration_claim") != expected_claim
        or claim_boundary.get("nonclaims") != expected_nonclaims
        or not _utility_projection_valid(claim_boundary.get("utility"))
    ):
        raise ValueError("Reviewer claim boundary is invalid")
    utility = claim_boundary["utility"]
    return {
        "schema_version": EDITOR_RECORD_VERSION,
        "record_kind": "bounded_correctness_registration",
        "registration_state": "registered",
        "registration_id": registration_id,
        "registration_reviewer_receipt_sha256": expected_reviewer_receipt_sha256,
        "candidate_tuple_sha256": bindings["candidate_tuple_sha256"],
        "candidate_artifact_sha256": bindings["artifact_sha256"],
        "evidence_receipt_sha256s": {
            "public_ci": bindings["public_ci_receipt_sha256"],
            "engineering_review": bindings[
                "engineering_review_receipt_sha256"
            ],
            "examiner_sanitized": bindings["examiner_receipt_sha256"],
        },
        "claims": {
            "bounded_correctness_registered": True,
            "utility_status": utility.get("status"),
            "positive_utility_claim": utility.get(
                "positive_claim_supported"
            )
            is True,
            "claim_boundary": claim_boundary,
        },
        "editor_operation": "closed_receipt_validation_only_no_rerun",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--editor-registration-id")
    parser.add_argument("--reviewer-receipt-sha256")
    arguments = parser.parse_args(argv)
    try:
        if arguments.editor_registration_id is not None:
            if arguments.reviewer_receipt_sha256 is None:
                raise ValueError("--reviewer-receipt-sha256 is required for Editor")
            result = editor_register(
                arguments.input.read_bytes(),
                arguments.editor_registration_id,
                arguments.reviewer_receipt_sha256,
            )
        elif arguments.reviewer_receipt_sha256 is not None:
            raise ValueError(
                "--reviewer-receipt-sha256 requires --editor-registration-id"
            )
        else:
            payload = load_json_strict(arguments.input)
            if isinstance(payload, dict) and "schema_version" not in payload:
                result = {name: classify(case) for name, case in payload.items()}
            else:
                result = classify(payload)
    except (OSError, ValueError) as exc:
        print(f"INVALID: {exc}")
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
