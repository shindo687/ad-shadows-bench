"""Strict JSON and digest helpers shared by route-open v1.0 controls."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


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


def canonical_json_bytes(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def document_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schema_error_messages(validator, instance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for error in sorted(
        validator.iter_errors(instance), key=lambda item: list(item.absolute_path)
    ):
        location = "$"
        if error.absolute_path:
            location += "." + ".".join(str(item) for item in error.absolute_path)
        errors.append(f"{location}: {error.message}")
    return errors
