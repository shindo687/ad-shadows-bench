#!/usr/bin/env python3
"""Mechanical checks for the non-custody ADCT result schema and empty template.

This checker intentionally uses only the standard library. It validates the
load-bearing contract invariants and reconstructed negative controls; it does
not score a candidate or write a result snapshot.
"""

from __future__ import annotations

import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "results/schema/adct-result-snapshot.schema.json"
TEMPLATE_PATH = ROOT / "results/templates/adct-quspin-empty.json"

SCHEMA_VERSION = "adct-result-snapshot-v0"
TOP_LEVEL_KEYS = {
    "schema_version",
    "task_id",
    "candidate_commit",
    "submission_commit",
    "scorer_repo",
    "scorer_commit",
    "verdict",
    "layer_receipts",
    "environment_digest",
    "machine_fingerprint",
    "timestamp",
    "authority",
}
NULL_TEMPLATE_FIELDS = TOP_LEVEL_KEYS - {"schema_version", "layer_receipts"}
GIT_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
AUTHORITY = re.compile(r"A-[0-9]{4}\Z")


class ContractError(ValueError):
    """A structural ADCT result-contract violation."""


def _load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ContractError(f"{path}: top level must be an object")
    return value


def _nullable_nonempty_string(value: object, field: str) -> None:
    if value is not None and (not isinstance(value, str) or not value):
        raise ContractError(f"{field}: expected null or non-empty string")


def _nullable_pattern(value: object, field: str, pattern: re.Pattern[str]) -> None:
    if value is not None and (
        not isinstance(value, str) or pattern.fullmatch(value) is None
    ):
        raise ContractError(f"{field}: malformed value")


def _nullable_timestamp(value: object) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not value:
        raise ContractError("timestamp: expected null or timezone-aware string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError("timestamp: invalid ISO-8601 value") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ContractError("timestamp: must carry a UTC offset")


def validate_record(record: dict) -> None:
    if set(record) != TOP_LEVEL_KEYS:
        missing = sorted(TOP_LEVEL_KEYS - set(record))
        extra = sorted(set(record) - TOP_LEVEL_KEYS)
        raise ContractError(f"top-level keys: missing={missing}, extra={extra}")
    if record["schema_version"] != SCHEMA_VERSION:
        raise ContractError("schema_version: unsupported value")

    _nullable_nonempty_string(record["task_id"], "task_id")
    _nullable_pattern(record["candidate_commit"], "candidate_commit", GIT_COMMIT)
    _nullable_pattern(record["submission_commit"], "submission_commit", GIT_COMMIT)
    _nullable_nonempty_string(record["scorer_repo"], "scorer_repo")
    _nullable_pattern(record["scorer_commit"], "scorer_commit", GIT_COMMIT)
    _nullable_nonempty_string(record["verdict"], "verdict")
    _nullable_pattern(
        record["environment_digest"], "environment_digest", SHA256
    )
    _nullable_pattern(
        record["machine_fingerprint"], "machine_fingerprint", SHA256
    )
    _nullable_timestamp(record["timestamp"])
    _nullable_pattern(record["authority"], "authority", AUTHORITY)

    layers = record["layer_receipts"]
    if not isinstance(layers, list) or len(layers) != 4:
        raise ContractError("layer_receipts: expected exactly four entries")
    for expected_layer, item in enumerate(layers, start=1):
        if not isinstance(item, dict) or set(item) != {"layer", "receipt_sha256"}:
            raise ContractError(
                f"layer_receipts[{expected_layer}]: unexpected shape"
            )
        if item["layer"] != expected_layer:
            raise ContractError(
                f"layer_receipts[{expected_layer}]: wrong ordered layer index"
            )
        _nullable_pattern(
            item["receipt_sha256"],
            f"layer_receipts[{expected_layer}].receipt_sha256",
            SHA256,
        )


def validate_empty_template(record: dict) -> None:
    validate_record(record)
    non_null = sorted(field for field in NULL_TEMPLATE_FIELDS if record[field] is not None)
    layer_non_null = [
        item["layer"]
        for item in record["layer_receipts"]
        if item["receipt_sha256"] is not None
    ]
    if non_null or layer_non_null:
        raise ContractError(
            "empty template contains result/provenance facts: "
            f"fields={non_null}, layers={layer_non_null}"
        )


def validate_schema_shape(schema: dict) -> None:
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise ContractError("schema: unexpected dialect")
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        raise ContractError("schema: top-level closed-object policy missing")
    if set(schema.get("required", [])) != TOP_LEVEL_KEYS:
        raise ContractError("schema: required fields drifted")
    if set(schema.get("properties", {})) != TOP_LEVEL_KEYS:
        raise ContractError("schema: property fields drifted")
    layers = schema["properties"]["layer_receipts"]
    if layers.get("minItems") != 4 or layers.get("maxItems") != 4:
        raise ContractError("schema: layer count is not fixed at four")
    prefix = layers.get("prefixItems")
    if not isinstance(prefix, list) or len(prefix) != 4 or layers.get("items") is not False:
        raise ContractError("schema: ordered four-layer contract missing")
    for expected_layer, item in enumerate(prefix, start=1):
        if item["properties"]["layer"].get("const") != expected_layer:
            raise ContractError("schema: ordered layer index drifted")


def _expect_rejected(name: str, record: dict, *, empty: bool = False) -> str:
    try:
        if empty:
            validate_empty_template(record)
        else:
            validate_record(record)
    except ContractError:
        return name
    raise AssertionError(f"negative control was not rejected: {name}")


def main() -> None:
    schema = _load(SCHEMA_PATH)
    template = _load(TEMPLATE_PATH)
    validate_schema_shape(schema)
    validate_empty_template(template)

    controls: list[str] = []

    with_identity = copy.deepcopy(template)
    with_identity["candidate_name"] = "RECONSTRUCTED_SHOULD_NOT_BE_ACCEPTED"
    controls.append(_expect_rejected("candidate_identity_extra_field", with_identity))

    with_oracle = copy.deepcopy(template)
    with_oracle["oracle"] = {"raw": "RECONSTRUCTED_SHOULD_NOT_BE_ACCEPTED"}
    controls.append(_expect_rejected("raw_oracle_extra_field", with_oracle))

    wrong_layer_count = copy.deepcopy(template)
    wrong_layer_count["layer_receipts"].pop()
    controls.append(_expect_rejected("wrong_layer_count", wrong_layer_count))

    malformed_commit = copy.deepcopy(template)
    malformed_commit["candidate_commit"] = "not-a-git-commit"
    controls.append(_expect_rejected("malformed_candidate_commit", malformed_commit))

    malformed_receipt = copy.deepcopy(template)
    malformed_receipt["layer_receipts"][0]["receipt_sha256"] = "not-a-sha256"
    controls.append(_expect_rejected("malformed_receipt_hash", malformed_receipt))

    non_empty_template = copy.deepcopy(template)
    non_empty_template["task_id"] = "RECONSTRUCTED-STRUCTURAL-TEST"
    controls.append(
        _expect_rejected("non_empty_template", non_empty_template, empty=True)
    )

    print(
        json.dumps(
            {
                "schema": str(SCHEMA_PATH.relative_to(ROOT)),
                "template": str(TEMPLATE_PATH.relative_to(ROOT)),
                "schema_shape": "pass",
                "empty_template": "pass",
                "negative_controls_rejected": controls,
                "negative_control_count": len(controls),
                "custody_material_read": False,
                "grading_performed": False,
                "snapshot_written": False,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
