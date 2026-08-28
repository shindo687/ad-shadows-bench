"""Independent pinned-pyFAI finite-difference worker.

This process is intentionally Candidate-free and AD-runtime-free. It builds the
Host CSR directly with AzimuthalIntegrator.setup_sparse_integrator.
"""

from __future__ import annotations

import argparse
import json
import math
import resource
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from utility_product import CASES, FD_STEPS, REPETITIONS, WARMUPS, build_host_product


def strict_dump(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def finite_times(values):
    result = [float(value) for value in values]
    if not all(math.isfinite(value) and value >= 0.0 for value in result):
        raise RuntimeError(f"invalid timing values: {result}")
    return result


def central_gradient(loss, point, step):
    gradient = np.empty_like(point, dtype=np.float64)
    for index in range(point.size):
        delta = np.zeros_like(point)
        delta[index] = step
        gradient[index] = (loss(point + delta) - loss(point - delta)) / (2.0 * step)
    return gradient


def module_audit():
    forbidden = sorted(
        name for name in sys.modules if name == "jax" or name.startswith("jax.")
        or name == "pyfai_ad" or name.startswith("pyfai_ad.")
    )
    if forbidden:
        raise RuntimeError(f"forbidden modules loaded in Host worker: {forbidden}")
    return {"forbidden_modules_loaded": forbidden, "pass": True}


def calibrate(case_id: str):
    setup_started = time.perf_counter()
    product = build_host_product(case_id)
    setup_seconds = time.perf_counter() - setup_started
    point = product["origin"]
    scan = []
    gradients = []
    for step in FD_STEPS:
        started = time.perf_counter()
        gradient = central_gradient(product["loss"], point, step)
        gradients.append(gradient)
        scan.append(
            {
                "step": step,
                "gradient": gradient.tolist(),
                "wall_seconds": time.perf_counter() - started,
            }
        )
    stability = [
        float(np.max(np.abs(gradients[index] - gradients[index + 1])))
        for index in range(len(gradients) - 1)
    ]
    chosen_index = int(np.argmin(stability))
    return {
        "method": "independent_pyfai_central_fd_calibration",
        "case_id": case_id,
        "construction": "AzimuthalIntegrator.setup_sparse_integrator",
        "module_audit": module_audit(),
        "setup_wall_seconds": setup_seconds,
        "steps": scan,
        "adjacent_max_abs_changes": stability,
        "chosen_step": FD_STEPS[chosen_index],
        "chosen_gradient": gradients[chosen_index].tolist(),
        "gradient_only_primal_evaluations": 2 * point.size * len(FD_STEPS),
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "nnz": product["nnz"],
    }


def time_fd(case_id: str, step: float):
    setup_started = time.perf_counter()
    product = build_host_product(case_id)
    setup_seconds = time.perf_counter() - setup_started
    point = product["origin"]

    def value_and_gradient():
        value = product["loss"](point)
        gradient = central_gradient(product["loss"], point, step)
        return value, gradient

    started = time.perf_counter()
    first = value_and_gradient()
    first_call = time.perf_counter() - started
    warmups = []
    for _ in range(WARMUPS):
        started = time.perf_counter()
        value_and_gradient()
        warmups.append(time.perf_counter() - started)
    repetitions = []
    result = first
    for _ in range(REPETITIONS):
        started = time.perf_counter()
        result = value_and_gradient()
        repetitions.append(time.perf_counter() - started)
    value, gradient = result
    return {
        "method": "independent_pyfai_no_ad_central_fd",
        "case_id": case_id,
        "construction": "AzimuthalIntegrator.setup_sparse_integrator",
        "module_audit": module_audit(),
        "step": step,
        "setup_wall_seconds": setup_seconds,
        "first_call_wall_seconds": first_call,
        "warmup_wall_seconds": finite_times(warmups),
        "raw_repetition_wall_seconds": finite_times(repetitions),
        "median_wall_seconds": statistics.median(repetitions),
        "value": value,
        "gradient": gradient.tolist(),
        "primal_evaluations_per_gradient_only": 2 * point.size,
        "primal_evaluations_per_value_and_gradient": 2 * point.size + 1,
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "nnz": product["nnz"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("calibrate", "fd"), required=True)
    parser.add_argument("--case-id", choices=tuple(CASES), required=True)
    parser.add_argument("--step", type=float)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "calibrate":
        result = calibrate(args.case_id)
    else:
        if args.step is None:
            raise RuntimeError("--step is required in fd mode")
        result = time_fd(args.case_id, args.step)
    strict_dump(args.output, result)


if __name__ == "__main__":
    main()
