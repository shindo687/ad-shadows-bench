"""Candidate-isolated tests for the post-evaluation unit-evaluator repair."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

from adapters.candidates.quspin_ad_v012 import QuSpinADV012Adapter
from adapters.quspin_public_unit import (
    ContractError,
    OperatorFamilyHandle,
    validate_contract,
    validate_contract_against_schema,
)


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.json"
SCHEMA_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.schema.json"
EVALUATOR_PATH = ROOT / "tools/check_quspin_ad_v012_unit.py"
PUBLIC_EVALUATOR_TEST_PATH = ROOT / "tests/test_quspin_ad_public_unit_evaluator.py"


def _load_evaluator():
    specification = importlib.util.spec_from_file_location(
        "quspin_ad_v012_unit_result_classification_repair", EVALUATOR_PATH
    )
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _load_public_evaluator_test_support():
    specification = importlib.util.spec_from_file_location(
        "quspin_public_unit_existing_test_support", PUBLIC_EVALUATOR_TEST_PATH
    )
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _passing_required_results(contract: dict) -> list[dict]:
    return _load_public_evaluator_test_support()._passing_results(contract)


def _force_failure(results: list[dict], check_id: str) -> None:
    for case in results:
        for check in case["checks"]:
            if check["check_id"] == check_id:
                check["outcome"] = "fail"
                case["outcome"] = "fail"
                return
    raise AssertionError(f"missing synthetic check {check_id}")


class _PublicPackageProbe:
    def __init__(self) -> None:
        self.received = []

    def piecewise_evolve(self, family, *args, **kwargs):
        self.received.append(("piecewise_evolve", family))
        if not isinstance(family, str):
            raise TypeError("family must be an OperatorFamily")
        return "piecewise-result"

    def lindblad_evolve(self, family, *args, **kwargs):
        self.received.append(("lindblad_evolve", family))
        if not isinstance(family, str):
            raise TypeError("family must be an OperatorFamily")
        return "lindblad-result"


def _adapter_without_candidate_import() -> tuple[QuSpinADV012Adapter, _PublicPackageProbe]:
    adapter = object.__new__(QuSpinADV012Adapter)
    package = _PublicPackageProbe()
    adapter.package = package
    adapter.calls = Counter()
    return adapter, package


@pytest.mark.parametrize("method_name", ["piecewise_evolve", "lindblad_evolve"])
def test_invalid_family_reaches_candidate_public_callable(method_name: str) -> None:
    adapter, package = _adapter_without_candidate_import()
    invalid = object()
    method = getattr(adapter, method_name)
    with pytest.raises(TypeError, match="family must be an OperatorFamily"):
        if method_name == "piecewise_evolve":
            method(invalid, [], [], [])
        else:
            method(invalid, [], [[]], [])

    assert package.received == [(method_name, invalid)]
    assert adapter.call_counts()[method_name] == 1


@pytest.mark.parametrize("method_name", ["piecewise_evolve", "lindblad_evolve"])
def test_valid_neutral_family_is_unwrapped_before_candidate_call(method_name: str) -> None:
    adapter, package = _adapter_without_candidate_import()
    handle = OperatorFamilyHandle(
        native="native-family",
        terms=None,
        constant=None,
        names=(),
        dimension=1,
        n_parameters=0,
    )
    method = getattr(adapter, method_name)
    if method_name == "piecewise_evolve":
        result = method(handle, [], [], [])
        assert result == "piecewise-result"
    else:
        result = method(handle, [], [[]], [])
        assert result == "lindblad-result"
    assert package.received == [(method_name, "native-family")]
    assert adapter.call_counts()[method_name] == 1


def test_contract_removes_unsubstantiated_nonboolean_rejection_policy() -> None:
    contract = _contract()
    coverage = validate_contract(contract)
    rendered = json.dumps(contract, sort_keys=True)
    assert "nonboolean-return-trajectory" not in rendered
    assert "non-boolean return_trajectory" not in rendered
    assert contract["coverage"]["required_evidence_check_denominator"] == 335
    assert coverage["required_evidence_count"] == 335


def test_all_779_formal_checks_have_one_explicit_legal_classification() -> None:
    contract = _contract()
    validate_contract_against_schema(contract, _schema())
    coverage = validate_contract(contract)
    rows = contract["outcome_dimension_classification"]["check_classifications"]

    assert len(rows) == 779
    assert len({(row["case_id"], row["check_id"]) for row in rows}) == 779
    assert len({row["check_id"] for row in rows}) == 779
    assert coverage["outcome_dimension_classified_check_count"] == 779
    assert coverage["scientific_numerical_classified_check_count"] == 611
    assert coverage["public_interface_validation_classified_check_count"] == 329
    assert coverage["dual_dimension_classified_check_count"] == 161


@pytest.mark.parametrize(
    "check_id",
    [
        "from-quspin.git-identity",
        "from-quspin.import-path",
        "from-quspin.clean-source",
        "family.immutable",
    ],
)
def test_engineering_check_failure_is_interface_only(check_id: str) -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    _force_failure(results, check_id)
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    assert dimensions["scientific_numerical"]["outcome"] == "pass"
    assert dimensions["scientific_numerical"]["failed_check_ids"] == []
    assert dimensions["public_interface_validation"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["failed_check_ids"] == [
        next(
            f"{interface['evaluator_case_ids'][0]}:{check_id}"
            for interface in contract["interfaces"]
            if any(
                check_id in row["evidence_check_ids"]
                for row in interface["execution_ledger"]
            )
        )
    ]


def test_real_numerical_failure_is_scientific_only() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    _force_failure(results, "matrix.analytic-jacobian")
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    assert dimensions["scientific_numerical"]["outcome"] == "fail"
    assert dimensions["scientific_numerical"]["failed_check_ids"] == [
        "math.matrix:matrix.analytic-jacobian"
    ]
    assert dimensions["public_interface_validation"]["outcome"] == "pass"
    assert dimensions["public_interface_validation"]["failed_check_ids"] == []


def test_physical_domain_failure_is_reported_in_both_dimensions() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    _force_failure(results, "lindblad.invalid-domain-nan")
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    expected = ["math.lindblad-evolve:lindblad.invalid-domain-nan"]
    assert dimensions["scientific_numerical"]["outcome"] == "fail"
    assert dimensions["scientific_numerical"]["failed_check_ids"] == expected
    assert dimensions["public_interface_validation"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["failed_check_ids"] == expected


def test_plain_input_boundary_failure_is_interface_only() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    _force_failure(results, "piecewise.non-family")
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    assert dimensions["scientific_numerical"]["outcome"] == "pass"
    assert dimensions["scientific_numerical"]["failed_check_ids"] == []
    assert dimensions["public_interface_validation"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["failed_check_ids"] == [
        "math.piecewise-evolve:piecewise.non-family"
    ]


def test_numerical_jit_failure_is_reported_in_both_dimensions() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    _force_failure(results, "matrix.affine.protocol.jit-jvp")
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    expected = ["math.matrix:matrix.affine.protocol.jit-jvp"]
    assert dimensions["scientific_numerical"]["failed_check_ids"] == expected
    assert dimensions["public_interface_validation"]["failed_check_ids"] == expected


def test_evaluator_obeys_explicit_table_instead_of_check_name_or_ledger_kind() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    row = next(
        item
        for item in contract["outcome_dimension_classification"][
            "check_classifications"
        ]
        if item["check_id"] == "family.immutable"
    )
    row["dimensions"] = ["scientific_numerical"]
    results = _passing_required_results(contract)
    _force_failure(results, "family.immutable")
    dimensions = evaluator._derive_outcome_dimensions(contract, results)

    assert dimensions["scientific_numerical"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["outcome"] == "pass"


def test_missing_check_fails_only_its_explicit_dimension() -> None:
    evaluator = _load_evaluator()
    contract = _contract()
    results = _passing_required_results(contract)
    mutated = deepcopy(results)
    case = next(item for item in mutated if item["case_id"] == "math.lindblad-evolve")
    case["checks"] = [
        item for item in case["checks"] if item["check_id"] != "lindblad.non-family"
    ]
    dimensions = evaluator._derive_outcome_dimensions(contract, mutated)

    assert dimensions["scientific_numerical"]["outcome"] == "pass"
    assert dimensions["public_interface_validation"]["outcome"] == "fail"
    assert dimensions["public_interface_validation"]["missing_check_ids"] == [
        "math.lindblad-evolve:lindblad.non-family"
    ]


def _classification_rows(contract: dict) -> list[dict]:
    return contract["outcome_dimension_classification"]["check_classifications"]


def test_schema_and_builtin_validation_reject_omitted_classification() -> None:
    contract = _contract()
    _classification_rows(contract).pop()
    with pytest.raises(ContractError, match="JSON Schema"):
        validate_contract_against_schema(contract, _schema())
    with pytest.raises(ContractError, match="exactly one classification"):
        validate_contract(contract)


def test_builtin_validation_rejects_duplicate_check_id_even_with_other_dimensions() -> None:
    contract = _contract()
    rows = _classification_rows(contract)
    rows[-1] = {
        "case_id": rows[0]["case_id"],
        "check_id": rows[0]["check_id"],
        "dimensions": ["public_interface_validation"],
    }
    with pytest.raises(ContractError, match="repeats check_id"):
        validate_contract(contract)


def test_builtin_validation_rejects_unknown_and_missing_classification() -> None:
    contract = _contract()
    _classification_rows(contract)[-1]["check_id"] = "unknown.required-check"
    with pytest.raises(ContractError, match="does not match the formal-result manifest"):
        validate_contract(contract)


def test_schema_and_builtin_validation_reject_changed_dimension_registry() -> None:
    contract = _contract()
    contract["outcome_dimension_classification"]["allowed_dimensions"].pop()
    with pytest.raises(ContractError, match="JSON Schema"):
        validate_contract_against_schema(contract, _schema())
    with pytest.raises(ContractError, match="names or order"):
        validate_contract(contract)


@pytest.mark.parametrize(
    "dimensions",
    [[], ["unknown_dimension"], ["scientific_numerical", "scientific_numerical"]],
)
def test_schema_and_builtin_validation_reject_illegal_dimension_lists(
    dimensions: list[str],
) -> None:
    contract = _contract()
    _classification_rows(contract)[0]["dimensions"] = dimensions
    with pytest.raises(ContractError, match="JSON Schema"):
        validate_contract_against_schema(contract, _schema())
    with pytest.raises(ContractError, match="classification .* is invalid"):
        validate_contract(contract)


def test_interface_failure_still_fails_strict_overall_operation_result() -> None:
    evaluator = _load_evaluator()
    support = _load_public_evaluator_test_support()
    contract = _contract()
    results = support._passing_results(contract)
    injected = evaluator.apply_fault_injection(
        results, "math.piecewise-evolve", "piecewise.non-family"
    )

    outcomes = evaluator.aggregate_interface_outcomes(contract, injected)
    dimensions = evaluator._derive_outcome_dimensions(contract, injected)
    piecewise = next(item for item in outcomes if item["operation"] == "piecewise_evolve")
    assert piecewise["outcome"] == "fail"
    assert dimensions["scientific_numerical"]["outcome"] == "pass"
    assert dimensions["public_interface_validation"]["outcome"] == "fail"
