from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_checker():
    path = ROOT / "tools" / "check_quspin_v1_public_correctness_contract.py"
    spec = importlib.util.spec_from_file_location(
        "check_quspin_v1_public_correctness_contract_test", path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _synthetic_observation(check):
    cases = check._case_records()
    public_entries = tuple(sorted(check.expected_public_items()[:-1]))
    entry_counts = {entry: 0 for entry in public_entries}
    calls = []
    case_observations = []
    for case in cases:
        kind = case["case_kind"]
        if kind == "surface":
            case_observations.append(
                {
                    "case_id": case["case_id"],
                    "call_ids": [],
                    "status": "observed",
                    "value": {"synthetic_fixture_only": True},
                }
            )
            continue
        call_ids = []
        outcome = "returned" if kind == "science" else "raised"
        for entry in case["entries"]:
            entry_counts[entry] += 1
            ordinal = len(calls) + 1
            call_id = f"call-{ordinal:06d}"
            calls.append(
                {
                    "call_id": call_id,
                    "ordinal": ordinal,
                    "entry": entry,
                    "entry_invocation": entry_counts[entry],
                    "outcome": outcome,
                }
            )
            call_ids.append(call_id)
        observed = {
            "case_id": case["case_id"],
            "call_ids": call_ids,
            "status": outcome,
        }
        if outcome == "returned":
            observed["value"] = {"synthetic_fixture_only": True}
        else:
            observed["error_type"] = "ValueError"
            observed["message"] = "synthetic expected error"
        case_observations.append(observed)

    zero = "0" * 64
    return {
        "schema_version": "quspin-v1-release-candidate-observation-v2",
        "execution_state": "post_stage_a_exact_artifact_authorized",
        "execution_sequence": 1,
        "authorization_binding": {
            "contract_path": "benchmark/quspin-v1-release-public-unit/post-stage-a-execution-contract-v2.json",
            "contract_sha256": check.sha256_file(check.CONTRACT_PATH),
            "review_verdict": "ACCEPT",
            "benchmark": {
                "repository": check.BENCH_REPOSITORY,
                "commit": "1" * 40,
                "tree": "2" * 40,
            },
            "problem": {
                "repository": check.PROBLEM_REPOSITORY,
                "commit": check.PROBLEM_COMMIT,
                "tree": check.PROBLEM_TREE,
            },
            "candidate": {
                "repository": check.CANDIDATE_REPOSITORY,
                "commit": check.CANDIDATE_COMMIT,
                "tree": check.CANDIDATE_TREE,
                "wheel_sha256": check.WHEEL_SHA256,
            },
            "host": copy.deepcopy(check.HOST_BINDING),
            "execution_root": check.EXECUTION_ROOT,
        },
        "installation_binding": {
            "binding_state": "wheel_bytes_installed_distribution_module_origin_bound",
            "wheel": {
                "path": f"{check.EXECUTION_ROOT}/artifact/quspin_ad-0.1.0-py3-none-any.whl",
                "sha256": check.WHEEL_SHA256,
            },
            "site_packages_root": f"{check.EXECUTION_ROOT}/site-packages",
            "distribution": {
                "name": "quspin-ad",
                "normalized_name": "quspin-ad",
                "version": "0.1.0",
                "metadata_path": "quspin_ad-0.1.0.dist-info/METADATA",
                "metadata_sha256": zero,
            },
            "payload": {
                "wheel_member_count": 4,
                "verified_member_count": 4,
                "manifest_sha256": zero,
            },
            "module": {
                "name": "quspin_ad",
                "origin": f"{check.EXECUTION_ROOT}/site-packages/quspin_ad/__init__.py",
                "origin_relative_path": "quspin_ad/__init__.py",
                "origin_sha256": zero,
            },
            "host": copy.deepcopy(check.HOST_BINDING),
        },
        "surface_observation": {
            "observed_all": list(check.expected_public_items()[:-1]),
            "observed_version": copy.deepcopy(check.EXPECTED_VERSION_OBSERVATION),
        },
        "case_observations": case_observations,
        "call_accounting": {
            "schema_version": "quspin-v1-call-accounting-v1",
            "total_invocations": len(calls),
            "entry_invocations": [
                {"entry": entry, "count": entry_counts[entry]}
                for entry in public_entries
            ],
            "calls": calls,
        },
        "verdict_state": "raw_observation_only",
        "timing_records": [],
    }


def _synthetic_result(check, observation):
    cases = check._case_records()
    case_results = []
    for case, raw in zip(cases, observation["case_observations"], strict=True):
        case_results.append(
            {
                "case_id": case["case_id"],
                "case_kind": case["case_kind"],
                "support_family": case["support_family"],
                "coverage_state": "checked",
                "observation_state": raw["status"],
                "check_results": [
                    {"check_id": row["check_id"], "status": "pass"}
                    for row in case["checks"]
                ],
                "case_verdict": "pass",
            }
        )
    calls = observation["call_accounting"]["calls"]
    return {
        "schema_version": "quspin-v1-release-public-correctness-result-v1",
        "result_state": "public_correctness_pass",
        "authorization_binding": {
            "contract_path": "benchmark/quspin-v1-release-public-unit/post-stage-a-execution-contract-v2.json",
            "contract_sha256": check.sha256_file(check.CONTRACT_PATH),
            "review_verdict": "ACCEPT",
        },
        "observation_binding": {
            "schema_version": "quspin-v1-release-candidate-observation-v2",
            "sha256": "0" * 64,
            "execution_sequence": 1,
        },
        "candidate_binding": copy.deepcopy(
            observation["authorization_binding"]["candidate"]
        ),
        "case_results": case_results,
        "coverage": {
            "expected_case_count": 20,
            "observed_case_count": 20,
            "checked_case_count": 20,
            "surface_case_count": 2,
            "science_case_count": 12,
            "error_case_count": 6,
            "expected_public_item_count": 25,
            "checked_public_item_count": 25,
            "missing_case_ids": [],
            "unknown_case_ids": [],
            "duplicate_case_ids": [],
            "uncovered_entries": [],
            "case_order_matches": True,
            "complete": True,
        },
        "accounting": {
            "execution_sequence": 1,
            "case_observation_count": 20,
            "unique_case_count": 20,
            "total_invocations": len(calls),
            "retained_call_count": len(calls),
            "assigned_call_count": len(calls),
            "call_accounting_valid": True,
        },
        "calibration_controls": {
            "control_count": 7,
            "role": "candidate_independent_stage_a_calibration_only",
            "candidate_case_count": 0,
            "included_in_candidate_call_accounting": False,
            "included_in_result_state": False,
        },
        "timing_records": [],
        "nonclaims": [
            "Synthetic unit fixture only; this is not a Candidate result."
        ],
    }


def _mark_case_failed(result, case_index: int, check_index: int = 0):
    result["case_results"][case_index]["check_results"][check_index][
        "status"
    ] = "fail"
    result["case_results"][case_index]["case_verdict"] = "fail"
    result["result_state"] = "public_correctness_fail"


def test_candidate_unseen_execution_contract_is_complete_and_candidate_free():
    check = _load_checker()
    assert check.validate() == {
        "execution_authorized_after_fresh_review": True,
        "candidate_cases": 20,
        "surface_cases": 2,
        "science_cases": 12,
        "error_cases": 6,
        "calibration_only_controls": 7,
        "candidate_executions": 0,
        "q07_executions": 0,
        "q18_executions": 0,
    }

    mutation_fixture = json.loads(
        (
            ROOT
            / "tests"
            / "fixtures"
            / "quspin-v1-public-correctness"
            / "contract-mutations.json"
        ).read_text(encoding="utf-8")
    )
    assert mutation_fixture["fixture_only"] is True
    assert mutation_fixture["candidate_artifact_used"] is False
    assert [row["mutation_id"] for row in mutation_fixture["mutations"]] == [
        "missing-case",
        "duplicate-case",
        "unknown-case",
        "reordered-cases",
        "incoherent-status",
        "wrong-wheel-binding",
        "wrong-contract-binding",
        "wrong-execution-root",
        "wrong-host-binding",
        "missing-check",
        "wrong-result-state",
        "wrong-coverage",
        "wrong-accounting",
    ]


def test_checker_rejects_nonfinite_json_before_schema(tmp_path: Path):
    check = _load_checker()
    path = tmp_path / "nonfinite.json"
    path.write_text('{"observed_version": NaN}', encoding="utf-8")
    with pytest.raises(AssertionError, match="strict finite JSON"):
        check.load_json(path)


def test_synthetic_raw_and_aggregate_receipts_cover_exact_20_in_order():
    check = _load_checker()
    observation = _synthetic_observation(check)
    result = _synthetic_result(check, observation)
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert [row["case_id"] for row in result["case_results"]] == list(
        check.expected_case_ids()
    )
    assert result["coverage"]["complete"] is True
    assert result["result_state"] == "public_correctness_pass"


def test_raw_contract_rejects_missing_duplicate_unknown_and_order_mutations():
    check = _load_checker()
    base = _synthetic_observation(check)

    missing = copy.deepcopy(base)
    missing["case_observations"].pop()
    with pytest.raises(AssertionError):
        check.validate_raw_observation(missing, verify_benchmark_checkout=False)

    duplicate = copy.deepcopy(base)
    duplicate["case_observations"][-1]["case_id"] = duplicate[
        "case_observations"
    ][-2]["case_id"]
    with pytest.raises(AssertionError, match="20-case order"):
        check.validate_raw_observation(duplicate, verify_benchmark_checkout=False)

    unknown = copy.deepcopy(base)
    unknown["case_observations"][-1]["case_id"] = "unknown-public-case"
    with pytest.raises(AssertionError, match="20-case order"):
        check.validate_raw_observation(unknown, verify_benchmark_checkout=False)

    reordered = copy.deepcopy(base)
    reordered["case_observations"][2:4] = reversed(
        reordered["case_observations"][2:4]
    )
    with pytest.raises(AssertionError, match="20-case order"):
        check.validate_raw_observation(reordered, verify_benchmark_checkout=False)


def test_raw_contract_rejects_invalid_transport_status_and_identity_mutations():
    check = _load_checker()
    base = _synthetic_observation(check)

    wrong_status = copy.deepcopy(base)
    wrong_status["case_observations"][0]["status"] = "returned"
    with pytest.raises(AssertionError, match="raw transport status"):
        check.validate_raw_observation(wrong_status, verify_benchmark_checkout=False)

    wrong_wheel = copy.deepcopy(base)
    wrong_wheel["installation_binding"]["wheel"]["sha256"] = "f" * 64
    with pytest.raises(AssertionError):
        check.validate_raw_observation(wrong_wheel, verify_benchmark_checkout=False)

    wrong_contract = copy.deepcopy(base)
    wrong_contract["authorization_binding"]["contract_sha256"] = "f" * 64
    with pytest.raises(AssertionError, match="contract SHA-256"):
        check.validate_raw_observation(wrong_contract, verify_benchmark_checkout=False)

    wrong_host = copy.deepcopy(base)
    wrong_host["authorization_binding"]["host"]["commit"] = "f" * 40
    with pytest.raises(AssertionError):
        check.validate_raw_observation(wrong_host, verify_benchmark_checkout=False)

    wrong_installed_host = copy.deepcopy(base)
    wrong_installed_host["installation_binding"]["host"]["tree"] = "f" * 40
    with pytest.raises(AssertionError):
        check.validate_raw_observation(
            wrong_installed_host, verify_benchmark_checkout=False
        )


def test_stable_root_survives_later_benchmark_commits_but_identity_drift_fails():
    check = _load_checker()
    later_commit = _synthetic_observation(check)
    later_commit["authorization_binding"]["benchmark"].update(
        {"commit": "a" * 40, "tree": "b" * 40}
    )
    check.validate_raw_observation(
        later_commit, verify_benchmark_checkout=False
    )
    assert later_commit["authorization_binding"]["execution_root"] == (
        "/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-contract-v2"
    )
    assert check.BENCH_BASE_COMMIT[:8] not in check.EXECUTION_ROOT
    assert "a" * 8 not in check.EXECUTION_ROOT

    wrong_root = copy.deepcopy(later_commit)
    wrong_root["authorization_binding"]["execution_root"] = (
        "/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-d861d999"
    )
    with pytest.raises(AssertionError):
        check.validate_raw_observation(wrong_root, verify_benchmark_checkout=False)

    wrong_contract_path = copy.deepcopy(later_commit)
    wrong_contract_path["authorization_binding"]["contract_path"] = (
        "benchmark/quspin-v1-release-public-unit/"
        "post-stage-a-execution-contract-v1.json"
    )
    with pytest.raises(AssertionError):
        check.validate_raw_observation(
            wrong_contract_path, verify_benchmark_checkout=False
        )


@pytest.mark.parametrize("surface_mutation", ["missing", "extra", "absent"])
def test_wrong_surface_is_valid_raw_and_aggregates_to_fail(surface_mutation):
    check = _load_checker()
    observation = _synthetic_observation(check)
    observed_all = observation["surface_observation"]["observed_all"]
    if surface_mutation == "missing":
        observation["surface_observation"]["observed_all"] = observed_all[:-1]
    elif surface_mutation == "extra":
        observation["surface_observation"]["observed_all"] = observed_all + [
            "unexpected_export"
        ]
    else:
        observation["surface_observation"]["observed_all"] = None
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)

    result = _synthetic_result(check, observation)
    with pytest.raises(AssertionError, match="must be classified"):
        check.validate_aggregate_result(
            result, observation, verify_benchmark_checkout=False
        )
    _mark_case_failed(result, 0)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert result["result_state"] == "public_correctness_fail"


