from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "benchmark/quspin-q07-reference-evaluator-integration-v1.json"

EXPECTED_BASE = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/ad-shadows-bench.git",
    "commit": "267f2326fe815f1f34926508ae1ac12d9376e95f",
    "tree": "ae4906cd172a9579ca8325f486155cdf1d707d38",
}
EXPECTED_SOURCE = {
    "branch": "contrib/quspin/workflow-benchmark-20260826",
    "commit": "3cd9d204ab25a4d951f7ede4fa2de213c1d3c9ff",
    "tree": "6f7a7fb77dbdb95a46199f870ab896b54e98d331",
}
EXPECTED_TESTS = {
    "tests/test_adbc_quspin_07_spatial_independent_review.py",
    "tests/test_quspin_performance_q07_spatial.py",
    "tests/test_quspin_q07_spatial_candidate_runner.py",
    "tests/test_quspin_q07_spatial_workflow.py",
}
SANITIZED_PATH = "tests/test_quspin_q07_spatial_candidate_runner.py"


def _git_blob_oid(payload: bytes) -> str:
    header = f"blob {len(payload)}\0".encode("ascii")
    return hashlib.sha1(header + payload).hexdigest()


def test_q07_integration_manifest_binds_allowlist_dependencies_and_nonclaims() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["integration_status"] == (
        "candidate_independent_reference_and_neutral_evaluator_only"
    )
    assert manifest["base"] == EXPECTED_BASE
    assert {
        key: manifest["source"][key] for key in EXPECTED_SOURCE
    } == EXPECTED_SOURCE

    dependencies = manifest["base_dependencies"]
    assert [entry["path"] for entry in dependencies] == sorted(
        entry["path"] for entry in dependencies
    )
    for entry in dependencies:
        payload = (ROOT / entry["path"]).read_bytes()
        assert entry["mode"] == "100644"
        assert _git_blob_oid(payload) == entry["git_blob_oid"]
        assert hashlib.sha256(payload).hexdigest() == entry["sha256"]

    allowlist = manifest["allowlist"]
    assert len(allowlist) == 19
    paths = [entry["path"] for entry in allowlist]
    assert paths == sorted(paths)
    assert len(paths) == len(set(paths))
    assert {entry["path"] for entry in allowlist if entry["projection"].startswith("sanitized_")} == {
        SANITIZED_PATH
    }

    for entry in allowlist:
        relative = PurePosixPath(entry["path"])
        assert not relative.is_absolute()
        assert ".." not in relative.parts
        assert entry["mode"] == "100644"
        payload = (ROOT / relative).read_bytes()
        assert _git_blob_oid(payload) == entry["integrated_git_blob_oid"]
        assert hashlib.sha256(payload).hexdigest() == entry["integrated_sha256"]
        if entry["projection"] == "exact_current_source_blob":
            assert entry["source_git_blob_oid"] == entry["integrated_git_blob_oid"]
            assert entry["source_sha256"] == entry["integrated_sha256"]
        else:
            assert entry["projection"] == "sanitized_historical_candidate_fixture"
            assert entry["source_git_blob_oid"] != entry["integrated_git_blob_oid"]
            assert entry["source_sha256"] != entry["integrated_sha256"]

    sanitized = (ROOT / SANITIZED_PATH).read_text(encoding="utf-8")
    assert "b53d83f6" not in sanitized
    assert "formal-485a373" not in sanitized
    assert "synthetic-test-only" in sanitized

    gate = manifest["verification_gate"]
    assert gate["expected_test_count"] == 48
    assert set(gate["test_paths"]) == EXPECTED_TESTS
    assert gate["frozen_environment"] == {
        "python": "3.12.3",
        "numpy": "2.3.3",
        "scipy": "1.16.2",
    }
    assert EXPECTED_TESTS <= set(paths)

    excluded = manifest["excluded"]
    assert "adapters/candidates/quspin_ad_v012_q07.py" in excluded["paths"]
    assert not any(path.startswith("evidence/probes/quspin-ad-v012-q07-spatial/") for path in paths)
    assert "benchmark/problems_extra.json" not in paths
    assert not any("/adbc-quspin-04/" in f"/{path}/" for path in paths)
    assert not any("/adbc-quspin-18/" in f"/{path}/" for path in paths)
    assert not any("/adbc-quspin-20/" in f"/{path}/" for path in paths)

    nonclaims = manifest["nonclaims"]
    for key in (
        "candidate_accessed",
        "candidate_imported",
        "candidate_executed",
        "candidate_pass",
        "candidate_fail",
        "candidate_conclusion_available",
        "performance_measured",
        "fresh_independent_integration_review",
        "evaluator_execution_authorized",
    ):
        assert nonclaims[key] is False
    assert nonclaims["performance_trial_count"] == 0
