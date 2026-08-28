"""Thin public adapter: deserialize a frozen case and invoke the candidate."""

from __future__ import print_function

import json
import os
import sys

import numpy as np


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from rosetta_ad import calibration_loss_and_grad, flex_ddg_value_and_grad  # noqa: E402


def run_case(case_path):
    with open(case_path, "r") as handle:
        case = json.load(handle)
    energies = np.asarray(case["energies"], dtype=np.float64)
    weights = np.asarray(case["weights"], dtype=np.float64)
    targets = np.asarray(case["experimental_ddg"], dtype=np.float64)
    per_case = []
    for index in range(energies.shape[0]):
        result = flex_ddg_value_and_grad(energies[index], weights)
        per_case.append({"value": result["value"], "gradient": result["gradient"].tolist()})
    loss = calibration_loss_and_grad(energies, weights, targets)
    return {
        "ddg": per_case,
        "loss": {"value": loss["value"], "gradient": loss["gradient"].tolist(),
                 "predictions": loss["predictions"].tolist()},
    }

