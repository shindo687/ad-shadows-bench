from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "evidence/inputs/adbc-quspin-18-spectral-inverse-v1/target-manifest.json"
)
PROBE = ROOT / "evidence/probes/adbc-quspin-18-spectral-inverse-v1"
ARCHIVE = PROBE / "artifacts/l4-p3-numeric-reference.npz"
SUMMARY = PROBE / "numeric-reference-summary.json"
CROSSCHECK = PROBE / "host-independent-crosscheck.json"
DOMAIN_AUDIT = PROBE / "parameter-domain-audit.json"
FINITE_DIFFERENCE = PROBE / "finite-difference-calibration.json"
MUTATIONS = PROBE / "negative-mutations.json"
REFERENCE_MODULE = (
    ROOT / "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py"
)
BUILDER = ROOT / "tools/build_adbc_quspin_18_spectral_inverse_reference.py"
CHECKER = ROOT / "tools/check_adbc_quspin_18_spectral_inverse_reference.py"
FORMAL_CALLER = ROOT / "tools/run_adbc_quspin_18_spectral_inverse_check.py"
AUTHORIZATION = (
    ROOT / "benchmark/adbc-quspin-18-spectral-inverse-authority-v1.json"
)

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import build_adbc_quspin_18_spectral_inverse_reference as q18_builder  # noqa: E402
import check_adbc_quspin_18_spectral_inverse_reference as q18_checker  # noqa: E402
import run_adbc_quspin_18_spectral_inverse_check as q18_caller  # noqa: E402
from ad_shadows_bench.quspin_q18_spectral_inverse_reference import (  # noqa: E402
    projector_weight,
    sector_operators,
)
from check_adbc_quspin_18_spectral_inverse_reference import (  # noqa: E402
    compare_to_reference,
    run_negative_mutations,
    validate_internal_science,
)


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _arrays() -> dict[str, np.ndarray]:
    with np.load(ARCHIVE, allow_pickle=False) as archive:
        return {name: np.asarray(archive[name]) for name in archive.files}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _authority_fixture(tmp_path: Path) -> dict:
    root = tmp_path / "repository"
    paths = {
        name: root / relative
        for name, relative in q18_checker.AUTHORITY_RELATIVE_PATHS.items()
    }
    for path in paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    paths["specification"].write_bytes(
        (ROOT / q18_checker.AUTHORITY_RELATIVE_PATHS["specification"]).read_bytes()
    )
    paths["reference_module"].write_bytes(b"frozen reference module\n")
    paths["builder"].write_bytes(b"frozen builder\n")
    paths["checker"].write_bytes(b"frozen checker\n")
    paths["reference"].write_bytes(b"small frozen reference identity fixture\n")

    manifest = copy.deepcopy(_json(MANIFEST))
    manifest["source_specification"]["path"] = (
        q18_checker.AUTHORITY_RELATIVE_PATHS["specification"]
    )
    manifest["source_specification"]["sha256"] = _sha256(
        paths["specification"]
    )
    _write_json(paths["manifest"], manifest)

    calibration = copy.deepcopy(_json(FINITE_DIFFERENCE))
    _write_json(paths["finite_difference_calibration"], calibration)

    summary = copy.deepcopy(_json(SUMMARY))
    summary["finite_difference"] = calibration
    for binding, source in {
        "archive": "reference",
        "manifest": "manifest",
        "specification": "specification",
        "finite_difference_calibration": "finite_difference_calibration",
        "reference_module": "reference_module",
        "builder": "builder",
        "checker": "checker",
    }.items():
        summary["bindings"][binding] = {
            "path": q18_checker.AUTHORITY_RELATIVE_PATHS[source],
            "sha256": _sha256(paths[source]),
        }
    _write_json(paths["summary"], summary)

    observed = root / "external-observed.npz"
    observed.write_bytes(b"small external observed fixture\n")
    expected = {
        name: _sha256(paths[name])
        for name in q18_checker.CALLER_PINNED_AUTHORITY_NAMES
    }
    return {
        "root": root,
        "paths": paths,
        "observed": observed,
        "expected": expected,
        "manifest": manifest,
        "summary": summary,
        "calibration": calibration,
    }


def _gate_kwargs(fixture: dict) -> dict:
    paths = fixture["paths"]
    return {
        "observed_path": fixture["observed"],
        "reference_path": paths["reference"],
        "manifest_path": paths["manifest"],
        "summary_path": paths["summary"],
        "specification_path": paths["specification"],
        "calibration_path": paths["finite_difference_calibration"],
        "expected_sha256": dict(fixture["expected"]),
        "mode": q18_checker.EXTERNAL_OBSERVED_MODE,
        "acknowledgement": None,
        "repository_root": fixture["root"],
        "reference_module_path": paths["reference_module"],
        "builder_path": paths["builder"],
        "checker_path": paths["checker"],
    }


def test_builder_and_checker_terminal_summaries_serialize_numpy_nested_values() -> None:
    builder_summary = {
        "readiness": {
            "numeric_reference_constructed": np.bool_(True),
            "independent_numeric_review": "pending",
        },
        "scientific_counts": {
            "cluster_count": np.int64(2220),
            "minimum_gap_meV": np.float64(0.001845388488606936),
        },
        "selected_steps": np.asarray([0.00625] * 4, dtype=np.float64),
    }
    checker_summary = {
        "internal_science": {
            "passed": np.bool_(True),
            "checks": [{"passed": np.bool_(True)}],
        },
        "reference_comparison": {
            "maximum_abs_difference": np.float64(0.0),
            "missing": np.asarray([], dtype="<U1"),
        },
        "passed": np.bool_(True),
    }
    decoded_builder = json.loads(q18_builder._json_text(builder_summary))
    decoded_checker = json.loads(q18_checker._json_text(checker_summary, indent=2))
    assert decoded_builder["readiness"]["numeric_reference_constructed"] is True
    assert decoded_builder["scientific_counts"]["cluster_count"] == 2220
    assert decoded_builder["selected_steps"] == [0.00625] * 4
    assert decoded_checker["internal_science"]["passed"] is True
    assert decoded_checker["internal_science"]["checks"][0]["passed"] is True
    assert decoded_checker["reference_comparison"]["missing"] == []


