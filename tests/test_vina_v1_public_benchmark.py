from __future__ import annotations

import ast
import json
from pathlib import Path


ROOT = Path(__file__).parents[1]
MANIFEST_PATH = ROOT / "benchmark" / "vina-v1-public-value-adapter.json"
RESULT_PATH = (
    ROOT / "results" / "verified"
    / "2026-08-28-adbc-vina-v1-public-value-adapter.json"
)


def test_manifest_covers_exactly_28_unique_entries_and_preserves_blockers():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = manifest["entries"]
    assert len(entries) == 28
    assert len({entry["entry_id"] for entry in entries}) == 28
    counts = {}
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    assert counts == {
        "applicable_blocked_missing_public_fixture": 4,
        "not_applicable_product_mismatch": 6,
        "not_applicable_public_surface": 18,
    }
    assert all(
        entry.get("candidate_call") == "score_pair_system"
        for entry in entries
        if entry["status"] == "applicable_blocked_missing_public_fixture"
    )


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


def test_candidate_bound_result_is_strict_and_does_not_vacuously_pass():
    text = RESULT_PATH.read_text(encoding="utf-8")
    assert "NaN" not in text
    assert "Infinity" not in text
    result = json.loads(text)
    assert result["correctness"] == {
        "applicable_blocked": 4,
        "counts_by_status": {
            "applicable_blocked_missing_public_fixture": 4,
            "not_applicable_product_mismatch": 6,
            "not_applicable_public_surface": 18,
        },
        "public_correctness_pass": False,
        "status": "blocked_missing_candidate_neutral_typed_fixture",
        "total_contract_entries": 28,
        "value_checked": 0,
    }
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
