from __future__ import annotations

from copy import deepcopy
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "benchmark" / "quspin-ad-public-surface-v1.json"
SCHEMA_PATH = ROOT / "benchmark" / "quspin-ad-public-surface-v1.schema.json"
TOOL_PATH = ROOT / "tools" / "check_quspin_ad_v012_unit.py"
ADAPTER_PATH = ROOT / "adapters" / "candidates" / "quspin_ad_v012.py"
CORE_PATH = ROOT / "adapters" / "quspin_public_unit.py"
STRUCTURAL_PROTOCOL_SUFFIXES = (
    ".protocol.value",
    ".protocol.all-coordinates-five-steps",
    ".protocol.mixed-jvp-five-steps",
    ".protocol.vjp-all-coordinates-five-steps",
    ".protocol.gradient-all-coordinates-five-steps",
    ".protocol.jit-value",
    ".protocol.jit-jvp",
    ".protocol.jit-vjp",
    ".protocol.jit-gradient",
    ".protocol.active-coordinate-partition",
)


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


def _protocol_members(check_id: str, step_count: int) -> tuple[str, ...] | None:
    label, protocol = check_id.rsplit(".protocol.", 1)
    if protocol == "active-coordinate-partition":
        return None
    if protocol == "value":
        return (f"{label}.value", f"{label}.finite-value")
    step_templates = {
        "all-coordinates-five-steps": "all-coordinates.step-{index}",
        "mixed-jvp-five-steps": "mixed-jvp.step-{index}",
        "vjp-all-coordinates-five-steps": "vjp.step-{index}",
        "gradient-all-coordinates-five-steps": "gradient.step-{index}",
    }
    if protocol in step_templates:
        return tuple(
            f"{label}.{step_templates[protocol].format(index=index)}"
            for index in range(1, step_count + 1)
        )
    return {
        "jit-value": (f"{label}.jit-value",),
        "jit-jvp": (f"{label}.jit-derivative", f"{label}.jit-jvp"),
        "jit-vjp": (f"{label}.jit-vjp",),
        "jit-gradient": (f"{label}.jit-gradient",),
    }[protocol]


def _passing_results(contract: dict) -> list[dict]:
    results = []
    step_count = len(contract["numerical_policy"]["finite_difference_steps"])
    for interface in contract["interfaces"]:
        case_id = interface["evaluator_case_ids"][0]
        check_ids = sorted(
            {
                check_id
                for row in interface["execution_ledger"]
                for check_id in row["evidence_check_ids"]
            }
        )
        active_names = [
            item["name"]
            for item in interface["inputs"]
            if item["role"] == "active"
        ]
        checks = {check_id: {"check_id": check_id, "outcome": "pass"} for check_id in check_ids}
        for check_id in check_ids:
            if not check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES):
                continue
            protocol = checks[check_id]
            protocol.update(
                {
                    "structural_coverage": True,
                    "structural_complete": True,
                }
            )
            members = _protocol_members(check_id, step_count)
            if members is None:
                protocol.update(
                    {
                        "active_coordinate_blocks": {
                            name: [index, index + 1]
                            for index, name in enumerate(active_names)
                        },
                        "active_real_coordinates": len(active_names),
                    }
                )
                continue
            for member in members:
                checks.setdefault(member, {"check_id": member, "outcome": "pass"})
            protocol.update(
                {
                    "expected_member_count": len(members),
                    "observed_member_count": len(members),
                    "member_check_ids": list(members),
                }
            )
        for supplemental in contract["formal_result_manifest"][
            "supplemental_checks"
        ]:
            if supplemental["case_id"] == case_id:
                check_id = supplemental["check_id"]
                checks.setdefault(check_id, {"check_id": check_id, "outcome": "pass"})
        results.append(
            {
                "case_id": case_id,
                "outcome": "pass",
                "checks": list(checks.values()),
            }
        )
    return results


def test_contract_schema_and_exact_fifteen_operation_denominator():
    contract = _contract()
    Draft202012Validator.check_schema(_schema())
    errors = sorted(
        Draft202012Validator(_schema()).iter_errors(contract),
        key=lambda error: list(error.absolute_path),
    )
    assert not errors, [error.message for error in errors]

    evaluator = _load_module("quspin_unit_evaluator_contract", TOOL_PATH)
    evaluator.validate_contract_against_schema(contract, _schema())
    coverage = evaluator.validate_contract(contract)
    assert coverage["operation_denominator"] == 15
    assert coverage["covered_numerator"] == 15
    assert len(coverage["operation_names"]) == 15
    assert len(set(coverage["operation_names"])) == 15
    assert len(coverage["case_ids"]) == 15
    assert coverage["finite_difference_step_count"] == 5
    assert coverage["execution_requirement_count"] == 186
    assert coverage["required_evidence_count"] == contract["coverage"][
        "required_evidence_check_denominator"
    ]
    assert coverage["readiness_status"] == "calibrated"
    assert contract["readiness"]["blocking_requirements"] == []
    assert contract["numerical_policy"]["finite_difference_steps"] == [
        0.01,
        0.005623413251903491,
        0.0031622776601683794,
        0.0017782794100389228,
        0.001,
    ]
    assert contract["numerical_policy"]["value_tolerance"] == {
        "rtol": 1.253839962943809e-13,
        "atol": 1.2e-13,
    }
    assert contract["numerical_policy"]["derivative_tolerance"] == {
        "rtol": 4.8462084297165735e-05,
        "atol": 1.9243885397090028e-12,
    }
    requirement_kinds = {
        kind: sum(
            row["requirement_kind"] == kind
            for interface in contract["interfaces"]
            for row in interface["execution_ledger"]
        )
        for kind in {
            row["requirement_kind"]
            for interface in contract["interfaces"]
            for row in interface["execution_ledger"]
        }
    }
    assert requirement_kinds == {
        "active-input-product": 75,
        "error-boundary": 15,
        "jit-product": 36,
        "operation-value": 15,
        "stratum": 30,
        "valid-domain": 15,
    }
    assert "jax" not in sys.modules
    assert "quspin_ad" not in sys.modules


