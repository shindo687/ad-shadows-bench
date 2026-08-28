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

def skill(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_repository_agents_may_publish_but_must_not_merge_their_own_mr():
    instructions = " ".join(
        (ROOT / "AGENTS.md").read_text(encoding="utf-8").split()
    )
    for term in (
        "agent 可以 commit、push 并创建 MR",
        "不得自行 merge MR",
    ):
        assert term in instructions, term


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
        if name not in ACTIVE:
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


def test_active_skills_share_one_clear_skeleton():
    for name in ACTIVE:
        text = skill(name)
        assert f"name: {name}" in text
        description = next(
            line.removeprefix("description: ")
            for line in text.splitlines()
            if line.startswith("description: ")
        )
        assert description.startswith("Use when ")
        if name == "adct-release-orchestrator":
            headings = ("## Roles", "## Flow", "## Rules", "## Do not")
        else:
            headings = ("## Inputs", "## Do\n", "## Anchor", "## Do not", "## Output")
        if name == "adct-problem-author":
            headings += ("## Preflight",)
        if name in ("adct-scope-reviewer", "adct-engineering-reviewer"):
            headings += ("## Modes",)
        for heading in headings:
            assert heading in text, (name, heading)


def test_problem_repo_is_the_only_product_contract_for_active_roles():
    for name in ACTIVE - {"adct-release-orchestrator", "adct-editor"}:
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
    ):
        assert stale_or_duplicated not in combined_roles, stale_or_duplicated

    problem = (ROOT / "templates/open-ad-problem-v1/README.md").read_text(
        encoding="utf-8"
    )
    for product_rule in (
        "主要用户生态",
        "自主设计",
        "求导审计",
        "可复用的原软件资产",
        "能力提升",
        "公开数值或导数声明",
    ):
        assert product_rule in problem


def test_problem_author_runs_bounded_preflight_on_author_editable_fields():
    author = skill("adct-problem-author")

    assert "templates/open-ad-problem-v1" in author
    assert "`constraints`" in author and "`non_goals`" in author
    assert "does not design the Candidate API" in author
    assert "validate_open_ad_problem.py" in author
    assert "## Preflight" in author
    assert "bounded Problem preflight" in author
    assert "performed by the Author" in author
    assert "attach the report unedited" in author
    assert "outside the four-file Problem tree" in author
    assert "preflight `PASS`" in author
    assert "license matches the pinned source" in author
    assert "claimed evidentiary relevance" in author
    assert "contains only discovery pointers" in author
    assert "Declare `problem_ready`" in author
    assert "expected-template-id open-ad-problem-v1" in author
    assert "does not assess literature completeness" in author
    assert "does not choose users, workflows, scope, API, route, or acceptance cases" in author
    assert "fresh-context subagent" not in author
    assert "separate reviewer session" not in author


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
        "fresh independent context",
        "separate reviewer session",
        "self-check with `adct-scope-reviewer`",
        "self-check with `adct-engineering-reviewer`",
        "never a summary or framing",
        "advisory and change no state",
        "Omit or edit self-check findings",
    ):
        assert term in solver, term
    assert "if the harness offers no subagent, report `BLOCKED_INPUT`" not in solver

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
        "Solver self-check",
        "Tripwire",
        "INSUFFICIENT_SCOPE",
        "A self-check verdict is advisory and changes no state",
        "`non_goals`",
    ):
        assert term in scope, term
    assert "approve the Candidate MR" in scope


