from __future__ import annotations

import re
import tomllib
from pathlib import Path

from tools.validate_open_ad_problem import instantiate_template, validate_problem


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "templates" / "open-ad-problem-v2"

VALUES = {
    "SOFTWARE": "ExampleSolver",
    "VERSION": "1.2.3",
    "REPOSITORY": "https://example.org/example-solver.git",
    "REVISION": "0123456789abcdef0123456789abcdef01234567",
    "LICENSE": "BSD-3-Clause",
}


def write_v2_problem(destination: Path) -> None:
    destination.mkdir()
    for source in V2.iterdir():
        rendered = instantiate_template(source.read_text(encoding="utf-8"), VALUES)
        (destination / source.name).write_text(rendered, encoding="utf-8")


def test_v2_template_is_a_four_file_brief_with_author_arrays():
    assert {path.name for path in V2.iterdir()} == {
        "README.md",
        "README.en.md",
        "REFERENCES.md",
        "problem.toml",
    }
    problem = tomllib.loads((V2 / "problem.toml").read_text(encoding="utf-8"))
    assert problem["format_version"] == 2
    assert problem["template_id"] == "open-ad-problem-v2"
    assert problem["constraints"] == [] and problem["non_goals"] == []
    assert "floors" not in problem
    assert set(problem["required_delivery"]) == {
        "installable_package",
        "audit_document",
        "documented_public_api",
        "formal_documentation",
        "correctness_tests",
        "end_to_end_workflow",
    }
    assert all(value is True for value in problem["required_delivery"].values())


def test_v2_files_use_only_the_authority_placeholder_set():
    placeholder = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
    observed = set()
    for path in V2.iterdir():
        observed.update(placeholder.findall(path.read_text(encoding="utf-8")))
    assert observed == {
        "{{SOFTWARE}}",
        "{{VERSION}}",
        "{{REPOSITORY}}",
        "{{REVISION}}",
        "{{LICENSE}}",
    }


def test_v2_readme_is_audit_anchored_and_constant_free():
    zh = (V2 / "README.md").read_text(encoding="utf-8")
    en = (V2 / "README.en.md").read_text(encoding="utf-8")

    zh_headings = [line for line in zh.splitlines() if line.startswith("#")]
    en_headings = [line for line in en.splitlines() if line.startswith("#")]
    assert len(zh_headings) == len(en_headings)
    assert [h.count("#") for h in zh_headings] == [h.count("#") for h in en_headings]
    assert sum(l.startswith("- ") for l in zh.splitlines()) == sum(
        l.startswith("- ") for l in en.splitlines()
    )

    for required in (
        "## 求导审计",
        "`AUDIT.md`",
        "## 工作 checklist",
        "## 验收边界",
        "支持表",
        "构成范围不足",
        "无 AD 对照",
        "本软件线的约束与非目标",
    ):
        assert required in zh, required
    for required in (
        "## Differentiation audit",
        "`AUDIT.md`",
        "## Working checklist",
        "## Acceptance boundary",
        "support table",
        "constitutes insufficient scope",
        "no-AD comparator",
        "Constraints and non-goals",
    ):
        assert required in en, required

    # No numeric floors, route preferences, or product names in the rules.
    rules = [l for l in (zh + en).splitlines() if l.startswith("- ")]
    assert not any(re.search(r"[0-9]", l) for l in rules)
    for forbidden in ("JAX", "float64", "DEVELOPMENT.md", "Claude", "Codex", "[floors]"):
        assert forbidden not in zh + en, forbidden


def test_v2_instantiation_passes_and_author_arrays_are_free(tmp_path: Path):
    problem = tmp_path / "problem"
    write_v2_problem(problem)
    assert validate_problem(problem) == []

    toml_path = problem / "problem.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8")
        .replace("constraints = []", 'constraints = ["Runtime must not require a GPU."]')
        .replace("non_goals = []", 'non_goals = ["Differentiation through the plotting layer."]'),
        encoding="utf-8",
    )
    assert validate_problem(problem) == []


def test_v2_author_arrays_must_be_string_arrays(tmp_path: Path):
    problem = tmp_path / "problem"
    write_v2_problem(problem)
    toml_path = problem / "problem.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8").replace("constraints = []", "constraints = [1]"),
        encoding="utf-8",
    )
    errors = validate_problem(problem)
    assert any("constraints must be an array of non-empty strings" in e for e in errors)


def test_v2_required_delivery_and_readme_are_not_author_editable(tmp_path: Path):
    problem = tmp_path / "problem"
    write_v2_problem(problem)
    toml_path = problem / "problem.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8").replace(
            "audit_document = true", "audit_document = false"
        ),
        encoding="utf-8",
    )
    assert "problem.toml does not semantically instantiate canonical template" in validate_problem(problem)

    write_v2_problem(tmp_path / "problem2")
    readme = tmp_path / "problem2" / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n## 本软件线附加要求\n\n额外规则。\n",
        encoding="utf-8",
    )
    errors = validate_problem(tmp_path / "problem2")
    assert any("README.md" in e and "canonical template" in e for e in errors)


def test_unknown_template_id_is_rejected(tmp_path: Path):
    problem = tmp_path / "problem"
    write_v2_problem(problem)
    toml_path = problem / "problem.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8").replace(
            'template_id = "open-ad-problem-v2"', 'template_id = "open-ad-problem-v9"'
        ),
        encoding="utf-8",
    )
    errors = validate_problem(problem)
    assert any("not a canonical template" in e for e in errors)
