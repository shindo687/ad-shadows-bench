from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ARCHIVE = ROOT / "archive" / "skills"
BASE = "8be88bcef6136047c0606ae93156704be4381fa0"
OPEN_DESIGN_V2_BASE = "f901159668d15f1e1566591a90e0a5c53fa8d73b"

ACTIVE = {
    "adct-problem-author",
    "adct-solver",
    "adct-scope-reviewer",
    "adct-engineering-reviewer",
    "adct-public-benchmark",
    "adct-examiner",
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

# Open-design v2 role skills superseded by the lightweight v3 set. Keyed by the
# original active name; archived byte-for-byte under the suffixed directory.
OPEN_DESIGN_V2_ARCHIVED = {
    name: f"{name}-open-design-v2"
    for name in (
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
    )
}

MAX_SKILL_LINES = 45


def skill(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def _git_blobs(commit: str, prefix: str) -> dict[str, str]:
    listing = subprocess.run(
        ["git", "ls-tree", "-r", commit, "--", prefix],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    expected = {}
    for line in listing:
        metadata, source_path = line.split("\t", 1)
        _, object_type, blob = metadata.split()
        assert object_type == "blob"
        expected[source_path.removeprefix(prefix + "/")] = blob
    return expected


def _assert_archived_matches(commit: str, source_name: str, archived_name: str):
    expected = _git_blobs(commit, f"skills/{source_name}")
    assert expected, f"{source_name} missing at {commit}"
    archived_root = ARCHIVE / archived_name
    observed = {
        path.relative_to(archived_root).as_posix()
        for path in archived_root.rglob("*")
        if path.is_file()
    }
    assert observed == set(expected)
    for relative, expected_blob in expected.items():
        actual_blob = subprocess.run(
            ["git", "hash-object", str(archived_root / relative)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        assert actual_blob == expected_blob


def test_only_general_roles_are_active_and_legacy_skills_are_archived():
    active_dirs = {path.name for path in SKILLS.iterdir() if path.is_dir()}
    assert active_dirs == ACTIVE

    for name in LEGACY:
        assert not (SKILLS / name).exists()
        assert (ARCHIVE / name / "SKILL.md").exists()
    for source, archived in OPEN_DESIGN_V2_ARCHIVED.items():
        assert (ARCHIVE / archived / "SKILL.md").exists()
        if source not in ACTIVE:
            assert not (SKILLS / source).exists()

    policy = (ARCHIVE / "ARCHIVE_POLICY.md").read_text(encoding="utf-8")
    assert "not active skills" in policy
    assert "exact historical authorities" in policy


def test_archived_skill_files_are_byte_identical_to_the_base_authorities():
    for name in LEGACY:
        _assert_archived_matches(BASE, name, name)
    for source, archived in OPEN_DESIGN_V2_ARCHIVED.items():
        _assert_archived_matches(OPEN_DESIGN_V2_BASE, source, archived)


def test_active_skills_are_lightweight_and_share_one_skeleton():
    for name in ACTIVE:
        text = skill(name)
        assert f"name: {name}" in text
        description = next(
            line.removeprefix("description: ")
            for line in text.splitlines()
            if line.startswith("description: ")
        )
        assert description.startswith("Use when ")
        assert len(text.splitlines()) <= MAX_SKILL_LINES, name
        if name == "adct-release-orchestrator":
            headings = ("## Roles", "## Flow", "## Rules", "## Do not")
        else:
            headings = ("## Inputs", "## Do\n", "## Anchor", "## Do not", "## Output")
        if name == "adct-problem-author":
            headings += ("## Self-check",)
        if name in ("adct-scope-reviewer", "adct-engineering-reviewer"):
            headings += ("## Modes",)
        for heading in headings:
            assert heading in text, (name, heading)


def test_problem_repo_is_the_only_product_contract_for_active_roles():
    for name in ACTIVE - {"adct-release-orchestrator"}:
        text = " ".join(skill(name).split())
        assert "Problem README.md" in text

    combined_roles = "\n".join(skill(name) for name in ACTIVE)
    for stale_or_duplicated in (
        "pure-JAX",
        "Reuse is not mandatory",
        "material capability improvement",
        "Every public interface",
        "Host's public-API tests",
        "DEVELOPMENT.md",
        "Development Plan MR",
        "design_approved",
        "scope_approved",
        "SURFACE_INVENTORY.json",
        "workflow seeds",
        "adct-development-reviewer",
        "adct-problem-reviewer",
        "adct-registration-reviewer",
        "adct-editor",
    ):
        assert stale_or_duplicated not in combined_roles, stale_or_duplicated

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


def test_problem_author_self_checks_and_touches_only_author_editable_fields():
    author = skill("adct-problem-author")

    assert "templates/open-ad-problem-v2" in author
    assert "`constraints`" in author and "`non_goals`" in author
    assert "does not design the Candidate API" in author
    assert "validate_open_ad_problem.py" in author
    assert "## Self-check" in author
    assert "fresh-context subagent" in author
    assert "attach its report unedited" in author
    assert "Declare `problem_ready`" in author
    assert "Orchestrator records it when the validator passes" in author


def test_solver_and_scope_reviewer_gate_on_audit_and_slice():
    solver = skill("adct-solver")
    scope = skill("adct-scope-reviewer")

    for term in (
        "`AUDIT.md`",
        "Slice",
        "scope_frozen",
        "support table",
        "implementation_mr_open",
        "candidate_frozen",
        "successor",
        "does not grant acceptance",
        "An in-context review of your own work is not a self-check",
        "fresh-context subagent",
        "self-check with `adct-scope-reviewer`",
        "self-check with `adct-engineering-reviewer`",
        "never a summary or framing",
        "advisory and change no state",
        "Omit or edit self-check findings",
    ):
        assert term in solver, term

    for term in (
        "`AUDIT.md`",
        "capability-family level",
        "missing from `AUDIT.md`",
        "Run the slice",
        "Time-box",
        "APPROVE",
        "MUST_REVISE",
        "scope_insufficient",
        "BLOCKED_INPUT",
        "## Modes",
        "Solver subagent",
        "Tripwire",
        "INSUFFICIENT_SCOPE",
        "A subagent verdict changes no state",
        "`non_goals`",
    ):
        assert term in scope, term
    assert "approve the Candidate MR" in scope


def test_engineering_reviewer_anchors_on_acceptance_boundary_and_support_table():
    engineering = skill("adct-engineering-reviewer")
    normalized = " ".join(engineering.split())

    assert "scope_frozen" in engineering
    assert "acceptance boundary item by item" in engineering
    assert "support table row by row" in engineering
    assert "Build independent oracles" in engineering
    for verdict in ("ACCEPT", "MUST_FIX", "RESTART", "INSUFFICIENT_SCOPE"):
        assert verdict in engineering
    assert "narrower than the frozen audit" in engineering
    for state in (
        "BLOCKED_INPUT",
        "BLOCKED_REVIEW_ENVIRONMENT",
        "non-verdict",
        "engineering_accepted",
        "candidate_ci_pass",
        "implementation_mr_merged",
        "merge-binding receipt",
    ):
        assert state in normalized
    assert "Candidate MR approver" in normalized
    assert "access hidden Examiner material" in normalized
    assert "## Modes" in engineering
    assert "Only gate verdicts change state" in engineering
    assert "A gate `ACCEPT` derives `engineering_accepted`" in engineering


def test_benchmark_and_examiner_embargo_and_instantiate_against_support_table():
    benchmark = skill("adct-public-benchmark")
    examiner = skill("adct-examiner")

    assert "embargoed until `candidate_frozen`" in benchmark
    assert "before running the Candidate" in benchmark
    assert "against the support table" in benchmark
    assert "thin post-freeze Adapter" in benchmark
    assert "across languages" in benchmark
    assert "public_correctness_pass" in benchmark
    assert "coverage statement" in benchmark
    assert "utility" in benchmark
    assert "does not access custody" in benchmark

    assert "prepare_hidden_cases" in examiner
    assert "qualify_candidate" in examiner
    assert "before executing the Candidate" in examiner
    assert "against the support table" in examiner
    assert "custody" in examiner
    assert "sanitized receipt" in examiner
    assert "coverage statement" in examiner
    assert "does not publish hidden" in examiner


def test_orchestrator_references_active_roles_caps_loops_and_scripts_registration():
    orchestrator = skill("adct-release-orchestrator")
    for name in ACTIVE - {"adct-release-orchestrator"}:
        assert name in orchestrator
    assert "does not author or judge role outputs" in orchestrator
    assert "orchestrator-search-contract-v1.md" in orchestrator
    assert "registrar script" in orchestrator
    assert "validate_open_ad_problem.py" in orchestrator
    assert "self-check report" in orchestrator
    assert "without dispatching a reviewer" in orchestrator
    assert "Tripwire" in orchestrator and "INSUFFICIENT_SCOPE" in orchestrator
    assert "three rounds" in orchestrator
    assert "embargoed" in orchestrator
    assert "adct-problem-reviewer" not in orchestrator
    for state in (
        "problem_ready",
        "scope_frozen",
        "implementation_mr_open",
        "candidate_frozen",
        "engineering_accepted",
        "candidate_ci_pass",
        "implementation_mr_merged",
        "merge-binding receipt",
        "identity_join_pass",
        "registered",
    ):
        assert state in orchestrator


def test_release_doc_v3_is_governance_not_a_duplicate_product_contract():
    for name in ("OPEN_DESIGN_RELEASE_V3.md", "OPEN_DESIGN_RELEASE_V3.zh-CN.md"):
        release = (ROOT / "docs" / name).read_text(encoding="utf-8")
        for state in (
            "problem_ready",
            "scope_frozen",
            "implementation_mr_open",
            "candidate_frozen",
            "engineering_accepted",
            "candidate_ci_pass",
            "implementation_mr_merged",
            "merge-binding receipt",
            "identity_join_pass",
            "BLOCKED_INPUT",
            "BLOCKED_REVIEW_ENVIRONMENT",
            "INSUFFICIENT_SCOPE",
            "Tripwire",
            "registrar",
            "validate_open_ad_problem.py",
            "templates/open-ad-problem-v2",
        ):
            assert state in release, (name, state)
        # "DEVELOPMENT.md" / "Development Plan" may appear only in the
        # "What changed from v2" section, which names what they replaced.
        for stale in (
            "design_approved",
            "scope_approved",
            "pure-JAX",
            "Reuse is not mandatory",
            "Host's public-API tests",
            "Every public interface",
        ):
            assert stale not in release, (name, stale)

    english = (ROOT / "docs/OPEN_DESIGN_RELEASE_V3.md").read_text(encoding="utf-8")
    assert "Problem README.md is the product authority" in english
    assert "Role skills own process mechanics" in english
    for name in ACTIVE:
        assert f"`{name}`" in english, name


def test_v2_release_doc_is_marked_superseded():
    for name in ("OPEN_DESIGN_RELEASE_V2.md", "OPEN_DESIGN_RELEASE_V2.zh-CN.md"):
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert "OPEN_DESIGN_RELEASE_V3" in text.splitlines()[2] or "OPEN_DESIGN_RELEASE_V3" in text[:400]


def test_current_navigation_uses_only_current_role_names():
    current_files = (
        ROOT / "README.md",
        ROOT / "AGENTS.md",
        ROOT / "docs" / "OPEN_DESIGN_RELEASE_V3.md",
        ROOT / "docs" / "OPEN_DESIGN_RELEASE_V3.zh-CN.md",
    )
    combined = "\n".join(path.read_text(encoding="utf-8") for path in current_files)
    assert "Lean Examiner" not in combined
    for role in ("Engineering", "Examiner", "Public Benchmark", "Scope Reviewer"):
        assert role in combined
    navigation = "\n".join(
        path.read_text(encoding="utf-8") for path in (ROOT / "README.md", ROOT / "AGENTS.md")
    )
    for stale in ("Development Plan", "Development Reviewer", "Registration Reviewer", "Editor", "OPEN_DESIGN_RELEASE_V2"):
        assert stale not in navigation, stale
