"""Isolation controls for an instantiated route-open v1.0 task directory."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).parents[1]
V1 = REPOSITORY / "templates/adct-task-repo/route-open-v1.0"
V04 = REPOSITORY / "templates/adct-task-repo/route-open-v0.4"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_self_contained_test", V1 / "verify_scope_v1.py")
V04_SCOPE = _load_module(
    "_adct_scope_v04_self_contained_test", V04 / "verify_scope_v0_4.py"
)


class V1OnlyIsolationControls(unittest.TestCase):
    def _copy_v1(self, temporary: str) -> Path:
        isolated = Path(temporary) / "route-open-v1.0"
        shutil.copytree(V1, isolated)
        return isolated

    def _run(self, isolated: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, *arguments],
            cwd=isolated,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_scope_validator_runs_without_sibling_template_versions(self):
        with tempfile.TemporaryDirectory() as temporary:
            isolated = self._copy_v1(temporary)
            result = self._run(
                isolated,
                "verify_scope_v1.py",
                "PACKAGE_SCOPE.v1.0.example.json",
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_all_public_v1_entrypoints_run_in_v1_only_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            isolated = self._copy_v1(temporary)
            commands = {
                "scope": (
                    "verify_scope_v1.py",
                    "PACKAGE_SCOPE.v1.0.example.json",
                ),
                "candidate route": (
                    "verify_route_contract_v1.py",
                    "--scope",
                    "PACKAGE_SCOPE.v1.0.example.json",
                    "--policy",
                    "ROUTE_POLICY.example.json",
                    "--declaration",
                    "ROUTE_DECLARATION.example.json",
                    "--delivery",
                    "CANDIDATE_DELIVERY.example.json",
                    "--issuance-receipt",
                    "ISSUANCE_RECEIPT.example.json",
                ),
                "engineering receipt": (
                    "verify_route_contract_v1.py",
                    "--engineering-receipt",
                    "ENGINEERING_REVIEW_RECEIPT.example.json",
                    "--engineering-expected-authority",
                    "ENGINEERING_EXPECTED_AUTHORITY.example.json",
                ),
                "review ledger": ("verify_review_ledger_v1.py",),
                "issuance": ("verify_issuance_v1.py", "--self-test"),
                "examiner handoff": (
                    "examiner_handoff.py",
                    ".",
                    "--validate",
                    "EXAMINER_HANDOFF.json",
                ),
                "public sanity": ("sanity_check_route_open.py",),
                "version dispatch": (
                    "-c",
                    "import json, version_dispatch as d; "
                    "x=json.load(open('PACKAGE_SCOPE.v1.0.example.json')); "
                    "assert d.scope_validation_errors(x) == ([], [])",
                ),
                "materialize": ("materialize_examples.py",),
                "materialize check": ("materialize_examples.py", "--check"),
            }
            for name, command in commands.items():
                with self.subTest(name=name):
                    result = self._run(isolated, *command)
                    self.assertEqual(
                        result.returncode,
                        0,
                        result.stdout + result.stderr,
                    )

    def test_v1_only_validators_reject_adversarial_contract_mutations(self):
        with tempfile.TemporaryDirectory() as temporary:
            isolated = self._copy_v1(temporary)

            scope = json.loads(
                (isolated / "PACKAGE_SCOPE.v1.0.example.json").read_text()
            )
            scope["coverage_summary"]["required_entry_total"] += 1
            (isolated / "invalid-scope.json").write_text(json.dumps(scope))

            policy = json.loads((isolated / "ROUTE_POLICY.example.json").read_text())
            policy["task_id"] = "wrong-task"
            (isolated / "invalid-policy.json").write_text(json.dumps(policy))

            ledger = json.loads(
                (isolated / "REVIEW_LEDGER.example.json").read_text()
            )
            ledger["product_coverage"].pop()
            (isolated / "invalid-ledger.json").write_text(json.dumps(ledger))

            handoff = json.loads((isolated / "EXAMINER_HANDOFF.json").read_text())
            handoff["private_oracle"] = "forbidden"
            (isolated / "invalid-handoff.json").write_text(json.dumps(handoff))

            commands = {
                "scientific closure": (
                    "verify_scope_v1.py",
                    "invalid-scope.json",
                ),
                "route binding": (
                    "verify_route_contract_v1.py",
                    "--scope",
                    "PACKAGE_SCOPE.v1.0.example.json",
                    "--policy",
                    "invalid-policy.json",
                ),
                "ledger closure": (
                    "verify_review_ledger_v1.py",
                    "--scope",
                    "PACKAGE_SCOPE.v1.0.example.json",
                    "--ledger",
                    "invalid-ledger.json",
                ),
                "handoff disclosure boundary": (
                    "examiner_handoff.py",
                    ".",
                    "--validate",
                    "invalid-handoff.json",
                ),
            }
            for name, command in commands.items():
                with self.subTest(name=name):
                    result = self._run(isolated, *command)
                    self.assertNotEqual(result.returncode, 0)

    def test_embedded_scientific_closure_matches_v04_semantics(self):
        mutations = {
            "baseline": lambda scope: None,
            "coverage total": lambda scope: scope["coverage_summary"].__setitem__(
                "required_entry_total", 2
            ),
            "mapping cardinality": lambda scope: scope["required_entries"][0].__setitem__(
                "mapping_kind", "multiple_host_interfaces_to_one_entry"
            ),
            "native target order": lambda scope: scope["required_entries"][0].__setitem__(
                "native_differentiable_target_refs", ["observations"]
            ),
            "product order": lambda scope: scope["required_entries"][0].__setitem__(
                "required_products", ["value", "vjp", "gradient"]
            ),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                candidate = copy.deepcopy(SCOPE.EXAMPLE)
                mutation(candidate)
                projected = SCOPE._v04_projection(candidate)
                self.assertEqual(V04_SCOPE.schema_errors(projected), [])
                self.assertEqual(
                    SCOPE._v04_semantic_errors(candidate),
                    V04_SCOPE.semantic_errors(projected),
                )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
