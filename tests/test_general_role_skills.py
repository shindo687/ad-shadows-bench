from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ARCHIVE = ROOT / "archive" / "skills"
BASE = "8be88bcef6136047c0606ae93156704be4381fa0"

ACTIVE = {
    "adct-problem-author",
    "adct-problem-reviewer",
    "adct-solver",
    "adct-development-reviewer",
    "adct-engineering-reviewer",
    "adct-public-benchmark",
    "adct-examiner",
    "adct-registration-reviewer",
    "adct-editor",
    "adct-release-orchestrator",
}

LEGACY = {
    "adct-bounded-release-orchestrator",
    "adct-bounded-release-orchestrator-v1-1",
    "adct-candidate-pipeline",
    "adct-candidate-pipeline-v1-1",
    "adct-examiner-orchestrator",
    "adct-lean-examiner-v2",
    "adct-lean-problem-author-v2",
    "adct-lean-release-examiner",
    "adct-lean-release-examiner-v1-1",
    "adct-open-design-candidate-v2",
    "adct-open-release-orchestrator-v2",
    "adct-package-author",
    "adct-registration-reviewer",
}


def skill(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_only_general_roles_are_active_and_legacy_skills_are_archived():
    active_dirs = {path.name for path in SKILLS.iterdir() if path.is_dir()}
    assert active_dirs == ACTIVE

    for name in LEGACY:
        if name not in ACTIVE:
            assert not (SKILLS / name).exists()
        assert (ARCHIVE / name / "SKILL.md").exists()

    policy = (ARCHIVE / "ARCHIVE_POLICY.md").read_text(encoding="utf-8")
    assert "not active skills" in policy
    assert "exact historical authorities" in policy


def test_archived_skill_files_are_byte_identical_to_the_base_authorities():
    for name in LEGACY:
        prefix = f"skills/{name}/"
        listing = subprocess.run(
            ["git", "ls-tree", "-r", BASE, "--", f"skills/{name}"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        expected = {}
        for line in listing:
            metadata, source_path = line.split("\t", 1)
            mode, object_type, blob = metadata.split()
            assert object_type == "blob"
            expected[source_path.removeprefix(prefix)] = (mode, blob)

        archived_root = ARCHIVE / name
        observed_paths = {
            path.relative_to(archived_root).as_posix()
            for path in archived_root.rglob("*")
            if path.is_file()
        }
        assert observed_paths == set(expected)

        for relative, (_, expected_blob) in expected.items():
            actual_blob = subprocess.run(
                ["git", "hash-object", str(archived_root / relative)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            assert actual_blob == expected_blob


def test_active_skill_names_and_descriptions_are_role_specific():
    for name in ACTIVE:
        text = skill(name)
        assert f"name: {name}" in text
        description = next(
            line.removeprefix("description: ")
            for line in text.splitlines()
            if line.startswith("description: ")
        )
        assert description.startswith("Use when ")


def test_problem_repo_is_the_only_product_contract_for_active_roles():
    product_consumers = ACTIVE - {
        "adct-problem-author",
        "adct-editor",
        "adct-release-orchestrator",
    }
    for name in product_consumers:
        text = " ".join(skill(name).split())
        assert "Problem README.md" in text

    combined_roles = "\n".join(skill(name) for name in ACTIVE)
    for duplicated_product_rule in (
        "pure-JAX",
        "Reuse is not mandatory",
        "material capability improvement",
        "Every public interface",
        "Host's public-API tests",
    ):
        assert duplicated_product_rule not in combined_roles

    problem = (ROOT / "templates/open-ad-problem/README.md").read_text(
        encoding="utf-8"
    )
    for product_rule in (
        "主要用户和实际工作流程",
        "更适合自动微分的新表示、语言或架构",
        "与 JAX 兼容的 Python 函数值/导数接口",
        "可由 Python 调用的函数值与导数接口",
        "复用不是硬性要求",
        "实质能力提升",
        "每个公开接口",
        "公开测试",
    ):
        assert product_rule in problem


def test_problem_author_and_reviewer_have_distinct_authority():
    author = skill("adct-problem-author")
    reviewer = skill("adct-problem-reviewer")

    for term in ("README.md", "README.en.md", "problem.toml", "REFERENCES.md"):
        assert term in author
    assert "does not design the Candidate API" in author
    assert "problem_ready" in author

    assert "read-only" in reviewer
    assert "ACCEPT" in reviewer
    assert "MUST_FIX" in reviewer
    assert "BLOCKED_INPUT" in reviewer
    assert "does not freeze concrete API signatures" in reviewer
    assert "Product-level interoperability goals" in reviewer
    assert "does not accept a Candidate" in reviewer


def test_solver_and_candidate_review_roles_are_separate():
    solver = skill("adct-solver")
    development = skill("adct-development-reviewer")
    engineering = skill("adct-engineering-reviewer")
    engineering_normalized = " ".join(engineering.split())

    assert "Development Plan MR" in solver
    assert "self-contained `DEVELOPMENT.md`" in solver
    assert "Preserve the exact approved Plan as the design baseline" in solver
    assert "receives `APPROVE` and is merged" in solver
    assert "(`design_approved`)" in solver
    assert "Candidate Implementation MR" in solver
    assert "implementation_mr_open" in solver
    assert "candidate_frozen" in solver
    assert "does not grant acceptance" in solver

    assert "exact Development Plan MR" in development
    assert "APPROVE" in development
    assert "MUST_REVISE" in development
    development_normalized = " ".join(development.split())
    assert "primary review object" in development_normalized
    assert "sufficiently sound and actionable development foundation" in development_normalized
    assert "role ends with its verdict" in development_normalized
    assert "the merge creates `design_approved`" in development_normalized
    assert "does not merge the plan" in development_normalized
    assert "does not implement" in development

    assert "exact frozen Candidate" in engineering
    assert "approved Development Plan identity" in engineering
    assert "When an approved Plan exists" in engineering
    assert "SURFACE_INVENTORY.json" in engineering
    for verdict in ("ACCEPT", "MUST_FIX", "RESTART", "INSUFFICIENT_RESEARCH_SCOPE"):
        assert verdict in engineering_normalized
    assert "without private Solver rationale" in engineering_normalized
    assert "does not access hidden Examiner material" in engineering_normalized
    assert "Candidate MR approver" in engineering_normalized
    assert "candidate_ci_pass" in engineering_normalized
    assert "implementation_mr_merged" in engineering_normalized


def test_development_reviewer_separates_missing_input_from_plan_findings():
    development = " ".join(skill("adct-development-reviewer").split())

    assert "BLOCKED_INPUT" in development
    assert "scope_insufficient" in development
    assert "not a Plan defect" in development


def test_engineering_reviewer_separates_blockers_from_candidate_findings():
    engineering = " ".join(skill("adct-engineering-reviewer").split())

    assert "BLOCKED_INPUT" in engineering
    assert "BLOCKED_REVIEW_ENVIRONMENT" in engineering
    assert "non-verdict" in engineering
    assert "demonstrably too narrow" in engineering
    assert "insufficient review evidence" in engineering
    assert "do not derive `engineering_accepted`" in engineering


def test_engineering_review_supports_pre_plan_candidate_adoption():
    engineering = skill("adct-engineering-reviewer")

    assert "pre-Plan Candidate" in engineering
    assert "latest exact Problem" in engineering
    assert "Do not invent a retrospective Plan" in engineering
    assert "does not transfer" in engineering
    assert "current design disclosure" in engineering
    assert "local repair" in engineering
    assert "foundational mismatch" in engineering


def test_benchmark_examiner_registration_and_editor_boundaries():
    benchmark = skill("adct-public-benchmark")
    examiner = skill("adct-examiner")
    registration = skill("adct-registration-reviewer")
    editor = skill("adct-editor")
    editor_normalized = " ".join(editor.split())

    assert "thin post-freeze Adapter" in benchmark
    assert "public_correctness_pass" in benchmark
    assert "utility" in benchmark
    assert "does not access custody" in benchmark

    assert "prepare_hidden_cases" in examiner
    assert "qualify_candidate" in examiner
    assert "custody" in examiner
    assert "sanitized receipt" in examiner
    assert "does not publish hidden" in examiner

    for term in (
        "engineering_accepted",
        "public_correctness_pass",
        "examiner_pass",
        "candidate_defect_clearance_pass",
        "claims_license_provenance_pass",
    ):
        assert term in registration
    assert "ACCEPT" in registration
    assert "REJECT" in registration
    assert "exported-interface-set equality" not in registration
    assert "v1.1" not in registration

    assert "closed Registration Reviewer receipt" in editor_normalized
    assert "independently handed-off digest" in editor_normalized
    assert "registry state" in editor_normalized
    assert "append" in editor_normalized
    assert "integrity-reject" in editor_normalized
    assert "does not inspect Candidate source" in editor_normalized
    assert "Engineering Review" not in editor_normalized


def test_orchestrator_references_general_roles_and_only_coordinates():
    orchestrator = skill("adct-release-orchestrator")
    for name in ACTIVE - {"adct-release-orchestrator"}:
        assert name in orchestrator
    assert "does not author or judge role outputs" in orchestrator
    assert "identity_join_pass" in orchestrator
    assert "registered" in orchestrator
    assert "orchestrator-search-contract-v1.md" in orchestrator
    for state in (
        "implementation_mr_open",
        "design_approved",
        "candidate_frozen",
        "engineering_accepted",
        "candidate_ci_pass",
        "implementation_mr_merged",
        "merge-binding receipt",
    ):
        assert state in orchestrator


def test_release_doc_is_governance_not_a_duplicate_product_contract():
    release = (ROOT / "docs/OPEN_DESIGN_RELEASE_V2.md").read_text(encoding="utf-8")
    assert "Problem README.md is the product authority" in release
    assert "role skills own process mechanics" in release
    for state in (
        "implementation_mr_open",
        "candidate_frozen",
        "engineering_accepted",
        "candidate_ci_pass",
        "implementation_mr_merged",
        "merge-binding receipt",
        "BLOCKED_INPUT",
        "BLOCKED_REVIEW_ENVIRONMENT",
    ):
        assert state in release
    for duplicated_product_rule in (
        "pure-JAX",
        "Reuse is not mandatory",
        "Host's public-API tests",
        "Every public interface",
    ):
        assert duplicated_product_rule not in release


def test_current_navigation_uses_only_current_role_names():
    current_files = (
        ROOT / "README.md",
        ROOT / "AGENTS.md",
        ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.md",
        ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.zh-CN.md",
    )
    combined = "\n".join(path.read_text(encoding="utf-8") for path in current_files)
    assert "Lean Examiner" not in combined
    for role in ("Problem Reviewer", "Development Reviewer", "Engineering Reviewer", "Examiner", "Registration Reviewer", "Editor"):
        assert role in combined
