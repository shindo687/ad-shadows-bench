from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "adct-open-design-candidate-v2" / "SKILL.md"


def test_open_design_candidate_skill_contract():
    text = SKILL.read_text(encoding="utf-8")

    assert "name: adct-open-design-candidate-v2" in text
    assert "research AD problem brief" in text
    assert "scientific" not in text.lower()
    assert "Bohrium LKM" in text
    assert "primary source" in text
    assert "Candidate freeze" in text
    assert "DEVELOPMENT.md" in text
    assert "canonical documentation pair" in text
    assert "not a freeze gate" in text
    assert "SURFACE_INVENTORY.json" in text
    assert "capabilities.json" not in text
    assert "Engineering Reviewer" in text
    assert "legacy Task" in text
    assert "owner" in text
    assert "does not make every historical row a completion requirement" in text
    assert "automatic differentiation" in text
    assert "ADCT names this release workflow" in text
    assert "data conversion" in text
    assert "new Candidate identity" in text
    assert "expand, combine, or replace" in text
    assert "Problem Brief seeds" in text
    for term in (
        "Host:",
        "Problem Brief:",
        "Candidate:",
        "Route:",
        "Candidate freeze:",
        "Adapter:",
        "Current user workflows:",
    ):
        assert term in text
    for term in ("input/output dimensions", "JVP", "VJP", "HVP", "second-order"):
        assert term in text
    assert "do not require all derivative products" in text
    assert "Primary ecosystem:" not in text
    assert "coherent, reusable API" in text
    assert "do not shrink" in text
    assert "smallest coherent API" not in text
    assert "<software>-ad-package" in text

    forbidden = (
        "scope_frozen=true",
        "candidate_may_start=true",
        "freeze exact entry IDs",
        "fixed interface quota",
        "governance surface",
        "self-review authority",
        "coverage denominator",
    )
    assert not any(term in text for term in forbidden)


def test_open_design_candidate_does_not_modify_v1_1_skill():
    legacy = ROOT / "skills" / "adct-candidate-pipeline-v1-1" / "SKILL.md"
    assert legacy.exists()
    assert "Produce one exact installable Candidate" in legacy.read_text(
        encoding="utf-8"
    )
