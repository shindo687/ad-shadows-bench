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
        "系统审计",
        "逐符号全量台账",
        "JVP、VJP、Jacobian、HVP",
        "不要求记录每次尝试",
        "独立数学或数值参考",
        "预期结果不能由被测实现的同一路径生成",
        "每个公开接口",
        "有意义的集成场景",
        "no-AD 对照",
        "非玩具的端到端 workflow",
        "真实上游输入和下游 consumer",
        "实质能力提升",
    ):
        assert term in zh_normalized

    for term in (
        "systematically audits",
        "exhaustive per-symbol ledger",
        "JVP, VJP, Jacobian, HVP",
        "do not turn it into a log of every attempt",
        "independent mathematical or numerical reference",
        "Expected results must not be generated through the implementation path under test",
        "Every public interface",
        "meaningful integration scenario",
        "no-AD controls",
        "non-toy end-to-end workflow",
        "real upstream inputs and a downstream consumer",
        "material capability improvement",
    ):
        assert term in en_normalized


def test_open_ad_problem_template_sets_host_appropriate_primary_and_python_jax_handoff():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "真实用户生态",
        "可由程序调用",
        "JAX-compatible 的 Python value/AD interface",
        "JAX transformation、optimizer 和 Agent",
        "底层实现不要求使用纯 JAX",
        "Host runtime、custom primitives、implicit differentiation、native adjoints",
        "JAX facade 会显著损害正确性、生态兼容、性能或可维护性",
        "统一的 Python Agent/optimizer handoff",
    ):
        assert term in zh

    for term in (
        "real user ecosystem",
        "machine-consumable value and derivative capabilities",
        "JAX-compatible Python value/AD interface",
        "JAX transformations, optimizers, and agents",
        "need not use pure JAX",
        "Host runtime, custom primitives, implicit differentiation, native adjoints",
        "materially harm correctness, ecosystem compatibility, performance, or maintainability",
        "unified Python Agent/optimizer handoff",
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
        "性能与规模扩展",
        "可维护性",
        "研究能力",
    ):
        assert term in zh

    for term in (
        "first evaluate",
        "reused reliably",
        "Reuse is not mandatory",
        "scoped reimplementation",
        "identified continuous numerical capabilities",
        "more reliable or independently verifiable AD",
        "composability",
        "performance and scaling",
        "maintainability",
        "research capability",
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
        "原软件公开 API 测试",
        "官方示例",
        "每种声明支持的导数产品",
        "JAX transformations",
    ):
        assert term in zh

    for term in (
        "relationship with the Host",
        "reused",
        "reimplemented",
        "compatibility",
        "Host's public-API tests",
        "official examples",
        "every claimed derivative product",
        "JAX transformation",
    ):
        assert term in en

    assert "不要求覆盖原软件全部 API" in zh
    assert "does not require coverage of every Host API" in en


def test_open_ad_problem_template_keeps_utility_claims_honest_without_universal_speedup():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "相同目标产物",
        "并非每个接口都必须更快",
        "负面或不确定结果",
        "不支持边界",
        "至少一个可复现、非玩具",
    ):
        assert term in zh

    for term in (
        "same target product",
        "Not every interface must be faster",
        "negative and uncertain results",
        "unsupported boundaries",
        "At least one reproducible, non-toy",
    ):
        assert term in en
