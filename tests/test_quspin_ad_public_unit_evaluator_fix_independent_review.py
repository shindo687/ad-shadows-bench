"""Independent negative controls for the repaired QuSpin 0.1.2 unit evaluator.

These tests never open, import, or execute a Candidate repository or artifact.
The temporary Git repository below contains only a synthetic review text used
to exercise content-addressed provenance validation.
"""

from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
OLD_REVIEW = (
    ROOT
    / "evidence/probes/quspin-ad-v012-unit-evaluator-independent-review-20260828.json"
)
REPAIR_REVIEW = (
    ROOT
    / "evidence/probes/quspin-ad-v012-unit-evaluator-repair-independent-review-blocked-20260828.json"
)
FORMAL_CALIBRATION_RECEIPT = (
    ROOT
    / "evidence/probes/quspin-ad-v012-unit-calibration/calibration-r3-20260828.json"
)
FORMAL_CALIBRATION_REVIEW = (
    ROOT
    / "evidence/probes/quspin-ad-v012-unit-calibration/independent-review-r2-20260828.json"
)
CONTRACT_PATH = ROOT / "benchmark/quspin-ad-public-surface-v1.json"
TOOL_PATH = ROOT / "tools/check_quspin_ad_v012_unit.py"
CORE_PATH = ROOT / "adapters/quspin_public_unit.py"
ADAPTER_PATH = ROOT / "adapters/candidates/quspin_ad_v012.py"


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


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _payload_sha256(payload: dict) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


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
        checks = {
            check_id: {"check_id": check_id, "outcome": "pass"}
            for check_id in check_ids
        }
        for check_id in check_ids:
            if not check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES):
                continue
            protocol = checks[check_id]
            protocol.update(
                {"structural_coverage": True, "structural_complete": True}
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
                checks.setdefault(
                    member, {"check_id": member, "outcome": "pass"}
                )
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
                checks.setdefault(
                    check_id, {"check_id": check_id, "outcome": "pass"}
                )
        results.append(
            {
                "case_id": case_id,
                "outcome": "pass",
                "checks": list(checks.values()),
            }
        )
    return results


def _case(results: list[dict], case_id: str) -> dict:
    return next(item for item in results if item["case_id"] == case_id)


def _check(case: dict, check_id: str) -> dict:
    return next(item for item in case["checks"] if item["check_id"] == check_id)


def test_old_blocked_review_is_unchanged_and_remains_historical():
    assert _sha256(OLD_REVIEW) == (
        "c92e20fa61bb0503e5f2796a26d2f5ccec6caf484d094f3dfa7d07a1d94100d8"
    )
    old = _load(OLD_REVIEW)
    assert old["decision"] == "BLOCKED"
    assert [item["finding_id"] for item in old["blocking_findings"]] == [
        f"IR-{index:02d}" for index in range(1, 9)
    ]


def test_ir03_immutability_challenges_the_candidate_public_native_object():
    adapter_tree = ast.parse(ADAPTER_PATH.read_text(encoding="utf-8"))
    adapter_class = next(
        node
        for node in adapter_tree.body
        if isinstance(node, ast.ClassDef) and node.name == "QuSpinADV012Adapter"
    )
    family_pytree = next(
        node
        for node in adapter_class.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "family_pytree"
    )
    returned = next(node for node in family_pytree.body if isinstance(node, ast.Return))
    assert ast.unparse(returned.value) == "family.native"

    tool_tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    case = next(
        node
        for node in tool_tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_case_operator_family"
    )
    native_assignment = next(
        node
        for node in case.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "native_pytree" for target in node.targets)
    )
    assert "context.adapter.family_pytree(real_family)" == ast.unparse(
        native_assignment.value
    )
    immutable = next(
        node
        for node in ast.walk(case)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "raises"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "family.immutable"
    )
    assert ast.unparse(immutable.args[1]) == (
        "lambda: setattr(native_pytree, 'names', ('changed',))"
    )
    family = next(
        item for item in _load(CONTRACT_PATH)["interfaces"]
        if item["name"] == "OperatorFamily"
    )
    value_row = next(
        row for row in family["execution_ledger"]
        if row["requirement_kind"] == "operation-value"
    )
    assert "family.immutable" in value_row["evidence_check_ids"]


