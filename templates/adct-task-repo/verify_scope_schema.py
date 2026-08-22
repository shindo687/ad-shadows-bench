#!/usr/bin/env python3
"""Validate the canonical public ADCT package-scope v0.3 draft."""

from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from typing import Any, Callable

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "package-scope-v0.schema.json"
EXAMPLE_PATH = ROOT / "PACKAGE_SCOPE.example.json"
EXPECTED_SCHEMA_ID = "urn:matrixharness:adct:package-scope:v0.3"
EXPECTED_JSONSCHEMA_VERSION = "4.25.1"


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
    return loads_json(path.read_text(), str(path))


SCHEMA = load_json(SCHEMA_PATH)
EXAMPLE = load_json(EXAMPLE_PATH)


def schema_errors(instance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for error in sorted(
        Draft202012Validator(SCHEMA).iter_errors(instance),
        key=lambda item: list(item.absolute_path),
    ):
        location = "$"
        if error.absolute_path:
            location += "." + ".".join(str(item) for item in error.absolute_path)
        errors.append(f"{location}: {error.message}")
    return errors


def duplicate_values(values: list[str]) -> set[str]:
    return {
        value
        for value, count in Counter(values).items()
        if count > 1
    }


def semantic_errors(instance: dict[str, Any]) -> list[str]:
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
        duplicates = duplicate_values(values)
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
            duplicates = duplicate_values(values)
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
            dispositions = {
                group["disposition"] for group in mapped_groups
            }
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
            item["product"]
            for item in entry["additional_required_derivatives"]
        ]
        duplicates = duplicate_values(additional_products)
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
                input_names = {
                    item["name"] for item in related["inputs"]
                }
                wrt_names = {
                    item["name"] for item in related["wrt"]
                }
                non_wrt_inputs = input_names - wrt_names
                unresolved_constants = (
                    set(binding["shared_prepared_constants"])
                    - non_wrt_inputs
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


def validation_errors(instance: dict[str, Any]) -> tuple[list[str], list[str]]:
    schema = schema_errors(instance)
    semantic = [] if schema else semantic_errors(instance)
    return schema, semantic


Mutation = Callable[[dict[str, Any]], None]


def assert_negative(
    name: str, mutation: Mutation, expected_layer: str
) -> str | None:
    candidate = copy.deepcopy(EXAMPLE)
    mutation(candidate)
    schema, semantic = validation_errors(candidate)
    if expected_layer == "schema" and not schema:
        return f"{name}: expected schema rejection"
    if expected_layer == "semantic" and (schema or not semantic):
        return (
            f"{name}: expected semantic-only rejection; "
            f"schema={schema}, semantic={semantic}"
        )
    return None


def add_secondary_entry(
    candidate: dict[str, Any],
    *,
    add_to_workflow: bool,
    participate: bool,
) -> dict[str, Any]:
    entry = copy.deepcopy(candidate["required_entries"][0])
    entry["entry_id"] = "example_secondary"
    entry["protocol_id"] = "secondary-objective-gradient-v1"
    entry["host_interface_refs"] = ["example_science.secondary"]
    entry["scientific_api"]["qualified_name"] = "adshadow_example.secondary"
    candidate["required_entries"].append(entry)
    candidate["scope_boundary"]["included_public_symbol_ledger"].append(
        "example_science.secondary"
    )
    candidate["interface_dispositions"].append(
        {
            "group_id": "GROUP-003",
            "host_interface_refs": ["example_science.secondary"],
            "disposition": "required_entry",
            "entry_ids": ["example_secondary"],
            "rationale": "A second deterministic public objective is required.",
        }
    )
    summary = candidate["coverage_summary"]
    summary["interface_group_total"] += 1
    summary["disposition_counts"]["required_entry"] += 1
    summary["required_entry_total"] += 1
    if add_to_workflow:
        workflow = candidate["required_workflows"][0]
        workflow["entry_ids"].append("example_secondary")
        if participate:
            workflow["input_output_bindings"].append(
                {
                    "binding_kind": "terminal_consumer",
                    "producer_entry_id": "example_secondary",
                    "producer_output_name": "value",
                    "consumer_ref": "workflow.consumer",
                    "consumer_input_name": "secondary_value",
                    "shared_prepared_constants": ["observations"],
                }
            )
            workflow["differentiation_targets"].append(
                {
                    "entry_id": "example_secondary",
                    "target_refs": ["parameters"],
                }
            )
    return entry


def make_one_host_multiple_entries(candidate: dict[str, Any]) -> None:
    source = candidate["required_entries"][0]
    second = copy.deepcopy(source)
    second["entry_id"] = "example_objective_aux"
    second["protocol_id"] = "scalar-objective-jacobian-v1"
    second["scientific_api"]["qualified_name"] = "adshadow_example.objective_aux"
    source["mapping_kind"] = "one_host_interface_to_multiple_entries"
    second["mapping_kind"] = "one_host_interface_to_multiple_entries"
    candidate["required_entries"].append(second)
    candidate["interface_dispositions"][0]["entry_ids"].append(
        "example_objective_aux"
    )
    candidate["coverage_summary"]["required_entry_total"] += 1
    workflow = candidate["required_workflows"][0]
    workflow["entry_ids"].append("example_objective_aux")
    workflow["input_output_bindings"].append(
        {
            "binding_kind": "terminal_consumer",
            "producer_entry_id": "example_objective_aux",
            "producer_output_name": "value",
            "consumer_ref": "workflow.consumer",
            "consumer_input_name": "auxiliary_value",
            "shared_prepared_constants": ["observations"],
        }
    )
    workflow["differentiation_targets"].append(
        {
            "entry_id": "example_objective_aux",
            "target_refs": ["parameters"],
        }
    )


def add_host_mapping_group(
    candidate: dict[str, Any],
    disposition: str,
    mapping_kind: str,
) -> None:
    host_ref = "example_science.objective_alias"
    candidate["scope_boundary"]["included_public_symbol_ledger"].append(host_ref)
    candidate["interface_dispositions"].append(
        {
            "group_id": "GROUP-003",
            "host_interface_refs": [host_ref],
            "disposition": disposition,
            "entry_ids": ["example_objective"],
            "rationale": "The additional public symbol maps to the same entry.",
        }
    )
    entry = candidate["required_entries"][0]
    entry["host_interface_refs"].append(host_ref)
    entry["mapping_kind"] = mapping_kind
    summary = candidate["coverage_summary"]
    summary["interface_group_total"] += 1
    summary["disposition_counts"][disposition] += 1


def make_valid_downstream_binding(candidate: dict[str, Any]) -> None:
    second = add_secondary_entry(
        candidate, add_to_workflow=True, participate=False
    )
    second["inputs"].append(
        {
            "name": "upstream_value",
            "semantics": "The upstream objective value consumed by this entry.",
        }
    )
    workflow = candidate["required_workflows"][0]
    workflow["input_output_bindings"].append(
        {
            "binding_kind": "entry",
            "producer_entry_id": "example_objective",
            "producer_output_name": "value",
            "consumer_entry_id": "example_secondary",
            "consumer_input_name": "upstream_value",
            "shared_prepared_constants": ["observations"],
        }
    )
    workflow["input_output_bindings"].append(
        {
            "binding_kind": "terminal_consumer",
            "producer_entry_id": "example_secondary",
            "producer_output_name": "value",
            "consumer_ref": "workflow.consumer",
            "consumer_input_name": "secondary_value",
            "shared_prepared_constants": ["observations"],
        }
    )


def set_not_applicable_with_scaling(candidate: dict[str, Any]) -> None:
    candidate["required_entries"][0]["l3"]["applicability"] = "not_applicable"


def set_not_applicable_without_rationale(candidate: dict[str, Any]) -> None:
    l3 = candidate["required_entries"][0]["l3"]
    l3["applicability"] = "not_applicable"
    l3.pop("scaling_axis")
    l3.pop("examiner_obligation")
    l3.pop("rationale")


def set_feasibility_without_axis(candidate: dict[str, Any]) -> None:
    l3 = candidate["required_entries"][0]["l3"]
    l3["applicability"] = "feasibility_only"
    l3["examiner_obligation"] = "feasibility_characterization"
    l3.pop("scaling_axis")


def add_second_scaling_axis(candidate: dict[str, Any]) -> None:
    candidate["required_entries"][0]["l3"]["scaling_axes"] = [
        "parameter_count",
        "observation_count",
    ]


def make_duplicate_grouped_symbol(candidate: dict[str, Any]) -> None:
    candidate["interface_dispositions"][1]["host_interface_refs"].append(
        "example_science.objective"
    )


def make_unparticipating_member(candidate: dict[str, Any]) -> None:
    add_secondary_entry(candidate, add_to_workflow=True, participate=False)


def make_target_only_disconnected(candidate: dict[str, Any]) -> None:
    add_secondary_entry(candidate, add_to_workflow=True, participate=False)
    candidate["required_workflows"][0]["differentiation_targets"].append(
        {
            "entry_id": "example_secondary",
            "target_refs": ["parameters"],
        }
    )


def make_duplicate_protocol(candidate: dict[str, Any]) -> None:
    entry = add_secondary_entry(
        candidate, add_to_workflow=True, participate=True
    )
    entry["protocol_id"] = candidate["required_entries"][0]["protocol_id"]


def make_entry_binding_bad_input(candidate: dict[str, Any]) -> None:
    binding = candidate["required_workflows"][0]["input_output_bindings"][0]
    binding["binding_kind"] = "entry"
    binding.pop("consumer_ref")
    binding["consumer_entry_id"] = "example_objective"
    binding["consumer_input_name"] = "unknown_input"


def make_gradient_plus_additional_jacobian(
    candidate: dict[str, Any]
) -> None:
    candidate["required_entries"][0]["additional_required_derivatives"] = [
        {
            "product": "jacobian",
            "workflow_id": "fit-example-model",
            "rationale": (
                "A deliberately invalid second base-adapter derivative."
            ),
        }
    ]


def add_second_wrt(candidate: dict[str, Any], *, add_layout_block: bool) -> None:
    entry = candidate["required_entries"][0]
    entry["inputs"].append(
        {
            "name": "calibration",
            "semantics": "A second differentiable calibration vector.",
        }
    )
    entry["wrt"].append(
        {
            "name": "calibration",
            "semantics": "Differentiate with respect to calibration.",
        }
    )
    entry["native_differentiable_target_refs"].append("calibration")
    candidate["required_workflows"][0]["differentiation_targets"][0][
        "target_refs"
    ].append("calibration")
    if add_layout_block:
        entry["adapter_x_layout"]["blocks"].append(
            {
                "order": 1,
                "target_ref": "calibration",
                "shape_or_symbolic_length": (
                    "The documented framework-native calibration shape."
                ),
                "packing": "Flatten in documented row-major order.",
                "offset_semantics": (
                    "Begin after the parameters block and occupy the symbolic "
                    "flattened calibration length."
                ),
            }
        )


SCHEMA_NEGATIVES: list[tuple[str, Mutation]] = [
    ("additional top-level field", lambda c: c.__setitem__("registry", {})),
    (
        "duplicate included-ledger symbol",
        lambda c: c["scope_boundary"]["included_public_symbol_ledger"].append(
            "example_science.objective"
        ),
    ),
    ("missing source commit", lambda c: c["upstream"].pop("source_commit")),
    ("missing runtime version", lambda c: c["upstream"].pop("runtime_version")),
    (
        "mutable source ref",
        lambda c: c["upstream"].__setitem__("source_commit", "main"),
    ),
    (
        "obsolete disposition",
        lambda c: c["interface_dispositions"][0].__setitem__(
            "disposition", "covered_by_required_entry"
        ),
    ),
    (
        "non-differentiable group carries entry",
        lambda c: c["interface_dispositions"][0].__setitem__(
            "disposition", "non_differentiable"
        ),
    ),
    (
        "missing scientific signature",
        lambda c: c["required_entries"][0]["scientific_api"].pop("signature"),
    ),
    (
        "expanded mapping kind",
        lambda c: c["required_entries"][0].__setitem__(
            "mapping_kind", "many_to_many"
        ),
    ),
    (
        "missing structured inputs",
        lambda c: c["required_entries"][0].pop("inputs"),
    ),
    (
        "missing structured outputs",
        lambda c: c["required_entries"][0].pop("outputs"),
    ),
    (
        "invalid base derivative",
        lambda c: c["required_entries"][0].__setitem__(
            "base_adapter_derivative", "hessian"
        ),
    ),
    (
        "additional derivative missing rationale",
        lambda c: c["required_entries"][0].__setitem__(
            "additional_required_derivatives",
            [{"product": "hvp", "workflow_id": "fit-example-model"}],
        ),
    ),
    (
        "gradient base plus additional jacobian",
        make_gradient_plus_additional_jacobian,
    ),
    (
        "adapter layout missing packing",
        lambda c: c["required_entries"][0]["adapter_x_layout"]["blocks"][0].pop(
            "packing"
        ),
    ),
    (
        "entry binding missing consumer entry",
        lambda c: c["required_workflows"][0]["input_output_bindings"][0].update(
            {"binding_kind": "entry"}
        ),
    ),
    (
        "terminal binding wrong consumer ref",
        lambda c: c["required_workflows"][0]["input_output_bindings"][0].__setitem__(
            "consumer_ref", "named-consumer"
        ),
    ),
    (
        "invalid L3 applicability",
        lambda c: c["required_entries"][0]["l3"].__setitem__(
            "applicability", "recommended"
        ),
    ),
    (
        "required L3 missing scaling axis",
        lambda c: c["required_entries"][0]["l3"].pop("scaling_axis"),
    ),
    ("feasibility L3 missing scaling axis", set_feasibility_without_axis),
    ("multiple L3 scaling axes", add_second_scaling_axis),
    ("not-applicable L3 mixed with scaling", set_not_applicable_with_scaling),
    ("not-applicable L3 missing rationale", set_not_applicable_without_rationale),
    ("missing non-claims", lambda c: c.pop("non_claims")),
    (
        "duplicate non-claim",
        lambda c: c["non_claims"].__setitem__(4, c["non_claims"][0]),
    ),
    (
        "unsupported non-claim",
        lambda c: c["non_claims"].__setitem__(
            4, "scope_freeze_proves_package_quality"
        ),
    ),
]


SEMANTIC_NEGATIVES: list[tuple[str, Mutation]] = [
    (
        "ledger symbol absent from groups",
        lambda c: c["scope_boundary"]["included_public_symbol_ledger"].append(
            "example_science.unmapped"
        ),
    ),
    ("symbol assigned to two groups", make_duplicate_grouped_symbol),
    (
        "included and excluded overlap",
        lambda c: c["explicit_exclusions"][0].__setitem__(
            "surface_ref", "example_science.objective"
        ),
    ),
    (
        "bad disposition entry ref",
        lambda c: c["interface_dispositions"][0].__setitem__(
            "entry_ids", ["missing_entry"]
        ),
    ),
    ("duplicate protocol id", make_duplicate_protocol),
    (
        "mapping cardinality mismatch",
        lambda c: c["required_entries"][0].__setitem__(
            "mapping_kind", "multiple_host_interfaces_to_one_entry"
        ),
    ),
    (
        "unknown producer output",
        lambda c: c["required_workflows"][0]["input_output_bindings"][0].__setitem__(
            "producer_output_name", "unknown_output"
        ),
    ),
    ("unknown downstream input", make_entry_binding_bad_input),
    ("workflow member has no role", make_unparticipating_member),
    ("target-only workflow member is disconnected", make_target_only_disconnected),
    (
        "shared constant resolves only to wrt input",
        lambda c: c["required_workflows"][0]["input_output_bindings"][0].__setitem__(
            "shared_prepared_constants", ["parameters"]
        ),
    ),
    (
        "native target closure mismatch",
        lambda c: c["required_entries"][0].__setitem__(
            "native_differentiable_target_refs", ["observations"]
        ),
    ),
    (
        "adapter layout target mismatch",
        lambda c: c["required_entries"][0]["adapter_x_layout"]["blocks"][0].__setitem__(
            "target_ref", "observations"
        ),
    ),
    (
        "adapter layout order mismatch",
        lambda c: c["required_entries"][0]["adapter_x_layout"]["blocks"][0].__setitem__(
            "order", 1
        ),
    ),
    (
        "multi-wrt missing layout block",
        lambda c: add_second_wrt(c, add_layout_block=False),
    ),
    (
        "additional derivative bad workflow ref",
        lambda c: c["required_entries"][0].__setitem__(
            "additional_required_derivatives",
            [
                {
                    "product": "hvp",
                    "workflow_id": "missing-workflow",
                    "rationale": "A deliberately invalid workflow reference.",
                }
            ],
        ),
    ),
    (
        "inexact interface-group total",
        lambda c: c["coverage_summary"].__setitem__("interface_group_total", 3),
    ),
    (
        "inexact disposition count",
        lambda c: c["coverage_summary"]["disposition_counts"].__setitem__(
            "required_entry", 2
        ),
    ),
    (
        "inexact required-entry total",
        lambda c: c["coverage_summary"].__setitem__("required_entry_total", 2),
    ),
    (
        "missing explicit-gap coverage",
        lambda c: c.__setitem__("explicit_gaps", []),
    ),
]


def positive_examples() -> list[tuple[str, dict[str, Any]]]:
    positives: list[tuple[str, dict[str, Any]]] = [
        ("one-to-one required L3", copy.deepcopy(EXAMPLE))
    ]

    feasibility = copy.deepcopy(EXAMPLE)
    feasibility_l3 = feasibility["required_entries"][0]["l3"]
    feasibility_l3["applicability"] = "feasibility_only"
    feasibility_l3["examiner_obligation"] = "feasibility_characterization"
    positives.append(("feasibility-only L3", feasibility))

    not_applicable = copy.deepcopy(EXAMPLE)
    not_applicable_l3 = not_applicable["required_entries"][0]["l3"]
    not_applicable_l3["applicability"] = "not_applicable"
    not_applicable_l3.pop("scaling_axis")
    not_applicable_l3.pop("examiner_obligation")
    not_applicable_l3["rationale"] = (
        "No scientifically meaningful scaling family exists for this entry."
    )
    positives.append(("not-applicable L3", not_applicable))

    one_host_many = copy.deepcopy(EXAMPLE)
    make_one_host_multiple_entries(one_host_many)
    positives.append(("one host to multiple entries", one_host_many))

    many_hosts_one = copy.deepcopy(EXAMPLE)
    add_host_mapping_group(
        many_hosts_one,
        "covered_by_entry",
        "multiple_host_interfaces_to_one_entry",
    )
    positives.append(("multiple hosts to one entry", many_hosts_one))

    variants = copy.deepcopy(EXAMPLE)
    add_host_mapping_group(
        variants,
        "redundant_variant",
        "implementation_variants_to_one_entry",
    )
    positives.append(("implementation variants to one entry", variants))

    downstream = copy.deepcopy(EXAMPLE)
    make_valid_downstream_binding(downstream)
    positives.append(("downstream entry binding", downstream))

    multi_wrt = copy.deepcopy(EXAMPLE)
    add_second_wrt(multi_wrt, add_layout_block=True)
    positives.append(("structured multi-wrt layout", multi_wrt))
    return positives


def duplicate_loader_failures() -> list[str]:
    failures: list[str] = []
    controls = {
        "schema duplicate key": '{"$schema":"x","$schema":"y"}',
        "example duplicate key": '{"schema_version":"x","schema_version":"y"}',
        "instance nested duplicate key": '{"upstream":{"version":"1","version":"2"}}',
    }
    for name, payload in controls.items():
        try:
            loads_json(payload, name)
        except ValueError:
            continue
        failures.append(f"{name}: duplicate key was accepted")
    return failures


def nonfinite_loader_failures() -> list[str]:
    failures: list[str] = []
    for token in ("NaN", "Infinity", "-Infinity"):
        try:
            loads_json('{"value":' + token + "}", "nonfinite control")
        except ValueError:
            continue
        failures.append(f"{token}: non-finite JSON constant was accepted")
    return failures


def run_self_tests() -> list[str]:
    failures: list[str] = []
    if version("jsonschema") != EXPECTED_JSONSCHEMA_VERSION:
        failures.append(
            "jsonschema version mismatch: "
            f"expected {EXPECTED_JSONSCHEMA_VERSION}, "
            f"got {version('jsonschema')}"
        )
    Draft202012Validator.check_schema(SCHEMA)
    if SCHEMA.get("$id") != EXPECTED_SCHEMA_ID:
        failures.append(
            f"schema $id mismatch: expected {EXPECTED_SCHEMA_ID}"
        )

    positives = positive_examples()
    for name, positive in positives:
        positive_schema, positive_semantic = validation_errors(positive)
        if positive_schema or positive_semantic:
            failures.append(
                f"{name} positive failed: "
                f"schema={positive_schema}, semantic={positive_semantic}"
            )
    for name, mutation in SCHEMA_NEGATIVES:
        failure = assert_negative(name, mutation, "schema")
        if failure:
            failures.append(failure)
    for name, mutation in SEMANTIC_NEGATIVES:
        failure = assert_negative(name, mutation, "semantic")
        if failure:
            failures.append(failure)
    failures.extend(duplicate_loader_failures())
    failures.extend(nonfinite_loader_failures())
    return failures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run canonical schema self-tests and optionally validate an "
            "arbitrary PACKAGE_SCOPE.json instance."
        )
    )
    parser.add_argument(
        "--scope",
        type=Path,
        help="path to a PACKAGE_SCOPE.json instance",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    failures = run_self_tests()
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    positives = positive_examples()
    print(
        "scope schema controls: PASS "
        f"({len(positives)} positives, {len(SCHEMA_NEGATIVES)} schema negatives, "
        f"{len(SEMANTIC_NEGATIVES)} semantic negatives, "
        "3 duplicate-key negatives)"
    )

    if args.scope is not None:
        try:
            instance = load_json(args.scope)
        except (OSError, ValueError) as error:
            print(f"FAIL: {error}")
            return 1
        schema, semantic = validation_errors(instance)
        if schema or semantic:
            for error in schema:
                print(f"FAIL schema: {error}")
            for error in semantic:
                print(f"FAIL semantic: {error}")
            return 1
        print(f"scope instance: PASS ({args.scope})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
