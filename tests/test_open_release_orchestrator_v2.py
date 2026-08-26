from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "adct-open-release-orchestrator-v2" / "SKILL.md"


def test_open_release_orchestrator_skill_contract():
    text = SKILL.read_text(encoding="utf-8")

    assert "name: adct-open-release-orchestrator-v2" in text
    for dependency in (
        "adct-lean-problem-author-v2",
        "adct-open-design-candidate-v2",
        "adct-lean-examiner-v2",
        "orchestrator-search-contract-v1.md",
    ):
        assert dependency in text

    for state in (
        "problem_ready",
        "candidate_frozen",
        "engineering_accepted",
        "public_correctness_pass",
        "examiner_pass",
        "registered",
    ):
        assert state in text

    assert "utility never blocks correctness registration" in text
    assert "affected identity" in text
    assert "ordinary design" in text.lower()
    assert "<software>-ad-problem" in text
    assert "<software>-ad-package" in text
    assert "record workflow/schema versions in committed metadata" in text
    assert "README" in text
    assert "DEVELOPMENT" in text
    assert "SURFACE_INVENTORY.json" in text
    assert "optional Candidate-authored machine metadata" in text

    for forbidden in (
        "candidate_may_start",
        "scope_frozen",
        "G0",
        "attempts_remaining",
        "official final",
        "ten positive speedups",
        "fixed interface set",
    ):
        assert forbidden not in text


def test_orchestrator_dependencies_exist():
    for name in (
        "adct-lean-problem-author-v2",
        "adct-open-design-candidate-v2",
        "adct-lean-examiner-v2",
    ):
        assert (ROOT / "skills" / name / "SKILL.md").exists()
