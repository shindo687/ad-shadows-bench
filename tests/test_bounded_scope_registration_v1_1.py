"""Focused executable RED/GREEN controls for bounded registration v1.1."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).parents[1]
CONTRACT = REPOSITORY / "docs/BOUNDED_SCOPE_REGISTRATION_V1_1.md"
CLASSIFIER_PATH = REPOSITORY / "tools/classify_bounded_registration_v1_1.py"
FIXTURE_PATH = REPOSITORY / "tests/fixtures/bounded-registration-v1-1/decision-cases.json"
REVIEWER_SKILL = REPOSITORY / "archive/skills/adct-registration-reviewer/SKILL.md"
EXAMINER_SKILL = (
    REPOSITORY / "archive/skills/adct-lean-release-examiner-v1-1/SKILL.md"
)
ORCHESTRATOR_SKILL = (
    REPOSITORY
    / "archive/skills/adct-bounded-release-orchestrator-v1-1/SKILL.md"
)
CANDIDATE_SKILL = (
    REPOSITORY / "archive/skills/adct-candidate-pipeline-v1-1/SKILL.md"
)
PRESSURE_EVIDENCE = (
    REPOSITORY / "evidence/probes/2026-08-26-adct-v1-1-thin-contract-red.md"
)


def _load_classifier():
    spec = importlib.util.spec_from_file_location(
        "_bounded_scope_registration_v1_1_classifier", CLASSIFIER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load bounded registration v1.1 classifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cases() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _receipt_bytes(receipt: dict, *, indent: int | None = None) -> bytes:
    return json.dumps(
        receipt,
        indent=indent,
        sort_keys=True,
        separators=(",", ":") if indent is None else None,
    ).encode("utf-8")


class BoundedRegistrationV11Contract(unittest.TestCase):
    def test_v11_guidance_is_bound_to_real_kwant_phonopy_and_receipt_reds(self):
        evidence = PRESSURE_EVIDENCE.read_text(encoding="utf-8").lower()
        for required in (
            "d6853d8499ecbc61d990b662256be05020dba848",
            "f10c8e3f8297c50eab75195c06573376867a0a38",
            "task semantics did not freeze executable python signatures",
            "17b3237e1c5e57993cbc5c2b8bacc27de7f26180",
            "babd70cf4996861d60a444d875fe6361c9f72a2d",
            "7*3*3",
            "scope_status=draft",
            "task_examiner_tuple_sha256",
            "candidate_tuple_sha256",
            "no generic host-science classifier",
        ):
            with self.subTest(required=required):
                self.assertIn(required, evidence)

    def test_v11_uses_separate_minimal_successor_skills(self):
        for path in (ORCHESTRATOR_SKILL, CANDIDATE_SKILL, EXAMINER_SKILL):
            with self.subTest(skill=path.parent.name):
                self.assertTrue(path.is_file())
                source = path.read_text(encoding="utf-8")
                self.assertIn(f"name: {path.parent.name}", source)
                self.assertLessEqual(len(source.split()), 700)
        for path in (ORCHESTRATOR_SKILL, EXAMINER_SKILL):
            with self.subTest(self_contained=path.parent.name):
                self.assertEqual({item.name for item in path.parent.iterdir()}, {"SKILL.md"})

    def test_v11_freezes_a_thin_executable_consumer_contract(self):
        contract = " ".join(CONTRACT.read_text(encoding="utf-8").split()).lower()
        orchestrator = " ".join(
            ORCHESTRATOR_SKILL.read_text(encoding="utf-8").split()
        ).lower()
        candidate = " ".join(
            CANDIDATE_SKILL.read_text(encoding="utf-8").split()
        ).lower()
        examiner = " ".join(
            EXAMINER_SKILL.read_text(encoding="utf-8").split()
        ).lower()

        for text in (contract, orchestrator):
            for required in (
                "task-owned executable consumer harness",
                "entry ids",
                "required products",
                "wrt order",
                "output shape/dtype",
                "public error categories",
                "protocol presence alone is insufficient",
                "clean baseline",
                "expected finding code",
                "recompute the numeric predicate",
            ):
                with self.subTest(surface="task", required=required):
                    self.assertIn(required, text)

        for required in (
            "final artifact",
            "actual calls",
            "task-owned executable consumer harness",
            "uniform python facade",
            "primary-ecosystem research api",
        ):
            with self.subTest(surface="candidate", required=required):
                self.assertIn(required, candidate)

        self.assertIn("reuse the task-owned executable consumer contract", examiner)
        self.assertIn("does not redefine the public api", examiner)

    def test_v11_prepared_cardinality_and_task_intake_are_not_fixture_bound(self):
        contract = " ".join(CONTRACT.read_text(encoding="utf-8").split()).lower()
        orchestrator = " ".join(
            ORCHESTRATOR_SKILL.read_text(encoding="utf-8").split()
        ).lower()
        candidate = " ".join(
            CANDIDATE_SKILL.read_text(encoding="utf-8").split()
        ).lower()

        for text in (contract, orchestrator):
            for required in (
                "fixed within one prepared state",
                "may vary across prepared states",
                "public fixture is one legal instance",
                "scientific invariant",
                "shape, dtype, topology, and mapping consistency",
            ):
                with self.subTest(surface="task", required=required):
                    self.assertIn(required, text)

        for required in (
            "`scope_frozen=true`",
            "`task_ready=true`",
            "`candidate_may_start=true`",
            "draft author commit",
            "reject intake",
        ):
            with self.subTest(surface="candidate", required=required):
                self.assertIn(required, candidate)

    def test_v11_orchestrator_runs_candidate_and_examiner_phase_a_in_parallel(self):
        source = ORCHESTRATOR_SKILL.read_text(encoding="utf-8")
        self.assertIn("## v1.1 workflow", source)
        successor = source.split("## v1.1 workflow", 1)[1]
        for required in (
            "adct-candidate-pipeline-v1-1",
            "adct-lean-release-examiner-v1-1",
            "prepare_and_calibrate",
            "qualify_candidate",
            "in parallel",
            "utility",
            "non-gating",
            "Registration Reviewer",
            "Editor",
        ):
            self.assertIn(required, successor)
        self.assertNotIn("speedup > 1", successor)
        self.assertTrue(CANDIDATE_SKILL.is_file())

    def test_v11_examiner_has_candidate_free_phase_a_and_joined_phase_b(self):
        examiner = " ".join(EXAMINER_SKILL.read_text(encoding="utf-8").split())
        for required in (
            "`prepare_and_calibrate`",
            "candidate-free phase a",
            "does not require candidate",
            "`qualify_candidate`",
            "engineering `accept`",
            "calibration `pass`",
            "same calibrated examiner",
        ):
            self.assertIn(required, examiner.lower())
        normalized = examiner.lower()
        self.assertIn("phase a receipt binds `task_examiner_tuple_sha256`", normalized)
        self.assertIn("phase b receipt binds `candidate_tuple_sha256`", normalized)
        self.assertIn("calibration receipt digest", normalized)
        self.assertNotIn("both receipts bind `candidate_tuple_sha256`", normalized)

    def test_additive_contract_and_role_boundaries_are_explicit(self):
        contract = " ".join(CONTRACT.read_text(encoding="utf-8").split()).lower()
        reviewer = " ".join(REVIEWER_SKILL.read_text(encoding="utf-8").split()).lower()
        for text in (contract, reviewer):
            self.assertIn("v1.1", text)
            self.assertIn("additive", text)
            self.assertIn("correctness", text)
            self.assertIn("utility", text)
            self.assertIn("claim boundary", text)
        for required in (
            "does not modify v1",
            "no universal per-interface speed threshold",
            "efficiency",
            "comparative metric",
            "one registration reviewer",
            "editor reruns nothing",
            "append-only",
            "fewer than ten",
            "speedup <= 1",
        ):
            self.assertIn(required, contract)

        reviewer_source = REVIEWER_SKILL.read_text(encoding="utf-8")
        self.assertEqual(
            {path.name for path in REVIEWER_SKILL.parent.iterdir()}, {"SKILL.md"}
        )
        self.assertLessEqual(len(reviewer_source.split()), 300)
        self.assertIn("orchestrator-search-contract-v1.md", reviewer_source)

        examiner = " ".join(EXAMINER_SKILL.read_text(encoding="utf-8").split()).lower()
        self.assertIn("phase a receipt binds `task_examiner_tuple_sha256`", examiner)
        self.assertIn("phase b receipt binds `candidate_tuple_sha256`", examiner)
        self.assertIn("one registration reviewer", examiner)
        self.assertIn("independent editor", examiner)

    def test_decisions_separate_nonpositive_utility_from_core_registration(self):
        classifier = _load_classifier()
        result = classifier.classify(_cases()["kwant_core_pass_slow_utility"])
        self.assertEqual(result["verdict"], "ACCEPT")
        utility = result["claim_boundary"]["utility"]
        self.assertEqual(utility["status"], "non_positive")
        self.assertFalse(utility["positive_claim_supported"])
        self.assertEqual(set(result["sections"]), {"core_evidence_binding", "claim_boundary"})

    def test_core_blockers_reject_even_when_utility_is_positive(self):
        classifier = _load_classifier()
        result = classifier.classify(_cases()["pycalphad_core_blocker"])
        self.assertEqual(result["verdict"], "REJECT")
        self.assertTrue(result["core_evidence_binding"]["blockers"])
        self.assertEqual(result["claim_boundary"]["utility"]["status"], "positive")

        missing_review_receipt = json.loads(
            json.dumps(_cases()["pycalphad_core_blocker"])
        )
        missing_review_receipt["utility"].pop("utility_review_receipt_sha256")
        utility = classifier.classify(missing_review_receipt)["claim_boundary"][
            "utility"
        ]
        self.assertEqual(utility["status"], "incomplete")
        self.assertFalse(utility["positive_claim_supported"])

    def test_insufficient_and_incomplete_utility_are_visible_but_nonblocking(self):
        classifier = _load_classifier()
        for name, status in (("fewer_than_ten", "insufficient"), ("incomplete", "incomplete")):
            with self.subTest(name=name):
                result = classifier.classify(_cases()[name])
                self.assertEqual(result["verdict"], "ACCEPT")
                utility = result["claim_boundary"]["utility"]
                self.assertEqual(utility["status"], status)
                self.assertFalse(utility["positive_claim_supported"])

    def test_one_registration_reviewer_receipt_has_two_sections(self):
        classifier = _load_classifier()
        result = classifier.classify(_cases()["kwant_core_pass_slow_utility"])
        self.assertEqual(result["registration_reviewer_count"], 1)
        self.assertNotIn("utility", result)
        self.assertEqual(
            set(result).intersection(
                {"core_evidence_binding", "claim_boundary", "utility"}
            ),
            {"core_evidence_binding", "claim_boundary"},
        )
        self.assertNotIn("reviewer1", json.dumps(result).lower())
        self.assertNotIn("reviewer2", json.dumps(result).lower())

    def test_each_core_blocker_is_strict_and_utility_cannot_overturn_it(self):
        classifier = _load_classifier()
        base = _cases()["kwant_core_pass_slow_utility"]
        blocker_values = {
            "problem_task_binding": "fail",
            "candidate_artifact": {"exact_identity": True, "available": False},
            "install_import": "fail",
            "task_pinned_host_semantics": "fail",
            "engineering_review": "MUST_FIX",
            "examiner_correctness": "FAIL",
            "exported_interface_set": "mismatch",
            "license_provenance": "fail",
            "canonical_claim_binding": "fail",
        }
        for field, value in blocker_values.items():
            with self.subTest(field=field):
                decision = json.loads(json.dumps(base))
                decision["core"][field] = value
                result = classifier.classify(decision)
                self.assertEqual(result["verdict"], "REJECT")
                self.assertTrue(result["core_evidence_binding"]["blockers"])
                self.assertEqual(result["claim_boundary"]["utility"]["status"], "non_positive")

        for field, noncanonical in (
            ("engineering_review", "accept"),
            ("examiner_correctness", "pass"),
        ):
            with self.subTest(field=field, noncanonical=noncanonical):
                decision = json.loads(json.dumps(base))
                decision["core"][field] = noncanonical
                self.assertEqual(classifier.classify(decision)["verdict"], "REJECT")

    def test_absent_utility_is_explicit_and_non_gating(self):
        classifier = _load_classifier()
        decision = json.loads(json.dumps(_cases()["kwant_core_pass_slow_utility"]))
        decision.pop("utility")
        result = classifier.classify(decision)
        self.assertEqual(result["verdict"], "ACCEPT")
        utility = result["claim_boundary"]["utility"]
        self.assertEqual(utility["status"], "absent")
        self.assertFalse(utility["positive_claim_supported"])

    def test_malformed_utility_rows_remain_visible(self):
        classifier = _load_classifier()
        decision = json.loads(json.dumps(_cases()["fewer_than_ten"]))
        decision["utility"]["complete"] = True
        decision["utility"]["workflows"].append({"speedup": 0.5})
        result = classifier.classify(decision)
        utility = result["claim_boundary"]["utility"]
        self.assertEqual(utility["status"], "incomplete")
        self.assertEqual(utility["workflow_count"], 4)
        self.assertEqual(len(utility["workflow_results"]), 4)
        self.assertFalse(utility["positive_claim_supported"])

    def test_receipt_bindings_and_role_fields_are_strict(self):
        classifier = _load_classifier()
        base = _cases()["kwant_core_pass_slow_utility"]
        for mutate in (
            lambda decision: decision.update({"reviewer2": {"verdict": "ACCEPT"}}),
            lambda decision: decision.__setitem__("registration_reviewer_count", True),
            lambda decision: decision["core"].update({"extra_receipt": "x"}),
        ):
            with self.subTest(mutate=mutate):
                decision = json.loads(json.dumps(base))
                mutate(decision)
                with self.assertRaises(ValueError):
                    classifier.classify(decision)

        mismatch = json.loads(json.dumps(base))
        mismatch["core"]["receipt_bindings"][
            "examiner_candidate_tuple_sha256"
        ] = "b" * 64
        result = classifier.classify(mismatch)
        self.assertEqual(result["verdict"], "REJECT")
        self.assertTrue(result["core_evidence_binding"]["blockers"])

    def test_phase_b_is_bound_to_the_exact_phase_a_calibration_authority(self):
        classifier = _load_classifier()
        base = _cases()["kwant_core_pass_slow_utility"]
        bindings = base["core"]["receipt_bindings"]
        for required in (
            "phase_a_task_examiner_tuple_sha256",
            "phase_b_task_examiner_tuple_sha256",
            "phase_a_calibration_receipt_sha256",
            "phase_b_calibration_receipt_sha256",
        ):
            self.assertIn(required, bindings)

        for field in (
            "phase_b_task_examiner_tuple_sha256",
            "phase_b_calibration_receipt_sha256",
        ):
            with self.subTest(field=field):
                decision = json.loads(json.dumps(base))
                decision["core"]["receipt_bindings"][field] = "0" * 64
                result = classifier.classify(decision)
                self.assertEqual(result["verdict"], "REJECT")
                self.assertTrue(result["core_evidence_binding"]["blockers"])

    def test_invalid_boolean_and_nonpositive_speedup_stay_nonpositive_or_incomplete(self):
        classifier = _load_classifier()
        decision = json.loads(json.dumps(_cases()["pycalphad_core_blocker"]))
        decision["utility"]["complete"] = "false"
        decision["utility"]["workflows"][0]["speedup"] = 0
        decision["utility"]["workflows"][0]["no_ad_median_seconds"] = 0
        result = classifier.classify(decision)
        utility = result["claim_boundary"]["utility"]
        self.assertEqual(utility["status"], "incomplete")
        self.assertIn("pycalphad-wf-01", utility["non_positive_workflow_ids"])
        self.assertEqual(
            utility["workflow_results"][0]["no_ad_median_seconds"], 0
        )
        with self.assertRaises(ValueError):
            classifier._parse_float("1e400")
        with tempfile.TemporaryDirectory() as temporary:
            overflow = Path(temporary) / "overflow.json"
            overflow.write_text('{"value":1e400}', encoding="utf-8")
            with self.assertRaises(ValueError):
                classifier.load_json_strict(overflow)

    def test_independent_editor_registers_core_without_positive_utility(self):
        classifier = _load_classifier()
        reviewer = classifier.classify(
            _cases()["kwant_core_pass_slow_utility"]
        )
        reviewer_bytes = _receipt_bytes(reviewer)
        reviewer_digest = hashlib.sha256(reviewer_bytes).hexdigest()
        record = classifier.editor_register(
            reviewer_bytes, "bounded-example-0001", reviewer_digest
        )
        self.assertEqual(record["registration_state"], "registered")
        self.assertEqual(
            record["schema_version"],
            "adct-bounded-registration-v1.1-editor-record",
        )
        self.assertFalse(record["claims"]["positive_utility_claim"])
        self.assertEqual(record["claims"]["utility_status"], "non_positive")
        self.assertEqual(
            record["editor_operation"],
            "closed_receipt_validation_only_no_rerun",
        )
        self.assertEqual(
            record["registration_reviewer_receipt_sha256"],
            reviewer_digest,
        )

        rejected = classifier.classify(_cases()["pycalphad_core_blocker"])
        rejected_bytes = _receipt_bytes(rejected)
        with self.assertRaises(ValueError):
            classifier.editor_register(
                rejected_bytes,
                "bounded-example-0002",
                hashlib.sha256(rejected_bytes).hexdigest(),
            )

        for mutate in (
            lambda receipt: receipt["claim_boundary"].update(
                {"registration_claim": "all host behavior"}
            ),
            lambda receipt: receipt["claim_boundary"]["utility"].update(
                {"status": "positive", "positive_claim_supported": True}
            ),
        ):
            with self.subTest(mutate=mutate):
                tampered = json.loads(json.dumps(reviewer))
                mutate(tampered)
                tampered_bytes = _receipt_bytes(tampered)
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    classifier.editor_register(
                        tampered_bytes, "bounded-example-tampered", reviewer_digest
                    )

        reformatted_bytes = _receipt_bytes(reviewer, indent=2)
        self.assertNotEqual(reformatted_bytes, reviewer_bytes)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            classifier.editor_register(
                reformatted_bytes, "bounded-example-reformatted", reviewer_digest
            )

        contradictory = json.loads(json.dumps(reviewer))
        contradictory["claim_boundary"]["utility"].update(
            {
                "status": "positive",
                "positive_claim_supported": True,
                "utility_review": "ACCEPT",
            }
        )
        contradictory_bytes = _receipt_bytes(contradictory)
        with self.assertRaisesRegex(ValueError, "claim boundary"):
            classifier.editor_register(
                contradictory_bytes,
                "bounded-example-contradictory",
                hashlib.sha256(contradictory_bytes).hexdigest(),
            )

        with tempfile.TemporaryDirectory() as temporary:
            receipt_path = Path(temporary) / "reviewer.json"
            receipt_path.write_bytes(reviewer_bytes)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(CLASSIFIER_PATH),
                    str(receipt_path),
                    "--editor-registration-id",
                    "bounded-example-0003",
                    "--reviewer-receipt-sha256",
                    reviewer_digest,
                ],
                cwd=REPOSITORY,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["registration_state"], "registered")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
