#!/usr/bin/env python3
"""Validate the route-open ADCT package-scope v1.0 outer profile."""

from __future__ import annotations

import argparse
import copy
from collections import Counter
from itertools import product
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import (  # noqa: E402
    document_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)
from numeric_policy import resolve_output_dtype  # noqa: E402


SCHEMA_PATH = ROOT / "package-scope-v1.0.schema.json"
EXAMPLE_PATH = ROOT / "PACKAGE_SCOPE.v1.0.example.json"
SCHEMA = load_json(SCHEMA_PATH)
EXAMPLE = load_json(EXAMPLE_PATH)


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


def _legacy_semantic_view(instance: dict[str, Any]) -> dict[str, Any]:
    """Project the unchanged scientific-closure fields onto their base view."""

    projected = copy.deepcopy(instance)
    projected["schema_version"] = "adct-package-scope-v0.3"
    for entry in projected["required_entries"]:
        entry.pop("entry_spec_version")
        entry.pop("required_products")
        entry.pop("route_policy_ref")
        entry["execution_route"] = (
            "Route choice is delegated to ROUTE_POLICY.json."
        )
        entry["native_differentiable_target_refs"] = [
            item["name"] for item in entry["wrt"]
        ]
        entry["scientific_api"]["framework_native"] = True
    return projected


def _duplicate_values(values: list[str]) -> set[str]:
    return {value for value, count in Counter(values).items() if count > 1}


