from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).parents[1]
MANIFEST_PATH = ROOT / "benchmark" / "vina-v1-public-value-adapter.json"
PREDECESSOR_RESULT_PATH = (
    ROOT / "results" / "verified"
    / "2026-08-28-adbc-vina-v1-public-value-adapter.json"
)
RESULT_PATH = (
    ROOT / "results" / "verified"
    / "2026-08-28-adbc-vina-v1-public-xs-fixture-correctness.json"
)


def test_manifest_covers_exactly_28_unique_entries_and_preserves_blockers():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "adbc-vina-v1-public-adapter-manifest-v2"
    entries = manifest["entries"]
    assert len(entries) == 28
    assert len({entry["entry_id"] for entry in entries}) == 28
    counts = {}
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    assert counts == {
        "applicable_public_fixture": 4,
        "not_applicable_product_mismatch": 6,
        "not_applicable_public_surface": 18,
    }
    assert all(
        entry.get("candidate_call") == "score_pair_system"
        for entry in entries
        if entry["status"] == "applicable_public_fixture"
    )


def test_public_xs_fixture_is_strict_hash_bound_host_derived_data():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    authority = manifest["authorities"]["public_xs_fixture"]
    path = ROOT / authority["relative_path"]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == authority["sha256"]
    assert b"NaN" not in raw
    assert b"Infinity" not in raw
    fixture = json.loads(raw)
    assert fixture["schema_version"] == "vina-v1-public-xs-flat-edge-v1"
    assert fixture["graph_counts"] == {
        "active_edges": 1618,
        "grid_typed_atoms": 4134,
        "movable_typed_atoms": 19,
        "typed_atoms": 4153,
    }
    assert fixture["torsions"] == 0
    assert fixture["provenance"]["host"]["commit"] == (
        "8eb40404f4f45608acb3b01427587ac049f27c1f"
    )
    assert fixture["provenance"]["paper_fixture"]["license"] == (
        "NO_TOP_LEVEL_LICENSE_OBSERVED"
    )
    assert set(fixture["host_oracle"]) == {"vina", "vinardo"}


def test_fixture_builder_is_candidate_independent_and_uses_original_host_parser():
    python_source = (
        ROOT / "tools" / "build_vina_v1_public_xs_fixture.py"
    ).read_text(encoding="utf-8")
    cpp_source = (
        ROOT / "tools" / "vina_v1_public_xs_fixture_host.cpp"
    ).read_text(encoding="utf-8")
    assert "import vina_ad" not in python_source
    assert "import vina_ad" not in cpp_source
    assert "parse_pdbqt.cpp" in python_source
    assert "set_ligand_from_file" in cpp_source
    assert "get(atom_type::XS)" in cpp_source
    assert "eval_deriv" in cpp_source


def test_adapter_imports_candidate_root_only():
    path = ROOT / "adapters" / "vina_v1_public.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    assert "vina_ad" in imports
    assert not any(name.startswith("vina_ad.") for name in imports)
    source = path.read_text(encoding="utf-8")
    assert "sample_trilinear" not in source
    assert "read_pdbqt" not in source


def test_predecessor_result_remains_append_only_and_did_not_vacuously_pass():
    predecessor = json.loads(PREDECESSOR_RESULT_PATH.read_text(encoding="utf-8"))
    assert predecessor["correctness"]["value_checked"] == 0
    assert predecessor["correctness"]["public_correctness_pass"] is False


def test_candidate_bound_successor_is_strict_and_records_four_real_failures():
    text = RESULT_PATH.read_text(encoding="utf-8")
    assert "NaN" not in text
    assert "Infinity" not in text
    result = json.loads(text)
    assert result["schema_version"] == "adbc-vina-v1-public-adapter-result-v2"
    assert result["correctness"] == {
        "applicable": 4,
        "counts_by_status": {
            "fail": 4,
            "not_applicable_product_mismatch": 6,
            "not_applicable_public_surface": 18,
        },
        "gradient_checked": 4,
        "gradient_passed": 0,
        "public_correctness_pass": False,
        "status": "public_correctness_fail",
        "total_contract_entries": 28,
        "value_checked": 4,
        "value_passed": 0,
    }
    checked = [entry for entry in result["entries"] if entry["status"] == "fail"]
    assert len(checked) == 4
    assert all(entry["value_pass"] is False for entry in checked)
    assert all(entry["gradient_pass"] is False for entry in checked)
    assert all(entry["gradient_checked_coordinate_count"] == 57 for entry in checked)
    assert all(entry["absolute_error"] > 0.02 for entry in checked)
    assert all(entry["gradient_max_abs_error"] > 0.02 for entry in checked)
    assert all(
        abs(entry["candidate_minus_host_exact_direct_pair_value"]) < 1e-12
        for entry in checked
    )
    assert result["utility"]["execution"] == (
        "not_run_correctness_prerequisite_failed"
    )
    assert result["utility"]["formal_timing_published"] is False


def test_formal_dispatch_requires_quiet_paired_raw_same_product_measurement():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    policy = manifest["formal_dispatch"]
    assert policy["formal_host_label"] == "quiet_dsw3"
    assert policy["minimum_paired_repetitions"] >= 5
    assert policy["warmup_separate"] is True
    assert policy["retain_raw_samples"] is True
    assert policy["accuracy_required"] is True
    assert policy["memory_metric"] == "peak_rss_bytes"
    assert policy["no_ad_arm"] == (
        "original_host_central_finite_difference_same_product"
    )
    assert set(policy["thread_environment"].values()) == {"1"}
    dispatch = (
        ROOT / "tools" / "dispatch_vina_v1_public_dsw3.py"
    ).read_text(encoding="utf-8")
    assert "blocked_correctness_prerequisite" in dispatch
    assert "predecessor_fd_program_is_not_same_candidate_product" in dispatch
