"""Prospective route-open v0.4 template and synthetic forward controls."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator
import numpy as np


REPOSITORY = Path(__file__).parents[1]
TEMPLATE = REPOSITORY / "templates/adct-task-repo"
ROUTE_OPEN = TEMPLATE / "route-open-v0.4"
sys.path.insert(0, str(TEMPLATE))
sys.path.insert(0, str(ROUTE_OPEN))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover - repository defect
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v04", ROUTE_OPEN / "verify_scope_v0_4.py")
ROUTE = _load_module("_adct_route_v04", ROUTE_OPEN / "verify_route_contract.py")
SANITY = _load_module(
    "_adct_route_sanity_v04", ROUTE_OPEN / "sanity_check_route_open.py"
)
ADAPTER = _load_module(
    "_adct_route_adapter_v04", ROUTE_OPEN / "route_open_adapter_spec.py"
)
BASE_ADAPTER = _load_module(
    "_adct_base_adapter_v04", ROUTE_OPEN / "adapter_spec.py"
)


class RouteOpenDocumentationControls(unittest.TestCase):
    def test_v04_has_a_dedicated_candidate_task_contract(self):
        task_path = ROUTE_OPEN / "TASK.md"
        self.assertTrue(task_path.is_file())
        task = task_path.read_text(encoding="utf-8")
        for required in (
            "PACKAGE_SCOPE.json",
            "ROUTE_POLICY.json",
            "ROUTE_DECLARATION.json",
            "Framework-native composition is conditional",
            "The declaration bundle binds the exact task ID",
        ):
            with self.subTest(required=required):
                self.assertIn(required, task)
        self.assertNotIn(
            "primary research-user surface is the framework-native", task
        )
        self.assertNotIn(
            "Each candidate declaration record must bind the exact task ID", task
        )

    def test_v04_overlay_rejects_legacy_statement_as_live_authority(self):
        overlay = (ROUTE_OPEN / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "Do not copy or treat the root `STATEMENT.md` as v0.4 authority",
            overlay,
        )

    def test_v04_has_a_route_specific_milestone_contract(self):
        milestone_path = ROUTE_OPEN / "MILESTONE_CONTRACT.md"
        self.assertTrue(milestone_path.is_file())
        milestone = milestone_path.read_text(encoding="utf-8")
        self.assertIn("sanity_check_route_open.py", milestone)
        self.assertIn("verify_scope_v0_4.py", milestone)
        self.assertIn("verify_route_contract.py", milestone)
        self.assertNotIn("native_path_required", milestone)
        self.assertNotIn("verify_scope_schema.py", milestone)

    def test_v04_has_a_dedicated_candidate_readme_and_layout(self):
        readme_path = ROUTE_OPEN / "CANDIDATE_README.md"
        self.assertTrue(readme_path.is_file())
        readme = readme_path.read_text(encoding="utf-8")
        for required in (
            "route-open-v0.4/verify_scope_v0_4.py",
            "route-open-v0.4/verify_route_contract.py",
            "route-open-v0.4/sanity_check_route_open.py",
            "implementation-only semantic-closure support",
        ):
            with self.subTest(required=required):
                self.assertIn(required, readme)

    def test_v04_base_adapter_has_no_legacy_native_requirement(self):
        adapter_path = ROUTE_OPEN / "adapter_spec.py"
        self.assertTrue(adapter_path.is_file())
        adapter = adapter_path.read_text(encoding="utf-8")
        self.assertIn('ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"', adapter)
        self.assertIn("class ShadowEntry(Protocol)", adapter)
        self.assertIn("class NativeShadowPackage(ShadowPackage, Protocol)", adapter)
        self.assertNotIn("STATEMENT.md", adapter)
        self.assertNotIn("native_path_required", adapter)

    def test_v04_base_protocol_separates_product_first_from_dense_derivatives(self):
        self.assertFalse(hasattr(BASE_ADAPTER.ShadowEntry, "jacobian"))
        self.assertTrue(
            hasattr(BASE_ADAPTER.DenseBaseDerivativeEntry, "jacobian")
        )

    def test_v04_docs_and_author_skill_explain_product_first_entries(self):
        task = (ROUTE_OPEN / "TASK.md").read_text(encoding="utf-8")
        overlay = (ROUTE_OPEN / "README.md").read_text(encoding="utf-8")
        skill = (
            REPOSITORY / "archive/skills/adct-package-author/SKILL.md"
        ).read_text(encoding="utf-8")
        reference = (
            REPOSITORY
            / "archive/skills/adct-package-author/references/route-open-v0.4.md"
        ).read_text(encoding="utf-8")
        for document in (task, overlay, skill, reference):
            with self.subTest(document=document[:40]):
                normalized = " ".join(document.split()).lower()
                self.assertIn("product-first", normalized)
                self.assertIn("base_adapter_derivative", normalized)
                self.assertIn("jvp", normalized)
                self.assertIn("vjp", normalized)

    def test_author_skill_and_v04_reference_require_strict_finite_json(self):
        documents = (
            REPOSITORY / "archive/skills/adct-package-author/SKILL.md",
            REPOSITORY
            / "archive/skills/adct-package-author/references/route-open-v0.4.md",
        )
        for path in documents:
            with self.subTest(path=path):
                normalized = " ".join(path.read_text(encoding="utf-8").split()).lower()
                self.assertIn("non-finite json", normalized)
                self.assertIn("nan", normalized)
                self.assertIn("infinity", normalized)

    def test_v04_quality_contract_conditions_framework_connectivity(self):
        quality_path = ROUTE_OPEN / "PACKAGE_QUALITY_CONTRACT_V0.md"
        self.assertTrue(quality_path.is_file())
        quality = quality_path.read_text(encoding="utf-8")
        self.assertIn("conditional framework-native connectivity", quality)
        self.assertNotIn("and native derivative connectivity", quality)

    def test_v04_author_reference_binds_task_scope_and_policy(self):
        reference = (
            REPOSITORY
            / "archive/skills/adct-package-author/references/route-open-v0.4.md"
        ).read_text(encoding="utf-8")
        self.assertIn("instantiate `TASK.md`", reference)
        self.assertIn(
            "`TASK.md`, `PACKAGE_SCOPE.json`, and `ROUTE_POLICY.json`",
            reference,
        )
        self.assertIn("cross-consistent", reference)
        self.assertIn("root `AUTHORING_GUIDE.md` is v0.3-oriented", reference)

    def test_author_skill_has_count_neutral_workflow_boundary(self):
        skill = (
            REPOSITORY / "archive/skills/adct-package-author/SKILL.md"
        ).read_text(encoding="utf-8")
        normalized = " ".join(skill.split()).lower()
        for required in (
            "entry count alone neither qualifies nor disqualifies",
            "there is no per-entry, per-route, or package-level workflow-count quota",
            "input roles and shared relations, not concrete values",
            "candidate implements entries, products, and a composable api; it does not implement the private l2 runner",
        ):
            with self.subTest(required=required):
                self.assertIn(required, normalized)

    def test_historical_template_keeps_its_own_version_lifecycle(self):
        root_readme = (REPOSITORY / "README.md").read_text(encoding="utf-8")
        template_readme = (TEMPLATE / "README.md").read_text(encoding="utf-8")
        route_readme = (ROUTE_OPEN / "README.md").read_text(encoding="utf-8")

        self.assertIn("旧版 AD construction task（ADCT）模板", root_readme)
        self.assertIn("不是新软件线的入口", root_readme)
        self.assertIn("v0.3", template_readme)
        self.assertIn("v0.4", template_readme)
        self.assertIn("prospective", template_readme)
        self.assertIn("Prospective route-open v0.4", route_readme)

    def test_candidate_task_separates_workflow_contract_from_private_instance(self):
        task = (ROUTE_OPEN / "TASK.md").read_text(encoding="utf-8")
        normalized = " ".join(task.split()).lower()
        self.assertIn(
            "implement the exact scientific entries and derivative products",
            normalized,
        )
        self.assertIn(
            "does not implement the private l2 benchmark runner or its instances",
            normalized,
        )
        self.assertIn(
            "workflow purpose, entry/product bindings, target propagation",
            normalized,
        )

    def test_quality_contract_keeps_host20_count_outside_task_verdict(self):
        quality = (ROUTE_OPEN / "PACKAGE_QUALITY_CONTRACT_V0.md").read_text(
            encoding="utf-8"
        )
        normalized = " ".join(quality.split())
        self.assertIn(
            "does not by itself establish Host-20 portfolio eligibility",
            normalized,
        )
        self.assertNotIn(
            "only state that increments the complete-package count",
            normalized,
        )

    def test_source_boundary_distinguishes_public_contract_from_private_instance(self):
        boundary = (TEMPLATE / "SOURCE_BOUNDARY.md").read_text(encoding="utf-8")
        self.assertIn("grading workflow instances", boundary)
        self.assertNotIn(
            "grading configurations, workflows, references", boundary
        )

    def test_readme_separates_public_benchmark_from_private_examiner(self):
        readme = (REPOSITORY / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "公开 benchmark 不替代 Engineering Review 或 Examiner",
            readme,
        )
        self.assertIn(
            "私有隐藏检查",
            readme,
        )
        self.assertIn("隐藏判定依据", readme)


def _scope() -> dict:
    result = copy.deepcopy(SCOPE.EXAMPLE)
    result["scope_status"] = "scope_frozen"
    entry = result["required_entries"][0]
    entry["scientific_api"]["qualified_name"] = "candidate_pkg.objective"
    return result


def _product_first_scope(base_product: str = "jvp") -> dict:
    if base_product not in {"jvp", "vjp"}:
        raise ValueError("product-first base must be jvp or vjp")
    result = _scope()
    entry = result["required_entries"][0]
    other = "vjp" if base_product == "jvp" else "jvp"
    entry["base_adapter_derivative"] = base_product
    entry["additional_required_derivatives"] = [
        record
        for record in entry["additional_required_derivatives"]
        if record["product"] == other
    ]
    entry["required_products"] = ["value", base_product, other]
    return result


def _framework_native_scope() -> dict:
    result = _scope()
    entry = result["required_entries"][0]
    entry["scientific_api"]["framework_native"] = True
    entry["native_differentiable_target_refs"] = [
        item["name"] for item in entry["wrt"]
    ]
    return result


def _policy(scope: dict | None = None) -> dict:
    scope = _scope() if scope is None else scope
    return {
        "schema_version": "adct-route-policy-bundle-v0.4",
        "task_id": scope["task_id"],
        "policies": [
            {
                "schema_version": "adshadow-route-v1",
                "entry": entry["entry_id"],
                "entry_spec_version": entry["entry_spec_version"],
                "mode": "implementation_open",
                "allowed_routes": ["native", "bridge", "shadow"],
            }
            for entry in scope["required_entries"]
        ],
    }


def _declaration(
    scope: dict | None = None,
    *,
    selected_route: str = "shadow",
    host_runtime: str = "none",
    derivative_claim: str = "direct_program",
) -> dict:
    scope = _scope() if scope is None else scope
    return {
        "schema_version": "adct-route-declaration-bundle-v0.4",
        "task_id": scope["task_id"],
        "declarations": [
            {
                "schema_version": "adshadow-route-v1",
                "entry": entry["entry_id"],
                "entry_spec_version": entry["entry_spec_version"],
                "selected_route": selected_route,
                "mechanism": "autodiff",
                "host_runtime": host_runtime,
                "derivative_claim": derivative_claim,
                "fallback": "forbidden",
                "products": list(entry["required_products"]),
            }
            for entry in scope["required_entries"]
        ],
    }


def _multi_scope() -> dict:
    result = _scope()
    first = result["required_entries"][0]
    second = copy.deepcopy(first)
    second["entry_id"] = "synthetic_secondary_objective"
    second["entry_spec_version"] = "synthetic-secondary-objective-v1"
    second["protocol_id"] = "secondary-objective-gradient-v1"
    second["host_interface_refs"] = ["synthetic_route_open.secondary"]
    second["scientific_api"]["qualified_name"] = "candidate_pkg.secondary"
    result["required_entries"].append(second)
    result["scope_boundary"]["included_public_symbol_ledger"].append(
        "synthetic_route_open.secondary"
    )
    result["interface_dispositions"].append(
        {
            "group_id": "GROUP-003",
            "host_interface_refs": ["synthetic_route_open.secondary"],
            "disposition": "required_entry",
            "entry_ids": ["synthetic_secondary_objective"],
            "rationale": "A second synthetic objective tests ordered package mechanics.",
        }
    )
    summary = result["coverage_summary"]
    summary["interface_group_total"] += 1
    summary["disposition_counts"]["required_entry"] += 1
    summary["required_entry_total"] += 1
    workflow = result["required_workflows"][0]
    workflow["entry_ids"].append("synthetic_secondary_objective")
    workflow["input_output_bindings"].append(
        {
            "binding_kind": "terminal_consumer",
            "producer_entry_id": "synthetic_secondary_objective",
            "producer_output_name": "value",
            "consumer_ref": "workflow.consumer",
            "consumer_input_name": "secondary_value",
            "shared_prepared_constants": ["observations"],
        }
    )
    workflow["differentiation_targets"].append(
        {
            "entry_id": "synthetic_secondary_objective",
            "target_refs": ["parameters"],
        }
    )
    return result


class RouteOpenSchemaControls(unittest.TestCase):
    def test_checked_in_examples_pass_schema_and_semantics(self):
        scope = _scope()
        policy = _policy(scope)
        declaration = _declaration(scope)
        self.assertEqual(SCOPE.validation_errors(scope), ([], []))
        self.assertEqual(ROUTE.task_contract_errors(scope, policy), [])
        self.assertEqual(
            ROUTE.candidate_contract_errors(scope, policy, declaration), []
        )
        for schema in (SCOPE.SCHEMA, ROUTE.POLICY_SCHEMA, ROUTE.DECLARATION_SCHEMA):
            Draft202012Validator.check_schema(schema)

    def test_safe_identifier_pattern_is_identical_everywhere(self):
        patterns = {
            SCOPE.SCHEMA["$defs"]["safe_identifier"]["pattern"],
            ROUTE.POLICY_SCHEMA["$defs"]["safe_identifier"]["pattern"],
            ROUTE.DECLARATION_SCHEMA["$defs"]["safe_identifier"]["pattern"],
        }
        self.assertEqual(patterns, {r"^[A-Za-z0-9][A-Za-z0-9._-]*$"})

    def test_route_neutral_and_framework_native_scope_positives(self):
        neutral = _scope()
        entry = neutral["required_entries"][0]
        self.assertFalse(entry["scientific_api"]["framework_native"])
        self.assertEqual(entry["native_differentiable_target_refs"], [])
        self.assertEqual(SCOPE.validation_errors(neutral), ([], []))

        native = _scope()
        native_entry = native["required_entries"][0]
        native_entry["scientific_api"]["framework_native"] = True
        native_entry["native_differentiable_target_refs"] = [
            item["name"] for item in native_entry["wrt"]
        ]
        self.assertEqual(SCOPE.validation_errors(native), ([], []))

    def test_jvp_and_vjp_may_be_the_base_derivative_product(self):
        for base_product in ("jvp", "vjp"):
            with self.subTest(base_product=base_product):
                scope = _product_first_scope(base_product)
                self.assertEqual(SCOPE.validation_errors(scope), ([], []))
                self.assertEqual(
                    ROUTE.task_contract_errors(scope, _policy(scope)), []
                )

    def test_product_first_scope_rejects_duplicate_base_and_wrong_order(self):
        duplicate = _product_first_scope("jvp")
        duplicate["required_entries"][0][
            "additional_required_derivatives"
        ].append(
            {
                "product": "jvp",
                "workflow_id": "fit-synthetic-model",
                "rationale": "A repeated base product must fail closed.",
            }
        )
        schema, semantic = SCOPE.validation_errors(duplicate)
        self.assertTrue(schema or semantic)

        reordered = _product_first_scope("jvp")
        reordered["required_entries"][0]["required_products"] = [
            "value",
            "vjp",
            "jvp",
        ]
        schema, semantic = SCOPE.validation_errors(reordered)
        self.assertTrue(schema or semantic)

    def test_scope_schema_and_semantic_negatives(self):
        mutations = {
            "wrong version": lambda c: c.__setitem__("schema_version", "v0.3"),
            "unknown field": lambda c: c.__setitem__("router", {}),
            "wrong boolean type": lambda c: c["required_entries"][0][
                "scientific_api"
            ].__setitem__("framework_native", "false"),
            "empty entry list": lambda c: c.__setitem__("required_entries", []),
            "duplicate entry": lambda c: c["required_entries"].append(
                copy.deepcopy(c["required_entries"][0])
            ),
            "unsafe entry": lambda c: c["required_entries"][0].__setitem__(
                "entry_id", "bad/entry"
            ),
            "unsafe version": lambda c: c["required_entries"][0].__setitem__(
                "entry_spec_version", "bad version"
            ),
            "missing products": lambda c: c["required_entries"][0].pop(
                "required_products"
            ),
            "duplicate product": lambda c: c["required_entries"][0][
                "required_products"
            ].append("vjp"),
            "value not first": lambda c: c["required_entries"][0].__setitem__(
                "required_products", ["gradient", "value", "jvp", "vjp"]
            ),
            "wrong base product": lambda c: c["required_entries"][0].__setitem__(
                "required_products", ["value", "jacobian", "jvp", "vjp"]
            ),
            "reordered additional products": lambda c: c["required_entries"][0].__setitem__(
                "required_products", ["value", "gradient", "vjp", "jvp"]
            ),
            "false framework with native refs": lambda c: c[
                "required_entries"
            ][0].__setitem__("native_differentiable_target_refs", ["parameters"]),
            "true framework without native refs": lambda c: (
                c["required_entries"][0]["scientific_api"].__setitem__(
                    "framework_native", True
                )
            ),
            "legacy execution route": lambda c: c["required_entries"][0].__setitem__(
                "execution_route", "shadow"
            ),
            "wrong route ref": lambda c: c["required_entries"][0].__setitem__(
                "route_policy_ref", "other.json"
            ),
            "private workflow tolerance": lambda c: c["required_workflows"][
                0
            ].__setitem__("tolerance", 1e-8),
            "private workflow initial point": lambda c: c[
                "required_workflows"
            ][0].__setitem__("initial_point", [0.0, 1.0]),
            "private workflow seed": lambda c: c["required_workflows"][
                0
            ].__setitem__("seed", 12345),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                candidate = _scope()
                mutation(candidate)
                schema, semantic = SCOPE.validation_errors(candidate)
                self.assertTrue(schema or semantic, name)

    def test_multiple_public_workflow_contracts_are_valid_without_instances(self):
        scope = _scope()
        second = copy.deepcopy(scope["required_workflows"][0])
        second["workflow_id"] = "validate-synthetic-model"
        second["scientific_purpose"] = (
            "Validate the same public quantity in a second scientific consumer."
        )
        scope["required_workflows"].append(second)

        schema, semantic = SCOPE.validation_errors(scope)
        self.assertEqual(schema, [])
        self.assertEqual(semantic, [])
        self.assertNotIn("tolerance", second)
        self.assertNotIn("initial_point", second)
        self.assertNotIn("seed", second)

    def test_second_order_vocabulary_is_structural_but_pending(self):
        for product in ("hvp", "hessian"):
            with self.subTest(product=product):
                scope = _scope()
                entry = scope["required_entries"][0]
                entry["additional_required_derivatives"].append(
                    {
                        "product": product,
                        "workflow_id": "fit-synthetic-model",
                        "rationale": "Synthetic second-order structural control.",
                    }
                )
                entry["required_products"].append(product)
                self.assertEqual(SCOPE.validation_errors(scope), ([], []))
                self.assertEqual(
                    SCOPE.adapter_status(scope), "second_order_adapter_pending"
                )

    def test_adapter_extension_is_explicit_first_order_only(self):
        self.assertTrue(hasattr(ADAPTER.JVPEntry, "jvp"))
        self.assertFalse(hasattr(ADAPTER.JVPEntry, "vjp"))
        self.assertTrue(hasattr(ADAPTER.VJPEntry, "vjp"))
        self.assertFalse(hasattr(ADAPTER.VJPEntry, "jvp"))
        self.assertTrue(hasattr(ADAPTER.RouteOpenProductEntry, "jvp"))
        self.assertTrue(hasattr(ADAPTER.RouteOpenProductEntry, "vjp"))
        self.assertFalse(hasattr(ADAPTER.RouteOpenProductEntry, "hvp"))
        self.assertFalse(hasattr(ADAPTER.RouteOpenProductEntry, "hessian"))

    def test_all_duplicate_key_layers_fail_before_validation(self):
        payloads = (
            '{"schema_version":"x","schema_version":"y"}',
            '{"required_entries":[{"entry_id":"x","entry_id":"y"}]}',
        )
        for loader in (SCOPE.loads_json, ROUTE.loads_json):
            for payload in payloads:
                with self.subTest(loader=loader.__module__, payload=payload):
                    with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                        loader(payload, "synthetic")

    def test_all_shared_loaders_reject_nonfinite_json_constants(self):
        payloads = (
            '{"value":NaN}',
            '{"value":Infinity}',
            '{"nested":{"value":-Infinity}}',
        )
        loaders = (
            SCOPE.legacy_scope.loads_json,
            SCOPE.loads_json,
            ROUTE.loads_json,
        )
        for loader in loaders:
            for payload in payloads:
                with self.subTest(loader=loader.__module__, payload=payload):
                    with self.assertRaisesRegex(
                        ValueError, "non-finite JSON constant"
                    ):
                        loader(payload, "synthetic")


class RouteContractControls(unittest.TestCase):
    def test_all_policy_modes_have_valid_positive(self):
        controls = (
            ("implementation_open", ["native", "bridge", "shadow"]),
            ("host_primal_required", ["native", "bridge"]),
            ("standalone_required", ["native", "bridge", "shadow"]),
        )
        for mode, routes in controls:
            with self.subTest(mode=mode):
                scope = _scope()
                policy = _policy(scope)
                policy["policies"][0]["mode"] = mode
                policy["policies"][0]["allowed_routes"] = routes
                self.assertEqual(ROUTE.task_contract_errors(scope, policy), [])

    def test_all_route_runtime_positives(self):
        controls = (
            ("native", "required"),
            ("native", "embedded"),
            ("bridge", "required"),
            ("bridge", "embedded"),
            ("shadow", "none"),
        )
        for selected, runtime in controls:
            with self.subTest(selected=selected, runtime=runtime):
                scope = _scope()
                policy = _policy(scope)
                declaration = _declaration(
                    scope, selected_route=selected, host_runtime=runtime
                )
                self.assertEqual(
                    ROUTE.candidate_contract_errors(scope, policy, declaration), []
                )

    def test_all_derivative_claims_are_structurally_valid(self):
        for claim in (
            "direct_program",
            "fixed_iterations",
            "converged_solution",
            "continuous_model",
        ):
            with self.subTest(claim=claim):
                scope = _scope()
                self.assertEqual(
                    ROUTE.candidate_contract_errors(
                        scope,
                        _policy(scope),
                        _declaration(scope, derivative_claim=claim),
                    ),
                    [],
                )

    def test_policy_schema_and_binding_negatives(self):
        mutations = {
            "missing bundle version": lambda p: p.pop("schema_version"),
            "wrong bundle version": lambda p: p.__setitem__("schema_version", "x"),
            "unknown bundle field": lambda p: p.__setitem__("registry", {}),
            "empty policy list": lambda p: p.__setitem__("policies", []),
            "wrong task": lambda p: p.__setitem__("task_id", "OTHER"),
            "duplicate entry": lambda p: p["policies"].append(
                copy.deepcopy(p["policies"][0])
            ),
            "unsafe entry": lambda p: p["policies"][0].__setitem__(
                "entry", "bad/entry"
            ),
            "unsafe version": lambda p: p["policies"][0].__setitem__(
                "entry_spec_version", "bad version"
            ),
            "wrong version binding": lambda p: p["policies"][0].__setitem__(
                "entry_spec_version", "other-v1"
            ),
            "empty routes": lambda p: p["policies"][0].__setitem__(
                "allowed_routes", []
            ),
            "duplicate route": lambda p: p["policies"][0].__setitem__(
                "allowed_routes", ["native", "native"]
            ),
            "invalid route": lambda p: p["policies"][0].__setitem__(
                "allowed_routes", ["auto"]
            ),
            "wrong mode type": lambda p: p["policies"][0].__setitem__(
                "mode", 3
            ),
            "host primal shadow": lambda p: p["policies"][0].update(
                {"mode": "host_primal_required", "allowed_routes": ["shadow"]}
            ),
        }
        scope = _scope()
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                policy = _policy(scope)
                mutation(policy)
                self.assertTrue(ROUTE.task_contract_errors(scope, policy), name)

    def test_declaration_schema_and_binding_negatives(self):
        mutations = {
            "missing bundle version": lambda d: d.pop("schema_version"),
            "wrong bundle version": lambda d: d.__setitem__(
                "schema_version", "x"
            ),
            "unknown field": lambda d: d["declarations"][0].__setitem__(
                "route_auto", True
            ),
            "wrong task": lambda d: d.__setitem__("task_id", "OTHER"),
            "empty declaration list": lambda d: d.__setitem__("declarations", []),
            "duplicate entry": lambda d: d["declarations"].append(
                copy.deepcopy(d["declarations"][0])
            ),
            "unsafe entry": lambda d: d["declarations"][0].__setitem__(
                "entry", "bad/entry"
            ),
            "wrong version": lambda d: d["declarations"][0].__setitem__(
                "entry_spec_version", "other-v1"
            ),
            "unsafe version": lambda d: d["declarations"][0].__setitem__(
                "entry_spec_version", "bad version"
            ),
            "invalid mechanism": lambda d: d["declarations"][0].__setitem__(
                "mechanism", "finite_difference"
            ),
            "invalid claim": lambda d: d["declarations"][0].__setitem__(
                "derivative_claim", "auto"
            ),
            "wrong runtime type": lambda d: d["declarations"][0].__setitem__(
                "host_runtime", 1
            ),
            "fallback allowed": lambda d: d["declarations"][0].__setitem__(
                "fallback", "allowed"
            ),
            "missing value": lambda d: d["declarations"][0].__setitem__(
                "products", ["gradient", "jvp", "vjp"]
            ),
            "empty products": lambda d: d["declarations"][0].__setitem__(
                "products", []
            ),
            "duplicate product": lambda d: d["declarations"][0][
                "products"
            ].append("vjp"),
            "missing product": lambda d: d["declarations"][0].__setitem__(
                "products", ["value", "gradient", "jvp"]
            ),
            "extra product": lambda d: d["declarations"][0]["products"].append(
                "hvp"
            ),
            "reordered product": lambda d: d["declarations"][0].__setitem__(
                "products", ["value", "gradient", "vjp", "jvp"]
            ),
            "shadow requires host": lambda d: d["declarations"][0].__setitem__(
                "host_runtime", "required"
            ),
            "disallowed route": lambda d: d["declarations"][0].__setitem__(
                "selected_route", "native"
            ),
        }
        scope = _scope()
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                policy = _policy(scope)
                if name == "disallowed route":
                    policy["policies"][0]["allowed_routes"] = ["shadow"]
                declaration = _declaration(scope)
                mutation(declaration)
                self.assertTrue(
                    ROUTE.candidate_contract_errors(scope, policy, declaration),
                    name,
                )

    def test_multi_entry_policy_and_declaration_order_are_exact(self):
        scope = _multi_scope()
        policy = _policy(scope)
        declaration = _declaration(scope)
        self.assertEqual(ROUTE.task_contract_errors(scope, policy), [])
        self.assertEqual(
            ROUTE.candidate_contract_errors(scope, policy, declaration), []
        )
        policy["policies"].reverse()
        self.assertTrue(ROUTE.task_contract_errors(scope, policy))
        policy = _policy(scope)
        declaration["declarations"].reverse()
        self.assertTrue(
            ROUTE.candidate_contract_errors(scope, policy, declaration)
        )

    def test_standalone_runtime_rules(self):
        scope = _scope()
        policy = _policy(scope)
        policy["policies"][0]["mode"] = "standalone_required"
        for selected, runtime in (
            ("native", "embedded"),
            ("bridge", "embedded"),
            ("shadow", "none"),
        ):
            self.assertEqual(
                ROUTE.candidate_contract_errors(
                    scope,
                    policy,
                    _declaration(
                        scope, selected_route=selected, host_runtime=runtime
                    ),
                ),
                [],
            )
        rejected = _declaration(
            scope, selected_route="native", host_runtime="required"
        )
        self.assertTrue(
            ROUTE.candidate_contract_errors(scope, policy, rejected)
        )

    def test_invalid_second_order_scope_rejects_before_pending_status(self):
        invalid = _scope()
        invalid["required_entries"][0]["required_products"].append("hvp")
        self.assertEqual(
            SCOPE.adapter_status(invalid), "second_order_adapter_pending"
        )
        self.assertTrue(ROUTE.task_contract_errors(invalid, _policy(invalid)))

        valid = _scope()
        entry = valid["required_entries"][0]
        entry["additional_required_derivatives"].append(
            {
                "product": "hvp",
                "workflow_id": "fit-synthetic-model",
                "rationale": "Synthetic pending-control consumer.",
            }
        )
        entry["required_products"].append("hvp")
        self.assertEqual(ROUTE.task_contract_errors(valid, _policy(valid)), [])

        for scope, expected in ((invalid, 1), (valid, 2)):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory(
                prefix="adct-route-v04-second-order-"
            ) as raw_root:
                root = Path(raw_root)
                scope_path = root / "PACKAGE_SCOPE.json"
                policy_path = root / "ROUTE_POLICY.json"
                scope_path.write_text(json.dumps(scope), encoding="utf-8")
                policy_path.write_text(
                    json.dumps(_policy(scope)), encoding="utf-8"
                )
                args = SimpleNamespace(
                    scope=scope_path,
                    policy=policy_path,
                    declaration=None,
                    task_only=True,
                )
                with patch.object(
                    ROUTE, "parse_args", return_value=args
                ), patch.object(ROUTE, "run_self_tests", return_value=[]):
                    self.assertEqual(ROUTE.main(), expected)


class _Entry:
    name = "synthetic_scalar_objective"
    constant_names = ("observations",)

    def prepare(self, constants):
        return constants

    def value(self, state, x):
        return np.asarray(np.dot(x, state["observations"]), dtype=np.float64)

    def jacobian(self, state, x):
        return np.asarray(state["observations"], dtype=np.float64)

    def jvp(self, state, x, tangent):
        return np.asarray(
            np.dot(tangent, state["observations"]), dtype=np.float64
        )

    def vjp(self, state, x, cotangent):
        return np.asarray(cotangent * state["observations"], dtype=np.float64)


class _ProductFirstEntry:
    name = "synthetic_scalar_objective"
    constant_names = ("observations",)

    def prepare(self, constants):
        return constants

    def value(self, state, x):
        return np.asarray(np.dot(x, state["observations"]), dtype=np.float64)

    def jvp(self, state, x, tangent):
        return np.asarray(
            np.dot(tangent, state["observations"]), dtype=np.float64
        )

    def vjp(self, state, x, cotangent):
        return np.asarray(cotangent * state["observations"], dtype=np.float64)


class _RaisingJacobianProductFirstEntry(_ProductFirstEntry):
    def jacobian(self, state, x):
        raise AssertionError("product-first sanity must not call jacobian")


class _JVPOnlyProductFirstEntry:
    name = "synthetic_scalar_objective"
    constant_names = ("observations",)

    def prepare(self, constants):
        return constants

    def value(self, state, x):
        return np.asarray(np.dot(x, state["observations"]), dtype=np.float64)

    def jvp(self, state, x, tangent):
        return np.asarray(
            np.dot(tangent, state["observations"]), dtype=np.float64
        )


class _VJPOnlyProductFirstEntry:
    name = "synthetic_scalar_objective"
    constant_names = ("observations",)

    def prepare(self, constants):
        return constants

    def value(self, state, x):
        return np.asarray(np.dot(x, state["observations"]), dtype=np.float64)

    def vjp(self, state, x, cotangent):
        return np.asarray(cotangent * state["observations"], dtype=np.float64)


class _NamedEntry(_Entry):
    def __init__(self, name):
        self.name = name


class _NoJVPEntry(_Entry):
    jvp = None


class _NoVJPEntry(_Entry):
    vjp = None


class _WrongJVPEntry(_Entry):
    def jvp(self, state, x, tangent):
        return np.asarray([1.0, 2.0], dtype=np.float64)


class _WrongVJPEntry(_Entry):
    def vjp(self, state, x, cotangent):
        return np.asarray(1.0, dtype=np.float64)


class _Float32JVPEntry(_Entry):
    def jvp(self, state, x, tangent):
        return np.asarray(
            np.dot(tangent, state["observations"]), dtype=np.float32
        )


class _NonFiniteEntry(_Entry):
    def value(self, state, x):
        return np.asarray(np.nan, dtype=np.float64)


class _FailingEntry(_Entry):
    def value(self, state, x):
        raise RuntimeError("synthetic candidate failure")


class _Package:
    name = "candidate"
    version = "0.1"

    def __init__(
        self,
        entry=None,
        entries=("synthetic_scalar_objective",),
        entry_map=None,
        declaration=None,
    ):
        self._entry = _Entry() if entry is None else entry
        self._entries = entries
        self._entry_map = entry_map
        self._declaration = declaration
        self.alternate_calls = 0

    def entries(self):
        return self._entries

    def entry(self, name):
        if name not in self._entries:
            raise KeyError(name)
        if self._entry_map is not None:
            return self._entry_map[name]
        return self._entry

    def declaration(self):
        return self._declaration

    def describe(self):
        return {}

    def alternate(self):
        self.alternate_calls += 1


class _FrameworkPackage(_Package):
    def framework(self):
        return "synthetic-framework"

    def native(self, name):
        return lambda x, constants: np.dot(x, constants["observations"])


class _ForwardDual:
    """Dependency-free synthetic forward-mode scalar for the probe control."""

    def __init__(self, primal, tangent):
        self.primal = float(primal)
        self.tangent = np.asarray(tangent, dtype=np.float64)

    def __add__(self, other):
        if isinstance(other, _ForwardDual):
            return _ForwardDual(
                self.primal + other.primal, self.tangent + other.tangent
            )
        return _ForwardDual(self.primal + other, self.tangent)

    __radd__ = __add__

    def __mul__(self, other):
        if isinstance(other, _ForwardDual):
            return _ForwardDual(
                self.primal * other.primal,
                self.tangent * other.primal + other.tangent * self.primal,
            )
        return _ForwardDual(self.primal * other, self.tangent * other)

    __rmul__ = __mul__


class _ForwardFrameworkPackage(_Package):
    def framework(self):
        return "synthetic-forward-ad"

    def native(self, name):
        if name not in self._entries:
            raise KeyError(name)

        def native_objective(x, constants):
            return sum(
                parameter * observation
                for parameter, observation in zip(
                    x, constants["observations"], strict=True
                )
            )

        return native_objective


def _fixture(scope: dict | None = None) -> dict:
    scope = _scope() if scope is None else scope
    entries = {}
    for entry in scope["required_entries"]:
        expected_all = {
            "value": {"shape": [], "dtype": "float64"},
            "gradient": {"shape": ["N"], "dtype": "float64"},
            "jacobian": {"shape": ["N"], "dtype": "float64"},
            "jvp": {"shape": [], "dtype": "float64"},
            "vjp": {"shape": ["N"], "dtype": "float64"},
        }
        input_all = {
            "jvp": {
                "tangent": {
                    "value": [0.5, -0.5],
                    "shape": ["N"],
                    "dtype": "float64",
                    "legality_basis": "Synthetic packed tangent.",
                }
            },
            "vjp": {
                "cotangent": {
                    "value": 1.0,
                    "shape": [],
                    "dtype": "float64",
                    "legality_basis": "Synthetic scalar cotangent.",
                }
            },
        }
        entries[entry["entry_id"]] = {
            "constant_names": ["observations"],
            "diff_var": {
                "value": [1.0, 2.0],
                "shape": ["N"],
                "dtype": "float64",
                "legality_basis": "Synthetic legal packed input.",
            },
            "required_products": list(entry["required_products"]),
            "expected_products": {
                product: expected_all[product]
                for product in entry["required_products"]
                if product in expected_all
            },
            "product_inputs": {
                product: input_all[product]
                for product in entry["required_products"]
                if product in input_all
            },
        }
    return {
        "task_id": scope["task_id"],
        "factory_name": "build",
        "unknown_entry_sentinel": "not_an_entry",
        "symbols": {"N": 2},
        "entries": entries,
        "constants": {
            "observations": {
                "value": [3.0, 4.0],
                "shape": ["N"],
                "dtype": "float64",
                "legality_basis": "Synthetic legal prepared input.",
            }
        },
    }


def _module(package=None):
    package = _Package() if package is None else package
    return SimpleNamespace(
        __name__="candidate_pkg",
        build=lambda: package,
        objective=lambda parameters, observations: np.dot(parameters, observations),
        secondary=lambda parameters, observations: np.dot(parameters, observations),
    )


class RouteOpenSanityControls(unittest.TestCase):
    def _run(
        self,
        *,
        scope=None,
        policy=None,
        declaration=None,
        fixture=None,
        package=None,
        framework_probe_instantiated=False,
        framework_probe=None,
    ):
        scope = _scope() if scope is None else scope
        policy = _policy(scope) if policy is None else policy
        declaration = (
            _declaration(scope) if declaration is None else declaration
        )
        fixture = _fixture(scope) if fixture is None else fixture
        package = _Package(declaration=declaration) if package is None else package
        if package._declaration is None:
            package._declaration = declaration
        if framework_probe is None:
            framework_probe = SANITY._framework_native_derivative_probe

        def route_contracts(*_args):
            errors = ROUTE.candidate_contract_errors(scope, policy, declaration)
            if errors:
                raise ValueError("invalid route contract: " + errors[0])
            return policy, declaration

        with patch.object(
            SANITY,
            "FRAMEWORK_NATIVE_DERIVATIVE_PROBE_INSTANTIATED",
            framework_probe_instantiated,
        ), patch.object(
            SANITY,
            "_framework_native_derivative_probe",
            side_effect=framework_probe,
        ), patch.object(SANITY, "_load_scope", return_value=scope), patch.object(
            SANITY, "_load_route_contracts", side_effect=route_contracts
        ), patch.object(SANITY, "_load_fixture", return_value=fixture), patch.object(
            SANITY, "_load_module", return_value=_module(package)
        ):
            return SANITY.run(
                "candidate_pkg",
                False,
                Path("fixture"),
                Path("scope"),
                Path("policy"),
                Path("declaration"),
            )

    def test_route_neutral_explicit_products_for_every_route(self):
        for selected, runtime in (
            ("native", "required"),
            ("bridge", "required"),
            ("shadow", "none"),
        ):
            with self.subTest(selected=selected):
                scope = _scope()
                self.assertEqual(
                    self._run(
                        scope=scope,
                        declaration=_declaration(
                            scope,
                            selected_route=selected,
                            host_runtime=runtime,
                        ),
                    ),
                    0,
                )

    def test_product_first_entry_needs_no_dense_jacobian_path(self):
        for base_product in ("jvp", "vjp"):
            with self.subTest(base_product=base_product):
                scope = _product_first_scope(base_product)
                self.assertEqual(
                    self._run(
                        scope=scope,
                        package=_Package(entry=_ProductFirstEntry()),
                    ),
                    0,
                )
        scope = _product_first_scope("jvp")
        self.assertEqual(
            self._run(
                scope=scope,
                package=_Package(entry=_RaisingJacobianProductFirstEntry()),
            ),
            0,
        )

    def test_product_first_scope_may_require_only_jvp_or_only_vjp(self):
        controls = (
            ("jvp", _JVPOnlyProductFirstEntry()),
            ("vjp", _VJPOnlyProductFirstEntry()),
        )
        for base_product, candidate in controls:
            with self.subTest(base_product=base_product):
                scope = _product_first_scope(base_product)
                entry = scope["required_entries"][0]
                entry["additional_required_derivatives"] = []
                entry["required_products"] = ["value", base_product]
                self.assertEqual(SCOPE.validation_errors(scope), ([], []))
                self.assertEqual(
                    self._run(
                        scope=scope,
                        package=_Package(entry=candidate),
                    ),
                    0,
                )

    def test_product_first_jvp_requires_method_and_tangent(self):
        scope = _product_first_scope("jvp")
        with self.assertRaisesRegex(TypeError, "jvp method is missing"):
            self._run(scope=scope, package=_Package(entry=_NoJVPEntry()))

        fixture = _fixture(scope)
        fixture["entries"]["synthetic_scalar_objective"][
            "product_inputs"
        ].pop("jvp")
        with self.assertRaisesRegex(ValueError, "product-input order"):
            self._run(
                scope=scope,
                fixture=fixture,
                package=_Package(entry=_ProductFirstEntry()),
            )

    def test_product_first_declaration_must_match_exact_product_order(self):
        scope = _product_first_scope("jvp")
        declaration = _declaration(scope)
        declaration["declarations"][0]["products"] = [
            "value",
            "vjp",
            "jvp",
        ]
        with self.assertRaisesRegex(ValueError, "route contract"):
            self._run(
                scope=scope,
                declaration=declaration,
                package=_Package(entry=_ProductFirstEntry()),
            )

    def test_package_declaration_must_equal_canonical_declaration(self):
        scope = _scope()
        canonical = _declaration(scope)
        mismatched = copy.deepcopy(canonical)
        mismatched["declarations"][0]["selected_route"] = "bridge"
        with self.assertRaisesRegex(ValueError, "canonical route declaration"):
            self._run(
                scope=scope,
                declaration=canonical,
                package=_Package(declaration=mismatched),
            )

    def test_file_backed_synthetic_candidate_forward_harness(self):
        scope = _scope()
        documents = {
            "PACKAGE_SCOPE.json": scope,
            "ROUTE_POLICY.json": _policy(scope),
            "ROUTE_DECLARATION.json": _declaration(scope),
            "smoke_fixture.json": _fixture(scope),
        }
        with tempfile.TemporaryDirectory(prefix="adct-route-v04-") as raw_root:
            root = Path(raw_root)
            for name, document in documents.items():
                (root / name).write_text(
                    json.dumps(document), encoding="utf-8"
                )
            with patch.object(
                SANITY,
                "distribution_version",
                return_value=SANITY.EXPECTED_JSONSCHEMA_VERSION,
            ), patch.object(
                SANITY,
                "_load_module",
                return_value=_module(
                    _Package(declaration=documents["ROUTE_DECLARATION.json"])
                ),
            ):
                self.assertEqual(
                    SANITY.run(
                        "candidate_pkg",
                        False,
                        root / "smoke_fixture.json",
                        root / "PACKAGE_SCOPE.json",
                        root / "ROUTE_POLICY.json",
                        root / "ROUTE_DECLARATION.json",
                    ),
                    0,
                )

    def test_jvp_and_vjp_are_called_only_when_scope_requires_them(self):
        scope = _scope()
        entry = scope["required_entries"][0]
        entry["required_products"] = ["value", "gradient"]
        entry["additional_required_derivatives"] = []
        self.assertEqual(
            self._run(scope=scope, package=_Package(entry=_NoJVPEntry())),
            0,
        )

    def test_framework_false_needs_no_probe_or_native_surface(self):
        self.assertEqual(self._run(package=_Package()), 0)
        self.assertEqual(self._run(package=_FrameworkPackage()), 0)

    def test_framework_true_fails_without_task_authored_probe(self):
        with self.assertRaisesRegex(RuntimeError, "authoring gate"):
            self._run(
                scope=_framework_native_scope(),
                package=_ForwardFrameworkPackage(),
            )

    def test_framework_true_fails_without_candidate_native_surface(self):
        with self.assertRaisesRegex(TypeError, "extension is incomplete"):
            self._run(
                scope=_framework_native_scope(),
                package=_Package(),
                framework_probe_instantiated=True,
                framework_probe=lambda *_args: {"parameters": True},
            )

    def test_framework_true_runs_exact_real_derivative_probe(self):
        seen = []

        def forward_probe(framework_name, native_fn, x, constants, targets):
            self.assertEqual(framework_name, "synthetic-forward-ad")
            self.assertEqual(targets, ("parameters",))
            basis = np.eye(x.size, dtype=np.float64)
            native_x = tuple(
                _ForwardDual(primal, tangent)
                for primal, tangent in zip(x, basis, strict=True)
            )
            result = native_fn(native_x, constants)
            derivative = np.asarray(result.tangent, dtype=np.float64)
            self.assertEqual(derivative.shape, x.shape)
            self.assertTrue(np.all(np.isfinite(derivative)))
            seen.append((framework_name, targets))
            return {target: True for target in targets}

        scope = _framework_native_scope()
        declaration = _declaration(
            scope, selected_route="shadow", host_runtime="none"
        )
        self.assertEqual(
            self._run(
                scope=scope,
                declaration=declaration,
                package=_ForwardFrameworkPackage(),
                framework_probe_instantiated=True,
                framework_probe=forward_probe,
            ),
            0,
        )
        self.assertEqual(seen, [("synthetic-forward-ad", ("parameters",))])

    def test_framework_probe_must_cover_exact_target_order(self):
        with self.assertRaisesRegex(TypeError, "cover exact targets"):
            self._run(
                scope=_framework_native_scope(),
                package=_ForwardFrameworkPackage(),
                framework_probe_instantiated=True,
                framework_probe=lambda *_args: {},
            )

    def test_multi_entry_package_preserves_exact_order(self):
        scope = _multi_scope()
        names = tuple(entry["entry_id"] for entry in scope["required_entries"])
        package = _Package(
            entries=names,
            entry_map={name: _NamedEntry(name) for name in names},
        )
        self.assertEqual(self._run(scope=scope, package=package), 0)
        reversed_package = _Package(
            entries=tuple(reversed(names)),
            entry_map={name: _NamedEntry(name) for name in names},
        )
        with self.assertRaisesRegex(ValueError, "required-entry sequence"):
            self._run(scope=scope, package=reversed_package)

    def test_tangent_and_cotangent_topology_are_packed_and_value_shaped(self):
        scope = _scope()
        tangent_fixture = _fixture(scope)
        tangent = tangent_fixture["entries"]["synthetic_scalar_objective"][
            "product_inputs"
        ]["jvp"]["tangent"]
        tangent.update({"value": 1.0, "shape": []})
        with self.assertRaisesRegex(ValueError, "tangent topology"):
            self._run(scope=scope, fixture=tangent_fixture)

        cotangent_fixture = _fixture(scope)
        cotangent = cotangent_fixture["entries"]["synthetic_scalar_objective"][
            "product_inputs"
        ]["vjp"]["cotangent"]
        cotangent.update({"value": [1.0, 1.0], "shape": ["N"]})
        with self.assertRaisesRegex(ValueError, "cotangent topology"):
            self._run(scope=scope, fixture=cotangent_fixture)

    def test_product_dtype_mismatch_is_rejected(self):
        with self.assertRaisesRegex(TypeError, "jvp dtype"):
            self._run(package=_Package(entry=_Float32JVPEntry()))

    def test_declared_jvp_vjp_topologies_are_not_self_selected(self):
        jvp_fixture = _fixture()
        jvp_fixture["entries"]["synthetic_scalar_objective"][
            "expected_products"
        ]["jvp"]["shape"] = ["N"]
        with self.assertRaisesRegex(ValueError, "jvp expected topology"):
            self._run(fixture=jvp_fixture)

        vjp_fixture = _fixture()
        vjp_fixture["entries"]["synthetic_scalar_objective"][
            "expected_products"
        ]["vjp"]["shape"] = []
        with self.assertRaisesRegex(ValueError, "vjp expected topology"):
            self._run(fixture=vjp_fixture)

    def test_legacy_scope_is_not_reinterpreted_by_route_open_entrypoint(self):
        with patch.object(
            SANITY,
            "distribution_version",
            return_value=SANITY.EXPECTED_JSONSCHEMA_VERSION,
        ):
            with self.assertRaisesRegex(ValueError, "adct-package-scope-v0.4"):
                SANITY._load_scope(TEMPLATE / "PACKAGE_SCOPE.example.json")

    def test_missing_scope_policy_or_declaration_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix="adct-route-v04-missing-") as raw_root:
            root = Path(raw_root)
            with patch.object(
                SANITY,
                "distribution_version",
                return_value=SANITY.EXPECTED_JSONSCHEMA_VERSION,
            ):
                with self.assertRaises(FileNotFoundError):
                    SANITY._load_scope(root / "PACKAGE_SCOPE.json")
            with self.assertRaises(FileNotFoundError):
                SANITY._load_route_contracts(
                    _scope(),
                    root / "ROUTE_POLICY.json",
                    root / "ROUTE_DECLARATION.json",
                )

    def test_product_method_shape_dtype_and_finite_negatives(self):
        controls = (
            (_NoJVPEntry(), "jvp"),
            (_NoVJPEntry(), "vjp"),
            (_WrongJVPEntry(), "jvp shape"),
            (_WrongVJPEntry(), "vjp shape"),
            (_NonFiniteEntry(), "non-finite"),
        )
        for entry, expected in controls:
            with self.subTest(entry=type(entry).__name__):
                with self.assertRaisesRegex((TypeError, ValueError), expected):
                    self._run(package=_Package(entry=entry))

    def test_fixture_and_declaration_identity_negatives(self):
        scope = _scope()
        fixture = _fixture(scope)
        fixture["entries"]["synthetic_scalar_objective"][
            "required_products"
        ] = ["value", "gradient", "jvp"]
        with self.assertRaisesRegex(ValueError, "product"):
            self._run(scope=scope, fixture=fixture)

        declaration = _declaration(scope)
        declaration["declarations"] = []
        with self.assertRaisesRegex(ValueError, "route contract"):
            self._run(scope=scope, declaration=declaration)

    def test_candidate_failure_propagates_without_alternate_route(self):
        package = _Package(entry=_FailingEntry())
        with self.assertRaisesRegex(RuntimeError, "synthetic candidate failure"):
            self._run(package=package)
        self.assertEqual(package.alternate_calls, 0)

    def test_second_order_stops_before_candidate_import_or_call(self):
        for product in ("hvp", "hessian"):
            with self.subTest(product=product):
                scope = _scope()
                entry = scope["required_entries"][0]
                entry["additional_required_derivatives"].append(
                    {
                        "product": product,
                        "workflow_id": "fit-synthetic-model",
                        "rationale": "Synthetic pending-control consumer.",
                    }
                )
                entry["required_products"].append(product)
                policy = _policy(scope)
                declaration = _declaration(scope)
                fixture = _fixture(scope)
                with patch.object(
                    SANITY, "_load_scope", return_value=scope
                ), patch.object(
                    SANITY,
                    "_load_route_contracts",
                    return_value=(policy, declaration),
                ), patch.object(
                    SANITY, "_load_fixture", return_value=fixture
                ), patch.object(
                    SANITY, "_load_module"
                ) as load_spy:
                    with self.assertRaisesRegex(
                        RuntimeError, "^second_order_adapter_pending$"
                    ):
                        SANITY.run(
                            "candidate_pkg",
                            False,
                            Path("fixture"),
                            Path("scope"),
                            Path("policy"),
                            Path("declaration"),
                        )
                    load_spy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