def _scientific_closure_errors(instance: dict[str, Any]) -> list[str]:
    """Check exact ledgers, reference closure, cardinality, and derived counts."""

    errors: list[str] = []
    groups = instance["interface_dispositions"]
    entries = instance["required_entries"]
    workflows = instance["required_workflows"]
    gaps = instance["explicit_gaps"]
    exclusions = instance["explicit_exclusions"]

    group_ids = [group["group_id"] for group in groups]
    entry_ids = [entry["entry_id"] for entry in entries]
    workflow_ids = [workflow["workflow_id"] for workflow in workflows]
    gap_ids = [gap["gap_id"] for gap in gaps]
    protocol_ids = [entry["protocol_id"] for entry in entries]
    api_names = [entry["scientific_api"]["qualified_name"] for entry in entries]
    exclusion_refs = [item["surface_ref"] for item in exclusions]

    for label, values in (
        ("group_id", group_ids),
        ("entry_id", entry_ids),
        ("workflow_id", workflow_ids),
        ("gap_id", gap_ids),
        ("protocol_id", protocol_ids),
        ("scientific_api.qualified_name", api_names),
        ("exclusion.surface_ref", exclusion_refs),
    ):
        duplicates = _duplicate_values(values)
        if duplicates:
            errors.append(f"duplicate {label}: {sorted(duplicates)}")

    group_id_set = set(group_ids)
    entry_id_set = set(entry_ids)
    entry_by_id = {entry["entry_id"]: entry for entry in entries}
    workflow_by_id = {
        workflow["workflow_id"]: workflow for workflow in workflows
    }

    ledger = instance["scope_boundary"]["included_public_symbol_ledger"]
    ledger_set = set(ledger)
    grouped_host_refs = [
        host_ref
        for group in groups
        for host_ref in group["host_interface_refs"]
    ]
    grouped_host_counts = Counter(grouped_host_refs)
    multiply_grouped = {
        host_ref
        for host_ref, count in grouped_host_counts.items()
        if count != 1
    }
    if multiply_grouped:
        errors.append(
            "public symbols must occur in exactly one semantic group: "
            f"{sorted(multiply_grouped)}"
        )
    grouped_host_set = set(grouped_host_refs)
    if ledger_set != grouped_host_set:
        errors.append(
            "included_public_symbol_ledger is not the exact grouped-host set: "
            f"ledger_only={sorted(ledger_set - grouped_host_set)}, "
            f"groups_only={sorted(grouped_host_set - ledger_set)}"
        )
    overlap = ledger_set & set(exclusion_refs)
    if overlap:
        errors.append(
            "included and explicitly excluded symbols overlap: "
            f"{sorted(overlap)}"
        )

    required_group_entries: set[str] = set()
    for group in groups:
        referenced = set(group["entry_ids"])
        missing = referenced - entry_id_set
        if missing:
            errors.append(
                f"{group['group_id']} references unknown entries: "
                f"{sorted(missing)}"
            )
        if group["disposition"] == "required_entry":
            required_group_entries.update(referenced)

    unowned_entries = entry_id_set - required_group_entries
    if unowned_entries:
        errors.append(
            "required entries not owned by a required_entry group: "
            f"{sorted(unowned_entries)}"
        )

    for entry in entries:
        entry_id = entry["entry_id"]
        input_names = [item["name"] for item in entry["inputs"]]
        output_names = [item["name"] for item in entry["outputs"]]
        wrt_names = [item["name"] for item in entry["wrt"]]
        for label, values in (
            ("input", input_names),
            ("output", output_names),
            ("wrt", wrt_names),
        ):
            duplicates = _duplicate_values(values)
            if duplicates:
                errors.append(
                    f"{entry_id} has duplicate {label} names: "
                    f"{sorted(duplicates)}"
                )

        missing_wrt_inputs = set(wrt_names) - set(input_names)
        if missing_wrt_inputs:
            errors.append(
                f"{entry_id} wrt refs are absent from inputs: "
                f"{sorted(missing_wrt_inputs)}"
            )
        if set(entry["native_differentiable_target_refs"]) != set(wrt_names):
            errors.append(
                f"{entry_id} native differentiable targets must exactly match wrt"
            )

        blocks = entry["adapter_x_layout"]["blocks"]
        block_targets = [block["target_ref"] for block in blocks]
        if block_targets != wrt_names:
            errors.append(
                f"{entry_id} adapter_x_layout target order must exactly match wrt"
            )
        block_orders = [block["order"] for block in blocks]
        if block_orders != list(range(len(blocks))):
            errors.append(
                f"{entry_id} adapter_x_layout orders must be contiguous from zero"
            )

        mapped_groups = [
            group for group in groups if entry_id in group["entry_ids"]
        ]
        mapped_hosts = {
            host_ref
            for group in mapped_groups
            for host_ref in group["host_interface_refs"]
        }
        if set(entry["host_interface_refs"]) != mapped_hosts:
            errors.append(
                f"{entry_id} host_interface_refs are not the exact mapped-ledger set"
            )

        mapping_kind = entry["mapping_kind"]
        mapping_valid = False
        if mapping_kind == "one_to_one":
            mapping_valid = (
                len(mapped_groups) == 1
                and len(mapped_groups[0]["host_interface_refs"]) == 1
                and len(mapped_groups[0]["entry_ids"]) == 1
            )
        elif mapping_kind == "one_host_interface_to_multiple_entries":
            mapping_valid = (
                len(mapped_groups) == 1
                and len(mapped_groups[0]["host_interface_refs"]) == 1
                and len(mapped_groups[0]["entry_ids"]) > 1
            )
        elif mapping_kind == "multiple_host_interfaces_to_one_entry":
            mapping_valid = (
                len(mapped_hosts) > 1
                and all(
                    set(group["entry_ids"]) == {entry_id}
                    and group["disposition"] != "redundant_variant"
                    for group in mapped_groups
                )
            )
        elif mapping_kind == "implementation_variants_to_one_entry":
            dispositions = {group["disposition"] for group in mapped_groups}
            mapping_valid = (
                len(mapped_hosts) > 1
                and dispositions == {"required_entry", "redundant_variant"}
                and all(
                    set(group["entry_ids"]) == {entry_id}
                    for group in mapped_groups
                )
            )
        if not mapping_valid:
            errors.append(
                f"{entry_id} mapping_kind does not match ledger cardinality"
            )

        additional_products = [
            item["product"] for item in entry["additional_required_derivatives"]
        ]
        duplicates = _duplicate_values(additional_products)
        if duplicates:
            errors.append(
                f"{entry_id} has duplicate additional derivative products: "
                f"{sorted(duplicates)}"
            )
        if entry["base_adapter_derivative"] in additional_products:
            errors.append(
                f"{entry_id} repeats its base derivative as an additional product"
            )
        for item in entry["additional_required_derivatives"]:
            workflow_id = item["workflow_id"]
            if workflow_id not in workflow_by_id:
                errors.append(
                    f"{entry_id} additional derivative references unknown workflow: "
                    f"{workflow_id}"
                )
            elif entry_id not in workflow_by_id[workflow_id]["entry_ids"]:
                errors.append(
                    f"{entry_id} additional derivative workflow does not use entry: "
                    f"{workflow_id}"
                )

    for workflow in workflows:
        workflow_id = workflow["workflow_id"]
        workflow_entries = set(workflow["entry_ids"])
        missing = workflow_entries - entry_id_set
        if missing:
            errors.append(
                f"{workflow_id} references unknown entries: {sorted(missing)}"
            )

        dataflow_edges: list[tuple[str, str]] = []
        terminal_producers: set[str] = set()
        for binding in workflow["input_output_bindings"]:
            producer = binding["producer_entry_id"]
            if producer not in workflow_entries:
                errors.append(
                    f"{workflow_id} binding producer is not a workflow member: "
                    f"{producer}"
                )
            if producer in entry_by_id:
                known_outputs = {
                    item["name"] for item in entry_by_id[producer]["outputs"]
                }
                if binding["producer_output_name"] not in known_outputs:
                    errors.append(
                        f"{workflow_id} binding references unknown producer output: "
                        f"{producer}.{binding['producer_output_name']}"
                    )

            if binding["binding_kind"] == "entry":
                consumer_entry = binding["consumer_entry_id"]
                dataflow_edges.append((producer, consumer_entry))
                if consumer_entry not in workflow_entries:
                    errors.append(
                        f"{workflow_id} binding consumer is not a workflow member: "
                        f"{consumer_entry}"
                    )
                if consumer_entry in entry_by_id:
                    known_inputs = {
                        item["name"]
                        for item in entry_by_id[consumer_entry]["inputs"]
                    }
                    if binding["consumer_input_name"] not in known_inputs:
                        errors.append(
                            f"{workflow_id} binding references unknown consumer input: "
                            f"{consumer_entry}.{binding['consumer_input_name']}"
                        )
                related_entries = [producer, consumer_entry]
            else:
                terminal_producers.add(producer)
                related_entries = [producer]

            for related_entry in related_entries:
                if related_entry not in entry_by_id:
                    continue
                related = entry_by_id[related_entry]
                input_names = {item["name"] for item in related["inputs"]}
                wrt_names = {item["name"] for item in related["wrt"]}
                non_wrt_inputs = input_names - wrt_names
                unresolved_constants = (
                    set(binding["shared_prepared_constants"]) - non_wrt_inputs
                )
                if unresolved_constants:
                    errors.append(
                        f"{workflow_id} shared constants are not declared non-wrt "
                        f"inputs of {related_entry}: "
                        f"{sorted(unresolved_constants)}"
                    )

        for target in workflow["differentiation_targets"]:
            target_entry = target["entry_id"]
            if target_entry not in workflow_entries:
                errors.append(
                    f"{workflow_id} differentiation target is not a workflow member: "
                    f"{target_entry}"
                )
                continue
            if target_entry not in entry_by_id:
                continue
            known_targets = {
                item["name"] for item in entry_by_id[target_entry]["wrt"]
            }
            missing_targets = set(target["target_refs"]) - known_targets
            if missing_targets:
                errors.append(
                    f"{workflow_id} has unknown differentiation targets for "
                    f"{target_entry}: {sorted(missing_targets)}"
                )

        if not terminal_producers:
            errors.append(f"{workflow_id} has no terminal consumer binding")

        reaches_terminal = set(terminal_producers)
        changed = True
        while changed:
            changed = False
            for producer, consumer_entry in dataflow_edges:
                if (
                    consumer_entry in reaches_terminal
                    and producer not in reaches_terminal
                ):
                    reaches_terminal.add(producer)
                    changed = True
        disconnected = workflow_entries - reaches_terminal
        if disconnected:
            errors.append(
                f"{workflow_id} has entries with no output path to a terminal "
                f"consumer: {sorted(disconnected)}"
            )

    deferred_group_ids = {
        group["group_id"]
        for group in groups
        if group["disposition"] in {"deferred_with_reason", "research_gap"}
    }
    gap_covered_group_ids: set[str] = set()
    for gap in gaps:
        referenced_groups = set(gap["interface_group_ids"])
        missing = referenced_groups - group_id_set
        if missing:
            errors.append(
                f"{gap['gap_id']} references unknown groups: {sorted(missing)}"
            )
        for group in groups:
            if (
                group["group_id"] in referenced_groups
                and group["disposition"] != gap["disposition"]
            ):
                errors.append(
                    f"{gap['gap_id']} disposition does not match "
                    f"{group['group_id']}"
                )
        gap_covered_group_ids.update(referenced_groups)
    if gap_covered_group_ids != deferred_group_ids:
        errors.append(
            "explicit gap coverage does not exactly match deferred/research groups: "
            f"expected {sorted(deferred_group_ids)}, "
            f"got {sorted(gap_covered_group_ids)}"
        )

    summary = instance["coverage_summary"]
    if summary["interface_group_total"] != len(groups):
        errors.append("coverage_summary.interface_group_total is not exact")
    actual_counts = Counter(group["disposition"] for group in groups)
    expected_counts = {
        key: actual_counts.get(key, 0)
        for key in summary["disposition_counts"]
    }
    if summary["disposition_counts"] != expected_counts:
        errors.append("coverage_summary.disposition_counts are not exact")
    if summary["required_entry_total"] != len(entries):
        errors.append("coverage_summary.required_entry_total is not exact")
    return errors


