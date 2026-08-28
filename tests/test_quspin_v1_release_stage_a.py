from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType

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


def test_adapter_imports_only_fake_top_level_module(monkeypatch: pytest.MonkeyPatch):
    transport = adapter()
    fake = ModuleType("quspin_ad")
    fake.__all__ = list(checker().EXPECTED_ALL)
    fake.__version__ = "0.1.0"
    for name in fake.__all__:
        setattr(fake, name, type(name, (), {}) if name == "DiagonalEnsemble" else lambda: None)
    monkeypatch.setitem(sys.modules, "quspin_ad", fake)

    imported = transport.import_top_level_candidate()
    assert imported is fake
    receipt = transport.validate_public_surface(imported, checker().EXPECTED_ALL)
    assert receipt["all_count"] == 24
    assert receipt["metadata_count"] == 1
    assert receipt["total_count"] == 25


def test_adapter_maps_arrays_batches_returns_and_errors_without_oracle_logic():
    transport = adapter()
    fake = ModuleType("quspin_ad")

    def identity(array):
        return array

    def reject(_value):
        raise ValueError("fixture rejection")

    fake.identity = identity
    fake.reject = reject
    unit = transport.PublicUnitAdapter(fake, frozenset({"identity", "reject"}))
    fixture = {
        "kind": "array",
        "dtype": "float64",
        "shape": [2, 2],
        "data": [1.0, 2.0, 3.0, 4.0],
        "device": "default",
        "batch_axes": [0],
    }
    returned = unit.invoke("identity", [fixture])
    assert returned["status"] == "returned"
    assert returned["value"]["shape"] == [2, 2]
    assert returned["value"]["dtype"] == "float64"
    raised = unit.invoke("reject", [1])
    assert raised == {
        "status": "raised",
        "error_type": "ValueError",
        "message": "fixture rejection",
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
    unit = transport.PublicUnitAdapter(ModuleType("fake"), frozenset())
    with pytest.raises(KeyError, match="outside the exact public denominator"):
        unit.resolve("internal_entry")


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