def test_wrong_version_is_valid_raw_and_aggregates_to_fail():
    check = _load_checker()
    observation = _synthetic_observation(check)
    observation["surface_observation"]["observed_version"] = {
        "state": "json_scalar",
        "json_type": "string",
        "value": "9.9.9",
    }
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)

    result = _synthetic_result(check, observation)
    with pytest.raises(AssertionError, match="must be classified"):
        check.validate_aggregate_result(
            result, observation, verify_benchmark_checkout=False
        )
    _mark_case_failed(result, 1)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert result["result_state"] == "public_correctness_fail"


def test_science_raise_is_valid_raw_and_aggregates_to_fail():
    check = _load_checker()
    observation = _synthetic_observation(check)
    science = observation["case_observations"][2]
    science["status"] = "raised"
    science.pop("value")
    science["error_type"] = "RuntimeError"
    science["message"] = "synthetic science failure"
    call_ids = set(science["call_ids"])
    for call in observation["call_accounting"]["calls"]:
        if call["call_id"] in call_ids:
            call["outcome"] = "raised"
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)

    result = _synthetic_result(check, observation)
    with pytest.raises(AssertionError, match="must be classified"):
        check.validate_aggregate_result(
            result, observation, verify_benchmark_checkout=False
        )
    _mark_case_failed(result, 2)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert result["result_state"] == "public_correctness_fail"


