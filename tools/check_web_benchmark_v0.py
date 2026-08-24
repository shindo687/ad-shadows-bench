#!/usr/bin/env python3
"""Validate the webpage-facing v0 projection against frozen public snapshots."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "web-benchmark" / "v0"

CLAIM_CLASSES = {"measured", "projected", "structural", "workflow"}
SURFACES = {"engineering", "examiner", "utility"}
SURFACE_STATES = {"verified", "review_pending", "provisional", "not_claimed"}
PUBLIC_PACKAGES = {"boltztrap2", "fipy", "pymatgen", "quspin"}
VINA_PACKAGE = "autodock-vina"


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise AssertionError(f"{path} must contain a JSON object")
    return payload


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_pointer(payload: Any, pointer: str) -> Any:
    if not pointer.startswith("/"):
        raise AssertionError(f"invalid JSON Pointer: {pointer!r}")
    current = payload
    for raw_token in pointer[1:].split("/"):
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            current = current[int(token)]
        else:
            current = current[token]
    return current


def unique_index(records: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for record in records:
        value = record[key]
        if value in index:
            raise AssertionError(f"duplicate {key}: {value}")
        index[value] = record
    return index


def assert_numeric_equal(actual: Any, expected: Any, context: str) -> None:
    if isinstance(actual, bool) or isinstance(expected, bool):
        if actual is not expected:
            raise AssertionError(f"{context}: {actual!r} != {expected!r}")
        return
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if not math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=0.0):
            raise AssertionError(f"{context}: {actual!r} != {expected!r}")
        return
    if actual != expected:
        raise AssertionError(f"{context}: {actual!r} != {expected!r}")


def validate() -> dict[str, int]:
    manifest = load_json(BUNDLE / "manifest.json")
    schema = load_json(BUNDLE / "web-demo-v0.schema.json")
    packages_doc = load_json(BUNDLE / "packages.json")
    runs_doc = load_json(BUNDLE / "runs.json")
    claims_doc = load_json(BUNDLE / "claims.json")
    nonclaims_doc = load_json(BUNDLE / "nonclaims.json")
    figures_doc = load_json(BUNDLE / "figures-specs" / "figure-specs.json")
    provenance_doc = load_json(BUNDLE / "provenance.json")

    source_commit = manifest["source_data_commit"]
    assert len(source_commit) == 40
    assert packages_doc["source_data_commit"] == source_commit
    assert runs_doc["source_data_commit"] == source_commit
    assert claims_doc["source_data_commit"] == source_commit
    assert provenance_doc["source_data_commit"] == source_commit
    assert schema["schema_version"] == "web-benchmark-schema-v0"
    assert set(schema["$defs"]["claim_class"]["enum"]) == CLAIM_CLASSES
    assert set(manifest["taxonomies"]["surfaces"]) == SURFACES
    assert set(manifest["taxonomies"]["claim_classes"]) == CLAIM_CLASSES

    resource_docs = {
        "packages": packages_doc["records"],
        "runs": runs_doc["records"],
        "claims": claims_doc["records"],
        "nonclaims": nonclaims_doc["records"],
        "figure_specs": figures_doc["records"],
        "provenance": provenance_doc["sources"],
    }
    for resource in manifest["resources"]:
        path = BUNDLE / resource["path"]
        if not path.is_file():
            raise AssertionError(f"missing manifest resource: {path}")
        if "record_count" in resource:
            records = resource_docs.get(resource["resource_id"])
            if records is None:
                if resource["resource_id"] in {
                    "utility_overview_csv",
                    "quspin_p_scaling_csv",
                }:
                    with path.open(newline="", encoding="utf-8") as handle:
                        records = list(csv.DictReader(handle))
                else:
                    raise AssertionError(f"no count handler for {resource['resource_id']}")
            assert len(records) == resource["record_count"]

    packages = unique_index(packages_doc["records"], "package_id")
    runs = unique_index(runs_doc["records"], "run_id")
    claims = unique_index(claims_doc["records"], "claim_id")
    nonclaims = unique_index(nonclaims_doc["records"], "nonclaim_id")
    sources = unique_index(provenance_doc["sources"], "source_id")

    assert set(packages) == PUBLIC_PACKAGES | {VINA_PACKAGE}
    assert len(runs) == 7
    assert {run["package_id"] for run in runs.values()} == PUBLIC_PACKAGES
    assert not any(run["package_id"] == VINA_PACKAGE for run in runs.values())
    assert not any(claim["package_id"] == VINA_PACKAGE for claim in claims.values())

    for package_id, package in packages.items():
        if set(package["surface_states"]) != SURFACES:
            raise AssertionError(f"{package_id} must carry all three independent surfaces")
        for surface in SURFACES:
            state = package["surface_states"][surface]["state"]
            if state not in SURFACE_STATES:
                raise AssertionError(f"{package_id}.{surface} has invalid state {state}")
        for nonclaim_id in package["nonclaim_ids"]:
            assert nonclaim_id in nonclaims

    vina = packages[VINA_PACKAGE]
    assert vina["card_status"] == "review_pending"
    assert vina["headline_eligible"] is False
    assert vina["case_ids"] == []
    assert vina["surface_states"]["engineering"]["state"] == "review_pending"
    assert vina["surface_states"]["examiner"]["state"] == "not_claimed"
    assert vina["surface_states"]["utility"]["state"] == "provisional"
    assert vina["surface_states"]["utility"]["evidence_ids"] == []

    eligible = set(manifest["public_headline_policy"]["eligible_package_ids"])
    excluded = set(manifest["public_headline_policy"]["excluded_package_ids"])
    assert eligible == PUBLIC_PACKAGES
    assert excluded == {VINA_PACKAGE}
    for package_id in PUBLIC_PACKAGES:
        package = packages[package_id]
        assert package["headline_eligible"] is True
        assert package["surface_states"]["utility"]["state"] == "verified"
        assert package["surface_states"]["engineering"]["state"] == "not_claimed"
        assert package["surface_states"]["examiner"]["state"] == "not_claimed"

    source_payloads: dict[str, dict[str, Any]] = {}
    for source_id, source in sources.items():
        path = ROOT / source["path"]
        assert path.is_file(), source["path"]
        assert sha256(path) == source["sha256"], source["path"]
        if path.suffix == ".json":
            source_payloads[source_id] = load_json(path)
        if "spec_path" in source:
            spec_path = ROOT / source["spec_path"]
            assert spec_path.is_file()
            assert sha256(spec_path) == source["spec_sha256"]
            assert source_payloads[source_id]["problem_id"] == source["problem_id"]
        elif "problem_id" in source:
            assert source_payloads[source_id]["problem_id"] == source["problem_id"]

    benchmark_manifest = source_payloads["benchmark-problems-manifest"]
    benchmark_cases = {
        problem["problem_id"]: problem for problem in benchmark_manifest["problems"]
    }

    case_ids: set[str] = set()
    for run_id, run in runs.items():
        assert run["status"] == "verified"
        assert run["all_gates_pass"] is True
        assert run["case_id"] not in case_ids
        case_ids.add(run["case_id"])
        package = packages[run["package_id"]]
        assert run["case_id"] in package["case_ids"]
        assert run_id in package["surface_states"]["utility"]["evidence_ids"]
        source_payload = source_payloads[run["source_id"]]
        assert source_payload["problem_id"] == run["case_id"]
        assert source_payload["candidate"]["name"] == run["candidate"]["name"]
        assert source_payload["candidate"]["version"] == run["candidate"]["version"]
        assert source_payload["candidate"]["capability"] == run["candidate"]["capability"]
        if "all_gates_pass" in source_payload:
            source_all_gates = source_payload["all_gates_pass"]
        elif "all_gates_pass" in source_payload.get("gates", {}):
            source_all_gates = source_payload["gates"]["all_gates_pass"]
        else:
            source_all_gates = source_payload["verdict"]["all_gates_pass"]
        assert source_all_gates is run["all_gates_pass"]
        fingerprint = source_payload.get("fingerprint", source_payload.get("machine"))
        assert (
            fingerprint["env_digest"]["sha256"]
            == run["measured_domain"]["environment_digest_sha256"]
        )
        benchmark_case = benchmark_cases[run["case_id"]]
        assert benchmark_case["graded"] is True
        assert benchmark_case["all_gates_pass"] is True
        if "supporting_source_ids" in run:
            assert run["case_id"] == "ADBC-QUSPIN-02"
            assert run["supporting_source_ids"] == [
                "snapshot-adbc-quspin-02-historical"
            ]
            historical = sources[run["supporting_source_ids"][0]]
            assert benchmark_case["snapshot"] == historical["path"]
            assert benchmark_case["snapshot_sha256"] == historical["sha256"]
            assert sources[run["source_id"]]["path"].endswith(
                "adbc-quspin-02-registry-resolved.json"
            )
            assert source_payload["candidate"]["candidates_registered_for_capability"] == [
                "quspin-ad"
            ]
        else:
            assert benchmark_case["snapshot"] == sources[run["source_id"]]["path"]
            assert benchmark_case["snapshot_sha256"] == sources[run["source_id"]]["sha256"]
        assert benchmark_case["candidate_version"] == run["candidate"]["version"]
        primary = run["primary_metric"]
        assert_numeric_equal(
            json_pointer(source_payload, primary["source_pointer"]),
            primary["value"],
            f"{run_id} primary metric",
        )
        for timing in run["descriptive_timings"]:
            assert timing["repetitions"] >= 5
            assert_numeric_equal(
                json_pointer(source_payload, timing["source_pointer"]),
                timing["median_seconds"],
                f"{run_id} {timing['arm']} timing",
            )
        assert run["timing_policy"]["scored"] is False
        for nonclaim_id in run["nonclaim_ids"]:
            assert nonclaim_id in nonclaims

    claim_classes = {claim["class"] for claim in claims.values()}
    assert claim_classes == {"measured", "structural", "workflow"}
    assert claims_doc["projection_policy"]["published_projected_claim_count"] == 0
    assert not any(claim["class"] == "projected" for claim in claims.values())
    for claim_id, claim in claims.items():
        assert claim["class"] in CLAIM_CLASSES
        assert claim["status"] == "verified"
        assert claim["package_id"] in PUBLIC_PACKAGES
        assert claim["run_id"] in runs
        assert runs[claim["run_id"]]["package_id"] == claim["package_id"]
        source_payload = source_payloads[claim["source"]["source_id"]]
        source_value = json_pointer(source_payload, claim["source"]["json_pointer"])
        if "value" in claim:
            assert_numeric_equal(source_value, claim["value"], f"{claim_id} value")
        for nonclaim_id in claim["nonclaim_ids"]:
            assert nonclaim_id in nonclaims

    fipy_structural = claims["claim-fipy-structure"]["values"]
    fipy_source = source_payloads["snapshot-adbc-fipy-01"]
    assert_numeric_equal(
        fipy_source["scaling_exponents"]["scorable_structural"]
        ["arm_a_compiled_flops"]["exponent"],
        fipy_structural["shadow_ad_compiled_flops_exponent"],
        "FiPy structural AD exponent",
    )
    assert_numeric_equal(
        fipy_source["scaling_exponents"]["scorable_structural"]
        ["arm_b_host_solve_count"]["exponent"],
        fipy_structural["tuned_fd_host_solve_exponent"],
        "FiPy structural FD exponent",
    )

    blt2_iterations = claims["claim-blt2-02-iterations"]["values"]
    blt2_source = source_payloads["snapshot-adbc-blt2-02"]
    blt2_cost = blt2_source["descriptive"]["D2_cost_of_locating_the_optimum"]
    assert blt2_iterations == {
        "shadow_ad_iterations": blt2_cost["arm_a_iterations"],
        "tuned_fd_iterations": blt2_cost["arm_b_iterations"],
        "tuned_fd_converged": blt2_cost["arm_b_converged"],
    }
    quspin_scaling = claims["claim-quspin-02-scaling"]["values"]
    quspin_gate = source_payloads["snapshot-adbc-quspin-02"]["gates"]
    assert quspin_scaling["shadow_ad_normalised_exponents"] == quspin_gate[
        "G3_scaling_exponent"
    ]["ad_exponents"]
    assert quspin_scaling["tuned_fd_normalised_exponents"] == quspin_gate[
        "G3_scaling_exponent"
    ]["fd_exponents"]

    csv_path = BUNDLE / "tables" / "utility-overview.csv"
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 7
    assert {row["package_id"] for row in rows} == PUBLIC_PACKAGES
    for row in rows:
        package_id = row["package_id"]
        run = next(record for record in runs.values() if record["case_id"] == row["case_id"])
        assert run["package_id"] == package_id
        metric = run["primary_metric"]
        measured = float(row["measured_value"])
        allowed = float(row["allowed_value"])
        assert_numeric_equal(measured, metric["value"], f"CSV {package_id} measured")
        assert_numeric_equal(allowed, metric["allowed"], f"CSV {package_id} allowed")
        assert math.isclose(float(row["gate_fraction"]), measured / allowed, rel_tol=1e-15)
        assert row["headline_eligible"] == "true"
        assert row["utility_state"] == "verified"
        timings = {timing["arm"]: timing["median_seconds"] for timing in run["descriptive_timings"]}
        if timings:
            assert_numeric_equal(
                float(row["shadow_ad_median_seconds"]),
                timings["A_shadow_ad"],
                f"CSV {row['case_id']} shadow AD timing",
            )
            assert_numeric_equal(
                float(row["tuned_fd_median_seconds"]),
                timings["B_tuned_fd"],
                f"CSV {row['case_id']} FD timing",
            )
        else:
            assert row["shadow_ad_median_seconds"] == ""
            assert row["tuned_fd_median_seconds"] == ""
        analytic = row["analytic_median_seconds"]
        analytic_arms = [arm for arm in timings if arm.startswith("C_")]
        if analytic_arms:
            assert_numeric_equal(
                float(analytic),
                timings[analytic_arms[0]],
                f"CSV {package_id} analytic timing",
            )
        else:
            assert analytic == ""

    scaling_path = BUNDLE / "tables" / "quspin-p-scaling.csv"
    with scaling_path.open(newline="", encoding="utf-8") as handle:
        scaling_rows = list(csv.DictReader(handle))
    assert len(scaling_rows) == 14
    source_scaling = source_payloads["snapshot-adbc-quspin-02"]["scaling"]
    expected_scaling = {
        (str(block["L"]), str(row["P"])): row
        for block in source_scaling
        for row in block["rows"]
    }
    for row in scaling_rows:
        assert row["case_id"] == "ADBC-QUSPIN-02"
        source_row = expected_scaling[(row["L"], row["P"])]
        assert int(row["ns"]) == 2 ** int(row["L"])
        numeric_bindings = {
            "t_one_value_seconds": source_row["t_one_value_seconds"],
            "shadow_ad_gradient_seconds": source_row["t_gradient_seconds"]["A_shadow_ad"],
            "tuned_fd_gradient_seconds": source_row["t_gradient_seconds"]["B_tuned_fd"],
            "exact_grape_gradient_seconds": source_row["t_gradient_seconds"]["C_exact_grape"],
            "shadow_ad_normalised_cost": source_row["normalised_cost"]["A_shadow_ad"],
            "tuned_fd_normalised_cost": source_row["normalised_cost"]["B_tuned_fd"],
            "exact_grape_normalised_cost": source_row["normalised_cost"]["C_exact_grape"],
        }
        for column, expected in numeric_bindings.items():
            assert_numeric_equal(float(row[column]), expected, f"scaling {row['L']}/{row['P']} {column}")
        assert int(row["fd_components_timed"]) == source_row["fd_components_timed"]
        assert int(row["fd_components_total"]) == source_row["fd_components_total"]
        expected_kind = (
            "measured_full_gradient"
            if source_row["fd_components_timed"] == source_row["fd_components_total"]
            else "structural_scaled_from_16_components"
        )
        assert row["fd_timing_kind"] == expected_kind

    counts = manifest["counts"]
    assert counts == {
        "packages": 5,
        "public_verified_packages": 4,
        "review_pending_packages": 1,
        "verified_runs": 7,
        "verified_claims": 21,
        "published_projected_claims": 0,
    }
    assert len(figures_doc["records"]) == 4
    return {
        "packages": len(packages),
        "runs": len(runs),
        "claims": len(claims),
        "nonclaims": len(nonclaims),
        "sources": len(sources),
    }


def main() -> int:
    counts = validate()
    print(
        "web-benchmark-v0: PASS "
        + " ".join(f"{key}={value}" for key, value in counts.items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
