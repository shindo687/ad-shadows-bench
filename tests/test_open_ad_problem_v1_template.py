from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "templates" / "open-ad-problem"
V1 = ROOT / "templates" / "open-ad-problem-v1"
V1_VALIDATOR = ROOT / "tools" / "validate_open_ad_problem.py"

LEGACY_SHA256 = {
    "README.en.md": "91ee50b0a42fd7a53cc6b3cbc0091b51c472fccab7274dd8c25c823a930a36b7",
    "README.md": "63c09b7eb72067e93ffba83ee3b5d535576fbf99bdfe188b89493ff011af43cb",
    "REFERENCES.md": "49c71566ad45a5e575e19bbb0f3557d8f6f30204706275e74bab832bd033c8f6",
    "problem.toml": "0a1fbc050b854fd4cdea0ed2591b5a754e99f2a4c6f4fc41d2397c7f4ff3888f",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_legacy_template_remains_byte_identical():
    assert {path.name for path in LEGACY.iterdir()} == set(LEGACY_SHA256)
    assert {name: digest(LEGACY / name) for name in LEGACY_SHA256} == LEGACY_SHA256


def test_v1_template_is_a_separate_four_file_product_brief():
    assert {path.name for path in V1.iterdir()} == {
        "README.md",
        "README.en.md",
        "REFERENCES.md",
        "problem.toml",
    }

    problem = tomllib.loads((V1 / "problem.toml").read_text(encoding="utf-8"))
    assert problem["format_version"] == 1
    assert problem["template_id"] == "open-ad-problem-v1"
    assert problem["constraints"] == []
    assert problem["non_goals"] == []
    assert "floors" not in problem
    assert set(problem["required_delivery"]) == {
        "installable_package",
        "audit_document",
        "documented_public_api",
        "formal_documentation",
        "correctness_tests",
        "end_to_end_workflow",
    }


def test_v1_product_contract_is_ecosystem_native_and_interface_open():
    chinese = (V1 / "README.md").read_text(encoding="utf-8")
    english = (V1 / "README.en.md").read_text(encoding="utf-8")
    combined = chinese + "\n" + english

    for required in (
        "主要用户生态",
        "自主设计",
        "## 求导审计",
        "## 工作 checklist",
        "AUDIT.md",
        "可复用的原软件资产",
        "支持表",
        "API Reference",
        "函数值和导数",
        "重新实现",
        "非玩具",
        "primary user ecosystem",
        "Differentiation audit",
        "## Working checklist",
        "reusable original-software assets",
        "support table",
        "values and derivatives",
        "non-toy",
    ):
        assert required in combined

    for forbidden in (
        "JAX",
        "Python interface",
        "Python 函数值",
        "PyTree",
        "WRT",
        "SURFACE_INVENTORY.json",
        "API schema",
        "接口 JSON",
        "open-ad-problem-v2",
        "（v2）",
        "(v2)",
    ):
        assert forbidden not in combined


def test_v1_requires_evidence_not_fixed_api_shapes_or_names():
    combined = "\n".join(
        (V1 / name).read_text(encoding="utf-8")
        for name in ("README.md", "README.en.md")
    )

    for required in (
        "公开数值或导数声明",
        "独立",
        "集成证据",
        "端到端",
        "能力提升",
        "public numerical or derivative claim",
        "independent",
        "integration evidence",
        "end-to-end",
        "capability-improvement",
        "故障模式",
        "failure modes",
        "相同函数值语义",
        "same value semantics",
    ):
        assert required in combined

    for forbidden in (
        "prepare(envelope",
        "entry count",
        "固定接口数量",
        "固定 signature",
        "JSON Schema",
        "min_workflows",
        "min_evidence",
        "默认 float64",
    ):
        assert forbidden not in combined


def test_v1_avoids_internal_role_jargon_and_undefined_api_stability():
    combined = "\n".join(
        (V1 / name).read_text(encoding="utf-8")
        for name in ("README.md", "README.en.md", "REFERENCES.md")
    )

    for forbidden in (
        "Candidate",
        "Solver",
        "Examiner",
        "ADCT",
        "稳定公开入口",
        "stable public entry points",
    ):
        assert forbidden not in combined

    for required in (
        "代表性",
        "下游",
        "对照",
        "合理缩小",
        "representative",
        "downstream",
        "comparator",
        "scaled-down",
    ):
        assert required in combined


def test_v1_constraints_and_non_goals_are_narrow_and_reviewable():
    chinese = (V1 / "README.md").read_text(encoding="utf-8")
    english = (V1 / "README.en.md").read_text(encoding="utf-8")
    combined = chinese + "\n" + english

    for required in (
        "客观外部边界",
        "明确、狭窄",
        "不得规定 API、求导路线或能力范围",
        "objective external boundaries",
        "explicit, narrow",
        "must not prescribe an API, differentiation route, or capability scope",
    ):
        assert required in combined


def test_v1_requires_active_literature_and_real_workflow_discovery():
    chinese = (V1 / "README.md").read_text(encoding="utf-8")
    english = (V1 / "README.en.md").read_text(encoding="utf-8")
    references = (V1 / "REFERENCES.md").read_text(encoding="utf-8")

    for required in (
        "主动检索相关文献、公开研究代码和可复现案例",
        "工作流程不应只从原软件示例中选择",
        "actively search the relevant literature, public research code, and reproducible cases",
        "Workflows must not be selected only from original-software examples",
    ):
        assert required in chinese + "\n" + english

    for required in (
        "primary papers",
        "public research code",
        "reproducible studies",
        "must actively continue researching beyond this list",
    ):
        assert required in references


def test_v1_files_use_only_the_authority_placeholder_set():
    placeholder = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
    expected = {
        "{{SOFTWARE}}",
        "{{VERSION}}",
        "{{REPOSITORY}}",
        "{{REVISION}}",
        "{{LICENSE}}",
    }
    observed = set()
    for path in V1.iterdir():
        observed.update(placeholder.findall(path.read_text(encoding="utf-8")))
    assert observed == expected


def _render_v1_problem(
    destination: Path,
    *,
    constraints: str = "[]",
    non_goals: str = "[]",
) -> None:
    destination.mkdir()
    values = {
        "{{SOFTWARE}}": "ExampleHost",
        "{{VERSION}}": "1.2.3",
        "{{REPOSITORY}}": "https://example.invalid/example-host.git",
        "{{REVISION}}": "0123456789abcdef",
        "{{LICENSE}}": "BSD-3-Clause",
    }
    for source in V1.iterdir():
        text = source.read_text(encoding="utf-8")
        for placeholder, value in values.items():
            text = text.replace(placeholder, value)
        if source.name == "problem.toml":
            text = text.replace("constraints = []", f"constraints = {constraints}")
            text = text.replace("non_goals = []", f"non_goals = {non_goals}")
        (destination / source.name).write_text(text, encoding="utf-8")


def _run_v1_validator(problem_root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(V1_VALIDATOR),
            "--expected-template-id",
            "open-ad-problem-v1",
            str(problem_root),
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def test_v1_validator_accepts_exact_instantiation_and_narrow_author_fields(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(
        problem,
        constraints='["Linux is the currently available build platform."]',
        non_goals='["GPU execution is not required in this release."]',
    )

    result = _run_v1_validator(problem)

    assert result.returncode == 0, result.stderr
    assert "PASS:" in result.stdout


def test_v1_validator_rejects_non_string_constraints(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem, constraints='["bounded compute", 4]')

    result = _run_v1_validator(problem)

    assert result.returncode == 1
    assert "constraints must be a list of non-empty strings" in result.stderr


def test_v1_validator_rejects_modified_normative_content(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem)
    readme = problem / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\nExtra rule.\n", encoding="utf-8")

    result = _run_v1_validator(problem)

    assert result.returncode == 1
    assert "README.md does not exactly instantiate canonical template" in result.stderr


def test_v1_validator_rejects_extra_files_and_unresolved_placeholders(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem)
    (problem / "notes.md").write_text("not part of the Problem contract\n", encoding="utf-8")
    references = problem / "REFERENCES.md"
    references.write_text(
        references.read_text(encoding="utf-8") + "\n{{UNRESOLVED}}\n",
        encoding="utf-8",
    )

    result = _run_v1_validator(problem)

    assert result.returncode == 1
    assert "unexpected top-level entries: notes.md" in result.stderr
    assert "REFERENCES.md has unresolved placeholder(s): {{UNRESOLVED}}" in result.stderr


def test_v1_validator_allows_reference_curation_after_instantiation(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem)
    references = problem / "REFERENCES.md"
    references.write_text(
        references.read_text(encoding="utf-8")
        + "\n- https://example.invalid/paper — evidences a real downstream use.\n",
        encoding="utf-8",
    )

    result = _run_v1_validator(problem)

    assert result.returncode == 0, result.stderr


def test_v1_validator_rejects_changes_to_shared_toml_contract(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem)
    problem_toml = problem / "problem.toml"
    problem_toml.write_text(
        problem_toml.read_text(encoding="utf-8").replace(
            "end_to_end_workflow = true", "end_to_end_workflow = 1"
        ),
        encoding="utf-8",
    )

    result = _run_v1_validator(problem)

    assert result.returncode == 1
    assert "problem.toml does not semantically instantiate canonical template" in result.stderr


def test_v1_validator_rejects_unknown_template_id(tmp_path):
    problem = tmp_path / "problem"
    _render_v1_problem(problem)
    problem_toml = problem / "problem.toml"
    problem_toml.write_text(
        problem_toml.read_text(encoding="utf-8").replace(
            'template_id = "open-ad-problem-v1"', 'template_id = "open-ad-problem-v9"'
        ),
        encoding="utf-8",
    )

    result = _run_v1_validator(problem)

    assert result.returncode == 1
    assert "not a canonical template" in result.stderr


def test_v1_rules_are_constant_free_and_route_neutral():
    chinese = (V1 / "README.md").read_text(encoding="utf-8")
    english = (V1 / "README.en.md").read_text(encoding="utf-8")

    zh_headings = [line for line in chinese.splitlines() if line.startswith("#")]
    en_headings = [line for line in english.splitlines() if line.startswith("#")]
    assert [h.count("#") for h in zh_headings] == [h.count("#") for h in en_headings]
    assert sum(l.startswith("- ") for l in chinese.splitlines()) == sum(
        l.startswith("- ") for l in english.splitlines()
    )

    rules = [l for l in (chinese + english).splitlines() if l.startswith("- ")]
    assert not any(re.search(r"[0-9]", l) for l in rules)
    for forbidden in ("float64", "DEVELOPMENT.md", "Claude", "Codex", "[floors]"):
        assert forbidden not in chinese + english, forbidden
