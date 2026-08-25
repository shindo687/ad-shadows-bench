#!/usr/bin/env python3
"""Fail-closed schema and semantic verification for bounded registration v1."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = (
    REPOSITORY
    / "templates/bounded-scope-registration-v1"
    / "release-scope-registration-v1.schema.json"
)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_nonfinite_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def load_json_strict(path: str | Path) -> Any:
    """Load JSON while rejecting duplicate keys and NaN/Infinity extensions."""

    return json.loads(
        Path(path).read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
    )


def canonical_json_bytes(value: Any) -> bytes:
    """Canonical bytes for this schema's string/bool/integer JSON domain."""

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def candidate_tuple_payload(record: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "scope_definition_source_identity": record[
            "scope_definition_source_identity"
        ],
        "candidate_identity": record["candidate_identity"],
    }
    if "upstream_task_identity" in record:
        payload["upstream_task_identity"] = record["upstream_task_identity"]
    return payload


def candidate_tuple_sha256(record: dict[str, Any]) -> str:
    return canonical_sha256(candidate_tuple_payload(record))


def release_tuple_payload(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidate_tuple_sha256": record["candidate_tuple_sha256"],
        "workflow_pool_identity": record["workflow_pool_identity"],
    }


def release_tuple_sha256(record: dict[str, Any]) -> str:
    return canonical_sha256(release_tuple_payload(record))


def _schema_errors(record: Any, schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [
        f"schema {error.json_path}: {error.message}"
        for error in sorted(validator.iter_errors(record), key=lambda item: item.json_path)
    ]


def _unique_ids(
    rows: Any, field: str, label: str, errors: list[str]
) -> dict[str, dict[str, Any]]:
    if not isinstance(rows, list):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        identity = row.get(field)
        if not isinstance(identity, str):
            continue
        if identity in result:
            errors.append(f"duplicate {label} {field}: {identity} (index {index})")
        else:
            result[identity] = row
    return result


def _positive_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 0
    )


def _same_number(observed: Any, expected: float) -> bool:
    return _positive_finite_number(observed) and math.isclose(
        float(observed), expected, rel_tol=1e-12, abs_tol=0.0
    )