def test_scope_is_release_specific_but_mathematical_references_are_independent():
    contract = _contract()
    serialized = json.dumps(contract, sort_keys=True)
    authority = contract["scope_authority"]
    assert authority["denominator_kind"] == "candidate-documented-public-surface"
    assert authority["candidate_release"] == "QuSpin AD 0.1.2"
    assert authority["task_freezes_this_exact_interface_count"] is False
    assert authority["mathematical_references_candidate_independent"] is True
    assert authority["future_candidate_requires_new_inventory"] is True
    assert "b53d83f67ea367e3a6f21224515494c1888b03b5" not in serialized
    assert "477dbb06645b935512e2c4b74bf94fe4a409bb27" not in serialized
    assert "366f534eaec0a9155ca087a8f521c44eb3e5d9f029f3ab0e11a2914bd79a05a3" not in serialized
    assert "d2f186bdf8be72e4266c91f56b033e7013bba65434123d3e5504f36fc242a163" not in serialized

    for interface in contract["interfaces"]:
        assert interface["valid_domain"]
        assert interface["error_boundaries"]
        assert interface["case_strata"]
        assert interface["independent_references"]
        assert interface["execution_ledger"]
        for active_input in (
            item for item in interface["inputs"] if item["role"] == "active"
        ):
            assert {"jvp", "vjp", "gradient"} & set(active_input["products"])


def test_neutral_core_uses_controlled_adapter_registration():
    import adapters.quspin_public_unit as core

    core_source = CORE_PATH.read_text(encoding="utf-8")
    assert "QuSpinADV012Adapter" not in core_source
    assert "0.1.2" not in core_source
    assert "QAD012" not in core_source
    class ThinAdapter:
        @staticmethod
        def public_names():
            return ("one",)

    core.register_adapter("test-thin", ("one",), lambda: ThinAdapter())
    assert core.build_adapter("test-thin", ("one",)).public_names() == ("one",)
    with pytest.raises(core.ContractError, match="mapping differs"):
        core.build_adapter("test-thin", ("different",))


def test_current_adapter_is_an_explicit_v012_wheel_mapping():
    adapter = _load_module("quspin_ad_v012_adapter_contract", ADAPTER_PATH)
    assert len(adapter.V012_PUBLIC_OPERATIONS) == 15
    assert tuple(adapter.QuSpinADV012Adapter.public_names()) == tuple(
        _contract()["coverage"]["operation_names"]
    )
    assert adapter.ARTIFACT_MANIFEST_CONTRACT["manifest_sha256"] == (
        "a9544a03df7a4e7f8fb31042bbd7134aeffe2002bf76a121512ac5dcce0d9200"
    )
    assert adapter.ARTIFACT_MANIFEST_CONTRACT["gitlab"]["job_id"] == "913"
    assert adapter.ARTIFACT_MANIFEST_CONTRACT["build"]["build_count"] == 2
    assert adapter.CANDIDATE_REPOSITORY_CONTRACT == (
        "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package.git"
    )
    assert adapter.ENGINEERING_REVIEW_CONTRACT == {
        "path": "review/engineering-5d763957-20260827/ENGINEERING_REVIEW_RECEIPT.md",
        "reviewed_source_commit": "5d7639572ce5bc3a4265fd2d59bac9b1123a2881",
        "source_tree": "477dbb06645b935512e2c4b74bf94fe4a409bb27",
        "review_commit": "4f6ab9f7cc94d51184292c070723f2b98d59c68f",
        "review_tree": "2608cf95f73df6ae4918e75a3074fd3ff9d25dc7",
        "review_blob": "6b6884e718f65bd7d5389d7c7b1acacc4c7ef818",
        "sha256": "2583a27d13c4cfa4427a807c35b32d641b573ae48cd4420f453c99b58aaaf2ba",
        "size_bytes": 12741,
    }
    source = ADAPTER_PATH.read_text(encoding="utf-8")
    assert "from quspin_ad." not in source
    assert "import quspin_ad." not in source
    assert "._checks" not in source
    assert ".operators" not in source
    assert ".observables" not in source
    assert ".dynamics" not in source
    assert "source_checkout_used_for_execution" in source
    assert "sys.path.insert(0, str(wheel))" in source
    assert "sys.path.insert(0, str(source_root))" not in source
    assert "quspin_ad" not in sys.modules