def test_ir04_all_seven_dtype_predicates_are_real_and_failure_reaches_aggregation():
    contract = _load(CONTRACT_PATH)
    evaluator = _load_module("quspin_unit_evaluator_fix_dtype", TOOL_PATH)
    tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    required_rows = [
        ("OperatorFamily", "api.operator-family", "_case_operator_family", "family.zero-parameter-dtype"),
        ("OperatorFamily.from_quspin", "host.from-quspin", "_case_from_quspin", "from-quspin.live-output-dtype"),
        ("OperatorFamily.from_quspin", "host.from-quspin", "_case_from_quspin", "from-quspin.mapping-output-dtype"),
        ("evolve", "math.evolve", "_case_evolve", "evolve.shape-dtype"),
        ("piecewise_evolve", "math.piecewise-evolve", "_case_piecewise_evolve", "piecewise.inverse-zero-empty-output-dtype"),
        ("lindblad_evolve", "math.lindblad-evolve", "_case_lindblad_evolve", "lindblad.trajectory-shape-dtype"),
        ("lindblad_evolve", "math.lindblad-evolve", "_case_lindblad_evolve", "lindblad.invalid-domain-output-dtype"),
    ]
    assert len(required_rows) == 7
    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }
    interfaces = {item["name"]: item for item in contract["interfaces"]}
    passing = _passing_results(contract)
    for operation, case_id, function_name, check_id in required_rows:
        function = functions[function_name]
        predicate = next(
            node
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "predicate"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and node.args[0].value == check_id
        )
        assert "dtype" in ast.unparse(predicate.args[1])
        assert any(
            check_id in row["evidence_check_ids"]
            for row in interfaces[operation]["execution_ledger"]
            if row["requirement_kind"] == "stratum"
        )
        injected = evaluator.apply_fault_injection(passing, case_id, check_id)
        outcomes = evaluator.aggregate_interface_outcomes(contract, injected)
        failed = [item["operation"] for item in outcomes if item["outcome"] == "fail"]
        assert failed == [operation]


def test_ir01_structural_member_ids_counts_presence_and_outcomes_are_recomputed():
    evaluator = _load_module("quspin_unit_evaluator_fix_members", TOOL_PATH)
    contract = _load(CONTRACT_PATH)
    protocol_id = "matrix.affine.protocol.all-coordinates-five-steps"

    variants = []
    forged = _passing_results(contract)
    protocol = _check(_case(forged, "math.matrix"), protocol_id)
    protocol["member_check_ids"] = []
    variants.append(forged)

    forged = _passing_results(contract)
    protocol = _check(_case(forged, "math.matrix"), protocol_id)
    protocol["expected_member_count"] = 4
    variants.append(forged)

    forged = _passing_results(contract)
    protocol = _check(_case(forged, "math.matrix"), protocol_id)
    protocol["observed_member_count"] = 4
    variants.append(forged)

    forged = _passing_results(contract)
    matrix = _case(forged, "math.matrix")
    protocol = _check(matrix, protocol_id)
    matrix["checks"] = [
        item for item in matrix["checks"]
        if item["check_id"] != protocol["member_check_ids"][0]
    ]
    variants.append(forged)

    forged = _passing_results(contract)
    matrix = _case(forged, "math.matrix")
    protocol = _check(matrix, protocol_id)
    member = _check(matrix, protocol["member_check_ids"][0])
    member["outcome"] = "fail"
    variants.append(forged)

    for forged in variants:
        with pytest.raises(
            evaluator.ContractError,
            match="member|inconsistent|formal-result check manifest",
        ):
            evaluator.aggregate_interface_outcomes(contract, forged)


