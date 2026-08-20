"""Fixed public QuSpin and FiPy cases for the SciPy optimizer pilot.

Host-owned parameterization, setup, constraints, and stopping controls stay in
this consumer-side module. The generic optimizer layer receives only callbacks
and ordinary SciPy arguments.
"""

from __future__ import annotations

import importlib.metadata
import os
import platform
import subprocess
from typing import Any

import numpy as np

from ad_shadows_bench.optimizer_interop import (
    ObjectiveOracle,
    OptimizerAdapter,
    ParameterSpace,
)


ADSHADOW_CORE_BASELINE = "b75abcab9e51452e582d31dfdc773e96b7bd0785"
BENCH_OBJECTIVE_SOURCE_COMMIT = "2d0448e577789ecc70d2a0abbbcf6e127da804c3"
QUSPIN_AD_COMMIT = "05f9b4c616ea81da7e0fdf09a7bd16eceb3b7a09"
FIPY_AD_COMMIT = "7bfcb0ab53e25f65fa9e2ce0fa87ef55dcc40c0c"

QUSPIN_REQUIRED_VERSIONS = {
    "python": "3.12.13",
    "numpy": "2.5.2",
    "scipy": "1.18.0",
    "jax": "0.11.0",
    "jaxlib": "0.11.0",
    "quspin": "1.0.1",
    "quspin-extensions": "0.1.8",
    "parallel-sparse-tools": "0.2.5",
}
FIPY_REQUIRED_VERSIONS = {
    "python": "3.12.8",
    "numpy": "2.5.2",
    "scipy": "1.18.0",
    "jax": "0.11.0",
    "jaxlib": "0.11.0",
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


def _require_clean_commit(root: str, expected: str) -> None:
    head = subprocess.run(
        ["git", "-C", root, "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "-C", root, "status", "--porcelain=v1"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout.strip()
    if head != expected or dirty:
        raise RuntimeError(
            "pilot source must be clean at %s; observed head=%s dirty=%r"
            % (expected, head, bool(dirty))
        )


def _common_metadata(environment: dict[str, str]) -> dict[str, Any]:
    return {
        "record_status": "non_authoritative_public_pilot",
        "backend": "scipy.optimize.minimize",
        "second_order": "not_used",
        "adshadow_core_baseline": ADSHADOW_CORE_BASELINE,
        "adshadow_core_usage": "not_used_for_optimizer_selection_or_routing",
        "bench_objective_source_commit": BENCH_OBJECTIVE_SOURCE_COMMIT,
        "environment": environment,
        "ownership": {
            "objective_and_parameterization": "host-specific consumer case builder",
            "packing_constraints_and_tolerances": "host-specific consumer case builder",
            "optimizer_invocation_and_result_normalization": "optimizer_interop.py",
            "shared_core": "protocol/loading/validation/oracle seam only; unchanged",
        },
    }


def _quspin_case() -> dict[str, Any]:
    from adapters.candidates.quspin_ad_control_entropy import (
        QuspinAdPulseControlAdapter,
    )
    from ad_shadows_bench import quspin_fixture_ext as fixture

    package_root = os.environ.get(
        "QUSPIN_AD_ROOT", "/home/pchou/Documents/LLM/quspin-ad"
    )
    _require_clean_commit(package_root, QUSPIN_AD_COMMIT)
    environment = _environment(QUSPIN_REQUIRED_VERSIONS)

    host = fixture.q2_build()
    adapter = QuspinAdPulseControlAdapter(package_root=package_root)
    state = adapter.prepare(host["h0"], host["hc"], host["init"], host["target"])
    slices = 8
    dt = fixture.Q2_T / slices
    x0 = fixture.q2_control_pi(slices)
    options = {"maxiter": 100, "ftol": 1e-12, "gtol": 1e-8}

    oracle = ObjectiveOracle(
        objective_id="ADBC-QUSPIN-02:public-pilot:P=8",
        value_callback=lambda u: adapter.infidelity(state, u, dt),
        gradient_callback=lambda u: adapter.gradient(state, u, dt),
    )
    space = ParameterSpace(
        x0=x0,
        bounds=None,
        constraints=(),
        parameterization="identity control vector u in QuSpin time-slice order",
    )
    optimizer = OptimizerAdapter(method="L-BFGS-B", options=options)
    metadata = _common_metadata(environment)
    metadata.update(
        {
            "case": "quspin",
            "source_problem": "ADBC-QUSPIN-02",
            "capability": "pulse_control_gradient",
            "candidate_source_commit": QUSPIN_AD_COMMIT,
            "parameterization": {
                "coordinate": "piecewise-constant control vector u",
                "shape": [slices],
                "packing": "plain float64 vector in time-slice order",
                "x0": "q2_control_pi(P=8)",
                "total_time": float(fixture.Q2_T),
                "dt": float(dt),
            },
            "bounds": None,
            "constraints": [],
            "stopping": {"method": "L-BFGS-B", "options": options, "tol": None},
        }
    )
    return {
        "objective": oracle,
        "parameter_space": space,
        "optimizer": optimizer,
        "metadata": metadata,
    }


def _fipy_case() -> dict[str, Any]:
    from adapters.candidates.fipy_ad_block_diffusivity import (
        FipyAdBlockDiffusivityAdapter,
    )
    from ad_shadows_bench import fipy_fixture as fixture

    package_root = os.environ.get(
        "FIPY_AD_ROOT", "/home/pchou/Documents/LLM/fipy-ad"
    )
    _require_clean_commit(package_root, FIPY_AD_COMMIT)
    environment = _environment(FIPY_REQUIRED_VERSIONS)

    adapter = FipyAdBlockDiffusivityAdapter(package_root=package_root)
    state = adapter.prepare(fixture.constants_01())
    n_blocks = 8
    obs_index = fixture.obs_index_01()
    obs_values = fixture.obs_values_01()
    start = fixture.params_start_01(n_blocks)
    x0 = np.log(start)
    options = {"maxiter": 200, "ftol": 1e-14, "gtol": 1e-12}

    def unpack(q: np.ndarray) -> np.ndarray:
        return np.exp(q)

    def value(q: np.ndarray) -> float:
        return adapter.objective(
            state, unpack(q), n_blocks, obs_index, obs_values
        )

    def gradient(q: np.ndarray) -> np.ndarray:
        params = unpack(q)
        gradient_params = adapter.objective_gradient(
            state, params, n_blocks, obs_index, obs_values
        )
        return np.asarray(gradient_params, dtype=np.float64) * params

    oracle = ObjectiveOracle(
        objective_id="ADBC-FIPY-01:public-pilot:N=8",
        value_callback=value,
        gradient_callback=gradient,
    )
    space = ParameterSpace(
        x0=x0,
        bounds=None,
        constraints=(),
        parameterization="q=log(p), p=exp(q), in eight-block host order",
    )
    optimizer = OptimizerAdapter(method="L-BFGS-B", options=options)
    metadata = _common_metadata(environment)
    metadata.update(
        {
            "case": "fipy",
            "source_problem": "ADBC-FIPY-01",
            "capability": "block_diffusivity_solve",
            "candidate_source_commit": FIPY_AD_COMMIT,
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
        "objective": oracle,
        "parameter_space": space,
        "optimizer": optimizer,
        "metadata": metadata,
    }


def build_pilot_case(case: str) -> dict[str, Any]:
    """Build one fixed case lazily inside its pinned host environment."""

    builders = {"quspin": _quspin_case, "fipy": _fipy_case}
    try:
        return builders[case]()
    except KeyError:
        raise ValueError("unknown optimizer pilot case %r" % case) from None


def run_pilot_case(case: str) -> dict[str, Any]:
    """Run one non-authoritative pilot and retain the SciPy result object."""

    configured = build_pilot_case(case)
    result = configured["optimizer"].optimize(
        configured["objective"], configured["parameter_space"]
    )
    return {"metadata": configured["metadata"], "optimization_result": result}
