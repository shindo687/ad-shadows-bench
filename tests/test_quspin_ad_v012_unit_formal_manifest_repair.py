"""Candidate-isolated checks for the complete 779-check formal manifest."""

from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

from adapters.quspin_public_unit import (
    ContractError,
    _expected_structural_member_ids,
    expected_formal_checks_by_case,
    required_evidence_by_case,
    required_structural_protocol_ids,
    validate_contract,
    validate_contract_against_schema,
)


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.json"
SCHEMA_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.schema.json"
EVALUATOR_PATH = ROOT / "tools/check_quspin_ad_v012_unit.py"
SUPPORT_PATH = ROOT / "tests/test_quspin_ad_public_unit_evaluator.py"


def _load_module(name: str, path: Path):
    specification = importlib.util.spec_from_file_location(name, path)
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _source_planned_checks_by_case(contract: dict) -> dict[str, set[str]]:
    """Reconstruct planned IDs from evaluator source, never from Candidate output."""

    source = EVALUATOR_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    case_functions: dict[str, str] = {}
    for node in tree.body:
        value = node.value if isinstance(node, (ast.Assign, ast.AnnAssign)) else None
        targets = (
            node.targets
            if isinstance(node, ast.Assign)
            else ([node.target] if isinstance(node, ast.AnnAssign) else [])
        )
        if value is not None and any(
            isinstance(target, ast.Name) and target.id == "CASE_FUNCTIONS"
            for target in targets
        ):
            case_functions = {
                value_node.id: ast.literal_eval(key_node)
                for key_node, value_node in zip(value.keys, value.values)
            }
    assert len(case_functions) == 15

    case_order = [
        interface["evaluator_case_ids"][0] for interface in contract["interfaces"]
    ]
    planned = {case_id: set() for case_id in case_order}
    recorder_methods = {
        "predicate",
        "compare",
        "raises",
        "rejects_or_returns_nonfinite",
        "structural_group",
    }
    step_count = len(contract["numerical_policy"]["finite_difference_steps"])
    scalar_labels: set[str] = set()
    helper_labels: set[str] = set()

    for function in (
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in case_functions
    ):
        case_id = case_functions[function.name]
        for call in ast.walk(function):
            if (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "recorder"
                and call.func.attr in recorder_methods
                and call.args
                and isinstance(call.args[0], ast.Constant)
                and isinstance(call.args[0].value, str)
            ):
                planned[case_id].add(call.args[0].value)
            if not (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "check_value_jvp_vjp"
            ):
                continue
            label = ast.literal_eval(call.args[1])
            helper_labels.add(label)
            scalar_keyword = next(
                keyword for keyword in call.keywords if keyword.arg == "scalar_output"
            )
            assert isinstance(scalar_keyword.value, ast.Constant)
            assert isinstance(scalar_keyword.value.value, bool)
            scalar_output = scalar_keyword.value.value
            if scalar_output:
                scalar_labels.add(label)

            helper_ids = {
                f"{label}.value",
                f"{label}.finite-value",
                f"{label}.protocol.value",
                f"{label}.finite-difference-stability",
                f"{label}.protocol.all-coordinates-five-steps",
                f"{label}.protocol.mixed-jvp-five-steps",
                f"{label}.protocol.vjp-all-coordinates-five-steps",
                f"{label}.jit-value",
                f"{label}.jit-derivative",
                f"{label}.jit-jvp",
                f"{label}.jit-vjp",
                f"{label}.protocol.jit-value",
                f"{label}.protocol.jit-jvp",
                f"{label}.protocol.jit-vjp",
                f"{label}.protocol.active-coordinate-partition",
                f"{label}.reference-call-accounting",
            }
            for family in ("all-coordinates.step", "mixed-jvp.step", "vjp.step"):
                helper_ids.update(
                    f"{label}.{family}-{index}"
                    for index in range(1, step_count + 1)
                )
            if scalar_output:
                helper_ids.update(
                    f"{label}.gradient.step-{index}"
                    for index in range(1, step_count + 1)
                )
                helper_ids.update(
                    {
                        f"{label}.protocol.gradient-all-coordinates-five-steps",
                        f"{label}.jit-gradient",
                        f"{label}.protocol.jit-gradient",
                    }
                )
            planned[case_id].update(helper_ids)

    assert len(helper_labels) == 18
    assert scalar_labels == {"fidelity.complex", "entropy.full-rank"}
    assert "candidate_value.size == 1" not in source
    return planned


