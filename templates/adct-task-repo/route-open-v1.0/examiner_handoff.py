#!/usr/bin/env python3
"""Generate and validate the thin public-only EXAMINER_HANDOFF.json."""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Iterator

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import (  # noqa: E402
    canonical_json_bytes,
    document_sha256,
    file_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_for_handoff", ROOT / "verify_scope_v1.py")
ROUTE = _load_module(
    "_adct_route_v10_for_handoff", ROOT / "verify_route_contract_v1.py"
)
SCHEMA = load_json(ROOT / "public-examiner-handoff-v1.0.schema.json")

CANONICAL_PATH_CANDIDATES = (
    ("scope", ("PACKAGE_SCOPE.json", "PACKAGE_SCOPE.v1.0.example.json")),
    ("route_policy", ("ROUTE_POLICY.json", "ROUTE_POLICY.example.json")),
    (
        "package_quality_or_milestone_contract",
        ("PACKAGE_QUALITY_CONTRACT_V1.md", "MILESTONE_CONTRACT.md"),
    ),
    ("adapter_contract", ("adapter_spec.py",)),
    ("public_sanity", ("sanity_check_route_open.py",)),
)

# These are forbidden field names, not forbidden words in public rationale text.
FORBIDDEN_KEYS = frozenset(
    {
        "candidate_results",
        "engine",
        "pack",
        "environment",
        "controls",
        "control",
        "case",
        "cases",
        "case_definitions",
        "private_cases",
        "private_inputs",
        "private_systems",
        "seeds",
        "sizes",
        "schedules",
        "references",
        "reference",
        "oracles",
        "oracle",
        "tolerances",
        "tolerance",
        "windows",
        "window",
        "thresholds",
        "threshold",
        "mutants",
        "mutant",
        "mutation_inventory",
        "raw_logs",
        "raw_receipts",
        "attempt_state",
        "custody_path",
        "custody_locator",
        "custody_credential",
        "runner",
        "image",
        "platform_runner",
        "platform_runner_configuration",
        "platform_root",
        "platform_root_configuration",
        "registry",
        "service",
        "router",
        "dsl",
        "plugin",
        "automatic_resolver",
        "ready_commit",
        "ready_tree",
    }
)


def _iter_keys(value: Any, path: str = "$") -> Iterator[tuple[str, str]]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield path, key
            yield from _iter_keys(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _iter_keys(item, f"{path}[{index}]")


def _identity(kind: str, value: str) -> dict[str, str]:
    return {"kind": kind, "id": value}


def _ordered_identities(
    scope: dict[str, Any], policy: dict[str, Any], canonical: list[dict[str, str]]
) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for entry in scope["required_entries"]:
        entry_id = entry["entry_id"]
        result.append(_identity("entry", f"{entry_id}@{entry['entry_spec_version']}"))
        for index, product in enumerate(entry["required_products"]):
            result.append(_identity("product", f"{entry_id}:{index}:{product}"))
        result.append(
            _identity(
                "l3_disposition",
                f"{entry_id}:{entry['l3']['applicability']}",
            )
        )
    for workflow in scope["required_workflows"]:
        workflow_id = workflow["workflow_id"]
        result.append(_identity("workflow", workflow_id))
        for index, entry_id in enumerate(workflow["entry_ids"]):
            result.append(_identity("occurrence", f"{workflow_id}:{index}:{entry_id}"))
        for index, binding in enumerate(workflow["input_output_bindings"]):
            if binding["binding_kind"] == "entry":
                consumer = binding["consumer_entry_id"]
            else:
                consumer = binding["consumer_ref"]
            result.append(
                _identity(
                    "binding",
                    f"{workflow_id}:{index}:{binding['producer_entry_id']}:"
                    f"{binding['producer_output_name']}->{consumer}:"
                    f"{binding['consumer_input_name']}",
                )
            )
    for record in policy["policies"]:
        routes = ",".join(record["allowed_routes"])
        result.append(
            _identity(
                "route",
                f"{record['entry']}@{record['entry_spec_version']}:"
                f"{record['mode']}:{routes}:fallback=forbidden",
            )
        )
    quality = next(
        item for item in canonical if item["role"] == "package_quality_or_milestone_contract"
    )
    sanity = next(item for item in canonical if item["role"] == "public_sanity")
    result.append(_identity("delivery", f"{quality['path']}:{quality['sha256']}"))
    result.append(_identity("sanity", f"{sanity['path']}:{sanity['sha256']}"))
    return result


def _projection_digest(handoff: dict[str, Any]) -> str:
    payload = {
        key: copy.deepcopy(handoff[key])
        for key in (
            "schema_version",
            "task_id",
            "host_id",
            "readiness",
            "canonical_contracts",
            "ordered_public_identities",
        )
    }
    return document_sha256(payload)


def _canonical_paths(root: Path) -> list[tuple[str, str]]:
    selected: list[tuple[str, str]] = []
    for role, candidates in CANONICAL_PATH_CANDIDATES:
        relative = next((item for item in candidates if (root / item).is_file()), None)
        if relative is None:
            raise FileNotFoundError(
                f"missing canonical {role}; expected one of {list(candidates)}"
            )
        selected.append((role, relative))
    return selected


def generate_handoff(root: Path) -> dict[str, Any]:
    """Derive only from frozen public task files; no candidate input is accepted."""

    root = Path(root).resolve()
    canonical_paths = _canonical_paths(root)
    paths = {role: root / relative for role, relative in canonical_paths}
    scope = load_json(paths["scope"])
    policy = load_json(paths["route_policy"])
    task_errors = ROUTE.task_contract_errors(scope, policy)
    if task_errors:
        raise ValueError("canonical task is invalid: " + "; ".join(task_errors))
    expected_ready = {
        "scope_frozen": True,
        "task_ready": True,
        "candidate_may_start": True,
        "official_final_may_open": False,
    }
    if scope["readiness"] != expected_ready:
        raise ValueError("examiner handoff requires an exact public ready state")
    canonical = [
        {"role": role, "path": relative, "sha256": file_sha256(root / relative)}
        for role, relative in canonical_paths
    ]
    handoff: dict[str, Any] = {
        "schema_version": "adct-public-examiner-handoff-v1.0",
        "task_id": scope["task_id"],
        "host_id": scope["upstream"]["name"],
        "readiness": copy.deepcopy(scope["readiness"]),
        "canonical_contracts": canonical,
        "ordered_public_identities": _ordered_identities(scope, policy, canonical),
        "normalized_projection_sha256": "0" * 64,
        "nonclaims": [
            "deterministic noncanonical public projection only",
            "no private examiner design or custody material",
            "no candidate result or acceptance",
            "official final remains closed",
        ],
    }
    handoff["normalized_projection_sha256"] = _projection_digest(handoff)
    return handoff


def validation_errors(handoff: dict[str, Any], root: Path) -> list[str]:
    errors = schema_error_messages(Draft202012Validator(SCHEMA), handoff)
    for path, key in _iter_keys(handoff):
        normalized = key.lower().replace("-", "_")
        if normalized in FORBIDDEN_KEYS:
            errors.append(f"{path}.{key}: forbidden public handoff field")
    if errors:
        return errors
    expected = generate_handoff(root)
    if handoff != expected:
        errors.append("handoff diverges from canonical frozen public task files")
    if handoff["normalized_projection_sha256"] != _projection_digest(handoff):
        errors.append("normalized public projection digest differs")
    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--validate", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.validate:
        handoff = load_json(args.validate)
        errors = validation_errors(handoff, args.root)
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 1
        print("route-open v1.0 public examiner handoff: PASS")
        return 0
    print(canonical_json_bytes(generate_handoff(args.root)).decode("utf-8"), end="")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
