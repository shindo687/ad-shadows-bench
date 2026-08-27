from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "adct-open-design-candidate-v2" / "SKILL.md"


def test_open_design_candidate_skill_contract():
    text = SKILL.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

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
    assert "do not require all derivative products" in normalized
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


def test_development_review_precedes_implementation_and_then_ends():
    text = SKILL.read_text(encoding="utf-8")

    assert "Development Plan MR" in text
    assert "Development Reviewer" in text
    assert "before implementation" in text
    assert "role ends" in text
    assert "does not reapprove" in text
    assert "Fresh Engineering Reviewer judges the final" in text


def test_development_review_challenges_evidence_backed_capability_omissions():
    text = SKILL.read_text(encoding="utf-8")

    for term in (
        "capability opportunity",
        "mission-aligned",
        "research or consumer value",
        "plausible route",
        "independent validation",
        "evidence-backed exclusion",
        "later",
    ):
        assert term in text

    assert "fixed capability quota" not in text
    assert "every Host API" not in text


def test_development_review_does_not_require_a_prototype_by_default():
    text = SKILL.read_text(encoding="utf-8")

    assert "prototype is not a default gate" in text
    assert "source and algorithm analysis" in text
    assert "small feasibility spike" in text
    assert "unresolved central risk" in text


def test_existing_candidates_use_coverage_judgment_not_retrospective_plan():
    text = SKILL.read_text(encoding="utf-8")

    assert "existing Candidate" in text
    assert "Capability Coverage Judgment" in text
    for issue_class in (
        "coverage::blocking",
        "coverage::showcase",
        "coverage::enhancement",
    ):
        assert issue_class in text
    assert "retrospective Development Plan MR" in text


def test_candidate_default_is_jax_interoperable_but_backend_remains_open():
    text = SKILL.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    for term in (
        "Python/JAX differentiable interface",
        "interoperability goal",
        "not a pure-JAX backend mandate",
        "evidence-backed exception",
    ):
        assert term in normalized

    for route in (
        "Host bridge",
        "custom derivative rule",
        "analytic rule",
        "adjoint",
        "implicit differentiation",
        "native differentiable implementation",
    ):
        assert route in normalized

    assert "GPU" not in text


def test_candidate_selects_reuse_or_reimplementation_from_evidence():
    text = SKILL.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    for term in (
        "First evaluate reliable reuse opportunities",
        "Reuse is not mandatory",
        "scoped reimplementation",
        "identified continuous numerical capabilities",
        "more reliable or independently verifiable AD",
        "composability",
        "performance and scaling",
        "maintainability",
        "research capability",
        "must not prescribe reuse",
        "discards reliable Host assets",
        "retains a Host path",
        "may change the supported JAX transformations",
        "does not waive the clear Python consumer interface",
    ):
        assert term in normalized

    assert text.index("First evaluate reliable reuse opportunities") < text.index(
        "Design a coherent, reusable API"
    )
    for forbidden in (
        "demote",
        "preserve useful native access",
        "mature native product",
        "preserve a coherent Python research/optimizer handoff",
    ):
        assert forbidden not in text


def test_candidate_documents_host_relationship_and_tests_claimed_surface():
    text = SKILL.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    for term in (
        "Host relationship",
        "reused, wrapped, reimplemented",
        "compatibility boundary",
        "Host's public-API tests",
        "official examples",
        "JAX transformations",
        "new public interfaces",
    ):
        assert term in normalized

    assert "does not require all Host APIs" in normalized


def test_existing_candidate_migration_can_choose_retain_repair_or_restart():
    text = SKILL.read_text(encoding="utf-8")

    for outcome in ("retain", "repairable", "restart_recommended"):
        assert outcome in text
    assert "preserve prior evidence" in text
    assert "foundational abstraction" in text
