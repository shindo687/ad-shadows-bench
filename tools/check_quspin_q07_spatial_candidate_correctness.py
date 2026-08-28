#!/usr/bin/env python3
"""Evaluate one immutable Candidate on the frozen Q07 spatial workflow.

All benchmark-source, scientific-authority, and independently reviewed unit
gates run before the Candidate adapter is imported.  The command records raw
arrays but no execution duration.  It is not a performance runner.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib
from importlib import metadata as importlib_metadata
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Any, Mapping
import zipfile


THREAD_VARIABLES = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)
for _name in THREAD_VARIABLES:
    os.environ[_name] = "1"

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for _directory in (ROOT, SRC):
    if str(_directory) not in sys.path:
        sys.path.insert(0, str(_directory))

import jsonschema  # noqa: E402
import numpy as np  # noqa: E402

from adapters.quspin_q07_spatial_workflow import (  # noqa: E402
    run_candidate_correctness_with_arrays,
)


EXECUTION_ACKNOWLEDGEMENT = (
    "I_UNDERSTAND_THIS_IMPORTS_AND_EVALUATES_ONE_REVIEWED_CANDIDATE"
)
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
CONTRACT_PATH = "benchmark/adbc-quspin-07-spatial-candidate-correctness-v1.json"
SCHEMA_PATH = (
    "benchmark/adbc-quspin-07-spatial-candidate-correctness-v1.schema.json"
)
RESULT_SCHEMA_PATH = "benchmark/adbc-quspin-07-spatial-candidate-result-v1.schema.json"
SOURCE_PATHS = {
    "candidate_correctness_contract": CONTRACT_PATH,
    "candidate_correctness_schema": SCHEMA_PATH,
    "candidate_correctness_result_schema": RESULT_SCHEMA_PATH,
    "candidate_neutral_core": "adapters/quspin_q07_spatial_workflow.py",
    "generic_evaluator": "tools/check_quspin_q07_spatial_candidate_correctness.py",
    "candidate_public_unit_protocol": "adapters/quspin_public_unit.py",
    "strong_reference_implementation": (
        "src/ad_shadows_bench/quspin_performance_q07_spatial.py"
    ),
    "independent_site_hamiltonian": (
        "src/ad_shadows_bench/quspin_workflow_07_independent.py"
    ),
}


class Q07RunnerError(RuntimeError):
    """Raised when a pre-Candidate evidence or output gate fails."""


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize finite public evidence deterministically."""

    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise Q07RunnerError("Q07 public evidence is not canonical JSON") from error


def validate_public_receipt_hygiene(receipt: Mapping[str, Any]) -> None:
    """Reject local paths and common credential markers from public evidence."""

    encoded = canonical_json_bytes(receipt).decode("ascii").lower()
    forbidden = (
        "/home/",
        "/mnt/",
        "/tmp/",
        "gl" + "pat-",
        "authorization:" + " bearer",
        "access" + "_token",
        "private" + " key-----",
    )
    if any(marker in encoded for marker in forbidden) or re.search(
        r'(?:^|[\s=:"])(?:[a-z]:[\\/]|\\\\)', encoded
    ):
        raise Q07RunnerError("Q07 public receipt contains a local path or credential marker")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git(root: Path, *arguments: str) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *arguments],
            check=True,
            text=True,
            capture_output=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise Q07RunnerError("cannot verify benchmark Git identity") from error
    return completed.stdout.strip()


