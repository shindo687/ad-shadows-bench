#!/usr/bin/env python3
"""Validate QuSpin v1 Candidate-unseen public-unit Stage A assets."""

from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "benchmark" / "quspin-v1-release-public-unit"
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ad_shadows_bench.quspin_v1_release_reference import (  # noqa: E402
    SCIENCE_CASE_IDS,
    calibration_metrics,
    canonical_sha256,
    reference_case_digests,
    reference_snapshot,
)


EXPECTED_ALL = (
    "DiagonalEnsemble",
    "quspin_components",
    "check_spectral_gap",
    "grad",
    "value_and_grad",
    "jvp",
    "vjp",
    "assemble",
    "coherent_state",
    "eigensystem",
    "ed_state_vs_time",
    "piecewise_propagate",
    "unitary_product",
    "floquet_operator",
    "expectation",
    "variance",
    "fidelity",
    "pure_state_reduced_density",
    "pure_state_entropy",
    "diagonal_ensemble",
    "lindblad_liouvillian",
    "evolve_lindblad",
    "rk4",
    "gpe_rhs",
)

NEGATIVE_CONTROL_IDS = (
    "missing-public-export",
    "unexpected-public-export",
    "wrong-release-version",
    "wrong-wheel-digest",
    "mutated-reference-snapshot",
    "forbidden-candidate-import",
    "invalid-stage-a-execution-state",
)


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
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


def load_adapter() -> Any:
    path = ROOT / "adapters" / "quspin_v1_release_public_unit.py"
    spec = importlib.util.spec_from_file_location("quspin_v1_release_public_unit", path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"cannot load adapter spec: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_adapter_import_boundary(source: str | None = None) -> None:
    if source is None:
        source = (ROOT / "adapters" / "quspin_v1_release_public_unit.py").read_text(
            encoding="utf-8"
        )
    tree = ast.parse(source)
    forbidden_imports: list[str] = []
    top_level_assignment = False
    top_level_spec_lookup = False
    forbidden_literal = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "jax" or alias.name == "quspin" or alias.name.startswith("quspin_ad"):
                    forbidden_imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module == "jax" or module == "quspin" or module.startswith("quspin_ad"):
                forbidden_imports.append(module)
        elif isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "TOP_LEVEL_MODULE" for target in node.targets):
                if isinstance(node.value, ast.Constant) and node.value.value == "quspin_ad":
                    top_level_assignment = True
        elif isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Attribute)
                and isinstance(node.func.value.value, ast.Name)
                and node.func.value.value.id == "machinery"
                and node.func.value.attr == "PathFinder"
                and node.func.attr == "find_spec"
                and len(node.args) >= 1
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "TOP_LEVEL_MODULE"
            ):
                top_level_spec_lookup = True
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value.startswith("quspin_ad."):
                forbidden_literal = True
    if (
        forbidden_imports
        or forbidden_literal
        or not top_level_assignment
        or not top_level_spec_lookup
    ):
        raise AssertionError(
            "adapter Candidate import boundary failed: "
            f"forbidden_imports={forbidden_imports}, forbidden_literal={forbidden_literal}, "
            f"top_level_assignment={top_level_assignment}, top_level_spec_lookup={top_level_spec_lookup}"
        )


def _fake_candidate(
    expected_all: tuple[str, ...] = EXPECTED_ALL,
    version: str = "0.1.0",
) -> SimpleNamespace:
    namespace: dict[str, Any] = {
        "__all__": list(expected_all),
        "__version__": version,
    }
    for name in expected_all:
        namespace[name] = type(name, (), {}) if name == "DiagonalEnsemble" else (lambda *args, **kwargs: (args, kwargs))
    return SimpleNamespace(**namespace)


def _must_raise(error_type: type[BaseException], function: Any, *args: Any, **kwargs: Any) -> None:
    try:
        function(*args, **kwargs)
    except error_type:
        return
    except Exception as error:
        raise AssertionError(
            f"expected {error_type.__name__}, observed {type(error).__name__}: {error}"
        ) from error
    raise AssertionError(f"expected {error_type.__name__}, but no error was raised")


