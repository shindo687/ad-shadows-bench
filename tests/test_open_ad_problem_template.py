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


def test_open_ad_problem_template_is_neutral_and_parseable():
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
    assert problem["required_delivery"]["python_interface"] is True


def test_open_ad_problem_template_requires_evidence_and_complete_public_testing():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")
    zh_normalized = " ".join(zh.split())
    en_normalized = " ".join(en.split())

    for term in (
        "系统审计",
        "独立数学或数值参考",
        "预期结果不能由被测实现的同一路径生成",
        "每个公开接口",
        "有意义的集成场景",
        "实质能力提升",
    ):
        assert term in zh_normalized

    for term in (
        "systematically audits",
        "independent mathematical or numerical reference",
        "Expected results must not be generated through the implementation path under test",
        "Every public interface",
        "meaningful integration scenario",
        "material capability improvement",
    ):
        assert term in en_normalized


def test_open_ad_problem_template_sets_jax_compatible_default_without_fixing_backend():
    zh = (TEMPLATE / "README.md").read_text(encoding="utf-8")
    en = (TEMPLATE / "README.en.md").read_text(encoding="utf-8")

    for term in (
        "默认交付方向",
        "JAX 兼容",
        "不要求纯 JAX",
        "有证据的例外",
        "不要求 GPU",
    ):
        assert term in zh

    for term in (
        "default delivery direction",
        "JAX-compatible",
        "does not require a pure-JAX backend",
        "evidence-backed exception",
        "does not require GPU support",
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
        "JAX transformation",
    ):
        assert term in zh

    for term in (
        "relationship with the Host",
        "reused",
        "reimplemented",
        "compatibility",
        "Host's public-API tests",
        "official examples",
        "JAX transformations",
    ):
        assert term in en

    assert "不要求覆盖原软件全部 API" in zh
    assert "does not require coverage of every Host API" in en