def test_ir02_coordinate_names_physical_order_bounds_and_total_are_recomputed():
    evaluator = _load_module("quspin_unit_evaluator_fix_partition", TOOL_PATH)
    contract = _load(CONTRACT_PATH)
    protocol_id = "matvec.vector.protocol.active-coordinate-partition"

    reordered_mapping = _passing_results(contract)
    protocol = _check(_case(reordered_mapping, "math.matvec"), protocol_id)
    protocol["active_coordinate_blocks"] = {
        "state": [1, 2],
        "coefficients": [0, 1],
    }
    outcomes = evaluator.aggregate_interface_outcomes(contract, reordered_mapping)
    assert all(item["outcome"] == "pass" for item in outcomes)

    variants = []
    for blocks, total in (
        ({"coefficients": [0, 1]}, 2),
        ({"state": [0, 1], "coefficients": [1, 2]}, 2),
        ({"coefficients": [1, 2], "state": [2, 3]}, 3),
        ({"coefficients": [0, 2], "state": [3, 4]}, 4),
        ({"coefficients": [0, 2], "state": [1, 3]}, 3),
        ({"coefficients": [0, 0], "state": [0, 1]}, 1),
        ({"coefficients": [0, 1], "state": [1, 2]}, 3),
        ({"coefficients": [0, True], "state": [1, 2]}, 2),
    ):
        forged = _passing_results(contract)
        protocol = _check(_case(forged, "math.matvec"), protocol_id)
        protocol["active_coordinate_blocks"] = blocks
        protocol["active_real_coordinates"] = total
        variants.append(forged)
    for forged in variants:
        with pytest.raises(evaluator.ContractError, match="partition|input"):
            evaluator.aggregate_interface_outcomes(contract, forged)


def _write_calibration_evidence(
    root: Path,
    *,
    review_schema: str = "quspin-ad-public-unit-calibration-independent-review-v1",
) -> dict:
    directory = root / "evidence" / "probes" / "unit-calibration"
    directory.mkdir(parents=True)
    calibration_path = directory / "receipt.json"
    calibration = {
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
        json.dumps(calibration, sort_keys=True) + "\n", encoding="utf-8"
    )
    relative = calibration_path.relative_to(root).as_posix()
    digest = _sha256(calibration_path)
    review_path = directory / "independent-review.json"
    decision_payload = {
        "decision": "PASS",
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_import_count": 0,
        "exact_authority": {"construction_receipt": digest},
    }
    review = {
        "schema_version": review_schema,
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "candidate_import_count": 0,
        "immutable_source_bindings": [
            {
                "role": "construction_receipt",
                "path": relative,
                "sha256": digest,
                "size_bytes": calibration_path.stat().st_size,
            }
        ],
        "review_decision_payload": decision_payload,
        "review_decision_payload_sha256": _payload_sha256(decision_payload),
    }
    review_path.write_text(
        json.dumps(review, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "status": "calibrated",
        "calibration_receipt": {
            "path": relative,
            "sha256": digest,
            "independent_review_path": review_path.relative_to(root).as_posix(),
            "independent_review_sha256": _sha256(review_path),
        },
    }


def test_ir05_calibrated_state_requires_no_unresolved_items():
    evaluator = _load_module("quspin_unit_evaluator_fix_readiness", TOOL_PATH)
    contract = _load(CONTRACT_PATH)
    contract["readiness"]["blocking_requirements"] = [
        "A calibrated contract must reject this deliberately unresolved review item."
    ]
    with pytest.raises(evaluator.ContractError, match="unresolved"):
        evaluator.validate_contract(contract)
    contract["readiness"]["blocking_requirements"] = []
    assert evaluator.validate_contract(contract)["readiness_status"] == "calibrated"


def test_ir06_calibration_and_review_bytes_are_checked_before_adapter_import(tmp_path):
    evaluator = _load_module("quspin_unit_evaluator_fix_evidence", TOOL_PATH)
    evaluator.REPO_ROOT = tmp_path
    binding = _write_calibration_evidence(tmp_path)
    receipt = evaluator._verify_calibration_evidence(binding)
    assert receipt["calibration_receipt"]["bytes_opened_and_rehashed"] is True
    assert receipt["independent_review"]["bytes_opened_and_rehashed"] is True

    tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    main = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "main"
    )
    evidence_call = next(
        node for node in ast.walk(main)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_verify_calibration_evidence"
    )
    adapter_import = next(
        node for node in ast.walk(main)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "import_module"
    )
    assert evidence_call.lineno < adapter_import.lineno


def test_ir06_rejects_wrong_independent_review_schema(tmp_path):
    evaluator = _load_module("quspin_unit_evaluator_fix_review_schema", TOOL_PATH)
    evaluator.REPO_ROOT = tmp_path
    binding = _write_calibration_evidence(
        tmp_path, review_schema="unrelated-review-schema"
    )
    with pytest.raises(evaluator.EvaluationError, match="schema"):
        evaluator._verify_calibration_evidence(binding)