def validate_surface_contract(contract: dict[str, Any]) -> None:
    surface = contract["surface"]
    if tuple(surface["expected_all"]) != EXPECTED_ALL:
        raise AssertionError("the 24-name release denominator changed or was reordered")
    if surface["all_export_denominator"] != len(EXPECTED_ALL):
        raise AssertionError("__all__ denominator is not 24")
    if surface["total_denominator"] != len(EXPECTED_ALL) + 1:
        raise AssertionError("total denominator is not 25")
    entries = contract["entries"]
    names = [entry["name"] for entry in entries]
    if len(names) != len(set(names)):
        raise AssertionError("surface inventory has duplicate entry names")
    if set(names) != set(EXPECTED_ALL) | {"__version__"}:
        raise AssertionError("surface inventory does not match 24 __all__ plus __version__")
    all_entries = [entry for entry in entries if entry["denominator_source"] == "__all__"]
    metadata_entries = [
        entry for entry in entries if entry["denominator_source"] == "module_metadata"
    ]
    if len(all_entries) != 24 or len(metadata_entries) != 1:
        raise AssertionError("surface inventory denominator partition is not 24 + 1")


def validate_cases(cases: dict[str, Any], contract: dict[str, Any]) -> None:
    records = cases["cases"]
    case_ids = [record["case_id"] for record in records]
    if len(case_ids) != len(set(case_ids)):
        raise AssertionError("duplicate case_id")
    expected_counts = {"surface": 2, "science": 12, "error": 6}
    observed_counts = {
        kind: sum(record["case_kind"] == kind for record in records)
        for kind in expected_counts
    }
    if observed_counts != expected_counts:
        raise AssertionError(f"case partition changed: {observed_counts}")
    science_ids = tuple(
        record["case_id"] for record in records if record["case_kind"] == "science"
    )
    if science_ids != SCIENCE_CASE_IDS:
        raise AssertionError("science case order/identity changed without recalibration")
    covered = {entry for record in records for entry in record["entries"]}
    expected = set(contract["surface"]["expected_all"]) | {"__version__"}
    if covered != expected:
        raise AssertionError(
            f"case coverage mismatch: missing={sorted(expected-covered)}, extra={sorted(covered-expected)}"
        )
    for record in records:
        if record["case_kind"] == "error":
            if not all(check["relation"] == "raises_type" for check in record["checks"]):
                raise AssertionError(f"error case lacks raises_type check: {record['case_id']}")


def validate_calibration(calibration: dict[str, Any]) -> None:
    program_path = ROOT / calibration["reference_program"]["path"]
    if sha256_file(program_path) != calibration["reference_program"]["sha256"]:
        raise AssertionError("reference program SHA-256 mismatch")
    snapshot = reference_snapshot()
    if canonical_sha256(snapshot) != calibration["reference_snapshot_sha256"]:
        raise AssertionError("reference snapshot SHA-256 mismatch")
    if reference_case_digests() != calibration["case_sha256"]:
        raise AssertionError("per-case reference SHA-256 mismatch")
    metrics = calibration_metrics()
    receipt_metrics = {row["case_id"]: row for row in calibration["metrics"]}
    if set(receipt_metrics) != set(SCIENCE_CASE_IDS):
        raise AssertionError("calibration metric denominator changed")
    for case_id, values in metrics.items():
        observed = max(values.values(), default=0.0)
        receipt = receipt_metrics[case_id]
        if observed != receipt["observed_max"]:
            raise AssertionError(
                f"calibration metric drift for {case_id}: {observed} != {receipt['observed_max']}"
            )
        if observed > receipt["ceiling"]:
            raise AssertionError(f"reference calibration exceeds ceiling for {case_id}")


def validate_negative_control_denominator(calibration: dict[str, Any]) -> None:
    controls = calibration["negative_controls"]
    control_ids = tuple(control["control_id"] for control in controls)
    if control_ids != NEGATIVE_CONTROL_IDS:
        raise AssertionError(
            f"negative-control denominator mismatch: {control_ids!r}"
        )
    if len(control_ids) != len(set(control_ids)):
        raise AssertionError("negative-control denominator contains duplicate identities")
    if not all(control["detected"] is True for control in controls):
        raise AssertionError("every authoritative negative control must be detected")