def test_multi_entry_science_mixed_calls_are_valid_raw_and_aggregate_to_fail():
    check = _load_checker()
    observation = _synthetic_observation(check)
    spectral = observation["case_observations"][5]
    assert spectral["case_id"] == "spectral-eigensystem-isolated"
    assert len(spectral["call_ids"]) == 2
    spectral["status"] = "mixed"
    returned_call_id, raised_call_id = spectral["call_ids"]
    for call in observation["call_accounting"]["calls"]:
        if call["call_id"] == returned_call_id:
            call["outcome"] = "returned"
        elif call["call_id"] == raised_call_id:
            call["outcome"] = "raised"
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)

    result = _synthetic_result(check, observation)
    with pytest.raises(AssertionError, match="must be classified"):
        check.validate_aggregate_result(
            result, observation, verify_benchmark_checkout=False
        )
    _mark_case_failed(result, 5, check_index=2)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert result["case_results"][5]["observation_state"] == "mixed"
    assert result["result_state"] == "public_correctness_fail"


def test_error_return_is_valid_raw_and_aggregates_to_fail():
    check = _load_checker()
    observation = _synthetic_observation(check)
    error_case = observation["case_observations"][14]
    error_case["status"] = "returned"
    error_case.pop("error_type")
    error_case.pop("message")
    error_case["value"] = {"synthetic_unexpected_return": True}
    call_ids = set(error_case["call_ids"])
    for call in observation["call_accounting"]["calls"]:
        if call["call_id"] in call_ids:
            call["outcome"] = "returned"
    check.validate_raw_observation(observation, verify_benchmark_checkout=False)

    result = _synthetic_result(check, observation)
    with pytest.raises(AssertionError, match="must be classified"):
        check.validate_aggregate_result(
            result, observation, verify_benchmark_checkout=False
        )
    _mark_case_failed(result, 14)
    check.validate_aggregate_result(
        result, observation, verify_benchmark_checkout=False
    )
    assert result["result_state"] == "public_correctness_fail"


