from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "benchmark/quspin-ad-public-unit-integration-v1.json"

EXPECTED_BASE = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/ad-shadows-bench.git",
    "commit": "fe3808fbd71123ac7360066f7ca571fb6382ba92",
    "tree": "3d4c67dfc7428535d915a72cc7bdbf15ef74eb19",
}
EXPECTED_SOURCE = {
    "branch": "contrib/quspin/workflow-benchmark-20260826",
    "commit": "3cd9d204ab25a4d951f7ede4fa2de213c1d3c9ff",
    "tree": "6f7a7fb77dbdb95a46199f870ab896b54e98d331",
}
EXPECTED_GATE_TESTS = {
    "tests/test_quspin_ad_v012_unit_formal_manifest_repair.py",
    "tests/test_quspin_ad_v012_unit_evaluator_result_classification_repair.py",
    "tests/test_quspin_ad_public_unit_evaluator.py",
    "tests/test_quspin_ad_public_unit_evaluator_fix_independent_review.py",
    "tests/test_quspin_ad_public_unit_json_roundtrip_partition_repair.py",
}
EXPECTED_EXCLUDED_REVIEW_TESTS = {
    "tests/test_quspin_ad_public_unit_evaluator_repair_pass_review.py",
    "tests/test_quspin_ad_v012_unit_evaluation_independent_review.py",
}


def _git_blob_oid(payload: bytes) -> str:
    header = f"blob {len(payload)}\0".encode("ascii")
    return hashlib.sha1(header + payload).hexdigest()


def test_quspin_public_unit_integration_manifest_binds_current_blobs_and_scope() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert manifest["integration_status"] == "mechanics_blob_binding_only"
    assert manifest["base"] == EXPECTED_BASE
    assert {
        key: manifest["source"][key] for key in EXPECTED_SOURCE
    } == EXPECTED_SOURCE

    allowlist = manifest["allowlist"]
    assert len(allowlist) == 15
    paths = [entry["path"] for entry in allowlist]
    assert paths == sorted(paths)
    assert len(paths) == len(set(paths))

    for entry in allowlist:
        relative = PurePosixPath(entry["path"])
        assert not relative.is_absolute()
        assert ".." not in relative.parts
        assert entry["mode"] == "100644"

        payload = (ROOT / relative).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == entry["sha256"]
        assert _git_blob_oid(payload) == entry["git_blob_oid"]

    gate = manifest["mechanics_gate"]
    assert gate["expected_test_count"] == 104
    assert set(gate["test_paths"]) == EXPECTED_GATE_TESTS
    assert EXPECTED_GATE_TESTS <= set(paths)

    excluded = manifest["excluded"]
    assert set(excluded["hardcoded_historical_commit_review_tests"]) == (
        EXPECTED_EXCLUDED_REVIEW_TESTS
    )
    assert EXPECTED_EXCLUDED_REVIEW_TESTS.isdisjoint(paths)
    assert "benchmark/problems_extra.json" not in paths
    assert not any(path.startswith("docs/") for path in paths)
    assert not any("/adbc-quspin-04/" in f"/{path}/" for path in paths)
    assert not any("/adbc-quspin-07/" in f"/{path}/" for path in paths)
    assert not any("/adbc-quspin-18/" in f"/{path}/" for path in paths)
    assert not any("/adbc-quspin-20/" in f"/{path}/" for path in paths)
    assert not any("/formal-" in f"/{path}" for path in paths)

    nonclaims = manifest["nonclaims"]
    assert nonclaims["fresh_independent_review"] is False
    assert nonclaims["acceptance"] is False
    assert nonclaims["candidate_fifteen_of_fifteen"] is False
    assert nonclaims["workflow_or_performance_result"] is False
    assert nonclaims["calibration_rerun_status"] == (
        "not_run_frozen_environment_not_provisioned"
    )
