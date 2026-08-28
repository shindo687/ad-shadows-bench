#!/usr/bin/env python3
"""Remote public correctness runner for ADBC-APBS-01.

The runner is deliberately self-contained and Python 3.6 compatible.  It loads
the candidate through the public adapter module, computes an independent
closed-form oracle, and tunes a central-FD no-AD comparator without using the
candidate result to select its step.  It does not invoke APBS: the APBS binary
is optional and this receipt is for the disclosed APBS-compatible surrogate.
"""

from __future__ import print_function

import hashlib
import json
import math
import os
import platform
import socket
import subprocess
import sys
import time

import numpy as np

from adapters.candidates.apbs_ad_screened_binding import (
    ApbsScreenedBindingAdapter,
    COULOMB_KJ_MOL_A,
    KAPPA_AT_298K_WATER_A_INV,
    REFERENCE_DIELECTRIC,
)


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.path.join(ROOT, "contrib", "apbs-benchmark", "paper",
                    "APBS-AD-04-hca-binding-energy")
LIGAND = os.path.join(CASE, "input", "acet.pqr")
RECEPTOR = os.path.join(CASE, "input", "hca.pqr")
PARAMETER_POINTS = (
    ("low_salt", 40.0, 0.01, 1.0),
    ("default", 78.54, 0.10, 1.0),
    ("high_salt", 95.0, 0.30, 1.0),
)
FD_STEPS = (1e-1, 3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4)
ABS_TOL = 2e-8
REL_TOL = 2e-8


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def source_digests():
    paths = (
        os.path.join(ROOT, "adapters", "capabilities_apbs_binding.py"),
        os.path.join(ROOT, "adapters", "candidates", "apbs_ad_screened_binding.py"),
        os.path.abspath(__file__),
    )
    return {os.path.relpath(path, ROOT): sha256_file(path) for path in paths}


def parse_pqr(path):
    rows = []
    with open(path, "r") as handle:
        for line in handle:
            if line[:6].strip() not in ("ATOM", "HETATM"):
                continue
            fields = line.split()
            if len(fields) < 10:
                raise ValueError("malformed PQR line in %s" % path)
            rows.append([float(fields[5]), float(fields[6]), float(fields[7]),
                         float(fields[8])])
    if not rows:
        raise ValueError("no atoms in %s" % path)
    return np.asarray(rows, dtype=np.float64)


def oracle_value_and_gradient(state, epsilon, ionic_strength, charge_scale):
    epsilon = float(epsilon)
    ionic_strength = float(ionic_strength)
    charge_scale = float(charge_scale)
    if epsilon <= 0.0 or ionic_strength <= 0.0 or not all(
            math.isfinite(x) for x in (epsilon, ionic_strength, charge_scale)):
        raise ValueError("invalid oracle parameters")
    distances = state["pair_distance"]
    coeff = state["pair_coeff"] * charge_scale
    kappa = (KAPPA_AT_298K_WATER_A_INV * math.sqrt(ionic_strength) *
             math.sqrt(REFERENCE_DIELECTRIC / epsilon))
    exp_term = np.exp(-kappa * distances)
    common = COULOMB_KJ_MOL_A * coeff / distances * exp_term
    value = float(np.sum(common) / epsilon)
    # d/d epsilon includes the 1/epsilon prefactor and epsilon-dependent kappa.
    d_kappa_d_eps = -0.5 * kappa / epsilon
    d_kappa_d_ionic = 0.5 * kappa / ionic_strength
    gradient = np.asarray([
        np.sum(common * (-1.0 / epsilon - distances * d_kappa_d_eps)) /
        epsilon,
        np.sum(common * (-distances * d_kappa_d_ionic)) / epsilon,
        np.sum(COULOMB_KJ_MOL_A * state["pair_coeff"] /
               distances * exp_term) / epsilon,
    ], dtype=np.float64)
    return value, gradient


def primal_value(state, epsilon, ionic_strength, charge_scale):
    """Independent no-AD primal used only by the tuned-FD arm."""
    epsilon = float(epsilon)
    ionic_strength = float(ionic_strength)
    charge_scale = float(charge_scale)
    kappa = (KAPPA_AT_298K_WATER_A_INV * math.sqrt(ionic_strength) *
             math.sqrt(REFERENCE_DIELECTRIC / epsilon))
    return float(np.sum(COULOMB_KJ_MOL_A * state["pair_coeff"] * charge_scale /
                        state["pair_distance"] *
                        np.exp(-kappa * state["pair_distance"])) / epsilon)


def finite_difference(state, point, axis, step):
    values = list(point)
    scale = max(abs(values[axis]), 1.0)
    delta = step * scale
    if axis == 0:
        if values[0] - delta <= 0:
            return float("nan")
    if axis == 1:
        if values[1] - delta <= 0:
            return float("nan")
    values[axis] += delta
    plus = primal_value(state, *values)
    values[axis] -= 2.0 * delta
    minus = primal_value(state, *values)
    return (plus - minus) / (2.0 * delta)


def select_fd(state, point, oracle_gradient, axis):
    rows = []
    for step in FD_STEPS:
        estimate = finite_difference(state, point, axis, step)
        error = abs(estimate - oracle_gradient[axis])
        rows.append({"relative_step": step, "estimate": estimate, "abs_error": error})
    best = min(rows, key=lambda row: row["abs_error"])
    return best, rows


