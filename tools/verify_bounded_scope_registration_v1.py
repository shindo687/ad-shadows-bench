#!/usr/bin/env python3
"""Fail-closed schema and semantic verification for bounded registration v1."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys
from typing import Any
from urllib.parse import urlsplit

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


def _parse_finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"JSON number overflows finite range: {value}")
    return parsed


def load_json_strict(path: str | Path) -> Any:
    """Load JSON while rejecting duplicates and every non-finite number."""

    return json.loads(
        Path(path).read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
        parse_float=_parse_finite_float,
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


def canonical_repository_uri_errors(value: Any) -> list[str]:
    """Return reasons a public Git repository URI is not in canonical form."""

    if not isinstance(value, str):
        return ["value is not a string"]
    errors: list[str] = []
    if not value.startswith("https://"):
        errors.append("scheme must be lowercase https")
    try:
        parts = urlsplit(value)
    except ValueError as exc:
        return [f"URI cannot be parsed: {exc}"]
    if parts.scheme != "https":
        errors.append("scheme must be https")
    if parts.username is not None or parts.password is not None:
        errors.append("userinfo is forbidden")
    try:
        port = parts.port
    except ValueError:
        port = None
        errors.append("port is invalid")
    if port is not None or ":" in parts.netloc:
        errors.append("explicit ports are forbidden")
    hostname = parts.hostname
    if hostname is None:
        errors.append("host is missing")
    else:
        if parts.netloc != hostname or hostname != hostname.lower():
            errors.append("host must be lowercase canonical text")
        labels = hostname.split(".")
        if any(
            not label
            or not re.fullmatch(r"[a-z0-9-]+", label)
            or label.startswith("-")
            or label.endswith("-")
            for label in labels
        ):
            errors.append("host labels are invalid")
    if parts.query or parts.fragment:
        errors.append("query and fragment are forbidden")
    if "%" in value:
        errors.append("percent encoding is forbidden")
    path = parts.path
    if not path.startswith("/") or path.endswith("/") or "//" in path:
        errors.append("path or trailing slash is not normalized")
    segments = path[1:].split("/") if path.startswith("/") else []
    if not segments or any(segment in {"", ".", ".."} for segment in segments):
        errors.append("empty and dot segments are forbidden")
    allowed_segment = re.compile(r"[A-Za-z0-9._~!$&'()*+,;=:@-]+")
    if any(not allowed_segment.fullmatch(segment) for segment in segments):
        errors.append("path contains noncanonical characters")
    if not segments or len(segments[-1]) <= 4 or not segments[-1].endswith(".git"):
        errors.append("repository path must end in .git")
    if hostname is not None and value != f"https://{hostname}{path}":
        errors.append("URI spelling is not canonical")
    return errors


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
        if scope_source.get("authority_role") != "candidate_independent_problem_repo":
            errors.append("scope authority is not a candidate-independent Problem Repo")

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

    repositories = {
        "Problem Repo": (
            scope_source.get("repository") if isinstance(scope_source, dict) else None
        ),
        "host package": (
            scope.get("host_package", {}).get("source", {}).get("repository")
            if isinstance(scope, dict)
            else None
        ),
    }
    upstream = record.get("upstream_task_identity")
    if isinstance(upstream, dict):
        repositories["upstream Task"] = upstream.get("source", {}).get("repository")
    if record.get("registration_state") == "registered":
        repositories.update(
            {
                "Candidate": record.get("candidate_identity", {})
                .get("source", {})
                .get("repository"),
                "workflow pool": record.get("workflow_pool_identity", {})
                .get("source", {})
                .get("repository"),
                "public CI": record.get("public_ci", {})
                .get("workflow", {})
                .get("repository"),
                "benchmark runner": record.get("benchmark_evidence", {})
                .get("runner", {})
                .get("repository"),
                "Engineering Review": record.get("engineering_review", {})
                .get("review_subject", {})
                .get("repository"),
            }
        )
    canonical_repositories: dict[str, str] = {}
    for label, repository in repositories.items():
        uri_errors = canonical_repository_uri_errors(repository)
        if uri_errors:
            errors.append(
                f"{label} is not a canonical public Git repository URI: "
                + "; ".join(uri_errors)
            )
        elif isinstance(repository, str):
            canonical_repositories[label] = repository

    if record.get("registration_state") != "registered":
        return errors

    problem_repository = canonical_repositories.get("Problem Repo")
    for role in ("Candidate", "workflow pool", "benchmark runner"):
        repository = canonical_repositories.get(role)
        if problem_repository is not None and repository == problem_repository:
            errors.append(f"Problem Repo must not alias the {role} repository")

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


def _receipt_errors(record: dict[str, Any], manifest: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["registered validation requires a materialized public receipt manifest"]
    if set(manifest) != {"schema_version", "receipts"} or manifest.get(
        "schema_version"
    ) != "adct-bounded-public-receipt-manifest-v1":
        errors.append("public receipt manifest has invalid envelope fields or version")
    receipts = manifest.get("receipts")
    expected_kinds = {
        "public_ci",
        "benchmark",
        "engineering_review",
        "examiner_sanitized",
        "editor_registration",
    }
    if not isinstance(receipts, dict) or set(receipts) != expected_kinds:
        errors.append("public receipt manifest must contain exactly five receipt kinds")
        return errors

    common = {"schema_version", "receipt_kind", "tuple_sha256", "conclusion"}
    extras = {
        "public_ci": {"run_id"},
        "benchmark": {"workflow_count"},
        "engineering_review": set(),
        "examiner_sanitized": {
            "private_receipt_sha256",
            "examiner_authority",
        },
        "editor_registration": {
            "registration_id",
            "editor_receipt_sha256",
            "evidence_receipt_sha256s",
        },
    }
    conclusions = {
        "public_ci": "pass",
        "benchmark": "pass",
        "engineering_review": "accept",
        "examiner_sanitized": "pass",
        "editor_registration": "register",
    }
    recorded_digests = {
        "public_ci": record.get("public_ci", {}).get("receipt_sha256"),
        "benchmark": record.get("benchmark_evidence", {}).get("receipt_sha256"),
        "engineering_review": record.get("engineering_review", {}).get(
            "receipt_sha256"
        ),
        "examiner_sanitized": record.get("examiner_evidence", {}).get(
            "sanitized_receipt_sha256"
        ),
        "editor_registration": record.get("editor_decision", {}).get(
            "registration_receipt_sha256"
        ),
    }
    material_digests: dict[str, str] = {}
    for kind in sorted(expected_kinds):
        receipt = receipts[kind]
        if not isinstance(receipt, dict):
            errors.append(f"{kind} receipt must be a JSON object")
            continue
        if set(receipt) != common | extras[kind]:
            errors.append(f"{kind} receipt has missing or extra fields")
        if receipt.get("schema_version") != "adct-bounded-public-receipt-envelope-v1":
            errors.append(f"{kind} receipt has wrong schema_version")
        if receipt.get("receipt_kind") != kind:
            errors.append(f"{kind} receipt_kind mismatch")
        material_digest = canonical_sha256(receipt)
        material_digests[kind] = material_digest
        if recorded_digests[kind] != material_digest:
            errors.append(f"{kind} materialized receipt digest mismatch")
        expected_tuple = (
            record.get("candidate_tuple_sha256")
            if kind == "public_ci"
            else record.get("release_tuple_sha256")
        )
        if receipt.get("tuple_sha256") != expected_tuple:
            errors.append(f"{kind} receipt tuple binding mismatch")
        if receipt.get("conclusion") != conclusions[kind]:
            errors.append(f"{kind} receipt conclusion is not {conclusions[kind]}")

    public_receipt = receipts["public_ci"]
    if isinstance(public_receipt, dict) and public_receipt.get("run_id") != record.get(
        "public_ci", {}
    ).get("run_id"):
        errors.append("public_ci receipt run_id mismatch")

    benchmark_receipt = receipts["benchmark"]
    workflows = record.get("benchmark_evidence", {}).get("paired_workflows", [])
    if isinstance(benchmark_receipt, dict) and benchmark_receipt.get(
        "workflow_count"
    ) != (len(workflows) if isinstance(workflows, list) else None):
        errors.append("benchmark receipt workflow_count mismatch")

    examiner_receipt = receipts["examiner_sanitized"]
    examiner = record.get("examiner_evidence", {})
    expected_authority = {
        key: examiner.get(key)
        for key in (
            "authority_id",
            "pack_sha256",
            "engine_sha256",
            "environment_sha256",
        )
    }
    if isinstance(examiner_receipt, dict):
        if examiner_receipt.get("private_receipt_sha256") != examiner.get(
            "private_receipt_sha256"
        ):
            errors.append("sanitized Examiner receipt private digest binding mismatch")
        if examiner_receipt.get("examiner_authority") != expected_authority:
            errors.append("sanitized Examiner receipt authority binding mismatch")

    editor_receipt = receipts["editor_registration"]
    editor = record.get("editor_decision", {})
    if isinstance(editor_receipt, dict):
        if editor_receipt.get("registration_id") != editor.get("registration_id"):
            errors.append("Editor/register receipt registration_id mismatch")
        if editor_receipt.get("editor_receipt_sha256") != editor.get(
            "editor_receipt_sha256"
        ):
            errors.append("Editor/register receipt decision digest mismatch")
        expected_evidence = {
            key: material_digests.get(key)
            for key in (
                "public_ci",
                "benchmark",
                "engineering_review",
                "examiner_sanitized",
            )
        }
        if editor_receipt.get("evidence_receipt_sha256s") != expected_evidence:
            errors.append("Editor/register receipt evidence digest bindings mismatch")
    return errors


def verify_record(record: Any, receipt_manifest: Any = None) -> list[str]:
    schema = load_json_strict(DEFAULT_SCHEMA)
    errors = _schema_errors(record, schema) + semantic_errors(record)
    if isinstance(record, dict) and record.get("registration_state") == "registered":
        errors.extend(_receipt_errors(record, receipt_manifest))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--receipt-manifest", type=Path)
    arguments = parser.parse_args(argv)
    try:
        record = load_json_strict(arguments.record)
        schema = load_json_strict(DEFAULT_SCHEMA)
        Draft202012Validator.check_schema(schema)
        receipt_manifest = (
            load_json_strict(arguments.receipt_manifest)
            if arguments.receipt_manifest is not None
            else None
        )
    except (OSError, ValueError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2
    errors = verify_record(record, receipt_manifest)
    if errors:
        for error in errors:
            print(f"INVALID: {error}", file=sys.stderr)
        return 1
    print("PASS: bounded-scope registration v1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