def _formal_calibration_binding() -> dict:
    return {
        "status": "calibrated",
        "calibration_receipt": {
            "path": FORMAL_CALIBRATION_RECEIPT.relative_to(ROOT).as_posix(),
            "sha256": _sha256(FORMAL_CALIBRATION_RECEIPT),
            "independent_review_path": FORMAL_CALIBRATION_REVIEW.relative_to(
                ROOT
            ).as_posix(),
            "independent_review_sha256": _sha256(FORMAL_CALIBRATION_REVIEW),
        },
    }


def test_ir06_accepts_and_mechanically_validates_the_formal_r2_review_structure():
    """The production review is authoritative, not the legacy synthetic shape."""

    evaluator = _load_module("quspin_unit_evaluator_fix_formal_review", TOOL_PATH)
    evaluator.REPO_ROOT = ROOT
    observed = evaluator._verify_calibration_evidence(
        _formal_calibration_binding()
    )
    assert observed["review_decision"] == "PASS"
    assert observed["review_decision_payload_sha256_verified"] is True
    assert observed["construction_receipt_authority_verified"] is True
    assert observed["construction_receipt_immutable_binding_verified"] is True
    assert observed["calibration_receipt"]["sha256"] == _sha256(
        FORMAL_CALIBRATION_RECEIPT
    )
    assert observed["independent_review"]["sha256"] == _sha256(
        FORMAL_CALIBRATION_REVIEW
    )


def test_ir06_formal_schema_cannot_downgrade_to_legacy_top_level_approval(tmp_path):
    """Formal evaluation must not bypass the signed decision payload."""

    evaluator = _load_module("quspin_unit_evaluator_fix_no_legacy", TOOL_PATH)
    evaluator.REPO_ROOT = tmp_path
    binding = _write_calibration_evidence(tmp_path)
    review_path = tmp_path / binding["calibration_receipt"]["independent_review_path"]
    review = _load(review_path)
    payload = review.pop("review_decision_payload")
    review.pop("review_decision_payload_sha256")
    review.pop("immutable_source_bindings")
    review["decision"] = payload["decision"]
    review["reviewed_calibration_receipt"] = {
        "path": binding["calibration_receipt"]["path"],
        "sha256": binding["calibration_receipt"]["sha256"],
    }
    review_path.write_text(
        json.dumps(review, sort_keys=True) + "\n", encoding="utf-8"
    )
    binding["calibration_receipt"]["independent_review_sha256"] = _sha256(
        review_path
    )
    with pytest.raises(evaluator.EvaluationError, match="payload|formal"):
        evaluator._verify_calibration_evidence(binding)


@pytest.mark.parametrize(
    "fault",
    [
        "decision-payload-digest",
        "exact-construction-authority",
        "immutable-construction-binding",
        "duplicate-construction-binding",
    ],
)
def test_ir06_formal_review_faults_cannot_authorize_evaluation(tmp_path, fault):
    evaluator = _load_module(
        f"quspin_unit_evaluator_fix_formal_fault_{fault}", TOOL_PATH
    )
    evaluator.REPO_ROOT = tmp_path
    evidence = tmp_path / "evidence" / "probes" / "unit-calibration"
    evidence.mkdir(parents=True)
    calibration = evidence / "calibration.json"
    calibration.write_bytes(FORMAL_CALIBRATION_RECEIPT.read_bytes())
    review = _load(FORMAL_CALIBRATION_REVIEW)
    construction_binding = next(
        item
        for item in review["immutable_source_bindings"]
        if item["role"] == "construction_receipt"
    )
    construction_binding["path"] = calibration.relative_to(tmp_path).as_posix()
    if fault == "decision-payload-digest":
        review["review_decision_payload"]["decision"] = "BLOCKED"
    elif fault == "exact-construction-authority":
        review["review_decision_payload"]["exact_authority"][
            "construction_receipt"
        ] = "0" * 64
        review["review_decision_payload_sha256"] = _payload_sha256(
            review["review_decision_payload"]
        )
    elif fault == "immutable-construction-binding":
        construction_binding["sha256"] = "0" * 64
    else:
        review["immutable_source_bindings"].append(
            deepcopy(construction_binding)
        )
    review_path = evidence / "independent-review.json"
    review_path.write_text(
        json.dumps(review, sort_keys=True) + "\n", encoding="utf-8"
    )
    binding = {
        "status": "calibrated",
        "calibration_receipt": {
            "path": calibration.relative_to(tmp_path).as_posix(),
            "sha256": _sha256(calibration),
            "independent_review_path": review_path.relative_to(tmp_path).as_posix(),
            "independent_review_sha256": _sha256(review_path),
        },
    }
    with pytest.raises(evaluator.EvaluationError):
        evaluator._verify_calibration_evidence(binding)


