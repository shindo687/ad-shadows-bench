import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "open-ad-problem"


def test_open_ad_problem_template_has_only_four_files():
    files = sorted(
        path.relative_to(TEMPLATE).as_posix()
        for path in TEMPLATE.rglob("*")
        if path.is_file()
    )
    assert files == ["README.en.md", "README.md", "REFERENCES.md", "problem.toml"]


def test_open_ad_problem_template_has_progressive_human_readable_structure():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    zh_sections = (
        "## 任务目标",
        "## 设计原则",
        "## `DEVELOPMENT.md` 开发文档",
        "## 工作检查清单",
        "## 最终成果验收",
        "## 固定的原软件",
    )
    en_sections = (
        "## Goal",
        "## Design principles",
        "## `DEVELOPMENT.md`",
        "## Working checklist",
        "## Final acceptance",
        "## Pinned original software",
    )
    assert [zh.index(section) for section in zh_sections] == sorted(
        zh.index(section) for section in zh_sections
    )
    assert [en.index(section) for section in en_sections] == sorted(
        en.index(section) for section in en_sections
    )

    for label in ("**用户与接口**", "**Python/JAX 互操作**", "**复用与重实现**"):
        assert label in zh
    for label in (
        "**Users and interface:**",
        "**Python/JAX interoperability:**",
        "**Reuse and reimplementation:**",
    ):
        assert label in en


def test_open_ad_problem_template_is_self_contained_and_parseable():
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in TEMPLATE.rglob("*")
        if path.is_file()
    )
    for placeholder in (
        "{{SOFTWARE}}",
        "{{VERSION}}",
        "{{REPOSITORY}}",
        "{{REVISION}}",
        "{{LICENSE}}",
    ):
        assert placeholder in text

    for forbidden in (
        "QuSpin",
        "Candidate",
        "Examiner",
        "WRT",
        "scope_frozen",
        "task_ready",
        "Bohrium",
        "route-open",
    ):
        assert forbidden not in text

    problem = tomllib.loads((TEMPLATE / "problem.toml").read_text(encoding="utf-8"))
    assert problem["documents"]["task"] == "README.md"
    assert problem["original_software"]["revision"] == "{{REVISION}}"
    assert problem["required_delivery"] == {
        "installable_package": True,
        "python_interface": True,
        "human_readable_documentation": True,
        "correctness_tests": True,
        "reproducible_example": True,
    }


def test_open_ad_problem_template_requires_evidence_and_complete_public_testing():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")
    zh_normalized = " ".join(zh.split())
    en_normalized = " ".join(en.split())

    for term in (
        "按能力族",
        "逐符号全量台账",
        "JVP、VJP、Jacobian、HVP",
        "不要求记录每次尝试",
        "独立数学或数值参考",
        "预期结果不能由被测实现的同一路径生成",
        "每个公开接口",
        "集成场景",
        "无 AD 对照",
        "非玩具的端到端工作流程",
        "真实上游输入和实际下游调用方",
        "实质能力提升",
    ):
        assert term in zh_normalized

    for term in (
        "grouped by capability family",
        "exhaustive per-symbol ledger",
        "JVP, VJP, Jacobian, HVP",
        "do not turn the document into a log of every attempt",
        "independent mathematical or numerical reference",
        "Expected results must not come from the implementation path under test",
        "Every public interface",
        "integration scenario",
        "no-AD controls",
        "non-toy end-to-end workflow",
        "real upstream inputs and an actual downstream consumer",
        "material capability improvement",
    ):
        assert term in en_normalized


