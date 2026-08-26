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