def test_aggregation_rejects_omissions_duplicates_and_unregistered_cases():
    evaluator = _load_module("quspin_unit_evaluator_aggregation", TOOL_PATH)
    contract = _contract()
    passing = _passing_results(contract)
    outcomes = evaluator.aggregate_interface_outcomes(contract, passing)
    assert len(outcomes) == 15
    assert all(item["outcome"] == "pass" for item in outcomes)
    claims = evaluator._derive_execution_claims(contract, passing)
    assert claims["required_evidence_ledger_complete"] is True
    assert claims["all_required_structural_protocols_complete"] is True

    with pytest.raises(evaluator.ContractError, match="missing"):
        evaluator.aggregate_interface_outcomes(contract, passing[:-1])
    with pytest.raises(evaluator.ContractError, match="duplicate"):
        evaluator.aggregate_interface_outcomes(contract, passing + [passing[0]])
    extra = deepcopy(passing)
    extra.append(
        {
            "case_id": "undeclared.case",
            "outcome": "pass",
            "checks": [{"check_id": "undeclared.check", "outcome": "pass"}],
        }
    )
    with pytest.raises(evaluator.ContractError, match="extra"):
        evaluator.aggregate_interface_outcomes(contract, extra)


def test_required_evidence_omission_duplicate_and_inconsistent_summary_are_rejected():
    evaluator = _load_module("quspin_unit_evaluator_evidence", TOOL_PATH)
    contract = _contract()
    passing = _passing_results(contract)
    missing = deepcopy(passing)
    matrix = next(item for item in missing if item["case_id"] == "math.matrix")
    matrix["checks"] = matrix["checks"][1:]
    with pytest.raises(evaluator.ContractError, match="formal-result check manifest"):
        evaluator.aggregate_interface_outcomes(contract, missing)

    duplicate = deepcopy(passing)
    duplicate[0]["checks"].append(deepcopy(duplicate[0]["checks"][0]))
    with pytest.raises(evaluator.ContractError, match="duplicate check"):
        evaluator.aggregate_interface_outcomes(contract, duplicate)

    inconsistent = deepcopy(passing)
    inconsistent[0]["outcome"] = "fail"
    with pytest.raises(evaluator.ContractError, match="inconsistent"):
        evaluator.aggregate_interface_outcomes(contract, inconsistent)

    wrong_partition = deepcopy(passing)
    matvec = next(item for item in wrong_partition if item["case_id"] == "math.matvec")
    partition = next(
        check
        for check in matvec["checks"]
        if check["check_id"].endswith(".protocol.active-coordinate-partition")
    )
    partition["active_coordinate_blocks"] = {"coefficients": [0, 2]}
    with pytest.raises(evaluator.ContractError, match="every active input"):
        evaluator.aggregate_interface_outcomes(contract, wrong_partition)

    missing_structural_field = deepcopy(passing)
    matrix = next(
        item for item in missing_structural_field if item["case_id"] == "math.matrix"
    )
    protocol = next(
        check
        for check in matrix["checks"]
        if check["check_id"].endswith(".protocol.all-coordinates-five-steps")
    )
    protocol.pop("structural_coverage")
    with pytest.raises(evaluator.ContractError, match="incomplete required protocol"):
        evaluator.aggregate_interface_outcomes(contract, missing_structural_field)

    false_structural_field = deepcopy(passing)
    matrix = next(
        item for item in false_structural_field if item["case_id"] == "math.matrix"
    )
    protocol = next(
        check
        for check in matrix["checks"]
        if check["check_id"].endswith(".protocol.mixed-jvp-five-steps")
    )
    protocol["structural_complete"] = False
    with pytest.raises(evaluator.ContractError, match="incomplete required protocol"):
        evaluator.aggregate_interface_outcomes(contract, false_structural_field)


def test_every_ledger_evidence_id_is_constructed_by_the_evaluator_source():
    tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    explicit: set[str] = set()
    derivative_labels: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "check_value_jvp_vjp"
            and len(node.args) >= 2
            and isinstance(node.args[1], ast.Constant)
            and isinstance(node.args[1].value, str)
        ):
            derivative_labels.add(node.args[1].value)
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr
            in {
                "predicate",
                "compare",
                "raises",
                "rejects_or_returns_nonfinite",
                "structural_group",
            }
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            explicit.add(node.args[0].value)

    protocol_suffixes = {
        "protocol.value",
        "protocol.all-coordinates-five-steps",
        "protocol.mixed-jvp-five-steps",
        "protocol.vjp-all-coordinates-five-steps",
        "protocol.gradient-all-coordinates-five-steps",
        "protocol.jit-value",
        "protocol.jit-jvp",
        "protocol.jit-vjp",
        "protocol.jit-gradient",
        "protocol.active-coordinate-partition",
    }
    generated = {
        f"{label}.{suffix}"
        for label in derivative_labels
        for suffix in protocol_suffixes
    }
    ledger_evidence = {
        check_id
        for interface in _contract()["interfaces"]
        for row in interface["execution_ledger"]
        for check_id in row["evidence_check_ids"]
    }
    assert ledger_evidence <= explicit | generated


