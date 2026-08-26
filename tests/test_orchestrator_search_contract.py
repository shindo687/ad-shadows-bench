"""Fail-closed filesystem search contract for bounded ADCT dispatches."""

from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[1]
CONTRACT = REPOSITORY / "templates/orchestrator-search-contract-v1.md"
ACTIVE_SKILLS = (
    REPOSITORY / "skills/adct-package-author/SKILL.md",
    REPOSITORY / "skills/adct-bounded-release-orchestrator/SKILL.md",
    REPOSITORY / "skills/adct-bounded-release-orchestrator-v1-1/SKILL.md",
    REPOSITORY / "skills/adct-lean-release-examiner/SKILL.md",
    REPOSITORY / "skills/adct-lean-release-examiner-v1-1/SKILL.md",
    REPOSITORY / "skills/adct-registration-reviewer/SKILL.md",
)


def _normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


class OrchestratorSearchContract(unittest.TestCase):
    def test_dispatch_template_has_exact_fail_closed_roots(self):
        text = _normalized(CONTRACT)
        for required in (
            "allowed_search_roots",
            "clone_destination: <absolute_current_job_workspace>",
            "absolute_exact_current_repo_or_worktree",
            "current_job_workspace",
            "exact_task_checkout",
            "exact_host_checkout",
            "optional_ephemeral_root: null",
            "forbidden_recursive_search_roots",
            "- /mnt/data",
            "- /home",
            "- /tmp",
            "- /",
            "clone the exact remote into the job workspace",
            "fail_closed_missing_input",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertNotIn(
            "allowed_search_roots: - <absolute_current_job_workspace>", text
        )

    def test_contract_closes_observed_search_expansions(self):
        text = _normalized(CONTRACT)
        for required in (
            "rg",
            "declared root",
            "-maxdepth",
            "other sessions' run logs",
            "30 seconds",
            "stop the search",
            "report the missing input",
            "must create",
            "exact resolved path",
            "must not guess",
            "`/tmp/*`",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_active_orchestrator_skills_require_the_contract(self):
        for path in ACTIVE_SKILLS:
            with self.subTest(skill=path.parent.name):
                text = _normalized(path)
                self.assertIn("orchestrator-search-contract-v1.md", text)
                self.assertIn("required search contract", text)

if __name__ == "__main__":  # pragma: no cover
    unittest.main()