def _git_bytes(root: Path, commit: str, path: str) -> bytes:
    try:
        return subprocess.run(
            ["git", "-C", str(root), "show", f"{commit}:{path}"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise Q07RunnerError("cannot read reviewed benchmark source bytes") from error


def _is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    completed = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", ancestor, descendant],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode not in {0, 1}:
        raise Q07RunnerError("cannot verify benchmark Git ancestry")
    return completed.returncode == 0


def _repository_path(root: Path, value: str, *, label: str) -> Path:
    raw = Path(value)
    if raw.is_absolute() or ".." in raw.parts or not raw.parts:
        raise Q07RunnerError(f"{label} must be a repository-relative path")
    resolved = (root / raw).resolve(strict=True)
    if root != resolved and root not in resolved.parents:
        raise Q07RunnerError(f"{label} escapes the benchmark repository")
    return resolved


def _reviewed_cli_authority_paths(
    root: Path,
    *,
    contract: str,
    schema: str,
    result_schema: str,
) -> tuple[Path, Path, Path]:
    """Resolve CLI authorities and require the independently reviewed files."""

    resolved: list[Path] = []
    for label, supplied, reviewed in (
        ("contract", contract, CONTRACT_PATH),
        ("schema", schema, SCHEMA_PATH),
        ("result schema", result_schema, RESULT_SCHEMA_PATH),
    ):
        supplied_path = _repository_path(root, supplied, label=label)
        reviewed_path = _repository_path(
            root, reviewed, label=f"reviewed {label}"
        )
        if supplied_path != reviewed_path:
            raise Q07RunnerError(
                f"Q07 {label} CLI path differs from the reviewed authority"
            )
        resolved.append(reviewed_path)
    return resolved[0], resolved[1], resolved[2]


def _load_json(path: Path) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = value
        return result

    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"non-finite JSON token: {token}")
            ),
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise Q07RunnerError("cannot read strict JSON authority") from error
    if not isinstance(value, dict):
        raise Q07RunnerError("JSON authority must be an object")
    return value


def _portable(root: Path, path: Path) -> str:
    try:
        return path.resolve(strict=True).relative_to(root).as_posix()
    except (OSError, ValueError) as error:
        raise Q07RunnerError("Q07 evidence path is not repository-relative") from error


def _executed_artifact(receipt: Mapping[str, Any]) -> Mapping[str, Any]:
    candidate = receipt.get("candidate")
    artifacts = candidate.get("artifacts") if isinstance(candidate, Mapping) else None
    if not isinstance(artifacts, list):
        raise Q07RunnerError("unit receipt Candidate artifact list is absent")
    executed = [
        item
        for item in artifacts
        if isinstance(item, Mapping) and item.get("executed_package") is True
    ]
    if len(executed) != 1:
        raise Q07RunnerError("unit receipt must identify one executed Candidate artifact")
    return executed[0]