def test_aggregate_rejects_check_order_verdict_coverage_and_accounting_drift():
    check = _load_checker()
    observation = _synthetic_observation(check)
    base = _synthetic_result(check, observation)

    missing_check = copy.deepcopy(base)
    missing_check["case_results"][0]["check_results"].pop()
    with pytest.raises(AssertionError, match="check order"):
        check.validate_aggregate_result(
            missing_check, observation, verify_benchmark_checkout=False
        )

    bad_result_state = copy.deepcopy(base)
    bad_result_state["result_state"] = "public_correctness_fail"
    with pytest.raises(AssertionError, match="result state"):
        check.validate_aggregate_result(
            bad_result_state, observation, verify_benchmark_checkout=False
        )

    bad_coverage = copy.deepcopy(base)
    bad_coverage["coverage"]["checked_case_count"] = 19
    with pytest.raises(AssertionError, match="aggregate coverage"):
        check.validate_aggregate_result(
            bad_coverage, observation, verify_benchmark_checkout=False
        )

    bad_accounting = copy.deepcopy(base)
    bad_accounting["accounting"]["assigned_call_count"] -= 1
    with pytest.raises(AssertionError, match="aggregate accounting"):
        check.validate_aggregate_result(
            bad_accounting, observation, verify_benchmark_checkout=False
        )


