#!/usr/bin/env python3
"""Validate the webpage-facing v0 projection against frozen public snapshots."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "web-benchmark" / "v0"

CLAIM_CLASSES = {"measured", "projected", "structural", "workflow"}
SURFACES = {"engineering", "examiner", "utility"}
SURFACE_STATES = {"verified", "review_pending", "provisional", "not_claimed"}
PUBLIC_PACKAGES = {"boltztrap2", "fipy", "pymatgen", "quspin"}
VINA_PACKAGE = "autodock-vina"
TRUSTED_UNIT_NORMALIZATIONS = {
    "fipy-scale-quotient-shape-dimensionless-v0": {
        "source_id": "snapshot-adbc-fipy-01",
        "json_pointer": "/D4_recovery_fd_driven/recovered_shape",
        "source_value_sha256": "7f1b5d54674e244542905e985289f23782497af0285ae1223b4ead20b2269705",
        "public_unit": "dimensionless",
    },
    "quspin-energy-over-field-j-v0": {
        "source_id": "snapshot-adbc-quspin-01",
        "json_pointer": "/host/units/dE0~1dh",
        "source_value_sha256": "b7a8486703fa5a2a452676f549592d7338f996a3d51ea2fde66f237b74d37967",
        "public_unit": "J",
    },
    "blt2-reduced-chemical-potential-eta-v0": {
        "source_id": "snapshot-adbc-blt2-02",
        "json_pointer": "/configuration/sub_configuration_O/eta_search_bracket",
        "source_value_sha256": "158b04943644f9cb71be2289c118008547d325dbe701e470cb83c2e0311afa8c",
        "public_unit": "eta",
    },
    "pmg-cell-angle-degree-v0": {
        "source_id": "snapshot-adbc-pmg-03",
        "json_pointer": "/host/units/cell",
        "source_value_sha256": "4fa4bd6d3e42ba537ba8b7325a108bba19519520d5a4650e0ef2dabf0c1f9e92",
        "public_unit": "degree",
    },
    "quspin-infidelity-gradient-dimensionless-v0": {
        "source_id": "snapshot-adbc-quspin-02",
        "json_pointer": "/host/objective",
        "source_value_sha256": "12b032fc9a1c5dd3d9ecf81cbcbc2b50a74d75cbb352c87e81ed73362d834ffd",
        "public_unit": "dimensionless",
    },
}
SCHEMA_DOCUMENT_KEYS = (
    "packages",
    "runs",
    "claims",
    "nonclaims",
    "figures",
    "provenance",
)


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


def canonical_value_sha256(value: Any) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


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


def _load_documents() -> dict[str, dict[str, Any]]:
    return {
        "manifest": load_json(BUNDLE / "manifest.json"),
        "packages": load_json(BUNDLE / "packages.json"),
        "runs": load_json(BUNDLE / "runs.json"),
        "claims": load_json(BUNDLE / "claims.json"),
        "nonclaims": load_json(BUNDLE / "nonclaims.json"),
        "figures": load_json(BUNDLE / "figures-specs" / "figure-specs.json"),
        "provenance": load_json(BUNDLE / "provenance.json"),
    }


def _validate_schema_documents(
    schema: dict[str, Any], documents: dict[str, dict[str, Any]]
) -> None:
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for key in SCHEMA_DOCUMENT_KEYS:
        errors = sorted(validator.iter_errors(documents[key]), key=lambda error: list(error.path))
        if errors:
            error = errors[0]
            location = "/" + "/".join(str(part) for part in error.path)
            raise AssertionError(f"schema validation failed for {key}{location}: {error.message}")


def _validate_field_binding(
    binding: dict[str, Any],
    expected: Any,
    source_payloads: dict[str, dict[str, Any]],
    required_source_id: str,
    context: str,
) -> None:
    if binding["source_id"] != required_source_id:
        raise AssertionError(
            f"{context}: binding source {binding['source_id']} != primary {required_source_id}"
        )
    actual = json_pointer(
        source_payloads[binding["source_id"]], binding["json_pointer"]
    )
    if binding["mode"] == "exact":
        assert_numeric_equal(actual, expected, context)
    elif binding["mode"] == "declared_unit":
        normalization_id = binding["normalization_id"]
        authority = TRUSTED_UNIT_NORMALIZATIONS.get(normalization_id)
        if authority is None:
            raise AssertionError(
                f"{context}: unknown trusted unit normalization {normalization_id}"
            )
        authority_identity = (authority["source_id"], authority["json_pointer"])
        binding_identity = (binding["source_id"], binding["json_pointer"])
        if binding_identity != authority_identity:
            raise AssertionError(
                f"{context}: normalization {normalization_id} is not authoritative for {binding_identity}"
            )
        actual_hash = canonical_value_sha256(actual)
        if actual_hash != authority["source_value_sha256"]:
            raise AssertionError(
                f"{context}: frozen source value does not match normalization authority"
            )
        if expected != authority["public_unit"]:
            raise AssertionError(
                f"{context}: public unit {expected} != trusted {authority['public_unit']}"
            )
        if binding["normalized_value"] != authority["public_unit"]:
            raise AssertionError(
                f"{context}: bundle normalized value does not match trusted authority"
            )
    else:
        raise AssertionError(f"{context}: unsupported binding mode {binding['mode']}")


def validate(
    overrides: dict[str, dict[str, Any]] | None = None,
) -> dict[str, int]:
    documents = _load_documents()
    if overrides:
        unknown = set(overrides) - set(documents)
        if unknown:
            raise AssertionError(f"unknown document overrides: {sorted(unknown)}")
        documents.update(overrides)

    manifest = documents["manifest"]
    schema = load_json(BUNDLE / "web-demo-v0.schema.json")
    _validate_schema_documents(schema, documents)
    packages_doc = documents["packages"]
    runs_doc = documents["runs"]
    claims_doc = documents["claims"]
    nonclaims_doc = documents["nonclaims"]
    figures_doc = documents["figures"]
    provenance_doc = documents["provenance"]

    source_commit = manifest["source_data_commit"]
    assert len(source_commit) == 40
    assert packages_doc["source_data_commit"] == source_commit
    assert runs_doc["source_data_commit"] == source_commit
    assert claims_doc["source_data_commit"] == source_commit
    assert provenance_doc["source_data_commit"] == source_commit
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
        bindings = primary["source_bindings"]
        assert primary["source_pointer"] == bindings["value"]["json_pointer"]
        for field in ("value", "allowed", "unit"):
            _validate_field_binding(
                bindings[field],
                primary[field],
                source_payloads,
                run["source_id"],
                f"{run_id} primary_metric.{field}",
            )
        for timing in run["descriptive_timings"]:
            timing_bindings = timing["source_bindings"]
            assert timing["source_pointer"] == timing_bindings["median_seconds"][
                "json_pointer"
            ]
            for field in ("median_seconds", "repetitions"):
                _validate_field_binding(
                    timing_bindings[field],
                    timing[field],
                    source_payloads,
                    run["source_id"],
                    f"{run_id} {timing['arm']}.{field}",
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
        claim_run = runs[claim["run_id"]]
        assert claim_run["package_id"] == claim["package_id"]
        if claim["status"] == "verified":
            assert claim["source"]["source_id"] == claim_run["source_id"]
            assert claim["source"]["source_id"] not in claim_run.get(
                "supporting_source_ids", []
            )
        source_payload = source_payloads[claim["source"]["source_id"]]
        source_value = json_pointer(source_payload, claim["source"]["json_pointer"])
        if "value" in claim:
            assert_numeric_equal(source_value, claim["value"], f"{claim_id} value")
        if "values" in claim:
            if set(claim["values"]) != set(claim["value_bindings"]):
                raise AssertionError(f"{claim_id}: composite values/bindings keys differ")
            for field, expected in claim["values"].items():
                _validate_field_binding(
                    claim["value_bindings"][field],
                    expected,
                    source_payloads,
                    claim_run["source_id"],
                    f"{claim_id}.values.{field}",
                )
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
    case_keys = [row["case_id"] for row in rows]
    assert len(case_keys) == len(set(case_keys)) == 7
    for row in rows:
        package_id = row["package_id"]
        run = next(record for record in runs.values() if record["case_id"] == row["case_id"])
        assert run["package_id"] == package_id
        metric = run["primary_metric"]
        measured = float(row["measured_value"])
        allowed = float(row["allowed_value"])
        assert_numeric_equal(measured, metric["value"], f"CSV {package_id} measured")
        assert_numeric_equal(allowed, metric["allowed"], f"CSV {package_id} allowed")
        assert row["pass"] == "true"
        assert "gate_fraction" not in row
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

    figures = unique_index(figures_doc["records"], "figure_id")
    pass_cards = figures["fig-case-pass-cards"]
    assert pass_cards["kind"] == "case_pass_card_facets"
    assert pass_cards["key_fields"] == ["case_id"]
    assert pass_cards["sort"] == "none"
    assert "七个" in pass_cards["title_zh"]
    assert "pass" in pass_cards["fields"]
    serialized_figures = json.dumps(figures_doc, ensure_ascii=False)
    assert "horizontal_bar" not in serialized_figures
    assert "gate_fraction" not in serialized_figures

    figure_data: dict[str, list[dict[str, Any]]] = {
        "tables/utility-overview.csv": rows,
        "tables/quspin-p-scaling.csv": scaling_rows,
        "packages.json": packages_doc["records"],
    }
    for figure_id, figure in figures.items():
        data = figure_data[figure["data_resource"]]
        key_fields = figure["key_fields"]
        keys = [tuple(record[field] for field in key_fields) for record in data]
        if len(keys) != len(set(keys)):
            raise AssertionError(f"{figure_id}: figure keys are not unique")
        prohibited = " ".join(figure["prohibited_copy"]).lower()
        assert "ranking" in prohibited or "cross-package" in prohibited or figure_id == "fig-surface-status-cards"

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
