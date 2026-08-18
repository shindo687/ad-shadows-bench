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
REQUIRED_TOP_LEVEL_KEYS = {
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
OPTIONAL_TOP_LEVEL_KEYS = {"score_profile_sha256"}
ALLOWED_TOP_LEVEL_KEYS = REQUIRED_TOP_LEVEL_KEYS | OPTIONAL_TOP_LEVEL_KEYS
EMPTY_TEMPLATE_FACT_FIELDS = ALLOWED_TOP_LEVEL_KEYS - {
    "schema_version",
    "layer_receipts",
}
GIT_PATTERN = r"^(?:[0-9a-f]{40}|[0-9a-f]{64})(?![\s\S])"
SHA256_PATTERN = r"^[0-9a-f]{64}(?![\s\S])"
AUTHORITY_PATTERN = r"^A-[0-9]{4}(?![\s\S])"
OPAQUE_TOKEN_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}(?![\s\S])"
VERDICT_TOKEN_PATTERN = r"^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])"
UTC_TIMESTAMP_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]+)?(?:Z|\+00:00)(?![\s\S])"
)
GIT_COMMIT = re.compile(GIT_PATTERN)
SHA256 = re.compile(SHA256_PATTERN)
AUTHORITY = re.compile(AUTHORITY_PATTERN)
OPAQUE_TOKEN = re.compile(OPAQUE_TOKEN_PATTERN)
VERDICT_TOKEN = re.compile(VERDICT_TOKEN_PATTERN)
UTC_TIMESTAMP = re.compile(UTC_TIMESTAMP_PATTERN)


class ContractError(ValueError):
    """A structural ADCT result-contract violation."""


def _load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ContractError(f"{path}: top level must be an object")
    return value


def _nullable_pattern(value: object, field: str, pattern: re.Pattern[str]) -> None:
    if value is not None and (
        not isinstance(value, str) or pattern.fullmatch(value) is None
    ):
        raise ContractError(f"{field}: malformed value")