def test_aggregate_accepts_exact_pass_fail_and_incomplete_state_derivations():
    check = _load_checker()
    observation = _synthetic_observation(check)
    passing = _synthetic_result(check, observation)
    check.validate_aggregate_result(
        passing, observation, verify_benchmark_checkout=False
    )

    failing = copy.deepcopy(passing)
    failing["case_results"][0]["check_results"][0]["status"] = "fail"
    failing["case_results"][0]["case_verdict"] = "fail"
    failing["result_state"] = "public_correctness_fail"
    check.validate_aggregate_result(
        failing, observation, verify_benchmark_checkout=False
    )

    incomplete = copy.deepcopy(passing)
    incomplete["case_results"][1]["check_results"][0]["status"] = "not_evaluated"
    incomplete["case_results"][1]["case_verdict"] = "not_evaluated"
    incomplete["case_results"][1]["coverage_state"] = "uncovered"
    incomplete["coverage"].update(
        {
            "checked_case_count": 19,
            "surface_case_count": 1,
            "checked_public_item_count": 24,
            "uncovered_entries": ["__version__"],
            "complete": False,
        }
    )
    incomplete["result_state"] = "public_correctness_incomplete"
    check.validate_aggregate_result(
        incomplete, observation, verify_benchmark_checkout=False
    )


def test_seven_calibration_controls_are_not_candidate_cases_or_calls():
    check = _load_checker()
    observation = _synthetic_observation(check)
    result = _synthetic_result(check, observation)
    candidate_ids = {row["case_id"] for row in observation["case_observations"]}
    call_entries = {row["entry"] for row in observation["call_accounting"]["calls"]}
    assert candidate_ids.isdisjoint(check.CONTROL_IDS)
    assert call_entries.isdisjoint(check.CONTROL_IDS)
    assert result["calibration_controls"] == {
        "control_count": 7,
        "role": "candidate_independent_stage_a_calibration_only",
        "candidate_case_count": 0,
        "included_in_candidate_call_accounting": False,
        "included_in_result_state": False,
    }