def _verify_unit_prerequisite(
    root: Path,
    contract: Mapping[str, Any],
    *,
    unit_receipt_path: Path,
    unit_receipt_sha256: str,
    unit_review_path: Path,
    unit_review_sha256: str,
    candidate_identity: Mapping[str, str],
) -> dict[str, Any]:
    """Verify a complete release-surface unit result without freezing its size."""

    for label, expected, path in (
        ("unit receipt", unit_receipt_sha256, unit_receipt_path),
        ("unit review", unit_review_sha256, unit_review_path),
    ):
        if HEX64.fullmatch(expected) is None or _sha256_file(path) != expected:
            raise Q07RunnerError(f"{label} bytes differ from the supplied identity")
    receipt = _load_json(unit_receipt_path)
    review = _load_json(unit_review_path)
    if not str(receipt.get("schema_version", "")).endswith(
        "unit-evaluation-receipt-v1"
    ) or any(
        receipt.get(name) != "pass"
        for name in ("outcome", "scientific_outcome", "interface_validation_outcome")
    ):
        raise Q07RunnerError("unit receipt did not pass all correctness dimensions")
    summary = receipt.get("summary")
    if not isinstance(summary, Mapping):
        raise Q07RunnerError("unit receipt summary is absent")
    denominator = summary.get("operation_denominator")
    if (
        isinstance(denominator, bool)
        or not isinstance(denominator, int)
        or denominator <= 0
        or summary.get("operations_evaluated") != denominator
        or summary.get("operations_passed") != denominator
        or summary.get("operations_failed") != 0
        or summary.get("no_omissions") is not True
    ):
        raise Q07RunnerError("unit receipt does not prove complete public-surface coverage")
    execution = receipt.get("execution")
    check_count = execution.get("formal_result_check_count") if isinstance(execution, Mapping) else None
    check_denominator = (
        execution.get("formal_result_check_denominator")
        if isinstance(execution, Mapping)
        else None
    )
    if (
        isinstance(check_count, bool)
        or not isinstance(check_count, int)
        or check_count <= 0
        or check_denominator != check_count
        or execution.get("formal_result_check_manifest_complete") is not True
        or execution.get("performance_timing_performed") is not False
        or isinstance(execution.get("performance_trial_count"), bool)
        or execution.get("performance_trial_count") != 0
    ):
        raise Q07RunnerError("unit receipt formal check ledger is incomplete")
    outcomes = receipt.get("interface_outcomes")
    if not isinstance(outcomes, list) or len(outcomes) != denominator:
        raise Q07RunnerError("unit receipt interface outcome inventory differs")
    by_operation: dict[str, Mapping[str, Any]] = {}
    formal_check_sum = 0
    required_check_sum = 0
    for item in outcomes:
        if not isinstance(item, Mapping) or not isinstance(item.get("operation"), str):
            raise Q07RunnerError("unit receipt interface outcome is invalid")
        operation = item["operation"]
        if operation in by_operation:
            raise Q07RunnerError("unit receipt interface outcome is duplicated")
        by_operation[operation] = item
        if (
            item.get("outcome") != "pass"
            or item.get("failed_checks") != []
            or isinstance(item.get("requirement_count"), bool)
            or not isinstance(item.get("requirement_count"), int)
            or item.get("requirement_count") <= 0
            or isinstance(item.get("requirements_passed"), bool)
            or not isinstance(item.get("requirements_passed"), int)
            or item.get("requirements_passed") != item.get("requirement_count")
            or isinstance(item.get("formal_result_check_count"), bool)
            or not isinstance(item.get("formal_result_check_count"), int)
            or item.get("formal_result_check_count") <= 0
            or isinstance(item.get("required_check_count"), bool)
            or not isinstance(item.get("required_check_count"), int)
            or item.get("required_check_count") <= 0
            or item.get("formal_result_check_count") != item.get("check_count")
            or item.get("formal_result_check_count") < item.get("required_check_count")
        ):
            raise Q07RunnerError("unit receipt contains an incomplete interface outcome")
        formal_check_sum += item["formal_result_check_count"]
        required_check_sum += item["required_check_count"]
    if (
        formal_check_sum != check_count
        or execution.get("check_count") != check_count
        or execution.get("required_evidence_count") != required_check_sum
        or execution.get("candidate_public_operations_called") != denominator
    ):
        raise Q07RunnerError("unit receipt interface ledger does not match its execution totals")
    required_operations = contract["unit_gate"]["required_workflow_operations"]
    if not set(required_operations) <= set(by_operation):
        raise Q07RunnerError("unit receipt lacks a Q07 workflow operation")
    candidate = receipt.get("candidate")
    if not isinstance(candidate, Mapping) or any(
        candidate.get(key) != candidate_identity[key]
        for key in ("commit", "tree", "version")
    ):
        raise Q07RunnerError("unit receipt Candidate identity differs")
    artifact = _executed_artifact(receipt)
    if artifact.get("sha256") != candidate_identity["artifact_sha256"]:
        raise Q07RunnerError("unit receipt Candidate artifact differs")

    gate = contract["unit_gate"]
    if (
        review.get("schema_version") != gate["review_schema_version"]
        or review.get("decision") != "PASS"
        or review.get("candidate_artifact_identity_verified") is not True
        or review.get("receipt_roundtrip_reaggregation_passed") is not True
        or review.get("performance_measured") is not False
        or isinstance(review.get("performance_trial_count"), bool)
        or review.get("performance_trial_count") != 0
    ):
        raise Q07RunnerError("unit result independent review is incomplete")
    binding = review.get("formal_receipt")
    expected_binding = {
        "path": _portable(root, unit_receipt_path),
        "sha256": unit_receipt_sha256,
        "size_bytes": unit_receipt_path.stat().st_size,
    }
    if not isinstance(binding, Mapping) or any(
        binding.get(key) != value for key, value in expected_binding.items()
    ):
        raise Q07RunnerError("unit review does not bind the exact formal receipt")
    review_candidate = review.get("candidate")
    if not isinstance(review_candidate, Mapping) or any(
        review_candidate.get(key) != value
        for key, value in {
            "commit": candidate_identity["commit"],
            "tree": candidate_identity["tree"],
            "version": candidate_identity["version"],
            "wheel_sha256": candidate_identity["artifact_sha256"],
        }.items()
    ):
        raise Q07RunnerError("unit review Candidate identity differs")
    recomputed = review.get("recomputed")
    expected_recomputed = {
        "outcome": "pass",
        "scientific_outcome": "pass",
        "interface_validation_outcome": "pass",
        "operation_denominator": denominator,
        "operations_evaluated": denominator,
        "operations_passed": denominator,
        "operations_failed": 0,
        "formal_check_denominator": check_count,
        "actual_check_count": check_count,
        "missing_check_count": 0,
        "unknown_check_count": 0,
        "duplicate_check_count": 0,
        "all_case_outcomes_pass": True,
        "all_formal_checks_pass": True,
        "all_interface_outcomes_pass": True,
        "candidate_public_operation_call_count": denominator,
    }
    if not isinstance(recomputed, Mapping) or any(
        recomputed.get(key) != value for key, value in expected_recomputed.items()
    ):
        raise Q07RunnerError("unit review recomputation does not prove completeness")
    environment = receipt.get("environment")
    dependencies = environment.get("dependencies") if isinstance(environment, Mapping) else None
    dependency_names = {
        "python",
        "numpy",
        "scipy",
        "jax",
        "jaxlib",
        "quspin",
        "quspin-ad",
    }
    if (
        not isinstance(dependencies, Mapping)
        or not dependency_names <= set(dependencies)
        or any(not isinstance(dependencies[name], str) for name in dependency_names)
        or dependencies.get("quspin-ad") != candidate_identity["version"]
        or environment.get("jax_enable_x64") is not True
    ):
        raise Q07RunnerError("unit receipt environment identity is incomplete")
    return {
        "receipt": {**expected_binding, "outcome": "pass"},
        "review": {
            "path": _portable(root, unit_review_path),
            "sha256": unit_review_sha256,
            "size_bytes": unit_review_path.stat().st_size,
            "decision": "PASS",
        },
        "operation_result": f"{denominator}/{denominator}",
        "formal_check_result": f"{check_count}/{check_count}",
        "required_workflow_operations": list(required_operations),
        "candidate_identity_matches": True,
        "frozen_environment": {
            "dependencies": {name: dependencies[name] for name in sorted(dependency_names)},
            "jax_enable_x64": True,
        },
    }