def test_scope_review_closes_workflow_and_scope_to_delivery_gaps():
    solver = skill("adct-solver")
    scope = skill("adct-scope-reviewer")

    # A scope approval must not leave the real-workflow source/scale unverified,
    # and an included row needs a planned public evidence destination without
    # requiring an implementation prototype during scope review.
    for term in (
        "direct official, paper, or public-research source",
        "representative scale",
        "planned public capability",
        "planned verification or integration evidence",
        "cannot return `APPROVE`",
        "normalized `INSUFFICIENT_SCOPE` tripwire state",
        "supplied by the Orchestrator",
    ):
        assert term in scope, term
    assert "normalize the legacy alias" not in scope

    # Before Candidate freeze, the Solver must compare actual delivery with the
    # exact approved audit rather than relying on the old scope receipt.
    for term in (
        "scope-to-delivery reconciliation",
        "final support table",
        "implemented public surface",
        "rerun `adct-scope-reviewer`",
        "successor `scope_frozen` commit",
        "stop at that identity for Orchestrator routing",
    ):
        assert term in solver, term


def test_problem_and_scope_join_route_to_representative_scale_and_derivative_product():
    problem_zh = (ROOT / "templates/open-ad-problem-v1/README.md").read_text(
        encoding="utf-8"
    )
    problem_en = (ROOT / "templates/open-ad-problem-v1/README.en.md").read_text(
        encoding="utf-8"
    )
    solver = skill("adct-solver")
    scope = skill("adct-scope-reviewer")

    # The product contract must guide the Solver before implementation without
    # prescribing a framework, API, or route and without advertising a
    # small-scale implementation as an automatic fallback delivery.
    for term in (
        "状态规模",
        "连续参数的数量",
        "时间步数或迭代深度",
        "实际需要的导数形式",
        "时间和内存开销如何随规模增长",
        "在缩小问题上完成的垂直切片",
        "不能单独证明",
        "不得仅因实现方便",
        "主要数值核或资源瓶颈",
        "主要数值核",
        "没有复用",
        "是否有原有数值语义、规模能力或生态兼容性无法保留",
        "未发现也应如实记录",
    ):
        assert term in problem_zh, term
    assert "小规模 companion 可以交付" not in problem_zh

    for term in (
        "state size",
        "number of continuous parameters",
        "time steps or iteration depth",
        "derivative forms actually needed",
        "how runtime and memory use grow with scale",
        "vertical slice on a reduced problem",
        "cannot by itself show",
        "merely because a simpler route is easier to build",
        "main numerical kernel or resource bottleneck",
        "main numerical kernels",
        "not reused",
        "whether any existing numerical semantics, scale capabilities, or ecosystem compatibility cannot be preserved",
        "states that none was found",
    ):
        assert term in problem_en, term

    # Skills mirror the product rule only as execution and independent-check
    # mechanics; they do not create a new artifact, schema, or reviewer role.
    for text in (solver, scope):
        for term in (
            "state size",
            "parameter dimension",
            "time or iteration depth",
            "required derivative product",
            "how time and memory costs grow with scale",
        ):
            assert term in text, (term, text[:80])
    combined = problem_zh + problem_en + solver + scope
    for forbidden in (
        "SCOPE_CONTRACT.json",
        "route-decision artifact",
        "adct-route-reviewer",
    ):
        assert forbidden not in combined


def test_scope_tripwire_normalizes_the_legacy_research_scope_alias():
    scope = skill("adct-scope-reviewer")
    orchestrator = skill("adct-release-orchestrator")

    assert "INSUFFICIENT_SCOPE" in scope
    assert "INSUFFICIENT_RESEARCH_SCOPE" not in scope
    assert "INSUFFICIENT_SCOPE" in orchestrator
    assert "INSUFFICIENT_RESEARCH_SCOPE" in orchestrator
    assert "normalize" in orchestrator.lower()

    engineering = skill("adct-engineering-reviewer")
    assert "canonical `INSUFFICIENT_SCOPE`" in engineering
    assert "Do not emit the legacy alias `INSUFFICIENT_RESEARCH_SCOPE`" in engineering

    for name in ("OPEN_DESIGN_RELEASE_V3.md", "OPEN_DESIGN_RELEASE_V3.zh-CN.md"):
        release = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert "INSUFFICIENT_SCOPE" in release
        assert "INSUFFICIENT_RESEARCH_SCOPE" in release