def test_dtype_reordering_independent_reference_and_boundary_evidence_are_bound():
    contract = _contract()
    by_name = {item["name"]: item for item in contract["interfaces"]}
    dtype_operations = {
        "OperatorFamily.matrix",
        "OperatorFamily.matvec",
        "eigensystem",
        "expectation",
        "variance",
        "fidelity",
        "reduced_density_matrix",
        "entanglement_entropy",
        "thermal_expectation",
    }
    for operation in dtype_operations:
        stratum_rows = [
            row
            for row in by_name[operation]["execution_ledger"]
            if row["requirement_kind"] == "stratum"
        ]
        assert stratum_rows
        assert all(
            any("dtype" in check_id for check_id in row["evidence_check_ids"])
            for row in stratum_rows
        ), operation

    reduced = by_name["reduced_density_matrix"]
    reordered = next(
        row
        for row in reduced["execution_ledger"]
        if row["target"] == "stratum:nonuniform-reordered"
    )
    assert reduced["case_strata"][0]["shape_or_scale"] == (
        "dimensions=(2,3,2), subsystem=(2,0), N=12"
    )
    assert "reduced-density.reordered-three-factor-value" in reordered[
        "evidence_check_ids"
    ]
    assert "reduced-density.negative-subsystem" in next(
        row
        for row in reduced["execution_ledger"]
        if row["requirement_kind"] == "error-boundary"
    )["evidence_check_ids"]

    thermal_checks = {
        check_id
        for row in by_name["thermal_expectation"]["execution_ledger"]
        for check_id in row["evidence_check_ids"]
    }
    assert "thermal.complex-hermitian.numpy-eigenbasis-reference" in thermal_checks
    assert "thermal.general-complex-operator.numpy-eigenbasis-reference" in thermal_checks

    expected_boundaries = {
        "OperatorFamily.from_quspin": {
            "from-quspin.live-unknown-parameter",
            "from-quspin.unknown-parameter-name",
        },
        "expectation": {
            "expectation.wrong-vector-length",
            "expectation.wrong-density-dimension",
        },
        "variance": {
            "variance.wrong-vector-length",
            "variance.wrong-density-dimension",
        },
        "entanglement_entropy": {"entropy.zero-eps-zero-weight-value"},
    }
    for operation, expected in expected_boundaries.items():
        boundary = next(
            row
            for row in by_name[operation]["execution_ledger"]
            if row["requirement_kind"] == "error-boundary"
        )
        assert expected <= set(boundary["evidence_check_ids"])

    family_checks = {
        check_id
        for row in by_name["OperatorFamily"]["execution_ledger"]
        for check_id in row["evidence_check_ids"]
    }
    assert {
        "family.real-two-term-metadata",
        "family.pytree-roundtrip",
        "family.pytree-jit-argument",
    } <= family_checks


def test_fault_injection_turns_exactly_the_mapped_operation_into_a_failure():
    evaluator = _load_module("quspin_unit_evaluator_fault", TOOL_PATH)
    contract = _contract()
    passing = _passing_results(contract)
    target_case = "math.matrix"
    target_check = "matrix.analytic-jacobian"
    injected = evaluator.apply_fault_injection(passing, target_case, target_check)
    outcomes = evaluator.aggregate_interface_outcomes(contract, injected)
    failures = [item for item in outcomes if item["outcome"] == "fail"]
    assert [item["operation"] for item in failures] == ["OperatorFamily.matrix"]
    assert failures[0]["failed_checks"] == [f"{target_case}:{target_check}"]
    assert all(result["outcome"] == "pass" for result in passing)

    with pytest.raises(evaluator.ContractError, match="target not found"):
        evaluator.apply_fault_injection(passing, "math.matrix", "absent-check")


def test_candidate_case_exception_is_reported_as_failure_without_leaking_paths():
    evaluator = _load_module("quspin_unit_evaluator_early_failure", TOOL_PATH)
    contract = _contract()
    results = _passing_results(contract)
    required = evaluator.expected_formal_checks_by_case(contract)["math.matrix"]
    terminated = evaluator._failed_case(
        "math.matrix",
        RuntimeError(
            "failed at "
            + "/"
            + "tmp/private/run.py and "
            + "C:"
            + "\\private\\run.py"
        ),
        sorted(required),
    )
    results = [
        terminated if item["case_id"] == "math.matrix" else item
        for item in results
    ]
    outcomes = evaluator.aggregate_interface_outcomes(contract, results)
    matrix = next(item for item in outcomes if item["operation"] == "OperatorFamily.matrix")
    assert matrix["outcome"] == "fail"
    assert terminated["candidate_case_terminated_early"] is True
    assert terminated["exception"]["message"].count("<local-path>") == 2
    claims = evaluator._derive_execution_claims(contract, results)
    assert claims["required_evidence_ledger_complete"] is True
    assert claims["active_coordinate_partitions_complete"] is False
    assert claims["all_coordinate_five_step_groups_complete"] is False
    assert claims["mixed_direction_five_step_groups_complete"] is False
    assert claims["all_required_structural_protocols_complete"] is False
    evaluator.validate_public_receipt_hygiene({"case_results": [terminated]})