def test_final_summary_shapes_pass_both_terminal_serializers() -> None:
    builder_summary = {
        "schema": "adbc-quspin-18-spectral-inverse-numeric-reference-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "bindings": {
            "archive": {"path": "reference.npz", "sha256": "0" * 64},
            "manifest": {"path": "manifest.json", "sha256": "1" * 64},
        },
        "readiness": {
            "numeric_reference_constructed": np.bool_(True),
            "independent_numeric_review": "pending",
            "performance_release_ready": np.bool_(False),
        },
        "scientific_counts": {"all_cluster_count": np.int64(2220)},
        "target_science": {
            "target_ground_gap_meV": np.float64(0.011537539809370667)
        },
        "internal_science_checks": {
            "passed": np.bool_(True),
            "checks": {"all_numeric_arrays_finite": {"passed": np.bool_(True)}},
        },
    }
    checker_summary = {
        "schema": "adbc-quspin-18-spectral-inverse-check-v1",
        "problem_id": builder_summary["problem_id"],
        "candidate_accessed": np.bool_(False),
        "observed": builder_summary["bindings"]["archive"],
        "reference": builder_summary["bindings"]["archive"],
        "manifest": builder_summary["bindings"]["manifest"],
        "internal_science": builder_summary["internal_science_checks"],
        "reference_comparison": {
            "passed": np.bool_(True),
            "missing": np.asarray([], dtype="<U1"),
            "forbidden": np.asarray([], dtype="<U1"),
            "arrays": {},
        },
        "passed": np.bool_(True),
        "formal_performance_measurement_count": np.int64(0),
    }
    decoded_builder = json.loads(q18_builder._json_text(builder_summary))
    decoded_checker = json.loads(q18_checker._json_text(checker_summary, indent=2))
    assert decoded_builder["readiness"]["numeric_reference_constructed"] is True
    assert decoded_builder["scientific_counts"]["all_cluster_count"] == 2220
    assert decoded_checker["candidate_accessed"] is False
    assert decoded_checker["passed"] is True
    assert decoded_checker["formal_performance_measurement_count"] == 0


def test_checker_failure_differences_are_finite_and_machine_readable() -> None:
    shape = q18_checker._maximum_difference(np.zeros(2), np.zeros(3))
    nan = q18_checker._maximum_difference(
        np.asarray([np.nan]), np.asarray([0.0])
    )
    infinity = q18_checker._maximum_difference(
        np.asarray([np.inf]), np.asarray([0.0])
    )
    assert shape.status == "shape_mismatch"
    assert nan.status == "nonfinite_input"
    assert infinity.status == "nonfinite_input"
    assert np.isfinite(float(shape))
    assert np.isfinite(float(nan))
    assert np.isfinite(float(infinity))
    reference = {"value": np.zeros(2, dtype=np.float64)}
    shape_comparison = compare_to_reference(
        {"value": np.zeros(3, dtype=np.float64)}, reference, {"value": 0.0}
    )
    nan_comparison = compare_to_reference(
        {"value": np.asarray([np.nan, 0.0])}, reference, {"value": 0.0}
    )
    assert shape_comparison["arrays"]["value"]["difference_status"] == (
        "shape_mismatch"
    )
    assert nan_comparison["arrays"]["value"]["difference_status"] == (
        "nonfinite_input"
    )
    assert shape_comparison["arrays"]["value"][
        "maximum_abs_difference_defined"
    ] is False
    failure_summary = {
        "passed": np.bool_(False),
        "shape": shape_comparison,
        "nan": nan_comparison,
        "unexpected_nonfinite": [np.nan, np.inf, -np.inf],
    }
    encoded = q18_checker._json_text(failure_summary, indent=2)
    assert "NaN" not in encoded
    assert "Infinity" not in encoded
    decoded = json.loads(encoded)
    assert decoded["unexpected_nonfinite"] == [
        {"kind": "nan", "numeric_status": "nonfinite"},
        {"kind": "positive_infinity", "numeric_status": "nonfinite"},
        {"kind": "negative_infinity", "numeric_status": "nonfinite"},
    ]


def test_builder_atomic_JSON_writer_cleans_temporary_file(tmp_path: Path) -> None:
    output = tmp_path / "nested" / "summary.json"
    q18_builder._write_json_atomic(
        output,
        {
            "passed": np.bool_(True),
            "count": np.int64(18),
            "values": np.asarray([0.101, np.inf]),
        },
    )
    decoded = json.loads(output.read_text(encoding="utf-8"))
    assert decoded["passed"] is True
    assert decoded["count"] == 18
    assert decoded["values"][1] == {
        "kind": "positive_infinity",
        "numeric_status": "nonfinite",
    }
    assert not output.with_name(output.name + ".partial").exists()

    class Unsupported:
        pass

    previous = output.read_bytes()
    try:
        q18_builder._write_json_atomic(output, {"unsupported": Unsupported()})
    except TypeError:
        pass
    else:
        raise AssertionError("unsupported JSON value unexpectedly serialized")
    assert output.read_bytes() == previous
    assert not output.with_name(output.name + ".partial").exists()


def test_builder_public_output_paths_never_publish_machine_absolute_paths(
    tmp_path: Path,
) -> None:
    repository_output = PROBE / "finite-difference-calibration.json"
    external_output = tmp_path / "private-machine" / "reference-output.npz"
    assert q18_builder._public_output_path(repository_output) == str(
        repository_output.relative_to(ROOT)
    )
    assert q18_builder._public_output_path(external_output) == (
        "reference-output.npz"
    )
    encoded = q18_builder._json_text(
        {
            "archive": q18_builder._public_output_path(external_output),
            "calibration": q18_builder._public_output_path(
                external_output.with_name("calibration.json")
            ),
        }
    )
    assert str(tmp_path) not in encoded
    assert "/home/" not in encoded
    assert "/mnt/" not in encoded
    assert "/tmp/" not in encoded


def test_checker_identity_migration_changes_only_that_NPZ_scalar(
    tmp_path: Path,
) -> None:
    archive = tmp_path / "reference.npz"
    old_checker = "1" * 64
    new_checker = "2" * 64
    q18_builder._write_deterministic_npz(
        archive,
        {
            "checker_sha256": np.asarray(old_checker),
            "scientific_float": np.asarray([0.101, 0.021], dtype=np.float64),
            "scientific_integer": np.asarray([18, 2220], dtype=np.int32),
        },
    )
    old_archive = _sha256(archive)
    with np.load(archive, allow_pickle=False) as before_file:
        before = {
            name: np.asarray(before_file[name]) for name in before_file.files
        }
    receipt = q18_builder.migrate_reference_checker_identity(
        archive,
        expected_archive_sha256=old_archive,
        expected_old_checker_sha256=old_checker,
        new_checker_sha256=new_checker,
    )
    with np.load(archive, allow_pickle=False) as after_file:
        after = {name: np.asarray(after_file[name]) for name in after_file.files}
    assert receipt["old_archive_sha256"] == old_archive
    assert receipt["new_archive_sha256"] == _sha256(archive)
    assert receipt["non_checker_array_count"] == 2
    assert receipt["non_checker_arrays_unchanged"] is True
    assert receipt["scientific_expected_values_changed"] is False
    assert receipt["comparison_windows_changed"] is False
    assert after["checker_sha256"].item() == new_checker
    assert after["checker_sha256"].dtype == before["checker_sha256"].dtype
    for name in ("scientific_float", "scientific_integer"):
        assert after[name].dtype == before[name].dtype
        assert after[name].shape == before[name].shape
        assert after[name].tobytes() == before[name].tobytes()


