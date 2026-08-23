"""Route-open v1.0 contract controls derived from accepted convergence."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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


class VersionAndDocumentationControls(unittest.TestCase):
    def test_v04_bytes_and_existing_author_dispatch_are_unchanged(self):
        protected = (
            "templates/adct-task-repo/route-open-v0.4",
            "skills/adct-package-author/SKILL.md",
            "skills/adct-package-author/references/route-open-v0.4.md",
        )
        result = subprocess.run(
            ["git", "diff", "--quiet", "42958fc95731bf6d169f5dacc3c2b76881f2676a", "--", *protected],
            cwd=REPOSITORY,
            check=False,
        )
        self.assertEqual(result.returncode, 0)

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
            "SKILL.md": "19f4ab0ed415441b8a22b22e127fe4147d133cddfac1b569ce573172f5c133c6",
            "references/contracts.md": "3392e070a13b182cd497c33e7df71a8fa2d0d19cc075c4543dd8d2a834ec095f",
            "agents/openai.yaml": "e7990e48d3482132ab6ad8f02d3a8375bece28647ee002597e88d2a926221042",
        }
        root = REPOSITORY / "skills/adct-candidate-pipeline"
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

    def test_strict_v1_json_rejects_duplicate_and_nonfinite_values(self):
        for module in (SCOPE, ROUTE, ISSUANCE, LEDGER, HANDOFF):
            with self.subTest(module=module.__name__):
                with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                    module.loads_json('{"x":1,"x":2}', "synthetic")
                with self.assertRaisesRegex(ValueError, "non-finite JSON constant"):
                    module.loads_json('{"x":NaN}', "synthetic")


class IssuanceAndCandidateProvenanceControls(unittest.TestCase):
    def test_review_authorized_freeze_then_ready_chain_is_exact(self):
        with tempfile.TemporaryDirectory(prefix="adct-v1-issuance-") as raw:
            fixture = ISSUANCE.build_self_test_fixture(Path(raw) / "task")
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