def test_schema_and_builtin_validator_reject_denominator_or_derivative_gaps():
    evaluator = _load_module("quspin_unit_evaluator_negative_contract", TOOL_PATH)
    contract = _contract()

    bad_denominator = deepcopy(contract)
    bad_denominator["coverage"]["operation_denominator"] = 14
    assert list(Draft202012Validator(_schema()).iter_errors(bad_denominator))
    with pytest.raises(evaluator.ContractError, match="denominator"):
        evaluator.validate_contract(bad_denominator)

    missing_product = deepcopy(contract)
    matrix = next(
        item
        for item in missing_product["interfaces"]
        if item["name"] == "OperatorFamily.matrix"
    )
    matrix["inputs"][0]["products"] = ["value"]
    with pytest.raises(evaluator.ContractError, match="lacks a derivative product"):
        evaluator.validate_contract(missing_product)

    missing_ledger_row = deepcopy(contract)
    matrix = next(
        item
        for item in missing_ledger_row["interfaces"]
        if item["name"] == "OperatorFamily.matrix"
    )
    matrix["execution_ledger"] = [
        row
        for row in matrix["execution_ledger"]
        if row["target"] != "active_input:coefficients:vjp"
    ]
    with pytest.raises(evaluator.ContractError, match="execution-ledger mismatch"):
        evaluator.validate_contract(missing_ledger_row)

    three_steps = deepcopy(contract)
    three_steps["numerical_policy"]["finite_difference_steps"] = [2e-4, 1e-4, 5e-5]
    with pytest.raises(evaluator.ContractError, match="at least five"):
        evaluator.validate_contract(three_steps)


def test_artifact_files_are_opened_sized_and_rehashed(tmp_path: Path):
    evaluator = _load_module("quspin_unit_evaluator_artifact", TOOL_PATH)
    artifact = tmp_path / "candidate.whl"
    artifact.write_bytes(b"immutable-wheel-bytes")
    expected = hashlib.sha256(artifact.read_bytes()).hexdigest()
    receipt = evaluator._verify_artifact_bytes(
        artifact,
        kind="wheel",
        expected_filename=artifact.name,
        expected_size_bytes=artifact.stat().st_size,
        expected_sha256=expected,
    )
    assert receipt["bytes_opened_and_rehashed_in_this_run"] is True
    with pytest.raises(evaluator.EvaluationError, match="SHA-256 mismatch"):
        evaluator._verify_artifact_bytes(
            artifact,
            kind="wheel",
            expected_filename=artifact.name,
            expected_size_bytes=artifact.stat().st_size,
            expected_sha256="0" * 64,
        )

    manifest_payload = {
        "artifacts": [
            {"basename": "candidate.whl", "sha256": "1" * 64, "size": 10},
            {"basename": "candidate.tar.gz", "sha256": "2" * 64, "size": 20},
        ],
        "build": {
            "build_count": 2,
            "byte_for_byte_reproducible": True,
            "clean_source_archives": True,
            "source_date_epoch": 123,
        },
        "gitlab": {
            "artifact_download_url": "https://git.example.invalid/job/artifacts",
            "job_id": "913",
            "job_url": "https://git.example.invalid/job/913",
            "pipeline_id": "714",
            "pipeline_url": "https://git.example.invalid/pipeline/714",
        },
        "package": "candidate",
        "schema_version": 1,
        "source": {"commit": "3" * 40, "tree": "4" * 40},
        "version": "1.0.0",
    }
    manifest = tmp_path / "artifact-manifest.json"
    raw = (json.dumps(manifest_payload, indent=2, sort_keys=True) + "\n").encode()
    manifest.write_bytes(raw)
    manifest_contract = {
        **deepcopy(manifest_payload),
        "artifacts": tuple(deepcopy(manifest_payload["artifacts"])),
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "manifest_size_bytes": len(raw),
    }
    manifest_receipt = evaluator._verify_artifact_manifest(
        manifest, manifest_contract
    )
    assert manifest_receipt["gitlab"]["job_id"] == "913"
    assert manifest_receipt["build"]["build_count"] == 2
    changed_contract = deepcopy(manifest_contract)
    changed_contract["build"]["build_count"] = 1
    with pytest.raises(evaluator.EvaluationError, match="fields differ"):
        evaluator._verify_artifact_manifest(manifest, changed_contract)

    evidence_directory = tmp_path / "evidence" / "probes" / "unit-calibration"
    evidence_directory.mkdir(parents=True)
    calibration_path = evidence_directory / "receipt.json"
    calibration_payload = {
        "schema_version": "quspin-ad-public-unit-calibration-receipt-v1",
        "definition_status": "candidate_independent_calibration_passed_review_pending",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_import_count": 0,
        "case_count_required": 18,
        "case_count_completed": 18,
        "case_failures": [],
        "blocking_reasons": [],
    }
    calibration_path.write_text(
        json.dumps(calibration_payload, sort_keys=True) + "\n", encoding="utf-8"
    )
    calibration_relative = calibration_path.relative_to(tmp_path).as_posix()
    calibration_sha256 = hashlib.sha256(calibration_path.read_bytes()).hexdigest()
    review_path = evidence_directory / "independent-review.json"
    review_decision_payload = {
        "decision": "PASS",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_import_count": 0,
        "exact_authority": {"construction_receipt": calibration_sha256},
    }
    review_payload = {
        "schema_version": "quspin-ad-public-unit-calibration-independent-review-v1",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_import_count": 0,
        "immutable_source_bindings": [
            {
                "role": "construction_receipt",
                "path": calibration_relative,
                "sha256": calibration_sha256,
                "size_bytes": calibration_path.stat().st_size,
            }
        ],
        "review_decision_payload": review_decision_payload,
        "review_decision_payload_sha256": hashlib.sha256(
            json.dumps(
                review_decision_payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
            ).encode("utf-8")
        ).hexdigest(),
    }
    review_path.write_text(
        json.dumps(review_payload, sort_keys=True) + "\n", encoding="utf-8"
    )
    binding = {
        "status": "calibrated",
        "calibration_receipt": {
            "path": calibration_relative,
            "sha256": calibration_sha256,
            "independent_review_path": review_path.relative_to(tmp_path).as_posix(),
            "independent_review_sha256": hashlib.sha256(
                review_path.read_bytes()
            ).hexdigest(),
        },
    }
    evaluator.REPO_ROOT = tmp_path
    calibration_receipt = evaluator._verify_calibration_evidence(binding)
    assert calibration_receipt["calibration_receipt_bytes_opened_and_rehashed"] is True
    assert calibration_receipt["independent_review_bytes_opened_and_rehashed"] is True
    assert calibration_receipt["review_decision_payload_sha256_verified"] is True
    assert calibration_receipt["construction_receipt_authority_verified"] is True
    assert calibration_receipt["construction_receipt_immutable_binding_verified"] is True
    review_path.write_text("{}\n", encoding="utf-8")
    with pytest.raises(evaluator.EvaluationError, match="SHA-256 mismatch"):
        evaluator._verify_calibration_evidence(binding)


