"""Target-tree gate for the bounded Q18 clean-room integration."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
from typing import Any

import pytest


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


def _git(
    *args: str, root: Path = ROOT, binary: bool = False
) -> bytes | str:
    return subprocess.check_output(
        ["git", *args], cwd=root, text=not binary
    )


def _source_bytes(
    commit: str, relative: str, *, root: Path = ROOT
) -> bytes:
    token = PurePosixPath(relative)
    assert not token.is_absolute() and ".." not in token.parts
    return _git("show", f"{commit}:{relative}", root=root, binary=True)


def _identity(data: bytes) -> dict[str, Any]:
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": hashlib.sha1(
            f"blob {len(data)}\0".encode("ascii") + data,
            usedforsecurity=False,
        ).hexdigest(),
        "size_bytes": len(data),
    }


def _expected_integration_paths(manifest: dict[str, Any]) -> set[str]:
    expected = {item["path"] for item in manifest["source_files"]}
    expected.update(manifest["integration_files"])
    return expected


def _assert_current_source_blobs(
    manifest: dict[str, Any], *, root: Path = ROOT
) -> None:
    source_commit = manifest["source"]["commit"]
    for binding in manifest["source_files"]:
        relative = binding["path"]
        source = _source_bytes(source_commit, relative, root=root)
        target = root / relative
        assert target.is_file() and not target.is_symlink()
        assert _identity(source) == {
            key: binding[key]
            for key in ("sha256", "git_blob", "size_bytes")
        }
        assert target.read_bytes() == source


def _assert_historical_target_integration(
    manifest: dict[str, Any], *, root: Path = ROOT
) -> set[str]:
    base = manifest["target_base"]
    historical = manifest["historical_target_integration"]
    reviewed_source = historical["reviewed_source_commit"]
    merge_commit = historical["merge_commit"]

    assert _git(
        "rev-parse", f"{base['commit']}^{{tree}}", root=root
    ).strip() == base["tree"]
    assert _git(
        "rev-parse", f"{reviewed_source}^{{tree}}", root=root
    ).strip() == historical["reviewed_source_tree"]
    assert _git(
        "rev-parse", f"{merge_commit}^{{tree}}", root=root
    ).strip() == historical["merge_tree"]
    assert historical["reviewed_source_tree"] == historical["merge_tree"]

    ancestry = _git(
        "rev-list", "--parents", "-n", "1", merge_commit, root=root
    ).split()
    assert ancestry == [merge_commit, *historical["merge_parents"]]
    assert historical["merge_parents"] == [
        base["commit"],
        reviewed_source,
    ]

    observed = set(
        _git(
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "-r",
            base["commit"],
            reviewed_source,
            root=root,
        ).splitlines()
    )
    assert observed == _expected_integration_paths(manifest)
    return observed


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
    assert manifest["historical_target_integration"] == {
        "reviewed_source_commit": (
            "dfa3c57e8c4d7bce02101b719b58e055df07fe8c"
        ),
        "reviewed_source_tree": (
            "4910ad03e71e0594890c9d0ee64c03bf1df4a07f"
        ),
        "merge_commit": "246594e6fa9b31f1cba5048468d1a2d7f4c4b9ec",
        "merge_parents": [
            "cf681ed6d475362047438fb917071faf5d2031ef",
            "dfa3c57e8c4d7bce02101b719b58e055df07fe8c",
        ],
        "merge_tree": "4910ad03e71e0594890c9d0ee64c03bf1df4a07f",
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
    bindings = manifest["source_files"]
    paths = [item["path"] for item in bindings]
    assert len(paths) == len(set(paths)) == 39
    _assert_current_source_blobs(manifest)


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
    assert manifest["integration_files"] == [MANIFEST_RELATIVE, TEST_RELATIVE]
    observed = _assert_historical_target_integration(manifest)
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


def _commit(root: Path, message: str) -> str:
    subprocess.check_call(["git", "add", "-A"], cwd=root)
    subprocess.check_call(
        ["git", "commit", "-q", "-m", message], cwd=root
    )
    return _git("rev-parse", "HEAD", root=root).strip()


@pytest.fixture
def historical_integration_repo(tmp_path: Path) -> tuple[Path, dict[str, Any]]:
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.check_call(["git", "init", "-q"], cwd=root)
    subprocess.check_call(
        ["git", "config", "user.name", "Q18 regression"], cwd=root
    )
    subprocess.check_call(
        ["git", "config", "user.email", "q18@example.invalid"], cwd=root
    )

    (root / "base.txt").write_text("base\n", encoding="utf-8")
    base_commit = _commit(root, "base")
    base_tree = _git(
        "rev-parse", f"{base_commit}^{{tree}}", root=root
    ).strip()

    source_path = "q18/reference.json"
    manifest_path = "evidence/q18/manifest.json"
    gate_path = "tests/test_q18_gate.py"
    for relative, content in (
        (source_path, b'{"reference": 18}\n'),
        (manifest_path, b'{"scope": "q18"}\n'),
        (gate_path, b"def test_q18(): pass\n"),
    ):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    reviewed_source = _commit(root, "reviewed Q18 source")
    reviewed_tree = _git(
        "rev-parse", f"{reviewed_source}^{{tree}}", root=root
    ).strip()
    merge_commit = _git(
        "commit-tree",
        reviewed_tree,
        "-p",
        base_commit,
        "-p",
        reviewed_source,
        root=root,
    ).strip()
    subprocess.check_call(
        ["git", "checkout", "-q", "-B", "master", merge_commit], cwd=root
    )

    later_path = root / "benchmark" / "brian2.json"
    later_path.parent.mkdir(parents=True)
    later_path.write_text('{"later": true}\n', encoding="utf-8")
    later_commit = _commit(root, "unrelated later contribution")
    later_tree = _git(
        "rev-parse", f"{later_commit}^{{tree}}", root=root
    ).strip()
    wrong_merge = _git(
        "commit-tree",
        later_tree,
        "-p",
        base_commit,
        "-p",
        later_commit,
        root=root,
    ).strip()

    source_bytes = (root / source_path).read_bytes()
    manifest = {
        "target_base": {"commit": base_commit, "tree": base_tree},
        "source": {"commit": reviewed_source},
        "historical_target_integration": {
            "reviewed_source_commit": reviewed_source,
            "reviewed_source_tree": reviewed_tree,
            "merge_commit": merge_commit,
            "merge_parents": [base_commit, reviewed_source],
            "merge_tree": reviewed_tree,
        },
        "source_files": [
            {"path": source_path, **_identity(source_bytes)}
        ],
        "integration_files": [manifest_path, gate_path],
        "regression": {
            "later_commit": later_commit,
            "later_tree": later_tree,
            "wrong_merge": wrong_merge,
        },
    }
    return root, manifest


def test_historical_gate_allows_unrelated_later_contribution(
    historical_integration_repo: tuple[Path, dict[str, Any]],
) -> None:
    root, manifest = historical_integration_repo
    assert (root / "benchmark/brian2.json").is_file()
    _assert_historical_target_integration(manifest, root=root)
    _assert_current_source_blobs(manifest, root=root)


def test_historical_gate_rejects_tampered_q18_blob(
    historical_integration_repo: tuple[Path, dict[str, Any]],
) -> None:
    root, manifest = historical_integration_repo
    (root / manifest["source_files"][0]["path"]).write_text(
        "tampered\n", encoding="utf-8"
    )
    with pytest.raises(AssertionError):
        _assert_current_source_blobs(manifest, root=root)


def test_historical_gate_rejects_wrong_historical_delta(
    historical_integration_repo: tuple[Path, dict[str, Any]],
) -> None:
    root, manifest = historical_integration_repo
    wrong = deepcopy(manifest)
    regression = wrong["regression"]
    historical = wrong["historical_target_integration"]
    historical["reviewed_source_commit"] = regression["later_commit"]
    historical["reviewed_source_tree"] = regression["later_tree"]
    historical["merge_commit"] = regression["wrong_merge"]
    historical["merge_parents"][1] = regression["later_commit"]
    historical["merge_tree"] = regression["later_tree"]
    with pytest.raises(AssertionError):
        _assert_historical_target_integration(wrong, root=root)
