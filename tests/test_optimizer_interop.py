"""Public mechanical tests for the SciPy-only optimizer pilot."""

from __future__ import annotations

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.optimize import OptimizeResult

from ad_shadows_bench.optimizer_interop import (
    ObjectiveOracle,
    OptimizerAdapter,
    ParameterSpace,
)
from ad_shadows_bench import optimizer_pilot_cases
from tools.run_optimizer_pilot import _load_oracle, _outside_repo, main


class OptimizerInteropUnitTests(unittest.TestCase):
    def test_value_gradient_callbacks_and_result_normalization(self):
        calls = {"value": 0, "gradient": 0}

        def value(x):
            calls["value"] += 1
            return 0.5 * float(np.dot(x, x))

        def gradient(x):
            calls["gradient"] += 1
            return np.asarray(x, dtype=np.float64)

        oracle = ObjectiveOracle("public-quadratic-smoke", value, gradient)
        space = ParameterSpace(
            x0=np.asarray([1.5, -1.0]),
            bounds=((-2.0, 2.0), (-2.0, 2.0)),
            constraints=(),
            parameterization="identity smoke coordinate",
        )
        result = OptimizerAdapter(
            method="L-BFGS-B",
            options={"maxiter": 20, "ftol": 1e-14, "gtol": 1e-12},
        ).optimize(oracle, space)

        self.assertTrue(result.status["success"])
        self.assertGreater(calls["gradient"], 0)
        self.assertGreater(result.evaluations["gradient_callbacks"], 0)
        self.assertEqual(result.second_order, "not_used")
        self.assertIsInstance(result.raw_result, OptimizeResult)
        record = result.to_record()
        self.assertEqual(
            set(record),
            {
                "x",
                "objective",
                "status",
                "iterations",
                "evaluations",
                "backend",
                "method",
                "second_order",
                "raw_scipy_result",
            },
        )
        self.assertIn("x", record["raw_scipy_result"])
        self.assertIn("fun", record["raw_scipy_result"])

    def test_generic_layer_contains_no_host_policy(self):
        source = Path(__file__).parents[1] / "src/ad_shadows_bench/optimizer_interop.py"
        text = source.read_text(encoding="utf-8").lower()
        for forbidden in (
            "quspin_fixture",
            "fipy_fixture",
            "q2_",
            "lin_tol",
            "linearpcgsolver",
            "ent_entropy",
            "expm_multiply",
        ):
            self.assertNotIn(forbidden, text)

    def test_cli_rejects_symlink_back_into_repository(self):
        repository = Path(__file__).parents[1].resolve()
        with tempfile.TemporaryDirectory(dir="/tmp") as scratch:
            link = Path(scratch) / "repository-link"
            link.symlink_to(repository, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "outside the repository"):
                _outside_repo(str(link / "pilot.json"))

    def test_cli_rejects_repository_output_before_loading_oracle(self):
        repository = Path(__file__).parents[1]
        argv = [
            "run_optimizer_pilot.py",
            "--case",
            "quspin",
            "--oracle-factory",
            "candidate_provider:build_oracle",
            "--out",
            str(repository / "refused-pilot.json"),
        ]
        with patch("sys.argv", argv), patch(
            "tools.run_optimizer_pilot._load_oracle"
        ) as load_oracle:
            with self.assertRaisesRegex(ValueError, "outside the repository"):
                main()
        load_oracle.assert_not_called()


class PublicInjectionWiringTests(unittest.TestCase):
    def test_cross_case_oracle_identity_is_rejected_before_host_loading(self):
        oracle = ObjectiveOracle(
            optimizer_pilot_cases.CASE_OBJECTIVE_IDS["fipy"],
            lambda x: 0.5 * float(np.dot(x, x)),
            lambda x: np.asarray(x, dtype=np.float64),
        )
        with self.assertRaisesRegex(ValueError, "requires objective_id"):
            optimizer_pilot_cases.build_pilot_case("quspin", oracle)

    def test_cli_loads_an_installed_oracle_factory(self):
        oracle = ObjectiveOracle(
            "synthetic-cli-wiring",
            lambda x: 0.5 * float(np.dot(x, x)),
            lambda x: np.asarray(x, dtype=np.float64),
        )
        module = SimpleNamespace(build_oracle=lambda case: oracle)
        with patch("tools.run_optimizer_pilot.importlib.import_module", return_value=module):
            loaded = _load_oracle("candidate_provider:build_oracle", "quspin")
        self.assertIs(loaded, oracle)

    def test_injected_oracle_wiring_is_not_host_evidence(self):
        calls = {"value": 0, "gradient": 0}

        def value(x):
            calls["value"] += 1
            return 0.5 * float(np.dot(x, x))

        def gradient(x):
            calls["gradient"] += 1
            return np.asarray(x, dtype=np.float64)

        oracle = ObjectiveOracle(
            optimizer_pilot_cases.CASE_OBJECTIVE_IDS["quspin"], value, gradient
        )
        configuration = {
            "objective": oracle,
            "parameter_space": ParameterSpace(
                x0=np.asarray([0.5, -0.25]),
                parameterization="synthetic test coordinate",
            ),
            "optimizer": OptimizerAdapter(method="L-BFGS-B", options={"maxiter": 20}),
            "metadata": {
                "case": "quspin",
                "second_order": "not_used",
                "host_run_status": "synthetic_wiring_not_host_evidence",
            },
        }
        with patch.object(
            optimizer_pilot_cases, "_quspin_case", return_value=configuration
        ) as builder:
            run = optimizer_pilot_cases.run_pilot_case("quspin", oracle)

        metadata = run["metadata"]
        result = run["optimization_result"]

        builder.assert_called_once_with(oracle)
        self.assertEqual(metadata["case"], "quspin")
        self.assertEqual(metadata["second_order"], "not_used")
        self.assertEqual(
            metadata["host_run_status"], "synthetic_wiring_not_host_evidence"
        )
        self.assertEqual(result.second_order, "not_used")
        self.assertTrue(result.status["success"], result.status)
        self.assertGreater(calls["gradient"], 0)
        self.assertGreater(calls["value"], 0)
        self.assertIsInstance(result.raw_result, OptimizeResult)
        self.assertTrue(np.all(np.isfinite(result.x)))
        self.assertTrue(np.isfinite(result.objective))
        self.assertIsNotNone(result.iterations)

    def test_public_pilot_surface_has_no_restricted_candidate_locators(self):
        repository = Path(__file__).parents[1]
        public_surface = (
            repository / "src/ad_shadows_bench/optimizer_pilot_cases.py",
            repository / "tools/run_optimizer_pilot.py",
            repository / "docs/optimizer-interoperability-pilot.md",
        )
        for source in public_surface:
            text = source.read_text(encoding="utf-8")
            with self.subTest(source=source.name):
                self.assertNotRegex(text, r"\b[A-Za-z0-9_]+-ad\b")
                self.assertNotRegex(text, r"\b[0-9a-f]{40}\b")
                self.assertNotRegex(text, r"(?:/home/|[A-Za-z]:[\\/])")


if __name__ == "__main__":
    unittest.main()
