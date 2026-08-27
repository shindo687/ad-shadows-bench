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


def test_candidate_and_registry_merge_authorities_are_separate():
    text = SKILL.read_text(encoding="utf-8")

    assert "Candidate Repo Development Plan MR" in text
    assert "Candidate Repo Implementation MR" in text
    assert "Registry Repo Registration MR" in text
    assert "Fresh Engineering Reviewer is the Candidate MR approver" in text
    assert "not Candidate MR approvers" in text
    assert "Registration Reviewer and Editor act only in the Registry" in text


def test_registration_requires_identity_and_defect_clearance():
    text = SKILL.read_text(encoding="utf-8")

    assert "identity_join_pass" in text
    assert "candidate_defect_clearance_pass" in text
    assert "claims_license_provenance_pass" in text
    assert "open blocking Candidate defects" in text
    assert "Solver closing an issue is not verification" in text


def test_orchestrator_keeps_prototypes_optional_before_plan_review():
    text = SKILL.read_text(encoding="utf-8")

    assert "feasibility analysis" in text
    assert "optional bounded probe" in text
    assert "unresolved central risk" in text
    assert "researches and prototypes" not in text


def test_orchestrator_triages_legacy_candidates_before_more_repairs():
    text = SKILL.read_text(encoding="utf-8")

    for outcome in ("retain", "repairable", "restart_recommended"):
        assert outcome in text
    assert "foundational product direction" in text
    assert "preserve the old Candidate" in text
    assert "current Problem identity" in text
    assert "new Solver-authored" in text
    assert "Only a changed mission" in text
