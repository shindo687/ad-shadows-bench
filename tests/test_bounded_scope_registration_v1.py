"""Focused contracts for the additive bounded-scope release path."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import unittest

from jsonschema import Draft202012Validator, FormatChecker


REPOSITORY = Path(__file__).parents[1]
BASELINE = "dcd8508bd06af4fc5763a499a6f1efb040cede23"
CONTRACT = REPOSITORY / "docs/BOUNDED_SCOPE_REGISTRATION_V1.md"
TEMPLATE = REPOSITORY / "templates/bounded-scope-registration-v1"
SCHEMA_PATH = TEMPLATE / "release-scope-registration-v1.schema.json"
EXAMPLE_PATH = TEMPLATE / "RELEASE_SCOPE.json"
RELEASE_SKILL = REPOSITORY / "skills/adct-bounded-release-orchestrator/SKILL.md"
EXAMINER_SKILL = REPOSITORY / "skills/adct-lean-release-examiner/SKILL.md"


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _example() -> dict:
    return json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))


def _validation_errors(record: dict) -> list:
    return list(
        Draft202012Validator(
            _schema(), format_checker=FormatChecker()
        ).iter_errors(record)
    )


class FrozenLegacySurfaces(unittest.TestCase):
    def test_existing_adct_skills_are_byte_identical_to_parent(self):
        protected = (
            "skills/adct-package-author",
            "skills/adct-candidate-pipeline",
            "skills/adct-examiner-orchestrator",
        )
        result = subprocess.run(
            ["git", "diff", "--quiet", BASELINE, "--", *protected],
            cwd=REPOSITORY,
            check=False,
        )
        self.assertEqual(result.returncode, 0)

    def test_route_open_and_web_benchmark_are_unchanged(self):
        protected = (
            "templates/adct-task-repo/route-open-v0.4",
            "templates/adct-task-repo/route-open-v1.0",
            "web-benchmark",
        )
        result = subprocess.run(
            ["git", "diff", "--quiet", BASELINE, "--", *protected],
            cwd=REPOSITORY,
            check=False,
        )
        self.assertEqual(result.returncode, 0)


class BoundedSkillContracts(unittest.TestCase):
    def test_new_skills_are_minimal_and_self_contained(self):
        expected = {
            RELEASE_SKILL.parent: {"SKILL.md"},
            EXAMINER_SKILL.parent: {"SKILL.md"},
        }
        for directory, names in expected.items():
            with self.subTest(directory=directory.name):
                self.assertEqual({path.name for path in directory.iterdir()}, names)
                skill = (directory / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"name: {directory.name}", skill)
                self.assertIn("description: Use when", skill)
                self.assertLessEqual(len(skill.split()), 700)

    def test_release_orchestrator_closes_scope_candidate_and_benchmark_handoffs(self):
        text = _normalized(RELEASE_SKILL)
        for required in (
            "candidate-independent",
            "collaborator workflow",
            "workflow author",
            "explore",
            "prototype",
            "scope freeze",
            "one final candidate artifact",
            "public ci",
            "at least ten",
            "speedup > 1",
            "fresh engineering reviewer",
            "protected tests",
            "editor/register",
            "fail closed",
            "release_scope itself is the lean frozen task",
            "upstream strict task is optional",
            "seven warmed paired repetitions",
            "raw-sample",
            "parallel",
            "not a prerequisite to scope freeze",
            "candidate construction may start",
            "freeze the candidate-independent workflow pool",
            "do not invalidate scope",
            "needed interface or semantic change",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_lean_examiner_closes_every_interface_and_calibration(self):
        text = _normalized(EXAMINER_SKILL)
        for required in (
            "protected ci",
            "every exported ad interface",
            "value",
            "derivative",
            "output topology",
            "domain",
            "artifact",
            "workflow",
            "scientific consumption case",
            "full workflow or direct capability case",
            "correct control",
            "nop/no-ad",
            "exactly three targeted mutants",
            "candidate author",
            "private receipt",
            "sanitized public receipt",
            "register-ready",
            "fail closed",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_new_skills_do_not_rebind_strict_skill_state(self):
        combined = _normalized(RELEASE_SKILL) + " " + _normalized(EXAMINER_SKILL)
        self.assertIn("additive", combined)
        self.assertIn("does not replace", combined)
        self.assertIn("full-package qualification", combined)
        for forbidden in (
            "import state-contract.json",
            "update state-contract.json",
            "reuse the mutable state",
        ):
            self.assertNotIn(forbidden, combined)


class ReleaseScopeMachineContract(unittest.TestCase):
    def test_template_folder_is_compact_and_example_validates(self):
        self.assertEqual(
            {path.name for path in TEMPLATE.iterdir()},
            {"release-scope-registration-v1.schema.json", "RELEASE_SCOPE.json"},
        )
        schema = _schema()
        Draft202012Validator.check_schema(schema)
        self.assertEqual(_validation_errors(_example()), [])

    def test_scope_freeze_is_a_valid_fail_closed_release_scope_projection(self):
        registered = _example()
        frozen = {
            key: deepcopy(registered[key])
            for key in (
                "schema_version",
                "record_kind",
                "declared_scope",
                "scope_definition_source_identity",
                "claims",
            )
        }
        frozen["registration_state"] = "scope_frozen"
        self.assertEqual(_validation_errors(frozen), [])

        frozen["candidate_identity"] = deepcopy(registered["candidate_identity"])
        self.assertTrue(_validation_errors(frozen))

        pool_at_scope_freeze = deepcopy(frozen)
        pool_at_scope_freeze.pop("candidate_identity")
        pool_at_scope_freeze["workflow_pool_identity"] = deepcopy(
            registered["workflow_pool_identity"]
        )
        self.assertTrue(_validation_errors(pool_at_scope_freeze))

        missing_registered_pool = deepcopy(registered)
        missing_registered_pool.pop("workflow_pool_identity")
        self.assertTrue(_validation_errors(missing_registered_pool))

    def test_scope_freeze_has_complete_interface_semantics_and_lightweight_seeds(self):
        scope = _example()["declared_scope"]
        evidence = scope["scope_selection_evidence"]
        self.assertEqual(
            set(evidence),
            {
                "host_api_semantic_audit_ref",
                "independent_oracle_domain_topology_ref",
                "implementation_feasibility_ref",
                "scientific_consumption_seeds",
            },
        )
        seeds = evidence["scientific_consumption_seeds"]
        seed_ids = {seed["seed_id"] for seed in seeds}
        self.assertTrue(seed_ids)
        self.assertTrue(any(seed["kind"] != "workflow" for seed in seeds))

        for interface in scope["exported_ad_interfaces"]:
            self.assertTrue(
                {
                    "value_semantics",
                    "derivative_semantics",
                    "domain_semantics",
                    "output_topology",
                    "scientific_consumption_seed_ids",
                }.issubset(interface)
            )
            self.assertTrue(set(interface["scientific_consumption_seed_ids"]) <= seed_ids)

        missing_semantics = _example()
        missing_semantics["declared_scope"]["exported_ad_interfaces"][0].pop(
            "domain_semantics"
        )
        self.assertTrue(_validation_errors(missing_semantics))

        missing_seeds = _example()
        missing_seeds["declared_scope"]["scope_selection_evidence"].pop(
            "scientific_consumption_seeds"
        )
        self.assertTrue(_validation_errors(missing_seeds))

    def test_scope_source_is_mandatory_and_strict_task_is_optional(self):
        record = _example()
        self.assertNotIn("upstream_task_identity", record)
        source = record["scope_definition_source_identity"]
        self.assertEqual(
            set(source),
            {"repository", "commit", "tree", "declared_scope_sha256"},
        )

        with_task = deepcopy(record)
        with_task["upstream_task_identity"] = {
            "source": {
                "repository": "https://example.invalid/optional-strict-task.git",
                "commit": "0123401234012340123401234012340123401234",
                "tree": "1234512345123451234512345123451234512345",
            },
            "task_scope_sha256": "a" * 64,
        }
        self.assertEqual(_validation_errors(with_task), [])

        missing_source = deepcopy(record)
        missing_source.pop("scope_definition_source_identity")
        self.assertTrue(_validation_errors(missing_source))

    def test_registration_is_open_ended_not_coupled_to_campaign_size(self):
        record = _example()
        benchmark = record["benchmark_evidence"]
        self.assertNotIn("campaign_package_target", benchmark)
        self.assertNotIn("release_package_ordinal", benchmark)
        properties = _schema()["$defs"]["benchmark_evidence"]["properties"]
        self.assertNotIn("campaign_package_target", properties)
        self.assertNotIn("release_package_ordinal", properties)

    def test_example_has_exact_interface_equality_and_campaign_gate(self):
        record = _example()
        canonical_scope = json.dumps(
            record["declared_scope"],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(
            record["scope_definition_source_identity"]["declared_scope_sha256"],
            hashlib.sha256(canonical_scope).hexdigest(),
        )
        self.assertRegex(
            record["examiner_evidence"]["private_receipt_sha256"],
            r"^[0-9a-f]{64}$",
        )
        declared = {
            item["interface_id"]
            for item in record["declared_scope"]["exported_ad_interfaces"]
        }
        examined = {
            item["interface_id"]
            for item in record["examiner_evidence"]["interface_results"]
        }
        self.assertEqual(declared, examined)
        self.assertTrue(
            all(
                item["scientific_consumption"] == "pass"
                for item in record["examiner_evidence"]["interface_results"]
            )
        )

        workflows = record["benchmark_evidence"]["paired_workflows"]
        workflow_ids = [item["workflow_id"] for item in workflows]
        self.assertGreaterEqual(len(workflows), 10)
        self.assertEqual(len(workflow_ids), len(set(workflow_ids)))
        for workflow in workflows:
            self.assertEqual(workflow["scientific_equivalence"], "pass")
            policy = workflow["measurement_policy"]
            self.assertEqual(policy["warmup"], "both_arms_before_measurement")
            self.assertGreaterEqual(policy["paired_repetitions"], 7)
            self.assertEqual(policy["aggregation"], "median")
            samples = workflow["paired_samples_seconds"]
            self.assertEqual(len(samples), policy["paired_repetitions"])
            ad_samples = [pair[0] for pair in samples]
            no_ad_samples = [pair[1] for pair in samples]
            self.assertTrue(
                math.isclose(
                    workflow["ad_median_seconds"], statistics.median(ad_samples)
                )
            )
            self.assertTrue(
                math.isclose(
                    workflow["no_ad_median_seconds"],
                    statistics.median(no_ad_samples),
                )
            )
            self.assertGreater(workflow["speedup"], 1)
            self.assertTrue(
                math.isclose(
                    workflow["speedup"],
                    workflow["no_ad_median_seconds"]
                    / workflow["ad_median_seconds"],
                    rel_tol=1e-12,
                )
            )

    def test_schema_fails_closed_on_campaign_examiner_and_claim_mutations(self):
        mutations = {}

        nine_workflows = _example()
        nine_workflows["benchmark_evidence"]["paired_workflows"].pop()
        mutations["nine workflows"] = nine_workflows

        unit_speedup = _example()
        unit_speedup["benchmark_evidence"]["paired_workflows"][0]["speedup"] = 1
        mutations["speedup equal to one"] = unit_speedup

        six_repetitions = _example()
        six_repetitions["benchmark_evidence"]["paired_workflows"][0][
            "measurement_policy"
        ]["paired_repetitions"] = 6
        mutations["six repetition policy"] = six_repetitions

        six_samples = _example()
        six_samples["benchmark_evidence"]["paired_workflows"][0][
            "paired_samples_seconds"
        ].pop()
        mutations["six paired samples"] = six_samples

        no_sample_evidence = _example()
        no_sample_evidence["benchmark_evidence"]["paired_workflows"][0].pop(
            "paired_samples_seconds"
        )
        mutations["missing raw timing evidence"] = no_sample_evidence

        incomplete_interface = _example()
        incomplete_interface["examiner_evidence"]["interface_results"][0].pop(
            "output_topology"
        )
        mutations["missing examiner category"] = incomplete_interface

        missing_consumption_case = _example()
        missing_consumption_case["examiner_evidence"]["interface_results"][0].pop(
            "scientific_consumption"
        )
        mutations["missing scientific consumption case"] = missing_consumption_case

        missing_private_receipt = _example()
        missing_private_receipt["examiner_evidence"].pop("private_receipt_sha256")
        mutations["missing private receipt identity"] = missing_private_receipt

        four_mutants = _example()
        four_mutants["examiner_evidence"]["calibration"]["targeted_mutants"].append(
            deepcopy(
                four_mutants["examiner_evidence"]["calibration"][
                    "targeted_mutants"
                ][0]
            )
        )
        four_mutants["examiner_evidence"]["calibration"]["targeted_mutants"][-1][
            "mutant_id"
        ] = "mutant-four"
        mutations["four mutants"] = four_mutants

        full_claim = _example()
        full_claim["claims"]["full_host_coverage_claimed"] = True
        mutations["full host claim"] = full_claim

        for name, record in mutations.items():
            with self.subTest(name=name):
                self.assertTrue(_validation_errors(record))

    def test_raw_sample_receipt_digest_is_valid_alternative_to_inline_samples(self):
        record = _example()
        workflow = record["benchmark_evidence"]["paired_workflows"][0]
        workflow.pop("paired_samples_seconds")
        workflow["raw_sample_receipt_sha256"] = "b" * 64
        self.assertEqual(_validation_errors(record), [])

    def test_contract_defines_fail_closed_transition_and_contributor_handoff(self):
        text = _normalized(CONTRACT)
        for required in (
            "fail-closed lifecycle",
            "exploring",
            "scope_frozen",
            "candidate_artifact_frozen",
            "public_ci_passed",
            "protected_examiner_passed",
            "benchmark_passed",
            "editor_accepted",
            "registered",
            "collaborator contribution",
            "candidate-independent",
            "does not replace",
            "no official-attempt ledger",
            "docker attestation chain",
            "open-ended",
            "release_scope itself is the lean frozen task",
            "seven warmed paired repetitions",
            "medians and speedup are recomputable",
            "parallel lanes",
            "not require ten executable workflows",
            "candidate construction may start",
            "workflow_pool_identity is forbidden",
            "workflow pool changes do not invalidate scope",
            "needed interface or semantic change",
            "scientific consumption case",
            "full workflow or direct capability case",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