@pytest.mark.parametrize(
    ("location", "field", "value"),
    [
        ("payload", "decision", "APPROVED"),
        ("payload", "decision", "PASSED"),
        ("payload", "candidate_accessed", 0),
        ("payload", "candidate_call_count", False),
        ("payload", "candidate_import_count", False),
        ("top", "candidate_call_count", False),
        ("top", "candidate_import_count", False),
    ],
)
def test_ir06_formal_review_requires_exact_pass_and_typed_zero_counts(
    tmp_path, location, field, value
):
    evaluator = _load_module(
        f"quspin_unit_evaluator_fix_formal_type_{location}_{field}_{value}",
        TOOL_PATH,
    )
    evaluator.REPO_ROOT = tmp_path
    evidence = tmp_path / "evidence" / "probes" / "unit-calibration"
    evidence.mkdir(parents=True)
    calibration = evidence / "calibration.json"
    calibration.write_bytes(FORMAL_CALIBRATION_RECEIPT.read_bytes())
    review = _load(FORMAL_CALIBRATION_REVIEW)
    construction_binding = next(
        item
        for item in review["immutable_source_bindings"]
        if item["role"] == "construction_receipt"
    )
    construction_binding["path"] = calibration.relative_to(tmp_path).as_posix()
    target = review["review_decision_payload"] if location == "payload" else review
    target[field] = value
    review["review_decision_payload_sha256"] = _payload_sha256(
        review["review_decision_payload"]
    )
    review_path = evidence / "independent-review.json"
    review_path.write_text(
        json.dumps(review, sort_keys=True) + "\n", encoding="utf-8"
    )
    binding = {
        "status": "calibrated",
        "calibration_receipt": {
            "path": calibration.relative_to(tmp_path).as_posix(),
            "sha256": _sha256(calibration),
            "independent_review_path": review_path.relative_to(tmp_path).as_posix(),
            "independent_review_sha256": _sha256(review_path),
        },
    }
    with pytest.raises(evaluator.EvaluationError):
        evaluator._verify_calibration_evidence(binding)


def test_ir07_evaluation_utc_interval_encloses_only_candidate_case_execution():
    tree = ast.parse(TOOL_PATH.read_text(encoding="utf-8"))
    main = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "main"
    )
    assignments = {
        target.id: node
        for node in ast.walk(main)
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
        and target.id in {
            "evaluation_started_at_utc",
            "evaluation_completed_at_utc",
        }
    }
    candidate_call = next(
        node
        for node in ast.walk(main)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "run_candidate_evaluation"
    )
    assert (
        assignments["evaluation_started_at_utc"].lineno
        < candidate_call.lineno
        < assignments["evaluation_completed_at_utc"].lineno
    )
    receipt_literal = next(
        node
        for node in ast.walk(main)
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "receipt" for target in node.targets)
    ).value
    assert isinstance(receipt_literal, ast.Dict)
    keys = {
        key.value
        for key in receipt_literal.keys
        if isinstance(key, ast.Constant) and isinstance(key.value, str)
    }
    assert {"evaluation_started_at_utc", "evaluation_completed_at_utc"} <= keys


def _git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        text=True,
        capture_output=True,
    )
    return completed.stdout.strip()


