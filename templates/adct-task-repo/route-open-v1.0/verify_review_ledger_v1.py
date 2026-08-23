#!/usr/bin/env python3
"""Validate the review-ledger boundary separately from the workflow graph."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import load_json, loads_json, schema_error_messages  # noqa: E402


def _load_scope():
    path = ROOT / "verify_scope_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_scope_v10_for_ledger", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_scope()
SCHEMA = load_json(ROOT / "review-ledger-v1.0.schema.json")


def _example() -> dict[str, Any]:
    scope = SCOPE.EXAMPLE
    return {
        "schema_version": "adct-review-ledger-v1.0",
        "task_id": scope["task_id"],
        "external_discrete_operations": [
            {
                "operation_ref": "synthetic-no-external-operation",
                "disposition": "not_applicable",
                "rationale": "The synthetic public workflow has no external discrete operation.",
            }
        ],
        "standalone_entry_rationales": [
            {
                "entry_id": entry["entry_id"],
                "disposition": "covered_by_workflow",
                "rationale": "The entry is directly consumed by the frozen workflow family.",
            }
            for entry in scope["required_entries"]
        ],
        "product_coverage": [
            {
                "entry_id": entry["entry_id"],
                "product": product,
                "l1_ref": f"public-sanity#{entry['entry_id']}-{product}",
                "l2_ref": f"independent-review#{entry['entry_id']}-{product}",
            }
            for entry in scope["required_entries"]
            for product in entry["required_products"]
        ],
        "private_l2_instantiability": [
            {
                "workflow_id": workflow["workflow_id"],
                "public_purpose_preserved": True,
                "bindings_preserved": True,
                "review_ref": f"independent-review#workflow-{workflow['workflow_id']}",
            }
            for workflow in scope["required_workflows"]
        ],
        "applicability_rationales": [
            {
                "ref": cell["review_ledger_ref"],
                "entry_id": cell["entry_id"],
                "stratum_id": cell["stratum_id"],
                "rationale": "Independent review accepted this public not-applicable disposition.",
            }
            for cell in scope.get("applicability_matrix", {}).get("cells", [])
            if cell["status"] == "not_applicable"
        ],
        "independent_review_required": True,
    }


EXAMPLE = _example()


def validation_errors(
    scope: dict[str, Any], ledger: dict[str, Any]
) -> tuple[list[str], list[str]]:
    schema = schema_error_messages(Draft202012Validator(SCHEMA), ledger)
    if schema:
        return schema, []
    semantic: list[str] = []
    if ledger["task_id"] != scope["task_id"]:
        semantic.append("review ledger task_id differs from scope")

    entry_ids = [entry["entry_id"] for entry in scope["required_entries"]]
    standalone = [item["entry_id"] for item in ledger["standalone_entry_rationales"]]
    if standalone != entry_ids:
        semantic.append("standalone-entry rationales must close exact entry order")

    expected_products = [
        (entry["entry_id"], product)
        for entry in scope["required_entries"]
        for product in entry["required_products"]
    ]
    actual_products = [
        (item["entry_id"], item["product"])
        for item in ledger["product_coverage"]
    ]
    if actual_products != expected_products:
        semantic.append("direct L1/L2 coverage must close every ordered product")

    workflow_ids = [item["workflow_id"] for item in scope["required_workflows"]]
    actual_workflows = [
        item["workflow_id"] for item in ledger["private_l2_instantiability"]
    ]
    if actual_workflows != workflow_ids:
        semantic.append("private L2 instantiability must close every workflow family")

    expected_na = [
        (cell["review_ledger_ref"], cell["entry_id"], cell["stratum_id"])
        for cell in scope.get("applicability_matrix", {}).get("cells", [])
        if cell["status"] == "not_applicable"
    ]
    actual_na = [
        (item["ref"], item["entry_id"], item["stratum_id"])
        for item in ledger["applicability_rationales"]
    ]
    if actual_na != expected_na:
        semantic.append("not-applicable cells must bind exact public rationales")
    return [], semantic


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope", type=Path, default=ROOT / "PACKAGE_SCOPE.v1.0.example.json"
    )
    parser.add_argument(
        "--ledger", type=Path, default=ROOT / "REVIEW_LEDGER.example.json"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    schema, semantic = validation_errors(load_json(args.scope), load_json(args.ledger))
    if schema or semantic:
        for error in (*schema, *semantic):
            print(error, file=sys.stderr)
        return 1
    print("route-open v1.0 review-ledger controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
