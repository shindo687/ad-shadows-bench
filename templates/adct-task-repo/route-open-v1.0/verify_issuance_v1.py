#!/usr/bin/env python3
"""Validate review-authorized scope freeze followed by a distinct ready child."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import (  # noqa: E402
    canonical_json_bytes,
    document_sha256,
    file_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)


def _load_scope():
    path = ROOT / "verify_scope_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_scope_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_scope()


def _load_route():
    path = ROOT / "verify_route_contract_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_route_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ROUTE = _load_route()


def _load_ledger():
    path = ROOT / "verify_review_ledger_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_ledger_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


LEDGER = _load_ledger()
REVIEW_SCHEMA = load_json(ROOT / "maturity-review-v1.0.schema.json")
RECEIPT_SCHEMA = load_json(ROOT / "issuance-receipt-v1.0.schema.json")

AUTHOR_AUTHORITY = {
    "repository": "https://example.invalid/adct-synthetic-ready",
    "commit": "0" * 40,
    "tree": "9" * 40,
}
REVIEW_AUTHORITY = {
    "repository": "https://example.invalid/adct-synthetic-maturity-review",
    "commit": "8" * 40,
    "tree": "7" * 40,
}
FREEZE_AUTHORITY = {
    "commit": "6" * 40,
    "tree": "5" * 40,
    "parent_commit": AUTHOR_AUTHORITY["commit"],
}
READY_COMMIT_AUTHORITY = {
    "ready_commit": "1" * 40,
    "ready_tree": "2" * 40,
    "parent_commit": FREEZE_AUTHORITY["commit"],
}


def expected_handoff_sha256() -> str:
    path = ROOT / "EXAMINER_HANDOFF.json"
    if path.is_file():
        return document_sha256(load_json(path))
    # Bootstrap-only placeholder; materialize_examples.py replaces this after
    # generating the handoff in a clean template checkout.
    return "c" * 64


HANDOFF_SHA256 = expected_handoff_sha256()

AUTHOR_SCOPE_EXAMPLE = copy.deepcopy(SCOPE.EXAMPLE)
AUTHOR_SCOPE_EXAMPLE["scope_status"] = "draft"
AUTHOR_SCOPE_EXAMPLE["readiness"] = {
    "scope_frozen": False,
    "task_ready": False,
    "candidate_may_start": False,
    "official_final_may_open": False,
}
FREEZE_SCOPE_EXAMPLE = copy.deepcopy(SCOPE.EXAMPLE)
FREEZE_SCOPE_EXAMPLE["readiness"] = {
    "scope_frozen": True,
    "task_ready": False,
    "candidate_may_start": False,
    "official_final_may_open": False,
}
READY_SCOPE_EXAMPLE = copy.deepcopy(SCOPE.EXAMPLE)


def normalized_issuance_authority_sha256(
    scope: dict[str, Any],
    policy: dict[str, Any],
    public_sanity_sha256: str,
    review_ledger_sha256: str,
) -> str:
    """Bind normalized science, route policy, fixture, and source identities."""

    return document_sha256(
        {
            "normalized_scope": SCOPE.normalized_scientific_authority(scope),
            "route_policy": policy,
            "public_sanity_fixture_sha256": public_sanity_sha256,
            "review_ledger_sha256": review_ledger_sha256,
            "source_input_identities": {
                "upstream": scope["upstream"],
                "included_public_symbol_ledger": scope["scope_boundary"][
                    "included_public_symbol_ledger"
                ],
            },
        }
    )


PUBLIC_SANITY_SHA256 = file_sha256(ROOT / "sanity_check_route_open.py")
REVIEW_LEDGER_SHA256 = document_sha256(LEDGER.EXAMPLE)
NORMALIZED_AUTHORITY_SHA256 = normalized_issuance_authority_sha256(
    AUTHOR_SCOPE_EXAMPLE,
    ROUTE.POLICY_EXAMPLE,
    PUBLIC_SANITY_SHA256,
    REVIEW_LEDGER_SHA256,
)

CONTENT_PATHS_EXAMPLE = {
    "scope": "PACKAGE_SCOPE.json",
    "route_policy": "ROUTE_POLICY.json",
    "review_ledger": "REVIEW_LEDGER.json",
    "public_sanity": "sanity_check_route_open.py",
    "examiner_handoff": "EXAMINER_HANDOFF.json",
    "task_local_acceptance": "PACKAGE_QUALITY_CONTRACT_V1.md",
    "adapter_contract": "adapter_spec.py",
}
AUTHOR_CONTENT_EXAMPLE = {
    "scope_sha256": document_sha256(AUTHOR_SCOPE_EXAMPLE),
    "route_policy_sha256": document_sha256(ROUTE.POLICY_EXAMPLE),
    "public_sanity_sha256": PUBLIC_SANITY_SHA256,
    "review_ledger_sha256": REVIEW_LEDGER_SHA256,
}
FREEZE_CONTENT_EXAMPLE = {
    "scope_sha256": document_sha256(FREEZE_SCOPE_EXAMPLE),
    "route_policy_sha256": document_sha256(ROUTE.POLICY_EXAMPLE),
    "public_sanity_sha256": PUBLIC_SANITY_SHA256,
    "review_ledger_sha256": REVIEW_LEDGER_SHA256,
    "task_local_acceptance_sha256": file_sha256(
        ROOT / "PACKAGE_QUALITY_CONTRACT_V1.md"
    ),
    "adapter_contract_sha256": file_sha256(ROOT / "adapter_spec.py"),
}
READY_CONTENT_EXAMPLE = {
    "scope_sha256": document_sha256(READY_SCOPE_EXAMPLE),
    "route_policy_sha256": document_sha256(ROUTE.POLICY_EXAMPLE),
    "public_sanity_sha256": PUBLIC_SANITY_SHA256,
    "review_ledger_sha256": REVIEW_LEDGER_SHA256,
    "examiner_handoff_sha256": HANDOFF_SHA256,
    "task_local_acceptance_sha256": file_sha256(
        ROOT / "PACKAGE_QUALITY_CONTRACT_V1.md"
    ),
    "adapter_contract_sha256": file_sha256(ROOT / "adapter_spec.py"),
}

REVIEW_EXAMPLE = {
    "schema_version": "adct-maturity-review-v1.0",
    "author_repository": AUTHOR_AUTHORITY["repository"],
    "author_commit": AUTHOR_AUTHORITY["commit"],
    "author_tree": AUTHOR_AUTHORITY["tree"],
    "review_repository": REVIEW_AUTHORITY["repository"],
    "review_commit": REVIEW_AUTHORITY["commit"],
    "review_tree": REVIEW_AUTHORITY["tree"],
    "verdict": "AUTHORIZE_SCOPE_FREEZE",
    "reviewed_normalized_scientific_authority_sha256": NORMALIZED_AUTHORITY_SHA256,
}
RECEIPT_EXAMPLE = {
    "schema_version": "adct-issuance-receipt-v1.0",
    "repository": AUTHOR_AUTHORITY["repository"],
    "author_authority": {
        "commit": AUTHOR_AUTHORITY["commit"],
        "tree": AUTHOR_AUTHORITY["tree"],
    },
    "maturity_review_authority": copy.deepcopy(REVIEW_AUTHORITY),
    "freeze_authority": copy.deepcopy(FREEZE_AUTHORITY),
    "ready_authority": copy.deepcopy(READY_COMMIT_AUTHORITY),
    "normalized_scientific_authority_sha256": NORMALIZED_AUTHORITY_SHA256,
    "examiner_handoff_sha256": HANDOFF_SHA256,
    "git_object_closure": {
        "schema_version": "adct-local-git-object-closure-v1.0",
        "author_commit": AUTHOR_AUTHORITY["commit"],
        "author_tree": AUTHOR_AUTHORITY["tree"],
        "freeze_commit": FREEZE_AUTHORITY["commit"],
        "freeze_tree": FREEZE_AUTHORITY["tree"],
        "freeze_parent_commit": FREEZE_AUTHORITY["parent_commit"],
        "ready_commit": READY_COMMIT_AUTHORITY["ready_commit"],
        "ready_tree": READY_COMMIT_AUTHORITY["ready_tree"],
        "ready_parent_commit": READY_COMMIT_AUTHORITY["parent_commit"],
        "task_root": ".",
        "content_paths": copy.deepcopy(CONTENT_PATHS_EXAMPLE),
        "author_content": copy.deepcopy(AUTHOR_CONTENT_EXAMPLE),
        "freeze_content": copy.deepcopy(FREEZE_CONTENT_EXAMPLE),
        "ready_content": copy.deepcopy(READY_CONTENT_EXAMPLE),
    },
    "verdict": "ISSUED_TASK_READY",
    "official_final_may_open": False,
}


def _schema_errors(schema: dict[str, Any], instance: dict[str, Any]) -> list[str]:
    return schema_error_messages(Draft202012Validator(schema), instance)


def _git(repository: Path, *arguments: str, input_bytes: bytes | None = None) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"git {' '.join(arguments)} failed: {detail}")
    return result.stdout


def _commit_object(repository: Path, commit: str) -> tuple[str, list[str]]:
    _git(repository, "cat-file", "-e", f"{commit}^{{commit}}")
    tree = _git(repository, "rev-parse", f"{commit}^{{tree}}").decode().strip()
    parents_line = _git(repository, "rev-list", "--parents", "-n", "1", commit)
    fields = parents_line.decode("ascii").strip().split()
    if not fields or fields[0] != commit:
        raise ValueError(f"Git returned inconsistent commit identity for {commit}")
    return tree, fields[1:]


def _blob(repository: Path, commit: str, path: str) -> bytes:
    return _git(repository, "show", f"{commit}:{path}")


def _normalized_repository_path(value: str, *, allow_root: bool = False) -> str:
    if allow_root and value == ".":
        return value
    path = PurePosixPath(value)
    normalized = path.as_posix()
    if (
        not value
        or "\\" in value
        or path.is_absolute()
        or normalized != value
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError(f"unsafe or ambiguous repository-relative path: {value!r}")
    return normalized


def _repository_blob_path(task_root: str, task_local_path: str) -> str:
    root = _normalized_repository_path(task_root, allow_root=True)
    local = _normalized_repository_path(task_local_path)
    if root == ".":
        return local
    return f"{root}/{local}"


def _canonical_role_paths(handoff: dict[str, Any]) -> dict[str, str]:
    roles = [record["role"] for record in handoff["canonical_contracts"]]
    if len(set(roles)) != len(roles):
        raise ValueError("ready handoff contains duplicate canonical role mapping")
    return {
        record["role"]: record["path"] for record in handoff["canonical_contracts"]
    }


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _load_handoff_module():
    path = ROOT / "examiner_handoff.py"
    spec = importlib.util.spec_from_file_location("_adct_handoff_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def freeze_ready_errors(
    review: dict[str, Any],
    receipt: dict[str, Any],
    repository: Path,
) -> list[str]:
    errors: list[str] = []
    errors.extend(f"review: {item}" for item in _schema_errors(REVIEW_SCHEMA, review))
    errors.extend(
        f"issuance receipt: {item}"
        for item in _schema_errors(RECEIPT_SCHEMA, receipt)
    )
    if errors:
        return errors

    repository = Path(repository).resolve()
    closure = receipt["git_object_closure"]
    author = receipt["author_authority"]
    freeze = receipt["freeze_authority"]
    ready = receipt["ready_authority"]

    if len({author["commit"], freeze["commit"], ready["ready_commit"]}) != 3:
        errors.append("author, freeze, and ready must be distinct commits")
    if freeze["commit"] == freeze["parent_commit"]:
        errors.append("freeze commit cannot equal its parent")
    if ready["ready_commit"] == ready["parent_commit"]:
        errors.append("ready commit cannot equal its parent")
    if freeze["tree"] == ready["ready_tree"]:
        errors.append("freeze and ready trees cannot be identical")

    authority_pairs = (
        ("author commit", author["commit"], closure["author_commit"]),
        ("author tree", author["tree"], closure["author_tree"]),
        ("freeze commit", freeze["commit"], closure["freeze_commit"]),
        ("freeze tree", freeze["tree"], closure["freeze_tree"]),
        (
            "freeze parent",
            freeze["parent_commit"],
            closure["freeze_parent_commit"],
        ),
        ("ready commit", ready["ready_commit"], closure["ready_commit"]),
        ("ready tree", ready["ready_tree"], closure["ready_tree"]),
        (
            "ready parent",
            ready["parent_commit"],
            closure["ready_parent_commit"],
        ),
    )
    for label, authority_value, closure_value in authority_pairs:
        if authority_value != closure_value:
            errors.append(f"{label} differs from Git object closure")
    if errors:
        return errors

    try:
        author_tree, _author_parents = _commit_object(repository, author["commit"])
        freeze_tree, freeze_parents = _commit_object(repository, freeze["commit"])
        ready_tree, ready_parents = _commit_object(repository, ready["ready_commit"])
    except ValueError as error:
        return [str(error)]
    if author_tree != author["tree"]:
        errors.append("author commit does not resolve to recorded tree")
    if freeze_tree != freeze["tree"]:
        errors.append("freeze commit does not resolve to recorded tree")
    if ready_tree != ready["ready_tree"]:
        errors.append("ready commit does not resolve to recorded tree")
    if freeze_parents != [author["commit"]]:
        errors.append("freeze must have exactly the reviewed author as its sole parent")
    if ready_parents != [freeze["commit"]]:
        errors.append("ready must have exactly freeze as its sole parent")
    if errors:
        return errors

    task_root = closure["task_root"]
    paths = closure["content_paths"]
    if len(set(paths.values())) != len(paths):
        return ["Git closure contains duplicate task-local content path mappings"]
    try:
        git_paths = {
            role: _repository_blob_path(task_root, path)
            for role, path in paths.items()
        }
    except ValueError as error:
        return [str(error)]
    try:
        ready_handoff_bytes = _blob(
            repository, ready["ready_commit"], git_paths["examiner_handoff"]
        )
        handoff = loads_json(ready_handoff_bytes.decode("utf-8"), "ready handoff")
    except (UnicodeDecodeError, ValueError) as error:
        return [f"exact Git handoff load failed: {error}"]

    handoff_module = _load_handoff_module()
    handoff_schema_errors = schema_error_messages(
        Draft202012Validator(handoff_module.SCHEMA), handoff
    )
    if handoff_schema_errors:
        return [f"ready handoff: {item}" for item in handoff_schema_errors]
    try:
        actual_role_paths = _canonical_role_paths(handoff)
    except ValueError as error:
        return [str(error)]
    expected_role_paths = {
        "scope": paths["scope"],
        "route_policy": paths["route_policy"],
        "review_ledger": paths["review_ledger"],
        "package_quality_or_milestone_contract": paths["task_local_acceptance"],
        "adapter_contract": paths["adapter_contract"],
        "public_sanity": paths["public_sanity"],
    }
    if actual_role_paths != expected_role_paths:
        return [
            "ready handoff canonical task-local paths differ from Git closure "
            "task-local paths"
        ]
    try:
        author_scope_bytes = _blob(repository, author["commit"], git_paths["scope"])
        author_policy_bytes = _blob(
            repository, author["commit"], git_paths["route_policy"]
        )
        author_sanity_bytes = _blob(
            repository, author["commit"], git_paths["public_sanity"]
        )
        author_ledger_bytes = _blob(
            repository, author["commit"], git_paths["review_ledger"]
        )
        freeze_scope_bytes = _blob(repository, freeze["commit"], git_paths["scope"])
        freeze_policy_bytes = _blob(
            repository, freeze["commit"], git_paths["route_policy"]
        )
        freeze_sanity_bytes = _blob(
            repository, freeze["commit"], git_paths["public_sanity"]
        )
        freeze_ledger_bytes = _blob(
            repository, freeze["commit"], git_paths["review_ledger"]
        )
        freeze_acceptance_bytes = _blob(
            repository, freeze["commit"], git_paths["task_local_acceptance"]
        )
        freeze_adapter_bytes = _blob(
            repository, freeze["commit"], git_paths["adapter_contract"]
        )
        ready_scope_bytes = _blob(repository, ready["ready_commit"], git_paths["scope"])
        ready_policy_bytes = _blob(
            repository, ready["ready_commit"], git_paths["route_policy"]
        )
        ready_sanity_bytes = _blob(
            repository, ready["ready_commit"], git_paths["public_sanity"]
        )
        ready_ledger_bytes = _blob(
            repository, ready["ready_commit"], git_paths["review_ledger"]
        )
        ready_acceptance_bytes = _blob(
            repository, ready["ready_commit"], git_paths["task_local_acceptance"]
        )
        ready_adapter_bytes = _blob(
            repository, ready["ready_commit"], git_paths["adapter_contract"]
        )
        author_scope = loads_json(author_scope_bytes.decode("utf-8"), "author scope")
        author_policy = loads_json(
            author_policy_bytes.decode("utf-8"), "author route policy"
        )
        author_ledger = loads_json(
            author_ledger_bytes.decode("utf-8"), "author review ledger"
        )
        freeze_scope = loads_json(freeze_scope_bytes.decode("utf-8"), "freeze scope")
        ready_scope = loads_json(ready_scope_bytes.decode("utf-8"), "ready scope")
        freeze_policy = loads_json(
            freeze_policy_bytes.decode("utf-8"), "freeze route policy"
        )
        ready_policy = loads_json(
            ready_policy_bytes.decode("utf-8"), "ready route policy"
        )
        freeze_ledger = loads_json(
            freeze_ledger_bytes.decode("utf-8"), "freeze review ledger"
        )
        ready_ledger = loads_json(
            ready_ledger_bytes.decode("utf-8"), "ready review ledger"
        )
    except (UnicodeDecodeError, ValueError) as error:
        return [f"exact Git content load failed: {error}"]

    actual_author_content = {
        "scope_sha256": _sha256_bytes(author_scope_bytes),
        "route_policy_sha256": _sha256_bytes(author_policy_bytes),
        "public_sanity_sha256": _sha256_bytes(author_sanity_bytes),
        "review_ledger_sha256": _sha256_bytes(author_ledger_bytes),
    }
    actual_freeze_content = {
        "scope_sha256": _sha256_bytes(freeze_scope_bytes),
        "route_policy_sha256": _sha256_bytes(freeze_policy_bytes),
        "public_sanity_sha256": _sha256_bytes(freeze_sanity_bytes),
        "review_ledger_sha256": _sha256_bytes(freeze_ledger_bytes),
        "task_local_acceptance_sha256": _sha256_bytes(freeze_acceptance_bytes),
        "adapter_contract_sha256": _sha256_bytes(freeze_adapter_bytes),
    }
    actual_ready_content = {
        "scope_sha256": _sha256_bytes(ready_scope_bytes),
        "route_policy_sha256": _sha256_bytes(ready_policy_bytes),
        "public_sanity_sha256": _sha256_bytes(ready_sanity_bytes),
        "review_ledger_sha256": _sha256_bytes(ready_ledger_bytes),
        "examiner_handoff_sha256": _sha256_bytes(ready_handoff_bytes),
        "task_local_acceptance_sha256": _sha256_bytes(ready_acceptance_bytes),
        "adapter_contract_sha256": _sha256_bytes(ready_adapter_bytes),
    }
    if closure["author_content"] != actual_author_content:
        errors.append("author content digests differ from exact Git tree bytes")
    if closure["freeze_content"] != actual_freeze_content:
        errors.append("freeze content digests differ from exact Git tree bytes")
    if closure["ready_content"] != actual_ready_content:
        errors.append("ready content digests differ from exact Git tree bytes")
    if receipt["examiner_handoff_sha256"] != actual_ready_content[
        "examiner_handoff_sha256"
    ]:
        errors.append("issuance receipt does not bind exact ready-tree handoff")

    for label, scope in (
        ("author", author_scope),
        ("freeze", freeze_scope),
        ("ready", ready_scope),
    ):
        schema, semantic = SCOPE.validation_errors(scope)
        errors.extend(f"{label}: {item}" for item in (*schema, *semantic))
    for label, scope, ledger in (
        ("author", author_scope, author_ledger),
        ("freeze", freeze_scope, freeze_ledger),
        ("ready", ready_scope, ready_ledger),
    ):
        schema, semantic = LEDGER.validation_errors(scope, ledger)
        errors.extend(
            f"{label} review ledger: {item}" for item in (*schema, *semantic)
        )
    errors.extend(
        f"author route: {item}"
        for item in ROUTE.task_contract_errors(author_scope, author_policy)
    )
    errors.extend(
        f"freeze route: {item}"
        for item in ROUTE.task_contract_errors(freeze_scope, freeze_policy)
    )
    errors.extend(
        f"ready route: {item}"
        for item in ROUTE.task_contract_errors(ready_scope, ready_policy)
    )
    if errors:
        return errors

    expected_freeze = {
        "scope_frozen": True,
        "task_ready": False,
        "candidate_may_start": False,
        "official_final_may_open": False,
    }
    expected_ready = {
        "scope_frozen": True,
        "task_ready": True,
        "candidate_may_start": True,
        "official_final_may_open": False,
    }
    if freeze_scope["readiness"] != expected_freeze:
        errors.append("freeze commit must be scope_frozen but not task_ready")
    if ready_scope["readiness"] != expected_ready:
        errors.append("ready child must open candidate start but keep final closed")

    author_digest = normalized_issuance_authority_sha256(
        author_scope,
        author_policy,
        actual_author_content["public_sanity_sha256"],
        document_sha256(author_ledger),
    )
    freeze_digest = normalized_issuance_authority_sha256(
        freeze_scope,
        freeze_policy,
        actual_freeze_content["public_sanity_sha256"],
        document_sha256(freeze_ledger),
    )
    ready_digest = normalized_issuance_authority_sha256(
        ready_scope,
        ready_policy,
        actual_ready_content["public_sanity_sha256"],
        document_sha256(ready_ledger),
    )
    if author_digest != freeze_digest:
        errors.append("author-to-freeze changed normalized scientific authority")
    if freeze_digest != ready_digest:
        errors.append("freeze-to-ready changed normalized scientific authority")
    if review["reviewed_normalized_scientific_authority_sha256"] != author_digest:
        errors.append("maturity review does not bind exact author normalized authority")
    if receipt["normalized_scientific_authority_sha256"] != ready_digest:
        errors.append("issuance receipt does not bind exact normalized authority")

    expected_author = {
        "commit": review["author_commit"],
        "tree": review["author_tree"],
    }
    if receipt["repository"] != review["author_repository"]:
        errors.append("issuance repository differs from reviewed author repository")
    if receipt["author_authority"] != expected_author:
        errors.append("issuance author authority differs from external review")
    expected_review = {
        "repository": review["review_repository"],
        "commit": review["review_commit"],
        "tree": review["review_tree"],
    }
    if receipt["maturity_review_authority"] != expected_review:
        errors.append("issuance receipt differs from exact maturity review")
    if receipt["freeze_authority"]["parent_commit"] != review["author_commit"]:
        errors.append("freeze commit is not the reviewed author child")
    if (
        receipt["ready_authority"]["parent_commit"]
        != receipt["freeze_authority"]["commit"]
    ):
        errors.append("ready commit is not the separate freeze child")
    if (
        receipt["ready_authority"]["ready_commit"]
        == receipt["freeze_authority"]["commit"]
    ):
        errors.append("freeze and ready must be distinct commits")
    if freeze_policy_bytes != ready_policy_bytes:
        errors.append("freeze-to-ready changed route policy bytes")
    if freeze_sanity_bytes != ready_sanity_bytes:
        errors.append("freeze-to-ready changed public sanity bytes")
    if author_ledger_bytes != freeze_ledger_bytes:
        errors.append("author-to-freeze changed review ledger bytes")
    if freeze_ledger_bytes != ready_ledger_bytes:
        errors.append("freeze-to-ready changed review ledger bytes")
    if freeze_acceptance_bytes != ready_acceptance_bytes:
        errors.append("freeze-to-ready changed task-local acceptance bytes")
    if freeze_adapter_bytes != ready_adapter_bytes:
        errors.append("freeze-to-ready changed adapter contract bytes")

    with tempfile.TemporaryDirectory(prefix="adct-v1-handoff-tree-") as raw:
        root = Path(raw)
        for record in handoff["canonical_contracts"]:
            relative = Path(record["path"])
            if relative.is_absolute() or ".." in relative.parts:
                errors.append("ready handoff canonical path is unsafe")
                return errors
            content = _blob(
                repository,
                ready["ready_commit"],
                _repository_blob_path(task_root, record["path"]),
            )
            destination = root / record["path"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
        handoff_errors = handoff_module.validation_errors(handoff, root)
    errors.extend(f"ready handoff: {item}" for item in handoff_errors)
    return errors


def _write_document(path: Path, value: dict[str, Any]) -> None:
    path.write_bytes(canonical_json_bytes(value))


def _commit(repository: Path, message: str) -> tuple[str, str]:
    environment = {
        **os.environ,
        "GIT_AUTHOR_NAME": "ADCT issuance fixture",
        "GIT_AUTHOR_EMAIL": "adct@example.invalid",
        "GIT_COMMITTER_NAME": "ADCT issuance fixture",
        "GIT_COMMITTER_EMAIL": "adct@example.invalid",
    }
    subprocess.run(
        ["git", "-C", str(repository), "add", "."],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=environment,
    )
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-m", message],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=environment,
    )
    commit = _git(repository, "rev-parse", "HEAD").decode().strip()
    tree = _git(repository, "rev-parse", "HEAD^{tree}").decode().strip()
    return commit, tree


def build_self_test_fixture(
    repository: Path, *, task_root: str = "."
) -> dict[str, Any]:
    """Build a real three-commit public Git fixture for CLI/tests only."""

    repository = Path(repository).resolve()
    task_root = _normalized_repository_path(task_root, allow_root=True)
    repository.mkdir(parents=True, exist_ok=False)
    subprocess.run(
        ["git", "init", "-b", "main", str(repository)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    task_directory = repository
    if task_root != ".":
        task_directory = repository.joinpath(*PurePosixPath(task_root).parts)
        task_directory.mkdir(parents=True)
    git_paths = {
        role: _repository_blob_path(task_root, path)
        for role, path in CONTENT_PATHS_EXAMPLE.items()
    }
    for name in (
        "sanity_check_route_open.py",
        "PACKAGE_QUALITY_CONTRACT_V1.md",
        "adapter_spec.py",
    ):
        (task_directory / name).write_bytes((ROOT / name).read_bytes())
    _write_document(task_directory / "ROUTE_POLICY.json", ROUTE.POLICY_EXAMPLE)
    _write_document(task_directory / "REVIEW_LEDGER.json", LEDGER.EXAMPLE)

    author_scope = copy.deepcopy(AUTHOR_SCOPE_EXAMPLE)
    _write_document(task_directory / "PACKAGE_SCOPE.json", author_scope)
    author_commit, author_tree = _commit(repository, "author scope")

    _write_document(task_directory / "PACKAGE_SCOPE.json", FREEZE_SCOPE_EXAMPLE)
    freeze_commit, freeze_tree = _commit(repository, "freeze scope")

    _write_document(task_directory / "PACKAGE_SCOPE.json", READY_SCOPE_EXAMPLE)
    handoff_module = _load_handoff_module()
    handoff = handoff_module.generate_handoff(task_directory)
    _write_document(task_directory / "EXAMINER_HANDOFF.json", handoff)
    ready_commit, ready_tree = _commit(repository, "issue ready")

    review_repository = "https://example.invalid/maturity-review"
    repository_identity = "file://" + repository.as_posix()
    author_content = {
        "scope_sha256": _sha256_bytes(
            _blob(repository, author_commit, git_paths["scope"])
        ),
        "route_policy_sha256": _sha256_bytes(
            _blob(repository, author_commit, git_paths["route_policy"])
        ),
        "public_sanity_sha256": _sha256_bytes(
            _blob(repository, author_commit, git_paths["public_sanity"])
        ),
        "review_ledger_sha256": _sha256_bytes(
            _blob(repository, author_commit, git_paths["review_ledger"])
        ),
    }
    sanity_sha256 = _sha256_bytes(
        _blob(repository, freeze_commit, git_paths["public_sanity"])
    )
    normalized = normalized_issuance_authority_sha256(
        author_scope,
        ROUTE.POLICY_EXAMPLE,
        author_content["public_sanity_sha256"],
        author_content["review_ledger_sha256"],
    )
    review = {
        "schema_version": "adct-maturity-review-v1.0",
        "author_repository": repository_identity,
        "author_commit": author_commit,
        "author_tree": author_tree,
        "review_repository": review_repository,
        "review_commit": "8" * 40,
        "review_tree": "7" * 40,
        "verdict": "AUTHORIZE_SCOPE_FREEZE",
        "reviewed_normalized_scientific_authority_sha256": normalized,
    }
    freeze_content = {
        "scope_sha256": _sha256_bytes(
            _blob(repository, freeze_commit, git_paths["scope"])
        ),
        "route_policy_sha256": _sha256_bytes(
            _blob(repository, freeze_commit, git_paths["route_policy"])
        ),
        "public_sanity_sha256": sanity_sha256,
        "review_ledger_sha256": _sha256_bytes(
            _blob(repository, freeze_commit, git_paths["review_ledger"])
        ),
        "task_local_acceptance_sha256": _sha256_bytes(
            _blob(
                repository,
                freeze_commit,
                git_paths["task_local_acceptance"],
            )
        ),
        "adapter_contract_sha256": _sha256_bytes(
            _blob(repository, freeze_commit, git_paths["adapter_contract"])
        ),
    }
    ready_content = {
        "scope_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["scope"])
        ),
        "route_policy_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["route_policy"])
        ),
        "public_sanity_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["public_sanity"])
        ),
        "review_ledger_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["review_ledger"])
        ),
        "examiner_handoff_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["examiner_handoff"])
        ),
        "task_local_acceptance_sha256": _sha256_bytes(
            _blob(
                repository,
                ready_commit,
                git_paths["task_local_acceptance"],
            )
        ),
        "adapter_contract_sha256": _sha256_bytes(
            _blob(repository, ready_commit, git_paths["adapter_contract"])
        ),
    }
    receipt = {
        "schema_version": "adct-issuance-receipt-v1.0",
        "repository": repository_identity,
        "author_authority": {"commit": author_commit, "tree": author_tree},
        "maturity_review_authority": {
            "repository": review_repository,
            "commit": review["review_commit"],
            "tree": review["review_tree"],
        },
        "freeze_authority": {
            "commit": freeze_commit,
            "tree": freeze_tree,
            "parent_commit": author_commit,
        },
        "ready_authority": {
            "ready_commit": ready_commit,
            "ready_tree": ready_tree,
            "parent_commit": freeze_commit,
        },
        "normalized_scientific_authority_sha256": normalized,
        "examiner_handoff_sha256": ready_content["examiner_handoff_sha256"],
        "git_object_closure": {
            "schema_version": "adct-local-git-object-closure-v1.0",
            "author_commit": author_commit,
            "author_tree": author_tree,
            "freeze_commit": freeze_commit,
            "freeze_tree": freeze_tree,
            "freeze_parent_commit": author_commit,
            "ready_commit": ready_commit,
            "ready_tree": ready_tree,
            "ready_parent_commit": freeze_commit,
            "task_root": task_root,
            "content_paths": copy.deepcopy(CONTENT_PATHS_EXAMPLE),
            "author_content": author_content,
            "freeze_content": freeze_content,
            "ready_content": ready_content,
        },
        "verdict": "ISSUED_TASK_READY",
        "official_final_may_open": False,
    }
    return {"review": review, "receipt": receipt, "repository": repository}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--self-test", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.self_test or (
        args.repository is None and args.review is None and args.receipt is None
    ):
        with tempfile.TemporaryDirectory(prefix="adct-v1-issuance-self-test-") as raw:
            fixture = build_self_test_fixture(Path(raw) / "task")
            errors = freeze_ready_errors(
                fixture["review"], fixture["receipt"], fixture["repository"]
            )
    elif args.repository is not None and args.review is not None and args.receipt is not None:
        errors = freeze_ready_errors(
            load_json(args.review), load_json(args.receipt), args.repository
        )
    else:
        errors = ["repository, review, and receipt must be provided together"]
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("route-open v1.0 freeze-to-ready issuance controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
