#!/usr/bin/env python3
"""Validate v1.0 route, ready-authority, delivery, and review bindings."""

from __future__ import annotations

import argparse
import copy
from collections import Counter
import importlib.util
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import (  # noqa: E402
    document_sha256,
    file_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_for_route", ROOT / "verify_scope_v1.py")

POLICY_SCHEMA = load_json(ROOT / "route-policy-bundle-v1.0.schema.json")
DECLARATION_SCHEMA = load_json(ROOT / "route-declaration-bundle-v1.0.schema.json")
DELIVERY_SCHEMA = load_json(ROOT / "candidate-delivery-v1.0.schema.json")
ENGINEERING_RECEIPT_SCHEMA = load_json(
    ROOT / "engineering-review-receipt-v1.0.schema.json"
)
ENGINEERING_EXPECTED_AUTHORITY_SCHEMA = load_json(
    ROOT / "engineering-review-expected-authority-v1.0.schema.json"
)
ISSUANCE_RECEIPT_SCHEMA = load_json(ROOT / "issuance-receipt-v1.0.schema.json")


def _policy_example() -> dict[str, Any]:
    scope = SCOPE.EXAMPLE
    return {
        "schema_version": "adct-route-policy-bundle-v1.0",
        "task_id": scope["task_id"],
        "policies": [
            {
                "schema_version": "adshadow-route-v1",
                "entry": entry["entry_id"],
                "entry_spec_version": entry["entry_spec_version"],
                "mode": "implementation_open",
                "allowed_routes": ["native", "bridge", "shadow"],
            }
            for entry in scope["required_entries"]
        ],
    }


POLICY_EXAMPLE = _policy_example()
READY_AUTHORITY_EXAMPLE = {
    "ready_task_repository": "https://example.invalid/adct-synthetic-ready",
    "ready_task_commit": "1" * 40,
    "ready_task_tree": "2" * 40,
    "scope_sha256": document_sha256(SCOPE.EXAMPLE),
    "route_policy_sha256": document_sha256(POLICY_EXAMPLE),
    "task_local_acceptance_sha256": file_sha256(
        ROOT / "PACKAGE_QUALITY_CONTRACT_V1.md"
    ),
}


def _declaration_example() -> dict[str, Any]:
    scope = SCOPE.EXAMPLE
    return {
        "schema_version": "adct-route-declaration-bundle-v1.0",
        "task_id": scope["task_id"],
        "ready_authority": copy.deepcopy(READY_AUTHORITY_EXAMPLE),
        "declarations": [
            {
                "schema_version": "adshadow-route-v1",
                "entry": entry["entry_id"],
                "entry_spec_version": entry["entry_spec_version"],
                "selected_route": "shadow",
                "mechanism": "autodiff",
                "host_runtime": "none",
                "derivative_claim": "direct_program",
                "fallback": "forbidden",
                "products": list(entry["required_products"]),
            }
            for entry in scope["required_entries"]
        ],
    }


DECLARATION_EXAMPLE = _declaration_example()


def _digest_record(path: str, digit: str) -> dict[str, str]:
    return {"path": path, "sha256": digit * 64}


DELIVERY_EXAMPLE = {
    "schema_version": "adct-candidate-delivery-v1.0",
    "task_id": SCOPE.EXAMPLE["task_id"],
    "ready_authority": copy.deepcopy(READY_AUTHORITY_EXAMPLE),
    "route_declaration_sha256": document_sha256(DECLARATION_EXAMPLE),
    "task_required_forms": ["source", "wheel", "sdist", "installed"],
    "shipped_forms": [
        {
            "kind": "source",
            "path": "src/candidate_pkg",
            "sha256": "4" * 64,
            "has_native_binary": False,
            "platform_tag": "source",
            "purelib": True,
        },
        {
            "kind": "wheel",
            "path": "dist/candidate_pkg-1.0-cp312-cp312-manylinux_2_28_x86_64.whl",
            "sha256": "a" * 64,
            "has_native_binary": True,
            "platform_tag": "manylinux_2_28_x86_64",
            "purelib": False,
        },
        {
            "kind": "sdist",
            "path": "dist/candidate_pkg-1.0.tar.gz",
            "sha256": "5" * 64,
            "has_native_binary": False,
            "platform_tag": "source",
            "purelib": True,
        },
        {
            "kind": "installed",
            "path": "installed/candidate_pkg/native.so",
            "sha256": "a" * 64,
            "has_native_binary": True,
            "platform_tag": "manylinux_2_28_x86_64",
            "purelib": False,
        },
    ],
    "production_builds": [
        {
            "production_source_path": "native/route.c",
            "production_source_sha256": "6" * 64,
            "build_inputs": [_digest_record("native/route.h", "7")],
            "toolchain": "cc 14.2.0",
            "command": ["cc", "-O2", "-shared", "native/route.c", "-o", "native.so"],
            "output_path": "installed/candidate_pkg/native.so",
            "artifact_sha256": "a" * 64,
            "diagnostic_or_test_code_excluded": True,
        }
    ],
    "licence_files": [_digest_record("LICENSE", "8"), _digest_record("NOTICE", "9")],
    "dependency_manifests": {
        "runtime": [_digest_record("locks/runtime.txt", "b")],
        "build": [_digest_record("locks/build.txt", "c")],
        "test": [_digest_record("locks/test.txt", "d")],
    },
    "supported_platforms": ["cp312-manylinux_2_28_x86_64"],
    "test_commands": ["python -m pytest -q"],
    "nonclaims": [
        "candidate self-tests are diagnostic only",
        "official final remains closed",
    ],
}

CANDIDATE_AUTHORITY_EXAMPLE = {
    "candidate_repository": "https://example.invalid/adct-synthetic-candidate",
    "candidate_commit": "e" * 40,
    "candidate_tree": "f" * 40,
}
ISSUANCE_REVIEW_AUTHORITY_EXAMPLE = {
    "issuance_review_repository": "https://example.invalid/adct-synthetic-issuance-review",
    "issuance_review_commit": "a" * 40,
    "issuance_review_tree": "b" * 40,
}
ENGINEERING_RECEIPT_EXAMPLE = {
    "schema_version": "adct-engineering-review-receipt-v1.0",
    **CANDIDATE_AUTHORITY_EXAMPLE,
    **ISSUANCE_REVIEW_AUTHORITY_EXAMPLE,
    "verdict": "ACCEPT",
    "attack_evidence": [
        {
            "category": category,
            "applicability": "required",
            "status": "PASS",
            "evidence_sha256": digit * 64,
        }
        for category, digit in zip(
            (
                "ready_and_issuance_provenance",
                "installable_forms",
                "ownership_and_toctou",
                "route_failure_and_finiteness",
                "domain_scale_and_branch",
                "source_to_binary",
                "applicability_and_products",
                "workflow_terminals",
            ),
            "12345678",
            strict=True,
        )
    ],
    "candidate_self_tests_authoritative": False,
    "official_final_may_open": False,
}
ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE = {
    "schema_version": "adct-engineering-review-expected-authority-v1.0",
    "candidate_authority": {
        "repository": CANDIDATE_AUTHORITY_EXAMPLE["candidate_repository"],
        "commit": CANDIDATE_AUTHORITY_EXAMPLE["candidate_commit"],
        "tree": CANDIDATE_AUTHORITY_EXAMPLE["candidate_tree"],
    },
    "issuance_review_authority": {
        "repository": ISSUANCE_REVIEW_AUTHORITY_EXAMPLE[
            "issuance_review_repository"
        ],
        "commit": ISSUANCE_REVIEW_AUTHORITY_EXAMPLE["issuance_review_commit"],
        "tree": ISSUANCE_REVIEW_AUTHORITY_EXAMPLE["issuance_review_tree"],
    },
}


def _schema_errors(schema: dict[str, Any], instance: dict[str, Any]) -> list[str]:
    return schema_error_messages(Draft202012Validator(schema), instance)


def ready_authority_from_issuance(
    issuance_receipt: dict[str, Any],
) -> dict[str, Any]:
    schema_errors = _schema_errors(ISSUANCE_RECEIPT_SCHEMA, issuance_receipt)
    if schema_errors:
        raise ValueError("invalid issuance receipt: " + "; ".join(schema_errors))
    closure = issuance_receipt["git_object_closure"]
    ready = issuance_receipt["ready_authority"]
    ready_content = closure["ready_content"]
    internal_errors: list[str] = []
    if ready["ready_commit"] != closure["ready_commit"]:
        internal_errors.append("ready commit differs from Git closure")
    if ready["ready_tree"] != closure["ready_tree"]:
        internal_errors.append("ready tree differs from Git closure")
    if ready["parent_commit"] != closure["ready_parent_commit"]:
        internal_errors.append("ready parent differs from Git closure")
    if (
        issuance_receipt["examiner_handoff_sha256"]
        != ready_content["examiner_handoff_sha256"]
    ):
        internal_errors.append("handoff digest differs from Git closure")
    if internal_errors:
        raise ValueError("invalid issuance receipt: " + "; ".join(internal_errors))
    return {
        "ready_task_repository": issuance_receipt["repository"],
        "ready_task_commit": ready["ready_commit"],
        "ready_task_tree": ready["ready_tree"],
        "scope_sha256": ready_content["scope_sha256"],
        "route_policy_sha256": ready_content["route_policy_sha256"],
        "task_local_acceptance_sha256": ready_content[
            "task_local_acceptance_sha256"
        ],
    }


def task_contract_errors(
    scope: dict[str, Any], policy: dict[str, Any]
) -> list[str]:
    scope_schema, scope_semantic = SCOPE.validation_errors(scope)
    errors = [*scope_schema, *scope_semantic]
    policy_schema = _schema_errors(POLICY_SCHEMA, policy)
    errors.extend(policy_schema)
    if errors:
        return errors

    if policy["task_id"] != scope["task_id"]:
        errors.append("policy task_id differs from scope task_id")
    entries = scope["required_entries"]
    policies = policy["policies"]
    expected = [
        (entry["entry_id"], entry["entry_spec_version"])
        for entry in entries
    ]
    actual = [
        (record["entry"], record["entry_spec_version"])
        for record in policies
    ]
    if actual != expected:
        errors.append(
            "policy entry order, set, or entry_spec_version differs from scope"
        )
    duplicate_entries = sorted(
        value
        for value, count in Counter(
            record["entry"] for record in policies
        ).items()
        if count > 1
    )
    if duplicate_entries:
        errors.append(f"duplicate policy entries: {duplicate_entries}")
    for record in policies:
        if record["mode"] == "host_primal_required" and not set(
            record["allowed_routes"]
        ).issubset({"native", "bridge"}):
            errors.append(
                f"{record['entry']} host_primal_required permits only native/bridge"
            )
    return errors


def delivery_errors(delivery: dict[str, Any]) -> list[str]:
    errors = _schema_errors(DELIVERY_SCHEMA, delivery)
    if errors:
        return errors
    forms = delivery["shipped_forms"]
    kinds = [item["kind"] for item in forms]
    if kinds != delivery["task_required_forms"]:
        errors.append(
            "shipped forms must close the exact task-required form order"
        )
    for form in forms:
        if form["kind"] == "wheel" and form["has_native_binary"]:
            if form["platform_tag"] == "any" or form["purelib"] is not False:
                errors.append("native wheel platform tag and purelib flag are untruthful")
    native_digests = {
        item["sha256"] for item in forms if item["has_native_binary"]
    }
    for record in delivery["production_builds"]:
        if record["artifact_sha256"] not in native_digests:
            errors.append("production build artifact is not a shipped native artifact")
        if record["production_source_sha256"] == record["artifact_sha256"]:
            errors.append("production source and artifact identities are conflated")
    if native_digests and not delivery["production_builds"]:
        errors.append("native artifacts require source-to-binary build closure")
    if not delivery["licence_files"]:
        errors.append("applicable licence and notices are required")
    for kind in ("runtime", "build", "test"):
        if not delivery["dependency_manifests"].get(kind):
            errors.append(f"exact {kind} dependency manifest is required")
    if not delivery["test_commands"]:
        errors.append("claimed tests require reproducible commands")
    return errors


def candidate_contract_errors(
    scope: dict[str, Any],
    policy: dict[str, Any],
    declaration: dict[str, Any],
    delivery: dict[str, Any],
    issuance_receipt: dict[str, Any],
    *,
    scope_sha256: str,
    route_policy_sha256: str,
    acceptance_sha256: str,
    declaration_sha256: str | None = None,
) -> list[str]:
    errors = task_contract_errors(scope, policy)
    declaration_schema = _schema_errors(DECLARATION_SCHEMA, declaration)
    errors.extend(declaration_schema)
    errors.extend(delivery_errors(delivery))
    issuance_schema = _schema_errors(ISSUANCE_RECEIPT_SCHEMA, issuance_receipt)
    errors.extend(f"issuance receipt: {item}" for item in issuance_schema)
    if errors:
        return errors

    if declaration["task_id"] != scope["task_id"]:
        errors.append("declaration task_id differs from scope task_id")
    entries = scope["required_entries"]
    policies = policy["policies"]
    declarations = declaration["declarations"]
    expected_records = [
        (entry["entry_id"], entry["entry_spec_version"])
        for entry in entries
    ]
    actual_records = [
        (record["entry"], record["entry_spec_version"])
        for record in declarations
    ]
    if actual_records != expected_records:
        errors.append(
            "declaration entry order, set, or entry_spec_version differs from scope"
        )
    duplicate_entries = sorted(
        value
        for value, count in Counter(
            record["entry"] for record in declarations
        ).items()
        if count > 1
    )
    if duplicate_entries:
        errors.append(f"duplicate declaration entries: {duplicate_entries}")

    if len(declarations) == len(entries) and len(policies) == len(entries):
        for entry, policy_record, declaration_record in zip(
            entries, policies, declarations, strict=True
        ):
            entry_id = entry["entry_id"]
            selected = declaration_record["selected_route"]
            runtime = declaration_record["host_runtime"]
            if selected not in policy_record["allowed_routes"]:
                errors.append(f"{entry_id} selected route is not task-allowed")
            if selected == "shadow" and runtime != "none":
                errors.append(f"{entry_id} shadow route requires host_runtime none")
            if selected in {"native", "bridge"} and runtime not in {
                "required",
                "embedded",
            }:
                errors.append(
                    f"{entry_id} native/bridge route requires required or embedded runtime"
                )
            if policy_record["mode"] == "standalone_required" and runtime not in {
                "embedded",
                "none",
            }:
                errors.append(
                    f"{entry_id} standalone_required forbids required host runtime"
                )
            if declaration_record["products"] != entry["required_products"]:
                errors.append(
                    f"{entry_id} declaration products differ from exact scope order"
                )
            if "value" not in declaration_record["products"]:
                errors.append(
                    f"{entry_id} declaration products must include value"
                )
    try:
        expected = ready_authority_from_issuance(issuance_receipt)
    except ValueError as error:
        return [str(error)]
    for label, actual, bound in (
        ("scope", scope_sha256, expected["scope_sha256"]),
        (
            "route policy",
            route_policy_sha256,
            expected["route_policy_sha256"],
        ),
        (
            "task-local acceptance",
            acceptance_sha256,
            expected["task_local_acceptance_sha256"],
        ),
    ):
        if actual != bound:
            errors.append(f"{label} bytes differ from issued ready authority")
    if declaration["ready_authority"] != expected:
        errors.append("installed declaration does not bind the exact ready authority")
    if delivery["ready_authority"] != expected:
        errors.append("shipped delivery does not bind the exact ready authority")
    if declaration["ready_authority"] != delivery["ready_authority"]:
        errors.append("source/installed ready-authority declarations diverge")
    if delivery["route_declaration_sha256"] != (
        declaration_sha256 or document_sha256(declaration)
    ):
        errors.append("delivery does not bind the exact route declaration")
    if delivery["task_id"] != scope["task_id"]:
        errors.append("delivery task_id differs from frozen scope")
    return errors


def engineering_receipt_errors(
    receipt: dict[str, Any], expected_authority: dict[str, Any]
) -> list[str]:
    errors = _schema_errors(ENGINEERING_RECEIPT_SCHEMA, receipt)
    errors.extend(
        f"expected authority: {item}"
        for item in _schema_errors(
            ENGINEERING_EXPECTED_AUTHORITY_SCHEMA, expected_authority
        )
    )
    if errors:
        return errors
    candidate = expected_authority["candidate_authority"]
    issuance_review = expected_authority["issuance_review_authority"]
    expected_fields = {
        "candidate_repository": candidate["repository"],
        "candidate_commit": candidate["commit"],
        "candidate_tree": candidate["tree"],
        "issuance_review_repository": issuance_review["repository"],
        "issuance_review_commit": issuance_review["commit"],
        "issuance_review_tree": issuance_review["tree"],
    }
    for field, expected in expected_fields.items():
        if receipt[field] != expected:
            errors.append(f"engineering receipt {field} differs from exact authority")
    expected_categories = [
        "ready_and_issuance_provenance",
        "installable_forms",
        "ownership_and_toctou",
        "route_failure_and_finiteness",
        "domain_scale_and_branch",
        "source_to_binary",
        "applicability_and_products",
        "workflow_terminals",
    ]
    actual_categories = [item["category"] for item in receipt["attack_evidence"]]
    if actual_categories != expected_categories:
        errors.append("independent attack evidence does not close exact category order")
    if receipt["verdict"] == "ACCEPT" and any(
        item["status"] not in {"PASS", "NOT_APPLICABLE"}
        for item in receipt["attack_evidence"]
    ):
        errors.append("ACCEPT requires every applicable independent attack to pass")
    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument(
        "--acceptance",
        type=Path,
        default=ROOT / "PACKAGE_QUALITY_CONTRACT_V1.md",
    )
    parser.add_argument("--declaration", type=Path)
    parser.add_argument("--delivery", type=Path)
    parser.add_argument("--issuance-receipt", type=Path)
    parser.add_argument("--engineering-receipt", type=Path)
    parser.add_argument("--engineering-expected-authority", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.engineering_receipt is not None or args.engineering_expected_authority is not None:
        if args.engineering_receipt is None or args.engineering_expected_authority is None:
            errors = [
                "engineering receipt and explicit expected authority must be provided together"
            ]
        else:
            errors = engineering_receipt_errors(
                load_json(args.engineering_receipt),
                load_json(args.engineering_expected_authority),
            )
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 1
        print("route-open v1.0 engineering receipt controls: PASS")
        return 0
    if args.scope is None or args.policy is None:
        print("scope and policy are required outside engineering-receipt mode", file=sys.stderr)
        return 1
    scope = load_json(args.scope)
    policy = load_json(args.policy)
    if args.declaration is None and args.delivery is None:
        errors = task_contract_errors(scope, policy)
    elif (
        args.declaration is not None
        and args.delivery is not None
        and args.issuance_receipt is not None
    ):
        errors = candidate_contract_errors(
            scope,
            policy,
            load_json(args.declaration),
            load_json(args.delivery),
            load_json(args.issuance_receipt),
            scope_sha256=file_sha256(args.scope),
            route_policy_sha256=file_sha256(args.policy),
            acceptance_sha256=file_sha256(args.acceptance),
            declaration_sha256=file_sha256(args.declaration),
        )
    else:
        errors = [
            "declaration, delivery, and issuance receipt must be provided together"
        ]
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("route-open v1.0 route and provenance controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
