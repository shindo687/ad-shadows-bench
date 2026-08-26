import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOC_EN = ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.md"
DOC_ZH = ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.zh-CN.md"
TEMPLATE = ROOT / "templates" / "open-design-problem-v2"


def test_open_design_v2_normative_and_chinese_docs():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")

    for term in (
        "Problem Brief",
        "Candidate freeze",
        "Engineering Review",
        "Public Benchmark",
        "Lean Examiner",
        "Registration Reviewer",
        "Editor",
        "Bohrium LKM",
        "## Terms",
        "Current user workflows",
    ):
        assert term in en

    for term in ("研究任务书", "候选包冻结", "公开基准", "隐藏质检", "注册", "## 术语"):
        assert term in zh

    assert "correctness benchmark" in en
    assert "公开正确性基准" in zh
    assert "公开正确性/研究/效用基准" not in zh
    assert "Editor appends" in en
    assert "Editor 追加" in zh
    assert "Editor -> 注册" not in zh
    assert "insufficient_research_scope" in en
    assert "范围不足" in zh
    assert "public_correctness_fail" in en
    assert "benchmark_fail" not in en
    assert "new Candidate identity" in en
    assert "Primary ecosystem" not in en
    assert "primary ecosystem" not in en
    assert "primary ecosystem" not in zh
    assert "engineering_accepted | must_fix | restart" in zh
    assert "registration_review -> registered | rejected" in zh
    assert "<software>-ad-problem" in en
    assert "<software>-ad-package" in en
    assert "<software>-ad-problem" in zh
    assert "<software>-ad-package" in zh
    assert "Do not put workflow generations" in en
    assert "新仓库名不写" in zh


def test_lean_problem_template_is_small_bilingual_and_parseable():
    relative_files = sorted(
        path.relative_to(TEMPLATE).as_posix()
        for path in TEMPLATE.rglob("*")
        if path.is_file()
    )
    assert relative_files == [
        "README.en.md",
        "README.md",
        "evidence/sources.md",
        "problem.toml",
    ]

    problem = tomllib.loads((TEMPLATE / "problem.toml").read_text(encoding="utf-8"))
    assert problem["schema_version"] == "adct-open-design-problem-v2"
    assert problem["host"]["repository"]
    assert problem["host"]["revision"]
    assert "ecosystem" not in problem
    assert problem["delivery"]["installable_package"] is True
    assert problem["delivery"]["python_optimizer_handoff"] is True

    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")
    for term in ("研究目标", "当前用户与工作流背景", "workflow seeds", "最低交付", "非目标"):
        assert term in zh
    for term in ("Research mission", "Current users and workflows", "Workflow seeds", "Minimum delivery", "Non-goals"):
        assert term in en
    assert "规范性任务权威" in zh
    assert "non-normative synchronized translation" in en
    assert "If the files diverge, README.md governs" in en
    assert "不是必须实现的 cases" in zh
    assert "not required cases" in en
    assert "继续发现" in zh
    assert "continue discovery" in en


def test_template_does_not_predefine_candidate_interface():
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in TEMPLATE.rglob("*")
        if path.is_file()
    )
    for forbidden in (
        "RELEASE_SCOPE",
        "entry_ids",
        "wrt_order",
        "output_offsets",
        "route-open",
        "candidate_may_start",
    ):
        assert forbidden not in text


def test_v2_uses_research_as_the_umbrella_term():
    english = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (DOC_EN, TEMPLATE / "README.en.md", TEMPLATE / "evidence/sources.md")
    )
    chinese = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (DOC_ZH, TEMPLATE / "README.md")
    )
    assert "research" in english.lower()
    assert "scientific" not in english.lower()
    assert "研究" in chinese
    assert "科研" not in chinese
