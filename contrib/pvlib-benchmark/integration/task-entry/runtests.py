#!/usr/bin/env python3
"""Pinned-original pvlib tests for the one Task entry and three workflows."""

from __future__ import annotations

import argparse
from pathlib import Path
import statistics
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from replay_support import (  # noqa: E402
    dumps_strict,
    load_json_strict,
    sha256,
    verify_replay_environment,
)

import numpy as np
import pvlib
from pvlib import pvsystem
from pvlib.inverter import pvwatts as inverter_pvwatts
from pvlib.singlediode import bishop88, estimate_voc


TASK_ROOT = HERE / "fixtures"
PARAMETER_ORDER = ["alpha_sc", "a_ref", "I_L_ref", "I_o_ref", "R_sh_ref", "R_s"]
SCALES = np.asarray([2.0e-4, 2.0e-2, 1.0e-1, 1.0e-11, 5.0, 1.0e-2])
FD_STEPS = (1.0e-2, 3.0e-3, 1.0e-3, 3.0e-4, 1.0e-4)


def identity() -> dict[str, object]:
    return verify_replay_environment(pvlib)


def fixture_inputs() -> tuple[np.ndarray, dict[str, object], dict[str, object]]:
    provenance = load_json_strict(TASK_ROOT / "TASK_SEED_PROVENANCE.json")
    if provenance["authority_status"] != "collection_local_public_seed_not_exact_task_source_mirror":
        raise AssertionError("unexpected Task-seed authority status")
    for record in provenance["collection_files"].values():
        path = ROOT / record["path"]
        if sha256(path) != record["sha256"]:
            raise AssertionError(f"Task-seed collection hash mismatch: {path}")
    fixture = load_json_strict(TASK_ROOT / "smoke_fixture.json")
    entry = fixture["entries"]["desoto_mpp_pvwatts_ac_energy"]
    constants = fixture["constants"]
    x = np.asarray(entry["diff_var"]["value"], dtype=np.float64)
    family = {
        "effective_irradiance": np.asarray(
            constants["effective_irradiance_w_m2"]["value"], dtype=np.float64
        ),
        "cell_temperature": np.asarray(
            constants["cell_temperature_c"]["value"], dtype=np.float64
        ),
        "weights_hours": np.asarray(
            constants["step_weights_hours"]["value"], dtype=np.float64
        ),
    }
    lengths = {len(value) for value in family.values()}
    if lengths != {int(fixture["symbols"]["T"])}:
        raise AssertionError("fixture positional arrays are not equal length")
    return x, family, constants


def host_value(
    x: np.ndarray,
    family: dict[str, object],
    constants: dict[str, object],
) -> tuple[float, dict[str, float]]:
    alpha_sc, a_ref, i_l_ref, i_o_ref, r_sh_ref, r_s = x
    diode = pvsystem.calcparams_desoto(
        family["effective_irradiance"],
        family["cell_temperature"],
        alpha_sc=alpha_sc,
        a_ref=a_ref,
        I_L_ref=i_l_ref,
        I_o_ref=i_o_ref,
        R_sh_ref=r_sh_ref,
        R_s=r_s,
        EgRef=float(constants["eg_ref_ev"]["value"]),
        dEgdT=float(constants["degdt_per_k"]["value"]),
        irrad_ref=float(constants["irrad_ref_w_m2"]["value"]),
        temp_ref=float(constants["temp_ref_c"]["value"]),
    )
    mpp = pvsystem.max_power_point(*diode, method="newton")
    pmp = np.asarray(mpp["p_mp"], dtype=np.float64)
    pdc = float(constants["module_count"]["value"]) * pmp
    ac = np.asarray(
        inverter_pvwatts(
            pdc,
            float(constants["inverter_pdc0_w"]["value"]),
            eta_inv_nom=float(constants["eta_inv_nom"]["value"]),
            eta_inv_ref=float(constants["eta_inv_ref"]["value"]),
        ),
        dtype=np.float64,
    )
    value = float(np.sum(np.asarray(family["weights_hours"]) * ac))
    il, i0, rs, rsh, nnsvth = diode
    voc = estimate_voc(il, i0, nnsvth)
    roots = np.asarray(mpp["v_mp"], dtype=np.float64) + np.asarray(mpp["i_mp"]) * rs
    stationarity = np.asarray(
        bishop88(roots, il, i0, rs, rsh, nnsvth, gradients=True)[6],
        dtype=np.float64,
    )
    return value, {
        "sample_count": int(pmp.size),
        "minimum_pmp_w": float(np.min(pmp)),
        "minimum_ac_w": float(np.min(ac)),
        "maximum_stationarity_abs": float(np.max(np.abs(stationarity))),
        "minimum_voc_minus_diode_voltage_v": float(np.min(voc - roots)),
    }


def five_point_product(function, x: np.ndarray, direction: np.ndarray, step: float) -> float:
    fm2 = function(x - 2.0 * step * direction)
    fm1 = function(x - step * direction)
    fp1 = function(x + step * direction)
    fp2 = function(x + 2.0 * step * direction)
    return float((fm2 - 8.0 * fm1 + 8.0 * fp1 - fp2) / (12.0 * step))