def test_open_ad_problem_template_sets_host_appropriate_primary_and_python_jax_handoff():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "主要用户和实际工作流程",
        "可以延续原软件的领域对象与使用方式",
        "更适合自动微分的新表示、语言或架构",
        "需要的数据转换或代码改写",
        "正确性、能力、效率、易用性和可维护性的影响",
        "与 JAX 兼容的 Python 函数值/导数接口",
        "JAX 变换、优化器和自动化调用方（包括 AI 智能体）",
        "底层实现不要求使用纯 JAX",
        "原软件运行时、自定义微分规则、隐式微分、原生伴随",
        "JAX 适配层会显著损害正确性、生态兼容性、性能或可维护性",
        "可由 Python 调用的函数值与导数接口",
    ):
        assert term in zh

    for term in (
        "main users and real workflows",
        "may preserve the original software's domain objects and usage patterns",
        "representation, language, or architecture better suited to automatic differentiation",
        "required data conversions or code changes",
        "correctness, capability, efficiency, usability, and maintainability",
        "JAX-compatible Python value/derivative interface",
        "JAX transformations, optimizers, and automated agents",
        "need not use pure JAX",
        "original-software runtime, custom derivative rules, implicit differentiation, native adjoints",
        "materially harm correctness, ecosystem compatibility, performance, or maintainability",
        "documented, Python-callable value and derivative interface",
    ):
        assert term in en

    for forbidden in (
        "本轮",
        "GPU",
        "JAX 数组或 pytree 可以按文档进入",
    ):
        assert forbidden not in zh
    for forbidden in ("GPU", "JAX arrays or pytrees can enter it"):
        assert forbidden not in en


def test_open_ad_problem_template_makes_host_reuse_evidence_driven_not_mandatory():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "先评估",
        "可靠复用",
        "复用不是硬性要求",
        "明确的连续数值能力",
        "更可靠或可独立验证的 AD",
        "组合能力",
        "性能、易用性或可维护性",
        "可维护性",
    ):
        assert term in zh

    for term in (
        "First evaluate",
        "reused reliably",
        "Reuse is not mandatory",
        "scoped reimplementation",
        "identified continuous numerical capabilities",
        "more reliable or independently verifiable AD",
        "composability",
        "performance, usability, or maintainability",
        "maintainability",
    ):
        assert term in en


def test_open_ad_problem_template_requires_host_relationship_and_test_reuse():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "与原软件的关系",
        "复用",
        "重新实现",
        "兼容",
        "公开测试",
        "官方示例",
        "每种声明支持的导数产品",
        "JAX 变换",
    ):
        assert term in zh

    for term in (
        "Relationship to the original software",
        "reused",
        "reimplemented",
        "compatibility",
        "public tests",
        "official examples",
        "claimed derivative product",
        "JAX transformation",
    ):
        assert term in en

    assert "不要求覆盖原软件全部 API" in zh
    assert "No interface quota or full-API coverage is required" in en


def test_open_ad_problem_template_keeps_utility_claims_honest_without_universal_speedup():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "与声明相符的对照证据",
        "并非每个接口都必须更快",
        "负面或不确定结果",
        "不支持边界",
        "至少一个可复现、非玩具",
    ):
        assert term in zh

    for term in (
        "matching comparison evidence",
        "Not every interface must be faster",
        "Negative or uncertain results",
        "unsupported boundaries",
        "At least one reproducible, non-toy",
    ):
        assert term in en


def test_development_document_is_a_reviewable_design_foundation_not_an_activity_log():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "必须形成并持续维护",
        "可独立审查",
        "设计基线",
        "不了解本项目聊天记录或私有推理",
        "能力范围与取舍",
        "公开接口与求导语义",
        "与原软件的关系和技术方案",
        "验证与能力提升计划",
        "不要求记录每次尝试或形成流水账",
        "不可调整的永久合同",
        "用户文档明确承诺支持的用户侧入口",
        "未承诺支持的偶然导出符号",
    ):
        assert term in zh

    for term in (
        "must produce and maintain",
        "independently reviewable",
        "design baseline",
        "no access to project chat or private reasoning",
        "Capability scope and choices",
        "Public interface and differentiation semantics",
        "Relationship to the original software and technical approach",
        "Validation and capability-improvement plan",
        "do not turn the document into a log of every attempt",
        "make the proposed interface immutable",
        "user-facing entry point explicitly documented as supported",
        "incidental exports that are not claimed as supported",
    ):
        assert term in en


def test_scope_and_interoperability_cannot_be_satisfied_by_nominal_wrappers():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "不能只为通过单一示例而最小化接口",
        "文档明确、可由 Python 调用的函数值与导数接口",
        "可运行调用示例",
        "误差标准",
        "独立性来源",
    ):
        assert term in zh

    for term in (
        "must not minimize the interface merely to pass one example",
        "documented, Python-callable value and derivative interface",
        "runnable consumer example",
        "tolerances",
        "source of independence",
    ):
        assert term in en
