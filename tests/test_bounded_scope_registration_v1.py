"""Focused contracts for the additive bounded-scope release path."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker


REPOSITORY = Path(__file__).parents[1]
BASELINE = "dcd8508bd06af4fc5763a499a6f1efb040cede23"
CONTRACT = REPOSITORY / "docs/BOUNDED_SCOPE_REGISTRATION_V1.md"
TEMPLATE = REPOSITORY / "templates/bounded-scope-registration-v1"
SCHEMA_PATH = TEMPLATE / "release-scope-registration-v1.schema.json"
EXAMPLE_PATH = TEMPLATE / "RELEASE_SCOPE.json"
RECEIPT_MANIFEST_PATH = TEMPLATE / "PUBLIC_RECEIPTS.json"
RELEASE_SKILL = REPOSITORY / "skills/adct-bounded-release-orchestrator/SKILL.md"
EXAMINER_SKILL = REPOSITORY / "skills/adct-lean-release-examiner/SKILL.md"
VALIDATOR_PATH = REPOSITORY / "tools/verify_bounded_scope_registration_v1.py"


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _example() -> dict:
    return json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))


def _receipt_manifest() -> dict:
    return json.loads(RECEIPT_MANIFEST_PATH.read_text(encoding="utf-8"))


def _validation_errors(record: dict) -> list:
    return list(
        Draft202012Validator(
            _schema(), format_checker=FormatChecker()
        ).iter_errors(record)
    )


def _semantic_validator():
    spec = importlib.util.spec_from_file_location(
        "_bounded_scope_registration_v1_validator", VALIDATOR_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load bounded-scope semantic validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
            "parallel",
            "not a prerequisite to scope freeze",
            "candidate construction may start",
            "freeze the candidate-independent workflow pool",
            "do not invalidate scope",
            "needed interface or semantic change",
            "verify_bounded_scope_registration_v1.py",
            "candidate_tuple_sha256",
            "release_tuple_sha256",
            "--receipt-manifest",
            "materialized public receipts",
            "candidate-independent per-package lean problem repo",
            "not a workflow-minimal interface set",
            "no fixed interface count",
            "evidence-budgeted eligibility preflight",
            "budget bounds investigation, not eligibility",
            "budget exhaustion alone",
            "never `out_of_scope`",
            "all interfaces that pass",
            "workflow collaborators may start before final scope",
            "without release interface ids",
            "maps accepted workflow records to exported interface ids",
            "workflow discovery is not blocked by problem repo completion",
            "bohrium-lkm",
            "noncanonical discovery",
            "direct paper or official source",
            "minimal public host runtime probe",
            "lkm is unavailable or returns no result",
            "no query quota",
            "no new workflow schema",
            "final benchmark pool binds the frozen scope",
            "canonical https repository uri",
            "lowercase host",
            "must end in `.git`",
            "no network lookup",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertNotIn("matrixlab/lcm", text)

    def test_fresh_reviewer_must_assess_scientific_scope_adequacy(self):
        combined = _normalized(RELEASE_SKILL) + " " + _normalized(CONTRACT)
        for required in (
            "scientific scope adequacy",
            "primary scientific capability families",
            "host-wide denominator",
            "high-impact continuous",
            "aliases and facades",
            "must_expand",
            "no fixed coverage ratio",
            "no maximal coverage proof",
        ):
            with self.subTest(required=required):
                self.assertIn(required, combined)

    def test_problem_and_workflow_pool_repositories_are_distinct_before_timing(self):
        skill = _normalized(RELEASE_SKILL)
        contract = _normalized(CONTRACT)
        for text in (skill, contract):
            self.assertIn("distinct canonical repository identities", text)
            self.assertIn("before any candidate timing", text)
        for required in (
            "creates a new pool identity",
            "requires fresh pool review",
            "failed release tuple",
        ):
            self.assertIn(required, contract)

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
            "release_tuple_sha256",
            "must differ",
            "--receipt-manifest",
            "materialized public receipts",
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
            {
                "release-scope-registration-v1.schema.json",
                "RELEASE_SCOPE.json",
                "PUBLIC_RECEIPTS.json",
            },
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

        candidate_at_scope_freeze = deepcopy(frozen)
        candidate_at_scope_freeze["candidate_identity"] = deepcopy(
            registered["candidate_identity"]
        )
        self.assertTrue(_validation_errors(candidate_at_scope_freeze))

        pool_at_scope_freeze = deepcopy(frozen)
        pool_at_scope_freeze["workflow_pool_identity"] = deepcopy(
            registered["workflow_pool_identity"]
        )
        self.assertTrue(_validation_errors(pool_at_scope_freeze))

        for field in ("candidate_tuple_sha256", "release_tuple_sha256"):
            tuple_at_scope_freeze = deepcopy(frozen)
            tuple_at_scope_freeze[field] = registered[field]
            with self.subTest(field=field):
                self.assertTrue(_validation_errors(tuple_at_scope_freeze))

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
                    "api_semantic_evidence_ref",
                    "independent_oracle_evidence_ref",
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
            {
                "repository",
                "commit",
                "tree",
                "declared_scope_sha256",
                "authority_role",
            },
        )
        self.assertEqual(
            source["authority_role"], "candidate_independent_problem_repo"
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

        wrong_role = deepcopy(record)
        wrong_role["scope_definition_source_identity"]["authority_role"] = (
            "candidate_repo"
        )
        self.assertTrue(_validation_errors(wrong_role))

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
            self.assertEqual(policy["pair_order"], ["ad_seconds", "no_ad_seconds"])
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

        reversed_pair_order = _example()
        reversed_pair_order["benchmark_evidence"]["paired_workflows"][0][
            "measurement_policy"
        ]["pair_order"] = ["no_ad_seconds", "ad_seconds"]
        mutations["reversed pair ordering"] = reversed_pair_order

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

        missing_interface_evidence = _example()
        missing_interface_evidence["declared_scope"]["exported_ad_interfaces"][
            0
        ].pop("api_semantic_evidence_ref")
        mutations["missing per-interface API evidence"] = missing_interface_evidence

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

    def test_raw_sample_receipt_digest_cannot_replace_inline_registered_samples(self):
        record = _example()
        workflow = record["benchmark_evidence"]["paired_workflows"][0]
        workflow.pop("paired_samples_seconds")
        workflow["raw_sample_receipt_sha256"] = "b" * 64
        self.assertTrue(_validation_errors(record))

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
            "verify_bounded_scope_registration_v1.py",
            "duplicate json keys",
            "inline ordered paired samples",
            "[ad_seconds, no_ad_seconds]",
            "candidate_tuple_sha256",
            "release_tuple_sha256",
            "private and sanitized examiner receipt digests must differ",
            "repository canonical schema",
            "materialized public receipt manifest",
            "private examiner receipt remains digest-only",
            "sanitized receipt binds its private digest",
            "does not create multi-seal custody",
            "candidate-independent per-package lean problem repo",
            "never the candidate repository",
            "benchmark result branch",
            "not a workflow-minimal interface set",
            "no fixed interface count",
            "evidence-budgeted eligibility preflight",
            "budget bounds investigation, not eligibility",
            "budget exhaustion alone",
            "never `out_of_scope`",
            "all interfaces that pass",
            "concise reasons",
            "no maximal coverage proof",
            "workflow collaborators may start before final scope",
            "without release interface ids",
            "maps accepted workflow records to exported interface ids",
            "workflow discovery is not blocked by problem repo completion",
            "bohrium-lkm",
            "noncanonical discovery",
            "direct paper or official source",
            "minimal public host runtime probe",
            "lkm is unavailable or returns no result",
            "no query quota",
            "no new workflow schema",
            "final benchmark pool binds the frozen scope",
            "canonical https repository uri",
            "lowercase scheme and host",
            "no userinfo, query, or fragment",
            "explicit ports",
            "trailing slash",
            "dot segments",
            "percent-encoded",
            "must end in `.git`",
            "no network lookup",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertNotIn("matrixlab/lcm", text)


class StrictSemanticValidatorContract(unittest.TestCase):
    def test_checked_in_registered_example_passes_strict_validator(self):
        validator = _semantic_validator()
        self.assertEqual(
            validator.verify_record(_example(), _receipt_manifest()), []
        )

    def test_registered_validation_requires_materialized_public_receipts(self):
        validator = _semantic_validator()
        self.assertTrue(validator.verify_record(_example()))

    def test_strict_loader_rejects_duplicate_keys_and_nonfinite_constants(self):
        validator = _semantic_validator()
        cases = {
            "duplicate": '{"schema_version":"x","schema_version":"y"}',
            "nan": '{"value":NaN}',
            "infinity": '{"value":Infinity}',
            "overflow": '{"value":1e999}',
        }
        with tempfile.TemporaryDirectory() as temporary:
            for name, payload in cases.items():
                path = Path(temporary) / f"{name}.json"
                path.write_text(payload, encoding="utf-8")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    validator.load_json_strict(path)

    def test_canonical_candidate_and_release_tuples_recompute(self):
        validator = _semantic_validator()
        record = _example()
        self.assertEqual(
            record["candidate_tuple_sha256"],
            validator.candidate_tuple_sha256(record),
        )
        self.assertEqual(
            record["release_tuple_sha256"],
            validator.release_tuple_sha256(record),
        )

    def test_reviewer_identity_and_numeric_attacks_fail(self):
        validator = _semantic_validator()
        receipt_manifest = _receipt_manifest()
        attacks = {}

        missing_examiner = _example()
        missing_examiner["examiner_evidence"]["interface_results"].pop()
        attacks["missing examiner interface"] = missing_examiner

        extra_examiner = _example()
        extra_result = deepcopy(
            extra_examiner["examiner_evidence"]["interface_results"][0]
        )
        extra_result["interface_id"] = "extra-interface"
        extra_examiner["examiner_evidence"]["interface_results"].append(extra_result)
        attacks["extra examiner interface"] = extra_examiner

        duplicate_declared = _example()
        duplicate_interface = deepcopy(
            duplicate_declared["declared_scope"]["exported_ad_interfaces"][0]
        )
        duplicate_interface["qualified_name"] += "_duplicate"
        duplicate_declared["declared_scope"]["exported_ad_interfaces"].append(
            duplicate_interface
        )
        attacks["duplicate declared interface id"] = duplicate_declared

        duplicate_workflow = _example()
        repeated_workflow = deepcopy(
            duplicate_workflow["benchmark_evidence"]["paired_workflows"][0]
        )
        repeated_workflow["scientific_model_id"] = "different-model"
        duplicate_workflow["benchmark_evidence"]["paired_workflows"].append(
            repeated_workflow
        )
        attacks["duplicate workflow id"] = duplicate_workflow

        duplicate_mutant = _example()
        mutants = duplicate_mutant["examiner_evidence"]["calibration"][
            "targeted_mutants"
        ]
        mutants[1]["mutant_id"] = mutants[0]["mutant_id"]
        attacks["duplicate mutant id"] = duplicate_mutant

        wrong_scope_digest = _example()
        wrong_scope_digest["scope_definition_source_identity"][
            "declared_scope_sha256"
        ] = "0" * 64
        attacks["wrong scope digest"] = wrong_scope_digest

        wrong_ad_median = _example()
        wrong_ad_median["benchmark_evidence"]["paired_workflows"][0][
            "ad_median_seconds"
        ] *= 1.1
        attacks["wrong AD median"] = wrong_ad_median

        wrong_no_ad_median = _example()
        wrong_no_ad_median["benchmark_evidence"]["paired_workflows"][0][
            "no_ad_median_seconds"
        ] *= 1.1
        attacks["wrong no-AD median"] = wrong_no_ad_median

        wrong_speedup = _example()
        wrong_speedup["benchmark_evidence"]["paired_workflows"][0][
            "speedup"
        ] *= 1.1
        attacks["wrong speedup"] = wrong_speedup

        wrong_sample_count = _example()
        wrong_sample_count["benchmark_evidence"]["paired_workflows"][0][
            "measurement_policy"
        ]["paired_repetitions"] = 8
        attacks["sample count mismatch"] = wrong_sample_count

        workflow_only_semantics = _example()
        selection = workflow_only_semantics["declared_scope"][
            "scope_selection_evidence"
        ]
        selection["scientific_consumption_seeds"].append(
            {
                "seed_id": "workflow-only-seed",
                "kind": "workflow",
                "reference": "evidence/workflow-only.md",
            }
        )
        workflow_only_semantics["declared_scope"]["exported_ad_interfaces"][0][
            "scientific_consumption_seed_ids"
        ] = ["workflow-only-seed"]
        attacks["workflow-only semantic evidence"] = workflow_only_semantics

        identical_receipts = _example()
        identical_receipts["examiner_evidence"]["sanitized_receipt_sha256"] = (
            identical_receipts["examiner_evidence"]["private_receipt_sha256"]
        )
        attacks["identical private and sanitized receipts"] = identical_receipts

        for name, record in attacks.items():
            with self.subTest(name=name):
                self.assertTrue(
                    validator.verify_record(record, receipt_manifest), name
                )

    def test_every_downstream_tuple_binding_is_checked(self):
        validator = _semantic_validator()
        receipt_manifest = _receipt_manifest()
        bindings = (
            ("public_ci", "candidate_tuple_sha256"),
            ("benchmark_evidence", "release_tuple_sha256"),
            ("engineering_review", "release_tuple_sha256"),
            ("examiner_evidence", "release_tuple_sha256"),
            ("editor_decision", "release_tuple_sha256"),
        )
        for section, field in bindings:
            record = _example()
            record[section][field] = "f" * 64
            with self.subTest(section=section):
                self.assertTrue(validator.verify_record(record, receipt_manifest))

        for field in ("candidate_tuple_sha256", "release_tuple_sha256"):
            record = _example()
            record[field] = "e" * 64
            with self.subTest(field=field):
                self.assertTrue(validator.verify_record(record, receipt_manifest))

    def test_stale_public_receipts_fail_after_record_side_rekey(self):
        validator = _semantic_validator()
        receipt_manifest = _receipt_manifest()

        rekeys = {}
        scope_rekey = _example()
        scope_rekey["scope_definition_source_identity"]["commit"] = "a" * 40
        rekeys["scope"] = scope_rekey

        candidate_rekey = _example()
        candidate_rekey["candidate_identity"]["artifact"]["sha256"] = "b" * 64
        rekeys["candidate"] = candidate_rekey

        pool_rekey = _example()
        pool_rekey["workflow_pool_identity"]["source"]["commit"] = "c" * 40
        rekeys["pool"] = pool_rekey

        for name, record in rekeys.items():
            candidate_tuple = validator.candidate_tuple_sha256(record)
            record["candidate_tuple_sha256"] = candidate_tuple
            record["public_ci"]["candidate_tuple_sha256"] = candidate_tuple
            release_tuple = validator.release_tuple_sha256(record)
            record["release_tuple_sha256"] = release_tuple
            for section in (
                "benchmark_evidence",
                "engineering_review",
                "examiner_evidence",
                "editor_decision",
            ):
                record[section]["release_tuple_sha256"] = release_tuple
            with self.subTest(name=name):
                errors = validator.verify_record(record, receipt_manifest)
                self.assertTrue(errors)
                self.assertTrue(any("receipt" in error for error in errors))

    def test_problem_repo_cannot_alias_candidate_or_benchmark_repositories(self):
        validator = _semantic_validator()
        manifest = _receipt_manifest()
        source_repository = _example()["scope_definition_source_identity"][
            "repository"
        ]
        attacks = {}

        candidate_alias = _example()
        candidate_alias["candidate_identity"]["source"][
            "repository"
        ] = source_repository
        attacks["candidate"] = candidate_alias

        pool_alias = _example()
        pool_alias["workflow_pool_identity"]["source"][
            "repository"
        ] = source_repository
        attacks["workflow pool"] = pool_alias

        benchmark_alias = _example()
        benchmark_alias["benchmark_evidence"]["runner"][
            "repository"
        ] = source_repository
        attacks["benchmark runner"] = benchmark_alias

        for name, record in attacks.items():
            with self.subTest(name=name):
                errors = validator.verify_record(record, manifest)
                self.assertTrue(
                    any("problem repo" in error.lower() for error in errors), errors
                )

    def test_noncanonical_repository_uri_aliases_are_rejected(self):
        validator = _semantic_validator()
        manifest = _receipt_manifest()
        record = _example()
        canonical_repositories = (
            record["scope_definition_source_identity"]["repository"],
            record["declared_scope"]["host_package"]["source"]["repository"],
            record["candidate_identity"]["source"]["repository"],
            record["workflow_pool_identity"]["source"]["repository"],
            record["public_ci"]["workflow"]["repository"],
            record["benchmark_evidence"]["runner"]["repository"],
            record["engineering_review"]["review_subject"]["repository"],
        )
        for repository in canonical_repositories:
            with self.subTest(repository=repository):
                self.assertEqual(
                    validator.canonical_repository_uri_errors(repository), []
                )

        aliases = {
            "host case": "https://EXAMPLE.invalid/example-scope-definition.git",
            "scheme case": "HTTPS://example.invalid/example-scope-definition.git",
            "http scheme": "http://example.invalid/example-scope-definition.git",
            "default port": "https://example.invalid:443/example-scope-definition.git",
            "userinfo": "https://user@example.invalid/example-scope-definition.git",
            "query": "https://example.invalid/example-scope-definition.git?ref=main",
            "fragment": "https://example.invalid/example-scope-definition.git#main",
            "trailing slash": "https://example.invalid/example-scope-definition.git/",
            "repeated slash": "https://example.invalid/group//example.git",
            "dot segment": "https://example.invalid/group/../example.git",
            "percent unreserved": "https://example.invalid/%65xample-scope-definition.git",
            "missing git suffix": "https://example.invalid/example-scope-definition",
        }
        for name, repository in aliases.items():
            attacked = _example()
            attacked["scope_definition_source_identity"]["repository"] = repository
            with self.subTest(name=name):
                errors = validator.verify_record(attacked, manifest)
                self.assertTrue(
                    any(
                        "canonical public git repository uri" in error.lower()
                        for error in errors
                    ),
                    errors,
                )

    def test_materialized_receipt_hashes_conclusions_and_examiner_authority_are_checked(self):
        validator = _semantic_validator()
        record = _example()
        manifest = _receipt_manifest()
        receipts = manifest["receipts"]
        self.assertEqual(
            set(receipts),
            {
                "public_ci",
                "benchmark",
                "engineering_review",
                "examiner_sanitized",
                "editor_registration",
            },
        )
        recorded_digests = {
            "public_ci": record["public_ci"]["receipt_sha256"],
            "benchmark": record["benchmark_evidence"]["receipt_sha256"],
            "engineering_review": record["engineering_review"]["receipt_sha256"],
            "examiner_sanitized": record["examiner_evidence"][
                "sanitized_receipt_sha256"
            ],
            "editor_registration": record["editor_decision"][
                "registration_receipt_sha256"
            ],
        }
        for kind, receipt in receipts.items():
            with self.subTest(kind=kind):
                self.assertEqual(
                    validator.canonical_sha256(receipt), recorded_digests[kind]
                )

        bad_conclusion = deepcopy(manifest)
        bad_conclusion["receipts"]["public_ci"]["conclusion"] = "fail"
        bad_record = deepcopy(record)
        bad_record["public_ci"]["receipt_sha256"] = validator.canonical_sha256(
            bad_conclusion["receipts"]["public_ci"]
        )
        self.assertTrue(validator.verify_record(bad_record, bad_conclusion))

        bad_private_binding = deepcopy(manifest)
        bad_private_binding["receipts"]["examiner_sanitized"][
            "private_receipt_sha256"
        ] = "d" * 64
        bad_record = deepcopy(record)
        bad_record["examiner_evidence"][
            "sanitized_receipt_sha256"
        ] = validator.canonical_sha256(
            bad_private_binding["receipts"]["examiner_sanitized"]
        )
        self.assertTrue(validator.verify_record(bad_record, bad_private_binding))

        bad_authority = deepcopy(manifest)
        bad_authority["receipts"]["examiner_sanitized"]["examiner_authority"][
            "authority_id"
        ] = "different-examiner"
        bad_record = deepcopy(record)
        bad_record["examiner_evidence"][
            "sanitized_receipt_sha256"
        ] = validator.canonical_sha256(
            bad_authority["receipts"]["examiner_sanitized"]
        )
        self.assertTrue(validator.verify_record(bad_record, bad_authority))

    def test_cli_rejects_permissive_schema_override_and_accepts_canonical_schema(self):
        with tempfile.TemporaryDirectory() as temporary:
            permissive = Path(temporary) / "permissive.schema.json"
            permissive.write_text(
                '{"$schema":"https://json-schema.org/draft/2020-12/schema"}',
                encoding="utf-8",
            )
            rejected = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR_PATH),
                    str(EXAMPLE_PATH),
                    "--receipt-manifest",
                    str(RECEIPT_MANIFEST_PATH),
                    "--schema",
                    str(permissive),
                ],
                cwd=REPOSITORY,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(rejected.returncode, 0)

        accepted = subprocess.run(
            [
                sys.executable,
                str(VALIDATOR_PATH),
                str(EXAMPLE_PATH),
                "--receipt-manifest",
                str(RECEIPT_MANIFEST_PATH),
            ],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