def validate_call_accounting_receipt(
    receipt: dict[str, Any], expected_entries: tuple[str, ...] = EXPECTED_ALL
) -> None:
    rows = receipt["entry_invocations"]
    entries = tuple(row["entry"] for row in rows)
    if entries != tuple(sorted(expected_entries)):
        raise AssertionError("call-accounting entry denominator/order mismatch")
    if len(entries) != len(set(entries)):
        raise AssertionError("call-accounting contains duplicate entry identities")
    calls = receipt["calls"]
    if receipt["total_invocations"] != len(calls):
        raise AssertionError("total_invocations does not equal retained call count")
    if receipt["total_invocations"] != sum(row["count"] for row in rows):
        raise AssertionError("total_invocations does not equal per-entry count sum")
    seen_per_entry = {entry: 0 for entry in expected_entries}
    for ordinal, call in enumerate(calls, start=1):
        expected_call_id = f"call-{ordinal:06d}"
        if call["ordinal"] != ordinal or call["call_id"] != expected_call_id:
            raise AssertionError("call-accounting ordinal/call_id sequence mismatch")
        entry = call["entry"]
        if entry not in seen_per_entry:
            raise AssertionError(f"call-accounting entry outside denominator: {entry}")
        seen_per_entry[entry] += 1
        if call["entry_invocation"] != seen_per_entry[entry]:
            raise AssertionError("per-entry invocation sequence mismatch")
        if call["outcome"] not in {"returned", "raised"}:
            raise AssertionError("call-accounting outcome is not transport-only")
    if {row["entry"]: row["count"] for row in rows} != seen_per_entry:
        raise AssertionError("retained calls do not reproduce per-entry counts")


def _minimal_candidate_observation() -> dict[str, Any]:
    sha256 = "0" * 64
    entry_counts = [
        {"entry": entry, "count": int(entry == "assemble")}
        for entry in sorted(EXPECTED_ALL)
    ]
    return {
        "schema_version": "quspin-v1-release-candidate-observation-v1",
        "execution_state": "requires_separate_post_stage_a_authorization",
        "wheel_sha256": "41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af",
        "installation_binding": {
            "binding_state": "wheel_bytes_installed_distribution_module_origin_bound",
            "wheel": {
                "path": "/controlled/quspin_ad-0.1.0-py3-none-any.whl",
                "sha256": "41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af",
            },
            "site_packages_root": "/controlled/site-packages",
            "distribution": {
                "name": "quspin-ad",
                "normalized_name": "quspin-ad",
                "version": "0.1.0",
                "metadata_path": "quspin_ad-0.1.0.dist-info/METADATA",
                "metadata_sha256": sha256,
            },
            "payload": {
                "wheel_member_count": 4,
                "verified_member_count": 4,
                "manifest_sha256": sha256,
            },
            "module": {
                "name": "quspin_ad",
                "origin": "/controlled/site-packages/quspin_ad/__init__.py",
                "origin_relative_path": "quspin_ad/__init__.py",
                "origin_sha256": sha256,
            },
        },
        "surface_observation": {
            "observed_all": list(EXPECTED_ALL),
            "observed_version": "0.1.0",
        },
        "case_observations": [
            {
                "case_id": "assemble-linear-combination",
                "call_id": "call-000001",
                "status": "returned",
                "value": {"kind": "array", "shape": [1]},
            }
        ],
        "call_accounting": {
            "schema_version": "quspin-v1-call-accounting-v1",
            "total_invocations": 1,
            "entry_invocations": entry_counts,
            "calls": [
                {
                    "call_id": "call-000001",
                    "ordinal": 1,
                    "entry": "assemble",
                    "entry_invocation": 1,
                    "outcome": "returned",
                }
            ],
        },
        "verdict_state": "raw_observation_only",
        "timing_records": [],
    }


def exercise_observation_schema_status_controls() -> None:
    schema_path = BUNDLE / "candidate-observation-v1.schema.json"
    valid = _minimal_candidate_observation()
    validate_schema(valid, schema_path)
    validate_call_accounting_receipt(valid["call_accounting"])

    mutations: list[dict[str, Any]] = []
    returned_without_value = copy.deepcopy(valid)
    returned_without_value["case_observations"][0].pop("value")
    mutations.append(returned_without_value)

    raised_without_error_type = copy.deepcopy(valid)
    raised_without_error_type["case_observations"][0] = {
        "case_id": "spectral-gap-reject-degenerate",
        "call_id": "call-000001",
        "status": "raised",
    }
    mutations.append(raised_without_error_type)

    returned_with_error = copy.deepcopy(valid)
    returned_with_error["case_observations"][0]["error_type"] = "ValueError"
    mutations.append(returned_with_error)

    raised_with_value = copy.deepcopy(valid)
    raised_with_value["case_observations"][0] = {
        "case_id": "spectral-gap-reject-degenerate",
        "call_id": "call-000001",
        "status": "raised",
        "error_type": "ValueError",
        "value": 0.0,
    }
    mutations.append(raised_with_value)

    for mutation in mutations:
        _must_raise(AssertionError, validate_schema, mutation, schema_path)


