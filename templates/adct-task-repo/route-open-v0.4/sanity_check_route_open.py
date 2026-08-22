#!/usr/bin/env python3
"""Zero-scoring explicit-product sanity for route-open v0.4 candidates."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
import importlib
import importlib.util
import json
from importlib.metadata import version as distribution_version
from pathlib import Path
import re
import sys
from typing import Any

import numpy as np

from verify_route_contract import (
    candidate_contract_errors,
    load_json as load_route_json,
)
from verify_scope_v0_4 import (
    EXPECTED_JSONSCHEMA_VERSION,
    SECOND_ORDER_STATUS,
    load_json as load_scope_json,
    validation_errors,
)


UNRESOLVED = re.compile(
    r"\{\{[^{}]+\}\}|REPLACE_ME|TBD|UNINSTANTIATED", re.IGNORECASE
)
BASE_PACKAGE_METHODS = ("entries", "entry", "declaration", "describe")

# Conditional task-authoring gate. Leave this false for route-neutral tasks.
# A task whose frozen scope requires framework-native composition must replace
# ``_framework_native_derivative_probe`` with its direct framework transform
# and set this literal to True before candidate sanity can run.
FRAMEWORK_NATIVE_DERIVATIVE_PROBE_INSTANTIATED = False


def _load_module(target: str, from_path: bool):
    if not from_path:
        return importlib.import_module(target)
    root = Path(target).resolve()
    init_file = root / "__init__.py"
    spec = importlib.util.spec_from_file_location(
        root.name, init_file, submodule_search_locations=[str(root)]
    )
    if spec is None or spec.loader is None:
        raise ImportError("candidate package has no loadable package root")
    module = importlib.util.module_from_spec(spec)
    sys.modules[root.name] = module
    spec.loader.exec_module(module)
    return module


def _load_fixture(path: Path) -> dict[str, Any]:
    fixture = load_route_json(path)
    if UNRESOLVED.search(json.dumps(fixture, sort_keys=True)):
        raise ValueError("fixture still contains unresolved authoring sentinels")
    return fixture


def _load_scope(path: Path) -> dict[str, Any]:
    if distribution_version("jsonschema") != EXPECTED_JSONSCHEMA_VERSION:
        raise RuntimeError(
            "route-open scope validation requires jsonschema=="
            + EXPECTED_JSONSCHEMA_VERSION
        )
    scope = load_scope_json(path)
    if scope.get("schema_version") != "adct-package-scope-v0.4":
        raise ValueError("route-open sanity requires adct-package-scope-v0.4")
    schema, semantic = validation_errors(scope)
    if schema or semantic:
        raise ValueError("invalid route-open package scope: " + (schema + semantic)[0])
    if scope["scope_status"] != "scope_frozen":
        raise ValueError("package scope is not frozen")
    return scope


def _load_route_contracts(
    scope: dict[str, Any], policy_path: Path, declaration_path: Path
) -> tuple[dict[str, Any], dict[str, Any]]:
    policy = load_route_json(policy_path)
    declaration = load_route_json(declaration_path)
    errors = candidate_contract_errors(scope, policy, declaration)
    if errors:
        raise ValueError("invalid route contract: " + errors[0])
    return policy, declaration


def _required_entry_ids(scope: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(record["entry_id"] for record in scope["required_entries"])


def _resolve_package_callable(module: Any, qualified_name: str) -> Any:
    prefix = module.__name__ + "."
    if not qualified_name.startswith(prefix):
        raise ValueError(
            "scientific API export is outside candidate package: " + qualified_name
        )
    relative_name = qualified_name[len(prefix) :]
    if not relative_name:
        raise TypeError("scientific API qualified name identifies no callable")
    current = module
    for component in relative_name.split("."):
        current = getattr(current, component, None)
        if current is None:
            break
    if not callable(current):
        raise TypeError("scientific API export is not callable: " + qualified_name)
    return current


def _shape(raw: list[Any], symbols: Mapping[str, Any]) -> tuple[int, ...]:
    return tuple(int(symbols.get(item, item)) for item in raw)


def _array(record: dict[str, Any], symbols: Mapping[str, Any]) -> np.ndarray:
    legality_basis = record.get("legality_basis")
    if not isinstance(legality_basis, str) or not legality_basis.strip():
        raise ValueError("fixture value needs a non-empty legality_basis")
    value = np.asarray(record["value"], dtype=record["dtype"])
    if value.shape != _shape(record["shape"], symbols):
        raise ValueError("fixture value does not match its public shape")
    return value


def _boundary_value(value: Any) -> bool:
    return isinstance(value, (np.ndarray, np.generic, int, float, complex, bool))


def _all_finite(value: Any) -> bool:
    try:
        return bool(np.all(np.isfinite(np.asarray(value))))
    except (TypeError, ValueError):
        return False


def _check_result(
    product: str,
    entry_name: str,
    value: Any,
    expected: Mapping[str, Any],
    symbols: Mapping[str, Any],
) -> None:
    if not _boundary_value(value):
        raise TypeError(f"{product} returned a non-boundary object: {entry_name}")
    materialized = np.asarray(value)
    if materialized.shape != _shape(expected["shape"], symbols):
        raise ValueError(f"{product} shape differs: {entry_name}")
    if not _all_finite(materialized):
        raise ValueError(f"{product} is non-finite or non-numeric: {entry_name}")
    if materialized.dtype != np.dtype(expected["dtype"]):
        raise TypeError(f"{product} dtype differs: {entry_name}")


def _framework_native_derivative_probe(
    framework_name: str,
    native_fn: Any,
    x: np.ndarray,
    constants: Mapping[str, np.ndarray],
    targets: tuple[str, ...],
) -> Mapping[str, bool]:
    """Run the task-instantiated framework's real derivative transform.

    When a frozen consumer sets ``scientific_api.framework_native`` true, the
    task author must replace this hook with direct calls to the named public
    framework API. The hook must construct framework-native inputs, request and
    materialize a derivative for every exact target, and return those target
    keys in frozen order with literal ``True`` values. It must not inspect a
    route declaration, select a route, or compare scientific reference values.
    """
    raise NotImplementedError(
        "framework-native derivative probe is not instantiated"
    )


def _ensure_framework_native_probe_authored(scope: Mapping[str, Any]) -> None:
    required = any(
        entry["scientific_api"]["framework_native"]
        for entry in scope["required_entries"]
    )
    if (
        required
        and FRAMEWORK_NATIVE_DERIVATIVE_PROBE_INSTANTIATED is not True
    ):
        raise RuntimeError(
            "framework-native derivative probe authoring gate is not complete"
        )


def _ensure_first_order(scope: Mapping[str, Any]) -> None:
    for entry in scope["required_entries"]:
        products = entry["required_products"]
        if "hvp" in products or "hessian" in products:
            raise RuntimeError(SECOND_ORDER_STATUS)


def run(
    target: str,
    from_path: bool,
    fixture_path: Path,
    scope_path: Path,
    policy_path: Path,
    declaration_path: Path,
) -> int:
    scope = _load_scope(scope_path)
    policy, declaration = _load_route_contracts(
        scope, policy_path, declaration_path
    )
    fixture = _load_fixture(fixture_path)
    if fixture.get("task_id") != scope["task_id"]:
        raise ValueError("fixture and package scope task IDs differ")
    _ensure_first_order(scope)
    _ensure_framework_native_probe_authored(scope)

    required_records = tuple(scope["required_entries"])
    required = _required_entry_ids(scope)
    fixture_entries = tuple(fixture.get("entries", ()))
    if fixture_entries != required:
        raise ValueError("fixture does not cover exact required-entry sequence")

    module = _load_module(target, from_path)
    factory = getattr(module, fixture["factory_name"], None)
    if not callable(factory):
        raise TypeError("candidate exposes no callable public factory")
    package = factory()
    if not all(callable(getattr(package, name, None)) for name in BASE_PACKAGE_METHODS):
        raise TypeError("candidate package protocol is incomplete")
    if not isinstance(getattr(package, "name", None), str) or not package.name:
        raise TypeError("candidate package name is missing")
    if not isinstance(getattr(package, "version", None), str) or not package.version:
        raise TypeError("candidate package version is missing")

    declared_raw = package.entries()
    if isinstance(declared_raw, (str, bytes)):
        raise TypeError("package.entries() must return entry names, not text")
    declared = tuple(declared_raw)
    if not all(isinstance(name, str) and name for name in declared):
        raise TypeError("every declared entry name must be a non-empty string")
    if len(set(declared)) != len(declared):
        raise ValueError("declared entry names must be unique")
    if declared != required:
        raise ValueError("package.entries() differs from frozen required-entry sequence")

    declared_entries: dict[str, Any] = {}
    for name in declared:
        entry = package.entry(name)
        if getattr(entry, "name", None) != name:
            raise ValueError("entry.name differs from requested name: " + name)
        declared_entries[name] = entry
    package_declaration = package.declaration()
    if not isinstance(package_declaration, Mapping):
        raise TypeError("package.declaration() must return a Mapping")
    if package_declaration != declaration:
        raise ValueError(
            "package.declaration() differs from canonical route declaration"
        )
    if not isinstance(package.describe(), Mapping):
        raise TypeError("package.describe() must return a Mapping")

    for record in required_records:
        _resolve_package_callable(module, record["scientific_api"]["qualified_name"])

    unknown = fixture.get("unknown_entry_sentinel")
    if not isinstance(unknown, str) or not unknown or unknown in declared:
        raise ValueError("fixture needs an undeclared unknown-entry sentinel")
    try:
        package.entry(unknown)
    except Exception:
        pass
    else:
        raise ValueError("package.entry() must raise for an unknown entry")

    symbols = fixture["symbols"]
    for scope_record, declaration_record in zip(
        required_records, declaration["declarations"], strict=True
    ):
        name = scope_record["entry_id"]
        record = fixture["entries"][name]
        required_products = list(scope_record["required_products"])
        if record.get("required_products") != required_products:
            raise ValueError("fixture product order differs from scope: " + name)
        if declaration_record["products"] != required_products:
            raise ValueError("declaration product order differs from scope: " + name)
        expected_products = record.get("expected_products")
        if not isinstance(expected_products, Mapping):
            raise TypeError("fixture expected_products must be a mapping: " + name)
        if tuple(expected_products) != tuple(required_products):
            raise ValueError("fixture expected product order differs from scope: " + name)

        expected_constants = tuple(record["constant_names"])
        if not all(isinstance(key, str) and key for key in expected_constants):
            raise TypeError("fixture constant names must be non-empty strings")
        entry = declared_entries[name]
        actual_constants = getattr(entry, "constant_names", None)
        if isinstance(actual_constants, (str, bytes)):
            raise TypeError("entry.constant_names must be a sequence of names")
        if tuple(actual_constants) != expected_constants:
            raise ValueError("constant-name contract differs: " + name)
        constants = {
            key: _array(fixture["constants"][key], symbols)
            for key in expected_constants
        }
        x = _array(record["diff_var"], symbols)
        state = entry.prepare(constants)

        value = entry.value(state, x)
        _check_result("value", name, value, expected_products["value"], symbols)
        base_product = scope_record["base_adapter_derivative"]
        if base_product in {"gradient", "jacobian"}:
            jacobian = getattr(entry, "jacobian", None)
            if not callable(jacobian):
                raise TypeError("dense base derivative method is missing: " + name)
            dense_base = jacobian(state, x)
            _check_result(
                base_product,
                name,
                dense_base,
                expected_products[base_product],
                symbols,
            )
        elif base_product not in {"jvp", "vjp"}:
            raise ValueError("unsupported base derivative product: " + name)

        product_inputs = record.get("product_inputs", {})
        expected_input_products = tuple(
            product for product in required_products if product in {"jvp", "vjp"}
        )
        if not isinstance(product_inputs, Mapping) or tuple(product_inputs) != expected_input_products:
            raise ValueError("fixture product-input order differs from scope: " + name)
        if "jvp" in required_products:
            jvp = getattr(entry, "jvp", None)
            if not callable(jvp):
                raise TypeError("jvp method is missing: " + name)
            if _shape(expected_products["jvp"]["shape"], symbols) != _shape(
                expected_products["value"]["shape"], symbols
            ) or np.dtype(expected_products["jvp"]["dtype"]) != np.dtype(
                expected_products["value"]["dtype"]
            ):
                raise ValueError("jvp expected topology differs from value: " + name)
            tangent = _array(product_inputs["jvp"]["tangent"], symbols)
            if tangent.shape != x.shape or tangent.dtype != x.dtype:
                raise ValueError("jvp tangent topology differs from packed x: " + name)
            jvp_value = jvp(state, x, tangent)
            _check_result("jvp", name, jvp_value, expected_products["jvp"], symbols)
        if "vjp" in required_products:
            vjp = getattr(entry, "vjp", None)
            if not callable(vjp):
                raise TypeError("vjp method is missing: " + name)
            if _shape(expected_products["vjp"]["shape"], symbols) != x.shape or np.dtype(
                expected_products["vjp"]["dtype"]
            ) != x.dtype:
                raise ValueError("vjp expected topology differs from packed x: " + name)
            cotangent = _array(product_inputs["vjp"]["cotangent"], symbols)
            value_expected = expected_products["value"]
            if cotangent.shape != _shape(value_expected["shape"], symbols):
                raise ValueError("vjp cotangent topology differs from value: " + name)
            if cotangent.dtype != np.dtype(value_expected["dtype"]):
                raise TypeError("vjp cotangent dtype differs from value: " + name)
            vjp_value = vjp(state, x, cotangent)
            _check_result("vjp", name, vjp_value, expected_products["vjp"], symbols)

        if scope_record["scientific_api"]["framework_native"]:
            # This is a task-consumer requirement only. Candidate-selected
            # route records neither enable nor satisfy this framework surface.
            framework = getattr(package, "framework", None)
            native = getattr(package, "native", None)
            if not callable(framework) or not callable(native):
                raise TypeError(
                    "required framework-native extension is incomplete: " + name
                )
            framework_name = framework()
            if not isinstance(framework_name, str) or not framework_name:
                raise TypeError("framework() must return a non-empty string")
            native_fn = native(name)
            if not callable(native_fn):
                raise TypeError("framework-native path is not callable: " + name)
            targets = tuple(scope_record["native_differentiable_target_refs"])
            probe = _framework_native_derivative_probe(
                framework_name, native_fn, x, constants, targets
            )
            if not isinstance(probe, Mapping) or tuple(probe) != targets:
                raise TypeError(
                    "framework-native probe must cover exact targets: " + name
                )
            if any(probe[target] is not True for target in targets):
                raise ValueError("framework-native derivative probe failed: " + name)

    del policy  # validated authority; route selection never dispatches execution
    print("route-open sanity: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="route-open public sanity check")
    parser.add_argument("target", help="candidate import name or package path")
    parser.add_argument("--path", action="store_true")
    parser.add_argument(
        "--fixture", type=Path, default=Path(__file__).with_name("smoke_fixture.json")
    )
    parser.add_argument(
        "--scope", type=Path, default=Path(__file__).with_name("PACKAGE_SCOPE.json")
    )
    parser.add_argument(
        "--policy", type=Path, default=Path(__file__).with_name("ROUTE_POLICY.json")
    )
    parser.add_argument(
        "--declaration",
        type=Path,
        default=Path(__file__).with_name("ROUTE_DECLARATION.json"),
    )
    args = parser.parse_args()
    try:
        return run(
            args.target,
            args.path,
            args.fixture,
            args.scope,
            args.policy,
            args.declaration,
        )
    except RuntimeError as error:
        if str(error) == SECOND_ORDER_STATUS:
            print(SECOND_ORDER_STATUS)
            return 2
        print("route-open sanity: FAIL [RuntimeError]")
        return 1
    except Exception as error:
        print("route-open sanity: FAIL [" + type(error).__name__ + "]")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
