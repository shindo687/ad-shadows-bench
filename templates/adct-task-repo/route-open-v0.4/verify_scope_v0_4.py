#!/usr/bin/env python3
"""Validate the prospective route-open ADCT package-scope v0.4."""

from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
TEMPLATE_ROOT = ROOT.parent
if str(TEMPLATE_ROOT) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_ROOT))

import verify_scope_schema as legacy_scope  # noqa: E402


SCHEMA_PATH = ROOT / "package-scope-v0.4.schema.json"
EXAMPLE_PATH = ROOT / "PACKAGE_SCOPE.v0.4.example.json"
EXPECTED_SCHEMA_ID = "urn:matrixharness:adct:package-scope:v0.4"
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


SCHEMA = load_json(SCHEMA_PATH)
EXAMPLE = load_json(EXAMPLE_PATH)


def _format_schema_errors(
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


def schema_errors(instance: dict[str, Any]) -> list[str]:
    return _format_schema_errors(SCHEMA, instance)


def _legacy_semantic_view(instance: dict[str, Any]) -> dict[str, Any]:
    """Project unchanged scientific closure checks onto the v0.3 validator."""
    projected = copy.deepcopy(instance)
    projected["schema_version"] = "adct-package-scope-v0.3"
    for entry in projected["required_entries"]:
        entry.pop("entry_spec_version")
        entry.pop("required_products")
        entry.pop("route_policy_ref")
        entry["execution_route"] = "Route choice is delegated to ROUTE_POLICY.json."
        wrt_names = [item["name"] for item in entry["wrt"]]
        entry["native_differentiable_target_refs"] = wrt_names
        entry["scientific_api"]["framework_native"] = True
    return projected


def semantic_errors(instance: dict[str, Any]) -> list[str]:
    errors = legacy_scope.semantic_errors(_legacy_semantic_view(instance))
    entries = instance["required_entries"]

    entry_ids = [entry["entry_id"] for entry in entries]
    duplicate_entries = sorted(
        value for value, count in Counter(entry_ids).items() if count > 1
    )
    if duplicate_entries:
        errors.append(f"duplicate entry_id: {duplicate_entries}")

    for entry in entries:
        entry_id = entry["entry_id"]
        wrt_names = [item["name"] for item in entry["wrt"]]
        targets = entry["native_differentiable_target_refs"]
        framework_native = entry["scientific_api"]["framework_native"]
        if framework_native and targets != wrt_names:
            errors.append(
                f"{entry_id} framework-native targets must exactly match wrt order"
            )
        if not framework_native and targets:
            errors.append(
                f"{entry_id} route-neutral entry must have no native targets"
            )

        additional_products = [
            record["product"]
            for record in entry["additional_required_derivatives"]
        ]
        expected_products = [
            "value",
            entry["base_adapter_derivative"],
            *additional_products,
        ]
        if entry["required_products"] != expected_products:
            errors.append(
                f"{entry_id} required_products must equal value, base derivative, "
                "and additional products in frozen order"
            )
    return errors


def validation_errors(instance: dict[str, Any]) -> tuple[list[str], list[str]]:
    schema = schema_errors(instance)
    semantic = [] if schema else semantic_errors(instance)
    return schema, semantic


def adapter_status(instance: dict[str, Any]) -> str:
    for entry in instance.get("required_entries", []):
        products = entry.get("required_products", [])
        if "hvp" in products or "hessian" in products:
            return SECOND_ORDER_STATUS
    return "first_order_adapter_ready"


def duplicate_loader_failures() -> list[str]:
    failures: list[str] = []
    controls = {
        "scope top-level duplicate": '{"schema_version":"x","schema_version":"y"}',
        "scope nested duplicate": '{"required_entries":[{"entry_id":"x","entry_id":"y"}]}',
    }
    for name, payload in controls.items():
        try:
            loads_json(payload, name)
        except ValueError:
            continue
        failures.append(f"{name}: duplicate key was accepted")
    return failures


def nonfinite_loader_failures() -> list[str]:
    failures: list[str] = []
    for token in ("NaN", "Infinity", "-Infinity"):
        try:
            loads_json('{"value":' + token + "}", "nonfinite control")
        except ValueError:
            continue
        failures.append(f"{token}: non-finite JSON constant was accepted")
    return failures


def run_self_tests() -> list[str]:
    failures: list[str] = []
    if version("jsonschema") != EXPECTED_JSONSCHEMA_VERSION:
        failures.append(
            "jsonschema version mismatch: expected "
            f"{EXPECTED_JSONSCHEMA_VERSION}, got {version('jsonschema')}"
        )
    Draft202012Validator.check_schema(SCHEMA)
    if SCHEMA.get("$id") != EXPECTED_SCHEMA_ID:
        failures.append(f"schema $id mismatch: expected {EXPECTED_SCHEMA_ID}")
    schema, semantic = validation_errors(EXAMPLE)
    if schema or semantic:
        failures.append(
            f"synthetic scope example failed: schema={schema}, semantic={semantic}"
        )
    failures.extend(duplicate_loader_failures())
    failures.extend(nonfinite_loader_failures())
    return failures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a route-open PACKAGE_SCOPE.json instance."
    )
    parser.add_argument("--scope", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    failures = run_self_tests()
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("route-open scope controls: PASS")
    if args.scope is not None:
        try:
            instance = load_json(args.scope)
        except (OSError, ValueError) as error:
            print(f"FAIL: {error}")
            return 1
        schema, semantic = validation_errors(instance)
        if schema or semantic:
            for error in schema:
                print(f"FAIL schema: {error}")
            for error in semantic:
                print(f"FAIL semantic: {error}")
            return 1
        print(f"scope instance: PASS ({args.scope})")
        status = adapter_status(instance)
        if status == SECOND_ORDER_STATUS:
            print(status)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
