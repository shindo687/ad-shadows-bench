from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
import zipfile

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def checker():
    return _load(
        ROOT / "tools" / "check_quspin_v1_release_stage_a.py",
        "check_quspin_v1_release_stage_a_test",
    )


def adapter():
    return _load(
        ROOT / "adapters" / "quspin_v1_release_public_unit.py",
        "quspin_v1_release_public_unit_test",
    )


def _write_zip_member(archive: zipfile.ZipFile, name: str, payload: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = 0o100644 << 16
    archive.writestr(info, payload)


def _synthetic_wheel(tmp_path: Path) -> tuple[Path, Path, str]:
    expected_all = list(checker().EXPECTED_ALL)
    module_source = (
        "__version__ = '0.1.0'\n"
        f"__all__ = {expected_all!r}\n"
        "class DiagonalEnsemble:\n"
        "    pass\n"
        "def _identity(*args, **kwargs):\n"
        "    return args[0] if args else kwargs\n"
        "def _reject(*args, **kwargs):\n"
        "    raise ValueError('synthetic rejection')\n"
        "for _name in __all__:\n"
        "    if _name == 'DiagonalEnsemble':\n"
        "        continue\n"
        "    globals()[_name] = _reject if _name == 'check_spectral_gap' else _identity\n"
    ).encode("utf-8")
    metadata = b"Metadata-Version: 2.1\nName: quspin-ad\nVersion: 0.1.0\n"
    wheel_metadata = (
        b"Wheel-Version: 1.0\nGenerator: synthetic-stage-a\n"
        b"Root-Is-Purelib: true\nTag: py3-none-any\n"
    )
    record = (
        b"quspin_ad/__init__.py,,\n"
        b"quspin_ad-0.1.0.dist-info/METADATA,,\n"
        b"quspin_ad-0.1.0.dist-info/WHEEL,,\n"
        b"quspin_ad-0.1.0.dist-info/RECORD,,\n"
    )
    members = {
        "quspin_ad/__init__.py": module_source,
        "quspin_ad-0.1.0.dist-info/METADATA": metadata,
        "quspin_ad-0.1.0.dist-info/WHEEL": wheel_metadata,
        "quspin_ad-0.1.0.dist-info/RECORD": record,
    }
    wheel_path = tmp_path / "quspin_ad-0.1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel_path, "w") as archive:
        for name, payload in members.items():
            _write_zip_member(archive, name, payload)
    site_packages = tmp_path / "site-packages"
    site_packages.mkdir()
    with zipfile.ZipFile(wheel_path, "r") as archive:
        archive.extractall(site_packages)
    return wheel_path, site_packages, hashlib.sha256(wheel_path.read_bytes()).hexdigest()


def test_complete_stage_a_bundle_is_mechanically_valid():
    assert checker().validate() == {
        "schemas": 4,
        "surface_items": 25,
        "all_exports": 24,
        "cases": 20,
        "science_cases": 12,
        "error_cases": 6,
        "negative_controls": 7,
        "candidate_executions": 0,
    }


def test_denominator_is_exactly_24_all_exports_plus_version():
    payload = json.loads(
        (
            ROOT
            / "benchmark"
            / "quspin-v1-release-public-unit"
            / "public-surface-v1.json"
        ).read_text(encoding="utf-8")
    )
    surface = payload["surface"]
    assert len(surface["expected_all"]) == 24
    assert len(set(surface["expected_all"])) == 24
    assert surface["metadata_denominator"] == 1
    assert surface["version_export"] == "__version__"
    assert surface["total_denominator"] == 25
    assert {entry["name"] for entry in payload["entries"]} == set(
        surface["expected_all"]
    ) | {"__version__"}


def test_synthetic_wheel_binds_bytes_distribution_and_top_level_origin(
    tmp_path: Path,
):
    transport = adapter()
    wheel, site_packages, digest = _synthetic_wheel(tmp_path)
    sys.modules.pop("quspin_ad", None)
    try:
        bound = transport.load_bound_top_level_candidate(
            wheel,
            site_packages,
            expected_sha256=digest,
        )
        binding = bound.installation_binding
        assert binding["binding_state"] == transport.BOUND_INSTALLATION_STATE
        assert binding["wheel"]["sha256"] == digest
        assert binding["distribution"]["normalized_name"] == "quspin-ad"
        assert binding["distribution"]["version"] == "0.1.0"
        assert binding["payload"]["wheel_member_count"] == 4
        assert binding["payload"]["verified_member_count"] == 4
        assert Path(binding["module"]["origin"]).resolve() == (
            site_packages / "quspin_ad" / "__init__.py"
        ).resolve()
        assert transport.sha256_file(binding["module"]["origin"]) == binding[
            "module"
        ]["origin_sha256"]
        receipt = transport.validate_public_surface(
            bound.module, checker().EXPECTED_ALL
        )
        assert receipt["all_count"] == 24
        assert receipt["metadata_count"] == 1
        assert receipt["total_count"] == 25
    finally:
        sys.modules.pop("quspin_ad", None)


def test_adapter_maps_and_accounts_each_return_and_error_without_timing(
    tmp_path: Path,
):
    transport = adapter()
    wheel, site_packages, digest = _synthetic_wheel(tmp_path)
    sys.modules.pop("quspin_ad", None)
    bound = transport.load_bound_top_level_candidate(
        wheel,
        site_packages,
        expected_sha256=digest,
    )
    unit = transport.PublicUnitAdapter(
        bound.module,
        frozenset(checker().EXPECTED_ALL),
        bound.installation_binding,
    )
    fixture = {
        "kind": "array",
        "dtype": "float64",
        "shape": [2, 2],
        "data": [1.0, 2.0, 3.0, 4.0],
        "device": "default",
        "batch_axes": [0],
    }
    returned = unit.invoke("assemble", [fixture])
    assert returned["status"] == "returned"
    assert returned["value"]["shape"] == [2, 2]
    assert returned["value"]["dtype"] == "float64"
    assert returned["call_accounting"] == {
        "call_id": "call-000001",
        "ordinal": 1,
        "entry": "assemble",
        "entry_invocation": 1,
        "outcome": "returned",
    }
    unit.invoke("assemble", [fixture])
    raised = unit.invoke("check_spectral_gap", [1])
    assert raised["status"] == "raised"
    assert raised["error_type"] == "ValueError"
    assert raised["message"] == "synthetic rejection"
    assert raised["call_accounting"] == {
        "call_id": "call-000003",
        "ordinal": 3,
        "entry": "check_spectral_gap",
        "entry_invocation": 1,
        "outcome": "raised",
    }
    accounting = unit.accounting_receipt()
    checker().validate_call_accounting_receipt(accounting)
    assert accounting["total_invocations"] == 3
    assert {row["entry"]: row["count"] for row in accounting["entry_invocations"]}[
        "assemble"
    ] == 2
    assert set(accounting) == {
        "schema_version",
        "total_invocations",
        "entry_invocations",
        "calls",
    }
    assert all(
        set(call) == {"call_id", "ordinal", "entry", "entry_invocation", "outcome"}
        for call in accounting["calls"]
    )
    sys.modules.pop("quspin_ad", None)


def test_adapter_observes_wrong_surface_and_accounts_missing_entry_as_raw_error(
    tmp_path: Path,
):
    transport = adapter()
    wheel, site_packages, digest = _synthetic_wheel(tmp_path)
    sys.modules.pop("quspin_ad", None)
    try:
        bound = transport.load_bound_top_level_candidate(
            wheel,
            site_packages,
            expected_sha256=digest,
        )
        bound.module.__all__.remove("assemble")
        bound.module.__all__.append("unexpected_export")
        surface = transport.observe_public_surface(bound.module)
        assert surface["observed_all"][-1] == "unexpected_export"
        assert "assemble" not in surface["observed_all"]
        assert surface["observed_version"] == {
            "state": "json_scalar",
            "json_type": "string",
            "value": "0.1.0",
        }

        delattr(bound.module, "assemble")
        unit = transport.PublicUnitAdapter(
            bound.module,
            frozenset(checker().EXPECTED_ALL),
            bound.installation_binding,
        )
        observed = unit.invoke("assemble", [])
        assert observed["status"] == "raised"
        assert observed["error_type"] == "AttributeError"
        assert observed["call_accounting"]["outcome"] == "raised"
        checker().validate_call_accounting_receipt(unit.accounting_receipt())
    finally:
        sys.modules.pop("quspin_ad", None)


def test_version_observation_is_typed_and_strict_json_safe():
    transport = adapter()
    module = ModuleType("quspin_ad")
    module.__all__ = []

    expected = [
        (
            "release",
            {"state": "json_scalar", "json_type": "string", "value": "release"},
        ),
        (3, {"state": "json_scalar", "json_type": "integer", "value": 3}),
        (
            True,
            {"state": "json_scalar", "json_type": "boolean", "value": True},
        ),
        (None, {"state": "json_scalar", "json_type": "null", "value": None}),
        (float("nan"), {"state": "nonfinite_number", "value": "nan"}),
        (
            object(),
            {"state": "unsupported_type", "python_type": "builtins.object"},
        ),
    ]
    for value, version_observation in expected:
        module.__version__ = value
        observed = transport.observe_public_surface(module)["observed_version"]
        assert observed == version_observation
        json.dumps(observed, allow_nan=False)

    delattr(module, "__version__")
    assert transport.observe_public_surface(module)["observed_version"] == {
        "state": "missing"
    }


def test_adapter_rejects_shape_device_batch_and_entry_drift():
    transport = adapter()
    bad_size = {
        "kind": "array",
        "dtype": "float64",
        "shape": [2, 2],
        "data": [1.0],
    }
    with pytest.raises(ValueError, match="does not match shape"):
        transport.decode_fixture(bad_size)
    bad_device = {
        "kind": "array",
        "dtype": "float64",
        "shape": [1],
        "data": [1.0],
        "device": "gpu:0",
    }
    with pytest.raises(ValueError, match="default device"):
        transport.decode_fixture(bad_device)
    bad_batch = {
        "kind": "array",
        "dtype": "float64",
        "shape": [1],
        "data": [1.0],
        "batch_axes": [1],
    }
    with pytest.raises(ValueError, match="out-of-range"):
        transport.decode_fixture(bad_batch)


def test_wheel_binding_rejects_tampered_install_preload_and_unbound_origin(
    tmp_path: Path,
):
    transport = adapter()
    wheel, site_packages, digest = _synthetic_wheel(tmp_path)
    origin = site_packages / "quspin_ad" / "__init__.py"
    origin.write_text("tampered = True\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs from exact wheel member"):
        transport.verify_installed_distribution(
            wheel,
            site_packages,
            expected_sha256=digest,
        )

    clean_root = tmp_path / "clean"
    clean_root.mkdir()
    clean_wheel, clean_site, clean_digest = _synthetic_wheel(clean_root)
    sys.modules["quspin_ad"] = ModuleType("quspin_ad")
    try:
        with pytest.raises(RuntimeError, match="provenance-ambiguous preloaded"):
            transport.load_bound_top_level_candidate(
                clean_wheel,
                clean_site,
                expected_sha256=clean_digest,
            )
    finally:
        sys.modules.pop("quspin_ad", None)

    binding = transport.verify_installed_distribution(
        clean_wheel,
        clean_site,
        expected_sha256=clean_digest,
    )
    fake = ModuleType("quspin_ad")
    fake.__file__ = str(tmp_path / "outside" / "quspin_ad" / "__init__.py")
    with pytest.raises(ValueError, match="module origin differs"):
        transport.PublicUnitAdapter(
            fake,
            frozenset(checker().EXPECTED_ALL),
            binding,
        )


def test_call_accounting_semantics_reject_count_identity_and_sequence_mutations():
    check = checker()
    receipt = check._minimal_candidate_observation()["call_accounting"]
    check.validate_call_accounting_receipt(receipt)

    wrong_total = copy.deepcopy(receipt)
    wrong_total["total_invocations"] = 2
    with pytest.raises(AssertionError, match="total_invocations"):
        check.validate_call_accounting_receipt(wrong_total)

    duplicate_entry = copy.deepcopy(receipt)
    duplicate_entry["entry_invocations"][1]["entry"] = duplicate_entry[
        "entry_invocations"
    ][0]["entry"]
    with pytest.raises(AssertionError, match="denominator/order"):
        check.validate_call_accounting_receipt(duplicate_entry)

    wrong_sequence = copy.deepcopy(receipt)
    wrong_sequence["calls"][0]["call_id"] = "call-000002"
    with pytest.raises(AssertionError, match="sequence"):
        check.validate_call_accounting_receipt(wrong_sequence)


def test_observation_schema_rejects_all_status_incoherent_records():
    check = checker()
    schema_path = (
        ROOT
        / "benchmark"
        / "quspin-v1-release-public-unit"
        / "candidate-observation-v1.schema.json"
    )
    valid = check._minimal_candidate_observation()
    check.validate_schema(valid, schema_path)

    mutations = []
    returned_without_value = copy.deepcopy(valid)
    returned_without_value["case_observations"][0].pop("value")
    mutations.append(returned_without_value)
    raised_without_error = copy.deepcopy(valid)
    raised_without_error["case_observations"][0] = {
        "case_id": "error-case",
        "call_id": "call-000001",
        "status": "raised",
    }
    mutations.append(raised_without_error)
    returned_with_error = copy.deepcopy(valid)
    returned_with_error["case_observations"][0]["error_type"] = "ValueError"
    mutations.append(returned_with_error)
    raised_with_value = copy.deepcopy(valid)
    raised_with_value["case_observations"][0] = {
        "case_id": "error-case",
        "call_id": "call-000001",
        "status": "raised",
        "error_type": "ValueError",
        "value": 0.0,
    }
    mutations.append(raised_with_value)
    for mutation in mutations:
        with pytest.raises(AssertionError):
            check.validate_schema(mutation, schema_path)


def test_negative_control_denominator_has_one_exact_authority_and_mutates_closed():
    check = checker()
    calibration = json.loads(
        (
            ROOT
            / "benchmark"
            / "quspin-v1-release-public-unit"
            / "calibration-v1.json"
        ).read_text(encoding="utf-8")
    )
    check.validate_negative_control_denominator(calibration)
    assert tuple(
        row["control_id"] for row in calibration["negative_controls"]
    ) == check.NEGATIVE_CONTROL_IDS
    assert len(check.NEGATIVE_CONTROL_IDS) == 7

    missing = copy.deepcopy(calibration)
    missing["negative_controls"].pop()
    with pytest.raises(AssertionError, match="denominator mismatch"):
        check.validate_negative_control_denominator(missing)


def test_reference_program_has_no_candidate_host_or_jax_imports():
    source = (
        ROOT / "src" / "ad_shadows_bench" / "quspin_v1_release_reference.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
    assert not any(
        name == "jax"
        or name.startswith("jax.")
        or name == "quspin"
        or name.startswith("quspin.")
        or name == "quspin_ad"
        or name.startswith("quspin_ad.")
        for name in imports
    )


def test_reference_snapshot_is_finite_and_digest_bound():
    check = checker()
    snapshot = check.reference_snapshot()
    encoded = json.dumps(snapshot, allow_nan=False, sort_keys=True)
    assert "NaN" not in encoded and "Infinity" not in encoded
    calibration = json.loads(
        (
            ROOT
            / "benchmark"
            / "quspin-v1-release-public-unit"
            / "calibration-v1.json"
        ).read_text(encoding="utf-8")
    )
    assert check.canonical_sha256(snapshot) == calibration["reference_snapshot_sha256"]
    assert check.reference_case_digests() == calibration["case_sha256"]


def test_stage_a_contains_no_candidate_observation_instance():
    bundle = ROOT / "benchmark" / "quspin-v1-release-public-unit"
    instances = [
        path
        for path in bundle.glob("candidate-observation-*.json")
        if not path.name.endswith(".schema.json")
    ]
    assert instances == []


def test_science_cases_cover_every_bound_public_entry():
    bundle = ROOT / "benchmark" / "quspin-v1-release-public-unit"
    contract = json.loads((bundle / "public-surface-v1.json").read_text(encoding="utf-8"))
    cases = json.loads((bundle / "case-bundle-v1.json").read_text(encoding="utf-8"))
    covered = {entry for case in cases["cases"] for entry in case["entries"]}
    assert covered == set(contract["surface"]["expected_all"]) | {"__version__"}
    assert sum(case["case_kind"] == "science" for case in cases["cases"]) == 12
    assert sum(case["case_kind"] == "error" for case in cases["cases"]) == 6
