"""Orchestrate independent pyFAI FD and pyFAI-AD reverse-mode timing."""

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

import pyfai_ad
from utility_product import CASES, FD_STEPS, REPETITIONS, WARMUPS, build_host_product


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


def strict_dump(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def block(value):
    return jax.tree.map(lambda item: item.block_until_ready(), value)


def finite_times(values):
    result = [float(value) for value in values]
    if not all(math.isfinite(value) and value >= 0.0 for value in result):
        raise RuntimeError(f"invalid timing values: {result}")
    return result


def build_ad_product(case_id: str):
    host = build_host_product(case_id)
    operator, _ = pyfai_ad.from_pyfai_1d(
        host["integrator"],
        host["shape"],
        host["case"]["bins"],
        split="bbox",
    )
    image = jnp.asarray(host["image"])
    basis = jnp.asarray(host["basis"])
    base_flat = jnp.asarray(host["base_flat"])
    target = jnp.asarray(host["target"])
    weights = jnp.asarray(host["weights"])

    def loss(coefficients):
        flat = base_flat * jnp.exp(jnp.tensordot(coefficients, basis, axes=1))
        profile = operator.integrate(image, flat=flat).intensity
        return jnp.mean(((profile - target) * weights) ** 2)

    return host, operator, loss


def worker_topology(case_id: str):
    host, operator, _ = build_ad_product(case_id)
    host_coefficients, host_pixels, host_indptr = host["engine"].lut
    host_bins = np.repeat(
        np.arange(int(host["case"]["bins"]), dtype=np.int32),
        np.diff(np.asarray(host_indptr)).astype(np.int64),
    )
    candidate_coefficients = np.asarray(operator.coefficients)
    coefficient_max_abs = (
        float(np.max(np.abs(candidate_coefficients - np.asarray(host_coefficients))))
        if candidate_coefficients.size
        else 0.0
    )
    checks = {
        "coefficient_shape_equal": candidate_coefficients.shape
        == np.asarray(host_coefficients).shape,
        "coefficient_dtype_equal": candidate_coefficients.dtype
        == np.asarray(host_coefficients).dtype,
        "coefficient_max_abs": coefficient_max_abs,
        "pixel_indices_equal": bool(
            np.array_equal(np.asarray(operator.pixel_indices), np.asarray(host_pixels))
        ),
        "bin_indices_equal": bool(
            np.array_equal(np.asarray(operator.bin_indices), host_bins)
        ),
        "image_shape_equal": tuple(operator.image_shape) == tuple(host["shape"]),
        "bin_count_equal": int(operator.bins) == int(host["case"]["bins"]),
        "nnz_equal": int(candidate_coefficients.size) == int(host["nnz"]),
    }
    passed = bool(
        checks["coefficient_shape_equal"]
        and checks["coefficient_dtype_equal"]
        and checks["coefficient_max_abs"] == 0.0
        and checks["pixel_indices_equal"]
        and checks["bin_indices_equal"]
        and checks["image_shape_equal"]
        and checks["bin_count_equal"]
        and checks["nnz_equal"]
    )
    return {
        "case_id": case_id,
        "status": "pass" if passed else "fail",
        "timed": False,
        "host_construction": "AzimuthalIntegrator.setup_sparse_integrator",
        "candidate_construction": "pyfai_ad.from_pyfai_1d",
        "checks": checks,
    }


def worker_ad(case_id: str):
    setup_started = time.perf_counter()
    host, operator, loss = build_ad_product(case_id)
    setup_seconds = time.perf_counter() - setup_started
    point = jnp.asarray(host["origin"])
    differentiated = jax.jit(jax.value_and_grad(loss))
    started = time.perf_counter()
    first = block(differentiated(point))
    first_call = time.perf_counter() - started
    warmups = []
    for _ in range(WARMUPS):
        started = time.perf_counter()
        block(differentiated(point))
        warmups.append(time.perf_counter() - started)
    repetitions = []
    result = first
    for _ in range(REPETITIONS):
        started = time.perf_counter()
        result = block(differentiated(point))
        repetitions.append(time.perf_counter() - started)
    value, gradient = result
    return {
        "method": "jax_reverse_mode",
        "case_id": case_id,
        "setup_wall_seconds": setup_seconds,
        "first_call_wall_seconds": first_call,
        "warmup_wall_seconds": finite_times(warmups),
        "raw_repetition_wall_seconds": finite_times(repetitions),
        "median_wall_seconds": statistics.median(repetitions),
        "value": float(value),
        "value_dtype": str(np.asarray(value).dtype),
        "gradient": np.asarray(gradient).tolist(),
        "gradient_dtype": str(np.asarray(gradient).dtype),
        "differentiated_evaluations_per_value_and_gradient": 1,
        "peak_rss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "nnz": int(np.asarray(operator.coefficients).size),
    }


def run_ad_worker(args):
    result = (
        worker_topology(args.case_id)
        if args.worker == "topology"
        else worker_ad(args.case_id)
    )
    strict_dump(args.worker_output, result)


def dependency_versions():
    return {
        name: importlib.metadata.version(name)
        for name in ("jax", "jaxlib", "numpy", "scipy", "pyFAI", "pyfai-ad")
    }


def run_child(method: str, case_id: str, output: Path, step=None):
    if method in {"calibrate", "fd"}:
        command = [
            sys.executable,
            str(ROOT / "host_fd_worker.py"),
            "--mode",
            method,
            "--case-id",
            case_id,
            "--output",
            str(output),
        ]
    else:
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
    result = json.loads(output.read_text(encoding="utf-8"))
    result["subprocess_wall_seconds"] = time.perf_counter() - started
    result["stdout"] = completed.stdout
    result["stderr"] = completed.stderr
    return result


def host_load():
    one, five, fifteen = os.getloadavg()
    return {"one_minute": one, "five_minute": five, "fifteen_minute": fifteen}


def preserved(paths, classification, reason):
    return [
        {
            "path": str(path),
            "sha256": sha256(path),
            "classification": classification,
            "reason": reason,
        }
        for path in paths
    ]


def main_run(args):
    wheel_sha256 = sha256(args.wheel)
    if wheel_sha256 != EXPECTED_WHEEL_SHA256:
        raise RuntimeError(f"wheel SHA-256 mismatch: {wheel_sha256}")
    correctness = json.loads(args.correctness.read_text(encoding="utf-8"))
    if correctness.get("result") != "public_correctness_pass":
        raise RuntimeError("utility is blocked until correctness passes")
    if correctness.get("candidate_identity") != CANDIDATE_IDENTITY:
        raise RuntimeError("correctness receipt has a different Candidate identity")
    load_start = host_load()
    rows = []
    with tempfile.TemporaryDirectory(
        prefix="pyfai-utility-v2-", dir=args.output.parent
    ) as directory:
        temporary = Path(directory)
        for case_id, dimensions in CASES.items():
            topology = run_child(
                "topology", case_id, temporary / f"{case_id}-topology.json"
            )
            if topology["status"] != "pass":
                raise RuntimeError(f"topology equivalence failed for {case_id}")
            calibration = run_child(
                "calibrate", case_id, temporary / f"{case_id}-calibration.json"
            )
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
            gradient_scaled = float(
                gradient_max_abs
                / max(float(np.max(np.abs(fd_gradient))), 1.0e-30)
            )
            value_abs = abs(ad["value"] - fd["value"])
            steady_speedup = fd["median_wall_seconds"] / ad["median_wall_seconds"]
            first_speedup = fd["first_call_wall_seconds"] / ad["first_call_wall_seconds"]
            process_speedup = fd["subprocess_wall_seconds"] / ad["subprocess_wall_seconds"]
            accuracy_pass = bool(
                value_abs <= 2.0e-5
                and gradient_scaled <= 5.0e-5
                and gradient_rel_l2 <= 5.0e-5
                and ad["value_dtype"] == "float64"
                and ad["gradient_dtype"] == "float64"
            )
            rows.append(
                {
                    "case_id": case_id,
                    "dimensions": {
                        **dimensions,
                        "pixels": dimensions["shape"][0] * dimensions["shape"][1],
                        "nnz": ad["nnz"],
                    },
                    "topology_equivalence": topology,
                    "accuracy": {
                        "value_absolute_error": value_abs,
                        "gradient_max_absolute_error": gradient_max_abs,
                        "gradient_relative_l2_error": gradient_rel_l2,
                        "gradient_max_relative_to_fd_scale": gradient_scaled,
                        "acceptance": {
                            "value_absolute_error_max": 2.0e-5,
                            "gradient_max_relative_to_fd_scale_max": 5.0e-5,
                            "gradient_relative_l2_error_max": 5.0e-5,
                            "ad_value_dtype": "float64",
                            "ad_gradient_dtype": "float64",
                        },
                        "pass": accuracy_pass,
                    },
                    "fd_calibration": calibration,
                    "ad": ad,
                    "no_ad_fd": fd,
                    "speedup": steady_speedup,
                    "speedup_classification": (
                        "positive"
                        if steady_speedup > 1.0
                        else "nonpositive_preserved"
                    ),
                    "speedups": {
                        "steady_state": {
                            "ratio": steady_speedup,
                            "classification": "positive"
                            if steady_speedup > 1.0
                            else "nonpositive_preserved",
                        },
                        "first_call_including_ad_compile": {
                            "ratio": first_speedup,
                            "classification": "positive"
                            if first_speedup > 1.0
                            else "nonpositive_preserved",
                        },
                        "whole_subprocess": {
                            "ratio": process_speedup,
                            "classification": "positive"
                            if process_speedup > 1.0
                            else "nonpositive_preserved",
                        },
                    },
                }
            )
    all_pass = all(
        row["accuracy"]["pass"]
        and row["topology_equivalence"]["status"] == "pass"
        for row in rows
    )
    receipt = {
        "format": "adct-pyfai-public-utility-v2",
        "status": "utility_complete" if all_pass else "utility_accuracy_fail",
        "correctness_prerequisite": {
            "path": str(args.correctness),
            "sha256": sha256(args.correctness),
            "result": correctness["result"],
            "coverage_scope": correctness["coverage"]["scope"],
        },
        "candidate_identity": CANDIDATE_IDENTITY,
        "problem_identity": PROBLEM_IDENTITY,
        "host_identity": HOST_IDENTITY,
        "artifact": {"filename": args.wheel.name, "sha256": wheel_sha256},
        "independent_fd_worker": {
            "path": "host_fd_worker.py",
            "sha256": sha256(ROOT / "host_fd_worker.py"),
            "product_path": "utility_product.py",
            "product_sha256": sha256(ROOT / "utility_product.py"),
            "forbidden_imports": ["jax", "pyfai_ad"],
            "host_construction": "AzimuthalIntegrator.setup_sparse_integrator",
        },
        "preserved_prior_results": preserved(
            args.superseded_utility,
            "superseded_nonindependent_fd_worker",
            "The prior utility runner imported Candidate and JAX in the FD process. Receipts remain append-only and are not current utility evidence.",
        ),
        "benchmark_contract": {
            "product": "full gradient of a scalar weighted 1D integrated-profile loss with respect to flat-field coefficients",
            "ad_method": "JIT-compiled JAX reverse-mode value_and_grad through the Candidate static CSR operator",
            "no_ad_method": "Candidate-free pinned-pyFAI CSR primal with coordinate-wise calibrated central finite differences",
            "same_product": True,
            "untimed_topology_equivalence_required": True,
            "fd_steps": FD_STEPS,
            "fd_selection": "minimum adjacent full-gradient max-absolute change over the declared scan",
            "warmups_per_arm": WARMUPS,
            "raw_repetitions_per_arm": REPETITIONS,
            "paired_order": "untimed topology check, independent FD calibration, AD timing, independent FD timing",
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
            "load_end": host_load(),
        },
        "cases": rows,
        "claims": [
            "measured wall-time ratios apply only to the exact DSW3 CPU environment and declared cases",
            "timed value plus full gradient uses one differentiated evaluation for reverse mode and 2p+1 Host primal evaluations for central FD; gradient alone uses 2p",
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
                "topology_pass": sum(
                    row["topology_equivalence"]["status"] == "pass" for row in rows
                ),
                "nonpositive_speedups": sum(row["speedup"] <= 1.0 for row in rows),
            },
            sort_keys=True,
        )
    )
    if not all_pass:
        raise SystemExit(1)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--correctness", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--superseded-utility", type=Path, action="append", default=[])
    parser.add_argument("--worker", choices=("topology", "ad"))
    parser.add_argument("--case-id", choices=tuple(CASES))
    parser.add_argument("--step", type=float)
    parser.add_argument("--worker-output", type=Path)
    return parser.parse_args()


def main():
    args = parse_args()
    if args.worker:
        if args.case_id is None or args.worker_output is None:
            raise RuntimeError("worker mode requires --case-id and --worker-output")
        run_ad_worker(args)
        return
    if args.wheel is None or args.correctness is None or args.output is None:
        raise RuntimeError("main mode requires --wheel, --correctness, and --output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    main_run(args)


if __name__ == "__main__":
    main()