def test_adapter_binds_independent_review_git_authority_separately_from_source():
    tree = ast.parse(ADAPTER_PATH.read_text(encoding="utf-8"))
    assignment = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "ENGINEERING_REVIEW_CONTRACT"
            for target in node.targets
        )
    )
    contract = ast.literal_eval(assignment.value)
    assert contract["reviewed_source_commit"] == (
        "5d7639572ce5bc3a4265fd2d59bac9b1123a2881"
    )
    assert contract["source_tree"] == (
        "477dbb06645b935512e2c4b74bf94fe4a409bb27"
    )
    assert contract["review_commit"] == (
        "4f6ab9f7cc94d51184292c070723f2b98d59c68f"
    )
    assert contract["review_tree"] == (
        "2608cf95f73df6ae4918e75a3074fd3ff9d25dc7"
    )
    assert len(contract["review_blob"]) == 40
    assert len(contract["sha256"]) == 64
    assert contract["size_bytes"] == 12741
    assert contract["path"] == (
        "review/engineering-5d763957-20260827/ENGINEERING_REVIEW_RECEIPT.md"
    )


def test_repository_and_independent_engineering_review_git_authorities_are_bound(tmp_path):
    evaluator = _load_module("quspin_unit_evaluator_fix_engineering", TOOL_PATH)
    repo = tmp_path / "synthetic-reviewed-source"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Independent Review Test")
    _git(repo, "config", "user.email", "review@example.invalid")
    source_marker = repo / "source.txt"
    source_marker.write_text("synthetic reviewed source\n", encoding="utf-8")
    _git(repo, "add", "source.txt")
    _git(repo, "commit", "-q", "-m", "synthetic source authority")
    source_commit = _git(repo, "rev-parse", "HEAD^{commit}")
    source_tree = _git(repo, "rev-parse", "HEAD^{tree}")

    review_path = "review/synthetic/ENGINEERING_REVIEW_RECEIPT.md"
    review_file = repo / review_path
    review_file.parent.mkdir(parents=True)
    review_bytes = (
        "Synthetic engineering review authority for evaluator testing.\n"
        f"reviewed_source_commit: {source_commit}\n"
        f"source_tree: {source_tree}\n"
    ).encode("utf-8")
    review_file.write_bytes(review_bytes)
    _git(repo, "add", review_path)
    _git(repo, "commit", "-q", "-m", "synthetic review authority")
    review_commit = _git(repo, "rev-parse", "HEAD^{commit}")
    review_tree = _git(repo, "rev-parse", "HEAD^{tree}")
    blob = _git(repo, "rev-parse", f"{review_commit}:{review_path}")
    repository = "https://git.example.invalid/group/reviewed-source.git"
    contract = {
        "path": review_path,
        "reviewed_source_commit": source_commit,
        "source_tree": source_tree,
        "review_commit": review_commit,
        "review_tree": review_tree,
        "review_blob": blob,
        "sha256": hashlib.sha256(review_bytes).hexdigest(),
        "size_bytes": len(review_bytes),
    }
    receipt = evaluator._verify_engineering_review_binding(
        repo,
        expected_repository=repository,
        supplied_repository=repository,
        expected_contract=contract,
        reviewed_source_commit=source_commit,
        candidate_tree=source_tree,
        supplied_authority=review_path,
    )
    assert receipt == {
        "candidate_repository": repository,
        "path": review_path,
        "reviewed_source_commit": source_commit,
        "source_tree": source_tree,
        "review_commit": review_commit,
        "review_tree": review_tree,
        "git_blob": blob,
        "sha256": hashlib.sha256(review_bytes).hexdigest(),
        "size_bytes": len(review_bytes),
        "bytes_read_from_independent_review_git_commit": True,
        "review_body_binds_candidate_source": True,
    }
    bad_calls = (
        {"supplied_repository": repository + "/wrong"},
        {"supplied_authority": "review/wrong.md"},
        {"expected_contract": {**contract, "reviewed_source_commit": "a" * 40}},
        {"expected_contract": {**contract, "source_tree": "b" * 40}},
        {"expected_contract": {**contract, "review_commit": "c" * 40}},
        {"expected_contract": {**contract, "review_tree": "d" * 40}},
        {"expected_contract": {**contract, "review_blob": "e" * 40}},
        {"expected_contract": {**contract, "sha256": "f" * 64}},
        {"expected_contract": {**contract, "size_bytes": len(review_bytes) + 1}},
    )
    base = {
        "expected_repository": repository,
        "supplied_repository": repository,
        "expected_contract": contract,
        "reviewed_source_commit": source_commit,
        "candidate_tree": source_tree,
        "supplied_authority": review_path,
    }
    for change in bad_calls:
        with pytest.raises(evaluator.EvaluationError):
            evaluator._verify_engineering_review_binding(
                repo, **{**base, **change}
            )

    review_file.write_text(
        "Synthetic review with an incorrect source binding.\n"
        + "reviewed_source_commit: " + "0" * 40 + "\n"
        + "source_tree: " + "1" * 40 + "\n",
        encoding="utf-8",
    )
    _git(repo, "add", review_path)
    _git(repo, "commit", "-q", "-m", "incorrect source binding")
    wrong_review_commit = _git(repo, "rev-parse", "HEAD^{commit}")
    wrong_review_tree = _git(repo, "rev-parse", "HEAD^{tree}")
    wrong_blob = _git(repo, "rev-parse", f"{wrong_review_commit}:{review_path}")
    wrong_bytes = review_file.read_bytes()
    wrong_contract = {
        **contract,
        "review_commit": wrong_review_commit,
        "review_tree": wrong_review_tree,
        "review_blob": wrong_blob,
        "sha256": hashlib.sha256(wrong_bytes).hexdigest(),
        "size_bytes": len(wrong_bytes),
    }
    with pytest.raises(evaluator.EvaluationError, match="source"):
        evaluator._verify_engineering_review_binding(
            repo,
            **{**base, "expected_contract": wrong_contract},
        )