def exercise_negative_controls(
    contract: dict[str, Any],
    cases: dict[str, Any],
    calibration: dict[str, Any],
    adapter: Any,
) -> None:
    expected = tuple(contract["surface"]["expected_all"])
    adapter.validate_public_surface(_fake_candidate(), expected)

    _must_raise(
        ValueError,
        adapter.validate_public_surface,
        _fake_candidate(expected[:-1]),
        expected,
    )
    _must_raise(
        ValueError,
        adapter.validate_public_surface,
        _fake_candidate(expected + ("unexpected_export",)),
        expected,
    )
    _must_raise(
        ValueError,
        adapter.validate_public_surface,
        _fake_candidate(version="9.9.9"),
        expected,
    )
    with tempfile.TemporaryDirectory(prefix="quspin-v1-stage-a-") as directory:
        wrong_wheel = Path(directory) / "not-the-candidate.whl"
        wrong_wheel.write_bytes(b"candidate-unseen-negative-control")
        _must_raise(ValueError, adapter.verify_exact_wheel, wrong_wheel)

    snapshot = reference_snapshot()
    mutated = copy.deepcopy(snapshot)
    mutated["observable-identities"]["expectation"] = 1.0
    if canonical_sha256(mutated) == canonical_sha256(snapshot):
        raise AssertionError("mutated reference snapshot was not detected")

    _must_raise(
        AssertionError,
        validate_adapter_import_boundary,
        "from quspin_ad.core import assemble\n",
    )

    invalid_cases = copy.deepcopy(cases)
    invalid_cases["execution_authorized"] = True
    _must_raise(
        AssertionError,
        validate_schema,
        invalid_cases,
        BUNDLE / "case-bundle-v1.schema.json",
    )

    missing_control = copy.deepcopy(calibration)
    missing_control["negative_controls"].pop()
    _must_raise(
        AssertionError,
        validate_negative_control_denominator,
        missing_control,
    )
    duplicate_control = copy.deepcopy(calibration)
    duplicate_control["negative_controls"][-1] = copy.deepcopy(
        duplicate_control["negative_controls"][0]
    )
    _must_raise(
        AssertionError,
        validate_negative_control_denominator,
        duplicate_control,
    )
    unexpected_control = copy.deepcopy(calibration)
    unexpected_control["negative_controls"][-1]["control_id"] = "unbound-control"
    _must_raise(
        AssertionError,
        validate_negative_control_denominator,
        unexpected_control,
    )

    array = adapter.decode_fixture(
        {
            "kind": "array",
            "dtype": "complex128",
            "shape": [2, 2],
            "real": [1.0, 0.0, 0.0, -1.0],
            "imag": [0.0, 0.5, -0.5, 0.0],
            "device": "default",
            "batch_axes": [0],
        }
    )
    if array.shape != (2, 2) or str(array.dtype) != "complex128":
        raise AssertionError("adapter array transport changed shape or dtype")
    encoded = adapter.encode_observation((array, {"ok": True}))
    if encoded["kind"] != "sequence" or encoded["items"][0]["shape"] != [2, 2]:
        raise AssertionError("adapter return transport failed")


def validate() -> dict[str, int]:
    contract = load_json(BUNDLE / "public-surface-v1.json")
    cases = load_json(BUNDLE / "case-bundle-v1.json")
    calibration = load_json(BUNDLE / "calibration-v1.json")

    validate_schema(contract, BUNDLE / "public-surface-v1.schema.json")
    validate_schema(cases, BUNDLE / "case-bundle-v1.schema.json")
    validate_schema(calibration, BUNDLE / "calibration-v1.schema.json")
    candidate_schema = load_json(BUNDLE / "candidate-observation-v1.schema.json")
    Draft202012Validator.check_schema(candidate_schema)

    validate_surface_contract(contract)
    validate_cases(cases, contract)
    validate_calibration(calibration)
    validate_negative_control_denominator(calibration)
    validate_adapter_import_boundary()
    adapter = load_adapter()
    exercise_negative_controls(contract, cases, calibration, adapter)
    exercise_observation_schema_status_controls()

    observation_instances = [
        path
        for path in BUNDLE.glob("candidate-observation-*.json")
        if not path.name.endswith(".schema.json")
    ]
    if observation_instances:
        raise AssertionError("Stage A must not contain a Candidate observation instance")

    return {
        "schemas": 4,
        "surface_items": 25,
        "all_exports": 24,
        "cases": 20,
        "science_cases": 12,
        "error_cases": 6,
        "negative_controls": 7,
        "candidate_executions": 0,
    }


if __name__ == "__main__":
    print(json.dumps(validate(), indent=2, sort_keys=True))