def _verify_contract(root: Path, contract_path: Path, schema_path: Path) -> dict[str, Any]:
    contract = _load_json(contract_path)
    schema = _load_json(schema_path)
    try:
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.Draft202012Validator(schema).validate(contract)
    except jsonschema.exceptions.ValidationError as error:
        raise Q07RunnerError("Q07 Candidate contract does not satisfy its schema") from error
    if contract.get("candidate_independent") is not True:
        raise Q07RunnerError("Q07 Candidate contract is not Candidate-independent")
    for role, binding in contract["authorities"].items():
        path = _repository_path(root, binding["path"], label=role)
        if (
            _sha256_file(path) != binding["sha256"]
            or path.stat().st_size != binding["size_bytes"]
        ):
            raise Q07RunnerError(f"Q07 scientific authority differs: {role}")
    review = _load_json(
        _repository_path(
            root,
            contract["authorities"]["independent_construction_review"]["path"],
            label="Q07 independent construction review",
        )
    )
    if review.get("review_decision", {}).get("decision") != "PASS":
        raise Q07RunnerError("Q07 independent construction review did not pass")
    return contract


def _verify_source_release(
    root: Path,
    *,
    review_path: Path,
    execution_commit: str,
    execution_tree: str,
    candidate_adapter_path: str,
    candidate_dependency_paths: tuple[str, ...],
) -> dict[str, Any]:
    if HEX40.fullmatch(execution_commit) is None or HEX40.fullmatch(execution_tree) is None:
        raise Q07RunnerError("Q07 benchmark commit or tree identity is invalid")
    if _git(root, "rev-parse", "HEAD^{commit}") != execution_commit:
        raise Q07RunnerError("Q07 execution commit differs")
    if _git(root, "rev-parse", "HEAD^{tree}") != execution_tree:
        raise Q07RunnerError("Q07 execution tree differs")
    if _git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise Q07RunnerError("Q07 benchmark checkout is not clean")
    relative_review = review_path.relative_to(root).as_posix()
    current_review_bytes = review_path.read_bytes()
    if _git_bytes(root, execution_commit, relative_review) != current_review_bytes:
        raise Q07RunnerError("Q07 source review is not tracked unchanged")
    review = _load_json(review_path)
    if (
        review.get("schema_version")
        != "adbc-quspin-07-spatial-evaluator-independent-review-v1"
        or review.get("decision") != "PASS"
        or review.get("problem_id") != "ADBC-QUSPIN-07"
        or review.get("workflow_id") != "QUSPIN-WF-04"
        or review.get("candidate_correctness_execution_authorized") is not True
    ):
        raise Q07RunnerError("Q07 source review does not authorize execution")
    performance_trials = review.get("performance_trial_count")
    if any(
        review.get(name) is not False
        for name in (
            "candidate_accessed",
            "candidate_imported",
            "candidate_executed",
            "performance_measured",
        )
    ) or isinstance(performance_trials, bool) or performance_trials != 0:
        raise Q07RunnerError("Q07 source review crossed the Candidate boundary")
    reviewed = review.get("reviewed_source", {})
    reviewed_commit = str(reviewed.get("commit", ""))
    reviewed_tree = str(reviewed.get("tree", ""))
    if (
        HEX40.fullmatch(reviewed_commit) is None
        or HEX40.fullmatch(reviewed_tree) is None
        or _git(root, "rev-parse", f"{reviewed_commit}^{{tree}}") != reviewed_tree
        or reviewed_commit == execution_commit
        or not _is_ancestor(root, reviewed_commit, execution_commit)
    ):
        raise Q07RunnerError("Q07 reviewed source is not a strict execution ancestor")
    all_candidate_paths = (candidate_adapter_path, *candidate_dependency_paths)
    if len(set(all_candidate_paths)) != len(all_candidate_paths) or any(
        Path(path).is_absolute()
        or ".." in Path(path).parts
        or not path.startswith("adapters/")
        or not path.endswith(".py")
        for path in all_candidate_paths
    ):
        raise Q07RunnerError("Q07 Candidate adapter dependency paths are invalid")
    expected_paths = {
        **SOURCE_PATHS,
        "candidate_public_adapter": candidate_adapter_path,
    }
    for index, path in enumerate(candidate_dependency_paths, start=1):
        expected_paths[f"candidate_dependency_{index:02d}"] = path
    bindings = review.get("bindings")
    if not isinstance(bindings, list):
        raise Q07RunnerError("Q07 source review bindings are absent")
    by_role = {
        item.get("role"): item
        for item in bindings
        if isinstance(item, dict) and isinstance(item.get("role"), str)
    }
    if len(by_role) != len(bindings) or set(by_role) != set(expected_paths):
        raise Q07RunnerError("Q07 source review binding roles differ")
    verified = []
    for role, relative in expected_paths.items():
        item = by_role[role]
        if item.get("path") != relative:
            raise Q07RunnerError(f"Q07 source review path differs: {role}")
        path = _repository_path(root, relative, label=role)
        current = path.read_bytes()
        reviewed_bytes = _git_bytes(root, reviewed_commit, relative)
        if (
            current != reviewed_bytes
            or _sha256_bytes(current) != item.get("sha256")
            or len(current) != item.get("size_bytes")
        ):
            raise Q07RunnerError(f"Q07 reviewed source bytes differ: {role}")
        verified.append(
            {
                "role": role,
                "path": relative,
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
        )
    return {
        "execution_commit": execution_commit,
        "execution_tree": execution_tree,
        "working_tree_clean": True,
        "reviewed_source_commit": reviewed_commit,
        "reviewed_source_tree": reviewed_tree,
        "review": {
            "path": relative_review,
            "sha256": _sha256_bytes(current_review_bytes),
            "size_bytes": len(current_review_bytes),
            "decision": "PASS",
        },
        "verified_bindings": verified,
    }


@dataclass
class _PinnedTarget:
    relative: str
    parent_path: Path
    parent_fd: int
    parent_device: int
    parent_inode: int
    filename: str

    def revalidate(self) -> None:
        descriptor = os.fstat(self.parent_fd)
        current = os.stat(self.parent_path, follow_symlinks=False)
        if stat.S_ISLNK(current.st_mode) or (
            descriptor.st_dev,
            descriptor.st_ino,
        ) != (current.st_dev, current.st_ino):
            raise Q07RunnerError("Q07 output parent directory identity changed")

    def write_exclusive(self, payload: bytes) -> None:
        self.revalidate()
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
        descriptor = os.open(self.filename, flags, 0o644, dir_fd=self.parent_fd)
        try:
            view = memoryview(payload)
            while view:
                written = os.write(descriptor, view)
                if written <= 0:
                    raise Q07RunnerError("Q07 output write did not progress")
                view = view[written:]
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        read_fd = os.open(
            self.filename,
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
            dir_fd=self.parent_fd,
        )
        try:
            observed = b""
            while True:
                block = os.read(read_fd, 1024 * 1024)
                if not block:
                    break
                observed += block
        finally:
            os.close(read_fd)
        if observed != payload:
            raise Q07RunnerError("Q07 output bytes differ after write")

    def close(self) -> None:
        try:
            os.close(self.parent_fd)
        except OSError:
            pass


def _pin_target(root: Path, value: str, *, label: str) -> _PinnedTarget:
    raw = Path(value)
    if raw.is_absolute() or ".." in raw.parts or len(raw.parts) < 2:
        raise Q07RunnerError(f"{label} must be a nested repository-relative path")
    parent = (root / raw.parent).resolve(strict=True)
    if root not in parent.parents:
        raise Q07RunnerError(f"{label} parent escapes the repository")
    for index, _partial in enumerate(raw.parent.parts, start=1):
        current = root.joinpath(*raw.parent.parts[:index])
        if current.is_symlink():
            raise Q07RunnerError(f"{label} parent contains a symbolic link")
    destination = parent / raw.name
    if destination.exists() or destination.is_symlink():
        raise Q07RunnerError(f"{label} already exists")
    descriptor = os.open(
        parent,
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
    )
    identity = os.fstat(descriptor)
    return _PinnedTarget(
        relative=raw.as_posix(),
        parent_path=parent,
        parent_fd=descriptor,
        parent_device=identity.st_dev,
        parent_inode=identity.st_ino,
        filename=raw.name,
    )


def _array_identity(value: Any) -> tuple[np.ndarray, dict[str, Any]]:
    array = np.array(np.asarray(value), copy=True, order="C")
    if array.dtype.hasobject:
        raise Q07RunnerError("Q07 Candidate array has object dtype")
    raw = array.tobytes(order="C")
    return array, {
        "shape": list(array.shape),
        "dtype": array.dtype.str,
        "element_count": int(array.size),
        "nbytes": int(array.nbytes),
        "c_order_bytes_sha256": _sha256_bytes(raw),
        "finite": bool(np.all(np.isfinite(array))),
        "c_contiguous": bool(array.flags.c_contiguous),
    }


def _build_archive(arrays: Mapping[str, np.ndarray]) -> tuple[bytes, dict[str, Any]]:
    members: dict[str, bytes] = {}
    identities: dict[str, Any] = {}
    for name, value in sorted(arrays.items()):
        array, identity = _array_identity(value)
        buffer = io.BytesIO()
        np.save(buffer, array, allow_pickle=False)
        member = f"arrays/{name}--{identity['c_order_bytes_sha256']}.npy"
        identities[name] = {**identity, "member": member}
        members[member] = buffer.getvalue()
    manifest = {
        "schema_version": "q07-spatial-candidate-array-archive-v1",
        "compression": "zip-deflate",
        "array_count": len(identities),
        "arrays": identities,
    }
    manifest_bytes = canonical_json_bytes(manifest)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, payload in [("manifest.json", manifest_bytes), *sorted(members.items())]:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payload)
    archive_bytes = output.getvalue()
    _validate_archive(archive_bytes, manifest)
    return archive_bytes, manifest