def _v04_semantic_errors(instance: dict[str, Any]) -> list[str]:
    projected = _v04_projection(instance)
    errors = _scientific_closure_errors(_legacy_semantic_view(projected))
    entries = projected["required_entries"]
    entry_ids = [entry["entry_id"] for entry in entries]
    duplicate_entries = sorted(
        value for value, count in Counter(entry_ids).items() if count > 1
    )
    if duplicate_entries:
        errors.append(f"duplicate entry_id: {duplicate_entries}")

    for entry in entries:
        entry_id = entry["entry_id"]
        wrt_names = [item["name"] for item in entry["wrt"]]
        targets = entry["native_differentiable_target_refs"]
        framework_native = entry["scientific_api"]["framework_native"]
        if framework_native and targets != wrt_names:
            errors.append(
                f"{entry_id} framework-native targets must exactly match wrt order"
            )
        if not framework_native and targets:
            errors.append(
                f"{entry_id} route-neutral entry must have no native targets"
            )

        additional_products = [
            record["product"] for record in entry["additional_required_derivatives"]
        ]
        expected_products = [
            "value",
            entry["base_adapter_derivative"],
            *additional_products,
        ]
        if entry["required_products"] != expected_products:
            errors.append(
                f"{entry_id} required_products must equal value, base derivative, "
                "and additional products in frozen order"
            )
    return errors


def schema_errors(instance: dict[str, Any]) -> list[str]:
    return schema_error_messages(Draft202012Validator(SCHEMA), instance)


def semantic_errors(instance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    errors.extend(
        f"v0.4 scientific closure: {item}"
        for item in _v04_semantic_errors(instance)
    )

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
