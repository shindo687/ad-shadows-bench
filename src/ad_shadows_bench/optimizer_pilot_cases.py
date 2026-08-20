"""Public host-case configuration for the SciPy optimizer pilot.

This module owns only public host coordinates, starts, and stopping controls.
An installed, candidate-visible caller supplies the ``ObjectiveOracle``; this
repository neither locates candidate sources nor turns synthetic wiring into
host-run evidence.
"""

from __future__ import annotations

import importlib.metadata
import platform
from typing import Any

import numpy as np

from ad_shadows_bench.optimizer_interop import (
    ObjectiveOracle,
    OptimizerAdapter,
    ParameterSpace,
)


SECOND_ORDER_NOT_USED = "not_used"

CASE_OBJECTIVE_IDS = {
    "quspin": "ADBC-QUSPIN-02:optimizer:u/P=8",
    "fipy": "ADBC-FIPY-01:optimizer:q/N=8",
}

QUSPIN_HOST_VERSIONS = {
    "python": "3.12.13",
    "numpy": "2.5.2",
    "scipy": "1.18.0",
    "quspin": "1.0.1",
    "quspin-extensions": "0.1.8",
    "parallel-sparse-tools": "0.2.5",
}
FIPY_HOST_VERSIONS = {
    "python": "3.12.8",
    "numpy": "2.5.2",
    "scipy": "1.18.0",
    "FiPy": "4.0.3",
}


def _environment(required: dict[str, str]) -> dict[str, str]:
    observed = {"python": platform.python_version()}
    observed.update(
        {
            distribution: importlib.metadata.version(distribution)
            for distribution in required
            if distribution != "python"
        }
    )
    if observed != required:
        raise RuntimeError(
            "optimizer pilot environment mismatch: expected %r, observed %r"
            % (required, observed)
        )
    return observed


def _require_objective(oracle: ObjectiveOracle) -> ObjectiveOracle:
    if not isinstance(oracle, ObjectiveOracle):
        raise TypeError("pilot objective must be an injected ObjectiveOracle")
    if oracle.second_order != SECOND_ORDER_NOT_USED:
        raise ValueError("the SciPy pilot requires second_order='not_used'")
    return oracle


def _common_metadata(environment: dict[str, str]) -> dict[str, Any]:
    return {
        "record_status": "non_authoritative_public_pilot",
        "host_run_status": "pending_installed_candidate_visible_provider",
        "backend": "scipy.optimize.minimize",
        "second_order": SECOND_ORDER_NOT_USED,
        "objective_provider": "caller_injected_ObjectiveOracle",
        "ownership": {
            "objective_and_gradient": "installed candidate-visible caller",
            "parameterization_x0_constraints_and_tolerances": "host-specific consumer case builder",
            "optimizer_invocation_and_result_normalization": "optimizer_interop.py",
            "shared_core": "not required for this consumer-side pilot",
        },
    }


def _quspin_case(oracle: ObjectiveOracle) -> dict[str, Any]:
    """Build the public QuSpin coordinate configuration around an injected oracle."""

    from ad_shadows_bench import quspin_fixture_ext as fixture

    environment = _environment(QUSPIN_HOST_VERSIONS)
    slices = 8
    x0 = fixture.q2_control_pi(slices)
    options = {"maxiter": 100, "ftol": 1e-12, "gtol": 1e-8}
    space = ParameterSpace(
        x0=x0,
        bounds=None,
        constraints=(),
        parameterization="identity control vector u in QuSpin time-slice order",
    )
    metadata = _common_metadata(environment)
    metadata.update(
        {
            "case": "quspin",
            "source_problem": "ADBC-QUSPIN-02",
            "capability": "pulse_control_gradient",
            "parameterization": {
                "coordinate": "piecewise-constant control vector u",
                "shape": [slices],
                "packing": "plain float64 vector in time-slice order",
                "x0": "q2_control_pi(P=8)",
                "total_time": float(fixture.Q2_T),
                "dt": float(fixture.Q2_T / slices),
            },
            "bounds": None,
            "constraints": [],
            "stopping": {"method": "L-BFGS-B", "options": options, "tol": None},
        }
    )
    return {
        "objective": _require_objective(oracle),
        "parameter_space": space,
        "optimizer": OptimizerAdapter(method="L-BFGS-B", options=options),
        "metadata": metadata,
    }


def _fipy_case(oracle: ObjectiveOracle) -> dict[str, Any]:
    """Build the public FiPy coordinate configuration around an injected oracle."""

    from ad_shadows_bench import fipy_fixture as fixture

    environment = _environment(FIPY_HOST_VERSIONS)
    n_blocks = 8
    x0 = np.log(fixture.params_start_01(n_blocks))
    options = {"maxiter": 200, "ftol": 1e-14, "gtol": 1e-12}
    space = ParameterSpace(
        x0=x0,
        bounds=None,
        constraints=(),
        parameterization="q=log(p), p=exp(q), in eight-block host order",
    )
    metadata = _common_metadata(environment)
    metadata.update(
        {
            "case": "fipy",
            "source_problem": "ADBC-FIPY-01",
            "capability": "block_diffusivity_solve",
            "parameterization": {
                "optimizer_coordinate": "q",
                "host_coordinate": "p=exp(q)",
                "shape": [n_blocks],
                "packing": "eight positive block diffusivities in mesh-block order",
                "x0": "log(params_start_01(8))",
            },
            "bounds": None,
            "constraints": [],
            "stopping": {"method": "L-BFGS-B", "options": options, "tol": None},
            "host_solver_controls": {
                "linear_solver_tolerance": float(fixture.LIN_TOL),
                "linear_solver_iterations": int(fixture.LIN_ITER),
                "source": "ad_shadows_bench.fipy_fixture",
            },
        }
    )
    return {
        "objective": _require_objective(oracle),
        "parameter_space": space,
        "optimizer": OptimizerAdapter(method="L-BFGS-B", options=options),
        "metadata": metadata,
    }


def build_pilot_case(case: str, oracle: ObjectiveOracle) -> dict[str, Any]:
    """Build a fixed host configuration for a caller-injected objective."""

    oracle = _require_objective(oracle)
    try:
        expected_objective_id = CASE_OBJECTIVE_IDS[case]
    except KeyError:
        raise ValueError("unknown optimizer pilot case %r" % case) from None
    if oracle.objective_id != expected_objective_id:
        raise ValueError(
            "case %r requires objective_id %r, got %r"
            % (case, expected_objective_id, oracle.objective_id)
        )
    builders = {"quspin": _quspin_case, "fipy": _fipy_case}
    return builders[case](oracle)


def run_pilot_case(case: str, oracle: ObjectiveOracle) -> dict[str, Any]:
    """Run one non-authoritative pilot after the caller supplies an objective."""

    configured = build_pilot_case(case, oracle)
    result = configured["optimizer"].optimize(
        configured["objective"], configured["parameter_space"]
    )
    return {"metadata": configured["metadata"], "optimization_result": result}
