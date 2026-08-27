"""Executable contracts for the lean ADCT Examiner Orchestrator skill."""

from __future__ import annotations

import json
from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[1]
EXAMINER = REPOSITORY / "archive/skills/adct-examiner-orchestrator"
STATE_PATH = EXAMINER / "references/state-contract.json"


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def _state_contract() -> dict:
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def _transition_set(contract: dict) -> set[tuple[str, str, str]]:
    return {tuple(item) for item in contract["transitions"]}


class ExaminerOrchestratorSkillContract(unittest.TestCase):
    def test_skill_metadata_and_entrypoint_stay_lean(self):
        skill = (EXAMINER / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: adct-examiner-orchestrator", skill)
        self.assertIn("Use when", skill)
        self.assertLessEqual(len(skill.split()), 650)
        metadata = (EXAMINER / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("$adct-examiner-orchestrator", metadata)

    def test_roles_close_candidate_leakage_and_self_review(self):
        roles = _state_contract()["roles"]
        self.assertFalse(roles["builder"]["may_access_real_candidate"])
        self.assertFalse(roles["builder"]["may_self_accept"])
        self.assertTrue(roles["fresh_reviewer"]["distinct_context_from_builder"])
        self.assertFalse(roles["fresh_reviewer"]["receives_builder_reasoning"])
        self.assertFalse(roles["candidate_sandbox"]["may_read_hidden_material"])
        self.assertFalse(roles["candidate_sandbox"]["may_read_private_receipts"])
        self.assertTrue(roles["candidate_sandbox"]["comparison_occurs_outside"])

    def test_reviewer_outcomes_have_closed_transitions(self):
        transitions = _transition_set(_state_contract())
        expected = {
            ("EXAMINER_REVIEW_PENDING", "review_accept", "CALIBRATION_READY"),
            ("EXAMINER_REVIEW_PENDING", "task_defect", "TASK_DEFECT"),
            ("EXAMINER_REVIEW_PENDING", "examiner_defect", "EXAMINER_DEFECT"),
            (
                "EXAMINER_REVIEW_PENDING",
                "environment_defect",
                "ENVIRONMENT_DEFECT",
            ),
        }
        observed = {item for item in transitions if item[0] == "EXAMINER_REVIEW_PENDING"}
        self.assertEqual(observed, expected)

    def test_qualification_distinguishes_valid_verdict_from_invalid_execution(self):
        transitions = _transition_set(_state_contract())
        self.assertIn(
            (
                "QUALIFICATION_RUNNING",
                "valid_candidate_pass",
                "EXAMINER_EVIDENCE_READY",
            ),
            transitions,
        )
        self.assertIn(
            (
                "QUALIFICATION_RUNNING",
                "valid_candidate_fail",
                "EXAMINER_EVIDENCE_READY",
            ),
            transitions,
        )
        for defect in ("task", "examiner", "environment"):
            self.assertIn(
                (
                    "QUALIFICATION_RUNNING",
                    f"{defect}_defect",
                    f"{defect.upper()}_DEFECT",
                ),
                transitions,
            )
        self.assertFalse(
            any(
                source == "QUALIFICATION_RUNNING"
                and target in {"QUALIFICATION_RUNNING", "CANDIDATE_INTAKE"}
                for source, _, target in transitions
            )
        )

    def test_prestart_rejection_is_non_execution_terminal(self):
        transitions = _transition_set(_state_contract())
        self.assertIn(
            (
                "CANDIDATE_INTAKE",
                "identity_reject",
                "CANDIDATE_INTAKE_REJECTED",
            ),
            transitions,
        )

    def test_attempt_starts_only_on_first_candidate_byte_dispatch(self):
        contract = _state_contract()
        transitions = _transition_set(contract)
        self.assertIn(
            (
                "QUALIFICATION_PREFLIGHT",
                "preflight_pass",
                "QUALIFICATION_READY",
            ),
            transitions,
        )
        self.assertIn(
            (
                "QUALIFICATION_READY",
                "first_candidate_byte_dispatched",
                "QUALIFICATION_RUNNING",
            ),
            transitions,
        )
        attempt = contract["attempt_policy"]
        self.assertEqual(attempt["start_state"], "QUALIFICATION_READY")
        self.assertEqual(
            attempt["start_event"], "first_candidate_byte_dispatched"
        )
        self.assertEqual(attempt["running_state"], "QUALIFICATION_RUNNING")
        self.assertFalse(attempt["prestart_identity_rejection_consumes_attempt"])
        self.assertTrue(attempt["valid_candidate_pass_consumes_attempt"])
        self.assertTrue(attempt["valid_candidate_fail_consumes_attempt"])
        self.assertFalse(
            attempt["task_examiner_environment_defect_consumes_attempt"]
        )
        self.assertIn(
            (
                "QUALIFICATION_PREFLIGHT",
                "identity_reject",
                "CANDIDATE_INTAKE_REJECTED",
            ),
            transitions,
        )

    def test_identity_and_retry_policy_is_bounded(self):
        contract = _state_contract()
        self.assertEqual(
            contract["identity_kinds"],
            [
                "examiner_authority_id",
                "calibration_run_id",
                "qualification_run_id",
                "official_attempt_number",
            ],
        )
        policy = contract["retry_policy"]
        self.assertTrue(policy["pre_dispatch_preflight_repeatable"])
        self.assertFalse(policy["same_run_identity_retry_allowed"])
        self.assertEqual(
            policy["unchanged_authority_external_transient_renewal_limit"], 1
        )
        self.assertTrue(policy["changed_authority_requires_fresh_review_and_calibration"])
        self.assertTrue(policy["defect_terminates_current_invocation"])
        self.assertTrue(policy["renewal_requires_fresh_invocation"])
        self.assertTrue(policy["renewal_binds_parent_invocation_and_defect_receipt"])

    def test_defects_and_evidence_are_terminal_for_current_invocation(self):
        contract = _state_contract()
        terminal = set(contract["terminal_states"])
        expected = {
            "EXAMINER_EVIDENCE_READY",
            "CANDIDATE_INTAKE_REJECTED",
            "TASK_DEFECT",
            "EXAMINER_DEFECT",
            "ENVIRONMENT_DEFECT",
        }
        self.assertEqual(terminal, expected)
        self.assertFalse(
            any(source in terminal for source, _, _ in _transition_set(contract))
        )
        states = set(contract["states"])
        self.assertTrue(
            all(
                source in states and target in states
                for source, _, target in _transition_set(contract)
            )
        )

    def test_utility_and_post_examiner_boundary_remain_non_gating(self):
        combined = _normalized(EXAMINER / "SKILL.md") + " " + _normalized(
            EXAMINER / "references/contracts.md"
        )
        self.assertIn("utility evidence is append-only", combined)
        self.assertIn("does not block base qualification", combined)
        self.assertEqual(
            _state_contract()["post_examiner_roles"],
            ["peer_reviewer", "editor", "official_register"],
        )

    def test_no_historical_search_or_identity_rebind(self):
        combined = _normalized(EXAMINER / "SKILL.md") + " " + _normalized(
            EXAMINER / "references/contracts.md"
        )
        self.assertIn("do not search historical custody", combined)
        self.assertIn("never reuse or rebind an older examiner identity", combined)
        self.assertIn("public-safe bytes are explicitly supplied", combined)
        self.assertIn("named custody locator is not access authority", combined)
        self.assertIn("must not be followed", combined)

    def test_public_skeleton_receipts_and_locks_are_schema_first(self):
        combined = _normalized(EXAMINER / "SKILL.md") + " " + _normalized(
            EXAMINER / "references/contracts.md"
        )
        for required in (
            "public-safe skeleton",
            "calibration_ready=false",
            "schema-first",
            "exact allowlist",
            "unknown top-level and nested fields",
            "candidate, custody, hidden, tolerance, or log markers",
            "examiner_artifact_not_provisioned",
        ):
            with self.subTest(required=required):
                self.assertIn(required, combined)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