def test_pending_calibration_blocks_formal_run_before_candidate_import(tmp_path: Path):
    evaluator = _load_module("quspin_unit_evaluator_pending_calibration", TOOL_PATH)
    pending_contract = deepcopy(_contract())
    pending_contract["readiness"] = {
        "status": "pending_calibration",
        "candidate_accessed": False,
        "calibration_receipt": None,
        "blocking_requirements": [
            "Candidate-independent numerical calibration is deliberately pending in this negative control."
        ],
    }
    pending_path = tmp_path / "pending-contract.json"
    pending_path.write_text(
        json.dumps(pending_contract, sort_keys=True) + "\n", encoding="utf-8"
    )
    hex40 = "a" * 40
    hex64 = "b" * 64
    arguments = [
        "--formal-run",
        "--contract",
        str(pending_path),
        "--candidate-repo",
        str(tmp_path / "candidate"),
        "--candidate-repository",
        "https://git.example.invalid/group/candidate.git",
        "--candidate-commit",
        hex40,
        "--candidate-tree",
        hex40,
        "--candidate-version",
        "0.1.2",
        "--reviewed-source-commit",
        hex40,
        "--artifact-manifest",
        str(tmp_path / "artifact-manifest.json"),
        "--wheel-path",
        str(tmp_path / "candidate.whl"),
        "--wheel-filename",
        "candidate.whl",
        "--wheel-sha256",
        hex64,
        "--wheel-size-bytes",
        "1",
        "--sdist-path",
        str(tmp_path / "candidate.tar.gz"),
        "--sdist-filename",
        "candidate.tar.gz",
        "--sdist-sha256",
        hex64,
        "--sdist-size-bytes",
        "1",
        "--artifact-authority",
        "review/artifact-receipt.md",
        "--problem-repo",
        str(tmp_path / "problem"),
        "--problem-old-commit",
        hex40,
        "--problem-old-tree",
        hex40,
        "--problem-new-commit",
        hex40,
        "--problem-new-tree",
        hex40,
        "--quspin-repo",
        str(tmp_path / "host"),
        "--quspin-commit",
        hex40,
        "--quspin-tree",
        hex40,
        "--output",
        str(tmp_path / "receipt.json"),
    ]
    with pytest.raises(evaluator.EvaluationError, match="pending Candidate-independent"):
        evaluator.main(arguments)
    assert "quspin_ad" not in sys.modules


def test_formal_receipt_source_records_required_provenance_fields():
    source = TOOL_PATH.read_text(encoding="utf-8")
    for required in (
        "artifact_manifest_receipt",
        '"neutral_core"',
        'importlib.metadata.version("jsonschema")',
        '"normalized_command"',
        '"task_process_id"',
        '"exit_status"',
        '"raw_stdout_summary"',
        '"benchmark_repository"',
        '"engineering_review"',
        '"lock_acquired_at_utc"',
        '"clear_pair_monotonic_interval_seconds"',
    ):
        assert required in source


