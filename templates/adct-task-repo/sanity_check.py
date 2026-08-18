#!/usr/bin/env python3
"""Zero-scoring structural check for an instantiated public task repository.

This script checks importability, public protocol members, fixture-backed
boundary shapes/dtypes, and callable paths. It never compares scientific
values and must not be treated as a grading signal.
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import pathlib
import re
import sys
from typing import Any

import numpy as np


PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}")
PACKAGE_METHODS = (
    "entries",
    "entry",
    "declaration",
    "describe",
    "framework",
    "native",
)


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
    fixture = json.loads(path.read_text(encoding="utf-8"))
    if PLACEHOLDER.search(json.dumps(fixture, sort_keys=True)):
        raise ValueError("fixture still contains authoring placeholders")
    return fixture


def _shape(raw: list[Any], symbols: dict[str, Any]) -> tuple[int, ...]:
    return tuple(int(symbols.get(item, item)) for item in raw)


def _array(record: dict[str, Any], symbols: dict[str, Any]) -> np.ndarray:
    value = np.asarray(record["value"], dtype=record["dtype"])
    if value.shape != _shape(record["shape"], symbols):
        raise ValueError("fixture value does not match its public shape")
    return value


def _boundary_value(value: Any) -> bool:
    return isinstance(value, (np.ndarray, np.generic, int, float, complex, bool))


def run(target: str, from_path: bool, fixture_path: pathlib.Path) -> int:
    fixture = _load_fixture(fixture_path)
    module = _load_module(target, from_path)
    factory = getattr(module, fixture["factory_name"], None)
    if not callable(factory):
        raise TypeError("candidate exposes no callable public factory")
    package = factory()

    if not all(callable(getattr(package, name, None)) for name in PACKAGE_METHODS):
        raise TypeError("candidate package protocol is incomplete")
    if not isinstance(getattr(package, "name", None), str):
        raise TypeError("candidate package name is missing")
    if not isinstance(getattr(package, "version", None), str):
        raise TypeError("candidate package version is missing")

    declared = tuple(package.entries())
    symbols = fixture["symbols"]
    for name, record in fixture["entries"].items():
        if name not in declared:
            raise ValueError("fixture entry is not declared: " + name)
        entry = package.entry(name)
        expected_constants = tuple(record["constant_names"])
        if tuple(entry.constant_names) != expected_constants:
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
        if value_array.dtype != np.dtype(expected["dtype"]):
            raise TypeError("value dtype differs: " + name)
        expected_jacobian = record["expected_jacobian"]
        if jacobian_array.shape != _shape(expected_jacobian["shape"], symbols):
            raise ValueError("Jacobian shape differs: " + name)
        if jacobian_array.dtype != np.dtype(expected_jacobian["dtype"]):
            raise TypeError("Jacobian dtype differs: " + name)
        if not callable(package.native(name)):
            raise TypeError("native path is not callable: " + name)

    print("sanity: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="public interface sanity check")
    parser.add_argument("target", help="candidate import name or package path")
    parser.add_argument("--path", action="store_true", help="load target from a package path")
    parser.add_argument(
        "--fixture",
        type=pathlib.Path,
        default=pathlib.Path(__file__).with_name("smoke_fixture.json"),
    )
    args = parser.parse_args()
    try:
        return run(args.target, args.path, args.fixture)
    except Exception as exc:  # structural diagnostics only
        print("sanity: FAIL [" + type(exc).__name__ + "]")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
