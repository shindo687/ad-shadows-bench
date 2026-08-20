"""Public mechanical tests for the SciPy-only optimizer pilot."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.optimize import OptimizeResult

from ad_shadows_bench.optimizer_interop import (
    ObjectiveOracle,
    OptimizerAdapter,
    ParameterSpace,
)
from ad_shadows_bench.optimizer_pilot_cases import run_pilot_case
from tools.run_optimizer_pilot import _outside_repo


SELECTED_CASE = os.environ.get("ADSHADOW_OPTIMIZER_PILOT_CASE")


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


class SelectedPublicPilotIntegrationTest(unittest.TestCase):
    @unittest.skipUnless(
        SELECTED_CASE in {"quspin", "fipy"},
        "set ADSHADOW_OPTIMIZER_PILOT_CASE to a pinned host case",
    )
    def test_selected_public_objective_terminates_with_gradient(self):
        run = run_pilot_case(SELECTED_CASE)
        metadata = run["metadata"]
        result = run["optimization_result"]

        self.assertEqual(metadata["case"], SELECTED_CASE)
        self.assertEqual(metadata["second_order"], "not_used")
        self.assertEqual(result.second_order, "not_used")
        self.assertTrue(result.status["success"], result.status)
        self.assertGreater(result.evaluations["gradient_callbacks"], 0)
        self.assertGreater(result.evaluations["value_callbacks"], 0)
        self.assertIsInstance(result.raw_result, OptimizeResult)
        self.assertTrue(np.all(np.isfinite(result.x)))
        self.assertTrue(np.isfinite(result.objective))
        self.assertIsNotNone(result.iterations)
        self.assertEqual(metadata["bounds"], None)
        self.assertEqual(metadata["constraints"], [])
        self.assertIn(
            "host-specific consumer case builder",
            metadata["ownership"].values(),
        )


if __name__ == "__main__":
    unittest.main()
