"""Independent tests for JSON-stable active-coordinate partitions.

These tests open benchmark-owned files only.  They do not open, import, or
execute a Candidate repository, artifact, or Python package.
"""

from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

from adapters.quspin_public_unit import ContractError, aggregate_interface_outcomes


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.json"
EVALUATOR_PATH = ROOT / "tools/check_quspin_ad_v012_unit.py"
SUPPORT_PATH = ROOT / "tests/test_quspin_ad_public_unit_evaluator.py"

EXPECTED_REORDERED_PARTITIONS = {
    "expectation.pure.protocol.active-coordinate-partition",
    "expectation.density.protocol.active-coordinate-partition",
    "variance.normalized-pure.protocol.active-coordinate-partition",
    "variance.unit-trace-density.protocol.active-coordinate-partition",
    "variance.raw-complex-operator.protocol.active-coordinate-partition",
    "thermal.complex-hermitian.protocol.active-coordinate-partition",
    "thermal.general-complex-operator.protocol.active-coordinate-partition",
    "piecewise.noncommuting.protocol.active-coordinate-partition",
}


def _load_module(name: str, path: Path):
    specification = importlib.util.spec_from_file_location(name, path)
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def _passing_results(contract: dict) -> list[dict]:
    support = _load_module("quspin_json_roundtrip_test_support", SUPPORT_PATH)
    return support._passing_results(contract)


def _partition(results: list[dict], check_id: str) -> dict:
    return next(
        check
        for case in results
        for check in case["checks"]
        if check["check_id"] == check_id
    )


def test_sorted_json_roundtrip_preserves_all_three_passing_outcomes() -> None:
    evaluator = _load_module("quspin_json_roundtrip_evaluator", EVALUATOR_PATH)
    contract = _contract()
    passing = _passing_results(contract)

    active_order_by_case = {
        interface["evaluator_case_ids"][0]: [
            item["name"]
            for item in interface["inputs"]
            if item["role"] == "active"
        ]
        for interface in contract["interfaces"]
    }
    reordered = {
        check["check_id"]
        for case in passing
        for check in case["checks"]
        if check["check_id"].endswith(".protocol.active-coordinate-partition")
        and list(check["active_coordinate_blocks"])
        != sorted(active_order_by_case[case["case_id"]])
    }
    assert reordered == EXPECTED_REORDERED_PARTITIONS

    round_tripped = json.loads(json.dumps(passing, sort_keys=True))
    outcomes = aggregate_interface_outcomes(contract, round_tripped)
    dimensions = evaluator._derive_outcome_dimensions(contract, round_tripped)

    assert len(outcomes) == 15
    assert all(item["outcome"] == "pass" for item in outcomes)
    assert dimensions["scientific_numerical"]["outcome"] == "pass"
    assert dimensions["public_interface_validation"]["outcome"] == "pass"
    assert sum(len(case["checks"]) for case in round_tripped) == 779


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("name-set", "name every active input"),
        ("swapped-name-ranges", "order differs"),
        ("gap", "overlaps, has a gap, or is empty"),
        ("overlap", "overlaps, has a gap, or is empty"),
        ("negative-width", "overlaps, has a gap, or is empty"),
        ("non-integer", "invalid bounds"),
    ],
)
def test_roundtrip_repair_still_rejects_invalid_partitions(
    mutation: str, message: str
) -> None:
    contract = _contract()
    results = _passing_results(contract)
    check = _partition(
        results, "expectation.pure.protocol.active-coordinate-partition"
    )

    if mutation == "name-set":
        check["active_coordinate_blocks"] = {
            "state_or_density": [0, 1],
            "renamed_operator": [1, 2],
        }
    elif mutation == "swapped-name-ranges":
        check["active_coordinate_blocks"] = {
            "state_or_density": [1, 2],
            "operator": [0, 1],
        }
    elif mutation == "gap":
        check["active_coordinate_blocks"] = {
            "state_or_density": [0, 1],
            "operator": [2, 3],
        }
        check["active_real_coordinates"] = 3
    elif mutation == "overlap":
        check["active_coordinate_blocks"] = {
            "state_or_density": [0, 2],
            "operator": [1, 3],
        }
        check["active_real_coordinates"] = 3
    elif mutation == "negative-width":
        check["active_coordinate_blocks"] = {
            "state_or_density": [0, 1],
            "operator": [2, 1],
        }
    elif mutation == "non-integer":
        check["active_coordinate_blocks"] = {
            "state_or_density": [0, 1],
            "operator": [1, 2.0],
        }
    else:  # pragma: no cover - the parameter table is closed above.
        raise AssertionError(mutation)

    round_tripped = json.loads(json.dumps(results, sort_keys=True))
    with pytest.raises(ContractError, match=message):
        aggregate_interface_outcomes(contract, round_tripped)


def test_boolean_and_noninteger_totals_are_not_native_integer_counts() -> None:
    contract = _contract()
    for invalid_total in (True, 2.0):
        results = deepcopy(_passing_results(contract))
        check = _partition(
            results, "expectation.pure.protocol.active-coordinate-partition"
        )
        check["active_real_coordinates"] = invalid_total
        with pytest.raises(ContractError, match="invalid total coordinate count"):
            aggregate_interface_outcomes(contract, results)
