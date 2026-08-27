from __future__ import annotations

import hashlib
import re
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "templates" / "open-ad-problem"
V1 = ROOT / "templates" / "open-ad-problem-v1"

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
    assert problem["template_id"] == "open-ad-problem-v1"
    assert set(problem["required_delivery"]) == {
        "installable_package",
        "documented_public_api",
        "formal_documentation",
        "correctness_tests",
        "reproducible_workflow",
    }


def test_v1_product_contract_is_ecosystem_native_and_interface_open():
    chinese = (V1 / "README.md").read_text(encoding="utf-8")
    english = (V1 / "README.en.md").read_text(encoding="utf-8")
    combined = chinese + "\n" + english

    for required in (
        "主要用户生态",
        "公开 API 命名",
        "自主设计",
        "正式软件文档",
        "## 工作检查清单",
        "API Reference",
        "函数值和导数",
        "复用",
        "重新实现",
        "非玩具",
        "primary user ecosystem",
        "public API naming",
        "autonomously design",
        "formal software documentation",
        "## Working checklist",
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
    ):
        assert forbidden not in combined


def test_v1_requires_evidence_not_fixed_api_shapes_or_names():
    combined = "\n".join(
        (V1 / name).read_text(encoding="utf-8")
        for name in ("README.md", "README.en.md")
    )

    for required in (
        "公开数值能力",
        "独立",
        "集成测试",
        "端到端",
        "能力提升",
        "public numerical capabilities",
        "independent",
        "integration tests",
        "end-to-end",
        "capability improvement",
    ):
        assert required in combined

    for forbidden in (
        "prepare(envelope",
        "entry count",
        "固定接口数量",
        "固定 signature",
        "JSON Schema",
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
        "可测",
        "representative",
        "downstream",
        "baseline",
        "measurable",
    ):
        assert required in combined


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
