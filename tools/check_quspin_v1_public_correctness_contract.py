#!/usr/bin/env python3
"""Validate the QuSpin v1 post-Stage-A public correctness contract/results.

Without arguments this command validates only Candidate-unseen contract assets.
With ``--observation`` it validates one authorized raw observation receipt.  A
``--result`` additionally validates the aggregate evaluator receipt against the
raw observation.  This checker does not import, install, inspect, or run the
Candidate and does not compute scientific comparisons itself.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any, Iterable

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "benchmark" / "quspin-v1-release-public-unit"
CONTRACT_PATH = BUNDLE / "post-stage-a-execution-contract-v2.json"
CASE_BUNDLE_PATH = BUNDLE / "case-bundle-v1.json"
SURFACE_PATH = BUNDLE / "public-surface-v1.json"
CALIBRATION_PATH = BUNDLE / "calibration-v1.json"
RAW_SCHEMA_PATH = BUNDLE / "candidate-observation-v2.schema.json"
RESULT_SCHEMA_PATH = BUNDLE / "public-correctness-result-v1.schema.json"

BENCH_REPOSITORY = (
    "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/ad-shadows-bench.git"
)
BENCH_BASE_COMMIT = "d861d9993a07aac4ca6714c3b5d3ee3e7066f53c"
BENCH_BASE_TREE = "2574cd3a7fe73e2f0ac5f42a55709a30fd1b230e"
PROBLEM_REPOSITORY = (
    "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-problem-v1.git"
)
PROBLEM_COMMIT = "7e6401a954adaaf760b21d38c23478d8af20d0a0"
PROBLEM_TREE = "1f4efe4e83715dc627e0ee2542ac583de79d7e2c"
CANDIDATE_REPOSITORY = (
    "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package-v1.git"
)
CANDIDATE_COMMIT = "cca965beeb2c8a3d34f6a8ef89cee767070c585f"
CANDIDATE_TREE = "91ffd96cd636832f0aa8744924a0b1fa9e88ed5d"
WHEEL_SHA256 = "41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af"
HOST_BINDING = {
    "name": "QuSpin",
    "version": "1.0.1",
    "commit": "f0a5bf4adeb84a12855760059ee20078d2aa0d63",
    "tree": "ff0516a4ef8a97222c470569bc83a80d9a8f3cfb",
}
EXPECTED_VERSION_OBSERVATION = {
    "state": "json_scalar",
    "json_type": "string",
    "value": "0.1.0",
}
EXECUTION_ROOT = "/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-contract-v2"
CONTROL_IDS = (
    "missing-public-export",
    "unexpected-public-export",
    "wrong-release-version",
    "wrong-wheel-digest",
    "mutated-reference-snapshot",
    "forbidden-candidate-import",
    "invalid-stage-a-execution-state",
)


def load_json(path: Path) -> dict[str, Any]:
    def reject_nonfinite(token: str) -> None:
        raise ValueError(f"non-finite JSON token is forbidden: {token}")

    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"), parse_constant=reject_nonfinite
        )
    except ValueError as error:
        raise AssertionError(f"{path} is not strict finite JSON: {error}") from error
    if not isinstance(payload, dict):
        raise AssertionError(f"{path} must contain a JSON object")
    return payload


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_schema(instance: dict[str, Any], schema_path: Path) -> None:
    schema = load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema).iter_errors(instance),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        error = errors[0]
        location = "/" + "/".join(str(part) for part in error.absolute_path)
        raise AssertionError(f"{schema_path.name}{location}: {error.message}")


def _case_records() -> list[dict[str, Any]]:
    return load_json(CASE_BUNDLE_PATH)["cases"]


def expected_case_ids() -> tuple[str, ...]:
    return tuple(record["case_id"] for record in _case_records())


def expected_public_items() -> tuple[str, ...]:
    surface = load_json(SURFACE_PATH)["surface"]
    return tuple(surface["expected_all"]) + (surface["version_export"],)


def _assert_equal(observed: Any, expected: Any, label: str) -> None:
    if observed != expected:
        raise AssertionError(f"{label} mismatch: {observed!r} != {expected!r}")


def validate_execution_contract(contract: dict[str, Any]) -> None:
    _assert_equal(
        contract["schema_version"],
        "quspin-v1-post-stage-a-execution-contract-v2",
        "execution-contract schema_version",
    )
    _assert_equal(
        contract["contract_state"],
        "authorized_after_fresh_candidate_unseen_review_accept",
        "execution-contract state",
    )
    _assert_equal(contract["execution_authorized"], True, "execution authorization")
    _assert_equal(
        contract["supersedes"],
        {
            "contract_path": "benchmark/quspin-v1-release-public-unit/"
            "post-stage-a-execution-contract-v1.json",
            "reason": "v1_public_root_embedded_a_mutable_benchmark_commit_prefix",
            "execution_from_superseded_contract_allowed": False,
        },
        "v1 supersession boundary",
    )

    authorities = contract["authorities"]
    _assert_equal(
        authorities["benchmark_base"],
        {
            "repository": BENCH_REPOSITORY,
            "commit": BENCH_BASE_COMMIT,
            "tree": BENCH_BASE_TREE,
        },
        "benchmark base authority",
    )
    _assert_equal(
        authorities["problem"],
        {
            "repository": PROBLEM_REPOSITORY,
            "commit": PROBLEM_COMMIT,
            "tree": PROBLEM_TREE,
        },
        "Problem authority",
    )
    candidate = authorities["candidate_artifact"]
    _assert_equal(candidate["repository_metadata_only"], CANDIDATE_REPOSITORY, "Candidate remote")
    _assert_equal(candidate["commit"], CANDIDATE_COMMIT, "Candidate commit")
    _assert_equal(candidate["tree"], CANDIDATE_TREE, "Candidate tree")
    _assert_equal(candidate["sha256"], WHEEL_SHA256, "Candidate wheel SHA-256")
    _assert_equal(authorities["host"], HOST_BINDING, "Host authority")

    review = contract["review_gate"]
    _assert_equal(review["required_verdict"], "ACCEPT", "review verdict gate")
    for field in (
        "candidate_source_access",
        "candidate_artifact_access",
        "candidate_execution",
        "author_self_review_satisfies_gate",
    ):
        _assert_equal(review[field], False, f"review gate {field}")

    layout = contract["dsw3_execution_layout"]
    _assert_equal(layout["host"], "DSW3", "execution host")
    _assert_equal(
        layout["root_identity"],
        {
            "scheme": "stable_contract_version",
            "contract_version": "v2",
            "independent_of_benchmark_commit": True,
        },
        "stable root identity policy",
    )
    _assert_equal(layout["root"], EXECUTION_ROOT, "execution root")
    subdirectories = {
        "problem": f"{EXECUTION_ROOT}/problem",
        "bench": f"{EXECUTION_ROOT}/bench",
        "artifact": f"{EXECUTION_ROOT}/artifact",
        "site_packages": f"{EXECUTION_ROOT}/site-packages",
        "output": f"{EXECUTION_ROOT}/output",
        "receipts": f"{EXECUTION_ROOT}/receipts",
    }
    _assert_equal(layout["subdirectories"], subdirectories, "DSW3 subdirectories")
    _assert_equal(
        layout["allowed_search_roots"],
        list(subdirectories.values()),
        "allowed search roots and order",
    )
    _assert_equal(
        layout["artifact_path"],
        f"{EXECUTION_ROOT}/artifact/quspin_ad-0.1.0-py3-none-any.whl",
        "artifact path",
    )
    _assert_equal(
        layout["skill_path"],
        f"{EXECUTION_ROOT}/bench/skills/adct-public-benchmark/SKILL.md",
        "absolute skill path",
    )
    _assert_equal(
        layout["skill_repository_path"],
        "skills/adct-public-benchmark/SKILL.md",
        "repository skill path",
    )

    run = contract["run_contract"]
    _assert_equal(tuple(run["case_order"]), expected_case_ids(), "20-case order")
    _assert_equal(run["case_count"], 20, "Candidate case count")
    _assert_equal(run["case_partition"], {"surface": 2, "science": 12, "error": 6}, "case partition")
    for field, expected in (
        ("allowed_run_count", 1),
        ("timing_allowed", False),
        ("retry_allowed", False),
        ("partial_result_allowed", False),
        ("raw_surface_mismatch_is_transport_valid", True),
        ("raw_science_raise_is_transport_valid", True),
        ("raw_mixed_call_outcomes_are_transport_valid", True),
        ("raw_error_return_is_transport_valid", True),
        ("expected_semantics_classified_in", "aggregate_public_case_evaluation"),
        ("exact_host_bound_in", ["raw_authorization", "raw_installation"]),
        ("q07_allowed", False),
        ("q18_allowed", False),
    ):
        _assert_equal(run[field], expected, f"run contract {field}")

    calibration = load_json(CALIBRATION_PATH)
    observed_controls = tuple(
        row["control_id"] for row in calibration["negative_controls"]
    )
    _assert_equal(observed_controls, CONTROL_IDS, "Stage A control denominator/order")
    controls = contract["calibration_controls"]
    _assert_equal(controls["control_count"], 7, "calibration control count")
    _assert_equal(controls["candidate_case_count"], 0, "control Candidate count")
    _assert_equal(
        controls["role"],
        "candidate_independent_stage_a_calibration_only",
        "calibration control role",
    )
    for field in (
        "included_in_20_case_order",
        "included_in_candidate_call_accounting",
        "included_in_public_correctness_verdict",
        "rerun_during_candidate_execution",
    ):
        _assert_equal(controls[field], False, f"calibration control {field}")

    separation = contract["public_custody_separation"]
    _assert_equal(separation["execution_domain"], "public_only", "execution domain")
    for field in (
        "custody_material_access",
        "custody_receipt_access",
        "candidate_repository_clone_or_source_access",
        "private_examiner_pass_supplies_public_inputs",
        "private_examiner_pass_authorizes_public_execution",
    ):
        _assert_equal(separation[field], False, f"public/custody separation {field}")

    Draft202012Validator.check_schema(load_json(RAW_SCHEMA_PATH))
    Draft202012Validator.check_schema(load_json(RESULT_SCHEMA_PATH))


def validate_call_accounting(receipt: dict[str, Any]) -> None:
    expected_entries = tuple(sorted(expected_public_items()[:-1]))
    rows = receipt["entry_invocations"]
    entries = tuple(row["entry"] for row in rows)
    _assert_equal(entries, expected_entries, "call-accounting entry denominator/order")
    if len(entries) != len(set(entries)):
        raise AssertionError("call-accounting contains duplicate entry identities")
    calls = receipt["calls"]
    _assert_equal(receipt["total_invocations"], len(calls), "retained call count")
    _assert_equal(
        receipt["total_invocations"],
        sum(row["count"] for row in rows),
        "per-entry call count sum",
    )
    seen_per_entry = {entry: 0 for entry in expected_entries}
    for ordinal, call in enumerate(calls, start=1):
        _assert_equal(call["ordinal"], ordinal, "call ordinal")
        _assert_equal(call["call_id"], f"call-{ordinal:06d}", "call id")
        entry = call["entry"]
        if entry not in seen_per_entry:
            raise AssertionError(f"call-accounting unknown entry: {entry}")
        seen_per_entry[entry] += 1
        _assert_equal(call["entry_invocation"], seen_per_entry[entry], "entry invocation ordinal")
    _assert_equal(
        {row["entry"]: row["count"] for row in rows},
        seen_per_entry,
        "retained calls versus entry counts",
    )


def _git(*arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return completed.stdout.strip()


def _validate_benchmark_checkout(binding: dict[str, Any]) -> None:
    _assert_equal(binding["repository"], BENCH_REPOSITORY, "runtime benchmark remote")
    _assert_equal(binding["commit"], _git("rev-parse", "HEAD"), "runtime benchmark commit")
    _assert_equal(binding["tree"], _git("rev-parse", "HEAD^{tree}"), "runtime benchmark tree")
    if _git("status", "--porcelain"):
        raise AssertionError("runtime benchmark checkout is not clean")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", BENCH_BASE_COMMIT, binding["commit"]],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def validate_raw_observation(
    observation: dict[str, Any], *, verify_benchmark_checkout: bool = True
) -> None:
    validate_schema(observation, RAW_SCHEMA_PATH)
    contract = load_json(CONTRACT_PATH)
    validate_execution_contract(contract)
    authorization = observation["authorization_binding"]
    _assert_equal(authorization["contract_sha256"], sha256_file(CONTRACT_PATH), "contract SHA-256 binding")
    if verify_benchmark_checkout:
        _validate_benchmark_checkout(authorization["benchmark"])

    installation = observation["installation_binding"]
    _assert_equal(
        installation["payload"]["verified_member_count"],
        installation["payload"]["wheel_member_count"],
        "installed wheel payload member coverage",
    )
    _assert_equal(authorization["host"], HOST_BINDING, "raw authorization Host")
    _assert_equal(installation["host"], HOST_BINDING, "raw installation Host")
    _assert_equal(installation["host"], authorization["host"], "raw Host binding agreement")

    cases = _case_records()
    observations = observation["case_observations"]
    observed_ids = tuple(row["case_id"] for row in observations)
    expected_ids = tuple(row["case_id"] for row in cases)
    _assert_equal(observed_ids, expected_ids, "raw 20-case order")
    if len(observed_ids) != len(set(observed_ids)):
        raise AssertionError("raw observation contains duplicate case identities")

    validate_call_accounting(observation["call_accounting"])
    calls = observation["call_accounting"]["calls"]
    calls_by_id = {call["call_id"]: call for call in calls}
    assigned: list[str] = []
    for specification, observed in zip(cases, observations, strict=True):
        kind = specification["case_kind"]
        allowed_statuses = {
            "surface": {"observed"},
            "science": {"returned", "raised", "mixed"},
            "error": {"returned", "raised", "mixed"},
        }[kind]
        if observed["status"] not in allowed_statuses:
            raise AssertionError(
                f"{observed['case_id']} raw transport status is invalid for {kind}: "
                f"{observed['status']}"
            )
        call_ids = observed["call_ids"]
        if kind == "surface":
            _assert_equal(call_ids, [], f"{observed['case_id']} surface call assignment")
        elif not call_ids:
            raise AssertionError(f"{observed['case_id']} has no assigned Candidate call")
        case_call_entries: list[str] = []
        case_call_outcomes: list[str] = []
        for call_id in call_ids:
            if call_id not in calls_by_id:
                raise AssertionError(f"{observed['case_id']} references unknown call_id {call_id}")
            case_call_entries.append(calls_by_id[call_id]["entry"])
            case_call_outcomes.append(calls_by_id[call_id]["outcome"])
            assigned.append(call_id)
        if kind != "surface":
            _assert_equal(
                set(case_call_entries),
                set(specification["entries"]),
                f"{observed['case_id']} called-entry coverage",
            )
            distinct_outcomes = set(case_call_outcomes)
            derived_status = (
                "returned"
                if distinct_outcomes == {"returned"}
                else "raised"
                if distinct_outcomes == {"raised"}
                else "mixed"
            )
            _assert_equal(
                observed["status"],
                derived_status,
                f"{observed['case_id']} status derived from per-call outcomes",
            )
    _assert_equal(assigned, [call["call_id"] for call in calls], "case-to-call complete ordered assignment")
    if len(assigned) != len(set(assigned)):
        raise AssertionError("a Candidate call is assigned to more than one case")


def _duplicate_ids(values: Iterable[str]) -> list[str]:
    counts = Counter(values)
    return sorted(value for value, count in counts.items() if count > 1)


def validate_aggregate_result(
    result: dict[str, Any],
    observation: dict[str, Any],
    *,
    observation_path: Path | None = None,
    verify_benchmark_checkout: bool = True,
) -> None:
    validate_raw_observation(
        observation, verify_benchmark_checkout=verify_benchmark_checkout
    )
    validate_schema(result, RESULT_SCHEMA_PATH)
    _assert_equal(
        result["authorization_binding"]["contract_sha256"],
        sha256_file(CONTRACT_PATH),
        "aggregate contract SHA-256",
    )
    if observation_path is not None:
        _assert_equal(
            result["observation_binding"]["sha256"],
            sha256_file(observation_path),
            "aggregate raw-observation SHA-256",
        )
    _assert_equal(
        result["candidate_binding"],
        observation["authorization_binding"]["candidate"],
        "aggregate Candidate binding",
    )

    specifications = _case_records()
    raw_rows = observation["case_observations"]
    result_rows = result["case_results"]
    result_ids = [row["case_id"] for row in result_rows]
    expected_ids = [row["case_id"] for row in specifications]
    _assert_equal(result_ids, expected_ids, "aggregate 20-case order")
    if _duplicate_ids(result_ids):
        raise AssertionError(f"aggregate duplicate case identities: {_duplicate_ids(result_ids)}")

    checked_entries: set[str] = set()
    for specification, raw, aggregate in zip(
        specifications, raw_rows, result_rows, strict=True
    ):
        case_id = specification["case_id"]
        _assert_equal(aggregate["case_kind"], specification["case_kind"], f"{case_id} kind")
        _assert_equal(aggregate["support_family"], specification["support_family"], f"{case_id} support family")
        _assert_equal(aggregate["observation_state"], raw["status"], f"{case_id} observation state")
        expected_checks = [check["check_id"] for check in specification["checks"]]
        observed_checks = [check["check_id"] for check in aggregate["check_results"]]
        _assert_equal(observed_checks, expected_checks, f"{case_id} check order")
        if len(observed_checks) != len(set(observed_checks)):
            raise AssertionError(f"{case_id} contains duplicate check identities")
        statuses = [check["status"] for check in aggregate["check_results"]]
        forced_failure = (
            case_id == "surface-exact-exports"
            and observation["surface_observation"]["observed_all"]
            != list(expected_public_items()[:-1])
        ) or (
            case_id == "surface-version"
            and observation["surface_observation"]["observed_version"]
            != EXPECTED_VERSION_OBSERVATION
        ) or (
            specification["case_kind"] == "science" and raw["status"] != "returned"
        ) or (
            specification["case_kind"] == "error" and raw["status"] != "raised"
        )
        if forced_failure and "fail" not in statuses:
            raise AssertionError(
                f"{case_id} raw failure must be classified by a failing public check"
            )
        expected_verdict = (
            "fail"
            if "fail" in statuses
            else "not_evaluated"
            if "not_evaluated" in statuses
            else "pass"
        )
        _assert_equal(aggregate["case_verdict"], expected_verdict, f"{case_id} verdict")
        expected_coverage = "uncovered" if expected_verdict == "not_evaluated" else "checked"
        _assert_equal(aggregate["coverage_state"], expected_coverage, f"{case_id} coverage state")
        if aggregate["coverage_state"] == "checked":
            checked_entries.update(specification["entries"])

    observed_ids = [row["case_id"] for row in raw_rows]
    missing = sorted(set(expected_ids) - set(observed_ids))
    unknown = sorted(set(observed_ids) - set(expected_ids))
    duplicates = _duplicate_ids(observed_ids)
    uncovered_entries = sorted(set(expected_public_items()) - checked_entries)
    checked_rows = [row for row in result_rows if row["coverage_state"] == "checked"]
    complete = (
        len(checked_rows) == 20
        and not missing
        and not unknown
        and not duplicates
        and not uncovered_entries
        and observed_ids == expected_ids
    )
    coverage = result["coverage"]
    expected_coverage = {
        "expected_case_count": 20,
        "observed_case_count": len(raw_rows),
        "checked_case_count": len(checked_rows),
        "surface_case_count": sum(row["case_kind"] == "surface" for row in checked_rows),
        "science_case_count": sum(row["case_kind"] == "science" for row in checked_rows),
        "error_case_count": sum(row["case_kind"] == "error" for row in checked_rows),
        "expected_public_item_count": 25,
        "checked_public_item_count": len(checked_entries),
        "missing_case_ids": missing,
        "unknown_case_ids": unknown,
        "duplicate_case_ids": duplicates,
        "uncovered_entries": uncovered_entries,
        "case_order_matches": observed_ids == expected_ids,
        "complete": complete,
    }
    _assert_equal(coverage, expected_coverage, "aggregate coverage")

    call_accounting = observation["call_accounting"]
    assigned_count = sum(len(row["call_ids"]) for row in raw_rows)
    expected_accounting = {
        "execution_sequence": 1,
        "case_observation_count": len(raw_rows),
        "unique_case_count": len(set(observed_ids)),
        "total_invocations": call_accounting["total_invocations"],
        "retained_call_count": len(call_accounting["calls"]),
        "assigned_call_count": assigned_count,
        "call_accounting_valid": True,
    }
    _assert_equal(result["accounting"], expected_accounting, "aggregate accounting")

    _assert_equal(
        result["calibration_controls"],
        {
            "control_count": 7,
            "role": "candidate_independent_stage_a_calibration_only",
            "candidate_case_count": 0,
            "included_in_candidate_call_accounting": False,
            "included_in_result_state": False,
        },
        "aggregate calibration-control boundary",
    )
    case_verdicts = [row["case_verdict"] for row in result_rows]
    expected_state = (
        "public_correctness_incomplete"
        if not complete or "not_evaluated" in case_verdicts
        else "public_correctness_fail"
        if "fail" in case_verdicts
        else "public_correctness_pass"
    )
    _assert_equal(result["result_state"], expected_state, "aggregate result state")


def validate() -> dict[str, Any]:
    contract = load_json(CONTRACT_PATH)
    validate_execution_contract(contract)
    cases = _case_records()
    return {
        "execution_authorized_after_fresh_review": True,
        "candidate_cases": len(cases),
        "surface_cases": sum(row["case_kind"] == "surface" for row in cases),
        "science_cases": sum(row["case_kind"] == "science" for row in cases),
        "error_cases": sum(row["case_kind"] == "error" for row in cases),
        "calibration_only_controls": len(CONTROL_IDS),
        "candidate_executions": 0,
        "q07_executions": 0,
        "q18_executions": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observation", type=Path)
    parser.add_argument("--result", type=Path)
    arguments = parser.parse_args()
    if arguments.result is not None and arguments.observation is None:
        parser.error("--result requires --observation")
    if arguments.observation is None:
        print(json.dumps(validate(), indent=2, sort_keys=True))
        return
    observation = load_json(arguments.observation)
    if arguments.result is None:
        validate_raw_observation(observation)
        print(json.dumps({"raw_observation": "valid", "result_state": "raw_observation_only"}, indent=2, sort_keys=True))
        return
    result = load_json(arguments.result)
    validate_aggregate_result(
        result,
        observation,
        observation_path=arguments.observation,
    )
    print(json.dumps({"aggregate_result": "valid", "result_state": result["result_state"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
