#!/usr/bin/env python3
"""Original-only replay of the pyFAI ID29 CeO2 translation-table case."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import glob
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
import tarfile
import tempfile
import time
from typing import Any

import fabio
import numpy as np
import pyFAI
from pyFAI.goniometer import GeometryTransformation, GoniometerRefinement


CASE_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = CASE_DIR.parents[1]
WORKSPACE = PACKAGE_ROOT.parents[1]
INPUTS = CASE_DIR / "inputs"
PUBLISHED = CASE_DIR / "expected/published-notebook.json"
ORIGINAL_EXPECTED = CASE_DIR / "expected/original-pyfai-2026.5.0.json"
FRESH = CASE_DIR / "fresh-output.json"
METADATA = CASE_DIR / "run-metadata.json"
INPUT_SHA256 = {
    "MX_ceria.tar.bz2": "93c637ed82cf3be607461fa6c493414af783918c809c0d225b90ab5505b33ac2",
    "PMC7842211-fullTextXML.xml": "23a9b150baf87ca484c6d0ecec3c74bf0f1e31e184c26bd3f5a6934261011be6",
    "TTcalibration.ipynb": "1953dbdb20eb2b7449ceb7372911b04d6864f4f313f4b9a90b43f4fed8b8d31a",
}
CANDIDATE_IMPORTS = 0
CANDIDATE_CALLS = 0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pack(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): pack(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [pack(child) for child in value]
    array = np.asarray(value)
    if array.ndim == 0:
        scalar = float(array)
        if not math.isfinite(scalar):
            return {"nonfinite_float": repr(scalar)}
        return scalar
    finite = np.isfinite(array)
    flat = array.reshape(-1)
    values = [float(item) if finite.reshape(-1)[i] else None for i, item in enumerate(flat)]
    return {"shape": list(array.shape), "values": values}


def maximum_difference(left: Any, right: Any) -> float:
    if isinstance(left, dict) and isinstance(right, dict):
        if set(left) != set(right):
            raise AssertionError(f"record keys changed: {set(left) ^ set(right)}")
        return max((maximum_difference(left[key], right[key]) for key in left), default=0.0)
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            raise AssertionError("record list length changed")
        return max((maximum_difference(a, b) for a, b in zip(left, right, strict=True)), default=0.0)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        if not math.isfinite(float(left)) or not math.isfinite(float(right)):
            raise AssertionError("non-finite numeric record")
        return abs(float(left) - float(right))
    if left != right:
        raise AssertionError(f"record value changed: {left!r} != {right!r}")
    return 0.0


def header_number(header: dict, key: str) -> float:
    for line in header.get("_array_data.header_contents", "").split("\n"):
        words = line.split()
        if len(words) >= 3 and words[1] == key:
            return float(words[2])
    raise KeyError(key)


def safe_extract(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:bz2") as stream:
        destination_resolved = destination.resolve()
        for member in stream.getmembers():
            target = (destination / member.name).resolve()
            if destination_resolved != target and destination_resolved not in target.parents:
                raise RuntimeError(f"unsafe archive member: {member.name}")
        stream.extractall(destination, filter="data")


def finite_gradient(function, point: np.ndarray, step: float) -> np.ndarray:
    gradient = np.empty_like(point)
    for index in range(point.size):
        direction = np.zeros_like(point)
        direction[index] = step
        gradient[index] = (function(point + direction) - function(point - direction)) / (2.0 * step)
    return gradient


def calculate(extracted_root: Path) -> dict[str, Any]:
    files = glob.glob(str(extracted_root / "**" / "*"), recursive=True)
    image_files = sorted(path for path in files if path.endswith(".cbf"))
    poni_files = sorted(path for path in files if path.endswith(".poni"))
    if len(image_files) != 7 or len(poni_files) != 7:
        raise RuntimeError("expected seven ID29 images and seven PONI files")

    first = fabio.open(image_files[0])
    wavelength = header_number(first.header, "Wavelength") * 1e-10
    detector = pyFAI.detector_factory("Pilatus6M")
    calibrant = pyFAI.calibrant.get_calibrant("CeO2")
    calibrant.wavelength = wavelength
    transform = GeometryTransformation(
        param_names=["dist_offset", "dist_scale", "poni1", "poni2", "rot1", "rot2"],
        dist_expr="pos * dist_scale + dist_offset",
        poni1_expr="poni1", poni2_expr="poni2",
        rot1_expr="rot1", rot2_expr="rot2", rot3_expr="0.0",
    )
    initial = np.array([0.0, 1.0, 0.2, 0.2, 0.0, 0.0])
    refinement = GoniometerRefinement(
        dict(zip(transform.param_names, initial, strict=True)),
        pos_function=lambda header: header_number(header, "Detector_distance"),
        trans_function=transform,
        detector=detector,
        wavelength=wavelength,
    )
    images = []
    for poni_path in poni_files:
        base = os.path.splitext(poni_path)[0]
        frame = fabio.open(base + ".cbf")
        images.append(np.asarray(frame.data))
        refinement.new_geometry(
            os.path.basename(base), image=frame.data, metadata=frame.header,
            control_points=base + ".npt", geometry=poni_path,
            calibrant=calibrant,
        )

    initial_objective = float(refinement.chi2(initial))
    refinement.refine3(verbose=False)
    final_parameters = np.asarray(refinement.param, dtype=float)
    final_objective = float(refinement.chi2(final_parameters))
    positions = [header_number(fabio.open(path).header, "Detector_distance") for path in image_files]
    geometry_parameters = []
    calibration_residuals = {}
    calibration_objectives = {}
    for label, single in refinement.single_geometries.items():
        position = float(single.get_position())
        translated = transform(final_parameters, position)._asdict()
        geometry6 = np.array([translated.get(name, 0.0) for name in ["dist", "poni1", "poni2", "rot1", "rot2", "rot3"]])
        geometry_parameters.append({"label": label, "position_m": position, "geometry6": pack(geometry6)})
        geometry_refinement = single.geometry_refinement
        data = np.asarray(geometry_refinement.data)
        residual = geometry_refinement.residu1(geometry6, data[:, 0], data[:, 1], data[:, 2])
        calibration_residuals[label] = pack(residual)
        calibration_objectives[label] = float(np.dot(residual, residual))

    objective = lambda parameters: float(refinement.chi2(np.asarray(parameters, dtype=float)))
    step = 1e-6
    half_step = step / 2.0
    gradient = finite_gradient(objective, final_parameters, step)
    gradient_half = finite_gradient(objective, final_parameters, half_step)
    direction = np.array([0.2, -0.1, 0.15, -0.12, 0.08, -0.05])
    direction /= np.linalg.norm(direction)
    hvp_step = 2e-5
    gradient_plus = finite_gradient(objective, final_parameters + hvp_step * direction, half_step)
    gradient_minus = finite_gradient(objective, final_parameters - hvp_step * direction, half_step)
    hvp = (gradient_plus - gradient_minus) / (2.0 * hvp_step)

    multigeometry = refinement.get_mg(positions)
    multigeometry.radial_range = (0.0, 65.0)
    result = multigeometry.integrate1d(images, 10000)
    profile = {
        "radial_two_theta_deg": pack(result.radial),
        "intensity": pack(result.intensity),
        "sum_signal": pack(result.sum_signal),
        "sum_normalization": pack(result.sum_normalization),
        "count": pack(result.count),
        "unit": str(result.unit),
    }
    finite_profile = np.isfinite(result.intensity)
    return {
        "dataset": {
            "image_count": len(image_files),
            "control_point_file_count": len(poni_files),
            "positions_m": positions,
            "wavelength_m": wavelength,
            "detector": detector.name,
            "calibrant": calibrant.name,
        },
        "initial_parameters": initial.tolist(),
        "initial_objective": initial_objective,
        "final_parameters": final_parameters.tolist(),
        "final_objective": final_objective,
        "objective_reduction_ratio": final_objective / initial_objective,
        "objective_gradient": gradient.tolist(),
        "objective_gradient_half_step": gradient_half.tolist(),
        "gradient_step_halving_max_abs": float(np.max(np.abs(gradient - gradient_half))),
        "objective_hvp_direction": direction.tolist(),
        "objective_hvp": hvp.tolist(),
        "geometry_parameters": geometry_parameters,
        "calibration_residuals_rad": calibration_residuals,
        "calibration_objectives_rad2": calibration_objectives,
        "calibrant_two_theta_rad": pack(calibrant.get_2th()),
        "multi_geometry_profile": profile,
        "profile_finite_bin_count": int(np.count_nonzero(finite_profile)),
        "profile_total_bin_count": int(result.intensity.size),
        "ad_relevance": {
            "continuous_inputs": ["translation-model parameters", "per-image detector geometry", "calibration control-point residuals", "image intensities and normalization"],
            "continuous_outputs": ["goniometer objective", "geometry parameters", "calibration residual vectors", "merged powder profile"],
            "required_api_ids": [
                "calibrant_bragg_jvp",
                "calibration_residuals_jvp",
                "calibration_objective_gradient",
                "calibration_objective_hvp",
                "goniometer_geometry_jvp",
                "goniometer_objective_hvp",
                "multigeometry_fixed_plan_vjp"
            ]
        },
        "original_call_counts": {
            "GoniometerRefinement.refine3": 1,
            "GoniometerRefinement.chi2": 43,
            "GeometryRefinement.residu1": 7,
            "Goniometer.get_mg": 1,
            "MultiGeometry.integrate1d": 1,
            "Calibrant.get_2th": 1
        }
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
        if sha256(INPUTS / name) != digest:
            raise RuntimeError(f"input identity mismatch: {name}")
    upstream = WORKSPACE / "pyfai-upstream-v2026.05"
    commit = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD^{tree}"], text=True).strip()
    if commit != "21e00b81a8240fc1236432794d7f82d5fa005345" or tree != "80de95ae77da660f46685035a84cf2856150e866":
        raise RuntimeError("original source identity mismatch")

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="pyfai-mx-ceria-") as directory:
        safe_extract(INPUTS / "MX_ceria.tar.bz2", Path(directory))
        output = calculate(Path(directory))
    scientific_wall = time.perf_counter() - started
    published = json.loads(PUBLISHED.read_text())
    notebook = published["notebook_first_model"]
    tolerances = published["tolerances"]
    published_differences = {
        "final_objective_abs": abs(output["final_objective"] - notebook["published_final_objective"]),
        "final_parameter_max_abs": float(np.max(np.abs(np.asarray(output["final_parameters"]) - np.asarray(notebook["published_final_parameters"])))),
    }
    if published_differences["final_objective_abs"] > tolerances["published_objective_abs"]:
        raise AssertionError(published_differences)
    if published_differences["final_parameter_max_abs"] > tolerances["published_parameter_max_abs"]:
        raise AssertionError(published_differences)
    if output["gradient_step_halving_max_abs"] > tolerances["gradient_step_halving_max_abs"]:
        raise AssertionError(output["gradient_step_halving_max_abs"])
    if output["objective_reduction_ratio"] > tolerances["objective_decrease_ratio_upper"]:
        raise AssertionError(output["objective_reduction_ratio"])
    if float(np.max(np.abs(output["objective_hvp"]))) <= tolerances["nonzero_hvp_minimum"]:
        raise AssertionError("goniometer HVP is numerically zero")
    if output["profile_finite_bin_count"] <= 0:
        raise AssertionError("merged paper profile has no finite bins")

    record = {
        "schema_version": "pyfai-mx-ceria-original-expected-v1",
        "original_implementation": {"package": "pyFAI", "version": "2026.5.0", "commit": commit, "tree": tree},
        "input_sha256": INPUT_SHA256,
        "scientific_output": output,
    }
    if args.record_expected:
        ORIGINAL_EXPECTED.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps({"status": "RECORDED", "final_objective": output["final_objective"], "api_count": len(output["ad_relevance"]["required_api_ids"])}, indent=2))
        return 0
    frozen = json.loads(ORIGINAL_EXPECTED.read_text())
    fresh_original_difference = maximum_difference(record, frozen)
    if fresh_original_difference > tolerances["fresh_original_numeric"]:
        raise AssertionError(fresh_original_difference)

    fresh = {
        "schema_version": "pyfai-mx-ceria-paper-fresh-v1",
        "status": "PASS",
        "evidence_class": "strict_paper_reproduction",
        "paper_id": published["paper"]["paper_id"],
        "paper_doi": published["paper"]["doi"],
        "input_sha256": INPUT_SHA256,
        "published_differences": published_differences,
        "scientific_output": output,
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_original_difference,
        "tolerances": tolerances,
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    metadata = {
        "schema_version": "pyfai-mx-ceria-run-metadata-v1",
        "status": "PASS",
        "started_at_utc": started_at.isoformat(),
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).resolve()}",
        "working_directory": os.getcwd(),
        "python": sys.version,
        "platform": platform.platform(),
        "versions": {name: importlib.metadata.version(name) for name in ["pyFAI", "numpy", "scipy", "fabio", "silx"]},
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
        "final_objective": output["final_objective"],
        "published_differences": published_differences,
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_original_difference,
        "scientific_wall_s": scientific_wall,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
