"""Behavioral routing and scope-adequacy controls for adct-package-author."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[1]
SKILL_ROOT = REPOSITORY / "archive/skills/adct-package-author"
FIXTURES = REPOSITORY / "tests/fixtures/adct-package-author"


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def _task_orchestrator_stop_policy() -> dict[str, str]:
    path = SKILL_ROOT / "references/task-orchestrator.md"
    policy: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 2:
            continue
        condition = cells[0].strip("`")
        action = cells[1].strip("`")
        if action in {
            "CONTINUE_AUTHOR_REVIEW",
            "ROUTE_SHARED_CONTRACT_REPAIR",
            "BLOCK",
        }:
            if condition in policy:
                raise AssertionError(f"duplicate stop-policy condition: {condition}")
            policy[condition] = action
    return policy


def _classify_task_orchestrator_case(case: dict[str, bool | str]) -> str:
    if case.get("authority_conflict"):
        return "authority_conflict"
    if case.get("missing_permission"):
        return "missing_permission"
    if case.get("shared_public_contract_defect"):
        return "shared_public_contract_defect"
    if case.get("required_public_runtime_unavailable_after_safe_alternatives"):
        return "required_public_source_or_runtime_unavailable"
    if not case.get("scientific_objectives_jointly_satisfiable", True):
        return "scientific_objective_conflict"
    if (
        case.get("accepted_or_issued_lifecycle_authority")
        and case.get("scientific_semantic_revision_required")
    ):
        return "accepted_or_issued_lifecycle_semantic_revision"
    if (
        case.get("science_preserving_mechanics_rebind")
        and case.get("protected_science_unchanged")
        and case.get("fresh_preservation_review_required")
    ):
        return "science_preserving_mechanics_rebind"
    if case.get("reviewer_must_fix"):
        return "reviewer_must_fix"
    if case.get("pre_freeze") and case.get("scientifically_admissible"):
        return "pre_freeze_admissible_science_choice"
    raise AssertionError(f"unclassified task-orchestrator case: {case}")


def _forward_decision(fixture: dict) -> str:
    if not fixture["host_wide_public_numerical_universe_inventoried"]:
        return "MUST_FIX"
    if not fixture["internal_disposition_closure"]:
        return "MUST_FIX"
    for capability in fixture["capabilities"]:
        kind = capability["kind"]
        if kind not in {
            "continuous_high_value",
            "continuous_feasible_nonredundant",
            "continuous_feasible_redundant",
        }:
            continue
        if capability["disposition"] in {"required_entry", "covered_by_entry"}:
            continue
        if capability.get("independently_accepted_complete_coverage", False):
            continue
        if (
            capability["disposition"] == "redundant_variant"
            and capability.get("genuine_redundancy_evidence", False)
        ):
            continue
        if not capability.get("disproportionate_bounded_cost_evidence"):
            return "MUST_FIX"
        if not capability.get("scientific_impact_assessed", False):
            return "MUST_FIX"
        if not capability.get("revisit_trigger"):
            return "MUST_FIX"
        if kind == "continuous_high_value":
            if not capability.get("primary_or_executable_blocker_evidence", False):
                return "MUST_FIX"
            if set(capability.get("routes_considered", ())) != {
                "native",
                "bridge",
                "shadow",
            }:
                return "MUST_FIX"
    return "ELIGIBLE_FOR_ACCEPT"


class VersionRoutingControls(unittest.TestCase):
    def test_exact_v1_scope_routes_to_v1_reference(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        self.assertIn("`adct-package-scope-v1.0`", skill)
        self.assertIn("`references/route-open-v1.0.md`", skill)
        self.assertIn("unknown versions stop", skill)
        self.assertIn("`adct-package-scope-v0.3`", skill)
        self.assertIn("`adct-package-scope-v0.4`", skill)

    def test_route_open_reference_does_not_duplicate_readiness_in_receipt(self):
        text = _normalized(
            SKILL_ROOT / "references/route-open-v1.0.md"
        )
        for required in (
            "ready scope and examiner handoff carry `candidate_may_start=true`",
            "issuance receipt carries `verdict=issued_task_ready`",
            "the receipt does not duplicate `candidate_may_start`",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertNotIn(
            "receipt keeps `official_final_may_open=false`. it may set "
            "`candidate_may_start=true`",
            text,
        )

    def test_issued_task_surface_has_one_candidate_entry_and_profile(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        for required in (
            "one root `task.md` is the only candidate-facing start document",
            "supporting normative files are referenced authorities, not coequal entrypoints",
            "materialize only the selected schema profile",
            "inactive template versions never enter the issued task repository",
        ):
            with self.subTest(required=required):
                self.assertIn(required, skill)


class TaskOrchestratorControls(unittest.TestCase):
    def test_v1_lifecycle_is_phase_aware_and_fresh_remote_portable(self):
        text = " ".join(
            (
                _normalized(SKILL_ROOT / "references/task-orchestrator.md"),
                _normalized(SKILL_ROOT / "references/route-open-v1.0.md"),
            )
        )
        for required in (
            "author-draft, freeze, and ready",
            "phase-aware lifecycle projection",
            "materializer replay",
            "byte-identical and git-clean",
            "issuer-owned external lifecycle authority",
            "outside every task subject tree",
            "fresh remote clone",
            "superseded objects are absent",
            "release/current",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_one_parent_author_reviewer_loop_is_role_separated(self):
        path = SKILL_ROOT / "references/task-orchestrator.md"
        self.assertTrue(path.is_file())
        text = _normalized(path)
        for required in (
            "one public task orchestrator parent",
            "one author worker",
            "fresh context-minimal read-only reviewer",
            "exact commit and tree",
            "must_fix",
            "narrow author repair",
            "fresh rereview",
            "parent never grants accept",
            "candidate lane remains separate",
            "custody remains separate",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_parent_is_autonomous_after_dispatch_and_coordinator_is_observer(self):
        text = _normalized(SKILL_ROOT / "references/task-orchestrator.md")
        for required in (
            "autonomous after exact dispatch",
            "milestone receipts",
            "authority conflict",
            "scientific-objective conflict",
            "multiple scientifically admissible conventions",
            "pre-freeze",
            "permission",
            "shared public contract defect",
            "never self-accepts",
            "does not micromanage child turns",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertNotIn("owner science decision", text)
        self.assertNotIn("owner-dependent scientific choice", text)

    def test_reviewer_findings_remain_in_loop_unless_objectives_conflict(self):
        text = _normalized(SKILL_ROOT / "references/task-orchestrator.md")
        for required in (
            "reviewer finding is not a terminal condition",
            "no admissible design",
            "independently accepted or issued lifecycle authority",
            "review subject immutability is not a terminal condition",
            "missing permission",
            "shared public contract defect",
            "required public source or runtime",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_stop_policy_pressure_cases(self):
        policy = _task_orchestrator_stop_policy()
        cases = (
            (
                "pre-freeze analytic extension",
                {"pre_freeze": True, "scientifically_admissible": True},
                "CONTINUE_AUTHOR_REVIEW",
            ),
            (
                "pre-freeze evidence-consistent complex semantics",
                {"pre_freeze": True, "scientifically_admissible": True},
                "CONTINUE_AUTHOR_REVIEW",
            ),
            (
                "governing objectives cannot be jointly satisfied",
                {"scientific_objectives_jointly_satisfiable": False},
                "BLOCK",
            ),
            (
                "issued task semantics require revision",
                {
                    "accepted_or_issued_lifecycle_authority": True,
                    "scientific_semantic_revision_required": True,
                },
                "BLOCK",
            ),
            (
                "required runtime unavailable after safe alternatives",
                {"required_public_runtime_unavailable_after_safe_alternatives": True},
                "BLOCK",
            ),
            (
                "ordinary read-only reviewer must-fix successor",
                {"reviewer_must_fix": True},
                "CONTINUE_AUTHOR_REVIEW",
            ),
            (
                "science-preserving mechanics rebind",
                {
                    "accepted_or_issued_lifecycle_authority": True,
                    "science_preserving_mechanics_rebind": True,
                    "protected_science_unchanged": True,
                    "fresh_preservation_review_required": True,
                },
                "CONTINUE_AUTHOR_REVIEW",
            ),
        )
        for case_id, case, expected in cases:
            with self.subTest(case_id=case_id):
                condition_id = _classify_task_orchestrator_case(case)
                self.assertEqual(policy.get(condition_id), expected)

    def test_stop_policy_rejects_duplicate_condition_rows(self):
        path = SKILL_ROOT / "references/task-orchestrator.md"
        text = path.read_text(encoding="utf-8")
        rows = [
            line for line in text.splitlines()
            if line.startswith("| `")
            and ("CONTINUE_AUTHOR_REVIEW" in line or "BLOCK" in line)
        ]
        condition_ids = [row.split("`")[1] for row in rows]
        self.assertEqual(len(condition_ids), len(set(condition_ids)))

    def test_shared_contract_defect_routes_repair_instead_of_owner_block(self):
        policy = _task_orchestrator_stop_policy()
        self.assertEqual(
            policy.get("shared_public_contract_defect"),
            "ROUTE_SHARED_CONTRACT_REPAIR",
        )

    def test_candidate_start_uses_existing_authority_conjunction(self):
        text = _normalized(SKILL_ROOT / "references/task-orchestrator.md")
        for required in (
            "candidate start authority is the conjunction",
            "ready scope and examiner handoff carry `candidate_may_start=true`",
            "issuance receipt carries `verdict=issued_task_ready`",
            "do not require `candidate_may_start` in the issuance receipt",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        schema = json.loads(
            (
                REPOSITORY
                / "templates/adct-task-repo/route-open-v1.0"
                / "issuance-receipt-v1.0.schema.json"
            ).read_text(encoding="utf-8")
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertNotIn("candidate_may_start", schema["properties"])


class UniverseAdequacyControls(unittest.TestCase):
    def test_skill_requires_host_wide_maximal_feasible_high_value_coverage(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        for required in (
            "host-wide public numerical capability universe",
            "selected module",
            "universe adequacy",
            "maximal feasible high-value coverage",
            "native, bridge, and shadow",
            "primary or executable evidence",
            "scientific impact",
            "revisit trigger",
            "discrete or nonsmooth",
            "no api quota",
            "symbols are not entries",
            "bohrium lkm is discovery only",
        ):
            with self.subTest(required=required):
                self.assertIn(required, skill)

    def test_skill_requires_bounded_entry_workflow_convergence_and_fallback(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        for required in (
            "provisional entries",
            "bounded convergence",
            "bohrium-lkm",
            "direct_public_search",
            "direct paper or official source",
            "minimal public host runtime probe",
            "lkm is unavailable",
            "lkm returns no result",
            "reopen the entry audit",
            "standalone rationale",
            "finite stop",
            "no count quota",
        ):
            with self.subTest(required=required):
                self.assertIn(required, skill)
        self.assertNotIn("matrixlab/lcm", skill)
        self.assertNotIn("matrixlab_lcm", skill)

    def test_repository_instructions_fail_closed_on_search_roots(self):
        instructions = _normalized(REPOSITORY / "AGENTS.md")
        for required in (
            "exact repository or worktree path",
            "optional_ephemeral_root",
            "do not search",
            "/mnt/data",
            "/home",
            "/tmp",
            "report the missing path",
        ):
            with self.subTest(required=required):
                self.assertIn(required, instructions)
        self.assertNotIn("matrixlab:", instructions)

    def test_task_ready_requires_fixture_derivative_domain_witness(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        for required in (
            "mandatory public fixture",
            "entry's differentiability-domain validator",
            "fixture host execution alone is insufficient",
            "unique linear derivative",
        ):
            with self.subTest(required=required):
                self.assertIn(required, skill)

    def test_reviewer_verdict_closes_three_distinct_obligations(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        for required in (
            "universe_adequacy",
            "maximal_feasible_high_value_coverage",
            "internal_disposition_closure",
        ):
            self.assertIn(required, skill)

    def test_behavior_fixtures_reach_required_boundary(self):
        for name in (
            "selected-module-weak-deferral.json",
            "host-wide-high-value-with-discrete-exclusions.json",
            "feasible-continuous-low-value-deferrals.json",
            "feasible-continuous-accepted-exceptions.json",
        ):
            with self.subTest(name=name):
                fixture = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
                self.assertEqual(
                    _forward_decision(fixture), fixture["expected_reviewer_verdict"]
                )

    def test_feasible_continuous_exceptions_are_evidence_bound(self):
        fixture = json.loads(
            (FIXTURES / "feasible-continuous-accepted-exceptions.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(_forward_decision(fixture), "ELIGIBLE_FOR_ACCEPT")

        mutations = (
            (0, "independently_accepted_complete_coverage"),
            (1, "genuine_redundancy_evidence"),
            (2, "disproportionate_bounded_cost_evidence"),
            (2, "scientific_impact_assessed"),
            (2, "revisit_trigger"),
        )
        for index, field in mutations:
            mutated = deepcopy(fixture)
            del mutated["capabilities"][index][field]
            with self.subTest(capability=index, missing=field):
                self.assertEqual(_forward_decision(mutated), "MUST_FIX")


class ResearchConsumerOutcomeControls(unittest.TestCase):
    def test_route_open_task_freezes_consumer_outcomes_not_candidate_mechanism(self):
        skill = _normalized(SKILL_ROOT / "SKILL.md")
        orchestrator = _normalized(
            SKILL_ROOT / "references/task-orchestrator.md"
        )

        for required in (
            "primary research-user ecosystem",
            "existing scientific workflow",
            "agent-facing uniform adapter",
            "hard consumer gates",
            "comparative design metrics",
            "ad-enabled research efficiency",
            "host evaluations",
            "time to scientific solution",
            "optimizer iterations",
            "parameter dimension",
            "newly feasible",
            "secondary engineering diagnostics",
            "compare admissible implementation designs",
            "why the delivered design is preferable",
            "startup cost",
            "data movement",
            "time and memory",
            "candidate-owned",
            "not a route mandate",
        ):
            with self.subTest(required=required):
                self.assertIn(required, skill)

        for required in (
            "consumer outcomes",
            "does not select the candidate route",
            "native, bridge, shadow, or a package-level mixture",
            "scientific workflow",
        ):
            with self.subTest(required=required):
                self.assertIn(required, orchestrator)

        self.assertNotIn("quantumoptics must use julia", skill)
        self.assertNotIn("shadow route is forbidden", skill)
        self.assertNotIn("code-rewrite burden", skill)


class V1IssuanceGuidanceControls(unittest.TestCase):
    def test_v1_reference_matches_accepted_external_issuance_mechanics(self):
        text = _normalized(SKILL_ROOT / "references/route-open-v1.0.md")
        for required in (
            "review-authorized scope freeze",
            "distinct ready child",
            "external issuance receipt",
            "local git",
            "sole-parent",
            "examiner_handoff.json",
            "official_final_may_open=false",
            "candidate work remains separate",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
