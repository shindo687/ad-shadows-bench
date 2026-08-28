"""Target-tree gate for the bounded Q18 clean-room integration."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_RELATIVE = (
    "evidence/probes/adbc-quspin-18/"
    "cleanroom-integration-manifest-20260828.json"
)
MANIFEST_PATH = ROOT / MANIFEST_RELATIVE
TEST_RELATIVE = "tests/test_adbc_quspin_18_cleanroom_integration.py"


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise AssertionError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _manifest() -> dict[str, Any]:
    return json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=lambda token: (_ for _ in ()).throw(
            AssertionError(f"non-finite JSON token: {token}")
        ),
    )


def _git(*args: str, binary: bool = False) -> bytes | str:
    return subprocess.check_output(
        ["git", *args], cwd=ROOT, text=not binary
    )


def _source_bytes(commit: str, relative: str) -> bytes:
    token = PurePosixPath(relative)
    assert not token.is_absolute() and ".." not in token.parts
    return _git("show", f"{commit}:{relative}", binary=True)


def _identity(data: bytes) -> dict[str, Any]:
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": hashlib.sha1(
            f"blob {len(data)}\0".encode("ascii") + data,
            usedforsecurity=False,
        ).hexdigest(),
        "size_bytes": len(data),
    }


def test_manifest_freezes_exact_base_source_scope_and_nonclaims() -> None:
    manifest = _manifest()
    assert manifest["schema_version"] == (
        "adbc-quspin-18-cleanroom-integration-v1"
    )
    assert manifest["target_base"] == {
        "branch": "master",
        "commit": "cf681ed6d475362047438fb917071faf5d2031ef",
        "tree": "088494de496ec3cbd2b55eb75d28635c3c1066db",
    }
    assert manifest["source"] == {
        "branch": "contrib/quspin/workflow-benchmark-20260826",
        "commit": "3cd9d204ab25a4d951f7ede4fa2de213c1d3c9ff",
        "tree": "6f7a7fb77dbdb95a46199f870ab896b54e98d331",
        "authority_rule": "current blobs at the exact source commit only",
    }
    assert manifest["scope"] == {
        "allowlist_count": 39,
        "authority": (
            "candidate-independent Q18 reviewed specification, L4/P3 numerical "
            "reference, and closed scale-feasibility status"
        ),
        "registered_execution_scale": "L4_P3",
        "other_scales": "not registered and not run",
    }
    assert manifest["action_counts"] == {
        "candidate_repository_read_count": 0,
        "candidate_artifact_read_count": 0,
        "candidate_import_count": 0,
        "candidate_call_count": 0,
        "performance_timing_count": 0,
        "official_performance_trial_count": 0,
    }
    assert manifest["claim_status"]["candidate_correctness"] == "not_run"
    assert all(
        manifest["claim_status"][key] == "not_established"
        for key in (
            "acceleration",
            "parameter_scaling",
            "system_size_scaling",
            "newly_tractable_capability",
        )
    )


def test_every_allowlisted_file_is_the_exact_current_source_blob() -> None:
    manifest = _manifest()
    source_commit = manifest["source"]["commit"]
    bindings = manifest["source_files"]
    paths = [item["path"] for item in bindings]
    assert len(paths) == len(set(paths)) == 39
    for binding in bindings:
        relative = binding["path"]
        source = _source_bytes(source_commit, relative)
        target = ROOT / relative
        assert target.is_file() and not target.is_symlink()
        assert _identity(source) == {
            key: binding[key] for key in ("sha256", "git_blob", "size_bytes")
        }
        assert target.read_bytes() == source


def test_zero_content_sanitization_preserves_frozen_eof_identities() -> None:
    manifest = _manifest()
    sanitization = manifest["sanitization"]
    assert sanitization == {
        "content_sanitization_count": 0,
        "source_blobs_preserved_byte_exact": True,
        "retained_terminal_eof_blank_lines": [
            "docs/performance/quspin/adbc-quspin-18-scale-plan-v2.md",
            "tests/test_adbc_quspin_18_scale_feasibility_maintenance_v3.py",
            "tests/test_adbc_quspin_18_scale_feasibility_review.py",
        ],
        "retention_reason": (
            "the bytes are frozen by append-only review identities and the "
            "focused staged diff check passes without rewriting them"
        ),
        "historical_review_records_rewritten": False,
        "scientific_values_changed": False,
    }
    for relative in sanitization["retained_terminal_eof_blank_lines"]:
        assert (ROOT / relative).read_bytes().endswith(b"\n\n")
    assert manifest["diff_review"] == {
        "focused_staged_diff_check": "PASS",
        "focused_check_command": (
            "git -c core.whitespace=-blank-at-eof diff --cached --check"
        ),
        "base_owned_excluded_paths": [
            "adapters/quspin_q07_spatial_workflow.py",
            "benchmark/adbc-quspin-07-spatial-candidate-correctness-v1.json",
            "benchmark/adbc-quspin-07-spatial-candidate-correctness-v1.schema.json",
            "benchmark/adbc-quspin-07-spatial-candidate-result-v1.schema.json",
            "benchmark/adbc-quspin-07-spatial-v1.json",
            "benchmark/quspin-q07-reference-evaluator-integration-v1.json",
            "docs/performance/quspin/adbc-quspin-07-spatial-v1.md",
            "evidence/inputs/adbc-quspin-07/input.json",
            "evidence/probes/adbc-quspin-07/artifacts/independent-reference-outputs.npz",
            "evidence/probes/adbc-quspin-07/external-review-20260827.json",
            "evidence/probes/adbc-quspin-07/spatial-formal-20260828.json",
            "evidence/probes/adbc-quspin-07/spatial-independent-review-20260828.json",
            "src/ad_shadows_bench/quspin_performance_q07_spatial.py",
            "src/ad_shadows_bench/quspin_workflow_07_independent.py",
            "tests/test_adbc_quspin_07_spatial_independent_review.py",
            "tests/test_quspin_performance_q07_spatial.py",
            "tests/test_quspin_q07_reference_evaluator_integration.py",
            "tests/test_quspin_q07_spatial_candidate_runner.py",
            "tests/test_quspin_q07_spatial_workflow.py",
            "tools/check_quspin_performance_q07_spatial.py",
            "tools/check_quspin_q07_spatial_candidate_correctness.py",
            "adapters/quspin_v1_release_public_unit.py",
            "benchmark/quspin-v1-release-public-unit/README.md",
            "benchmark/quspin-v1-release-public-unit/STAGE_A_STATUS.md",
            "benchmark/quspin-v1-release-public-unit/calibration-v1.json",
            "benchmark/quspin-v1-release-public-unit/calibration-v1.schema.json",
            "benchmark/quspin-v1-release-public-unit/candidate-observation-v1.schema.json",
            "benchmark/quspin-v1-release-public-unit/case-bundle-v1.json",
            "benchmark/quspin-v1-release-public-unit/case-bundle-v1.schema.json",
            "benchmark/quspin-v1-release-public-unit/public-surface-v1.json",
            "benchmark/quspin-v1-release-public-unit/public-surface-v1.schema.json",
            "src/ad_shadows_bench/quspin_v1_release_reference.py",
            "tests/test_quspin_v1_release_stage_a.py",
            "tools/check_quspin_v1_release_stage_a.py",
        ],
        "default_blank_at_eof_diagnostics": [
            "docs/performance/quspin/adbc-quspin-18-scale-plan-v2.md:60",
            "tests/test_adbc_quspin_18_scale_feasibility_maintenance_v3.py:355",
            "tests/test_adbc_quspin_18_scale_feasibility_review.py:160",
        ],
        "exception_scope": (
            "only the three byte-exact frozen blank-at-eof identities"
        ),
        "whole_source_branch_diff_warning_role": (
            "out_of_scope_observation_not_a_focused_MR_blocker"
        ),
        "source_branch_test_pass_is_integration_acceptance": False,
    }


def test_target_delta_is_exactly_the_allowlist_plus_neutral_gate() -> None:
    manifest = _manifest()
    base = manifest["target_base"]["commit"]
    committed = set(_git("diff", "--name-only", base, "HEAD").splitlines())
    staged = set(
        _git("diff", "--cached", "--name-only", base).splitlines()
    )
    untracked = set(
        _git("ls-files", "--others", "--exclude-standard").splitlines()
    )
    observed = committed | staged | untracked
    expected = {item["path"] for item in manifest["source_files"]}
    expected.update({MANIFEST_RELATIVE, TEST_RELATIVE})
    assert manifest["integration_files"] == [MANIFEST_RELATIVE, TEST_RELATIVE]
    assert observed == expected
    base_owned = set(manifest["diff_review"]["base_owned_excluded_paths"])
    assert len(base_owned) == 34
    assert observed.isdisjoint(base_owned)
    for relative in base_owned:
        assert (ROOT / relative).is_file()


def test_candidate_other_problem_and_performance_surfaces_are_absent() -> None:
    manifest = _manifest()
    paths = {item["path"] for item in manifest["source_files"]}
    forbidden_exact = {
        "README.md",
        "HANDOFF_QUSPIN_WORKFLOW_POOL.md",
        "benchmark/problems_extra.json",
    }
    assert paths.isdisjoint(forbidden_exact)
    for relative in paths:
        assert "adbc-quspin-04" not in relative
        assert "adbc-quspin-07" not in relative
        assert "adbc-quspin-20" not in relative
        assert not relative.startswith("adapters/candidates/")
    assert manifest["excluded"] == [
        "README.md",
        "HANDOFF_QUSPIN_WORKFLOW_POOL.md",
        "benchmark/problems_extra.json",
        "Q04",
        "Q07",
        "Q20",
        "Candidate adapters and Candidate results",
        "performance measurements and performance conclusions",
        "all other QuSpin workflow-pool material",
    ]
