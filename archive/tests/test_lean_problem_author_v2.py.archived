from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "adct-lean-problem-author-v2" / "SKILL.md"


def test_lean_problem_author_skill_contract():
    text = SKILL.read_text(encoding="utf-8")

    assert "name: adct-lean-problem-author-v2" in text
    assert "open-ad-problem" in text
    assert "problem_ready" in text
    assert "Bohrium LKM" in text
    assert "incomplete workflow" in text
    assert "Fresh Problem Reviewer" in text
    assert "README.md is normative" in text
    assert "four files" in text
    assert "starting points, not required cases" in text
    assert "continue discovery" in text
    assert "navigation and provenance, not acceptance" in text
    assert "current users and workflows" in text
    assert "implementation language" in text
    assert "explicit hard boundaries" in text
    assert "unverified Candidate" in text
    assert "Host-only evidence" in text
    assert "does not require" in text
    assert "Solver must invent the research mission" in text
    assert "<software>-ad-problem" in text
    assert "GPU" not in text
    assert "Host reuse is not mandatory" in text
    assert "reliable reuse opportunities" in text
    assert "preserves a clear Python consumer interface" in text
    assert "actionable constraints" not in text
    assert "absence of implementation or benchmark claims" not in text

    for forbidden in (
        "RELEASE_SCOPE",
        "entry IDs",
        "WRT order",
        "derivative-product obligations",
        "must require a complete workflow pool",
        "closed JSON schema",
    ):
        assert forbidden not in text


def test_problem_author_v2_leaves_candidate_skill_and_template_available():
    assert (ROOT / "skills/adct-open-design-candidate-v2/SKILL.md").exists()
    assert (ROOT / "templates/open-ad-problem/problem.toml").exists()