def derivative_record(function, x: np.ndarray) -> dict[str, object]:
    basis = []
    gradient = np.empty_like(x)
    for index, (name, scale) in enumerate(zip(PARAMETER_ORDER, SCALES, strict=True)):
        direction = np.zeros_like(x)
        direction[index] = scale
        ladder = [
            {"step": step, "product": five_point_product(function, x, direction, step)}
            for step in FD_STEPS
        ]
        # The middle two scales avoid both the widest perturbation and the
        # smallest cancellation-dominated perturbation. Their difference is
        # retained as the original-software numerical-stability diagnostic.
        product = ladder[2]["product"]
        stability = abs(ladder[2]["product"] - ladder[3]["product"])
        gradient[index] = product / scale
        basis.append({
            "parameter": name,
            "scale": float(scale),
            "selected_step": ladder[2]["step"],
            "selected_product": product,
            "step_refinement_abs_delta": stability,
            "ladder": ladder,
        })
    composite_ladder = [
        {"step": step, "product": five_point_product(function, x, SCALES, step)}
        for step in FD_STEPS
    ]
    composite = composite_ladder[2]["product"]
    linear_product = float(gradient @ SCALES)
    return {
        "gradient": gradient.tolist(),
        "basis": basis,
        "jvp_direction": SCALES.tolist(),
        "jvp": composite,
        "gradient_dot_direction": linear_product,
        "jvp_linearity_abs_error": abs(composite - linear_product),
        "jvp_ladder": composite_ladder,
    }


def median_seconds(function, samples: int = 5) -> dict[str, float]:
    function()
    values = []
    for _ in range(samples):
        started = time.perf_counter()
        function()
        values.append(time.perf_counter() - started)
    return {
        "median": statistics.median(values),
        "minimum": min(values),
        "maximum": max(values),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    replay_identity = identity()
    x, family, constants = fixture_inputs()
    scalar = lambda parameters: host_value(parameters, family, constants)[0]
    value, invariants = host_value(x, family, constants)
    published = load_json_strict(
        TASK_ROOT / "results/PUBLIC_SMOKE_HOST_RECEIPT.json"
    )["value_wh"]
    if abs(value - published) > 5.0e-8:
        raise AssertionError(
            "fresh original value differs from Task host receipt: "
            f"fresh={value:.17g}, published={published:.17g}"
        )
    if invariants["minimum_pmp_w"] <= 0 or invariants["minimum_ac_w"] <= 0:
        raise AssertionError("fixture left the positive operating domain")
    if invariants["maximum_stationarity_abs"] >= 1.0e-9:
        raise AssertionError("MPP stationarity check failed")

    sensitivity = derivative_record(scalar, x)
    if sensitivity["jvp_linearity_abs_error"] > 1.0e-5:
        raise AssertionError("original finite-difference JVP is not linearity-consistent")

    degraded = x.copy()
    degraded[[0, 2, 4, 5]] *= np.asarray([0.97, 0.96, 0.90, 1.08])
    degraded_value, degraded_invariants = host_value(degraded, family, constants)
    degradation_sensitivity = derivative_record(scalar, degraded)

    one_value_timing = median_seconds(lambda: scalar(x))
    full_central_fd_timing = median_seconds(
        lambda: [
            (
                scalar(x + 1.0e-3 * scale * np.eye(len(x))[index])
                - scalar(x - 1.0e-3 * scale * np.eye(len(x))[index])
            ) / (2.0e-3 * scale)
            for index, scale in enumerate(SCALES)
        ],
        samples=5,
    )

    result = {
        "schema_version": "pvlib-original-task-seed-evidence-v2",
        "status": "PASS",
        "ground_truth_policy": "pinned original pvlib only; Candidate imports and calls are zero",
        "source": replay_identity["source"],
        "environment": replay_identity["environment"],
        "task": {
            "authority_status": "collection_local_public_seed_not_exact_task_source_mirror",
            "claimed_task_source_commit_pin": "75dc7765599b6e5083c465aa47044626dc5bbb4b",
            "entry_id": "desoto_mpp_pvwatts_ac_energy",
            "products_exercised_on_local_seed": ["value", "gradient", "jvp"],
            "workflows_exercised_on_local_seed": [
                "energy-yield-local-sensitivity",
                "directional-parameter-sensitivity",
                "degradation-state-energy-impact",
            ],
        },
        "base_case": {
            "parameters": x.tolist(),
            "value_wh": value,
            "task_public_value_wh": published,
            "value_abs_error": abs(value - published),
            "value_tolerance_wh": 5.0e-8,
            "value_tolerance_scope": (
                "collection-local cross-stack host-receipt compatibility only; "
                "not a derivative or Candidate tolerance"
            ),
            "invariants": invariants,
            "sensitivity": sensitivity,
        },
        "degradation_case": {
            "parameters": degraded.tolist(),
            "value_wh": degraded_value,
            "invariants": degraded_invariants,
            "sensitivity": degradation_sensitivity,
        },
        "no_ad_baseline": {
            "parameter_count": len(x),
            "central_fd_value_calls": 2 * len(x),
            "one_value_seconds": one_value_timing,
            "full_central_fd_gradient_seconds": full_central_fd_timing,
            "fd_workload_ratio": full_central_fd_timing["median"] / one_value_timing["median"],
        },
        "candidate": {
            "imports": 0,
            "scientific_calls": 0,
            "value_calls": 0,
            "gradient_calls": 0,
            "jvp_calls": 0,
        },
    }
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(dumps_strict(result, indent=2, sort_keys=True) + "\n")
    print(dumps_strict({
        "status": result["status"],
        "value_wh": value,
        "jvp": sensitivity["jvp"],
        "jvp_linearity_abs_error": sensitivity["jvp_linearity_abs_error"],
        "degraded_value_wh": degraded_value,
        "fd_workload_ratio": result["no_ad_baseline"]["fd_workload_ratio"],
        "output": str(args.output) if args.output is not None else None,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
