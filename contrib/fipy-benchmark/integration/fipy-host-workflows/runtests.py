#!/usr/bin/env python3
"""Run three standalone workflows with the fixed original FiPy package."""

from __future__ import annotations

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import resource
import time

import numpy as np

import fipy_fixture as fx


HERE = Path(__file__).resolve().parent


def run_linear_inverse() -> dict[str, object]:
    observation_index = fx.obs_index_01()
    observation_values = fx.obs_values_01()
    rows = []
    worst_scale_error = 0.0
    for n_blocks in fx.N_BLOCKS_SWEEP:
        parameters = fx.params_start_01(n_blocks)
        cell_coefficients = fx.expand_blocks(parameters, n_blocks)
        solution = fx.host_solve_01(cell_coefficients)
        scaled_solution = fx.host_solve_01(7.5 * cell_coefficients)
        scale_error = float(np.max(np.abs(solution - scaled_solution)))
        worst_scale_error = max(worst_scale_error, scale_error)
        rows.append(
            {
                "parameter_count": n_blocks,
                "objective": fx.host_objective_01(
                    parameters, n_blocks, observation_index, observation_values
                ),
                "scale_invariance_max_abs": scale_error,
            }
        )
    if worst_scale_error > 1.0e-10:
        raise AssertionError(f"diffusion scale invariance failed: {worst_scale_error}")
    return {
        "workflow": "FIPY-HOST-01-linear-inverse-diffusion",
        "status": "PASS",
        "rows": rows,
        "worst_scale_invariance_max_abs": worst_scale_error,
    }


def run_picard_fixed_point() -> dict[str, object]:
    theta = fx.theta_02()
    solution, record = fx.host_sweep_02(theta, record=True)
    functional = fx.host_functional_02(theta, fx.weights_02())
    if not record["converged"] or record["final_residual"] >= fx.SWEEP_TOL_02:
        raise AssertionError(record)
    if not np.all(np.isfinite(solution)) or not np.isfinite(functional):
        raise AssertionError("non-finite Picard workflow output")
    return {
        "workflow": "FIPY-HOST-02-picard-fixed-point",
        "status": "PASS",
        "functional": functional,
        "solution_l2": float(np.linalg.norm(solution)),
        "solver_record": record,
    }


def run_shape_flux() -> dict[str, object]:
    constants = fx.constants_03()
    vertices = np.asarray(constants["base_vertex_coords"], dtype=np.float64)
    base_objective = fx.host_objective_03(vertices, constants)
    translation_errors = {}
    for axis, name in ((0, "x"), (1, "y")):
        moved = vertices.copy()
        moved[axis] += 1.0
        translation_errors[name] = abs(
            fx.host_objective_03(moved, constants) - base_objective
        )
    worst_error = max(translation_errors.values())
    geometry = fx.host_geometry_admissibility_03(vertices, constants)
    if worst_error > 1.0e-10:
        raise AssertionError(f"rigid-translation invariance failed: {worst_error}")
    if geometry["min_face_area"] <= 0.0 or geometry["min_cell_volume"] <= 0.0:
        raise AssertionError(geometry)
    return {
        "workflow": "FIPY-HOST-03-shape-flux",
        "status": "PASS",
        "objective": base_objective,
        "translation_abs_errors": translation_errors,
        "geometry": geometry,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "fresh-output.json")
    args = parser.parse_args()
    if version("fipy") != "4.0.3":
        raise RuntimeError(f"expected FiPy 4.0.3, got {version('fipy')}")
    started = time.perf_counter()
    workflows = [run_linear_inverse(), run_picard_fixed_point(), run_shape_flux()]
    result = {
        "status": "PASS",
        "software": {"name": "FiPy", "version": version("fipy")},
        "workflow_count": len(workflows),
        "workflows": workflows,
        "wall_seconds": time.perf_counter() - started,
        "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("FiPy original-host integration workflows PASS: 3/3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
