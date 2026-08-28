"""Candidate-free tests for the Q07 generic workflow runner."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import zipfile

import jsonschema
import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/check_quspin_q07_spatial_candidate_correctness.py"
SPEC = importlib.util.spec_from_file_location("q07_candidate_runner", RUNNER_PATH)
assert SPEC is not None and SPEC.loader is not None
RUNNER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RUNNER
SPEC.loader.exec_module(RUNNER)


def test_contract_schema_and_authority_bytes() -> None:
    contract_path = ROOT / RUNNER.CONTRACT_PATH
    schema_path = ROOT / RUNNER.SCHEMA_PATH
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(contract)
    for binding in contract["authorities"].values():
        payload = (ROOT / binding["path"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == binding["sha256"]
        assert len(payload) == binding["size_bytes"]
    assert contract["candidate_independent"] is True
    assert contract["execution_policy"]["performance_trial_count"] == 0
    result_schema = json.loads(
        (ROOT / RUNNER.RESULT_SCHEMA_PATH).read_text(encoding="utf-8")
    )
    jsonschema.Draft202012Validator.check_schema(result_schema)


def test_result_schema_rejects_duplicate_case_mode_inventory() -> None:
    schema = json.loads(
        (ROOT / RUNNER.RESULT_SCHEMA_PATH).read_text(encoding="utf-8")
    )
    case_ids = (
        "q07-l16-p16-bounded",
        "q07-l100-p16-smooth",
        "q07-l100-p100-bondwise",
    )
    counts = {
        "OperatorFamily": 1,
        "OperatorFamily.matrix": 1,
        "eigensystem": 1,
    }
    records = []
    for case_id in case_ids:
        for mode in ("eager", "jit"):
            records.append(
                {
                    "case_id": case_id,
                    "execution_mode": mode,
                    "outcome": "pass",
                    "check_count": 1,
                    "failed_check_count": 0,
                    "failure_classifications": [],
                    "metrics": {},
                    "public_call_counts": counts,
                    "checks": [{}],
                }
            )
    instance = {
        "schema_version": "adbc-quspin-07-spatial-candidate-result-v1",
        "problem_id": "ADBC-QUSPIN-07",
        "workflow_id": "QUSPIN-WF-04",
        "evaluation_kind": "workflow_correctness_only",
        "outcome": "pass",
        "candidate_conclusion_available": True,
        "candidate": {
            "adapter_id": "test",
            "candidate_commit": "1" * 40,
            "candidate_tree": "2" * 40,
            "candidate_version": "test",
            "artifact_sha256": "3" * 64,
            "artifact_kind": "wheel",
            "executed_from_supplied_artifact": True,
            "source_checkout_used_for_execution": False,
        },
        "evaluated_case_count": 3,
        "required_execution_count": 6,
        "completed_execution_count": 6,
        "failed_execution_count": 0,
        "failure_classifications": [],
        "records": records,
        "public_call_counts": {name: 6 for name in counts},
        "candidate_accessed": True,
        "candidate_imported": True,
        "candidate_executed": True,
        "performance_measured": False,
        "performance_trial_count": 0,
        "duration_recorded": False,
        "recorded_at_utc": "2026-08-28T00:00:00Z",
        "benchmark_source_gate": {str(index): index for index in range(7)},
        "candidate_independent_contract": {
            "path": "benchmark/test.json",
            "sha256": "4" * 64,
            "size_bytes": 1,
        },
        "unit_prerequisite": {str(index): index for index in range(6)},
        "execution_environment": {str(index): index for index in range(5)},
        "candidate_array_archive": {
            "path": "evidence/result.npz",
            "sha256": "5" * 64,
            "size_bytes": 1,
            "manifest": {
                "schema_version": "q07-spatial-candidate-array-archive-v1",
                "compression": "zip-deflate",
                "array_count": 0,
                "arrays": {},
            },
        },
        "nonclaims": ["x" * 20, "y" * 20, "z" * 20],
    }
    validator = jsonschema.Draft202012Validator(schema)
    validator.validate(instance)
    instance["records"][1]["execution_mode"] = "eager"
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(instance)


def test_runner_import_does_not_import_candidate_package() -> None:
    import sys

    assert "quspin_ad" not in sys.modules
    source = RUNNER_PATH.read_text(encoding="utf-8")
    preflight = source.split("module = importlib.import_module", maxsplit=1)[0]
    assert "import quspin_ad" not in preflight


def _cli_arguments_with_authority_override(option: str, value: str) -> list[str]:
    arguments = [
        "--repository-root",
        str(ROOT),
        "--source-release-review",
        "unused/source-review.json",
        "--benchmark-commit",
        "0" * 40,
        "--benchmark-tree",
        "0" * 40,
        "--candidate-adapter-path",
        "unused/candidate-adapter.py",
        "--adapter-module",
        "unused.candidate_adapter",
        "--candidate-repo",
        "https://example.invalid/candidate.git",
        "--candidate-commit",
        "1" * 40,
        "--candidate-tree",
        "2" * 40,
        "--candidate-version",
        "test",
        "--artifact-path",
        "unused.whl",
        "--artifact-sha256",
        "3" * 64,
        "--unit-receipt",
        "unused/unit-receipt.json",
        "--unit-receipt-sha256",
        "4" * 64,
        "--unit-review",
        "unused/unit-review.json",
        "--unit-review-sha256",
        "5" * 64,
        "--output-receipt",
        "unused/result.json",
        "--output-archive",
        "unused/arrays.zip",
        "--execute-candidate-correctness",
        RUNNER.EXECUTION_ACKNOWLEDGEMENT,
        option,
        value,
    ]
    return arguments


def _assert_authority_override_precedes_output_processing(
    monkeypatch: pytest.MonkeyPatch,
    *,
    option: str,
    value: str,
    label: str,
) -> None:
    side_effects: list[str] = []

    def reject_output_processing(*args: object, **kwargs: object) -> None:
        side_effects.append("output")
        raise AssertionError("output path processing occurred before authority rejection")

    class RejectCandidateImport:
        @staticmethod
        def import_module(name: str) -> None:
            side_effects.append(f"candidate-import:{name}")
            raise AssertionError("Candidate import occurred before authority rejection")

    monkeypatch.setattr(RUNNER, "_pin_target", reject_output_processing)
    monkeypatch.setattr(RUNNER, "importlib", RejectCandidateImport())
    with pytest.raises(
        RUNNER.Q07RunnerError,
        match=rf"Q07 {label} CLI path differs from the reviewed authority",
    ):
        RUNNER.main(_cli_arguments_with_authority_override(option, value))
    assert side_effects == []


def test_cli_rejects_alternate_contract_before_output_processing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _assert_authority_override_precedes_output_processing(
        monkeypatch,
        option="--contract",
        value=RUNNER.SCHEMA_PATH,
        label="contract",
    )


def test_cli_rejects_alternate_schema_before_output_processing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _assert_authority_override_precedes_output_processing(
        monkeypatch,
        option="--schema",
        value=RUNNER.RESULT_SCHEMA_PATH,
        label="schema",
    )


def test_cli_rejects_alternate_result_schema_before_output_processing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _assert_authority_override_precedes_output_processing(
        monkeypatch,
        option="--result-schema",
        value=RUNNER.SCHEMA_PATH,
        label="result schema",
    )


def test_generic_unit_gate_accepts_complete_release_without_historical_receipt(
    tmp_path: Path,
) -> None:
    contract = json.loads((ROOT / RUNNER.CONTRACT_PATH).read_text(encoding="utf-8"))
    candidate_identity = {
        "commit": "1" * 40,
        "tree": "2" * 40,
        "version": "synthetic-test-only",
        "artifact_sha256": "3" * 64,
    }
    operations = [
        *contract["unit_gate"]["required_workflow_operations"],
        "future_public_operation",
    ]
    denominator = len(operations)
    formal_checks_per_operation = 2
    formal_check_count = denominator * formal_checks_per_operation
    receipt_payload = {
        "schema_version": "synthetic-unit-evaluation-receipt-v1",
        "outcome": "pass",
        "scientific_outcome": "pass",
        "interface_validation_outcome": "pass",
        "summary": {
            "operation_denominator": denominator,
            "operations_evaluated": denominator,
            "operations_passed": denominator,
            "operations_failed": 0,
            "no_omissions": True,
        },
        "execution": {
            "formal_result_check_count": formal_check_count,
            "formal_result_check_denominator": formal_check_count,
            "formal_result_check_manifest_complete": True,
            "performance_timing_performed": False,
            "performance_trial_count": 0,
            "check_count": formal_check_count,
            "required_evidence_count": denominator,
            "candidate_public_operations_called": denominator,
        },
        "interface_outcomes": [
            {
                "operation": operation,
                "outcome": "pass",
                "failed_checks": [],
                "requirement_count": 1,
                "requirements_passed": 1,
                "formal_result_check_count": formal_checks_per_operation,
                "required_check_count": 1,
                "check_count": formal_checks_per_operation,
            }
            for operation in operations
        ],
        "candidate": {
            "commit": candidate_identity["commit"],
            "tree": candidate_identity["tree"],
            "version": candidate_identity["version"],
            "artifacts": [
                {
                    "executed_package": True,
                    "sha256": candidate_identity["artifact_sha256"],
                }
            ],
        },
        "environment": {
            "dependencies": {
                "python": "test",
                "numpy": "test",
                "scipy": "test",
                "jax": "test",
                "jaxlib": "test",
                "quspin": "test",
                "quspin-ad": candidate_identity["version"],
            },
            "jax_enable_x64": True,
        },
    }
    receipt = tmp_path / "unit-receipt.json"
    receipt.write_text(json.dumps(receipt_payload), encoding="utf-8")
    receipt_sha256 = hashlib.sha256(receipt.read_bytes()).hexdigest()
    review_payload = {
        "schema_version": contract["unit_gate"]["review_schema_version"],
        "decision": "PASS",
        "candidate_artifact_identity_verified": True,
        "receipt_roundtrip_reaggregation_passed": True,
        "performance_measured": False,
        "performance_trial_count": 0,
        "formal_receipt": {
            "path": receipt.name,
            "sha256": receipt_sha256,
            "size_bytes": receipt.stat().st_size,
        },
        "candidate": {
            "commit": candidate_identity["commit"],
            "tree": candidate_identity["tree"],
            "version": candidate_identity["version"],
            "wheel_sha256": candidate_identity["artifact_sha256"],
        },
        "recomputed": {
            "outcome": "pass",
            "scientific_outcome": "pass",
            "interface_validation_outcome": "pass",
            "operation_denominator": denominator,
            "operations_evaluated": denominator,
            "operations_passed": denominator,
            "operations_failed": 0,
            "formal_check_denominator": formal_check_count,
            "actual_check_count": formal_check_count,
            "missing_check_count": 0,
            "unknown_check_count": 0,
            "duplicate_check_count": 0,
            "all_case_outcomes_pass": True,
            "all_formal_checks_pass": True,
            "all_interface_outcomes_pass": True,
            "candidate_public_operation_call_count": denominator,
        },
    }
    review = tmp_path / "unit-review.json"
    review.write_text(json.dumps(review_payload), encoding="utf-8")
    review_sha256 = hashlib.sha256(review.read_bytes()).hexdigest()
    result = RUNNER._verify_unit_prerequisite(
        tmp_path,
        contract,
        unit_receipt_path=receipt,
        unit_receipt_sha256=receipt_sha256,
        unit_review_path=review,
        unit_review_sha256=review_sha256,
        candidate_identity=candidate_identity,
    )
    assert result["operation_result"] == f"{denominator}/{denominator}"
    assert result["formal_check_result"] == (
        f"{formal_check_count}/{formal_check_count}"
    )
    assert result["required_workflow_operations"] == list(
        contract["unit_gate"]["required_workflow_operations"]
    )


def test_archive_is_deterministic_and_preserves_scalars_and_nonfinite_values() -> None:
    arrays = {
        "case.eager.objective": np.asarray(1.25, dtype=np.float64),
        "case.eager.gradient": np.asarray([1.0, np.nan], dtype=np.float64),
        "case.eager.curve": np.asarray([0.1, 0.2], dtype=np.float64),
    }
    first_bytes, first_manifest = RUNNER._build_archive(arrays)
    second_bytes, second_manifest = RUNNER._build_archive(arrays)
    assert first_bytes == second_bytes
    assert first_manifest == second_manifest
    scalar = first_manifest["arrays"]["case.eager.objective"]
    assert scalar["shape"] == []
    assert scalar["element_count"] == 1
    assert scalar["finite"] is True
    assert first_manifest["arrays"]["case.eager.gradient"]["finite"] is False
    RUNNER._validate_archive(first_bytes, first_manifest)


def test_archive_rejects_manifest_or_member_replacement() -> None:
    arrays = {"case.eager.objective": np.asarray(1.25, dtype=np.float64)}
    archive_bytes, manifest = RUNNER._build_archive(arrays)
    changed = json.loads(json.dumps(manifest))
    changed["arrays"]["case.eager.objective"]["shape"] = [1]
    with pytest.raises(RUNNER.Q07RunnerError):
        RUNNER._validate_archive(archive_bytes, changed)

    source = zipfile.ZipFile(io.BytesIO(archive_bytes))
    output = io.BytesIO()
    with source, zipfile.ZipFile(output, "w") as destination:
        for info in source.infolist():
            payload = source.read(info.filename)
            if info.filename.endswith(".npy"):
                payload = payload[:-1] + bytes([payload[-1] ^ 1])
            destination.writestr(info, payload)
    with pytest.raises((RUNNER.Q07RunnerError, ValueError, OSError)):
        RUNNER._validate_archive(output.getvalue(), manifest)


def test_pinned_output_writes_exact_bytes_and_refuses_existing_file(tmp_path: Path) -> None:
    output = tmp_path / "evidence"
    output.mkdir()
    target = RUNNER._pin_target(
        tmp_path, "evidence/result.json", label="test receipt"
    )
    try:
        target.write_exclusive(b"{\"ok\":true}\n")
        assert (output / "result.json").read_bytes() == b"{\"ok\":true}\n"
        with pytest.raises(FileExistsError):
            target.write_exclusive(b"replacement")
    finally:
        target.close()


def test_pinned_output_rejects_parent_identity_replacement(tmp_path: Path) -> None:
    output = tmp_path / "evidence"
    output.mkdir()
    target = RUNNER._pin_target(
        tmp_path, "evidence/result.json", label="test receipt"
    )
    moved = tmp_path / "old-evidence"
    try:
        output.rename(moved)
        output.mkdir()
        with pytest.raises(RUNNER.Q07RunnerError, match="identity changed"):
            target.revalidate()
    finally:
        target.close()


def test_pinned_output_rejects_symbolic_link_parent(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real, target_is_directory=True)
    with pytest.raises(RUNNER.Q07RunnerError, match="symbolic link"):
        RUNNER._pin_target(tmp_path, "link/result.json", label="test receipt")


def test_strict_json_rejects_nonfinite_tokens(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"value": NaN}', encoding="utf-8")
    with pytest.raises(RUNNER.Q07RunnerError):
        RUNNER._load_json(path)


def test_public_receipt_hygiene_rejects_local_paths() -> None:
    with pytest.raises(Exception):
        RUNNER.validate_public_receipt_hygiene({"path": "/home/private/result"})


def test_runner_binds_only_neutral_sources_and_merged_public_unit_protocol() -> None:
    assert "candidate_public_adapter" not in RUNNER.SOURCE_PATHS
    assert all("candidates/" not in path for path in RUNNER.SOURCE_PATHS.values())
    public_unit_path = ROOT / RUNNER.SOURCE_PATHS["candidate_public_unit_protocol"]
    assert public_unit_path == ROOT / "adapters/quspin_public_unit.py"
    assert public_unit_path.is_file()
    assert RUNNER.SOURCE_PATHS["independent_site_hamiltonian"] == (
        "src/ad_shadows_bench/quspin_workflow_07_independent.py"
    )


def test_runner_has_no_timing_api() -> None:
    source = RUNNER_PATH.read_text(encoding="utf-8")
    assert "perf_counter" not in source
    assert "timeit" not in source
    assert "process_time" not in source
    assert "performance_measured" in source
