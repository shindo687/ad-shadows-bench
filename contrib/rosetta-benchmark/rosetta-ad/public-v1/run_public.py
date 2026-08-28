"""Public correctness runner; execute remotely on an ECS host.

The candidate is called only through ``adapter.py``. Expected values and the
finite-difference control below are independent NumPy calculations.
"""

from __future__ import print_function

import argparse
import hashlib
import json
import platform
import socket
import sys
import time

import numpy as np

from adapter import run_case


STATES = np.asarray([-1.0, 1.0, 1.0, -1.0], dtype=np.float64)


def _oracle(energies, weights):
    signed = energies[:, 2, :] - energies[:, 3, :] - energies[:, 0, :] + energies[:, 1, :]
    return float(np.mean(np.dot(signed, weights))), np.mean(signed, axis=0)


def _sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        digest.update(handle.read())
    return digest.hexdigest()


def _fd_loss(batch, weights, targets, index, step):
    plus = weights.copy(); plus[index] += step
    minus = weights.copy(); minus[index] -= step
    plus_loss = _oracle_loss(batch, plus, targets)
    minus_loss = _oracle_loss(batch, minus, targets)
    return (plus_loss - minus_loss) / (2.0 * step)


def _oracle_loss(batch, weights, targets):
    values = np.asarray([_oracle(case, weights)[0] for case in batch], dtype=np.float64)
    residual = values - targets
    return 0.5 * float(np.mean(residual * residual))


def run(case_path, output_path):
    with open(case_path, "r") as handle:
        case = json.load(handle)
    batch = np.asarray(case["energies"], dtype=np.float64)
    weights = np.asarray(case["weights"], dtype=np.float64)
    targets = np.asarray(case["experimental_ddg"], dtype=np.float64)
    candidate = run_case(case_path)

    oracle_values = []
    oracle_jacobian = []
    for one_case in batch:
        value, gradient = _oracle(one_case, weights)
        oracle_values.append(value)
        oracle_jacobian.append(gradient)
    oracle_values = np.asarray(oracle_values)
    oracle_jacobian = np.asarray(oracle_jacobian)
    residual = oracle_values - targets
    oracle_loss = 0.5 * float(np.mean(residual * residual))
    oracle_loss_grad = np.mean(residual[:, None] * oracle_jacobian, axis=0)

    candidate_values = np.asarray([row["value"] for row in candidate["ddg"]])
    candidate_jacobian = np.asarray([row["gradient"] for row in candidate["ddg"]])
    candidate_loss = candidate["loss"]
    checks = {
        "ddg_value": bool(np.allclose(candidate_values, oracle_values, rtol=1e-12, atol=1e-13)),
        "ddg_gradient": bool(np.allclose(candidate_jacobian, oracle_jacobian, rtol=1e-12, atol=1e-13)),
        "loss_value": bool(np.allclose(candidate_loss["value"], oracle_loss, rtol=1e-12, atol=1e-13)),
        "loss_gradient": bool(np.allclose(candidate_loss["gradient"], oracle_loss_grad, rtol=1e-11, atol=1e-12)),
    }
    fd_rows = []
    for step in [1e-2, 1e-4, 1e-6, 1e-8, 1e-10]:
        fd = np.asarray([_fd_loss(batch, weights, targets, i, step)
                         for i in range(weights.size)])
        fd_rows.append({"step": step, "gradient": fd.tolist(),
                        "max_abs_error": float(np.max(np.abs(fd - oracle_loss_grad)))})
    checks["fd_best"] = bool(min(row["max_abs_error"] for row in fd_rows) < 1e-8)

    receipt = {
        "schema_version": "rosetta-ad-public-result-v1",
        "problem_id": case["problem_id"],
        "candidate": "rosetta-ad-0.1.0",
        "candidate_kind": "post-extraction-score-table-surrogate",
        "licensed_rosetta_executed": False,
        "nonclaim": "No Rosetta/PyRosetta runtime or Rosetta-generated SQLite table was available; this receipt validates only the bounded arithmetic/AD surface.",
        "case_sha256": _sha(case_path),
        "host": {"hostname": socket.gethostname(), "platform": platform.platform(),
                 "python": sys.version, "numpy": np.__version__},
        "checks": checks,
        "all_applicable_pass": bool(all(checks.values())),
        "oracle": {"ddg": oracle_values.tolist(), "loss": oracle_loss,
                   "loss_gradient": oracle_loss_grad.tolist()},
        "candidate_observation": candidate,
        "fd_scan": fd_rows,
        "wall_seconds": None,
    }
    start = time.time()
    # A second invocation confirms deterministic output without treating timing as a gate.
    second = run_case(case_path)
    receipt["wall_seconds"] = time.time() - start
    receipt["deterministic_replay"] = bool(second == candidate)
    with open(output_path, "w") as handle:
        json.dump(receipt, handle, indent=2, sort_keys=True)
    print(json.dumps({"host": receipt["host"]["hostname"],
                      "all_applicable_pass": receipt["all_applicable_pass"],
                      "deterministic_replay": receipt["deterministic_replay"],
                      "fd_best_error": min(row["max_abs_error"] for row in fd_rows)},
                     sort_keys=True))
    return 0 if receipt["all_applicable_pass"] and receipt["deterministic_replay"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", default="cases.json")
    parser.add_argument("--output", default="result.json")
    args = parser.parse_args()
    raise SystemExit(run(args.case, args.output))

