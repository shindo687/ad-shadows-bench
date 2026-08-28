#!/usr/bin/env python3
"""Small deterministic original-OpenPNM transport integrations."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import openpnm as op


def describe(array):
    value = np.asarray(array, dtype=np.float64)
    return {
        "shape": list(value.shape),
        "min": float(value.min()),
        "max": float(value.max()),
        "mean": float(value.mean()),
        "sha256_float64_le": hashlib.sha256(value.astype("<f8").tobytes()).hexdigest(),
    }


def unit_conductance_workflows():
    shape = (6, 5, 4)
    network = op.network.Cubic(shape=shape, spacing=1.0)
    phase = op.phase.Phase(network=network)
    solver = op.solvers.ScipySpsolve()
    cases = [
        (op.algorithms.FickianDiffusion, "throat.diffusive_conductance", "pore.concentration"),
        (op.algorithms.StokesFlow, "throat.hydraulic_conductance", "pore.pressure"),
        (op.algorithms.OhmicConduction, "throat.electrical_conductance", "pore.voltage"),
        (op.algorithms.FourierConduction, "throat.thermal_conductance", "pore.temperature"),
    ]
    results = {}
    expected_levels = np.linspace(1.0, 0.0, shape[0])
    expected_rate = shape[1] * shape[2] / (shape[0] - 1)
    for algorithm_class, conductance, quantity in cases:
        phase[conductance] = 1.0
        algorithm = algorithm_class(network=network, phase=phase)
        algorithm.set_value_BC(pores=network.pores("left"), values=1.0)
        algorithm.set_value_BC(pores=network.pores("right"), values=0.0)
        algorithm.run(solver=solver)
        solution = np.asarray(algorithm.soln[quantity])
        levels = np.array(
            [solution[np.isclose(network.coords[:, 0], float(i) + 0.5)].mean() for i in range(shape[0])]
        )
        rate = float(algorithm.rate(pores=network.pores("left"))[0])
        residual = float(np.linalg.norm(algorithm.A @ solution - algorithm.b, ord=np.inf))
        np.testing.assert_allclose(levels, expected_levels, rtol=0, atol=2e-14)
        np.testing.assert_allclose(rate, expected_rate, rtol=0, atol=2e-13)
        assert residual < 2e-14
        results[algorithm_class.__name__] = {
            "solution": describe(solution),
            "plane_means": levels.tolist(),
            "left_rate": rate,
            "residual_inf": residual,
        }
    return results


def physical_permeability_workflow():
    shape = (6, 5, 4)
    spacing = 1e-4
    network = op.network.Cubic(shape=shape, spacing=spacing)
    network["pore.diameter"] = 4e-5
    network["throat.diameter"] = 2e-5
    network.add_model("pore.volume", op.models.geometry.pore_volume.sphere)
    network.add_model(
        "throat.length", op.models.geometry.throat_length.spheres_and_cylinders
    )
    network.add_model(
        "throat.cross_sectional_area",
        op.models.geometry.throat_cross_sectional_area.cylinder,
    )
    network.add_model(
        "throat.hydraulic_size_factors",
        op.models.geometry.hydraulic_size_factors.spheres_and_cylinders,
    )
    network.regenerate_models()
    water = op.phase.Water(network=network)
    water.add_model(
        "throat.hydraulic_conductance",
        op.models.physics.hydraulic_conductance.generic_hydraulic,
    )
    water.regenerate_models()
    flow = op.algorithms.StokesFlow(network=network, phase=water)
    pressure_in, pressure_out = 200_000.0, 101_325.0
    flow.set_value_BC(pores=network.pores("left"), values=pressure_in)
    flow.set_value_BC(pores=network.pores("right"), values=pressure_out)
    flow.run(solver=op.solvers.ScipySpsolve())
    pressure = np.asarray(flow.soln["pore.pressure"])
    rate = float(flow.rate(pores=network.pores("left"))[0])
    area = shape[1] * shape[2] * spacing**2
    length = (shape[0] - 1) * spacing
    viscosity = float(np.mean(water["pore.viscosity"]))
    permeability = rate * viscosity * length / (area * (pressure_in - pressure_out))
    residual = float(np.linalg.norm(flow.A @ pressure - flow.b, ord=np.inf))
    assert rate > 0 and permeability > 0 and residual < 1e-20
    np.testing.assert_allclose(pressure.min(), pressure_out, rtol=0, atol=1e-10)
    np.testing.assert_allclose(pressure.max(), pressure_in, rtol=0, atol=1e-10)
    return {
        "pressure": describe(pressure),
        "inlet_rate_m3_s": rate,
        "darcy_permeability_m2": permeability,
        "residual_inf": residual,
        "pore_volume_first_m3": float(network["pore.volume"][0]),
        "throat_length_first_m": float(network["throat.length"][0]),
        "hydraulic_conductance_min": float(water["throat.hydraulic_conductance"].min()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()
    payload = {
        "schema_version": "openpnm-original-integration-v1",
        "software": {"name": "openpnm", "version": op.__version__},
        "unit_conductance": unit_conductance_workflows(),
        "physical_permeability": physical_permeability_workflow(),
        "candidate": {"imports": 0, "calls": 0},
        "status": "PASS",
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print("OpenPNM original integrations: PASS (4 transport analogues + permeability)")


if __name__ == "__main__":
    main()
