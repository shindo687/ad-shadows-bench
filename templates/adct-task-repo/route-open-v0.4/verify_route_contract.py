#!/usr/bin/env python3
"""Validate task and candidate route-open v0.4 sidecar bundles."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import verify_scope_v0_4 as scope_v04  # noqa: E402


POLICY_SCHEMA_PATH = ROOT / "route-policy-bundle-v0.4.schema.json"
DECLARATION_SCHEMA_PATH = ROOT / "route-declaration-bundle-v0.4.schema.json"
POLICY_EXAMPLE_PATH = ROOT / "ROUTE_POLICY.example.json"
EXPECTED_JSONSCHEMA_VERSION = "4.25.1"
SECOND_ORDER_STATUS = "second_order_adapter_pending"


class DuplicateKeyError(ValueError):
    """Raised when JSON contains an ambiguous duplicate object key."""


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_nonfinite_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant is forbidden: {token}")


def loads_json(text: str, source: str) -> dict[str, Any]:
    try:
        value = json.loads(
            text,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_nonfinite_constant,
        )
    except (json.JSONDecodeError, DuplicateKeyError) as error:
        raise ValueError(f"{source}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{source}: top-level JSON value must be an object")
    return value


def load_json(path: Path) -> dict[str, Any]:
    return loads_json(path.read_text(encoding="utf-8"), str(path))


POLICY_SCHEMA = load_json(POLICY_SCHEMA_PATH)
DECLARATION_SCHEMA = load_json(DECLARATION_SCHEMA_PATH)
POLICY_EXAMPLE = load_json(POLICY_EXAMPLE_PATH)


def _schema_errors(
    schema: dict[str, Any], instance: dict[str, Any]
) -> list[str]:
    errors: list[str] = []
    for error in sorted(
        Draft202012Validator(schema).iter_errors(instance),
        key=lambda item: list(item.absolute_path),
    ):
        location = "$"
        if error.absolute_path:
            location += "." + ".".join(str(item) for item in error.absolute_path)
        errors.append(f"{location}: {error.message}")
    return errors


def policy_schema_errors(instance: dict[str, Any]) -> list[str]:
    return _schema_errors(POLICY_SCHEMA, instance)


def declaration_schema_errors(instance: dict[str, Any]) -> list[str]:
    return _schema_errors(DECLARATION_SCHEMA, instance)


def _duplicates(values: list[str]) -> list[str]:
    return sorted(value for value, count in Counter(values).items() if count > 1)


def task_contract_errors(
    scope: dict[str, Any], policy: dict[str, Any]
) -> list[str]:
    errors: list[str] = []
    scope_schema, scope_semantic = scope_v04.validation_errors(scope)
    errors.extend(f"scope schema: {item}" for item in scope_schema)
    errors.extend(f"scope semantic: {item}" for item in scope_semantic)
    policy_schema = policy_schema_errors(policy)
    errors.extend(f"policy schema: {item}" for item in policy_schema)
    if scope_schema or scope_semantic or policy_schema:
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
    duplicate_entries = _duplicates([record["entry"] for record in policies])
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


def candidate_contract_errors(
    scope: dict[str, Any],
    policy: dict[str, Any],
    declaration: dict[str, Any],
) -> list[str]:
    errors = task_contract_errors(scope, policy)
    declaration_schema = declaration_schema_errors(declaration)
    errors.extend(f"declaration schema: {item}" for item in declaration_schema)
    if errors:
        return errors

    if declaration["task_id"] != scope["task_id"]:
        errors.append("declaration task_id differs from scope task_id")

    entries = scope["required_entries"]
    policies = policy["policies"]
    declarations = declaration["declarations"]
    expected = [
        (entry["entry_id"], entry["entry_spec_version"])
        for entry in entries
    ]
    actual = [
        (record["entry"], record["entry_spec_version"])
        for record in declarations
    ]
    if actual != expected:
        errors.append(
            "declaration entry order, set, or entry_spec_version differs from scope"
        )
    duplicate_entries = _duplicates(
        [record["entry"] for record in declarations]
    )
    if duplicate_entries:
        errors.append(f"duplicate declaration entries: {duplicate_entries}")

    if len(declarations) != len(entries) or len(policies) != len(entries):
        return errors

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
            errors.append(f"{entry_id} declaration products must include value")
    return errors


def _synthetic_declaration(scope: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "adct-route-declaration-bundle-v0.4",
        "task_id": scope["task_id"],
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


def run_self_tests() -> list[str]:
    failures: list[str] = []
    if version("jsonschema") != EXPECTED_JSONSCHEMA_VERSION:
        failures.append(
            "jsonschema version mismatch: expected "
            f"{EXPECTED_JSONSCHEMA_VERSION}, got {version('jsonschema')}"
        )
    Draft202012Validator.check_schema(POLICY_SCHEMA)
    Draft202012Validator.check_schema(DECLARATION_SCHEMA)
    task_errors = task_contract_errors(scope_v04.EXAMPLE, POLICY_EXAMPLE)
    if task_errors:
        failures.append(f"synthetic task contract failed: {task_errors}")
    declaration = _synthetic_declaration(scope_v04.EXAMPLE)
    candidate_errors = candidate_contract_errors(
        scope_v04.EXAMPLE, POLICY_EXAMPLE, declaration
    )
    if candidate_errors:
        failures.append(f"synthetic candidate contract failed: {candidate_errors}")
    for name, payload in {
        "policy top-level duplicate": '{"task_id":"x","task_id":"y"}',
        "policy nested duplicate": '{"policies":[{"entry":"x","entry":"y"}]}',
        "declaration nested duplicate": '{"declarations":[{"products":[],"products":[]}]}',
    }.items():
        try:
            loads_json(payload, name)
        except ValueError:
            continue
        failures.append(f"{name}: duplicate key was accepted")
    for token in ("NaN", "Infinity", "-Infinity"):
        try:
            loads_json('{"value":' + token + "}", "nonfinite control")
        except ValueError:
            continue
        failures.append(f"{token}: non-finite JSON constant was accepted")
    return failures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate route-open sidecars.")
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--declaration", type=Path)
    parser.add_argument("--task-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    failures = run_self_tests()
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    try:
        scope = scope_v04.load_json(args.scope)
        policy = load_json(args.policy)
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}")
        return 1
    task_errors = task_contract_errors(scope, policy)
    if task_errors:
        for error in task_errors:
            print(f"FAIL: {error}")
        return 1
    if scope_v04.adapter_status(scope) == SECOND_ORDER_STATUS:
        print(SECOND_ORDER_STATUS)
        return 2
    if args.task_only:
        errors = []
    else:
        if args.declaration is None:
            print("FAIL: candidate validation requires --declaration")
            return 1
        try:
            declaration = load_json(args.declaration)
        except (OSError, ValueError) as error:
            print(f"FAIL: {error}")
            return 1
        errors = candidate_contract_errors(scope, policy, declaration)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("route contract: PASS (task-only)" if args.task_only else "route contract: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