def test_resource_gate_rejects_sustained_cpu_large_memory_and_high_load():
    evaluator = _load_module("quspin_unit_evaluator_resources", TOOL_PATH)
    policy = _contract()["numerical_policy"]["resource_policy"]

    def observation(*, load: float = 0.0, rss: int = 1, cpu: float = 0.0):
        return {
            "logical_cpu_count": 8,
            "load_average_1_5_15": [load, 0.0, 0.0],
            "memory_available_bytes": 16 * 1024**3,
            "largest_or_busiest_processes": [
                {
                    "pid": 777,
                    "rss_bytes": rss,
                    "cpu_percent": cpu,
                    "task_related": False,
                }
            ],
        }

    assert evaluator._resource_window_clear([observation(), observation()], policy)
    assert not evaluator._resource_window_clear(
        [observation(cpu=100.0), observation(cpu=100.0)], policy
    )
    assert not evaluator._resource_window_clear(
        [observation(rss=4 * 1024**3), observation()], policy
    )
    assert not evaluator._resource_window_clear(
        [observation(load=4.1), observation(load=4.1)], policy
    )


def test_resource_receipt_uses_monotonic_interval_and_lock_time(monkeypatch):
    evaluator = _load_module("quspin_unit_evaluator_resource_receipt", TOOL_PATH)
    policy = deepcopy(_contract()["numerical_policy"]["resource_policy"])
    clock = [100.0]

    monkeypatch.setattr(evaluator.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        evaluator.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds)
    )

    def clear_observation():
        return {
            "observed_at_utc": "2026-01-01T00:00:00+00:00",
            "observed_at_monotonic_seconds": clock[0],
            "logical_cpu_count": 8,
            "load_average_1_5_15": [0.0, 0.0, 0.0],
            "memory_available_bytes": 16 * 1024**3,
            "swap_free_bytes": 0,
            "largest_or_busiest_processes": [],
        }

    monkeypatch.setattr(evaluator, "_resource_observation", clear_observation)
    lock_name = "codex-quspin-unit-resource-test.lock"
    with evaluator.formal_resource_window(lock_name, policy) as receipt:
        assert receipt["interval_evidence_clock"] == "time.monotonic"
        assert receipt["utc_timestamps_used_for_interval_proof"] is False
        assert receipt["clear_pair_monotonic_interval_seconds"] >= 15.0
        assert receipt["lock_acquired_at_utc"]
    (Path(evaluator.tempfile.gettempdir()) / lock_name).unlink(missing_ok=True)


def test_public_sources_and_receipt_hygiene_exclude_local_paths_and_credentials():
    evaluator = _load_module("quspin_unit_evaluator_hygiene", TOOL_PATH)
    public_sources = [
        CONTRACT_PATH,
        SCHEMA_PATH,
        ADAPTER_PATH,
        CORE_PATH,
        TOOL_PATH,
        Path(__file__).resolve(),
        ROOT / "docs" / "quspin-ad-v012-unit-evaluation.md",
    ]
    slash = "/"
    forbidden_literals = (
        slash + "home/",
        slash + "mnt/",
        slash + "tmp/",
        "glpat" + "-",
        "private" + "-token",
        "authorization:" + " bearer",
        "access" + "_token=",
        "refresh" + "_token=",
        "client" + "_secret=",
    )
    for path in public_sources:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8").lower()
        assert not any(marker in text for marker in forbidden_literals), path

    evaluator.validate_public_receipt_hygiene(
        {
            "candidate": {
                "repository": "https://git.example.invalid/group/project.git",
                "commit": "a" * 40,
            },
            "contract": "benchmark/quspin-ad-public-surface-v1.json",
        }
    )
    local_home = slash + "home/person/private/repo"
    local_mnt = slash + "mnt/d/private/repo"
    local_tmp = slash + "tmp/private/repo"
    windows_private = "C:" + "\\private\\repo"
    for bad in (
        {"path": local_home},
        {"path": local_mnt},
        {"path": local_tmp},
        {"path": windows_private},
        {"authorization": "Bearer " + "secret-value"},
        {"repository": "https://" + "secret-value" + "@git.example.invalid/group/project.git"},
        {"access" + "_token": "secret-value"},
        {"nested": {"items": [{"path": local_tmp}]}},
        {"nested": ("safe", {"path": "D:" + "\\private\\repo"})},
        {"message": "failed while reading " + slash + "opt/private/input.json"},
        {"message": "failed while reading path=" + "C:" + "\\private\\input.json"},
    ):
        with pytest.raises(evaluator.EvaluationError, match="forbidden"):
            evaluator.validate_public_receipt_hygiene(bad)


def test_independent_review_rejects_forged_structural_protocol_members():
    """A summary Boolean cannot replace the member checks it claims to cover."""

    evaluator = _load_module("quspin_unit_evaluator_review_members", TOOL_PATH)
    contract = _contract()
    forged = _passing_results(contract)
    matrix = next(item for item in forged if item["case_id"] == "math.matrix")
    protocol = next(
        check
        for check in matrix["checks"]
        if check["check_id"]
        == "matrix.affine.protocol.all-coordinates-five-steps"
    )
    protocol.update(
        {
            "structural_coverage": True,
            "structural_complete": True,
            "expected_member_count": 5,
            "observed_member_count": 5,
            "member_check_ids": [],
        }
    )
    with pytest.raises(evaluator.ContractError, match="member"):
        evaluator.aggregate_interface_outcomes(contract, forged)


