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


def test_v2_docs_define_two_candidate_mrs_and_separate_registry_mr():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")

    for term in (
        "Development Plan MR",
        "Candidate Implementation MR",
        "Registry Repo Registration MR",
        "Development Reviewer",
        "candidate_defect_clearance_pass",
    ):
        assert term in en

    for term in ("开发方案 MR", "Candidate 实现 MR", "Registry 注册 MR", "开发方案 Reviewer"):
        assert term in zh

    assert en.index("Development Plan MR") < en.index("Candidate Implementation MR")
    assert en.index("Candidate Implementation MR") < en.index("Registry Repo Registration MR")
    assert "Public Benchmark and Lean Examiner are not Candidate MR approvers" in en
    assert "Registration Reviewer and Editor act only in the Registry Repo" in en


def test_v2_docs_keep_existing_candidate_migration_lightweight():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")

    assert "Capability Coverage Judgment" in en
    assert "no retrospective Development Plan MR" in en
    assert "能力覆盖判断" in zh
    assert "不补做追溯性的开发方案 MR" in zh


def test_development_plan_review_does_not_default_to_prototype_implementation():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")

    assert "A prototype is not a default review gate" in en
    assert "small feasibility spike" in en
    assert "原型不是默认审查门槛" in zh
    assert "小型可行性 spike" in zh
    assert "prototypes and design reasoning" not in en
    assert "原型和设计理由" not in zh


def test_development_plan_review_balances_host_reuse_and_reimplementation():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")
    en_section = " ".join(
        en.split("## Development and Candidate merge requests", 1)[1]
        .split("## Candidate freeze", 1)[0]
        .split()
    )
    zh_section = " ".join(
        zh.split("## 开发方案与 Candidate 合并请求", 1)[1]
        .split("## 候选包冻结", 1)[0]
        .split()
    )

    for term in (
        "reuse/reimplementation rationale",
        "discards reliable Host assets",
        "retains a Host path",
        "must not prescribe reuse or pure JAX",
    ):
        assert term in en_section

    for term in (
        "复用或重实现的理由",
        "放弃可可靠复用的 Host 资产",
        "保留的 Host 路径",
        "不得指定必须复用或使用纯 JAX",
    ):
        assert term in zh_section


def test_v2_docs_define_jax_host_and_existing_candidate_direction_contracts():
    en = DOC_EN.read_text(encoding="utf-8")
    zh = DOC_ZH.read_text(encoding="utf-8")
    en_normalized = " ".join(en.split())
    zh_normalized = " ".join(zh.split())

    for term in (
        "Python/JAX differentiable interface",
        "interoperability goal",
        "not a pure-JAX backend mandate",
        "Host relationship",
        "Host's public-API tests",
        "Reuse is not mandatory",
        "Scoped reimplementation",
        "more reliable or independently verifiable AD",
        "does not waive the clear Python interface",
        "retain",
        "repairable",
        "restart_recommended",
    ):
        assert term in en_normalized

    for term in (
        "Python/JAX 可微调用方式",
        "互操作目标",
        "不强制纯 JAX 后端",
        "与 Host 的关系",
        "原软件公开 API 测试",
        "复用不是硬性要求",
        "明确的连续数值能力",
        "更可靠或可独立验证的 AD",
        "不免除清晰 Python 接口",
        "保留",
        "可修复",
        "建议重启",
    ):
        assert term in zh_normalized

    assert "GPU" not in en
    assert "GPU" not in zh
    assert "demote" not in en
    assert "贬低" not in zh
