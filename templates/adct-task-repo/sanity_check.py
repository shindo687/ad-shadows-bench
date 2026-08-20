#!/usr/bin/env python3
"""Zero-scoring structural check for an instantiated public task repository.

This script checks importability, public protocol members, fixture-backed
boundary shapes/dtypes, the exact frozen required-entry set, scientific API
exports, and every required native differentiability target. It never compares
scientific values and must not be treated as a grading signal.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
import importlib
import importlib.util
import json
import pathlib
import re
import sys
from importlib.metadata import version as distribution_version
from typing import Any

import numpy as np

from verify_scope_schema import (
    EXPECTED_JSONSCHEMA_VERSION,
    load_json,
    validation_errors,
)


UNRESOLVED = re.compile(
    r"\{\{[^{}]+\}\}|REPLACE_ME|TBD|UNINSTANTIATED", re.IGNORECASE
)
BASE_PACKAGE_METHODS = (
    "entries",
    "entry",
    "declaration",
    "describe",
)

# Authoring gate: set to literal True only after replacing
# ``_native_derivative_probe`` with a real framework derivative probe covering
# every frozen required entry's non-empty native target list.
NATIVE_DERIVATIVE_PROBE_INSTANTIATED = False


def _load_module(target: str, from_path: bool):
    if not from_path:
        return importlib.import_module(target)
    root = pathlib.Path(target).resolve()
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


def _load_fixture(path: pathlib.Path) -> dict[str, Any]:
    fixture = load_json(path)
    if UNRESOLVED.search(json.dumps(fixture, sort_keys=True)):
        raise ValueError("fixture still contains unresolved authoring sentinels")
    return fixture


def _load_scope(path: pathlib.Path) -> dict[str, Any]:
    if distribution_version("jsonschema") != EXPECTED_JSONSCHEMA_VERSION:
        raise RuntimeError(
            "package scope validation requires jsonschema=="
            + EXPECTED_JSONSCHEMA_VERSION
        )
    scope = load_json(path)
    schema, semantic = validation_errors(scope)
    if schema or semantic:
        first = (schema + semantic)[0]
        raise ValueError("invalid package scope: " + first)
    if scope["scope_status"] != "scope_frozen":
        raise ValueError("package scope is not frozen")
    return scope


def _required_entry_ids(scope: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(record["entry_id"] for record in scope["required_entries"])


def _resolve_package_callable(module: Any, qualified_name: str) -> Any:
    prefix = module.__name__ + "."
    if not qualified_name.startswith(prefix):
        raise ValueError(
            "scientific API export is outside candidate package: "
            + qualified_name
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
        raise TypeError(
            "scientific API export is not callable: " + qualified_name
        )
    return current


def _shape(raw: list[Any], symbols: dict[str, Any]) -> tuple[int, ...]:
    return tuple(int(symbols.get(item, item)) for item in raw)


def _array(record: dict[str, Any], symbols: dict[str, Any]) -> np.ndarray:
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
    """Return false, rather than raise, for non-numeric boundary contents."""
    try:
        return bool(np.all(np.isfinite(np.asarray(value))))
    except (TypeError, ValueError):
        return False


def _check_finiteness_helper() -> int:
    """Exercise finite/non-numeric structural negatives without a candidate."""
    controls = (
        (np.asarray([1.0], dtype=np.float64), True),
        (np.asarray([np.nan], dtype=np.float64), False),
        (np.asarray([np.inf], dtype=np.float64), False),
        (np.str_("not-a-number"), False),
        (np.asarray(["not-a-number"], dtype=object), False),
    )
    if all(_all_finite(value) is expected for value, expected in controls):
        print("finiteness helper: PASS")
        return 0
    print("finiteness helper: FAIL")
    return 1


def _native_derivative_probe(
    framework_name: str,
    native_fn: Any,
    x: np.ndarray,
    constants: Mapping[str, np.ndarray],
    targets: tuple[str, ...],
) -> Mapping[str, bool]:
    """Run the instantiated framework's real differentiation transform.

    Task authors must replace this single hook with direct calls to the public
    differentiation API named by ``framework_name``. For every target, the hook
    must construct framework-native inputs, request a derivative, and
    materialize that derivative successfully before returning literal ``True``.
    It must not compare against reference values or grading windows.
    """
    raise NotImplementedError("native derivative probe is not instantiated")


def run(
    target: str,
    from_path: bool,
    fixture_path: pathlib.Path,
    scope_path: pathlib.Path,
) -> int:
    if NATIVE_DERIVATIVE_PROBE_INSTANTIATED is not True:
        raise RuntimeError("native derivative probe authoring gate is not complete")
    fixture = _load_fixture(fixture_path)
    scope = _load_scope(scope_path)
    required_records = tuple(scope["required_entries"])
    required = _required_entry_ids(scope)
    scope_by_id = {
        record["entry_id"]: record for record in required_records
    }
    if fixture.get("task_id") != scope["task_id"]:
        raise ValueError("fixture and package scope task IDs differ")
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
    fixture_entries = tuple(fixture.get("entries", ()))
    if declared != required:
        raise ValueError(
            "package.entries() differs from frozen required-entry sequence"
        )
    if fixture_entries != required:
        raise ValueError("fixture does not cover exact required-entry sequence")
    declared_entries = {}
    for name in declared:
        entry = package.entry(name)
        if getattr(entry, "name", None) != name:
            raise ValueError("entry.name differs from requested name: " + name)
        declared_entries[name] = entry
    if not isinstance(package.declaration(), Mapping):
        raise TypeError("package.declaration() must return a Mapping")
    if not isinstance(package.describe(), Mapping):
        raise TypeError("package.describe() must return a Mapping")

    for record in required_records:
        qualified_name = record["scientific_api"]["qualified_name"]
        _resolve_package_callable(module, qualified_name)

    # The validated scope and exact-set checks make this loop cover every
    # required entry, rather than a candidate-selected or fixture subset.
    unknown = fixture.get("unknown_entry_sentinel")
    if not isinstance(unknown, str) or not unknown or unknown in declared:
        raise ValueError("fixture needs an undeclared unknown-entry sentinel")
    try:
        package.entry(unknown)
    except Exception:  # required rejection path
        pass
    else:
        raise ValueError("package.entry() must raise for an unknown entry")

    symbols = fixture["symbols"]
    for name, record in fixture["entries"].items():
        if name not in declared:
            raise ValueError("fixture entry is not declared: " + name)
        entry = declared_entries[name]
        expected_constants = tuple(record["constant_names"])
        if not all(isinstance(key, str) and key for key in expected_constants):
            raise TypeError("fixture constant names must be non-empty strings")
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
        jacobian = entry.jacobian(state, x)
        if not _boundary_value(value) or not _boundary_value(jacobian):
            raise TypeError("non-boundary object returned: " + name)
        value_array = np.asarray(value)
        jacobian_array = np.asarray(jacobian)
        expected = record["expected_value"]
        if value_array.shape != _shape(expected["shape"], symbols):
            raise ValueError("value shape differs: " + name)
        if not _all_finite(value_array):
            raise ValueError("value is non-finite or non-numeric: " + name)
        if value_array.dtype != np.dtype(expected["dtype"]):
            raise TypeError("value dtype differs: " + name)
        expected_jacobian = record["expected_jacobian"]
        if jacobian_array.shape != _shape(expected_jacobian["shape"], symbols):
            raise ValueError("Jacobian shape differs: " + name)
        if not _all_finite(jacobian_array):
            raise ValueError("Jacobian is non-finite or non-numeric: " + name)
        if jacobian_array.dtype != np.dtype(expected_jacobian["dtype"]):
            raise TypeError("Jacobian dtype differs: " + name)
        native_required = record.get("native_path_required")
        if not isinstance(native_required, bool):
            raise TypeError("native_path_required must be a JSON boolean: " + name)
        raw_targets = record.get("native_differentiable_inputs")
        if isinstance(raw_targets, (str, bytes)):
            raise TypeError("native differentiable inputs must be a list: " + name)
        targets = tuple(raw_targets or ())
        scope_targets = tuple(scope_by_id[name]["native_differentiable_target_refs"])
        if not all(isinstance(target, str) and target for target in targets):
            raise TypeError("native differentiable targets must be non-empty strings")
        if len(set(targets)) != len(targets):
            raise ValueError("native differentiable targets must be unique: " + name)
        if targets != scope_targets:
            raise ValueError("fixture native targets differ from scope: " + name)
        if native_required != bool(scope_targets):
            raise ValueError("native requirement and differentiable targets disagree: " + name)
        if native_required:
            framework = getattr(package, "framework", None)
            native = getattr(package, "native", None)
            if not callable(framework) or not callable(native):
                raise TypeError("required native extension is incomplete: " + name)
            framework_name = framework()
            if not isinstance(framework_name, str) or not framework_name:
                raise TypeError("framework() must return a non-empty string")
            native_fn = native(name)
            if not callable(native_fn):
                raise TypeError("native path is not callable: " + name)
            probe = _native_derivative_probe(
                framework_name, native_fn, x, constants, targets
            )
            if not isinstance(probe, Mapping) or set(probe) != set(targets):
                raise TypeError("native derivative probe must cover exact targets: " + name)
            if any(probe[target] is not True for target in targets):
                raise ValueError("native derivative probe failed: " + name)

    print("sanity: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="public interface sanity check")
    parser.add_argument("target", nargs="?", help="candidate import name or package path")
    parser.add_argument("--path", action="store_true", help="load target from a package path")
    parser.add_argument(
        "--check-finiteness-helper",
        action="store_true",
        help="run finite/non-numeric helper controls without loading a candidate",
    )
    parser.add_argument(
        "--fixture",
        type=pathlib.Path,
        default=pathlib.Path(__file__).with_name("smoke_fixture.json"),
    )
    parser.add_argument(
        "--scope",
        type=pathlib.Path,
        default=pathlib.Path(__file__).with_name("PACKAGE_SCOPE.json"),
    )
    args = parser.parse_args()
    if args.check_finiteness_helper:
        return _check_finiteness_helper()
    if args.target is None:
        parser.error("target is required unless --check-finiteness-helper is used")
    try:
        return run(args.target, args.path, args.fixture, args.scope)
    except Exception as exc:  # structural diagnostics only
        print("sanity: FAIL [" + type(exc).__name__ + "]")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
