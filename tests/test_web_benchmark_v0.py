from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_web_benchmark_v0 import BUNDLE, PUBLIC_PACKAGES, validate


def _load(name: str) -> dict:
    return json.loads((BUNDLE / name).read_text(encoding="utf-8"))


def test_web_benchmark_v0_validates_against_frozen_sources() -> None:
    assert validate() == {
        "packages": 5,
        "runs": 7,
        "claims": 21,
        "nonclaims": 10,
        "sources": 9,
    }


def test_vina_is_fail_closed_and_absent_from_public_numbers() -> None:
    packages = {row["package_id"]: row for row in _load("packages.json")["records"]}
    vina = packages["autodock-vina"]
    assert vina["card_status"] == "review_pending"
    assert vina["headline_eligible"] is False
    assert vina["case_ids"] == []
    assert vina["surface_states"]["utility"]["state"] == "provisional"
    assert not any(
        row["package_id"] == "autodock-vina" for row in _load("runs.json")["records"]
    )
    assert not any(
        row["package_id"] == "autodock-vina" for row in _load("claims.json")["records"]
    )
    with (BUNDLE / "tables" / "utility-overview.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        assert {row["package_id"] for row in csv.DictReader(handle)} == PUBLIC_PACKAGES


def test_status_and_claim_taxonomies_do_not_collapse() -> None:
    manifest = _load("manifest.json")
    claims = _load("claims.json")
    packages = _load("packages.json")["records"]
    assert set(manifest["taxonomies"]["surfaces"]) == {
        "engineering",
        "examiner",
        "utility",
    }
    assert set(manifest["taxonomies"]["claim_classes"]) == {
        "measured",
        "projected",
        "structural",
        "workflow",
    }
    assert claims["projection_policy"]["published_projected_claim_count"] == 0
    assert not any(row["class"] == "projected" for row in claims["records"])
    for package in packages:
        assert set(package["surface_states"]) == {
            "engineering",
            "examiner",
            "utility",
        }


def test_strict_schema_rejects_malformed_package_document() -> None:
    packages = copy.deepcopy(_load("packages.json"))
    packages["records"][0]["unexpected"] = "not allowed"
    with pytest.raises(AssertionError, match="schema validation failed for packages"):
        validate({"packages": packages})


def test_verified_headline_claim_rejects_historical_source_rebind() -> None:
    claims = copy.deepcopy(_load("claims.json"))
    claim = next(
        row for row in claims["records"] if row["claim_id"] == "claim-quspin-02-gradient"
    )
    claim["source"]["source_id"] = "snapshot-adbc-quspin-02-historical"
    with pytest.raises(AssertionError):
        validate({"claims": claims})


def test_primary_metric_rejects_wrong_threshold_mutation() -> None:
    runs = copy.deepcopy(_load("runs.json"))
    run = next(row for row in runs["records"] if row["run_id"] == "run-adbc-fipy-01")
    run["primary_metric"]["allowed"] *= 2
    with pytest.raises(AssertionError, match="primary_metric.allowed"):
        validate({"runs": runs})


def test_declared_unit_rejects_joint_bundle_authority_mutation() -> None:
    runs = copy.deepcopy(_load("runs.json"))
    run = next(row for row in runs["records"] if row["run_id"] == "run-adbc-pmg-03")
    binding = run["primary_metric"]["source_bindings"]["unit"]
    run["primary_metric"]["unit"] = "angstrom"
    binding["normalized_value"] = "angstrom"
    binding["normalization_id"] = "pmg-cell-length-angstrom-v0"
    with pytest.raises(AssertionError, match="unknown trusted unit normalization"):
        validate({"runs": runs})


def test_timing_rejects_wrong_repetition_mutation() -> None:
    runs = copy.deepcopy(_load("runs.json"))
    run = next(row for row in runs["records"] if row["run_id"] == "run-adbc-pmg-03")
    run["descriptive_timings"][0]["repetitions"] = 6
    with pytest.raises(AssertionError, match="repetitions"):
        validate({"runs": runs})


def test_composite_values_reject_wrong_bound_value_mutation() -> None:
    claims = copy.deepcopy(_load("claims.json"))
    claim = next(
        row for row in claims["records"] if row["claim_id"] == "claim-fipy-structure"
    )
    claim["values"]["shadow_ad_compiled_flops_exponent"] *= 2
    with pytest.raises(AssertionError, match="values.shadow_ad_compiled_flops_exponent"):
        validate({"claims": claims})


def test_figure_contract_uses_unique_case_keys_without_ranking() -> None:
    figures = _load("figures-specs/figure-specs.json")
    pass_cards = next(
        row for row in figures["records"] if row["figure_id"] == "fig-case-pass-cards"
    )
    assert pass_cards["key_fields"] == ["case_id"]
    assert pass_cards["sort"] == "none"
    assert pass_cards["kind"] == "case_pass_card_facets"
    assert "gate_fraction" not in json.dumps(figures)
    with (BUNDLE / "tables" / "utility-overview.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = list(csv.DictReader(handle))
    assert len({row["case_id"] for row in rows}) == len(rows) == 7
