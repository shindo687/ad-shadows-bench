#!/usr/bin/env python3
"""Fail-closed checker for the P0 task-facing adshadow compatibility profile.

The checker intentionally validates only a separately supplied public export
projection. It never imports adshadow, a candidate, a host, or a benchmark
artifact. A schema-valid projection is structural evidence only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


REPO = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO / "templates/adct-task-repo/adshadow-compatibility-projection-v0.schema.json"
FIXTURES = REPO / "tools/fixtures/adshadow-task-compatibility"
VALID_FIXTURE = FIXTURES / "valid-projection.json"
INVALID_FIXTURES = (
    FIXTURES / "invalid-extra-field.json",
    FIXTURES / "invalid-record-slot-kind.json",
    FIXTURES / "invalid-protocol-slot-kind.json",
    FIXTURES / "invalid-wrong-version.json",
)


class CompatibilityGateError(ValueError):
    """Raised when a requested conformance claim lacks a closed projection."""


def _canonical_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _load_json(path: Path) -> tuple[object, bytes]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise CompatibilityGateError(f"cannot read {path}: {type(exc).__name__}") from exc
    try:
        return json.loads(raw), raw
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CompatibilityGateError(f"{path} is not UTF-8 JSON: {type(exc).__name__}") from exc


def _error_key(error: object) -> tuple[str, str, str]:
    path = "/".join(str(item) for item in getattr(error, "path"))
    schema_path = "/".join(str(item) for item in getattr(error, "schema_path"))
    return path, schema_path, str(error)


def _validate_instance(instance: object, schema: object, label: str) -> None:
    errors = sorted(Draft202012Validator(schema).iter_errors(instance), key=_error_key)
    if errors:
        details = "; ".join(error.message for error in errors)
        raise CompatibilityGateError(f"{label} violates projection schema: {details}")


def _require_canonical(raw: bytes, instance: object, label: str) -> None:
    if raw != _canonical_json(instance):
        raise CompatibilityGateError(f"{label} is not canonical UTF-8 JSON")


def validate_projection(path: Path | None) -> None:
    if path is None:
        raise CompatibilityGateError(
            "implementation projection is required for a conformance claim; "
            "template similarity is not conformance"
        )
    schema, schema_raw = _load_json(SCHEMA_PATH)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise CompatibilityGateError(f"projection schema is invalid: {exc.message}") from exc
    _require_canonical(schema_raw, schema, "projection schema")
    instance, raw = _load_json(path)
    _require_canonical(raw, instance, str(path))
    _validate_instance(instance, schema, str(path))


def _expect_rejected(path: Path, schema: object) -> None:
    instance, raw = _load_json(path)
    _require_canonical(raw, instance, str(path))
    try:
        _validate_instance(instance, schema, str(path))
    except CompatibilityGateError:
        return
    raise CompatibilityGateError(f"negative control unexpectedly accepted: {path.name}")


def check() -> None:
    schema, schema_raw = _load_json(SCHEMA_PATH)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise CompatibilityGateError(f"projection schema is invalid: {exc.message}") from exc
    _require_canonical(schema_raw, schema, "projection schema")

    valid, valid_raw = _load_json(VALID_FIXTURE)
    _require_canonical(valid_raw, valid, str(VALID_FIXTURE))
    _validate_instance(valid, schema, str(VALID_FIXTURE))

    for path in INVALID_FIXTURES:
        _expect_rejected(path, schema)

    try:
        _require_canonical(valid_raw.replace(b"\n", b"\r\n"), valid, "CRLF negative")
    except CompatibilityGateError:
        pass
    else:
        raise CompatibilityGateError("CRLF-only drift unexpectedly accepted")

    try:
        validate_projection(None)
    except CompatibilityGateError:
        pass
    else:
        raise CompatibilityGateError("missing projection unexpectedly accepted")


def main() -> int:
    parser = argparse.ArgumentParser(description="check public adshadow compatibility projections")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="run schema and negative controls")
    group.add_argument("--projection", type=Path, help="canonical custody-side public export projection")
    arguments = parser.parse_args()
    try:
        if arguments.check:
            check()
            print("adshadow task compatibility: CHECK PASS")
        else:
            validate_projection(arguments.projection)
            print("adshadow task compatibility: PROJECTION PASS")
    except CompatibilityGateError as exc:
        print(f"adshadow task compatibility: FAIL [{exc}]")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