def _validate_archive(archive_bytes: bytes, manifest: Mapping[str, Any]) -> None:
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        if archive.testzip() is not None:
            raise Q07RunnerError("Q07 array archive CRC check failed")
        expected = {"manifest.json"} | {
            value["member"] for value in manifest["arrays"].values()
        }
        if set(archive.namelist()) != expected or len(archive.namelist()) != len(expected):
            raise Q07RunnerError("Q07 array archive member set differs")
        if archive.read("manifest.json") != canonical_json_bytes(manifest):
            raise Q07RunnerError("Q07 array archive manifest differs")
        for name, identity in manifest["arrays"].items():
            array = np.load(io.BytesIO(archive.read(identity["member"])), allow_pickle=False)
            _, observed = _array_identity(array)
            for key in (
                "shape",
                "dtype",
                "element_count",
                "nbytes",
                "c_order_bytes_sha256",
                "finite",
                "c_contiguous",
            ):
                if observed[key] != identity[key]:
                    raise Q07RunnerError(f"Q07 archived array identity differs: {name}")


def _environment(unit_gate: Mapping[str, Any]) -> dict[str, Any]:
    current = {
        "python": ".".join(str(value) for value in sys.version_info[:3]),
        "numpy": importlib_metadata.version("numpy"),
        "scipy": importlib_metadata.version("scipy"),
        "jax": importlib_metadata.version("jax"),
        "jaxlib": importlib_metadata.version("jaxlib"),
        "quspin": importlib_metadata.version("quspin"),
        "quspin-ad": importlib_metadata.version("quspin-ad"),
    }
    frozen = unit_gate["frozen_environment"]["dependencies"]
    if current != frozen:
        raise Q07RunnerError("Q07 execution environment differs from unit evidence")
    if any(os.environ.get(name) != "1" for name in THREAD_VARIABLES):
        raise Q07RunnerError("Q07 numerical-library thread limits differ")
    return {
        "python_implementation": sys.implementation.name,
        "dependencies": current,
        "jax_enable_x64_required": True,
        "thread_variables": {name: "1" for name in THREAD_VARIABLES},
        "executable_path_recorded": False,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", default=str(ROOT))
    parser.add_argument("--contract", default=CONTRACT_PATH)
    parser.add_argument("--schema", default=SCHEMA_PATH)
    parser.add_argument("--result-schema", default=RESULT_SCHEMA_PATH)
    parser.add_argument("--source-release-review", required=True)
    parser.add_argument("--benchmark-commit", required=True)
    parser.add_argument("--benchmark-tree", required=True)
    parser.add_argument("--candidate-adapter-path", required=True)
    parser.add_argument(
        "--candidate-dependency-path",
        action="append",
        default=[],
        help="Repeat for each additional repository-relative adapter dependency.",
    )
    parser.add_argument("--adapter-module", required=True)
    parser.add_argument("--candidate-repo", required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--candidate-tree", required=True)
    parser.add_argument("--candidate-version", required=True)
    parser.add_argument("--artifact-path", required=True)
    parser.add_argument("--artifact-sha256", required=True)
    parser.add_argument("--unit-receipt", required=True)
    parser.add_argument("--unit-receipt-sha256", required=True)
    parser.add_argument("--unit-review", required=True)
    parser.add_argument("--unit-review-sha256", required=True)
    parser.add_argument("--output-receipt", required=True)
    parser.add_argument("--output-archive", required=True)
    parser.add_argument("--execute-candidate-correctness", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    root = Path(arguments.repository_root).resolve(strict=True)
    if root != ROOT:
        raise Q07RunnerError("evaluator must execute from its own repository")
    contract_path, schema_path, result_schema_path = _reviewed_cli_authority_paths(
        root,
        contract=arguments.contract,
        schema=arguments.schema,
        result_schema=arguments.result_schema,
    )
    if arguments.execute_candidate_correctness != EXECUTION_ACKNOWLEDGEMENT:
        raise Q07RunnerError("exact Q07 Candidate execution acknowledgement is absent")
    if arguments.output_receipt == arguments.output_archive:
        raise Q07RunnerError("Q07 receipt and archive paths must differ")
    receipt_target: _PinnedTarget | None = None
    archive_target: _PinnedTarget | None = None
    try:
        receipt_target = _pin_target(root, arguments.output_receipt, label="receipt")
        archive_target = _pin_target(root, arguments.output_archive, label="archive")
        contract = _verify_contract(root, contract_path, schema_path)
        review_path = _repository_path(
            root, arguments.source_release_review, label="source review"
        )
        source_gate = _verify_source_release(
            root,
            review_path=review_path,
            execution_commit=arguments.benchmark_commit,
            execution_tree=arguments.benchmark_tree,
            candidate_adapter_path=arguments.candidate_adapter_path,
            candidate_dependency_paths=tuple(arguments.candidate_dependency_path),
        )
        identity = {
            "commit": arguments.candidate_commit,
            "tree": arguments.candidate_tree,
            "version": arguments.candidate_version,
            "artifact_sha256": arguments.artifact_sha256,
        }
        if (
            HEX40.fullmatch(identity["commit"]) is None
            or HEX40.fullmatch(identity["tree"]) is None
            or HEX64.fullmatch(identity["artifact_sha256"]) is None
        ):
            raise Q07RunnerError("Q07 Candidate identity is invalid")
        unit_gate = _verify_unit_prerequisite(
            root,
            contract,
            unit_receipt_path=_repository_path(root, arguments.unit_receipt, label="unit receipt"),
            unit_receipt_sha256=arguments.unit_receipt_sha256,
            unit_review_path=_repository_path(root, arguments.unit_review, label="unit review"),
            unit_review_sha256=arguments.unit_review_sha256,
            candidate_identity=identity,
        )
        environment = _environment(unit_gate)
        artifact = Path(arguments.artifact_path).expanduser().resolve(strict=True)
        if _sha256_file(artifact) != identity["artifact_sha256"]:
            raise Q07RunnerError("Q07 Candidate artifact bytes differ")
        if "quspin_ad" in sys.modules:
            raise Q07RunnerError("Q07 Candidate was imported before all preflight gates")
        module = importlib.import_module(arguments.adapter_module)
        expected_adapter = _repository_path(
            root, arguments.candidate_adapter_path, label="Candidate adapter"
        )
        if Path(module.__file__).resolve(strict=True) != expected_adapter:
            raise Q07RunnerError("Q07 Candidate adapter module path differs")

        def loader():
            return module.build_adapter(
                candidate_repo=arguments.candidate_repo,
                artifact_path=artifact,
                candidate_identity=identity,
            )

        result, raw_arrays = run_candidate_correctness_with_arrays(loader)
        candidate = result.get("candidate", {})
        for key, expected in {
            "candidate_commit": identity["commit"],
            "candidate_tree": identity["tree"],
            "candidate_version": identity["version"],
            "artifact_sha256": identity["artifact_sha256"],
        }.items():
            if candidate.get(key) != expected:
                raise Q07RunnerError("Q07 loaded Candidate identity differs")
        archive_bytes, manifest = _build_archive(raw_arrays)
        result.update(
            {
                "recorded_at_utc": datetime.now(timezone.utc)
                .replace(microsecond=0)
                .isoformat()
                .replace("+00:00", "Z"),
                "benchmark_source_gate": source_gate,
                "candidate_independent_contract": {
                    "path": CONTRACT_PATH,
                    "sha256": _sha256_file(contract_path),
                    "size_bytes": contract_path.stat().st_size,
                },
                "unit_prerequisite": unit_gate,
                "execution_environment": environment,
                "candidate_array_archive": {
                    "path": archive_target.relative,
                    "sha256": _sha256_bytes(archive_bytes),
                    "size_bytes": len(archive_bytes),
                    "manifest": manifest,
                },
            }
        )
        result_schema = _load_json(result_schema_path)
        try:
            jsonschema.Draft202012Validator.check_schema(result_schema)
            jsonschema.Draft202012Validator(result_schema).validate(result)
        except jsonschema.exceptions.ValidationError as error:
            raise Q07RunnerError("Q07 Candidate result does not satisfy its schema") from error
        validate_public_receipt_hygiene(result)
        receipt_bytes = canonical_json_bytes(result) + b"\n"
        receipt_target.revalidate()
        archive_target.revalidate()
        archive_target.write_exclusive(archive_bytes)
        receipt_target.write_exclusive(receipt_bytes)
        archive_target.revalidate()
        receipt_target.revalidate()
        print(
            canonical_json_bytes(
                {
                    "outcome": result["outcome"],
                    "failed_execution_count": result["failed_execution_count"],
                    "receipt": Path(receipt_target.relative).name,
                    "array_archive": Path(archive_target.relative).name,
                    "performance_measured": False,
                    "performance_trial_count": 0,
                }
            ).decode("ascii")
        )
        return 0 if result["outcome"] == "pass" else 1
    finally:
        if receipt_target is not None:
            receipt_target.close()
        if archive_target is not None:
            archive_target.close()


if __name__ == "__main__":
    raise SystemExit(main())