def test_successor_scope_review_is_delta_aware_without_a_new_schema():
    scope = skill("adct-scope-reviewer")

    for term in (
        "predecessor and successor `scope_frozen` identities",
        "exact diff",
        "changed rows",
        "adjacent families",
        "unchanged rows",
        "evidence identities are unchanged",
        "full scope review",
        "reviewed_changed",
        "checked_adjacent",
        "reused_unchanged",
        "not_checked",
        "no mandatory delta artifact or schema",
    ):
        assert term in scope, term

    for name in ("OPEN_DESIGN_RELEASE_V3.md", "OPEN_DESIGN_RELEASE_V3.zh-CN.md"):
        release = (ROOT / "docs" / name).read_text(encoding="utf-8")
        normalized = " ".join(release.split())
        for term in (
            "predecessor and successor `scope_frozen` identities",
            "reviewed_changed",
            "checked_adjacent",
            "reused_unchanged",
            "not_checked",
        ):
            assert term in normalized, (name, term)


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


def test_benchmark_and_examiner_stage_cases_and_instantiate_against_support_table():
    benchmark = skill("adct-public-benchmark")
    examiner = skill("adct-examiner")

    assert "published after `problem_ready`" in benchmark
    assert "After `scope_frozen`" in benchmark
    assert "before running the Candidate" in benchmark
    assert "against the support table" in benchmark
    assert "thin post-freeze Adapter" in benchmark
    assert "across languages" in benchmark
    assert "public_correctness_pass" in benchmark
    assert "coverage statement" in benchmark
    assert "utility" in benchmark
    assert "does not access custody" in benchmark
    assert "Publish cases or oracles before `candidate_frozen`" not in benchmark

    assert "prepare_hidden_cases` (after `scope_frozen`" in examiner
    assert "qualify_candidate" in examiner
    assert "before executing the Candidate" in examiner
    assert "against the support table" in examiner
    assert "custody" in examiner
    assert "sanitized receipt" in examiner
    assert "coverage statement" in examiner
    assert "does not publish hidden" in examiner


def test_public_benchmark_keeps_execution_root_stable_across_repo_commits():
    benchmark = skill("adct-public-benchmark")

    for term in (
        "code, data, and artifact commit, tree, and digest identities",
        "receipt and authorization fields",
        "stable job- and contract-version-scoped execution root",
        "not derive the execution root from a moving branch tip or repository commit",
        "Unrelated later repository commits do not invalidate that root",
        "pre-start identity mismatch",
        "non-consuming",
        "fail closed",
    ):
        assert term in benchmark, term


def test_registration_requires_independent_coverage_and_final_review():
    orchestrator = skill("adct-release-orchestrator")
    registration = skill("adct-registration-reviewer")
    editor = skill("adct-editor")
    release = (ROOT / "docs" / "OPEN_DESIGN_RELEASE_V3.md").read_text(
        encoding="utf-8"
    )

    for text in (orchestrator, registration, release):
        assert "every registered support-table row" in text.lower()
        assert "independent correctness" in text.lower()
        assert "uncovered" in text.lower() and "nonclaim" in text.lower()

    for term in (
        "identity_join_pass",
        "blocking Candidate defect",
        "APPROVE",
        "MUST_FIX",
        "does not edit receipts",
    ):
        assert term in registration

    for term in (
        "registry MR",
        "REGISTER",
        "REJECT",
        "does not replace the Registration Reviewer",
    ):
        assert term in editor


def test_fresh_review_context_is_portable_and_advisory_preflight_is_not_a_gate():
    solver = skill("adct-solver")
    engineering = skill("adct-engineering-reviewer")
    orchestrator = skill("adct-release-orchestrator")

    assert "fresh independent context" in solver
    assert "subagent or separate reviewer session" in solver
    assert "A gate dispatch requires the Solver's self-check report" not in orchestrator
    assert "self-check is recommended but its absence does not block" in orchestrator
    assert "does not require a Solver self-check report" in engineering
    assert "bounded Problem preflight `PASS`" in orchestrator
    assert "semantic check" not in orchestrator


