#!/usr/bin/env python3
"""Validate the route-open ADCT package-scope v1.0 outer profile."""

from __future__ import annotations

import argparse
import copy
import importlib.util
from itertools import product
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
TEMPLATE_ROOT = ROOT.parent
for path in (ROOT, TEMPLATE_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from contract_common import (  # noqa: E402
    document_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)
from numeric_policy import resolve_output_dtype  # noqa: E402


def _load_v04():
    path = TEMPLATE_ROOT / "route-open-v0.4/verify_scope_v0_4.py"
    spec = importlib.util.spec_from_file_location("_adct_v04_scope_for_v1", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


V04 = _load_v04()
SCHEMA_PATH = ROOT / "package-scope-v1.0.schema.json"
EXAMPLE_PATH = ROOT / "PACKAGE_SCOPE.v1.0.example.json"
SCHEMA = load_json(SCHEMA_PATH)


def _v1_example() -> dict[str, Any]:
    result = copy.deepcopy(V04.EXAMPLE)
    result["schema_version"] = "adct-package-scope-v1.0"
    result["scope_status"] = "scope_frozen"
    result["readiness"] = {
        "scope_frozen": True,
        "task_ready": True,
        "candidate_may_start": True,
        "official_final_may_open": False,
    }
    for entry in result["required_entries"]:
        entry["prepared_state_contract"] = {
            "status": "required",
            "ownership": "candidate_owned_snapshot",
            "mutation_policy": "deep_immutable_or_defensive_materialization",
            "host_use_policy": "consume_verified_snapshot_or_revalidate_before_host_call",
        }
        entry["call_input_snapshot_contract"] = {
            "inputs": [
                "x",
                "declared_tangent",
                "declared_cotangent",
                "nested_buffers",
                "files",
                "opaque_handle_material",
            ],
            "timing": "before_lock_wait_worker_dispatch_callback_await_or_other_consumption_gap",
            "ownership": "candidate_owned_no_alias_snapshot",
            "consumption": "consume_exact_verified_snapshot_without_new_mutable_alias_or_toctou_window",
        }
        product_shapes = {
            "value": [],
            "gradient": ["n_parameters"],
            "jacobian": ["n_parameters"],
            "jvp": [],
            "vjp": ["n_parameters"],
        }
        entry["output_validation_contract"] = {
            "policy_source": "task_frozen",
            "applies_to_decoded_bridge_output": True,
            "products": [
                {
                    "product": item,
                    "numeric_type": "real",
                    "dtype": "float64",
                    "shape": product_shapes[item],
                    "finite": True,
                }
                for item in entry["required_products"]
            ],
        }
    entry_id = result["required_entries"][0]["entry_id"]
    result["applicability_matrix"] = {
        "matrix_kind": "entry_x_stratum",
        "strata": [
            {
                "stratum_id": "direct",
                "semantics": "The direct public execution/topology class.",
            },
            {
                "stratum_id": "partitioned",
                "semantics": "A distinct finite partitioned execution/topology class.",
            },
        ],
        "cells": [
            {"entry_id": entry_id, "stratum_id": "direct", "status": "required"},
            {
                "entry_id": entry_id,
                "stratum_id": "partitioned",
                "status": "not_applicable",
                "review_ledger_ref": "REVIEW_LEDGER.json#entry-stratum-partitioned",
            },
        ],
    }
    return result


EXAMPLE = _v1_example()


def _v04_projection(instance: dict[str, Any]) -> dict[str, Any]:
    projected = copy.deepcopy(instance)
    projected["schema_version"] = "adct-package-scope-v0.4"
    projected.pop("readiness", None)
    projected.pop("applicability_matrix", None)
    for entry in projected.get("required_entries", []):
        entry.pop("prepared_state_contract", None)
        entry.pop("call_input_snapshot_contract", None)
        entry.pop("output_validation_contract", None)
    return projected


def schema_errors(instance: dict[str, Any]) -> list[str]:
    return schema_error_messages(Draft202012Validator(SCHEMA), instance)


def semantic_errors(instance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    v04_schema, v04_semantic = V04.validation_errors(_v04_projection(instance))
    errors.extend(f"v0.4 scientific closure: {item}" for item in v04_schema)
    errors.extend(f"v0.4 scientific closure: {item}" for item in v04_semantic)

    readiness = instance["readiness"]
    frozen = instance["scope_status"] == "scope_frozen"
    if readiness["scope_frozen"] is not frozen:
        errors.append("readiness.scope_frozen must match scope_status")
    if readiness["task_ready"] is not readiness["candidate_may_start"]:
        errors.append("task_ready and candidate_may_start must change together")
    if readiness["task_ready"] and not frozen:
        errors.append("task_ready requires scope_frozen")
    if readiness["official_final_may_open"] is not False:
        errors.append("official_final_may_open must remain false")

    entry_ids: list[str] = []
    for entry in instance["required_entries"]:
        entry_id = entry["entry_id"]
        entry_ids.append(entry_id)
        required_products = entry["required_products"]
        if any(item in {"hvp", "hessian"} for item in required_products):
            errors.append(f"{entry_id} second-order product is outside v1.0")
        policies = entry["output_validation_contract"]["products"]
        if [item["product"] for item in policies] != required_products:
            errors.append(
                f"{entry_id} output validation policies must match product order"
            )
        if any(item["finite"] is not True for item in policies):
            errors.append(f"{entry_id} every output policy must require finiteness")
        for policy in policies:
            try:
                resolve_output_dtype(policy["numeric_type"], policy["dtype"])
            except (TypeError, ValueError) as error:
                errors.append(
                    f"{entry_id} {policy['product']} output policy: {error}"
                )

    matrix = instance.get("applicability_matrix")
    if matrix is not None:
        stratum_ids = [item["stratum_id"] for item in matrix["strata"]]
        if len(set(stratum_ids)) != len(stratum_ids):
            errors.append("duplicate applicability stratum_id")
        expected = list(product(entry_ids, stratum_ids))
        actual = [(item["entry_id"], item["stratum_id"]) for item in matrix["cells"]]
        unknown = [pair for pair in actual if pair not in expected]
        if unknown:
            errors.append(f"unknown applicability cell pairs: {unknown}")
        duplicates = sorted({pair for pair in actual if actual.count(pair) > 1})
        if duplicates:
            errors.append(f"duplicate applicability cell pairs: {duplicates}")
        missing = [pair for pair in expected if pair not in actual]
        if missing:
            errors.append(f"missing applicability cell pairs: {missing}")
    return errors


def validation_errors(instance: dict[str, Any]) -> tuple[list[str], list[str]]:
    schema = schema_errors(instance)
    return schema, [] if schema else semantic_errors(instance)


def normalized_scientific_authority(instance: dict[str, Any]) -> dict[str, Any]:
    """Remove lifecycle-only state while retaining every scientific obligation."""

    normalized = copy.deepcopy(instance)
    normalized.pop("readiness", None)
    normalized.pop("scope_status", None)
    return normalized


def normalized_scientific_authority_sha256(instance: dict[str, Any]) -> str:
    return document_sha256(normalized_scientific_authority(instance))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", nargs="?", type=Path, default=EXAMPLE_PATH)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    instance = load_json(args.scope)
    schema, semantic = validation_errors(instance)
    if schema or semantic:
        for error in (*schema, *semantic):
            print(error, file=sys.stderr)
        return 1
    print("route-open v1.0 scope controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
