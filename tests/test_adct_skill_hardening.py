"""Static and pressure-scenario contracts for the 2026-08-24 skill repair."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[1]
AUTHOR = REPOSITORY / "archive/skills/adct-package-author"
PIPELINE = REPOSITORY / "archive/skills/adct-candidate-pipeline"
PIPELINE_V11 = REPOSITORY / "archive/skills/adct-candidate-pipeline-v1-1"
FIXTURES = REPOSITORY / "tests/fixtures"


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def _author_guidance_errors(text: str) -> list[str]:
    errors = []
    if not (
        "never as an admission filter" in text
        or "never an admission filter" in text
        or "does not make high value an admission filter" in text
    ):
        errors.append("high value must not be an admission filter")
    if any(
        inverse in text
        for inverse in (
            "high value is an admission filter",
            "high-value is an admission filter",
            "makes high value an admission filter",
        )
    ):
        errors.append("inverse high-value admission rule")
    for required in (
        "maximal_feasible_high_value_coverage",
        "priority",
        "defaults to `required_entry` or `covered_by_entry`",
        "`low_value` alone is forbidden",
        "reviewer must attack every feasible continuous",
        "independently accepted complete coverage",
        "genuine redundancy",
        "disproportionate",
        "scientific impact",
        "revisit trigger",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    return errors


def _artifact_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "durable immutable locator outside ephemeral `/tmp`",
        "digest-only evidence is insufficient",
        "retrieve the exact bytes",
        "rehash",
        "different digest cannot satisfy the old artifact identity",
        "additive locator/readback receipt",
        "changed bytes invalidate artifact review",
        "artifact provisioning is a first-class pipeline state",
        "engineering_accepted remains withheld",
        "artifact-locator commit does not replace candidate identity",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    if "digest-only evidence is sufficient" in text:
        errors.append("inverse digest-only rule")
    return errors


def _performance_preflight_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "scientific efficiency objective",
        "first end-to-end correct",
        "before freezing",
        "representative workflow",
        "same scientific work",
        "warmed",
        "cold",
        "host evaluation",
        "profile and repair",
        "do not delete",
        "utility non-pass",
        "performance alone does not withhold engineering acceptance",
        "not an official benchmark",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    for inverse in (
        "every workflow must exceed 1x",
        "performance may compensate for incorrect values",
        "slow workflows may be deleted",
    ):
        if inverse in text:
            errors.append(f"inverse rule: {inverse}")
    return errors


def _candidate_readme_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "human-readable readme",
        "scientific purpose",
        "installation",
        "clean install",
        "quickstart",
        "primary ecosystem",
        "uniform python facade",
        "exact task scope",
        "capability table",
        "optimizer or downstream consumer",
        "limitations and nonclaims",
        "independent receipt",
        "author diagnostic",
        "negative performance",
        "hidden examiner",
        "must_fix_narrow",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    for inverse in (
        "candidate self-tests establish acceptance",
        "hide negative performance",
        "readme may use private examiner values",
    ):
        if inverse in text:
            errors.append(f"inverse rule: {inverse}")
    return errors


def _artifact_pipeline_decision(scenario: dict) -> dict:
    locator = scenario.get("artifact_locator")
    durable_outside_tmp = bool(
        scenario["durable_immutable_locator"]
        and isinstance(locator, str)
        and locator
        and locator != "/tmp"
        and not locator.startswith("/tmp/")
    )
    same_reviewed_bytes = bool(
        scenario.get("reviewed_artifact_sha256")
        and scenario.get("retrieved_artifact_sha256")
        == scenario.get("reviewed_artifact_sha256")
    )
    eligible = all(
        (
            scenario["review_verdict"] == "ACCEPT",
            scenario["artifact_sha256_bound"],
            durable_outside_tmp,
            scenario["reviewer_retrieved_exact_bytes"],
            scenario["reviewer_rehash_matches"],
            scenario["exact_reviewed_bytes_available"],
            same_reviewed_bytes,
            scenario.get("additive_locator_readback_receipt", False),
        )
    )
    return {
        "pipeline_state": (
            "engineering_accepted" if eligible else "engineering_review_pending"
        ),
        "artifact_review_valid": eligible,
    }


def _task_factory_scale_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "two complementary universe projections",
        "public re-exports, inherited members, and generated apis",
        "does not share the author's enumeration blind spot",
        "every retained ref maps to an executable partition",
        "every wrt block is consumed",
        "producer value is actually passed to the consumer",
        "matching digests alone are insufficient",
        "candidate-facing normative files",
        "transitive manifest",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    for inverse in (
        "matching digests alone are sufficient",
        "a representative call may claim a wider value map from the group label",
        "candidate-facing prose outside the transitive manifest may define or override obligations",
    ):
        if inverse in text:
            errors.append(f"inverse rule: {inverse}")
    return errors


def _mechanics_rebind_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "current accepted mechanics",
        "before freeze",
        "science-preserving mechanics rebind",
        "fresh preservation review",
        "does not repeat the accepted scientific review",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    if (
        "an old-mechanics task may freeze without a science-preserving mechanics "
        "rebind and fresh preservation review"
    ) in text:
        errors.append("inverse rule: old mechanics may freeze without rebind/review")
    return errors


def _scientific_authority_guidance_errors(text: str) -> list[str]:
    errors = []
    for required in (
        "direct host operation",
        "pinned host value",
        "independent mathematical witness",
        "task reference",
        "task-generated formula",
        "sole oracle",
        "accepted prepared model",
        "fixture",
        "output topology",
        "value, jvp, vjp, and cotangent",
        "public inputs plus prepared constants",
        "uniquely determine",
        "undeclared state",
        "cannot freeze",
    ):
        if required not in text:
            errors.append(f"missing: {required}")
    for inverse in (
        "a task-generated formula may be the sole oracle",
        "fixture length may define the general output topology",
        "an undeclared state may affect a frozen composed output",
    ):
        if inverse in text:
            errors.append(f"inverse rule: {inverse}")
    return errors


def _scientific_authority_freeze_decision(subject: dict) -> str:
    if subject["direct_host_operation"]:
        if not all(
            (
                subject["pinned_host_value_witness"],
                subject["independent_mathematical_witness"],
                subject["task_reference_witness"],
            )
        ):
            return "MUST_FIX"
        if subject["task_generated_formula_is_sole_oracle"]:
            return "MUST_FIX"
    if subject["topology_contract"]:
        if subject["topology_source"] != "accepted_prepared_model":
            return "MUST_FIX"
        if subject["fixture_length_promoted_to_general_contract"]:
            return "MUST_FIX"
    if subject["composed_operation"]:
        if not subject["public_inputs_and_prepared_constants_determine_output"]:
            return "MUST_FIX"
        if subject["undeclared_state_changes_output"]:
            return "MUST_FIX"
    return "ELIGIBLE_FOR_FREEZE"


class FeasibleContinuousCoverageContract(unittest.TestCase):
    def test_high_value_is_priority_not_admission_filter_across_author_surfaces(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_author_guidance_errors(text), [])

    def test_inverse_high_value_formulation_is_rejected(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            inverse = (
                text.replace("never as an admission filter", "is an admission filter")
                .replace("never an admission filter", "is an admission filter")
                .replace(
                    "does not make high value an admission filter",
                    "makes high value an admission filter",
                )
            )
            with self.subTest(relative=relative):
                self.assertNotEqual(_author_guidance_errors(inverse), [])

    def test_reviewer_attacks_every_feasible_continuous_exception(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertIn("every feasible continuous", text)
                self.assertIn("reviewer", text)
                self.assertIn("genuine redundancy", text)
                self.assertIn("independently accepted complete coverage", text)

class DurableReviewedArtifactContract(unittest.TestCase):
    def test_durable_exact_byte_readback_precedes_engineering_acceptance(self):
        for relative in ("SKILL.md", "references/contracts.md"):
            text = _normalized(PIPELINE / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_artifact_guidance_errors(text), [])

    def test_inverse_digest_only_formulation_is_rejected(self):
        for relative in ("SKILL.md", "references/contracts.md"):
            text = _normalized(PIPELINE / relative)
            inverse = text.replace(
                "digest-only evidence is insufficient",
                "digest-only evidence is sufficient",
            )
            with self.subTest(relative=relative):
                self.assertNotEqual(_artifact_guidance_errors(inverse), [])

    def test_digest_only_ephemeral_artifact_stays_pending(self):
        fixture = json.loads(
            (
                FIXTURES
                / "adct-candidate-pipeline/ephemeral-digest-only-artifact.json"
            ).read_text(encoding="utf-8")
        )
        decision = _artifact_pipeline_decision(fixture)
        self.assertFalse(decision["artifact_review_valid"])
        self.assertEqual(
            decision["pipeline_state"], fixture["expected_pipeline_state"]
        )

    def test_artifact_identity_and_reprovision_branches(self):
        fixture = json.loads(
            (
                FIXTURES
                / "adct-candidate-pipeline/artifact-identity-scenarios.json"
            ).read_text(encoding="utf-8")
        )
        for scenario in fixture["scenarios"]:
            decision = _artifact_pipeline_decision(scenario)
            with self.subTest(scenario=scenario["scenario_id"]):
                self.assertEqual(
                    decision["pipeline_state"], scenario["expected_pipeline_state"]
                )
                self.assertEqual(
                    decision["artifact_review_valid"],
                    scenario["expected_artifact_review_valid"],
                )


class CandidatePerformancePreflightContract(unittest.TestCase):
    def test_solver_sees_early_research_efficiency_preflight(self):
        for relative in ("SKILL.md", "references/contracts.md"):
            text = _normalized(PIPELINE_V11 / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_performance_preflight_guidance_errors(text), [])

    def test_universal_speed_gate_and_workflow_deletion_are_rejected(self):
        text = _normalized(PIPELINE_V11 / "SKILL.md")
        inverse = text + " every workflow must exceed 1x; slow workflows may be deleted."
        self.assertNotEqual(_performance_preflight_guidance_errors(inverse), [])

    def test_candidate_readme_is_a_research_user_and_agent_surface(self):
        for relative in ("SKILL.md", "references/contracts.md"):
            text = _normalized(PIPELINE_V11 / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_candidate_readme_guidance_errors(text), [])

    def test_readme_self_acceptance_and_hidden_values_are_rejected(self):
        text = _normalized(PIPELINE_V11 / "SKILL.md")
        inverse = text + (
            " candidate self-tests establish acceptance; hide negative performance; "
            "readme may use private examiner values."
        )
        self.assertNotEqual(_candidate_readme_guidance_errors(inverse), [])

    def test_vina_v2_fresh_pressure_replay_routes_without_retro_invalidation(self):
        fixture = json.loads(
            (
                FIXTURES
                / "orchestrator-pressure/vina-v2-20260825.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(fixture["public_task"]["issued_authority_preserved"])
        self.assertFalse(
            fixture["public_task"]["external_lifecycle_authority_present"]
        )
        self.assertEqual(
            fixture["expected"]["existing_task_authority"],
            "preserved_not_retroactively_invalidated",
        )
        artifact = _artifact_pipeline_decision(fixture["candidate"]["artifact_gate"])
        self.assertEqual(artifact["pipeline_state"], "engineering_review_pending")
        self.assertFalse(artifact["artifact_review_valid"])
        self.assertEqual(
            fixture["expected"]["candidate_artifact_state"],
            "artifact_provisioning_pending",
        )
        self.assertFalse(fixture["examiner"]["v2_public_safe_skeleton_present"])
        self.assertFalse(fixture["examiner"]["calibration_ready"])
        self.assertEqual(
            fixture["expected"]["examiner_state"], "public_skeleton_pending"
        )
        self.assertFalse(fixture["expected"]["scale_ready"])


class ScaleReadyTaskFactoryContract(unittest.TestCase):
    def test_author_and_orchestrator_close_cross_host_task_failures(self):
        for relative in ("SKILL.md", "references/task-orchestrator.md"):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_task_factory_scale_guidance_errors(text), [])

    def test_matching_digest_cannot_replace_real_workflow_value_flow(self):
        for relative in ("SKILL.md", "references/task-orchestrator.md"):
            text = _normalized(AUTHOR / relative)
            inverse = text.replace(
                "matching digests alone are insufficient",
                "matching digests alone are sufficient",
            )
            with self.subTest(relative=relative):
                self.assertNotEqual(
                    _task_factory_scale_guidance_errors(inverse), []
                )

    def test_positive_plus_inverse_task_factory_rules_are_rejected(self):
        inverses = (
            "matching digests alone are sufficient",
            "a representative call may claim a wider value map from the group label",
            "candidate-facing prose outside the transitive manifest may define or override obligations",
        )
        for relative in ("SKILL.md", "references/task-orchestrator.md"):
            text = _normalized(AUTHOR / relative)
            for inverse in inverses:
                with self.subTest(relative=relative, inverse=inverse):
                    self.assertNotEqual(
                        _task_factory_scale_guidance_errors(
                            f"{text} operative inverse: {inverse}."
                        ),
                        [],
                    )

    def test_v1_freeze_requires_current_mechanics_or_preserving_rebind(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_mechanics_rebind_guidance_errors(text), [])

    def test_positive_plus_old_mechanics_freeze_inverse_is_rejected(self):
        inverse = (
            "an old-mechanics task may freeze without a science-preserving "
            "mechanics rebind and fresh preservation review"
        )
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertNotEqual(
                    _mechanics_rebind_guidance_errors(
                        f"{text} operative inverse: {inverse}."
                    ),
                    [],
                )


class ScientificAuthorityFreezeContract(unittest.TestCase):
    def setUp(self):
        self.closed_subject = {
            "direct_host_operation": True,
            "pinned_host_value_witness": True,
            "independent_mathematical_witness": True,
            "task_reference_witness": True,
            "task_generated_formula_is_sole_oracle": False,
            "topology_contract": True,
            "topology_source": "accepted_prepared_model",
            "fixture_length_promoted_to_general_contract": False,
            "composed_operation": True,
            "public_inputs_and_prepared_constants_determine_output": True,
            "undeclared_state_changes_output": False,
        }

    def test_author_surfaces_require_three_minimal_scientific_gates(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertEqual(_scientific_authority_guidance_errors(text), [])

    def test_direct_host_operation_rejects_generated_formula_as_sole_oracle(self):
        subject = deepcopy(self.closed_subject)
        subject["task_generated_formula_is_sole_oracle"] = True
        self.assertEqual(_scientific_authority_freeze_decision(subject), "MUST_FIX")

        subject = deepcopy(self.closed_subject)
        subject["independent_mathematical_witness"] = False
        self.assertEqual(_scientific_authority_freeze_decision(subject), "MUST_FIX")

    def test_fixture_length_cannot_replace_prepared_derived_topology(self):
        subject = deepcopy(self.closed_subject)
        subject["topology_source"] = "smoke_fixture"
        subject["fixture_length_promoted_to_general_contract"] = True
        self.assertEqual(_scientific_authority_freeze_decision(subject), "MUST_FIX")

    def test_undeclared_state_cannot_determine_composed_output(self):
        subject = deepcopy(self.closed_subject)
        subject["public_inputs_and_prepared_constants_determine_output"] = False
        subject["undeclared_state_changes_output"] = True
        self.assertEqual(_scientific_authority_freeze_decision(subject), "MUST_FIX")

    def test_closed_scientific_authority_is_eligible_for_freeze(self):
        self.assertEqual(
            _scientific_authority_freeze_decision(self.closed_subject),
            "ELIGIBLE_FOR_FREEZE",
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