@pytest.mark.parametrize(
    "unsafe",
    [
        {"repository": "https://git.example.invalid/p.git?private_token=secret"},
        {"repository": "https://git.example.invalid/p.git?PRIVATE_TOKEN=secret"},
        {"repository": "https://git.example.invalid/p.git?access_token=secret"},
        {"private_token": "secret"},
        {"access_token": "secret"},
        {"refresh_token": "secret"},
        {"client_secret": "secret"},
        {"authorization": "Bearer secret"},
        {"password": "secret"},
        {"repository": "https://user:secret@git.example.invalid/p.git"},
        {"nested": [{"repository": "https://git.example.invalid/p.git&private_token=secret"}]},
    ],
)
def test_ir08_common_credential_parameters_are_rejected_recursively(unsafe):
    evaluator = _load_module("quspin_unit_evaluator_fix_hygiene", TOOL_PATH)
    with pytest.raises(evaluator.EvaluationError, match="forbidden"):
        evaluator.validate_public_receipt_hygiene(unsafe)


def test_historical_blocked_repair_review_preserves_pre_repair_bindings():
    review = _load(REPAIR_REVIEW)
    assert _sha256(REPAIR_REVIEW) == (
        "5cf5815059b286b6d8ebed119273b24f67a3b5f1617dab928812c12ce896e46a"
    )
    assert review["review_decision_payload_sha256"] == _payload_sha256(
        review["review_decision_payload"]
    )
    bindings = {binding["role"]: binding for binding in review["source_bindings"]}
    assert bindings["benchmark_owned_versioned_public_adapter_under_review"] == {
        "path": "adapters/candidates/quspin_ad_v012.py",
        "role": "benchmark_owned_versioned_public_adapter_under_review",
        "sha256": "fbbfac4511dba6c89bd7e513f822d709ba96ee97bf2052932750fda4bc8f037c",
        "size_bytes": 14151,
    }
    assert bindings["formal_unit_evaluator_under_review"] == {
        "path": "tools/check_quspin_ad_v012_unit.py",
        "role": "formal_unit_evaluator_under_review",
        "sha256": "d15e6b008dfdf2f53e6ba898d7426fd395d8e2d67cbd35b61140a0174a9ae13f",
        "size_bytes": 164905,
    }
    assert _sha256(ADAPTER_PATH) != bindings[
        "benchmark_owned_versioned_public_adapter_under_review"
    ]["sha256"]
    assert _sha256(TOOL_PATH) != bindings["formal_unit_evaluator_under_review"][
        "sha256"
    ]
    assert review["review_decision_payload"]["decision"] == "BLOCKED"
    assert review["candidate_accessed"] is False
    assert review["candidate_repository_accessed"] is False
    assert review["candidate_artifact_accessed"] is False
    assert review["candidate_imported"] is False
    assert review["candidate_executed"] is False
