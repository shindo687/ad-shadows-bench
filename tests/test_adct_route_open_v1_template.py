"""Route-open v1.0 contract controls derived from accepted convergence."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from jsonschema import Draft202012Validator
import numpy as np


REPOSITORY = Path(__file__).parents[1]
TEMPLATE_ROOT = REPOSITORY / "templates/adct-task-repo"
V1 = TEMPLATE_ROOT / "route-open-v1.0"
V0 = TEMPLATE_ROOT / "route-open-v0.4"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover - repository defect
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10", V1 / "verify_scope_v1.py")
ROUTE = _load_module("_adct_route_v10", V1 / "verify_route_contract_v1.py")
ISSUANCE = _load_module("_adct_issuance_v10", V1 / "verify_issuance_v1.py")
LEDGER = _load_module("_adct_review_ledger_v10", V1 / "verify_review_ledger_v1.py")
HANDOFF = _load_module("_adct_handoff_v10", V1 / "examiner_handoff.py")
SNAPSHOT = _load_module("_adct_snapshot_v10", V1 / "snapshot_contract.py")
DISPATCH = _load_module("_adct_dispatch_v10", V1 / "version_dispatch.py")


def _scope() -> dict:
    return copy.deepcopy(SCOPE.EXAMPLE)


def _policy() -> dict:
    return copy.deepcopy(ROUTE.POLICY_EXAMPLE)


def _declaration() -> dict:
    return copy.deepcopy(ROUTE.DECLARATION_EXAMPLE)


def _delivery() -> dict:
    return copy.deepcopy(ROUTE.DELIVERY_EXAMPLE)


def _candidate_errors(
    scope: dict,
    policy: dict,
    declaration: dict,
    delivery: dict,
    issuance: dict | None = None,
) -> list[str]:
    return ROUTE.candidate_contract_errors(
        scope,
        policy,
        declaration,
        delivery,
        issuance or ISSUANCE.RECEIPT_EXAMPLE,
        scope_sha256=ROUTE.document_sha256(scope),
        route_policy_sha256=ROUTE.document_sha256(policy),
        acceptance_sha256=ROUTE.file_sha256(V1 / "PACKAGE_QUALITY_CONTRACT_V1.md"),
    )


def _two_entry_shared_interface_scope_and_ledger() -> tuple[dict, dict]:
    scope = _scope()
    first_entry = scope["required_entries"][0]
    first_workflow = scope["required_workflows"][0]
    first_workflow["workflow_id"] = "fit-synthetic-model-a"
    for derivative in first_entry["additional_required_derivatives"]:
        derivative["workflow_id"] = first_workflow["workflow_id"]

    second_entry = copy.deepcopy(first_entry)
    second_entry["entry_id"] = "synthetic_scalar_objective_b"
    second_entry["entry_spec_version"] = "synthetic-scalar-objective-b-v1"
    second_entry["protocol_id"] = "scalar-objective-gradient-b-v1"
    second_entry["scientific_api"]["qualified_name"] = "synthetic_candidate.objective_b"
    for derivative in second_entry["additional_required_derivatives"]:
        derivative["workflow_id"] = "fit-synthetic-model-b"
    scope["required_entries"].append(second_entry)
    for entry in scope["required_entries"]:
        entry["mapping_kind"] = "one_host_interface_to_multiple_entries"

    required_group = scope["interface_dispositions"][0]
    required_group["entry_ids"] = [first_entry["entry_id"], second_entry["entry_id"]]
    scope["coverage_summary"]["required_entry_total"] = 2

    first_workflow["entry_ids"] = [first_entry["entry_id"]]
    second_workflow = copy.deepcopy(first_workflow)
    second_workflow["workflow_id"] = "fit-synthetic-model-b"
    second_workflow["entry_ids"] = [second_entry["entry_id"]]
    for binding in second_workflow["input_output_bindings"]:
        binding["producer_entry_id"] = second_entry["entry_id"]
    for target in second_workflow["differentiation_targets"]:
        target["entry_id"] = second_entry["entry_id"]
    scope["required_workflows"].append(second_workflow)

    matrix = scope["applicability_matrix"]
    for cell in copy.deepcopy(matrix["cells"]):
        cell["entry_id"] = second_entry["entry_id"]
        if cell["status"] == "not_applicable":
            cell["review_ledger_ref"] = "REVIEW_LEDGER.json#entry-b-partitioned"
        matrix["cells"].append(cell)

    ledger = copy.deepcopy(LEDGER.EXAMPLE)
    ledger["standalone_entry_rationales"][0]["rationale"] = (
        "The first entry is consumed by its frozen workflow family."
    )
    ledger["standalone_entry_rationales"].append(
        {
            "entry_id": second_entry["entry_id"],
            "disposition": "covered_by_workflow",
            "rationale": "The second entry is consumed by its frozen workflow family.",
        }
    )
    ledger["product_coverage"].extend(
        {
            **copy.deepcopy(item),
            "entry_id": second_entry["entry_id"],
            "l1_ref": item["l1_ref"].replace(first_entry["entry_id"], second_entry["entry_id"]),
            "l2_ref": item["l2_ref"].replace(first_entry["entry_id"], second_entry["entry_id"]),
        }
        for item in copy.deepcopy(ledger["product_coverage"])
    )
    first_private_l2 = ledger["private_l2_instantiability"][0]
    first_private_l2["workflow_id"] = first_workflow["workflow_id"]
    second_private_l2 = {
        key: value.replace(first_workflow["workflow_id"], second_workflow["workflow_id"])
        if isinstance(value, str)
        else value
        for key, value in first_private_l2.items()
    }
    ledger["private_l2_instantiability"].append(second_private_l2)

    first_evidence = ledger["workflow_evidence"][0]
    first_evidence["workflow_id"] = first_workflow["workflow_id"]
    first_evidence["continuous_operation_bindings"][0]["entry_ids"] = [
        first_entry["entry_id"]
    ]
    first_evidence["public_examiner_seed"]["seed_id"] = "fit-synthetic-model-a-public-v1"
    second_evidence = copy.deepcopy(first_evidence)
    second_evidence["workflow_id"] = second_workflow["workflow_id"]
    second_evidence["continuous_operation_bindings"][0]["entry_ids"] = [
        second_entry["entry_id"]
    ]
    second_evidence["public_examiner_seed"]["seed_id"] = "fit-synthetic-model-b-public-v1"
    ledger["workflow_evidence"].append(second_evidence)
    ledger["applicability_rationales"].append(
        {
            "ref": "REVIEW_LEDGER.json#entry-b-partitioned",
            "entry_id": second_entry["entry_id"],
            "stratum_id": "partitioned",
            "rationale": "Independent review accepted this public not-applicable disposition.",
        }
    )
    return scope, ledger


class VersionAndDocumentationControls(unittest.TestCase):
    def test_v04_bytes_and_v04_author_reference_are_unchanged(self):
        protected = ("templates/adct-task-repo/route-open-v0.4",)
        result = subprocess.run(
            ["git", "diff", "--quiet", "42958fc95731bf6d169f5dacc3c2b76881f2676a", "--", *protected],
            cwd=REPOSITORY,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertTrue(
            (
                REPOSITORY
                / "archive/skills/adct-package-author/references/route-open-v0.4.md"
            ).is_file()
        )

    def test_version_dispatch_is_exact_and_never_upgrades_v04(self):
        v0_scope = json.loads(
            (V0 / "PACKAGE_SCOPE.v0.4.example.json").read_text(encoding="utf-8")
        )
        self.assertEqual(DISPATCH.scope_validation_errors(v0_scope), ([], []))
        self.assertEqual(DISPATCH.scope_validation_errors(_scope()), ([], []))
        wrong = _scope()
        wrong["schema_version"] = "adct-package-scope-v2"
        with self.assertRaisesRegex(ValueError, "unsupported route-open schema"):
            DISPATCH.scope_validation_errors(wrong)
        self.assertFalse(hasattr(DISPATCH, "upgrade"))

    def test_v1_docs_state_migration_boundaries_and_nonclaims(self):
        text = " ".join(
            (V1 / name).read_text(encoding="utf-8")
            for name in (
                "README.md",
                "TASK.md",
                "MIGRATION.md",
                "INDEPENDENT_ENGINEERING_REVIEW.md",
            )
        ).lower()
        for required in (
            "no automatic v0.4",
            "review-authorized scope freeze",
            "machine workflow graph",
            "review ledger",
            "candidate self-tests",
            "task-frozen numeric type, dtype, shape, and finiteness",
            "official_final_may_open=false",
            "no registry",
            "no service",
            "no second-order",
            "does not establish task acceptance",
            "does not establish candidate acceptance",
            "does not establish examiner or final acceptance",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_candidate_pipeline_skill_is_integrated_byte_for_byte(self):
        expected = {
            "SKILL.md": "04191034158464e2900cfc286f11630b6c322e8c7258979ed9c554f51d9e37be",
            "references/contracts.md": "5d60d81fe9ceac9ad021035b2e3a4d8dc6cb4d76b63207fff75c69769ed6a213",
            "agents/openai.yaml": "e7990e48d3482132ab6ad8f02d3a8375bece28647ee002597e88d2a926221042",
        }
        root = REPOSITORY / "archive/skills/adct-candidate-pipeline"
        for relative, digest in expected.items():
            with self.subTest(relative=relative):
                self.assertEqual(
                    hashlib.sha256((root / relative).read_bytes()).hexdigest(), digest
                )


class ScopeAndWorkflowControls(unittest.TestCase):
    def test_checked_in_scope_and_all_v1_schemas_are_valid(self):
        self.assertEqual(SCOPE.validation_errors(_scope()), ([], []))
        for schema in (
            SCOPE.SCHEMA,
            ROUTE.POLICY_SCHEMA,
            ROUTE.DECLARATION_SCHEMA,
            ROUTE.DELIVERY_SCHEMA,
            ROUTE.ENGINEERING_RECEIPT_SCHEMA,
            ROUTE.ENGINEERING_EXPECTED_AUTHORITY_SCHEMA,
            ISSUANCE.REVIEW_SCHEMA,
            ISSUANCE.RECEIPT_SCHEMA,
            LEDGER.SCHEMA,
            HANDOFF.SCHEMA,
        ):
            Draft202012Validator.check_schema(schema)

    def test_v1_entry_requires_deep_prepared_and_call_input_contracts(self):
        entry = _scope()["required_entries"][0]
        self.assertEqual(
            entry["prepared_state_contract"],
            {
                "status": "required",
                "ownership": "candidate_owned_snapshot",
                "mutation_policy": "deep_immutable_or_defensive_materialization",
                "host_use_policy": "consume_verified_snapshot_or_revalidate_before_host_call",
            },
        )
        self.assertEqual(
            entry["call_input_snapshot_contract"]["timing"],
            "before_lock_wait_worker_dispatch_callback_await_or_other_consumption_gap",
        )
        self.assertEqual(
            entry["call_input_snapshot_contract"]["inputs"],
            [
                "x",
                "declared_tangent",
                "declared_cotangent",
                "nested_buffers",
                "files",
                "opaque_handle_material",
            ],
        )
        for field in ("prepared_state_contract", "call_input_snapshot_contract"):
            candidate = _scope()
            candidate["required_entries"][0].pop(field)
            schema, semantic = SCOPE.validation_errors(candidate)
            self.assertTrue(schema or semantic)

    def test_prepared_not_applicable_is_closed_and_host_neutral(self):
        candidate = _scope()
        candidate["required_entries"][0]["prepared_state_contract"] = {
            "status": "not_applicable"
        }
        self.assertEqual(SCOPE.validation_errors(candidate), ([], []))
        candidate["required_entries"][0]["prepared_state_contract"]["grid"] = "x"
        self.assertTrue(any(SCOPE.validation_errors(candidate)))

    def test_optional_entry_stratum_matrix_is_a_closed_cross_product(self):
        without = _scope()
        without.pop("applicability_matrix")
        self.assertEqual(SCOPE.validation_errors(without), ([], []))

        valid = _scope()
        self.assertEqual(SCOPE.validation_errors(valid), ([], []))
        mutations = {
            "missing": lambda m: m["cells"].pop(),
            "duplicate": lambda m: m["cells"].append(copy.deepcopy(m["cells"][0])),
            "unknown entry": lambda m: m["cells"][0].__setitem__("entry_id", "unknown"),
            "unknown stratum": lambda m: m["cells"][0].__setitem__("stratum_id", "unknown"),
            "extra cell field": lambda m: m["cells"][0].__setitem__("parameter", 1),
            "missing rationale": lambda m: m["cells"][1].pop("review_ledger_ref"),
            "required rationale": lambda m: m["cells"][0].__setitem__("review_ledger_ref", "x"),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                candidate = _scope()
                mutation(candidate["applicability_matrix"])
                self.assertTrue(any(SCOPE.validation_errors(candidate)), name)

    def test_only_first_order_products_are_v1_surface(self):
        for product in ("hvp", "hessian"):
            candidate = _scope()
            candidate["required_entries"][0]["required_products"].append(product)
            self.assertTrue(any(SCOPE.validation_errors(candidate)))

    def test_machine_graph_and_separate_review_ledger_both_close(self):
        scope = _scope()
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        self.assertEqual(LEDGER.validation_errors(scope, ledger), ([], []))
        candidate = copy.deepcopy(ledger)
        candidate["product_coverage"].pop()
        self.assertTrue(any(LEDGER.validation_errors(scope, candidate)))
        candidate = copy.deepcopy(ledger)
        candidate["private_l2_instantiability"][0]["workflow_id"] = "unknown"
        self.assertTrue(any(LEDGER.validation_errors(scope, candidate)))
        candidate = copy.deepcopy(ledger)
        candidate["standalone_entry_rationales"][0]["entry_id"] = "unknown"
        self.assertTrue(any(LEDGER.validation_errors(scope, candidate)))

    def test_workflow_convergence_requires_direct_source_and_host_probe(self):
        scope = _scope()
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        row = ledger["workflow_evidence"][0]

        lkm_only = copy.deepcopy(ledger)
        lkm_only["workflow_evidence"][0]["noncanonical_discovery"] = {
            "default_source": "bohrium_lkm",
            "status": "used",
            "fallback": "none",
            "rationale": "Bohrium LKM returned a candidate workflow.",
            "refs": ["bohrium-lkm#candidate-workflow"],
        }
        lkm_only["workflow_evidence"][0]["direct_canonical_refs"] = []
        self.assertTrue(any(LEDGER.validation_errors(scope, lkm_only)))

        direct_without_probe = copy.deepcopy(ledger)
        direct_without_probe["workflow_evidence"][0].pop("public_host_probe")
        self.assertTrue(any(LEDGER.validation_errors(scope, direct_without_probe)))

        self.assertEqual(
            row["noncanonical_discovery"],
            {
                "default_source": "bohrium_lkm",
                "status": "unavailable",
                "fallback": "direct_public_search",
                "rationale": "Bohrium LKM was unavailable; direct public evidence discovery continued.",
                "refs": [],
            },
        )
        self.assertTrue(row["direct_canonical_refs"])
        self.assertRegex(row["public_host_probe"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(LEDGER.validation_errors(scope, ledger), ([], []))

        matrixlab_without_ref = copy.deepcopy(ledger)
        discovery = matrixlab_without_ref["workflow_evidence"][0][
            "noncanonical_discovery"
        ]
        discovery.update({"fallback": "matrixlab_lcm", "refs": []})
        self.assertTrue(any(LEDGER.validation_errors(scope, matrixlab_without_ref)))

    def test_workflow_convergence_reopens_unbound_continuous_operation(self):
        scope = _scope()
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        ledger["workflow_evidence"][0]["continuous_operation_bindings"].append(
            {
                "operation_ref": "synthetic_route_open.unbound_continuous_step",
                "interface_group_id": "GROUP-UNKNOWN",
                "entry_ids": ["unbound-entry"],
            }
        )
        _schema, semantic = LEDGER.validation_errors(scope, ledger)
        self.assertTrue(semantic)
        self.assertTrue(any("reopen entry audit" in item for item in semantic))

    def test_shared_interface_operation_can_bind_ordered_workflow_subsets(self):
        scope, ledger = _two_entry_shared_interface_scope_and_ledger()
        self.assertEqual(SCOPE.validation_errors(scope), ([], []))
        self.assertEqual(LEDGER.validation_errors(scope, ledger), ([], []))

    def test_shared_interface_operation_subset_rejects_invalid_membership_and_order(self):
        scope, baseline = _two_entry_shared_interface_scope_and_ledger()
        mutations = {
            "extra workflow entry": lambda row: row["entry_ids"].append(
                "synthetic_scalar_objective_b"
            ),
            "unknown entry": lambda row: row["entry_ids"].append("unknown-entry"),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                ledger = copy.deepcopy(baseline)
                mutation(ledger["workflow_evidence"][0]["continuous_operation_bindings"][0])
                self.assertTrue(any(LEDGER.validation_errors(scope, ledger)), name)

        combined_scope, combined = _two_entry_shared_interface_scope_and_ledger()
        combined_scope["required_workflows"] = [
            copy.deepcopy(combined_scope["required_workflows"][0])
        ]
        workflow = combined_scope["required_workflows"][0]
        workflow["entry_ids"] = [
            "synthetic_scalar_objective",
            "synthetic_scalar_objective_b",
        ]
        for entry in combined_scope["required_entries"]:
            for derivative in entry["additional_required_derivatives"]:
                derivative["workflow_id"] = workflow["workflow_id"]
        combined["private_l2_instantiability"] = [
            combined["private_l2_instantiability"][0]
        ]
        combined["workflow_evidence"] = [combined["workflow_evidence"][0]]
        missing = copy.deepcopy(combined)
        missing["workflow_evidence"][0]["continuous_operation_bindings"][0][
            "entry_ids"
        ] = ["synthetic_scalar_objective"]
        _schema, semantic = LEDGER.validation_errors(combined_scope, missing)
        self.assertTrue(any("do not bind entries" in item for item in semantic), semantic)

        combined["workflow_evidence"][0]["continuous_operation_bindings"][0][
            "entry_ids"
        ] = ["synthetic_scalar_objective_b", "synthetic_scalar_objective"]
        _schema, semantic = LEDGER.validation_errors(combined_scope, combined)
        self.assertTrue(any("ordered subset" in item for item in semantic), semantic)

    def test_workflow_evidence_and_truthful_standalone_rationale_are_exact(self):
        scope = _scope()
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        ledger["workflow_evidence"].pop()
        self.assertTrue(any(LEDGER.validation_errors(scope, ledger)))

        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        ledger["standalone_entry_rationales"].pop()
        self.assertTrue(any(LEDGER.validation_errors(scope, ledger)))

        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        ledger["standalone_entry_rationales"][0]["disposition"] = "standalone_required"
        _schema, semantic = LEDGER.validation_errors(scope, ledger)
        self.assertTrue(any("standalone rationale" in item for item in semantic))

    def test_valid_entry_workflow_convergence_closes_without_count_quota(self):
        scope = _scope()
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        self.assertEqual(len(ledger["workflow_evidence"]), len(scope["required_workflows"]))
        self.assertEqual(LEDGER.validation_errors(scope, ledger), ([], []))

    def test_private_l2_rows_are_evidence_obligations_not_self_acceptance(self):
        row = copy.deepcopy(LEDGER.EXAMPLE)["private_l2_instantiability"][0]
        self.assertEqual(
            set(row),
            {
                "workflow_id",
                "public_purpose_evidence_ref",
                "bindings_evidence_ref",
                "instantiation_plan_ref",
            },
        )
        self.assertNotIn(True, row.values())

    def test_strict_v1_json_rejects_duplicate_and_nonfinite_values(self):
        for module in (SCOPE, ROUTE, ISSUANCE, LEDGER, HANDOFF):
            with self.subTest(module=module.__name__):
                with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                    module.loads_json('{"x":1,"x":2}', "synthetic")
                with self.assertRaisesRegex(ValueError, "non-finite JSON constant"):
                    module.loads_json('{"x":NaN}', "synthetic")


class IssuanceAndCandidateProvenanceControls(unittest.TestCase):
    def test_maturity_authority_digest_changes_with_review_ledger(self):
        ledger_sha256 = HANDOFF.document_sha256(LEDGER.EXAMPLE)
        baseline = ISSUANCE.normalized_issuance_authority_sha256(
            _scope(),
            _policy(),
            ISSUANCE.PUBLIC_SANITY_SHA256,
            ledger_sha256,
        )
        changed = ISSUANCE.normalized_issuance_authority_sha256(
            _scope(),
            _policy(),
            ISSUANCE.PUBLIC_SANITY_SHA256,
            "0" * 64,
        )
        self.assertNotEqual(baseline, changed)

    def test_review_authorized_freeze_then_ready_chain_is_exact(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-issuance-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(Path(raw) / "task")
            author_content = fixture["receipt"]["git_object_closure"]["author_content"]
            self.assertEqual(
                set(author_content),
                {
                    "scope_sha256",
                    "route_policy_sha256",
                    "public_sanity_sha256",
                    "review_ledger_sha256",
                },
            )
            self.assertEqual(
                ISSUANCE.freeze_ready_errors(
                    fixture["review"], fixture["receipt"], fixture["repository"]
                ),
                [],
            )
            controls = {
                "review did not authorize": lambda v, i: v.__setitem__("verdict", "REJECT"),
                "ready parent mismatch": lambda v, i: i["ready_authority"].__setitem__("parent_commit", "0" * 40),
                "same freeze and ready commit": lambda v, i: i["ready_authority"].__setitem__("ready_commit", i["freeze_authority"]["commit"]),
                "official final open": lambda v, i: i.__setitem__("official_final_may_open", True),
                "handoff not bound": lambda v, i: i.__setitem__("examiner_handoff_sha256", "0" * 64),
            }
            for name, mutation in controls.items():
                with self.subTest(name=name):
                    review = copy.deepcopy(fixture["review"])
                    receipt = copy.deepcopy(fixture["receipt"])
                    mutation(review, receipt)
                    self.assertTrue(
                        ISSUANCE.freeze_ready_errors(
                            review, receipt, fixture["repository"]
                        ),
                        name,
                    )

    def test_subdirectory_task_root_closes_git_and_handoff_path_namespaces(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-subdir-issuance-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(
                Path(raw) / "repository", task_root="route-open-v1.0"
            )
            closure = fixture["receipt"]["git_object_closure"]
            self.assertEqual(closure["task_root"], "route-open-v1.0")
            self.assertEqual(
                closure["content_paths"], ISSUANCE.CONTENT_PATHS_EXAMPLE
            )
            self.assertEqual(
                ISSUANCE.freeze_ready_errors(
                    fixture["review"], fixture["receipt"], fixture["repository"]
                ),
                [],
            )

    def test_task_root_and_task_local_paths_are_fail_closed(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-task-root-negative-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(
                Path(raw) / "repository", task_root="route-open-v1.0"
            )
            invalid_roots = (
                "/route-open-v1.0",
                "../route-open-v1.0",
                "route-open-v1.0/../other",
                "./route-open-v1.0",
                "route-open-v1.0//nested",
                "route-open-v1.0/",
                "route-open-v1.0\\nested",
            )
            for task_root in invalid_roots:
                with self.subTest(task_root=task_root):
                    receipt = copy.deepcopy(fixture["receipt"])
                    receipt["git_object_closure"]["task_root"] = task_root
                    self.assertTrue(
                        ISSUANCE.freeze_ready_errors(
                            fixture["review"], receipt, fixture["repository"]
                        )
                    )

            missing_root = copy.deepcopy(fixture["receipt"])
            del missing_root["git_object_closure"]["task_root"]
            self.assertTrue(
                ISSUANCE.freeze_ready_errors(
                    fixture["review"], missing_root, fixture["repository"]
                )
            )

            invalid_task_local_paths = (
                "/PACKAGE_SCOPE.json",
                "../PACKAGE_SCOPE.json",
                "nested/../PACKAGE_SCOPE.json",
                "./PACKAGE_SCOPE.json",
                "nested//PACKAGE_SCOPE.json",
                "nested/",
                "nested\\PACKAGE_SCOPE.json",
            )
            for task_local_path in invalid_task_local_paths:
                with self.subTest(task_local_path=task_local_path):
                    receipt = copy.deepcopy(fixture["receipt"])
                    receipt["git_object_closure"]["content_paths"][
                        "scope"
                    ] = task_local_path
                    self.assertTrue(
                        ISSUANCE.freeze_ready_errors(
                            fixture["review"], receipt, fixture["repository"]
                        )
                    )

            duplicate_path = copy.deepcopy(fixture["receipt"])
            duplicate_path["git_object_closure"]["content_paths"][
                "scope"
            ] = duplicate_path["git_object_closure"]["content_paths"][
                "route_policy"
            ]
            errors = ISSUANCE.freeze_ready_errors(
                fixture["review"], duplicate_path, fixture["repository"]
            )
            self.assertTrue(
                any("duplicate task-local content path" in item for item in errors),
                errors,
            )

            repository_prefixed = copy.deepcopy(fixture["receipt"])
            repository_prefixed["git_object_closure"]["content_paths"][
                "scope"
            ] = "route-open-v1.0/PACKAGE_SCOPE.json"
            errors = ISSUANCE.freeze_ready_errors(
                fixture["review"], repository_prefixed, fixture["repository"]
            )
            self.assertTrue(
                any("task-local paths differ" in item for item in errors), errors
            )

    def test_duplicate_handoff_role_mapping_is_rejected_before_materialization(self):
        handoff = HANDOFF.generate_handoff(V1)
        handoff["canonical_contracts"][-1]["role"] = handoff[
            "canonical_contracts"
        ][0]["role"]
        with self.assertRaisesRegex(ValueError, "duplicate canonical role"):
            ISSUANCE._canonical_role_paths(handoff)

    def test_pretty_printed_ledger_uses_canonical_digest_for_normalized_authority(self):
        original_write = ISSUANCE._write_document

        def write_with_pretty_ledger(path: Path, value: dict) -> None:
            if path.name == "REVIEW_LEDGER.json":
                path.write_text(
                    json.dumps(value, indent=2, sort_keys=False) + "\n",
                    encoding="utf-8",
                )
            else:
                original_write(path, value)

        with tempfile.TemporaryDirectory(prefix="adct-v1-pretty-ledger-") as raw:
            with mock.patch.object(
                ISSUANCE, "_write_document", side_effect=write_with_pretty_ledger
            ):
                fixture = ISSUANCE.build_self_test_fixture(Path(raw) / "task")

            closure = fixture["receipt"]["git_object_closure"]
            raw_ledger_sha256 = closure["author_content"][
                "review_ledger_sha256"
            ]
            canonical_ledger_sha256 = HANDOFF.document_sha256(LEDGER.EXAMPLE)
            self.assertNotEqual(raw_ledger_sha256, canonical_ledger_sha256)

            expected = ISSUANCE.normalized_issuance_authority_sha256(
                ISSUANCE.AUTHOR_SCOPE_EXAMPLE,
                ROUTE.POLICY_EXAMPLE,
                closure["author_content"]["public_sanity_sha256"],
                canonical_ledger_sha256,
            )
            fixture["review"][
                "reviewed_normalized_scientific_authority_sha256"
            ] = expected
            fixture["receipt"][
                "normalized_scientific_authority_sha256"
            ] = expected

            self.assertEqual(
                ISSUANCE.freeze_ready_errors(
                    fixture["review"], fixture["receipt"], fixture["repository"]
                ),
                [],
            )

    def test_freeze_to_ready_review_ledger_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-ledger-mutation-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(Path(raw) / "task")
            repository = fixture["repository"]
            ledger = copy.deepcopy(LEDGER.EXAMPLE)
            ledger["workflow_evidence"][0]["public_host_probe"]["sha256"] = "5" * 64
            (repository / "REVIEW_LEDGER.json").write_bytes(
                HANDOFF.canonical_json_bytes(ledger)
            )
            handoff = HANDOFF.generate_handoff(repository)
            (repository / "EXAMINER_HANDOFF.json").write_bytes(
                HANDOFF.canonical_json_bytes(handoff)
            )
            subprocess.run(
                ["git", "-C", str(repository), "add", "REVIEW_LEDGER.json", "EXAMINER_HANDOFF.json"],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            subprocess.run(
                [
                    "git", "-C", str(repository),
                    "-c", "user.name=ADCT test", "-c", "user.email=adct@example.invalid",
                    "commit", "--amend", "-m", "mutated ready ledger",
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            ready_commit = subprocess.check_output(
                ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True
            ).strip()
            ready_tree = subprocess.check_output(
                ["git", "-C", str(repository), "rev-parse", "HEAD^{tree}"], text=True
            ).strip()

            receipt = copy.deepcopy(fixture["receipt"])
            receipt["ready_authority"].update(
                {"ready_commit": ready_commit, "ready_tree": ready_tree}
            )
            closure = receipt["git_object_closure"]
            closure.update({"ready_commit": ready_commit, "ready_tree": ready_tree})
            closure["ready_content"]["review_ledger_sha256"] = hashlib.sha256(
                (repository / "REVIEW_LEDGER.json").read_bytes()
            ).hexdigest()
            closure["ready_content"]["examiner_handoff_sha256"] = hashlib.sha256(
                (repository / "EXAMINER_HANDOFF.json").read_bytes()
            ).hexdigest()
            receipt["examiner_handoff_sha256"] = closure["ready_content"][
                "examiner_handoff_sha256"
            ]
            errors = ISSUANCE.freeze_ready_errors(
                fixture["review"], receipt, repository
            )
            self.assertTrue(
                any("freeze-to-ready changed review ledger bytes" in item for item in errors),
                errors,
            )

    def test_author_to_freeze_ledger_mutation_rejects_rebound_future_digest(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-author-ledger-mutation-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(Path(raw) / "task")
            repository = fixture["repository"]
            receipt = copy.deepcopy(fixture["receipt"])
            review = copy.deepcopy(fixture["review"])
            closure = receipt["git_object_closure"]

            author_ledger = copy.deepcopy(LEDGER.EXAMPLE)
            author_ledger["workflow_evidence"][0]["public_host_probe"]["sha256"] = "5" * 64
            author_ledger_path = Path(raw) / "author-ledger.json"
            author_ledger_path.write_bytes(HANDOFF.canonical_json_bytes(author_ledger))

            index_path = Path(raw) / "author.index"
            git_environment = {
                **os.environ,
                "GIT_INDEX_FILE": str(index_path),
                "GIT_AUTHOR_NAME": "ADCT mutation test",
                "GIT_AUTHOR_EMAIL": "adct@example.invalid",
                "GIT_COMMITTER_NAME": "ADCT mutation test",
                "GIT_COMMITTER_EMAIL": "adct@example.invalid",
            }
            subprocess.run(
                ["git", "-C", str(repository), "read-tree", receipt["author_authority"]["tree"]],
                check=True,
                env=git_environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            ledger_blob = subprocess.check_output(
                ["git", "-C", str(repository), "hash-object", "-w", str(author_ledger_path)],
                text=True,
            ).strip()
            subprocess.run(
                [
                    "git", "-C", str(repository), "update-index", "--add", "--cacheinfo",
                    "100644", ledger_blob, "REVIEW_LEDGER.json",
                ],
                check=True,
                env=git_environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            author_tree = subprocess.check_output(
                ["git", "-C", str(repository), "write-tree"],
                env=git_environment,
                text=True,
            ).strip()

            def commit_tree(tree: str, message: str, parent: str | None = None) -> str:
                command = ["git", "-C", str(repository), "commit-tree", tree]
                if parent is not None:
                    command.extend(["-p", parent])
                return subprocess.check_output(
                    command,
                    input=message + "\n",
                    env=git_environment,
                    text=True,
                ).strip()

            author_commit = commit_tree(author_tree, "reviewed author with prior ledger")
            freeze_commit = commit_tree(
                receipt["freeze_authority"]["tree"],
                "freeze with changed ledger",
                author_commit,
            )
            ready_commit = commit_tree(
                receipt["ready_authority"]["ready_tree"],
                "ready with changed ledger",
                freeze_commit,
            )

            review.update({"author_commit": author_commit, "author_tree": author_tree})
            receipt["author_authority"].update(
                {"commit": author_commit, "tree": author_tree}
            )
            receipt["freeze_authority"].update(
                {"commit": freeze_commit, "parent_commit": author_commit}
            )
            receipt["ready_authority"].update(
                {"ready_commit": ready_commit, "parent_commit": freeze_commit}
            )
            closure.update(
                {
                    "author_commit": author_commit,
                    "author_tree": author_tree,
                    "freeze_commit": freeze_commit,
                    "freeze_parent_commit": author_commit,
                    "ready_commit": ready_commit,
                    "ready_parent_commit": freeze_commit,
                }
            )

            if "author_content" in closure:
                def committed_sha256(path: str) -> str:
                    return hashlib.sha256(
                        subprocess.check_output(
                            ["git", "-C", str(repository), "show", f"{author_commit}:{path}"]
                        )
                    ).hexdigest()

                closure["author_content"] = {
                    "scope_sha256": committed_sha256(closure["content_paths"]["scope"]),
                    "route_policy_sha256": committed_sha256(
                        closure["content_paths"]["route_policy"]
                    ),
                    "public_sanity_sha256": committed_sha256(
                        closure["content_paths"]["public_sanity"]
                    ),
                    "review_ledger_sha256": committed_sha256(
                        closure["content_paths"]["review_ledger"]
                    ),
                }

            errors = ISSUANCE.freeze_ready_errors(review, receipt, repository)
            self.assertTrue(
                any("author-to-freeze changed review ledger bytes" in item for item in errors),
                errors,
            )

    def test_candidate_source_and_shipped_forms_bind_exact_ready_authority(self):
        self.assertEqual(
            _candidate_errors(
                _scope(),
                _policy(),
                _declaration(),
                _delivery(),
            ),
            [],
        )
        for container_name in ("declaration", "delivery"):
            with self.subTest(container=container_name):
                declaration = _declaration()
                delivery = _delivery()
                container = declaration if container_name == "declaration" else delivery
                container["ready_authority"]["ready_task_tree"] = "0" * 40
                self.assertTrue(
                    _candidate_errors(
                        _scope(),
                        _policy(),
                        declaration,
                        delivery,
                    )
                )
        declaration = _declaration()
        declaration["ready_authority"]["issuance_review_commit"] = "0" * 40
        self.assertTrue(
            _candidate_errors(
                _scope(),
                _policy(),
                declaration,
                _delivery(),
            )
        )

    def test_engineering_receipt_separately_binds_candidate_and_issuance(self):
        receipt = copy.deepcopy(ROUTE.ENGINEERING_RECEIPT_EXAMPLE)
        self.assertEqual(
            ROUTE.engineering_receipt_errors(
                receipt, ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE
            ),
            [],
        )
        self.assertFalse(receipt["candidate_self_tests_authoritative"])
        self.assertEqual(len(receipt["attack_evidence"]), 8)
        for field in (
            "candidate_commit",
            "candidate_tree",
            "issuance_review_commit",
            "issuance_review_tree",
        ):
            candidate = copy.deepcopy(receipt)
            candidate[field] = "0" * 40
            self.assertTrue(
                ROUTE.engineering_receipt_errors(
                    candidate, ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE
                ),
                field,
            )
        incomplete = copy.deepcopy(receipt)
        incomplete["attack_evidence"].pop()
        self.assertTrue(
            ROUTE.engineering_receipt_errors(
                incomplete, ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE
            )
        )
        rejected = copy.deepcopy(receipt)
        rejected["verdict"] = "MUST_FIX_NARROW"
        rejected["attack_evidence"][2]["status"] = "FAIL"
        self.assertEqual(
            ROUTE.engineering_receipt_errors(
                rejected, ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE
            ),
            [],
        )
        rejected["verdict"] = "ACCEPT"
        self.assertTrue(
            ROUTE.engineering_receipt_errors(
                rejected, ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE
            )
        )

    def test_delivery_closes_source_binary_wheel_sdist_licence_dependencies(self):
        delivery = _delivery()
        self.assertEqual(ROUTE.delivery_errors(delivery), [])
        mutations = {
            "untruthful native wheel tag": lambda d: d["shipped_forms"][1].update({"platform_tag": "any", "purelib": True}),
            "missing sdist": lambda d: d["shipped_forms"].pop(2),
            "missing build source": lambda d: d["production_builds"][0].pop("production_source_sha256"),
            "missing output digest": lambda d: d["production_builds"][0].pop("artifact_sha256"),
            "missing licence": lambda d: d.__setitem__("licence_files", []),
            "missing test dependencies": lambda d: d["dependency_manifests"].pop("test"),
            "missing test command": lambda d: d.__setitem__("test_commands", []),
            "open dependency claim": lambda d: d["dependency_manifests"]["runtime"].append("latest"),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                candidate = _delivery()
                mutation(candidate)
                self.assertTrue(ROUTE.delivery_errors(candidate), name)

    def test_unshipped_wheel_or_sdist_forms_are_not_invented(self):
        delivery = _delivery()
        delivery["task_required_forms"] = ["source", "installed"]
        delivery["shipped_forms"] = [
            item
            for item in delivery["shipped_forms"]
            if item["kind"] in {"source", "installed"}
        ]
        self.assertEqual(ROUTE.delivery_errors(delivery), [])

    def test_route_is_singular_fallback_forbidden_and_failure_is_not_switched(self):
        declaration = _declaration()
        declaration["declarations"][0]["fallback"] = "allowed"
        self.assertTrue(
            _candidate_errors(_scope(), _policy(), declaration, _delivery())
        )
        declaration = _declaration()
        declaration["declarations"][0]["selected_route"] = ["native", "shadow"]
        self.assertTrue(
            _candidate_errors(_scope(), _policy(), declaration, _delivery())
        )


class SnapshotAndOutputControls(unittest.TestCase):
    class Opaque:
        def __init__(self, payload):
            self.payload = payload

        def __adshadow_snapshot__(self):
            return {"payload": self.payload}

    def test_deep_snapshot_breaks_nested_array_file_and_opaque_aliases(self):
        array = np.asarray([1.0, 2.0], dtype=np.float32)
        nested = {"items": [array]}
        opaque = self.Opaque({"value": [3]})
        with tempfile.TemporaryDirectory(prefix="adct-v1-snapshot-") as raw:
            path = Path(raw) / "input.bin"
            path.write_bytes(b"before")
            snapshot = SNAPSHOT.VerifiedSnapshot.capture(
                {"nested": nested, "file": path, "opaque": opaque}
            )
            digest = snapshot.sha256
            array.flags.writeable = True
            array[0] = 99
            nested["items"].append(np.asarray([4.0], dtype=np.float32))
            opaque.payload["value"][0] = 99
            path.write_bytes(b"after")

            first = snapshot.materialize()
            self.assertEqual(snapshot.sha256, digest)
            self.assertEqual(first["nested"]["items"][0].tolist(), [1.0, 2.0])
            self.assertEqual(first["file"].content, b"before")
            self.assertEqual(first["opaque"]["payload"]["value"], [3])
            first["nested"]["items"][0].flags.writeable = True
            first["nested"]["items"][0][0] = -1
            second = snapshot.materialize()
            self.assertEqual(second["nested"]["items"][0].tolist(), [1.0, 2.0])

    def test_call_inputs_are_captured_together_before_any_consumption_gap(self):
        x = np.asarray([1.0, 2.0], dtype=np.float64)
        tangent = np.asarray([3.0, 4.0], dtype=np.float64)
        cotangent = np.asarray(5.0, dtype=np.float64)
        bundle = SNAPSHOT.capture_call_inputs(
            x=x,
            tangent=tangent,
            cotangent=cotangent,
            nested_buffers={"buffer": [x]},
            opaque_handle_material=self.Opaque([7]),
        )
        x[:] = -1
        tangent[:] = -1
        cotangent[...] = -1
        material = bundle.materialize()
        self.assertEqual(material["x"].tolist(), [1.0, 2.0])
        self.assertEqual(material["declared_tangent"].tolist(), [3.0, 4.0])
        self.assertEqual(material["declared_cotangent"].item(), 5.0)
        self.assertEqual(material["opaque_handle_material"]["payload"], [7])

    def test_output_policy_is_task_frozen_and_dtype_neutral(self):
        policy32 = SNAPSHOT.TaskFrozenOutputPolicy(
            numeric_type="real", dtype="float32", shape=(2,), finite=True
        )
        value32 = np.asarray([1.0, 2.0], dtype=np.float32)
        np.testing.assert_array_equal(
            SNAPSHOT.validate_numeric_output(value32, policy32), value32
        )
        for invalid in (
            np.asarray([1.0, 2.0], dtype=np.float64),
            np.asarray([1.0], dtype=np.float32),
            np.asarray([1.0, np.inf], dtype=np.float32),
            np.asarray([1.0 + 0.0j, 2.0 + 0.0j], dtype=np.complex64),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises((TypeError, ValueError)):
                    SNAPSHOT.validate_numeric_output(invalid, policy32)


class ExaminerHandoffControls(unittest.TestCase):
    def test_handoff_is_deterministic_public_projection_of_canonical_files(self):
        first = HANDOFF.generate_handoff(V1)
        second = HANDOFF.generate_handoff(V1)
        self.assertEqual(first, second)
        self.assertEqual(HANDOFF.load_json(V1 / "EXAMINER_HANDOFF.json"), first)
        self.assertEqual(HANDOFF.validation_errors(first, V1), [])
        self.assertEqual(first["schema_version"], "adct-public-examiner-handoff-v1.0")
        self.assertEqual(first["readiness"]["official_final_may_open"], False)
        kinds = [item["kind"] for item in first["ordered_public_identities"]]
        self.assertEqual(
            set(kinds),
            {
                "entry",
                "product",
                "workflow",
                "binding",
                "occurrence",
                "l3_disposition",
                "route",
                "delivery",
                "sanity",
            },
        )
        serialized = json.dumps(first, sort_keys=True).lower()
        self.assertNotIn("ready_commit", serialized)
        self.assertNotIn("ready_tree", serialized)

        self.assertEqual(len(first["public_workflow_seeds"]), 1)
        seed = first["public_workflow_seeds"][0]
        ledger = copy.deepcopy(LEDGER.EXAMPLE)
        evidence = ledger["workflow_evidence"][0]
        self.assertEqual(seed["workflow_id"], evidence["workflow_id"])
        self.assertEqual(
            seed["public_examiner_seed_id"],
            evidence["public_examiner_seed"]["seed_id"],
        )
        self.assertEqual(seed["direct_canonical_refs"], evidence["direct_canonical_refs"])
        self.assertEqual(seed["public_host_probe"], evidence["public_host_probe"])
        self.assertNotIn("noncanonical_discovery", seed)
        self.assertNotIn("convergence_round", seed)
        self.assertEqual(
            seed["scientific_purpose_ref"],
            "PACKAGE_SCOPE.v1.0.example.json#required_workflows/0/scientific_purpose",
        )
        self.assertEqual(
            seed["domain_refs"],
            [
                "PACKAGE_SCOPE.v1.0.example.json#required_entries/0/domain_policy",
                "PACKAGE_SCOPE.v1.0.example.json#required_entries/0/nonsmoothness_policy",
            ],
        )

    def test_handoff_rejects_review_ledger_digest_and_seed_mutation(self):
        handoff = HANDOFF.generate_handoff(V1)
        ledger_contract = next(
            item for item in handoff["canonical_contracts"]
            if item["role"] == "review_ledger"
        )
        self.assertEqual(
            ledger_contract["sha256"],
            HANDOFF.file_sha256(V1 / "REVIEW_LEDGER.example.json"),
        )

        changed = copy.deepcopy(handoff)
        next(
            item for item in changed["canonical_contracts"]
            if item["role"] == "review_ledger"
        )["sha256"] = "0" * 64
        self.assertTrue(HANDOFF.validation_errors(changed, V1))

        changed = copy.deepcopy(handoff)
        changed["public_workflow_seeds"][0]["public_examiner_seed_id"] += "-mutated"
        self.assertTrue(HANDOFF.validation_errors(changed, V1))

        changed = copy.deepcopy(handoff)
        changed["public_workflow_seeds"][0]["thresholds"] = ["private"]
        errors = HANDOFF.validation_errors(changed, V1)
        self.assertTrue(any("forbidden public handoff field" in item for item in errors))

    def test_handoff_rejects_canonical_divergence_and_every_private_field_family(self):
        handoff = HANDOFF.generate_handoff(V1)
        changed = copy.deepcopy(handoff)
        changed["task_id"] = "OTHER"
        self.assertTrue(HANDOFF.validation_errors(changed, V1))
        for field in (
            "private_cases",
            "oracles",
            "tolerances",
            "mutants",
            "custody_locator",
            "platform_runner",
            "registry",
            "dsl",
            "service",
        ):
            with self.subTest(field=field):
                candidate = copy.deepcopy(handoff)
                candidate[field] = {"forbidden": True}
                errors = HANDOFF.validation_errors(candidate, V1)
                self.assertTrue(errors)
                self.assertTrue(any("forbidden public handoff field" in e for e in errors))

    def test_external_issuance_receipt_not_handoff_binds_ready_identity(self):
        handoff = HANDOFF.generate_handoff(V1)
        receipt = copy.deepcopy(ISSUANCE.RECEIPT_EXAMPLE)
        self.assertEqual(
            receipt["examiner_handoff_sha256"], HANDOFF.document_sha256(handoff)
        )
        self.assertNotIn("ready_commit", handoff)
        self.assertEqual(
            receipt["ready_authority"]["ready_commit"],
            ROUTE.READY_AUTHORITY_EXAMPLE["ready_task_commit"],
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
