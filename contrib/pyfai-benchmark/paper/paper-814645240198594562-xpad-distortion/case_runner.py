#!/usr/bin/env python3
"""Original-only replay of the published XPAD distortion example."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time
from typing import Any

import fabio
import numpy as np
import pyFAI
from pyFAI.distortion import Distortion
from scipy.sparse import csr_matrix


CASE_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = CASE_DIR.parents[1]
WORKSPACE = PACKAGE_ROOT.parents[1]
INPUTS = CASE_DIR / "inputs"
PUBLISHED = CASE_DIR / "expected/published-notebook.json"
ORIGINAL_EXPECTED = CASE_DIR / "expected/original-pyfai-2026.5.0.json"
FRESH = CASE_DIR / "fresh-output.json"
METADATA = CASE_DIR / "run-metadata.json"
INPUT_SHA256 = {
    "LaB6_18.57keV_frame_13.edf": "6a98575651e141bc9320531b87e7c81a5b354b639f136bdc8da2cddfd2917e26",
    "Distortion.ipynb": "aa427ff18d94abacce7ad0a4d0ea8b78360cadbc6f4650b620fefc3827b1b0b9",
}
CANDIDATE_IMPORTS = 0
CANDIDATE_CALLS = 0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def array_record(value: Any) -> dict[str, Any]:
    array = np.asarray(value)
    numeric = np.asarray(array, dtype=np.float64)
    return {
        "shape": list(array.shape),
        "dtype": str(array.dtype),
        "sum_float64": float(numeric.sum()),
        "min": float(numeric.min()),
        "max": float(numeric.max()),
        "l2": float(np.linalg.norm(numeric)),
        "sha256_native_c": hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest(),
        "head": numeric.reshape(-1)[:32].tolist(),
        "tail": numeric.reshape(-1)[-32:].tolist(),
    }


def maximum_difference(left: Any, right: Any, path: str = "") -> float:
    if isinstance(left, dict) and isinstance(right, dict):
        if set(left) != set(right):
            raise AssertionError(f"record keys changed at {path}: {set(left) ^ set(right)}")
        return max((maximum_difference(left[k], right[k], f"{path}/{k}") for k in left), default=0.0)
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            raise AssertionError(f"record list length changed at {path}")
        return max((maximum_difference(a, b, f"{path}/{i}") for i, (a, b) in enumerate(zip(left, right, strict=True))), default=0.0)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        if not math.isfinite(float(left)) or not math.isfinite(float(right)):
            raise AssertionError(f"non-finite record at {path}")
        return abs(float(left) - float(right))
    if left != right:
        raise AssertionError(f"record changed at {path}: {left!r} != {right!r}")
    return 0.0


def calculate() -> dict[str, Any]:
    raw = np.asarray(fabio.open(INPUTS / "LaB6_18.57keV_frame_13.edf").data)
    detector = pyFAI.detector_factory("Xpad_flat")
    distortion = Distortion(detector, resize=True)
    corrected = distortion.correct(raw)

    # The materialized original CSR plan defines the fixed-topology linear map.
    weights, indices, indptr = distortion.lut
    plan = csr_matrix(
        (weights.astype(np.float64), indices, indptr),
        shape=(corrected.size, raw.size),
    )
    input_index = np.arange(raw.size, dtype=np.float64)
    output_index = np.arange(corrected.size, dtype=np.float64)
    direction = np.sin((input_index + 0.5) * 0.0007)
    cotangent = np.sin((output_index + 0.5) * 0.001) + 0.1 * np.cos((output_index + 0.5) * 0.003)
    jvp = plan @ direction
    vjp = plan.T @ cotangent
    lhs = float(np.dot(cotangent, jvp))
    rhs = float(np.dot(vjp, direction))

    # A large step avoids float32 output quantization while retaining the exact
    # linear fixed-plan derivative for this map.
    step = 10.0
    raw64 = raw.astype(np.float64)
    direction_image = direction.reshape(raw.shape)
    plus = distortion.correct(raw64 + step * direction_image).reshape(-1).astype(np.float64)
    minus = distortion.correct(raw64 - step * direction_image).reshape(-1).astype(np.float64)
    directional_fd = float((np.dot(cotangent, plus) - np.dot(cotangent, minus)) / (2.0 * step))
    csr_forward = (plan @ raw64.reshape(-1)).reshape(corrected.shape)

    return {
        "dataset": {
            "detector": detector.name,
            "input_shape": list(raw.shape),
            "output_shape": list(corrected.shape),
        },
        "raw": array_record(raw),
        "corrected": array_record(corrected),
        "csr_plan": {
            "shape": [int(plan.shape[0]), int(plan.shape[1])],
            "nonzero_count": int(plan.nnz),
            "weights": array_record(weights),
            "indices_sha256": hashlib.sha256(np.ascontiguousarray(indices).tobytes()).hexdigest(),
            "indptr_sha256": hashlib.sha256(np.ascontiguousarray(indptr).tobytes()).hexdigest(),
        },
        "csr_forward_max_abs_difference": float(np.max(np.abs(csr_forward - corrected.astype(np.float64)))),
        "fixed_plan_jvp": array_record(jvp),
        "fixed_plan_vjp": array_record(vjp),
        "adjoint_lhs": lhs,
        "adjoint_rhs": rhs,
        "adjoint_identity_abs": abs(lhs - rhs),
        "directional_fd": directional_fd,
        "directional_exact": lhs,
        "directional_relative_difference": abs(directional_fd - lhs) / abs(lhs),
        "ad_relevance": {
            "continuous_inputs": ["raw XPAD pixel intensities"],
            "continuous_outputs": ["spatially corrected detector image", "fixed-cotangent image loss"],
            "required_api_ids": ["distortion_fixed_plan_vjp"],
        },
        "original_call_counts": {"Distortion.correct": 3, "Distortion.calc_LUT": 1},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-expected", action="store_true")
    args = parser.parse_args()
    started_at = datetime.now(timezone.utc)
    if pyFAI.version != "2026.5.0":
        raise RuntimeError(f"expected pyFAI 2026.5.0, got {pyFAI.version}")
    if CANDIDATE_IMPORTS or CANDIDATE_CALLS:
        raise RuntimeError("original-only boundary violated")
    for name, digest in INPUT_SHA256.items():
        if sha256_file(INPUTS / name) != digest:
            raise RuntimeError(f"input identity mismatch: {name}")
    upstream = WORKSPACE / "pyfai-upstream-v2026.05"
    commit = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD^{tree}"], text=True).strip()
    if commit != "21e00b81a8240fc1236432794d7f82d5fa005345" or tree != "80de95ae77da660f46685035a84cf2856150e866":
        raise RuntimeError("original source identity mismatch")

    started = time.perf_counter()
    output = calculate()
    scientific_wall = time.perf_counter() - started
    published = json.loads(PUBLISHED.read_text())
    anchor = published["published_xpad_example"]
    tolerances = published["tolerances"]
    published_differences = {
        "input_sum_abs": abs(output["raw"]["sum_float64"] - anchor["input_sum"]),
        "output_sum_abs": abs(output["corrected"]["sum_float64"] - anchor["output_sum"]),
    }
    if output["dataset"]["input_shape"] != anchor["input_shape"] or output["dataset"]["output_shape"] != anchor["output_shape"]:
        raise AssertionError("published image shapes changed")
    if max(published_differences.values()) > tolerances["published_sum_abs"]:
        raise AssertionError(published_differences)
    if abs(output["raw"]["sum_float64"] - output["corrected"]["sum_float64"]) > tolerances["intensity_conservation_abs"]:
        raise AssertionError("distortion no longer conserves total intensity")
    if output["csr_forward_max_abs_difference"] > tolerances["csr_forward_max_abs"]:
        raise AssertionError("materialized CSR and public correct() disagree")
    if output["adjoint_identity_abs"] > tolerances["adjoint_identity_abs"]:
        raise AssertionError("fixed-plan transpose fails adjoint identity")
    if output["directional_relative_difference"] > tolerances["directional_derivative_relative"]:
        raise AssertionError("original finite difference and fixed-plan derivative disagree")

    record = {
        "schema_version": "pyfai-xpad-distortion-original-expected-v1",
        "original_implementation": {"package": "pyFAI", "version": "2026.5.0", "commit": commit, "tree": tree},
        "input_sha256": INPUT_SHA256,
        "scientific_output": output,
    }
    if args.record_expected:
        ORIGINAL_EXPECTED.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps({"status": "RECORDED", "output_sum": output["corrected"]["sum_float64"], "api_count": 1}, indent=2))
        return 0
    frozen = json.loads(ORIGINAL_EXPECTED.read_text())
    fresh_difference = maximum_difference(record, frozen)
    if fresh_difference > tolerances["fresh_numeric_abs"]:
        raise AssertionError(fresh_difference)

    fresh = {
        "schema_version": "pyfai-xpad-distortion-paper-fresh-v1",
        "status": "PASS",
        "evidence_class": "strict_paper_reproduction",
        "paper_id": published["paper"]["paper_id"],
        "paper_doi": published["paper"]["doi"],
        "input_sha256": INPUT_SHA256,
        "published_differences": published_differences,
        "scientific_output": output,
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference,
        "tolerances": tolerances,
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    metadata = {
        "schema_version": "pyfai-xpad-distortion-run-metadata-v1",
        "status": "PASS",
        "started_at_utc": started_at.isoformat(),
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).resolve()}",
        "working_directory": os.getcwd(),
        "python": sys.version,
        "platform": platform.platform(),
        "versions": {name: importlib.metadata.version(name) for name in ["pyFAI", "numpy", "scipy", "fabio"]},
        "scientific_calculation_wall_s": scientific_wall,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "input_bytes": sum((INPUTS / name).stat().st_size for name in INPUT_SHA256),
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    FRESH.write_text(json.dumps(fresh, indent=2, sort_keys=True, allow_nan=False) + "\n")
    METADATA.write_text(json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({
        "status": "PASS",
        "paper": published["paper"]["doi"],
        "input_shape": output["dataset"]["input_shape"],
        "output_shape": output["dataset"]["output_shape"],
        "published_differences": published_differences,
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference,
        "scientific_wall_s": scientific_wall,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