def test_orchestrator_references_active_roles_caps_loops_and_scripts_registration():
    orchestrator = skill("adct-release-orchestrator")
    for name in ACTIVE - {"adct-release-orchestrator"}:
        assert name in orchestrator
    assert "does not author or judge role outputs" in orchestrator
    assert "orchestrator-search-contract-v1.md" in orchestrator
    assert "registrar script" in orchestrator
    assert "validate_open_ad_problem.py" in orchestrator
    assert "self-check is recommended" in orchestrator
    assert "Tripwire" in orchestrator and "INSUFFICIENT_SCOPE" in orchestrator
    assert "three rounds" in orchestrator
    assert "workflow discovery" in orchestrator
    assert "prepare_hidden_cases" in orchestrator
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
        "registration_review_accepted",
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
            "registration_review_accepted",
            "BLOCKED_INPUT",
            "BLOCKED_REVIEW_ENVIRONMENT",
            "INSUFFICIENT_SCOPE",
            "Tripwire",
            "registrar",
            "validate_open_ad_problem.py",
            "templates/open-ad-problem-v1",
            "bounded Problem preflight",
        ):
            assert state in release, (name, state)
        assert "semantic check" not in release
        # "DEVELOPMENT.md" / "Development Plan" may appear only in the
        # "What changed from v2" section, which names what they replaced.
        for stale in (
            "design_approved",
            "scope_approved",
            "pure-JAX",
            "Reuse is not mandatory",
            "Host's public-API tests",
            "Every public interface",
            "registrar (`tools/registrar.py`, pending)",
            "replaced by scripts",
        ):
            assert stale not in release, (name, stale)

        assert "scope_frozen -> Public Benchmark oracle pool" in release
        assert "scope_frozen -> Examiner prepare_hidden_cases" in release
        assert "successor `scope_frozen`" in release

    english_release = (ROOT / "docs" / "OPEN_DESIGN_RELEASE_V3.md").read_text(
        encoding="utf-8"
    )
    chinese_release = (
        ROOT / "docs" / "OPEN_DESIGN_RELEASE_V3.zh-CN.md"
    ).read_text(encoding="utf-8")
    assert "Public workflow discovery may be published after `problem_ready`" in english_release
    assert "公开 workflow 发现（可发布）" in chinese_release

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
    for stale in ("Development Plan", "Development Reviewer", "OPEN_DESIGN_RELEASE_V2"):
        assert stale not in navigation, stale
    for current in ("Registration Reviewer", "Editor"):
        assert current in navigation, current


def test_root_readme_is_current_human_readable_navigation():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for term in (
        "## 从这里开始",
        "构建一个新的 AD 软件包",
        "添加公开 benchmark",
        "审查或注册一个软件包",
        "templates/open-ad-problem-v1/",
        "<software>-ad-problem-v1",
        "<software>-ad-package-v1",
        "docs/OPEN_DESIGN_RELEASE_V3.zh-CN.md",
        "Engineering Review",
        "Public Benchmark",
        "Examiner",
        "Registration Reviewer",
        "Editor",
        "公开正确性与效用证据",
        "私有隐藏检查",
        "bounded preflight",
        "tools/registrar.py` 目前尚未实现",
        "identity_join_pass",
        "Public Benchmark、Examiner 或两者",
        "templates/adct-task-repo/",
        "不得自行 merge MR",
    ):
        assert term in readme, term

    for stale_or_distracting in (
        "ADCT template version lifecycle",
        "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "benchmark/lcm-capability-matrix",
        "Wave-2A",
        "v0.3 | legacy frozen",
        "v0.4 | prospective route-open",
        "当前数量与状态",
    ):
        assert stale_or_distracting not in readme, stale_or_distracting