def _nullable_timestamp(value: object) -> None:
    if value is None:
        return
    if not isinstance(value, str) or UTC_TIMESTAMP.fullmatch(value) is None:
        raise ContractError("timestamp: expected null or an explicit UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError("timestamp: invalid ISO-8601 value") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ContractError("timestamp: must carry a UTC offset")


def validate_record(record: dict) -> None:
    if not REQUIRED_TOP_LEVEL_KEYS <= set(record) or not set(record) <= ALLOWED_TOP_LEVEL_KEYS:
        missing = sorted(REQUIRED_TOP_LEVEL_KEYS - set(record))
        extra = sorted(set(record) - ALLOWED_TOP_LEVEL_KEYS)
        raise ContractError(f"top-level keys: missing={missing}, extra={extra}")
    if record["schema_version"] != SCHEMA_VERSION:
        raise ContractError("schema_version: unsupported value")

    _nullable_pattern(record["task_id"], "task_id", OPAQUE_TOKEN)
    _nullable_pattern(record["candidate_commit"], "candidate_commit", GIT_COMMIT)
    _nullable_pattern(record["submission_commit"], "submission_commit", GIT_COMMIT)
    _nullable_pattern(record["scorer_repo"], "scorer_repo", OPAQUE_TOKEN)
    _nullable_pattern(record["scorer_commit"], "scorer_commit", GIT_COMMIT)
    _nullable_pattern(record["verdict"], "verdict", VERDICT_TOKEN)
    _nullable_pattern(
        record["environment_digest"], "environment_digest", SHA256
    )
    _nullable_pattern(
        record["machine_fingerprint"], "machine_fingerprint", SHA256
    )
    if "score_profile_sha256" in record:
        _nullable_pattern(record["score_profile_sha256"], "score_profile_sha256", SHA256)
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
    non_null = sorted(
        field for field in EMPTY_TEMPLATE_FACT_FIELDS if record.get(field) is not None
    )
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


def _nullable_string_schema(property_schema: dict, field: str) -> dict:
    alternatives = property_schema.get("anyOf")
    if not isinstance(alternatives, list) or len(alternatives) != 2:
        raise ContractError(f"schema: {field} must have null/string alternatives")
    null_branches = [item for item in alternatives if item == {"type": "null"}]
    string_branches = [item for item in alternatives if item.get("type") == "string"]
    if len(null_branches) != 1 or len(string_branches) != 1:
        raise ContractError(f"schema: {field} null/string alternatives drifted")
    return string_branches[0]


def validate_schema_shape(schema: dict) -> None:
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise ContractError("schema: unexpected dialect")
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        raise ContractError("schema: top-level closed-object policy missing")
    if set(schema.get("required", [])) != REQUIRED_TOP_LEVEL_KEYS:
        raise ContractError("schema: required fields drifted")
    if set(schema.get("properties", {})) != ALLOWED_TOP_LEVEL_KEYS:
        raise ContractError("schema: allowed property fields drifted")
    properties = schema["properties"]
    if properties["schema_version"].get("const") != SCHEMA_VERSION:
        raise ContractError("schema: version constant drifted")

    for field in ("candidate_commit", "submission_commit", "scorer_commit"):
        branch = _nullable_string_schema(properties[field], field)
        if branch.get("pattern") != GIT_PATTERN:
            raise ContractError(f"schema: {field} pattern drifted")
    for field in ("environment_digest", "machine_fingerprint", "score_profile_sha256"):
        branch = _nullable_string_schema(properties[field], field)
        if branch.get("pattern") != SHA256_PATTERN:
            raise ContractError(f"schema: {field} pattern drifted")
    if "score_profile_sha256" in schema.get("required", []):
        raise ContractError("schema: score_profile_sha256 must remain optional")
    authority = _nullable_string_schema(properties["authority"], "authority")
    if authority.get("pattern") != AUTHORITY_PATTERN:
        raise ContractError("schema: authority pattern drifted")

    for field in ("task_id", "scorer_repo"):
        branch = _nullable_string_schema(properties[field], field)
        if branch.get("pattern") != OPAQUE_TOKEN_PATTERN or branch.get("maxLength") != 128:
            raise ContractError(f"schema: {field} opaque-token contract drifted")
    verdict = _nullable_string_schema(properties["verdict"], "verdict")
    if verdict.get("pattern") != VERDICT_TOKEN_PATTERN or verdict.get("maxLength") != 64:
        raise ContractError("schema: verdict opaque-token contract drifted")

    timestamp = properties["timestamp"]
    if (
        set(timestamp.get("type", [])) != {"string", "null"}
        or timestamp.get("format") != "date-time"
        or timestamp.get("pattern") != UTC_TIMESTAMP_PATTERN
    ):
        raise ContractError("schema: UTC timestamp contract drifted")

    layers = properties["layer_receipts"]
    if (
        layers.get("type") != "array"
        or layers.get("minItems") != 4
        or layers.get("maxItems") != 4
    ):
        raise ContractError("schema: layer count is not fixed at four")
    prefix = layers.get("prefixItems")
    if not isinstance(prefix, list) or len(prefix) != 4 or layers.get("items") is not False:
        raise ContractError("schema: ordered four-layer contract missing")
    for expected_layer, item in enumerate(prefix, start=1):
        if (
            item.get("type") != "object"
            or item.get("additionalProperties") is not False
            or set(item.get("required", [])) != {"layer", "receipt_sha256"}
            or set(item.get("properties", {})) != {"layer", "receipt_sha256"}
        ):
            raise ContractError("schema: closed layer receipt shape drifted")
        if item["properties"]["layer"].get("const") != expected_layer:
            raise ContractError("schema: ordered layer index drifted")
        receipt = _nullable_string_schema(
            item["properties"]["receipt_sha256"],
            f"layer_receipts[{expected_layer}].receipt_sha256",
        )
        if receipt.get("pattern") != SHA256_PATTERN:
            raise ContractError("schema: layer receipt digest pattern drifted")


def _expect_rejected(name: str, record: dict, *, empty: bool = False) -> str:
    try:
        if empty:
            validate_empty_template(record)
        else:
            validate_record(record)
    except ContractError:
        return name
    raise AssertionError(f"negative control was not rejected: {name}")


def _expect_schema_rejected(name: str, schema: dict) -> str:
    try:
        validate_schema_shape(schema)
    except ContractError:
        return name
    raise AssertionError(f"schema drift control was not rejected: {name}")


def main() -> None:
    schema = _load(SCHEMA_PATH)
    template = _load(TEMPLATE_PATH)
    validate_schema_shape(schema)
    validate_empty_template(template)

    populated = copy.deepcopy(template)
    populated.update(
        {
            "task_id": "ADCT-QUSPIN-RECONSTRUCTED",
            "candidate_commit": "a" * 40,
            "submission_commit": "b" * 40,
            "scorer_repo": "ad-shadows-bench",
            "scorer_commit": "c" * 40,
            "verdict": "RECONSTRUCTED",
            "environment_digest": "e" * 64,
            "machine_fingerprint": "f" * 64,
            "score_profile_sha256": "a" * 64,
            "timestamp": "2026-08-17T00:00:00Z",
            "authority": "A-9999",
        }
    )
    for item, fill in zip(populated["layer_receipts"], "1234", strict=True):
        item["receipt_sha256"] = fill * 64
    validate_record(populated)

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

    commit_with_trailing_newline = copy.deepcopy(template)
    commit_with_trailing_newline["candidate_commit"] = "a" * 40 + "\n"
    controls.append(
        _expect_rejected(
            "candidate_commit_trailing_newline", commit_with_trailing_newline
        )
    )

    malformed_receipt = copy.deepcopy(template)
    malformed_receipt["layer_receipts"][0]["receipt_sha256"] = "not-a-sha256"
    controls.append(_expect_rejected("malformed_receipt_hash", malformed_receipt))

    receipt_with_trailing_newline = copy.deepcopy(template)
    receipt_with_trailing_newline["layer_receipts"][0]["receipt_sha256"] = (
        "a" * 64 + "\n"
    )
    controls.append(
        _expect_rejected(
            "receipt_hash_trailing_newline", receipt_with_trailing_newline
        )
    )

    malformed_score_profile = copy.deepcopy(template)
    malformed_score_profile["score_profile_sha256"] = "not-a-sha256"
    controls.append(
        _expect_rejected("malformed_score_profile_hash", malformed_score_profile)
    )

    score_profile_with_trailing_newline = copy.deepcopy(template)
    score_profile_with_trailing_newline["score_profile_sha256"] = "a" * 64 + "\n"
    controls.append(
        _expect_rejected(
            "score_profile_hash_trailing_newline", score_profile_with_trailing_newline
        )
    )

    score_profile_object = copy.deepcopy(template)
    score_profile_object["score_profile_sha256"] = {"sha256": "a" * 64}
    controls.append(_expect_rejected("score_profile_hash_object", score_profile_object))

    score_profile_object_with_extra_field = copy.deepcopy(template)
    score_profile_object_with_extra_field["score_profile_sha256"] = {
        "sha256": "a" * 64,
        "source": "RECONSTRUCTED_SHOULD_NOT_BE_ACCEPTED",
    }
    controls.append(
        _expect_rejected(
            "score_profile_hash_object_extra_field",
            score_profile_object_with_extra_field,
        )
    )

    private_task_path = copy.deepcopy(template)
    private_task_path["task_id"] = "../private/result"
    controls.append(_expect_rejected("private_task_path", private_task_path))

    drive_relative_task_path = copy.deepcopy(template)
    drive_relative_task_path["task_id"] = "C:private"
    controls.append(
        _expect_rejected("drive_relative_task_path", drive_relative_task_path)
    )

    scorer_url = copy.deepcopy(template)
    scorer_url["scorer_repo"] = "https://private.invalid/scorer"
    controls.append(_expect_rejected("scorer_url", scorer_url))

    opaque_scorer_uri = copy.deepcopy(template)
    opaque_scorer_uri["scorer_repo"] = "https:private.invalid"
    controls.append(_expect_rejected("opaque_scorer_uri", opaque_scorer_uri))

    raw_verdict_payload = copy.deepcopy(template)
    raw_verdict_payload["verdict"] = '{"raw_result":1}'
    controls.append(_expect_rejected("raw_verdict_payload", raw_verdict_payload))

    data_verdict_payload = copy.deepcopy(template)
    data_verdict_payload["verdict"] = "data:payload"
    controls.append(_expect_rejected("data_verdict_payload", data_verdict_payload))

    for name, field, value in (
        ("task_id_trailing_newline", "task_id", "ADCT-QUSPIN\n"),
        ("scorer_repo_trailing_newline", "scorer_repo", "ad-shadows-bench\n"),
        ("verdict_trailing_newline", "verdict", "RECONSTRUCTED\n"),
        ("authority_trailing_newline", "authority", "A-9999\n"),
        (
            "timestamp_trailing_newline",
            "timestamp",
            "2026-08-17T00:00:00Z\n",
        ),
    ):
        with_trailing_newline = copy.deepcopy(template)
        with_trailing_newline[field] = value
        controls.append(_expect_rejected(name, with_trailing_newline))

    layer_path = copy.deepcopy(template)
    layer_path["layer_receipts"][0]["path"] = "../private/result"
    controls.append(_expect_rejected("layer_path_extra_field", layer_path))

    non_utc_timestamp = copy.deepcopy(template)
    non_utc_timestamp["timestamp"] = "2026-08-17T08:00:00+08:00"
    controls.append(_expect_rejected("non_utc_timestamp", non_utc_timestamp))

    non_empty_template = copy.deepcopy(template)
    non_empty_template["task_id"] = "RECONSTRUCTED-STRUCTURAL-TEST"
    controls.append(
        _expect_rejected("non_empty_template", non_empty_template, empty=True)
    )

    non_empty_template_score_profile = copy.deepcopy(template)
    non_empty_template_score_profile["score_profile_sha256"] = "a" * 64
    controls.append(
        _expect_rejected(
            "non_empty_template_score_profile",
            non_empty_template_score_profile,
            empty=True,
        )
    )

    schema_drift_controls: list[str] = []

    candidate_pattern_removed = copy.deepcopy(schema)
    candidate_branch = _nullable_string_schema(
        candidate_pattern_removed["properties"]["candidate_commit"],
        "candidate_commit",
    )
    candidate_branch.pop("pattern")
    schema_drift_controls.append(
        _expect_schema_rejected("candidate_pattern_removed", candidate_pattern_removed)
    )

    layer_opened = copy.deepcopy(schema)
    layer_opened["properties"]["layer_receipts"]["prefixItems"][0][
        "additionalProperties"
    ] = True
    schema_drift_controls.append(
        _expect_schema_rejected("layer_additional_properties_enabled", layer_opened)
    )

    layer_array_type_removed = copy.deepcopy(schema)
    layer_array_type_removed["properties"]["layer_receipts"].pop("type")
    schema_drift_controls.append(
        _expect_schema_rejected(
            "layer_array_type_removed", layer_array_type_removed
        )
    )

    timestamp_format_removed = copy.deepcopy(schema)
    timestamp_format_removed["properties"]["timestamp"].pop("format")
    schema_drift_controls.append(
        _expect_schema_rejected("timestamp_format_removed", timestamp_format_removed)
    )

    score_profile_property_removed = copy.deepcopy(schema)
    score_profile_property_removed["properties"].pop("score_profile_sha256")
    schema_drift_controls.append(
        _expect_schema_rejected(
            "score_profile_property_removed", score_profile_property_removed
        )
    )

    print(
        json.dumps(
            {
                "schema": str(SCHEMA_PATH.relative_to(ROOT)),
                "template": str(TEMPLATE_PATH.relative_to(ROOT)),
                "schema_shape": "pass",
                "empty_template": "pass",
                "populated_positive_control": "pass_reconstructed_in_memory",
                "negative_controls_rejected": controls,
                "negative_control_count": len(controls),
                "schema_drift_controls_rejected": schema_drift_controls,
                "schema_drift_control_count": len(schema_drift_controls),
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
