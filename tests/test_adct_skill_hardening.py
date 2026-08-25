"""Static and pressure-scenario contracts for the 2026-08-24 skill repair."""

from __future__ import annotations

import json
from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[1]
AUTHOR = REPOSITORY / "skills/adct-package-author"
PIPELINE = REPOSITORY / "skills/adct-candidate-pipeline"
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