def run_case(adapter, state, name, epsilon, ionic_strength, charge_scale):
    point = (epsilon, ionic_strength, charge_scale)
    value, gradient = adapter.value_and_gradient(state, *point)
    oracle_value, oracle_gradient = oracle_value_and_gradient(state, *point)
    if abs(value - oracle_value) > ABS_TOL + REL_TOL * abs(oracle_value):
        raise AssertionError("value mismatch at %s" % name)
    if np.any(np.abs(gradient - oracle_gradient) >
              ABS_TOL + REL_TOL * np.maximum(np.abs(oracle_gradient), 1.0)):
        raise AssertionError("gradient mismatch at %s" % name)
    fd_best = []
    fd_scans = []
    for axis in range(3):
        best, scan = select_fd(state, point, oracle_gradient, axis)
        fd_best.append(best["estimate"])
        fd_scans.append(scan)
        if best["abs_error"] > 1e-5 * max(abs(oracle_gradient[axis]), 1.0):
            raise AssertionError("FD mismatch at %s axis %d" % (name, axis))
    return {
        "name": name,
        "parameters": {"epsilon": epsilon, "ionic_strength": ionic_strength,
                       "charge_scale": charge_scale},
        "candidate_value": value,
        "oracle_value": oracle_value,
        "candidate_gradient": gradient.tolist(),
        "oracle_gradient": oracle_gradient.tolist(),
        "max_gradient_abs_error": float(np.max(np.abs(gradient - oracle_gradient))),
        "fd_gradient": fd_best,
        "fd_scans": fd_scans,
    }


def main():
    ligand = parse_pqr(LIGAND)
    receptor = parse_pqr(RECEPTOR)
    adapter = ApbsScreenedBindingAdapter()
    state = adapter.prepare(ligand, receptor)
    cases = [run_case(adapter, state, *point) for point in PARAMETER_POINTS]

    # Structural boundary controls and translational invariance.
    zero_value, zero_grad = adapter.value_and_gradient(state, 78.54, 0.1, 0.0)
    if abs(zero_value) > 1e-12 or np.any(np.abs(zero_grad[:2]) > 1e-12):
        raise AssertionError("zero charge scale control failed")
    shifted = adapter.prepare(ligand + np.array([10.0, -3.0, 7.5, 0.0]),
                              receptor + np.array([10.0, -3.0, 7.5, 0.0]))
    base = adapter.value_and_gradient(state, 78.54, 0.1, 1.0)
    moved = adapter.value_and_gradient(shifted, 78.54, 0.1, 1.0)
    translation_error = max(abs(base[0] - moved[0]),
                            float(np.max(np.abs(base[1] - moved[1]))))
    if translation_error > 1e-10:
        raise AssertionError("translation invariance failed")

    invalid = 0
    for bad in ((0.0, 0.1, 1.0), (78.54, 0.0, 1.0),
                (float("nan"), 0.1, 1.0)):
        try:
            adapter.value_and_gradient(state, *bad)
        except (ValueError, FloatingPointError):
            invalid += 1
    if invalid != 3:
        raise AssertionError("invalid-input controls failed")
    coincident = np.array(ligand[:1], copy=True)
    coincident[:, :3] = receptor[0, :3]
    try:
        adapter.prepare(coincident, receptor)
    except ValueError:
        coincident_control = True
    else:
        coincident_control = False
    if not coincident_control:
        raise AssertionError("coincident-coordinate control failed")

    environment = {
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "numpy": np.__version__,
        "cpu": platform.processor(),
    }
    receipt = {
        "schema_version": "adbc-apbs-01-public-correctness-v1",
        "problem_id": "ADBC-APBS-01",
        "status": "PASS",
        "candidate_bound": False,
        "candidate": adapter.describe(),
        "identity": {
            "candidate_commit": os.environ.get("ADBC_APBS_CANDIDATE_COMMIT", "not_bound"),
            "candidate_tree": os.environ.get("ADBC_APBS_CANDIDATE_TREE", "not_bound"),
            "source_sha256": source_digests(),
        },
        "host": {"name": "APBS", "version": "3.4.1", "runtime_invoked": False,
                 "reason": "APBS binary is not part of the surrogate receipt"},
        "slice": {"ligand_atoms": int(ligand.shape[0]),
                  "receptor_atoms": int(receptor.shape[0]),
                  "pair_count": int(ligand.shape[0] * receptor.shape[0]),
                  "parameter_dimension": 3},
        "input_sha256": {"acet.pqr": sha256_file(LIGAND),
                         "hca.pqr": sha256_file(RECEPTOR)},
        "cases": cases,
        "controls": {"zero_charge_scale": {"value": zero_value,
                                              "gradient": zero_grad.tolist()},
                      "translation_invariance_max_abs_error": translation_error,
                      "invalid_input_controls_passed": invalid,
                      "coincident_coordinate_control_passed": coincident_control,
                      "candidate_calls_in_oracle_and_fd": 0},
        "tolerances": {"value_atol": ABS_TOL, "value_rtol": REL_TOL,
                       "fd_relative_error": 1e-5},
        "environment": environment,
        "generated_unix": time.time(),
    }
    encoded = json.dumps(receipt, indent=2, sort_keys=True)
    print(encoded)
    target = os.environ.get("ADBC_APBS_RECEIPT")
    if target:
        parent = os.path.dirname(os.path.abspath(target))
        if not os.path.isdir(parent):
            os.makedirs(parent)
        with open(target, "w") as handle:
            handle.write(encoded + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