def test_authority_gate_passes_without_loading_scientific_arrays(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    result = q18_checker.validate_authority_gate(**_gate_kwargs(fixture))
    assert result["passed"] is True
    assert result["observed_scientific_arrays_loaded_during_gate"] is False
    assert result["mode"] == q18_checker.EXTERNAL_OBSERVED_MODE
    assert result["release_review_eligible"] is False
    assert result["external_result_comparison"] is True
    assert result["self_check_not_a_release_review"] is False
    public = q18_checker._public_authority_record(result)
    encoded = q18_checker._json_text(public)
    assert str(fixture["root"]) not in encoded
    assert "/home/" not in encoded
    assert "/mnt/" not in encoded
    assert "/tmp/" not in encoded


def test_authority_gate_rejects_tampered_summary_archive_binding(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    summary = copy.deepcopy(fixture["summary"])
    summary["bindings"]["archive"]["sha256"] = "0" * 64
    _write_json(fixture["paths"]["summary"], summary)
    kwargs = _gate_kwargs(fixture)
    # Even if a caller incorrectly pins the tampered summary itself, its
    # archive cross-binding cannot become the reference authority.
    kwargs["expected_sha256"]["summary"] = _sha256(
        fixture["paths"]["summary"]
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "summary_cross_file_binding_mismatch"
    assert caught.value.details["binding"] == "archive"


def test_authority_gate_rejects_manifest_candidate_boundary_tamper(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    manifest = copy.deepcopy(fixture["manifest"])
    manifest["candidate_accessed"] = True
    manifest["status"]["candidate_access_count"] = 1
    _write_json(fixture["paths"]["manifest"], manifest)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"]["manifest"] = _sha256(
        fixture["paths"]["manifest"]
    )
    summary = copy.deepcopy(fixture["summary"])
    summary["bindings"]["manifest"]["sha256"] = kwargs["expected_sha256"][
        "manifest"
    ]
    _write_json(fixture["paths"]["summary"], summary)
    kwargs["expected_sha256"]["summary"] = _sha256(
        fixture["paths"]["summary"]
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_boundary_mismatch"
    assert caught.value.details["field"] == "candidate_accessed"


def test_external_mode_rejects_reference_as_its_own_observed_result(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    kwargs = _gate_kwargs(fixture)
    kwargs["observed_path"] = fixture["paths"]["reference"]
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "external_observed_is_frozen_reference"


def test_external_mode_rejects_byte_identical_reference_copy(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    copied = fixture["root"] / "external-reference-copy.npz"
    copied.write_bytes(fixture["paths"]["reference"].read_bytes())
    assert not copied.samefile(fixture["paths"]["reference"])
    assert _sha256(copied) == _sha256(fixture["paths"]["reference"])
    kwargs = _gate_kwargs(fixture)
    kwargs["observed_path"] = copied
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == (
        "external_observed_matches_frozen_reference_sha256"
    )


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("candidate_accessed", 0),
        ("candidate_call_count", False),
    ],
)
def test_summary_boundary_requires_exact_JSON_type(
    tmp_path: Path, field: str, replacement: object
) -> None:
    fixture = _authority_fixture(tmp_path)
    summary = copy.deepcopy(fixture["summary"])
    summary[field] = replacement
    _write_json(fixture["paths"]["summary"], summary)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"]["summary"] = _sha256(
        fixture["paths"]["summary"]
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_boundary_mismatch"
    assert caught.value.details["field"] == field
    assert caught.value.details["actual_type"] != caught.value.details[
        "expected_type"
    ]


def test_calibration_boundary_requires_exact_JSON_boolean_type(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    calibration = copy.deepcopy(fixture["calibration"])
    calibration["candidate_accessed"] = 0
    _write_json(fixture["paths"]["finite_difference_calibration"], calibration)
    calibration_sha256 = _sha256(
        fixture["paths"]["finite_difference_calibration"]
    )
    summary = copy.deepcopy(fixture["summary"])
    summary["finite_difference"] = calibration
    summary["bindings"]["finite_difference_calibration"][
        "sha256"
    ] = calibration_sha256
    _write_json(fixture["paths"]["summary"], summary)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"][
        "finite_difference_calibration"
    ] = calibration_sha256
    kwargs["expected_sha256"]["summary"] = _sha256(
        fixture["paths"]["summary"]
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_boundary_mismatch"
    assert caught.value.details["field"] == "candidate_accessed"
    assert caught.value.details["actual_type"] == "int"
    assert caught.value.details["expected_type"] == "bool"


def test_reference_identity_rejects_integer_zero_for_boolean_false() -> None:
    bindings = {
        "manifest": "1" * 64,
        "specification": "2" * 64,
        "reference_module": "3" * 64,
        "checker": "4" * 64,
    }
    authority = {"verified_cross_file_bindings": bindings}
    reference = {
        "problem_id": np.asarray("ADBC-QUSPIN-18"),
        "workflow_id": np.asarray("QUSPIN-WF-15-SPECTRAL-INVERSE"),
        "candidate_accessed": np.asarray(0, dtype=np.int8),
        "candidate_call_count": np.asarray(0, dtype=np.int32),
        "formal_performance_measurement_count": np.asarray(0, dtype=np.int32),
        "formal_scaling_registration_count": np.asarray(0, dtype=np.int32),
        "manifest_sha256": np.asarray(bindings["manifest"]),
        "specification_sha256": np.asarray(bindings["specification"]),
        "reference_module_sha256": np.asarray(bindings["reference_module"]),
        "checker_sha256": np.asarray(bindings["checker"]),
    }
    result = q18_checker.validate_reference_identity_metadata(
        reference, authority
    )
    assert result["passed"] is False
    row = result["fields"]["candidate_accessed"]
    assert row["status"] == "identity_field_dtype_mismatch"
    assert row["expected_dtype"] == "|b1"
    assert row["actual_dtype"] == "|i1"


def test_stable_snapshot_parses_the_hashed_bytes_after_path_replacement(
    tmp_path: Path,
) -> None:
    path = tmp_path / "authority.json"
    original = b'{"value": 1}\n'
    replacement = b'{"value": 2}\n'
    path.write_bytes(original)
    snapshot = q18_checker._read_stable_regular_file(path, role="test")
    path.write_bytes(replacement)
    assert snapshot.sha256 == hashlib.sha256(original).hexdigest()
    assert q18_checker._load_json_bytes(snapshot.data) == {"value": 1}


def test_authority_gate_does_not_reopen_summary_after_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture = _authority_fixture(tmp_path)
    original_reader = q18_checker._read_stable_regular_file

    def replace_after_read(path: Path, *, role: str) -> q18_checker.FileSnapshot:
        snapshot = original_reader(path, role=role)
        if role == "authority:summary":
            path.write_bytes(b'{"invalid_after_snapshot": true}\n')
        return snapshot

    monkeypatch.setattr(
        q18_checker, "_read_stable_regular_file", replace_after_read
    )
    result = q18_checker.validate_authority_gate(**_gate_kwargs(fixture))
    assert result["passed"] is True
    assert result["_summary_document"] == fixture["summary"]


def test_stable_snapshot_rejects_change_during_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "changing.bin"
    path.write_bytes(b"stable input")
    original_identity = q18_checker._stable_stat_identity
    call_count = 0

    def changed_second_identity(value: object) -> tuple[int, int, int, int, int]:
        nonlocal call_count
        call_count += 1
        identity = original_identity(value)
        if call_count == 2:
            return (*identity[:-1], identity[-1] + 1)
        return identity

    monkeypatch.setattr(
        q18_checker, "_stable_stat_identity", changed_second_identity
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker._read_stable_regular_file(path, role="test")
    assert caught.value.code == "unstable_file_snapshot"


def test_stable_snapshot_rejects_symbolic_link_and_directory(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target.bin"
    target.write_bytes(b"target")
    link = tmp_path / "link.bin"
    link.symlink_to(target)
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker._read_stable_regular_file(link, role="test-link")
    assert caught.value.code == "symbolic_link_forbidden"
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker._read_stable_regular_file(tmp_path, role="test-directory")
    assert caught.value.code == "non_regular_file_forbidden"


def test_bad_authority_digest_is_rejected_before_observed_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture = _authority_fixture(tmp_path)
    roles: list[str] = []
    original_reader = q18_checker._read_stable_regular_file

    def tracking_reader(path: Path, *, role: str) -> q18_checker.FileSnapshot:
        roles.append(role)
        return original_reader(path, role=role)

    monkeypatch.setattr(q18_checker, "_read_stable_regular_file", tracking_reader)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"]["summary"] = "0" * 64
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_sha256_mismatch"
    assert "observed_result" not in roles


def test_formal_authorization_digest_and_all_fixed_bindings_are_current() -> None:
    authorization = _json(AUTHORIZATION)
    assert _sha256(AUTHORIZATION) == q18_caller.EXPECTED_AUTHORIZATION_SHA256
    assert authorization["boundary"] == {
        "candidate_accessed": False,
        "candidate_call_count": 0,
        "formal_performance_measurement_count": 0,
        "formal_scaling_registration_count": 0,
        "registered_execution_scale": "L4_P3",
    }
    for name, relative_path in q18_caller.AUTHORITY_RELATIVE_PATHS.items():
        entry = authorization["authorities"][name]
        assert entry["path"] == relative_path
        assert entry["sha256"] == _sha256(ROOT / relative_path)
    for name, relative_path in q18_caller.EXECUTION_RELATIVE_PATHS.items():
        entry = authorization["execution_bindings"][name]
        assert entry["path"] == relative_path
        assert entry["sha256"] == _sha256(ROOT / relative_path)
        assert entry["executed_by_caller"] is (
            name in {"checker", "reference_module"}
        )


def test_formal_caller_does_not_derive_expected_authority_hashes() -> None:
    tree = ast.parse(FORMAL_CALLER.read_text(encoding="utf-8"))
    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    argument_builder = functions["_checker_arguments"]
    called_names = {
        node.func.id
        for node in ast.walk(argument_builder)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    called_attributes = {
        node.func.attr
        for node in ast.walk(argument_builder)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "_read_stable_regular_file" not in called_names
    assert "sha256" not in called_attributes
    source = FORMAL_CALLER.read_text(encoding="utf-8")
    assert '"--authorization"' not in source
    assert (
        "expected_authority_sha256_values_are_not_derived_from_target_files"
        in source
    )


def test_formal_authorization_tamper_and_symbolic_link_fail_closed(
    tmp_path: Path,
) -> None:
    root = tmp_path / "repository"
    authorization_path = root / q18_caller.AUTHORIZATION_RELATIVE_PATH
    authorization_path.parent.mkdir(parents=True)
    tampered = bytearray(AUTHORIZATION.read_bytes())
    tampered[-2] = ord(" ")
    authorization_path.write_bytes(bytes(tampered))
    with pytest.raises(q18_caller.ContractError) as caught:
        q18_caller.load_authorization(repository_root=root)
    assert caught.value.code == "authorization_contract_sha256_mismatch"

    authorization_path.unlink()
    authorization_path.symlink_to(AUTHORIZATION)
    with pytest.raises(q18_caller.ContractError) as caught:
        q18_caller.load_authorization(repository_root=root)
    assert caught.value.code == "symbolic_link_forbidden"


def test_formal_caller_snapshot_hash_and_parse_share_the_same_open_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "authorization.json"
    original = b'{"version": 1}\n'
    path.write_bytes(original)
    snapshot = q18_caller._read_stable_regular_file(
        path, role="authorization-test"
    )
    path.write_bytes(b'{"version": 2}\n')
    assert snapshot.sha256 == hashlib.sha256(original).hexdigest()
    assert q18_caller._load_json_bytes(snapshot.data) == {"version": 1}

    original_identity = q18_caller._stable_stat_identity
    call_count = 0

    def changed_second_identity(value: object) -> tuple[int, int, int, int, int]:
        nonlocal call_count
        call_count += 1
        identity = original_identity(value)
        if call_count == 2:
            return (*identity[:-1], identity[-1] + 1)
        return identity

    monkeypatch.setattr(
        q18_caller, "_stable_stat_identity", changed_second_identity
    )
    with pytest.raises(q18_caller.ContractError) as caught:
        q18_caller._read_stable_regular_file(path, role="changing-test")
    assert caught.value.code == "unstable_file_snapshot"


def test_formal_caller_executes_verified_source_snapshots() -> None:
    reference_source = b"SNAPSHOT_SENTINEL = 18\n"
    checker_source = b"""\
import json
from ad_shadows_bench.quspin_q18_spectral_inverse_reference import SNAPSHOT_SENTINEL
print(json.dumps({
    "candidate_accessed": False,
    "formal_performance_measurement_count": 0,
    "passed": SNAPSHOT_SENTINEL == 18,
}, allow_nan=False))
raise SystemExit(0)
"""
    snapshots = {
        "reference_module": q18_caller.FileSnapshot(
            data=reference_source,
            sha256=hashlib.sha256(reference_source).hexdigest(),
            device=1,
            inode=1,
            size=len(reference_source),
        ),
        "checker": q18_caller.FileSnapshot(
            data=checker_source,
            sha256=hashlib.sha256(checker_source).hexdigest(),
            device=1,
            inode=2,
            size=len(checker_source),
        ),
    }
    arguments = q18_caller.argparse.Namespace(
        observed=Path("not-read-by-snapshot-test.npz"),
        mode=q18_caller.EXTERNAL_OBSERVED_MODE,
        acknowledgement=None,
    )
    exit_code, result = q18_caller._execute_verified_checker(
        _json(AUTHORIZATION), snapshots, arguments
    )
    assert exit_code == 0
    assert result["passed"] is True
    assert result["formal_caller"][
        "checker_executed_from_verified_byte_snapshot"
    ] is True
    assert result["formal_caller"][
        "reference_module_executed_from_verified_byte_snapshot"
    ] is True
    encoded = q18_caller._json_text(result)
    assert "/home/" not in encoded
    assert "/mnt/" not in encoded
    assert "/tmp/" not in encoded


def test_summary_window_inflation_cannot_replace_frozen_expected_summary(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    summary = copy.deepcopy(fixture["summary"])
    summary["candidate_independent_comparison_windows"][
        "domain_audit_ground_gaps_meV"
    ] = 1.0
    _write_json(fixture["paths"]["summary"], summary)
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**_gate_kwargs(fixture))
    assert caught.value.code == "authority_sha256_mismatch"
    assert caught.value.details["authority_name"] == "summary"


def test_wrong_caller_expected_summary_is_rejected(tmp_path: Path) -> None:
    fixture = _authority_fixture(tmp_path)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"]["summary"] = "0" * 64
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_sha256_mismatch"
    assert caught.value.details["authority_name"] == "summary"


def test_authority_path_rebinding_is_rejected_even_for_identical_bytes(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    rebound = fixture["root"] / "rebound-manifest.json"
    rebound.write_bytes(fixture["paths"]["manifest"].read_bytes())
    kwargs = _gate_kwargs(fixture)
    kwargs["manifest_path"] = rebound
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "authority_path_rebound"
    assert caught.value.details["authority_name"] == "manifest"


@pytest.mark.parametrize(
    "binding", ["checker", "builder", "finite_difference_calibration"]
)
def test_summary_code_and_calibration_binding_drift_is_rejected(
    tmp_path: Path, binding: str
) -> None:
    fixture = _authority_fixture(tmp_path)
    summary = copy.deepcopy(fixture["summary"])
    summary["bindings"][binding]["sha256"] = "0" * 64
    _write_json(fixture["paths"]["summary"], summary)
    kwargs = _gate_kwargs(fixture)
    kwargs["expected_sha256"]["summary"] = _sha256(
        fixture["paths"]["summary"]
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "summary_cross_file_binding_mismatch"
    assert caught.value.details["binding"] == binding


def test_calibration_content_drift_is_rejected_by_caller_pin(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    calibration = copy.deepcopy(fixture["calibration"])
    calibration["projector_receipt_family"]["jacobian_window"] = 1.0
    _write_json(fixture["paths"]["finite_difference_calibration"], calibration)
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**_gate_kwargs(fixture))
    assert caught.value.code == "authority_sha256_mismatch"
    assert caught.value.details["authority_name"] == (
        "finite_difference_calibration"
    )


def test_self_check_requires_exact_reference_and_explicit_nonrelease_acknowledgement(
    tmp_path: Path,
) -> None:
    fixture = _authority_fixture(tmp_path)
    kwargs = _gate_kwargs(fixture)
    kwargs.update(
        observed_path=fixture["paths"]["reference"],
        mode=q18_checker.FROZEN_REFERENCE_SELF_CHECK_MODE,
    )
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "missing_self_check_acknowledgement"

    kwargs["acknowledgement"] = q18_checker.SELF_CHECK_ACKNOWLEDGEMENT
    passed = q18_checker.validate_authority_gate(**kwargs)
    assert passed["release_review_eligible"] is False
    assert passed["self_check_not_a_release_review"] is True

    kwargs["observed_path"] = fixture["observed"]
    with pytest.raises(q18_checker.AuthorityGateError) as caught:
        q18_checker.validate_authority_gate(**kwargs)
    assert caught.value.code == "self_check_observed_is_not_frozen_reference"


def test_authority_failure_main_exits_two_as_strict_json_before_npz_load(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden_npz_load(payload: bytes) -> dict[str, np.ndarray]:
        raise AssertionError("NPZ bytes were parsed before authority passed")

    monkeypatch.setattr(q18_checker, "_load_npz_bytes", forbidden_npz_load)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(CHECKER),
            "--observed",
            str(ARCHIVE),
            "--mode",
            q18_checker.FROZEN_REFERENCE_SELF_CHECK_MODE,
            "--acknowledgement",
            q18_checker.SELF_CHECK_ACKNOWLEDGEMENT,
            "--expected-specification-sha256",
            _sha256(ROOT / q18_checker.DEFAULT_SPECIFICATION.relative_to(ROOT)),
            "--expected-manifest-sha256",
            _sha256(MANIFEST),
            "--expected-summary-sha256",
            "0" * 64,
            "--expected-finite-difference-calibration-sha256",
            _sha256(FINITE_DIFFERENCE),
            "--expected-reference-sha256",
            _json(SUMMARY)["bindings"]["archive"]["sha256"],
        ],
    )
    assert q18_checker.main() == 2
    raw = capsys.readouterr().out
    assert "NaN" not in raw
    assert "Infinity" not in raw
    decoded = json.loads(raw)
    assert decoded["phase"] == "authority_gate"
    assert decoded["authority_gate"]["passed"] is False
    assert decoded["authority_gate"]["observed_scientific_arrays_loaded"] is False
    assert "/home/" not in raw
    assert "/mnt/" not in raw
    assert "/tmp/" not in raw


def test_success_terminal_json_does_not_publish_process_local_paths(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    private_observed = Path("/mnt/private-host/result-output.npz")
    private_reference = Path("/home/private-user/reference.npz")
    observed_snapshot = q18_checker.FileSnapshot(
        path=private_observed,
        data=b"observed",
        sha256="3" * 64,
        device=1,
        inode=1,
        size=8,
    )
    reference_snapshot = q18_checker.FileSnapshot(
        path=private_reference,
        data=b"reference",
        sha256="4" * 64,
        device=2,
        inode=2,
        size=9,
    )
    authority = {
        "passed": True,
        "observed_scientific_arrays_loaded_during_gate": False,
        "mode": q18_checker.EXTERNAL_OBSERVED_MODE,
        "release_review_eligible": False,
        "external_result_comparison": True,
        "self_check_not_a_release_review": False,
        "caller_pinned_sha256": {"summary": "1" * 64},
        "verified_cross_file_bindings": {"archive": "2" * 64},
        "stable_snapshot_contract": {
            "same_open_bytes_used_for_sha256_and_parse": True,
            "symbolic_links_forbidden": True,
            "regular_files_required": True,
        },
        "_observed_snapshot": observed_snapshot,
        "_reference_snapshot": reference_snapshot,
        "_manifest_document": {},
        "_summary_document": {"candidate_independent_comparison_windows": {}},
    }
    monkeypatch.setattr(
        q18_checker, "validate_authority_gate", lambda **kwargs: authority
    )
    monkeypatch.setattr(q18_checker, "_load_npz_bytes", lambda payload: {})
    monkeypatch.setattr(
        q18_checker,
        "validate_reference_identity_metadata",
        lambda reference, authority: {
            "passed": True,
            "identity_field_count": 10,
            "candidate_accessed": False,
            "observed_scientific_arrays_loaded": False,
        },
    )
    monkeypatch.setattr(
        q18_checker,
        "validate_internal_science",
        lambda arrays, manifest: {"passed": True, "candidate_accessed": False},
    )
    monkeypatch.setattr(
        q18_checker,
        "compare_to_reference",
        lambda observed, reference, windows: {"passed": True, "arrays": {}},
    )
    monkeypatch.setattr(sys, "argv", [str(CHECKER), "--observed", "ignored.npz"])
    assert q18_checker.main() == 0
    raw = capsys.readouterr().out
    decoded = json.loads(raw)
    assert decoded["observed"]["file_name"] == "result-output.npz"
    assert decoded["reference"]["repository_relative_path"] == (
        q18_checker.AUTHORITY_RELATIVE_PATHS["reference"]
    )
    assert "/home/" not in raw
    assert "/mnt/" not in raw
    assert "/tmp/" not in raw


def test_reference_NPZ_identity_must_match_verified_current_authorities() -> None:
    verified = {
        "manifest": "1" * 64,
        "specification": "2" * 64,
        "reference_module": "3" * 64,
        "checker": "4" * 64,
    }
    authority = {"verified_cross_file_bindings": verified}
    reference = {
        "problem_id": np.asarray("ADBC-QUSPIN-18"),
        "workflow_id": np.asarray("QUSPIN-WF-15-SPECTRAL-INVERSE"),
        "candidate_accessed": np.asarray(False),
        "candidate_call_count": np.asarray(0, dtype=np.int32),
        "formal_performance_measurement_count": np.asarray(0, dtype=np.int32),
        "formal_scaling_registration_count": np.asarray(0, dtype=np.int32),
        "manifest_sha256": np.asarray(verified["manifest"]),
        "specification_sha256": np.asarray(verified["specification"]),
        "reference_module_sha256": np.asarray(verified["reference_module"]),
        "checker_sha256": np.asarray(verified["checker"]),
    }
    passed = q18_checker.validate_reference_identity_metadata(
        reference, authority
    )
    assert passed["passed"] is True
    assert passed["identity_field_count"] == 10
    assert passed["observed_scientific_arrays_loaded"] is False

    stale = dict(reference)
    stale["checker_sha256"] = np.asarray("0" * 64)
    rejected = q18_checker.validate_reference_identity_metadata(stale, authority)
    assert rejected["passed"] is False
    checker_row = rejected["fields"]["checker_sha256"]
    assert checker_row["passed"] is False
    assert checker_row["status"] == "identity_field_value_mismatch"
    assert checker_row["expected"] == "4" * 64
    assert checker_row["actual"] == "0" * 64
    assert checker_row["expected_dtype"] == "<U64"
    assert checker_row["actual_dtype"] == "<U64"

    candidate_tamper = dict(reference)
    candidate_tamper["candidate_accessed"] = np.asarray(True)
    rejected = q18_checker.validate_reference_identity_metadata(
        candidate_tamper, authority
    )
    assert rejected["passed"] is False
    assert rejected["fields"]["candidate_accessed"]["status"] == (
        "identity_field_value_mismatch"
    )


def test_manifest_freezes_only_L4_P3_and_never_uses_a_candidate() -> None:
    manifest = _json(MANIFEST)
    assert manifest["candidate_accessed"] is False
    assert manifest["candidate_observations_used"] is False
    assert manifest["registered_execution"] == {
        "scale": "L4_P3",
        "site_count": 4,
        "local_spin": "7/2",
        "hilbert_dimension": 4096,
        "parameter_names": ["J1_meV", "J2_meV", "A_meV"],
        "correctness_execution_enabled": True,
        "performance_timing_enabled": False,
    }
    assert set(manifest["excluded_execution"]) == {
        "L2_P3",
        "L4_P6",
        "L4_P12",
        "L6_P3",
    }
    assert manifest["status"]["candidate_access_count"] == 0
    assert manifest["status"]["candidate_call_count"] == 0
    assert manifest["status"]["formal_performance_measurement_count"] == 0
    assert manifest["status"]["formal_scaling_registration_count"] == 0


def test_target_scale_grid_and_unit_peak_height_Gaussian_are_exact() -> None:
    manifest = _json(MANIFEST)
    target = manifest["target"]
    assert target["theta_star_meV"] == [-0.101, 0.021, 0.05]
    assert target["E_scale_star_meV"] == 0.101
    assert target["dimensionless_x_grid"] == {
        "minimum": 0.0,
        "maximum": 5.5,
        "point_count": 5501,
    }
    assert target["physical_grid_maximum_meV"] == 0.5555
    assert target["gaussian_fwhm_meV"] == 0.00202
    assert target["gaussian_convention"].startswith("unit_peak_height")
    assert target["unit_area_normalization_used"] is False
    assert target["current_J1_changes_grid_or_fwhm"] is False
    arrays = _arrays()
    assert np.array_equal(
        arrays["x_grid"], np.linspace(0.0, 5.5, 5501, dtype=np.float64)
    )
    assert np.array_equal(arrays["omega_grid_meV"], arrays["x_grid"] * 0.101)
    assert float(arrays["gaussian_fwhm_meV"]) == 0.00202


def test_reference_builder_and_checker_import_no_candidate_or_quspin() -> None:
    for path in (REFERENCE_MODULE, BUILDER, CHECKER):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        roots = {name.split(".")[0] for name in imports}
        assert "quspin" not in roots, path
        assert not any("candidate" in name.lower() for name in imports), path


def test_direct_total_Sz_blocks_cover_4096_without_full_dense_construction() -> None:
    operators = sector_operators()
    dimensions = np.asarray(
        [operator.full_indices.size for operator in operators], dtype=np.int64
    )
    assert dimensions.tolist() == [
        344,
        336,
        315,
        284,
        246,
        204,
        161,
        120,
        84,
        56,
        35,
        20,
        10,
        4,
        1,
    ]
    assert int(dimensions[0] + 2 * np.sum(dimensions[1:])) == 4096
    assert int(np.max(dimensions)) == 344
    for operator in operators:
        assert operator.parameter_matrices.shape == (
            3,
            operator.full_indices.size,
            operator.full_indices.size,
        )
        assert np.array_equal(
            operator.parameter_matrices,
            operator.parameter_matrices.transpose(0, 2, 1),
        )


def test_archive_and_all_receipts_are_content_bound() -> None:
    summary = _json(SUMMARY)
    assert summary["bindings"]["manifest"]["sha256"] == _sha256(MANIFEST)
    assert summary["bindings"]["reference_module"]["sha256"] == _sha256(
        REFERENCE_MODULE
    )
    assert summary["bindings"]["builder"]["sha256"] == _sha256(BUILDER)
    assert summary["bindings"]["checker"]["sha256"] == _sha256(CHECKER)
    assert summary["bindings"]["finite_difference_calibration"][
        "sha256"
    ] == _sha256(FINITE_DIFFERENCE)
    assert summary["bindings"]["archive"]["sha256"] == _sha256(ARCHIVE)
    prior_migration = summary["checker_identity_metadata_migration"]
    migration = summary["checker_identity_metadata_migration_r3"]
    assert prior_migration["new_archive_sha256"] == migration[
        "old_archive_sha256"
    ]
    assert prior_migration["new_checker_sha256"] == migration[
        "old_checker_sha256"
    ]
    assert migration["new_archive_sha256"] == _sha256(ARCHIVE)
    assert migration["new_checker_sha256"] == _sha256(CHECKER)
    assert migration["non_checker_array_count"] == 114
    assert migration["non_checker_arrays_unchanged"] is True
    assert migration["non_checker_array_dtypes_unchanged"] is True
    assert migration["non_checker_array_shapes_unchanged"] is True
    assert migration["non_checker_array_raw_bytes_unchanged"] is True
    assert migration["non_checker_array_member_bytes_unchanged"] is True
    assert migration["checker_dtype_unchanged"] is True
    assert migration["checker_shape_unchanged"] is True
    assert migration["scientific_expected_values_changed"] is False
    assert migration["comparison_windows_changed"] is False
    with np.load(ARCHIVE, allow_pickle=False) as archive_arrays:
        assert archive_arrays["checker_sha256"].shape == ()
        assert archive_arrays["checker_sha256"].item() == _sha256(CHECKER)
        non_checker = {
            name: np.asarray(archive_arrays[name])
            for name in archive_arrays.files
            if name != "checker_sha256"
        }
    inventory = q18_builder._array_identity_inventory(non_checker)
    inventory_digest = hashlib.sha256(
        json.dumps(
            inventory,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    assert inventory_digest == migration["non_checker_array_inventory_sha256"]
    mutation = _json(MUTATIONS)
    assert mutation["reference_archive_sha256"] == _sha256(ARCHIVE)
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.infolist()
        assert all(item.date_time == (1980, 1, 1, 0, 0, 0) for item in archive.infolist())


def test_existing_QuSpin_and_independent_Kronecker_outputs_are_crosschecked() -> None:
    receipt = _json(CROSSCHECK)
    assert receipt["candidate_accessed"] is False
    assert receipt["quspin_executed_by_this_step"] is False
    assert receipt["independent_kronecker_executed_by_this_step"] is False
    assert receipt["passed"] is True
    assert set(receipt["methods"]) == {
        "quspin_host_archive",
        "independent_kronecker_archive",
    }
    for method in receipt["methods"].values():
        assert method["cluster_count"] == 2220
        assert method["maximum_abs_differences"]["ground_energy_meV"] <= receipt[
            "frozen_limits"
        ]["ground_energy"]
        assert method["maximum_abs_differences"][
            "cluster_excitation_energies_meV"
        ] <= receipt["frozen_limits"]["cluster_excitation"]
        assert method["maximum_abs_differences"][
            "cluster_aggregated_raising_weights"
        ] <= receipt["frozen_limits"]["cluster_weight"]
        assert method["maximum_abs_differences"][
            "broadened_profiles"
        ] <= receipt["frozen_limits"]["profile"]


def test_low_energy_clusters_are_frozen_with_multiplicity_Sz_and_positive_gaps() -> None:
    arrays = _arrays()
    low = arrays["low_cluster_indices"].astype(np.int64)
    assert np.array_equal(low, np.arange(18))
    assert int(np.sum(arrays["all_cluster_multiplicity"][low])) == 33
    assert np.all(arrays["all_cluster_external_gap_meV"][low] > 0.0)
    assert np.all(
        arrays["all_cluster_excitation_energies_meV"][low] <= 0.5555
    )
    assert np.array_equal(
        arrays["all_cluster_total_sz_label_count"],
        arrays["all_cluster_multiplicity"],
    )
    abs_sz = arrays["all_cluster_abs_total_sz"]
    expected_labels = np.column_stack((-abs_sz, abs_sz))
    expected_labels[abs_sz == 0] = 0
    assert np.array_equal(arrays["all_cluster_total_sz_labels"], expected_labels)


def test_energy_invariants_use_K_and_include_ground_energy_response() -> None:
    arrays = _arrays()
    low = arrays["low_cluster_indices"].astype(np.int64)
    energies = arrays["all_cluster_excitation_energies_meV"][low]
    gradients = arrays["all_cluster_excitation_energy_gradients"][:, low]
    multiplicity = arrays["all_cluster_multiplicity"][low]
    order_count = arrays["low_cluster_trace_order_count"]
    assert float(energies[0]) == 0.0
    assert np.array_equal(gradients[:, 0], np.zeros(3))
    assert np.any(np.abs(arrays["ground_energy_gradient"]) > 0.0)
    for cluster_index, count in enumerate(order_count):
        for order in range(1, int(count) + 1):
            assert np.isclose(
                arrays["low_cluster_trace_invariants"][cluster_index, order - 1],
                multiplicity[cluster_index] * energies[cluster_index] ** order,
                atol=1e-13,
                rtol=0.0,
            )
            expected = (
                multiplicity[cluster_index]
                * order
                * energies[cluster_index] ** (order - 1)
                * gradients[:, cluster_index]
            )
            assert np.allclose(
                arrays["low_cluster_trace_invariant_gradients"][
                    :, cluster_index, order - 1
                ],
                expected,
                atol=1e-10,
                rtol=0.0,
            )


def test_weight_sum_rules_use_all_clusters_and_save_the_complement() -> None:
    arrays = _arrays()
    weights = arrays["all_cluster_raising_weights"]
    gradients = arrays["all_cluster_raising_weight_gradients"]
    low = arrays["low_cluster_indices"].astype(np.int64)
    assert weights.shape == (4, 2220)
    assert gradients.shape == (3, 4, 2220)
    assert np.allclose(
        np.sum(weights, axis=1), arrays["raised_state_norms"], atol=2e-10, rtol=0.0
    )
    assert np.allclose(
        np.sum(gradients, axis=2),
        arrays["raised_state_norm_gradients"],
        atol=2e-8,
        rtol=0.0,
    )
    assert np.allclose(
        np.sum(weights[:, low], axis=1),
        arrays["registered_low_cluster_weight_sums"],
        atol=2e-10,
        rtol=0.0,
    )
    assert np.allclose(
        arrays["registered_low_cluster_weight_sums"]
        + arrays["complement_cluster_weight_sums"],
        arrays["raised_state_norms"],
        atol=2e-10,
        rtol=0.0,
    )
    assert not np.allclose(
        arrays["registered_low_cluster_weight_sums"],
        arrays["raised_state_norms"],
        atol=0.0,
        rtol=0.0,
    )


def test_profiles_use_the_complete_measure_and_are_not_unit_area_Gaussians() -> None:
    arrays = _arrays()
    internal = validate_internal_science(arrays, _json(MANIFEST))
    row = internal["checks"]["complete_unit_peak_height_Gaussian_profiles"]
    assert row["passed"] is True
    assert row["uses_all_2220_clusters"] is True
    assert row["unit_peak_height"] is True
    assert int(arrays["profile_source_cluster_count"]) == 2220
    assert bool(arrays["profile_uses_complement_weights"])
    assert arrays["broadened_profiles"].shape == (4, 5501)
    assert arrays["broadened_profile_gradients"].shape == (3, 4, 5501)


def test_projector_weight_is_invariant_under_degenerate_basis_rotation() -> None:
    state = np.asarray([0.2, -0.7, 0.4], dtype=np.float64)
    basis = np.asarray([[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]])
    angle = 0.713
    rotation = np.asarray(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )
    assert np.isclose(
        projector_weight(basis, state),
        projector_weight(basis @ rotation, state),
        atol=1e-15,
        rtol=0.0,
    )
    assert not np.isclose(
        (basis[:, 0] @ state) ** 2,
        ((basis @ rotation)[:, 0] @ state) ** 2,
        atol=1e-3,
        rtol=0.0,
    )


def test_all_registered_low_projectors_and_responses_have_exact_packed_receipts() -> None:
    arrays = _arrays()
    manifest = _json(MANIFEST)
    internal = validate_internal_science(arrays, manifest)
    row = internal["checks"]["registered_low_projector_receipt_and_response"]
    assert row["passed"] is True
    assert row["registered_projector_count"] == 18
    assert row["packed_scalar_count"] > 0
    assert row["arbitrary_within_cluster_columns_saved"] is False
    offsets = arrays["registered_low_projector_packed_offsets"]
    dimensions = arrays["registered_low_projector_sector_dimensions"]
    packed = arrays["registered_low_projector_packed_values"]
    gradients = arrays["registered_low_projector_packed_gradients"]
    assert offsets.shape == (19,)
    assert dimensions.shape == (18,)
    assert int(offsets[-1]) == packed.size
    assert gradients.shape == (3, packed.size)
    assert np.all(np.diff(offsets) == dimensions * (dimensions + 1) // 2)
    assert str(arrays["registered_low_projector_representation"].item()).startswith(
        "upper_triangle_of_nonnegative_total_Sz_representative"
    )


def test_projector_Jacobian_has_full_coordinate_and_mixed_FD_checks() -> None:
    arrays = _arrays()
    receipt = _json(FINITE_DIFFERENCE)["projector_receipt_family"]
    packed_count = arrays["registered_low_projector_packed_values"].size
    assert arrays["registered_low_projector_packed_gradients"].shape == (
        3,
        packed_count,
    )
    assert arrays["fd_registered_low_projector_analytic_directional"].shape == (
        4,
        packed_count,
    )
    assert arrays[
        "fd_registered_low_projector_selected_five_point_directional"
    ].shape == (4, packed_count)
    assert arrays["fd_registered_low_projector_five_point_sha256"].shape == (4, 8)
    assert receipt["target_jacobian_shape"] == [packed_count, 3]
    assert receipt["all_step_raw_values_recorded_as_sha256"] is True
    assert receipt["selected_step_raw_values_saved"] is True
    selected_error = np.max(
        np.abs(
            arrays["fd_registered_low_projector_analytic_directional"]
            - arrays[
                "fd_registered_low_projector_selected_five_point_directional"
            ]
        )
    )
    assert selected_error <= receipt["directional_window"]


def test_parameter_box_has_125_candidate_independent_passing_points() -> None:
    receipt = _json(DOMAIN_AUDIT)
    arrays = _arrays()
    assert receipt["candidate_accessed"] is False
    assert receipt["point_count"] == 125
    assert receipt["all_points_passed"] is True
    assert receipt["minimum_ground_gap_meV"] > 0.0
    assert receipt["minimum_same_sector_gap_meV"] > 0.0
    assert receipt["minimum_registered_external_gap_meV"] > 0.0
    assert receipt["registered_order_changed_point_count"] == 0
    assert receipt["registered_outside_fixed_grid_point_count"] == 0
    assert receipt["continuous_box_proof_claimed"] is False
    assert arrays["domain_audit_parameter_points_meV"].shape == (125, 3)
    assert np.all(arrays["domain_audit_passed"])


def test_complete_target_observable_Jacobian_passes_all_FD_directions() -> None:
    receipt = _json(FINITE_DIFFERENCE)
    arrays = _arrays()
    assert receipt["direction_count"] == 4
    assert receipt["coordinate_direction_count"] == 3
    assert receipt["mixed_direction_count"] == 1
    assert receipt["step_count"] == 8
    assert receipt["target_zero_objective_gradient_used_as_evidence"] is False
    assert arrays["complete_observable_jacobian"].shape[1] == 3
    assert arrays["objective_feature_jacobian"].shape == (22109, 3)
    assert arrays["fd_complete_observable_five_point_directional"].shape[:2] == (
        4,
        8,
    )
    for direction, selected in enumerate(arrays["fd_selected_step_indices"]):
        assert arrays["fd_complete_relative_l2_errors"][direction, selected] == min(
            arrays["fd_complete_relative_l2_errors"][direction, :-2]
        )
    assert max(receipt["selected_complete_relative_l2_errors"]) < 1e-5


def test_non_target_scalar_objective_complete_gradient_passes_five_point_check() -> None:
    receipt = _json(FINITE_DIFFERENCE)
    arrays = _arrays()
    assert not np.array_equal(
        arrays["non_target_gradient_verification_start_meV"],
        arrays["theta_star_meV"],
    )
    error = np.max(
        np.abs(
            arrays["non_target_objective_analytic_scaled_directional"]
            - arrays["non_target_objective_five_point_scaled_directional"]
        )
    )
    assert error <= float(arrays["non_target_objective_gradient_window"])
    assert error == receipt[
        "non_target_objective_gradient_max_abs_error_in_scaled_directions"
    ]
    assert np.all(arrays["initial_objective_values"] > 0.0)
    assert np.all(np.linalg.norm(arrays["initial_objective_gradients"], axis=1) > 0.0)


def test_three_parameter_objective_is_locally_identifiable_without_global_claim() -> None:
    summary = _json(SUMMARY)
    identity = summary["identifiability"]
    singular_values = identity["complete_singular_values"]
    assert identity["complete_rank"] == 3
    assert identity["locally_identifiable"] is True
    assert singular_values[2] > identity["rank_threshold"]
    assert identity["global_identifiability_claimed"] is False
    assert len(identity["individual_family_ranks"]) == 3
    assert len(identity["leave_one_family_out_ranks"]) == 3


def test_all_registered_scientific_mutations_are_rejected() -> None:
    receipt = _json(MUTATIONS)
    assert receipt["candidate_accessed"] is False
    assert receipt["mutation_count"] >= 7
    assert receipt["passed"] is True
    assert all(row["passed"] for row in receipt["mutations"].values())
    assert {
        "rotated_degenerate_basis_column_output",
        "missing_ground_energy_derivative_in_K",
        "one_rotated_column_reported_instead_of_cluster_weight",
        "current_J1_moves_grid_and_fwhm",
        "only_18_low_clusters_used_for_complete_profile",
    } <= set(receipt["mutations"])


def test_checker_accepts_baseline_and_recreates_mutation_results() -> None:
    arrays = _arrays()
    manifest = _json(MANIFEST)
    summary = _json(SUMMARY)
    internal = validate_internal_science(arrays, manifest)
    comparison = compare_to_reference(
        arrays, arrays, summary["candidate_independent_comparison_windows"]
    )
    mutations = run_negative_mutations(
        arrays, manifest, summary["candidate_independent_comparison_windows"]
    )
    assert internal["passed"] is True
    assert comparison["passed"] is True
    assert mutations["passed"] is True
    assert mutations["mutation_count"] == _json(MUTATIONS)["mutation_count"]


def test_summary_keeps_numeric_review_and_performance_release_pending() -> None:
    summary = _json(SUMMARY)
    assert summary["candidate_accessed"] is False
    assert summary["candidate_call_count"] == 0
    assert summary["host_or_QuSpin_executed_by_this_step"] is False
    assert summary["performance_timing_performed"] is False
    assert summary["formal_performance_measurement_count"] == 0
    assert summary["formal_scaling_registration_count"] == 0
    assert summary["registered_execution_scale"] == "L4_P3"
    assert "L2_P3" in summary["excluded_execution"]
    assert summary["readiness"]["numeric_reference_constructed"] is True
    assert summary["readiness"]["independent_numeric_review"] == "pending"
    assert summary["readiness"]["performance_release_ready"] is False
