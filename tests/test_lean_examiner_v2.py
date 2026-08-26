from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "adct-lean-examiner-v2" / "SKILL.md"


def test_lean_examiner_skill_contract():
    text = SKILL.read_text(encoding="utf-8")

    assert "name: adct-lean-examiner-v2" in text
    assert "prepare_hidden_cases" in text
    assert "qualify_candidate" in text
    assert "Candidate-independent" in text
    assert "risk-weighted" in text
    assert "thin Adapter" in text
    assert "PASS" in text
    assert "FAIL_CANDIDATE" in text
    assert "INVALID_EXAMINER" in text
    assert "BLOCKED_ENVIRONMENT" in text
    assert "sanitized receipt" in text
    assert "performance" in text
    assert "current user workflow" in text
    assert "primary ecosystem" not in text
    assert "If Engineering Review is\nstill parallel" in text
    assert "Engineering `ACCEPT`" not in text
    assert "README" in text
    assert "DEVELOPMENT" in text
    assert "SURFACE_INVENTORY.json" in text
    assert "not an oracle or Engineering verdict" in text
    assert "capabilities.json" not in text

    for forbidden in (
        "operation set",
        "per-interface calibration",
        "correct/NOP/mutant",
        "mandatory Docker",
        "official attempt",
        "full-package coverage",
    ):
        assert forbidden not in text


def test_lean_examiner_keeps_public_lanes_separate():
    candidate = ROOT / "skills/adct-open-design-candidate-v2/SKILL.md"
    docs = ROOT / "docs/OPEN_DESIGN_RELEASE_V2.md"
    assert candidate.exists()
    assert docs.exists()


def test_lean_examiner_preprovisions_authority_and_runtime_before_candidate():
    text = " ".join(SKILL.read_text(encoding="utf-8").lower().split())

    for required in (
        "pre-provision",
        "declared roots",
        "must not search",
        "read-only verifier",
        "original wheel filename",
        "runtime preflight",
        "dependency import",
        "dynamic-loader",
        "before the first candidate process",
        "not a candidate failure",
        "preserve the failed receipt",
    ):
        assert required in text