def test_contract_manifest_has_three_disjoint_complete_components() -> None:
    contract = _contract()
    validate_contract_against_schema(contract, _schema())
    coverage = validate_contract(contract)
    anchors = required_evidence_by_case(contract)
    expected = expected_formal_checks_by_case(contract)
    step_count = len(contract["numerical_policy"]["finite_difference_steps"])
    structural = {case_id: set() for case_id in anchors}
    for check_id in required_structural_protocol_ids(contract):
        case_id = next(
            case for case, check_ids in anchors.items() if check_id in check_ids
        )
        members = _expected_structural_member_ids(check_id, step_count)
        if members is not None:
            structural[case_id].update(members)
    supplemental = {case_id: set() for case_id in anchors}
    for row in contract["formal_result_manifest"]["supplemental_checks"]:
        supplemental[row["case_id"]].add(row["check_id"])

    assert sum(len(items) for items in anchors.values()) == 335
    assert sum(len(items) for items in structural.values()) == 353
    assert sum(len(items) for items in supplemental.values()) == 91
    assert sum(len(items) for items in expected.values()) == 779
    for case_id in expected:
        assert anchors[case_id].isdisjoint(structural[case_id])
        assert anchors[case_id].isdisjoint(supplemental[case_id])
        assert structural[case_id].isdisjoint(supplemental[case_id])
        assert expected[case_id] == (
            anchors[case_id] | structural[case_id] | supplemental[case_id]
        )
    assert coverage["formal_result_check_denominator"] == 779
    assert coverage["formal_result_ledger_anchor_check_count"] == 335
    assert coverage["formal_result_structural_member_check_count"] == 353
    assert coverage["formal_result_supplemental_check_count"] == 91


def test_source_plan_matches_candidate_independent_manifest_exactly() -> None:
    contract = _contract()
    expected = expected_formal_checks_by_case(contract)
    source_planned = _source_planned_checks_by_case(contract)

    assert source_planned == expected
    assert {case_id: len(ids) for case_id, ids in expected.items()} == {
        "api.version": 6,
        "api.operator-family": 23,
        "math.matrix": 38,
        "math.matvec": 104,
        "host.from-quspin": 23,
        "math.eigensystem": 43,
        "math.expectation": 68,
        "math.variance": 100,
        "math.fidelity": 46,
        "math.reduced-density": 52,
        "math.entanglement-entropy": 53,
        "math.thermal-expectation": 77,
        "math.evolve": 40,
        "math.piecewise-evolve": 51,
        "math.lindblad-evolve": 55,
    }


def test_supplemental_kinds_and_named_regressions_are_frozen() -> None:
    contract = _contract()
    rows = contract["formal_result_manifest"]["supplemental_checks"]
    counts = {
        kind: sum(row["kind"] == kind for row in rows)
        for kind in {row["kind"] for row in rows}
    }
    assert counts == {
        "evaluator-case-check": 9,
        "finite-difference-stability": 18,
        "helper-protocol-member": 46,
        "reference-call-accounting": 18,
    }
    by_id = {row["check_id"]: row for row in rows}
    assert by_id["piecewise.mixed-dtype-value"]["case_id"] == (
        "math.piecewise-evolve"
    )
    assert by_id["matvec.columns"]["case_id"] == "math.matvec"
    assert by_id["matrix.affine.finite-difference-stability"]["kind"] == (
        "finite-difference-stability"
    )
    assert by_id["matrix.affine.reference-call-accounting"]["kind"] == (
        "reference-call-accounting"
    )


def test_runtime_rejects_missing_unexpected_and_duplicate_actual_checks() -> None:
    evaluator = _load_module("quspin_formal_manifest_runtime", EVALUATOR_PATH)
    support = _load_module("quspin_formal_manifest_support", SUPPORT_PATH)
    contract = _contract()
    passing = support._passing_results(contract)
    assert sum(len(case["checks"]) for case in passing) == 779
    assert all(
        item["outcome"] == "pass"
        for item in evaluator.aggregate_interface_outcomes(contract, passing)
    )

    missing = deepcopy(passing)
    matvec = next(case for case in missing if case["case_id"] == "math.matvec")
    matvec["checks"] = [
        check for check in matvec["checks"] if check["check_id"] != "matvec.columns"
    ]
    with pytest.raises(ContractError, match="formal-result check manifest"):
        evaluator.aggregate_interface_outcomes(contract, missing)

    unexpected = deepcopy(passing)
    unexpected[0]["checks"].append(
        {"check_id": "version.unplanned-check", "outcome": "pass"}
    )
    with pytest.raises(ContractError, match="formal-result check manifest"):
        evaluator.aggregate_interface_outcomes(contract, unexpected)

    duplicate = deepcopy(passing)
    duplicate[0]["checks"].append(deepcopy(duplicate[0]["checks"][0]))
    with pytest.raises(ContractError, match="duplicate check"):
        evaluator.aggregate_interface_outcomes(contract, duplicate)


