from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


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