def semantic_errors(record: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["record must be a JSON object"]

    scope = record.get("declared_scope")
    scope_source = record.get("scope_definition_source_identity")
    if isinstance(scope, dict) and isinstance(scope_source, dict):
        expected_scope_digest = canonical_sha256(scope)
        if scope_source.get("declared_scope_sha256") != expected_scope_digest:
            errors.append("declared_scope_sha256 does not match canonical declared_scope")

    interfaces = [] if not isinstance(scope, dict) else scope.get(
        "exported_ad_interfaces", []
    )
    declared = _unique_ids(interfaces, "interface_id", "interface", errors)

    selection = {} if not isinstance(scope, dict) else scope.get(
        "scope_selection_evidence", {}
    )
    seeds = [] if not isinstance(selection, dict) else selection.get(
        "scientific_consumption_seeds", []
    )
    seed_map = _unique_ids(seeds, "seed_id", "consumption seed", errors)
    for interface_id, interface in declared.items():
        for field in ("api_semantic_evidence_ref", "independent_oracle_evidence_ref"):
            if not isinstance(interface.get(field), str) or not interface[field].strip():
                errors.append(f"interface {interface_id} lacks independent {field}")
        refs = interface.get("scientific_consumption_seed_ids", [])
        if not isinstance(refs, list):
            continue
        unknown = [ref for ref in refs if ref not in seed_map]
        if unknown:
            errors.append(
                f"interface {interface_id} references unknown consumption seeds: {unknown}"
            )
        independent_kinds = {
            seed_map[ref].get("kind") for ref in refs if ref in seed_map
        }
        if not independent_kinds.intersection({"use_case", "direct_capability_case"}):
            errors.append(
                f"interface {interface_id} semantics rely only on workflow seeds"
            )

    if record.get("registration_state") != "registered":
        return errors

    try:
        expected_candidate_tuple = candidate_tuple_sha256(record)
        if record.get("candidate_tuple_sha256") != expected_candidate_tuple:
            errors.append("candidate_tuple_sha256 does not match canonical candidate tuple")
        expected_release_tuple = release_tuple_sha256(record)
        if record.get("release_tuple_sha256") != expected_release_tuple:
            errors.append("release_tuple_sha256 does not match canonical release tuple")
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"cannot materialize canonical release tuples: {exc}")
        expected_candidate_tuple = None
        expected_release_tuple = None

    if expected_candidate_tuple is not None:
        public_ci = record.get("public_ci", {})
        if not isinstance(public_ci, dict) or public_ci.get(
            "candidate_tuple_sha256"
        ) != record.get("candidate_tuple_sha256"):
            errors.append("public_ci is not bound to candidate_tuple_sha256")

    if expected_release_tuple is not None:
        for section in (
            "benchmark_evidence",
            "engineering_review",
            "examiner_evidence",
            "editor_decision",
        ):
            value = record.get(section, {})
            if not isinstance(value, dict) or value.get(
                "release_tuple_sha256"
            ) != record.get("release_tuple_sha256"):
                errors.append(f"{section} is not bound to release_tuple_sha256")

    examiner = record.get("examiner_evidence", {})
    results = [] if not isinstance(examiner, dict) else examiner.get(
        "interface_results", []
    )
    examined = _unique_ids(results, "interface_id", "examiner interface", errors)
    if set(examined) != set(declared):
        errors.append(
            "examiner interface set does not exactly equal declared interface set"
        )
    if isinstance(examiner, dict) and examiner.get(
        "private_receipt_sha256"
    ) == examiner.get("sanitized_receipt_sha256"):
        errors.append("private and sanitized Examiner receipt digests must differ")

    benchmark = record.get("benchmark_evidence", {})
    workflows = [] if not isinstance(benchmark, dict) else benchmark.get(
        "paired_workflows", []
    )
    _unique_ids(workflows, "workflow_id", "workflow", errors)
    for workflow in workflows if isinstance(workflows, list) else []:
        if not isinstance(workflow, dict):
            continue
        workflow_id = workflow.get("workflow_id", "<unknown>")
        policy = workflow.get("measurement_policy", {})
        samples = workflow.get("paired_samples_seconds", [])
        if not isinstance(policy, dict) or not isinstance(samples, list):
            continue
        repetitions = policy.get("paired_repetitions")
        if not isinstance(repetitions, int) or isinstance(repetitions, bool):
            errors.append(f"workflow {workflow_id} has invalid repetition count")
            continue
        if repetitions < 7 or len(samples) != repetitions:
            errors.append(
                f"workflow {workflow_id} sample count does not equal >=7 repetitions"
            )
        if policy.get("warmup") != "both_arms_before_measurement":
            errors.append(f"workflow {workflow_id} is not warmed before measurement")
        if policy.get("pair_order") != ["ad_seconds", "no_ad_seconds"]:
            errors.append(f"workflow {workflow_id} has non-normative pair ordering")
        ad_samples: list[float] = []
        no_ad_samples: list[float] = []
        for pair_index, pair in enumerate(samples):
            if not isinstance(pair, list) or len(pair) != 2 or not all(
                _positive_finite_number(item) for item in pair
            ):
                errors.append(
                    f"workflow {workflow_id} pair {pair_index} is not positive finite [AD, no-AD]"
                )
                continue
            ad_samples.append(float(pair[0]))
            no_ad_samples.append(float(pair[1]))
        if len(ad_samples) != len(samples) or not ad_samples:
            continue
        ad_median = float(statistics.median(ad_samples))
        no_ad_median = float(statistics.median(no_ad_samples))
        speedup = no_ad_median / ad_median
        if not _same_number(workflow.get("ad_median_seconds"), ad_median):
            errors.append(f"workflow {workflow_id} AD median is not recomputable")
        if not _same_number(workflow.get("no_ad_median_seconds"), no_ad_median):
            errors.append(f"workflow {workflow_id} no-AD median is not recomputable")
        if not _same_number(workflow.get("speedup"), speedup):
            errors.append(f"workflow {workflow_id} speedup is not recomputable")
        if not speedup > 1:
            errors.append(f"workflow {workflow_id} recomputed speedup is not > 1")

    calibration = {} if not isinstance(examiner, dict) else examiner.get(
        "calibration", {}
    )
    mutants = [] if not isinstance(calibration, dict) else calibration.get(
        "targeted_mutants", []
    )
    _unique_ids(mutants, "mutant_id", "mutant", errors)
    return errors


def verify_record(
    record: Any, schema: dict[str, Any] | None = None
) -> list[str]:
    if schema is None:
        schema = load_json_strict(DEFAULT_SCHEMA)
    return _schema_errors(record, schema) + semantic_errors(record)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    arguments = parser.parse_args(argv)
    try:
        record = load_json_strict(arguments.record)
        schema = load_json_strict(arguments.schema)
        Draft202012Validator.check_schema(schema)
    except (OSError, ValueError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2
    errors = verify_record(record, schema)
    if errors:
        for error in errors:
            print(f"INVALID: {error}", file=sys.stderr)
        return 1
    print("PASS: bounded-scope registration v1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
