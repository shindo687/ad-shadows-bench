import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOC_EN = ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.md"
DOC_ZH = ROOT / "docs" / "OPEN_DESIGN_RELEASE_V2.zh-CN.md"
TEMPLATE = ROOT / "templates" / "open-ad-problem"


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
    assert "README and DEVELOPMENT are the canonical documentation pair" in en
    assert "README 与 DEVELOPMENT 是规范文档对" in zh
    assert "SURFACE_INVENTORY.json" in en
    assert "SURFACE_INVENTORY.json" in zh
    assert "capabilities.json" not in en
    assert "capabilities.json" not in zh


def test_lean_problem_template_is_small_bilingual_and_parseable():
    relative_files = sorted(
        path.relative_to(TEMPLATE).as_posix()
        for path in TEMPLATE.rglob("*")
        if path.is_file()
    )
    assert relative_files == [
        "README.en.md",
        "README.md",
        "REFERENCES.md",
        "problem.toml",
    ]

    problem = tomllib.loads((TEMPLATE / "problem.toml").read_text(encoding="utf-8"))
    assert problem["format_version"] == 1
    assert problem["original_software"]["repository"]
    assert problem["original_software"]["revision"]
    assert "ecosystem" not in problem
    assert problem["required_delivery"]["installable_package"] is True
    assert problem["required_delivery"]["python_interface"] is True

    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")
    for term in ("能力提升", "DEVELOPMENT.md", "最终成果验收", "固定的原软件"):
        assert term in zh
    for term in ("capability improvement", "DEVELOPMENT.md", "Final acceptance", "Pinned original software"):
        assert term in en
    assert "如有不一致，以本文件为准" in zh
    assert "If they diverge, `README.md` governs" in en
    assert "只是起点" in zh
    assert "only a starting point" in en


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
        for path in (DOC_EN, TEMPLATE / "README.en.md", TEMPLATE / "REFERENCES.md")
    )
    chinese = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (DOC_ZH, TEMPLATE / "README.md")
    )
    assert "research" in english.lower()
    assert "scientific" not in english.lower()
    assert "研究" in chinese
    assert "科研" not in chinese
