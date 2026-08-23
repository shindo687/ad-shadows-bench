"""Exact declared-version dispatch with no v0.4-to-v1.0 conversion."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parent


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


V10 = _load_module("_adct_scope_v10_for_dispatch", ROOT / "verify_scope_v1.py")

VALIDATORS = {
    "adct-package-scope-v1.0": V10.validation_errors,
}


def _v04_validation_errors(
    instance: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """Retain full-template v0.4 dispatch without requiring it for v1.0."""

    path = ROOT.parent / "route-open-v0.4/verify_scope_v0_4.py"
    if not path.is_file():
        raise ValueError("v0.4 validator is not installed in this v1.0-only task")
    module = _load_module("_adct_scope_v04_for_dispatch", path)
    return module.validation_errors(instance)


def scope_validation_errors(
    instance: dict[str, Any],
) -> tuple[list[str], list[str]]:
    version = instance.get("schema_version")
    if version == "adct-package-scope-v0.4":
        return _v04_validation_errors(instance)
    validator = VALIDATORS.get(version)
    if validator is None:
        raise ValueError(f"unsupported route-open schema version: {version!r}")
    return validator(instance)