def test_case_early_termination_accounts_for_every_planned_check() -> None:
    evaluator = _load_module("quspin_formal_manifest_early", EVALUATOR_PATH)
    support = _load_module("quspin_formal_manifest_early_support", SUPPORT_PATH)
    contract = _contract()
    expected = expected_formal_checks_by_case(contract)
    results = support._passing_results(contract)
    failed = evaluator._failed_case(
        "math.matrix", RuntimeError("Candidate public call failed"), expected["math.matrix"]
    )
    assert len(failed["checks"]) == 38
    assert {check["check_id"] for check in failed["checks"]} == expected[
        "math.matrix"
    ]
    assert all(check["outcome"] == "fail" for check in failed["checks"])
    results = [
        failed if result["case_id"] == "math.matrix" else result
        for result in results
    ]

    outcomes = evaluator.aggregate_interface_outcomes(contract, results)
    matrix = next(item for item in outcomes if item["operation"] == "OperatorFamily.matrix")
    assert matrix["outcome"] == "fail"
    assert sum(len(case["checks"]) for case in results) == 779
    claims = evaluator._derive_execution_claims(contract, results)
    assert claims["formal_result_check_manifest_complete"] is True
    assert claims["formal_result_check_count"] == 779
    dimensions = evaluator._derive_outcome_dimensions(contract, results)
    assert dimensions["scientific_numerical"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["outcome"] == "fail"


@pytest.mark.parametrize(
    ("case_id", "check_id", "expected_dimensions"),
    [
        (
            "math.piecewise-evolve",
            "piecewise.mixed-dtype-value",
            {"scientific_numerical", "public_interface_validation"},
        ),
        ("math.matvec", "matvec.columns", {"scientific_numerical"}),
        (
            "math.matrix",
            "matrix.affine.finite-difference-stability",
            {"scientific_numerical"},
        ),
        (
            "math.matrix",
            "matrix.affine.reference-call-accounting",
            {"public_interface_validation"},
        ),
    ],
)
def test_named_supplemental_failure_fails_overall_and_a_classified_dimension(
    case_id: str, check_id: str, expected_dimensions: set[str]
) -> None:
    evaluator = _load_module(f"quspin_named_supplemental_{check_id}", EVALUATOR_PATH)
    support = _load_module(f"quspin_named_supplemental_support_{check_id}", SUPPORT_PATH)
    contract = _contract()
    results = evaluator.apply_fault_injection(
        support._passing_results(contract), case_id, check_id
    )
    outcomes = evaluator.aggregate_interface_outcomes(contract, results)
    assert any(item["outcome"] == "fail" for item in outcomes)
    dimensions = evaluator._derive_outcome_dimensions(contract, results)
    failed_dimensions = {
        dimension
        for dimension in ("scientific_numerical", "public_interface_validation")
        if dimensions[dimension]["outcome"] == "fail"
    }
    assert failed_dimensions == expected_dimensions


def test_every_planned_failure_reaches_at_least_one_reported_dimension() -> None:
    evaluator = _load_module("quspin_exhaustive_dimension_faults", EVALUATOR_PATH)
    support = _load_module("quspin_exhaustive_dimension_support", SUPPORT_PATH)
    contract = _contract()
    results = support._passing_results(contract)
    cases = {case["case_id"]: case for case in results}
    checks = {
        (case["case_id"], check["check_id"]): check
        for case in results
        for check in case["checks"]
    }
    rows = contract["outcome_dimension_classification"]["check_classifications"]
    assert len(rows) == len(checks) == 779

    for row in rows:
        pair = (row["case_id"], row["check_id"])
        check = checks[pair]
        case = cases[row["case_id"]]
        check["outcome"] = "fail"
        case["outcome"] = "fail"
        dimensions = evaluator._derive_outcome_dimensions(contract, results)
        failed_dimensions = {
            dimension
            for dimension in ("scientific_numerical", "public_interface_validation")
            if dimensions[dimension]["outcome"] == "fail"
        }
        assert failed_dimensions == set(row["dimensions"]), pair
        assert failed_dimensions, pair
        check["outcome"] = "pass"
        case["outcome"] = "pass"


def test_manifest_schema_and_cross_validation_reject_stale_or_repeated_rows() -> None:
    contract = _contract()
    contract["formal_result_manifest"]["supplemental_checks"].pop()
    with pytest.raises(ContractError, match="JSON Schema"):
        validate_contract_against_schema(contract, _schema())
    with pytest.raises(ContractError, match="supplemental_check_count is stale"):
        validate_contract(contract)

    repeated = _contract()
    rows = repeated["formal_result_manifest"]["supplemental_checks"]
    rows[-1] = {**rows[0], "kind": "evaluator-case-check"}
    with pytest.raises(ContractError, match="identifier is repeated"):
        validate_contract(repeated)

    stale = _contract()
    stale["formal_result_manifest"]["formal_check_denominator"] = 778
    with pytest.raises(ContractError, match="formal_check_denominator is stale"):
        validate_contract(stale)
