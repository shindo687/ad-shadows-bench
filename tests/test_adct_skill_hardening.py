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


class FeasibleContinuousCoverageContract(unittest.TestCase):
    def test_high_value_is_priority_not_admission_filter_across_author_surfaces(self):
        for relative in (
            "SKILL.md",
            "references/task-orchestrator.md",
            "references/route-open-v1.0.md",
        ):
            text = _normalized(AUTHOR / relative)
            with self.subTest(relative=relative):
                self.assertIn("maximal_feasible_high_value_coverage", text)
                self.assertIn("priority", text)
                self.assertIn("admission filter", text)
                self.assertIn("low_value", text)
                self.assertIn("feasible continuous", text)
                self.assertIn("`required_entry`", text)
                self.assertIn("`covered_by_entry`", text)
                self.assertIn("disproportionate", text)
                self.assertIn("scientific impact", text)
                self.assertIn("revisit trigger", text)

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

    def test_six_low_value_deferrals_are_must_fix(self):
        fixture = json.loads(
            (
                FIXTURES
                / "adct-package-author/feasible-continuous-low-value-deferrals.json"
            ).read_text(encoding="utf-8")
        )
        low_value_deferrals = [
            capability
            for capability in fixture["capabilities"]
            if capability["kind"] == "continuous_feasible_nonredundant"
            and capability["disposition"] not in {"required_entry", "covered_by_entry"}
            and capability.get("reason") == "low_value"
        ]
        self.assertEqual(len(low_value_deferrals), 6)
        self.assertEqual(fixture["expected_reviewer_verdict"], "MUST_FIX")


class DurableReviewedArtifactContract(unittest.TestCase):
    def test_durable_exact_byte_readback_precedes_engineering_acceptance(self):
        for relative in ("SKILL.md", "references/contracts.md"):
            text = _normalized(PIPELINE / relative)
            with self.subTest(relative=relative):
                self.assertIn("durable immutable locator", text)
                self.assertIn("ephemeral `/tmp`", text)
                self.assertIn("digest-only", text)
                self.assertIn("retrieve", text)
                self.assertIn("rehash", text)
                self.assertIn("pending", text)
                self.assertIn("blocked", text)
                self.assertIn("different digest", text)
                self.assertIn("additive locator/readback receipt", text)
                self.assertIn("changed bytes invalidate", text)

    def test_digest_only_ephemeral_artifact_stays_pending(self):
        fixture = json.loads(
            (
                FIXTURES
                / "adct-candidate-pipeline/ephemeral-digest-only-artifact.json"
            ).read_text(encoding="utf-8")
        )
        eligible = all(
            (
                fixture["review_verdict"] == "ACCEPT",
                fixture["artifact_sha256_bound"],
                fixture["durable_immutable_locator"],
                fixture["reviewer_retrieved_exact_bytes"],
                fixture["reviewer_rehash_matches"],
                fixture["exact_reviewed_bytes_available"],
            )
        )
        self.assertFalse(eligible)
        self.assertEqual(
            fixture["expected_pipeline_state"], "engineering_review_pending"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