def test_independent_review_rejects_nonpartition_coordinate_ranges():
    """Correct input names alone do not prove a complete coordinate partition."""

    evaluator = _load_module("quspin_unit_evaluator_review_partition", TOOL_PATH)
    contract = _contract()
    forged = _passing_results(contract)
    matrix = next(item for item in forged if item["case_id"] == "math.matrix")
    partition = next(
        check
        for check in matrix["checks"]
        if check["check_id"]
        == "matrix.affine.protocol.active-coordinate-partition"
    )
    partition["active_coordinate_blocks"] = {"coefficients": [999, 1000]}
    partition["active_real_coordinates"] = 3
    with pytest.raises(evaluator.ContractError, match="partition"):
        evaluator.aggregate_interface_outcomes(contract, forged)


def test_independent_review_checks_native_operator_family_immutability():
    """The Candidate object, not the neutral frozen handle, must be challenged."""

    tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    case = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_case_operator_family"
    )
    immutable_call = next(
        node
        for node in ast.walk(case)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "raises"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "family.immutable"
    )
    challenge = immutable_call.args[1]
    assert isinstance(challenge, ast.Lambda)
    assert isinstance(challenge.body, ast.Call)
    assert isinstance(challenge.body.func, ast.Name)
    assert challenge.body.func.id == "setattr"
    challenged_object = challenge.body.args[0]
    assert isinstance(challenged_object, ast.Name)
    assert challenged_object.id == "native_pytree"
    family = next(
        interface
        for interface in _contract()["interfaces"]
        if interface["name"] == "OperatorFamily"
    )
    value_row = next(
        row
        for row in family["execution_ledger"]
        if row["requirement_kind"] == "operation-value"
    )
    assert "family.immutable" in value_row["evidence_check_ids"]


def test_independent_review_binds_missing_numeric_stratum_dtype_checks():
    """Every declared numerical stratum must bind an executed dtype assertion."""

    contract = _contract()
    interfaces = {item["name"]: item for item in contract["interfaces"]}
    required = {
        ("OperatorFamily", "complex-zero-term"): "family.zero-parameter-dtype",
        (
            "OperatorFamily.from_quspin",
            "live-quspin",
        ): "from-quspin.live-output-dtype",
        (
            "OperatorFamily.from_quspin",
            "scipy-mapping",
        ): "from-quspin.mapping-output-dtype",
        ("evolve", "complex-unsorted"): "evolve.shape-dtype",
        (
            "piecewise_evolve",
            "inverse-zero-empty",
        ): "piecewise.inverse-zero-empty-output-dtype",
        (
            "lindblad_evolve",
            "driven-amplitude-damping",
        ): "lindblad.trajectory-shape-dtype",
        (
            "lindblad_evolve",
            "invalid-physical-domain",
        ): "lindblad.invalid-domain-output-dtype",
    }
    missing = []
    for (operation, stratum), check_id in required.items():
        row = next(
            item
            for item in interfaces[operation]["execution_ledger"]
            if item["target"] == f"stratum:{stratum}"
        )
        if check_id not in row["evidence_check_ids"]:
            missing.append(f"{operation}:{stratum}:{check_id}")
    assert not missing, missing


def test_independent_review_calibrated_state_rejects_unresolved_blockers():
    """A calibrated contract cannot simultaneously declare blocking work."""

    calibrated = deepcopy(_contract())
    calibrated["readiness"]["blocking_requirements"] = [
        "A calibrated contract must reject this deliberately unresolved review item."
    ]
    errors = list(Draft202012Validator(_schema()).iter_errors(calibrated))
    assert errors, "schema accepted calibrated status with unresolved blockers"
    evaluator = _load_module("quspin_unit_evaluator_review_calibrated", TOOL_PATH)
    with pytest.raises(evaluator.ContractError, match="unresolved"):
        evaluator.validate_contract(calibrated)
    calibrated["readiness"]["blocking_requirements"] = []
    assert not list(Draft202012Validator(_schema()).iter_errors(calibrated))
    assert evaluator.validate_contract(calibrated)["readiness_status"] == "calibrated"


def test_independent_review_formal_gate_verifies_calibration_evidence_bytes():
    """Changing a status string must not be enough to authorize Candidate import."""

    source = TOOL_PATH.read_text(encoding="utf-8")
    assert "calibration_receipt" in source
    assert "independent_review_sha256" in source
    assert "calibration_receipt_bytes_opened_and_rehashed" in source


def test_independent_review_receipt_records_evaluation_start_and_completion():
    source = TOOL_PATH.read_text(encoding="utf-8")
    assert '"evaluation_started_at_utc"' in source
    assert '"evaluation_completed_at_utc"' in source


def test_independent_review_hygiene_rejects_private_token_query_parameter():
    evaluator = _load_module("quspin_unit_evaluator_review_hygiene", TOOL_PATH)
    marker = "private" + "_token="
    with pytest.raises(evaluator.EvaluationError, match="forbidden"):
        evaluator.validate_public_receipt_hygiene(
            {
                "repository": "https://git.example.invalid/group/project.git?"
                + marker
                + "secret-value"
            }
        )
