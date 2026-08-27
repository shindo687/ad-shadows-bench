"""Mechanical controls for the public full-package task template."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np


REPOSITORY = Path(__file__).parents[1]
TEMPLATE = REPOSITORY / "templates/adct-task-repo"
sys.path.insert(0, str(TEMPLATE))
SPEC = importlib.util.spec_from_file_location(
    "_adct_package_template_sanity", TEMPLATE / "sanity_check.py"
)
if SPEC is None or SPEC.loader is None:  # pragma: no cover - repository defect
    raise RuntimeError("cannot load public task-template sanity checker")
SANITY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SANITY)


class _Entry:
    name = "objective"
    constant_names = ("observations",)

    def prepare(self, constants):
        return constants

    def value(self, state, x):
        return np.asarray(np.dot(x, state["observations"]), dtype=np.float64)

    def jacobian(self, state, x):
        return np.asarray(state["observations"], dtype=np.float64)


class _Package:
    name = "candidate"
    version = "0.1"

    def __init__(self, entries=("objective",)):
        self._entries = entries
        self._entry = _Entry()

    def entries(self):
        return self._entries

    def entry(self, name):
        if name != "objective":
            raise KeyError(name)
        return self._entry

    def declaration(self):
        return {}

    def describe(self):
        return {}

    def framework(self):
        return "synthetic-framework"

    def native(self, name):
        if name != "objective":
            raise KeyError(name)
        return lambda x, constants: np.dot(x, constants["observations"])


def _scope():
    return {
        "task_id": "ADCT-SYNTHETIC",
        "required_entries": [
            {
                "entry_id": "objective",
                "scientific_api": {
                    "qualified_name": "candidate_pkg.objective"
                },
                "native_differentiable_target_refs": ["parameters"],
            }
        ],
    }


def _fixture():
    return {
        "task_id": "ADCT-SYNTHETIC",
        "factory_name": "build",
        "unknown_entry_sentinel": "not_an_entry",
        "symbols": {"N": 2},
        "entries": {
            "objective": {
                "constant_names": ["observations"],
                "diff_var": {
                    "value": [1.0, 2.0],
                    "shape": ["N"],
                    "dtype": "float64",
                    "legality_basis": "Synthetic legal structural input.",
                },
                "expected_value": {"shape": [], "dtype": "float64"},
                "expected_jacobian": {"shape": ["N"], "dtype": "float64"},
                "native_path_required": True,
                "native_differentiable_inputs": ["parameters"],
            }
        },
        "constants": {
            "observations": {
                "value": [3.0, 4.0],
                "shape": ["N"],
                "dtype": "float64",
                "legality_basis": "Synthetic legal prepared input.",
            }
        },
    }


def _module(package=None, include_science=True):
    attributes = {
        "__name__": "candidate_pkg",
        "build": lambda: package or _Package(),
    }
    if include_science:
        attributes["objective"] = lambda parameters, observations: np.dot(
            parameters, observations
        )
    return SimpleNamespace(**attributes)


class PackageTemplateSanityControls(unittest.TestCase):
    def _run(self, *, scope=None, fixture=None, module=None, probe=None):
        scope = _scope() if scope is None else scope
        fixture = _fixture() if fixture is None else fixture
        module = _module() if module is None else module
        if probe is None:
            probe = lambda framework, native, x, constants, targets: {
                target: True for target in targets
            }
        with patch.object(SANITY, "NATIVE_DERIVATIVE_PROBE_INSTANTIATED", True), patch.object(
            SANITY, "_load_scope", return_value=scope
        ), patch.object(SANITY, "_load_fixture", return_value=fixture), patch.object(
            SANITY, "_load_module", return_value=module
        ), patch.object(
            SANITY,
            "_native_derivative_probe",
            side_effect=probe,
        ):
            return SANITY.run("candidate_pkg", False, Path("fixture"), Path("scope"))

    def test_positive_exact_package(self):
        self.assertEqual(self._run(), 0)

    def test_non_frozen_scope_is_rejected(self):
        example = json.loads(
            (TEMPLATE / "PACKAGE_SCOPE.example.json").read_text(encoding="utf-8")
        )
        self.assertEqual(example["scope_status"], "draft")
        with self.subTest(control="wrong-status"):
            with self.assertRaisesRegex(ValueError, "not frozen"):
                with patch.object(
                    SANITY,
                    "distribution_version",
                    return_value=SANITY.EXPECTED_JSONSCHEMA_VERSION,
                ):
                    scope_path = TEMPLATE / "PACKAGE_SCOPE.example.json"
                    SANITY._load_scope(scope_path)

    def test_candidate_extra_entry_is_rejected(self):
        package = _Package(entries=("objective", "candidate_extra"))
        with self.assertRaisesRegex(ValueError, "frozen required-entry"):
            self._run(module=_module(package=package))

    def test_fixture_missing_entry_is_rejected(self):
        fixture = _fixture()
        fixture["entries"] = {}
        with self.assertRaisesRegex(ValueError, "fixture does not cover exact"):
            self._run(fixture=fixture)

    def test_fixture_extra_entry_is_rejected(self):
        fixture = _fixture()
        fixture["entries"]["fixture_extra"] = copy.deepcopy(
            fixture["entries"]["objective"]
        )
        with self.assertRaisesRegex(ValueError, "fixture does not cover exact"):
            self._run(fixture=fixture)

    def test_native_target_mismatch_is_rejected(self):
        fixture = _fixture()
        fixture["entries"]["objective"]["native_differentiable_inputs"] = [
            "wrong_target"
        ]
        with self.assertRaisesRegex(ValueError, "native targets differ"):
            self._run(fixture=fixture)

    def test_native_probe_must_cover_exact_targets(self):
        with self.assertRaisesRegex(TypeError, "probe must cover exact targets"):
            self._run(probe=lambda framework, native, x, constants, targets: {})

    def test_missing_scientific_api_is_rejected(self):
        with self.assertRaisesRegex(TypeError, "scientific API export"):
            self._run(module=_module(include_science=False))

    def test_authoring_skill_has_the_reviewed_route_open_reference(self):
        skill_directory = REPOSITORY / "archive/skills/adct-package-author"
        self.assertEqual(
            [path.name for path in sorted(skill_directory.iterdir())],
            ["SKILL.md", "references"],
        )
        self.assertEqual(
            [
                path.name
                for path in sorted((skill_directory / "references").iterdir())
            ],
            ["route-open-v0.4.md", "route-open-v1.0.md", "task-orchestrator.md"],
        )
        digest = hashlib.sha256((skill_directory / "SKILL.md").read_bytes()).hexdigest()
        boundary = (REPOSITORY / "templates/adct-task-repo/SOURCE_BOUNDARY.md").read_text(
            encoding="utf-8"
        )
        current = boundary.split(
            "## 2026-08-22 workflow-contract boundary repair", maxsplit=1
        )[-1]
        self.assertIn(
            f"| `skills/adct-package-author/SKILL.md` | `{digest}` |",
            current,
        )
        pressure_note = (
            REPOSITORY
            / "evidence/probes/2026-08-22-adct-author-skill-workflow-boundary.md"
        )
        pressure_digest = hashlib.sha256(pressure_note.read_bytes()).hexdigest()
        self.assertIn(
            "ad-shadows-bench:evidence/probes/"
            "2026-08-22-adct-author-skill-workflow-boundary.md",
            current,
        )
        self.assertIn(pressure_digest, current)

    def test_legacy_strategy_and_native_requirements_remain_v03_only(self):
        skill = (
            REPOSITORY / "archive/skills/adct-package-author/SKILL.md"
        ).read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "Use the existing `execution_route` record to make one explicit strategy decision",
            skill,
        )
        self.assertIn(
            "V0.3 branch:** the accepted strategy section below remains mandatory",
            skill,
        )
        self.assertIn(
            "For v0.3, instantiate the unchanged schema, fixture native fields",
            skill,
        )
        self.assertIn("For v0.4,", skill)
        self.assertIn("`second_order_adapter_pending`", skill)


if __name__ == "__main__":
    unittest.main()
