"""Paired pyFAI-AD reverse-mode versus calibrated no-AD finite differences.

Each timed arm runs in a fresh process.  The two arms return the same scalar
profile loss and the same full coefficient gradient.  The no-AD arm uses the
pinned pyFAI CSR engine and coordinate-wise central differences; it never
imports a Candidate derivative.  Correctness is a hard prerequisite, while
all timing outcomes, including speedups at or below one, are retained.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np
from pyFAI.detectors import Detector
from pyFAI.integrator.azimuthal import AzimuthalIntegrator

import pyfai_ad


jax.config.update("jax_enable_x64", True)

ROOT = Path(__file__).resolve().parent
EXPECTED_WHEEL_SHA256 = "346bcc75590780cb7e17c1d69f790151aa53dd03d1207ac2d17c89e617e6b2da"
CANDIDATE_IDENTITY = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/pyfai-ad-package-v1.git",
    "commit": "c9b148cde21937af389d9cacb5b9cb0d878e500c",
    "tree": "dcdc77eafda1076bcf83c0ea5b33b770eca3fddf",
}
PROBLEM_IDENTITY = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/pyfai-ad-problem-v1.git",
    "commit": "18305ae204ecec155244d5d427f30b82e6b632ca",
    "tree": "971c6e1ec4bad9f01cfa1a88592a258f2261d854",
}
HOST_IDENTITY = {
    "repository": "https://github.com/silx-kit/pyFAI.git",
    "version": "2026.5.0",
    "commit": "21e00b81a8240fc1236432794d7f82d5fa005345",
    "tree": "80de95ae77da660f46685035a84cf2856150e866",
}

CASES = {
    "pixels-64-p4": {"shape": [64, 64], "bins": 128, "parameters": 4},
    "pixels-128-p4": {"shape": [128, 128], "bins": 256, "parameters": 4},
    "pixels-256-p4": {"shape": [256, 256], "bins": 512, "parameters": 4},
    "params-128-p1": {"shape": [128, 128], "bins": 256, "parameters": 1},
    "params-128-p8": {"shape": [128, 128], "bins": 256, "parameters": 8},
    "params-128-p16": {"shape": [128, 128], "bins": 256, "parameters": 16},
}
FD_STEPS = [1.0e-2, 3.0e-3, 1.0e-3, 3.0e-4, 1.0e-4, 3.0e-5, 1.0e-5]
WARMUPS = 2
REPETITIONS = 7


def strict_dump(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _block(value):
    return jax.tree.map(lambda item: item.block_until_ready(), value)


def _finite_list(values):
    out = [float(value) for value in values]
    if not all(math.isfinite(value) and value >= 0.0 for value in out):
        raise RuntimeError(f"non-finite or negative timing: {out}")
    return out


def build_product(case_id: str):
    case = CASES[case_id]
    rows, cols = case["shape"]
    shape = (rows, cols)
    parameters = case["parameters"]
    detector = Detector(pixel1=1.0e-4, pixel2=1.2e-4, max_shape=shape)
    integrator = AzimuthalIntegrator(
        0.205,
        rows * 1.0e-4 * 0.48,
        cols * 1.2e-4 * 0.52,
        0.008,
        -0.011,
        0.003,
        detector=detector,
        wavelength=1.0e-10,
    )
    operator, host_engine = pyfai_ad.from_pyfai_1d(
        integrator, shape, case["bins"], split="bbox"
    )
    rng = np.random.default_rng(20260828 + rows + parameters)
    slow, fast = np.meshgrid(
        np.linspace(-1.0, 1.0, rows),
        np.linspace(-1.0, 1.0, cols),
        indexing="ij",
    )
    image = (
        50.0
        + 120.0 * np.exp(-((slow + 0.22) / 0.17) ** 2)
        + 85.0 * np.exp(-((fast - 0.31) / 0.21) ** 2)
        + rng.normal(0.0, 0.8, shape)
    ).astype(np.float64)
    basis = []
    for index in range(parameters):
        sx = index % 4 + 1
        sy = index // 4 + 1
        field = np.cos(sx * math.pi * fast / 2.0) * np.cos(sy * math.pi * slow / 2.0)
        norm = float(np.sqrt(np.mean(field * field)))
        basis.append(field / norm)
    basis_np = np.asarray(basis, dtype=np.float64)
    base_flat_np = 1.0 + 0.03 * fast * fast + 0.02 * slow * slow
    truth = np.linspace(0.015, -0.012, parameters, dtype=np.float64)
    origin = np.linspace(-0.006, 0.004, parameters, dtype=np.float64)

    def host_flat(coefficients):
        return base_flat_np * np.exp(np.tensordot(coefficients, basis_np, axes=1))

    target_profile = np.asarray(
        host_engine.integrate(image.copy(), flat=host_flat(truth).copy()).intensity,
        dtype=np.float64,
    )
    weights = np.linspace(0.7, 1.3, target_profile.size, dtype=np.float64)

    def host_loss(coefficients):
        profile = host_engine.integrate(
            image.copy(), flat=host_flat(np.asarray(coefficients)).copy()
        ).intensity
        return float(np.mean(((np.asarray(profile) - target_profile) * weights) ** 2))

    image_jax = jnp.asarray(image)
    basis_jax = jnp.asarray(basis_np)
    base_flat_jax = jnp.asarray(base_flat_np)
    target_jax = jnp.asarray(target_profile)
    weights_jax = jnp.asarray(weights)

    def ad_loss(coefficients):
        flat = base_flat_jax * jnp.exp(jnp.tensordot(coefficients, basis_jax, axes=1))
        profile = operator.integrate(image_jax, flat=flat).intensity
        return jnp.mean(((profile - target_jax) * weights_jax) ** 2)

    return {
        "case": case,
        "operator": operator,
        "origin": origin,
        "host_loss": host_loss,
        "ad_loss": ad_loss,
        "nnz": int(np.asarray(operator.coefficients).size),
    }


def central_gradient(loss, point, step):
    gradient = np.empty_like(point, dtype=np.float64)
    for index in range(point.size):
        delta = np.zeros_like(point)
        delta[index] = step
        gradient[index] = (loss(point + delta) - loss(point - delta)) / (2.0 * step)
    return gradient


def worker_calibrate(case_id: str):
    setup_start = time.perf_counter()
    product = build_product(case_id)
    setup_seconds = time.perf_counter() - setup_start
    point = product["origin"]
    scan = []
    gradients = []
    for step in FD_STEPS:
        started = time.perf_counter()
        gradient = central_gradient(product["host_loss"], point, step)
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
    chosen_step = FD_STEPS[chosen_index]
    return {
        "method": "central_fd_calibration",
        "case_id": case_id,
        "setup_wall_seconds": setup_seconds,
        "steps": scan,
        "adjacent_max_abs_changes": stability,
        "chosen_step": chosen_step,
        "chosen_gradient": gradients[chosen_index].tolist(),
        "function_evaluations": 2 * point.size * len(FD_STEPS),
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
    }


def worker_ad(case_id: str):
    setup_start = time.perf_counter()
    product = build_product(case_id)
    setup_seconds = time.perf_counter() - setup_start
    point = jnp.asarray(product["origin"])
    differentiated = jax.jit(jax.value_and_grad(product["ad_loss"]))
    started = time.perf_counter()
    first = _block(differentiated(point))
    first_call = time.perf_counter() - started
    warmups = []
    for _ in range(WARMUPS):
        started = time.perf_counter()
        _block(differentiated(point))
        warmups.append(time.perf_counter() - started)
    repetitions = []
    result = first
    for _ in range(REPETITIONS):
        started = time.perf_counter()
        result = _block(differentiated(point))
        repetitions.append(time.perf_counter() - started)
    value, gradient = result
    return {
        "method": "jax_reverse_mode",
        "case_id": case_id,
        "setup_wall_seconds": setup_seconds,
        "first_call_wall_seconds": first_call,
        "warmup_wall_seconds": _finite_list(warmups),
        "raw_repetition_wall_seconds": _finite_list(repetitions),
        "median_wall_seconds": statistics.median(repetitions),
        "value": float(value),
        "gradient": np.asarray(gradient).tolist(),
        "differentiated_evaluations_per_gradient": 1,
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "nnz": product["nnz"],
    }


def worker_fd(case_id: str, step: float):
    setup_start = time.perf_counter()
    product = build_product(case_id)
    setup_seconds = time.perf_counter() - setup_start
    point = product["origin"]

    def full_gradient():
        return product["host_loss"](point), central_gradient(product["host_loss"], point, step)

    started = time.perf_counter()
    first = full_gradient()
    first_call = time.perf_counter() - started
    warmups = []
    for _ in range(WARMUPS):
        started = time.perf_counter()
        full_gradient()
        warmups.append(time.perf_counter() - started)
    repetitions = []
    result = first
    for _ in range(REPETITIONS):
        started = time.perf_counter()
        result = full_gradient()
        repetitions.append(time.perf_counter() - started)
    value, gradient = result
    return {
        "method": "pyfai_no_ad_central_fd",
        "case_id": case_id,
        "step": step,
        "setup_wall_seconds": setup_seconds,
        "first_call_wall_seconds": first_call,
        "warmup_wall_seconds": _finite_list(warmups),
        "raw_repetition_wall_seconds": _finite_list(repetitions),
        "median_wall_seconds": statistics.median(repetitions),
        "value": value,
        "gradient": gradient.tolist(),
        "primal_evaluations_per_gradient": 2 * point.size,
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "nnz": product["nnz"],
    }


def run_worker(args):
    if args.worker == "calibrate":
        result = worker_calibrate(args.case_id)
    elif args.worker == "ad":
        result = worker_ad(args.case_id)
    else:
        if args.step is None:
            raise RuntimeError("--step is required for the FD worker")
        result = worker_fd(args.case_id, args.step)
    strict_dump(args.worker_output, result)


def dependency_versions():
    return {
        name: importlib.metadata.version(name)
        for name in ("jax", "jaxlib", "numpy", "scipy", "pyFAI", "pyfai-ad")
    }


def run_child(method: str, case_id: str, output: Path, step=None):
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        method,
        "--case-id",
        case_id,
        "--worker-output",
        str(output),
    ]
    if step is not None:
        command.extend(("--step", str(step)))
    environment = dict(os.environ)
    environment.update(
        {
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1",
        }
    )
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    subprocess_seconds = time.perf_counter() - started
    result = json.loads(output.read_text(encoding="utf-8"))
    result["subprocess_wall_seconds"] = subprocess_seconds
    result["stdout"] = completed.stdout
    result["stderr"] = completed.stderr
    return result


def host_load():
    one, five, fifteen = os.getloadavg()
    return {"one_minute": one, "five_minute": five, "fifteen_minute": fifteen}


def main_run(args):
    wheel_sha256 = hashlib.sha256(args.wheel.read_bytes()).hexdigest()
    if wheel_sha256 != EXPECTED_WHEEL_SHA256:
        raise RuntimeError(f"wheel SHA-256 mismatch: {wheel_sha256}")
    correctness = json.loads(args.correctness.read_text(encoding="utf-8"))
    if correctness.get("result") != "public_correctness_pass":
        raise RuntimeError("utility is blocked until correctness passes")
    if correctness.get("candidate_identity") != CANDIDATE_IDENTITY:
        raise RuntimeError("correctness receipt has a different Candidate identity")
    load_start = host_load()
    rows = []
    with tempfile.TemporaryDirectory(prefix="pyfai-utility-", dir=args.output.parent) as directory:
        temporary = Path(directory)
        for case_id, dimensions in CASES.items():
            calibration = run_child("calibrate", case_id, temporary / f"{case_id}-calibration.json")
            ad = run_child("ad", case_id, temporary / f"{case_id}-ad.json")
            fd = run_child(
                "fd",
                case_id,
                temporary / f"{case_id}-fd.json",
                calibration["chosen_step"],
            )
            ad_gradient = np.asarray(ad["gradient"], dtype=np.float64)
            fd_gradient = np.asarray(fd["gradient"], dtype=np.float64)
            gradient_max_abs = float(np.max(np.abs(ad_gradient - fd_gradient)))
            gradient_rel_l2 = float(
                np.linalg.norm(ad_gradient - fd_gradient)
                / max(np.linalg.norm(fd_gradient), 1.0e-30)
            )
            gradient_max_relative_to_fd_scale = float(
                gradient_max_abs
                / max(float(np.max(np.abs(fd_gradient))), 1.0e-30)
            )
            value_abs = abs(ad["value"] - fd["value"])
            speedup = fd["median_wall_seconds"] / ad["median_wall_seconds"]
            first_call_speedup = fd["first_call_wall_seconds"] / ad["first_call_wall_seconds"]
            process_speedup = fd["subprocess_wall_seconds"] / ad["subprocess_wall_seconds"]
            rows.append(
                {
                    "case_id": case_id,
                    "dimensions": {
                        **dimensions,
                        "pixels": dimensions["shape"][0] * dimensions["shape"][1],
                        "nnz": ad["nnz"],
                    },
                    "accuracy": {
                        "value_absolute_error": value_abs,
                        "gradient_max_absolute_error": gradient_max_abs,
                        "gradient_relative_l2_error": gradient_rel_l2,
                        "gradient_max_relative_to_fd_scale": gradient_max_relative_to_fd_scale,
                        "acceptance": {
                            "value_absolute_error_max": 2.0e-5,
                            "gradient_max_relative_to_fd_scale_max": 5.0e-5,
                            "gradient_relative_l2_error_max": 5.0e-5,
                        },
                        "pass": bool(
                            value_abs <= 2.0e-5
                            and gradient_max_relative_to_fd_scale <= 5.0e-5
                            and gradient_rel_l2 <= 5.0e-5
                        ),
                    },
                    "fd_calibration": calibration,
                    "ad": ad,
                    "no_ad_fd": fd,
                    "speedup": speedup,
                    "speedup_classification": "positive" if speedup > 1.0 else "nonpositive_preserved",
                    "speedups": {
                        "steady_state": {
                            "ratio": speedup,
                            "classification": "positive" if speedup > 1.0 else "nonpositive_preserved",
                        },
                        "first_call_including_ad_compile": {
                            "ratio": first_call_speedup,
                            "classification": "positive" if first_call_speedup > 1.0 else "nonpositive_preserved",
                        },
                        "whole_subprocess": {
                            "ratio": process_speedup,
                            "classification": "positive" if process_speedup > 1.0 else "nonpositive_preserved",
                        },
                    },
                }
            )
    load_end = host_load()
    all_accuracy_pass = all(row["accuracy"]["pass"] for row in rows)
    receipt = {
        "format": "adct-pyfai-public-utility-v1",
        "status": "utility_complete" if all_accuracy_pass else "utility_accuracy_fail",
        "correctness_prerequisite": {
            "path": str(args.correctness),
            "sha256": hashlib.sha256(args.correctness.read_bytes()).hexdigest(),
            "result": correctness["result"],
        },
        "candidate_identity": CANDIDATE_IDENTITY,
        "problem_identity": PROBLEM_IDENTITY,
        "host_identity": HOST_IDENTITY,
        "artifact": {"filename": args.wheel.name, "sha256": wheel_sha256},
        "superseded_attempts": [
            {
                "path": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "classification": "benchmark_acceptance_rule_error",
                "reason": "Earlier attempts applied absolute or near-zero-component-normalized gradient ceilings to a full-gradient product. Raw values and timings are preserved; the final rule uses max error relative to the full FD-gradient scale plus relative L2 and does not change cases, methods, or timing disclosure.",
            }
            for path in args.superseded_attempt
        ],
        "superseded_prerequisite_results": [
            {
                "path": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "classification": "superseded_correctness_prerequisite",
                "reason": "The utility result was complete, but its correctness prerequisite preceded the added finite-difference and domain-negative evidence. Timings are preserved and the campaign was rerun against the final correctness receipt.",
            }
            for path in args.superseded_prerequisite
        ],
        "benchmark_contract": {
            "product": "full gradient of a scalar weighted 1D integrated-profile loss with respect to flat-field coefficients",
            "ad_method": "JIT-compiled JAX reverse-mode value_and_grad through pyfai_ad static CSR integration",
            "no_ad_method": "pinned pyFAI Host CSR primal with coordinate-wise calibrated central finite differences",
            "same_product": True,
            "fd_steps": FD_STEPS,
            "fd_selection": "minimum adjacent full-gradient max-absolute change over the declared scan",
            "warmups_per_arm": WARMUPS,
            "raw_repetitions_per_arm": REPETITIONS,
            "paired_order": "calibration, AD, no-AD FD; each in a fresh single-thread process",
            "negative_speedups_preserved": True,
        },
        "environment": {
            "hostname": platform.node(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "logical_cpus": os.cpu_count(),
            "dependencies": dependency_versions(),
            "threading": {
                "OMP_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1",
            },
            "load_start": load_start,
            "load_end": load_end,
        },
        "cases": rows,
        "claims": [
            "measured wall-time ratios apply only to the exact DSW3 CPU environment and declared cases",
            "reverse mode uses one differentiated evaluation versus 2p Host primal evaluations for coordinate-wise central FD",
        ],
        "nonclaims": [
            "no universal speed superiority",
            "no derivative through Host geometry, mask, bin, or split topology construction",
            "no GPU, OpenCL, multi-node, experimental-data, Examiner, registration, or release claim",
        ],
    }
    strict_dump(args.output, receipt)
    print(
        json.dumps(
            {
                "status": receipt["status"],
                "cases": len(rows),
                "accuracy_pass": sum(row["accuracy"]["pass"] for row in rows),
                "nonpositive_speedups": sum(row["speedup"] <= 1.0 for row in rows),
            },
            sort_keys=True,
        )
    )
    if not all_accuracy_pass:
        raise SystemExit(1)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--correctness", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--superseded-attempt", type=Path, action="append", default=[])
    parser.add_argument("--superseded-prerequisite", type=Path, action="append", default=[])
    parser.add_argument("--worker", choices=("calibrate", "ad", "fd"))
    parser.add_argument("--case-id", choices=tuple(CASES))
    parser.add_argument("--step", type=float)
    parser.add_argument("--worker-output", type=Path)
    return parser.parse_args()


def main():
    args = parse_args()
    if args.worker:
        if args.case_id is None or args.worker_output is None:
            raise RuntimeError("worker mode requires --case-id and --worker-output")
        run_worker(args)
        return
    if args.wheel is None or args.correctness is None or args.output is None:
        raise RuntimeError("main mode requires --wheel, --correctness, and --output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    main_run(args)


if __name__ == "__main__":
    main()
