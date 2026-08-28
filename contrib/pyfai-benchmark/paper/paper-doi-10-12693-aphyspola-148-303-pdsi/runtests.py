#!/usr/bin/env python3
"""Original-only Pd thin-film raw-to-profile and refinement replay."""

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
import h5py
import numpy as np
import pyFAI
from pyFAI.engines.preproc import preproc
from pyFAI.utils.mathutil import rwp
from scipy.sparse import csr_matrix


CASE_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = CASE_DIR.parents[1]
WORKSPACE = PACKAGE_ROOT.parents[1]
INPUTS = CASE_DIR / "inputs"
EXTRACTED = INPUTS / "extracted"
PUBLISHED = CASE_DIR / "expected/published-data.json"
ORIGINAL_EXPECTED = CASE_DIR / "expected/original-pyfai-2026.5.0.json"
FRESH = CASE_DIR / "fresh-output.json"
METADATA = CASE_DIR / "run-metadata.json"
FILES = {
    "raw": "raw_data/Pilatus/f_12_s_2_p2_dkf409_pd_20nm_00002/f_12_s_2_p2_dkf409_pd_20nm_00002_00001.h5",
    "poni": "calibration/CeO2_PyFAI_calibration.poni",
    "global_mask": "calibration/mask_exp.edf",
    "run_mask": "integrated_1D_patterns/2D_masks_for_integration/f_12_s_2_p2_dkf409_pd_20nm_00002.edf",
    "config": "integrated_1D_patterns/Integration_JSON.json",
    "published_profile": "integrated_1D_patterns/as_grown_samples/1_f_12_s_2_p2_dkf409_pd_20nm_00002_scan_0.dat",
    "background_profile": "integrated_1D_patterns/as_grown_samples_bkg/3_f_12_s_2_p2_dkf409_pd_20nm_00002_scan_bkg_0.dat",
    "fit_xy": "data_analysis/Pd_as_grown/3_f_12_s_2_p2_dkf409_pd_20nm_00002_scan_bkg_0.xy",
    "fit_dia": "data_analysis/Pd_as_grown/3_f_12_s_2_p2_dkf409_pd_20nm_00002_scan_bkg_0.dia",
    "fit_lst": "data_analysis/Pd_as_grown/3_f_12_s_2_p2_dkf409_pd_20nm_00002_scan_bkg_0.lst",
}
INPUT_SHA256 = {
    "raw": "01048a070a473553d9a1c6ecbcf1c3c83747be86c56610fc20e5e6f8652d0b21",
    "poni": "3a8646e13b4ac6f5401f5788a6aadfe28932167afc1110ea50c5f4c7cbf498cf",
    "global_mask": "2131ae80d0e7691e30dded73456ba4988799143d9391f4c7902f2d1a47965961",
    "run_mask": "3bc00f1a0e5201259b823f0e340c44f402ac912b65ca84b4076c365e3b3cff52",
    "config": "fd1500ede0eadc2d4670e02b7d61db7a8cbbf53fcf106e2ffe2b011cb3ca6fce",
    "published_profile": "76ee2a2eb3c9a08800e15e2bbb3c3d109a4188f1c96380007b48e5f33459c8f4",
    "background_profile": "6ef6214652c001f304a3d0ce2c36c19c629607728b9e9582471244ba65a9f598",
    "fit_xy": "3f28588686604ff679682ecc4756dbe37dbd7771aa4e5d2453f8768a99de8e76",
    "fit_dia": "06fc10b736ce6a30296a4492f02e16bb2280c99127981cb497c3182a19e3ca9b",
    "fit_lst": "ba1381c64953439cc0463236289635e5c45761e3753ded89d0c35ac580ddcd8b",
}
CANDIDATE_IMPORTS = 0
CANDIDATE_CALLS = 0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def array_record(value: Any, sample_count: int = 24) -> dict[str, Any]:
    array = np.asarray(value)
    numeric = np.asarray(array, dtype=np.float64)
    flat = numeric.reshape(-1)
    return {
        "shape": list(array.shape),
        "dtype": str(array.dtype),
        "sum_float64": float(flat.sum()),
        "min": float(flat.min()),
        "max": float(flat.max()),
        "l2": float(np.linalg.norm(flat)),
        "sha256_float64_c": hashlib.sha256(np.ascontiguousarray(numeric).tobytes()).hexdigest(),
        "head": flat[:sample_count].tolist(),
        "tail": flat[-sample_count:].tolist(),
    }


def relative(left: float, right: float) -> float:
    return abs(left - right) / max(abs(left), abs(right), 1e-300)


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


def rwp_gradient(position: np.ndarray, observed: np.ndarray, model: np.ndarray, scale: float) -> tuple[float, tuple[np.ndarray, np.ndarray, float]]:
    """Analytic derivative of pyFAI.rwp on one identical fixed grid."""
    del position
    scaled = scale * observed
    denominator = model + scaled
    q = 2.0 * (model - scaled) / denominator
    value = float(np.linalg.norm(q))
    dq_observed = -4.0 * scale * model / denominator**2
    dq_model = 4.0 * scaled / denominator**2
    dq_scale = -4.0 * observed * model / denominator**2
    grad_observed = q * dq_observed / value
    grad_model = q * dq_model / value
    grad_scale = float(np.dot(q, dq_scale) / value)
    return value, (grad_observed, grad_model, grad_scale)


def profile_hvp(position, observed, model, scale, direction, step):
    vo, vm, vs = direction
    _, plus = rwp_gradient(position, observed + step * vo, model + step * vm, scale + step * vs)
    _, minus = rwp_gradient(position, observed - step * vo, model - step * vm, scale - step * vs)
    return (
        (plus[0] - minus[0]) / (2.0 * step),
        (plus[1] - minus[1]) / (2.0 * step),
        (plus[2] - minus[2]) / (2.0 * step),
    )


def calculate() -> dict[str, Any]:
    with h5py.File(EXTRACTED / FILES["raw"], "r") as stream:
        raw = np.asarray(stream["entry/data/data"][0])
    global_mask = np.asarray(fabio.open(EXTRACTED / FILES["global_mask"]).data, dtype=bool)
    run_mask = np.asarray(fabio.open(EXTRACTED / FILES["run_mask"]).data, dtype=bool)
    published_profile = np.loadtxt(EXTRACTED / FILES["published_profile"])
    fit_profile = np.loadtxt(EXTRACTED / FILES["fit_dia"], skiprows=1)
    config = json.loads((EXTRACTED / FILES["config"]).read_text())
    ai = pyFAI.load(EXTRACTED / FILES["poni"])

    # The published file has 5001 centers although its saved calib2 JSON says
    # 5000. Recover only the fixed edge range from those public centers.
    published_step = float(np.median(np.diff(published_profile[:, 0])))
    radial_range = (
        float(published_profile[0, 0] - published_step / 2.0),
        float(published_profile[-1, 0] + published_step / 2.0),
    )
    common = dict(
        npt=published_profile.shape[0], unit="2th_deg", mask=run_mask,
        polarization_factor=float(config["polarization_factor"]),
        correctSolidAngle=bool(config["correct_solid_angle"]),
        radial_range=radial_range,
    )
    histogram = ai.integrate1d(raw, method=("full", "histogram", "cython"), **common)
    sparse = ai.integrate1d(raw, method=("full", "csr", "cython"), **common)

    interpolated = np.interp(published_profile[:, 0], histogram.radial, histogram.intensity)
    profile_delta = interpolated - published_profile[:, 1]
    published_pyfai_rwp = float(rwp(
        (published_profile[:, 0], published_profile[:, 1]),
        (published_profile[:, 0], interpolated),
    ))
    published_correlation = float(np.corrcoef(interpolated, published_profile[:, 1])[0, 1])
    published_normalized_rmse = float(np.linalg.norm(profile_delta) / np.linalg.norm(published_profile[:, 1]))

    solid_angle = np.asarray(ai.solidAngleArray(raw.shape, True), dtype=np.float64)
    polarization = np.asarray(ai.polarization(raw.shape, float(config["polarization_factor"])), dtype=np.float64)
    corrected_pixels = preproc(
        raw, solidangle=solid_angle, polarization=polarization, mask=run_mask,
        normalization_factor=1.0, dtype=np.float64,
    )
    pixel_index = np.arange(raw.size, dtype=np.float64).reshape(raw.shape)
    # A uniform detector-offset direction gives a well-conditioned public-call
    # finite difference despite pyFAI's float32 integration accumulator.
    raw_direction = np.ones_like(pixel_index)
    solid_direction = 0.001 * np.cos((pixel_index + 0.5) * 0.0003)
    polarization_direction = 0.001 * np.sin((pixel_index + 0.5) * 0.0005)
    normalization_direction = 0.02
    pixel_norm = solid_angle * polarization
    pixel_norm_direction = (
        solid_direction * polarization
        + solid_angle * polarization_direction
        + pixel_norm * normalization_direction
    )
    preproc_jvp = raw_direction / pixel_norm - raw.astype(np.float64) * pixel_norm_direction / pixel_norm**2
    preproc_jvp[run_mask] = 0.0
    preproc_cotangent = np.cos((pixel_index + 0.5) * 0.00011)
    preproc_cotangent[run_mask] = 0.0
    preproc_vjp_raw = preproc_cotangent / pixel_norm
    preproc_vjp_solid = -preproc_cotangent * raw * polarization / pixel_norm**2
    preproc_vjp_polarization = -preproc_cotangent * raw * solid_angle / pixel_norm**2
    preproc_vjp_normalization = float(np.sum(-preproc_cotangent * raw / pixel_norm))
    for field in (preproc_vjp_raw, preproc_vjp_solid, preproc_vjp_polarization):
        field[run_mask] = 0.0
    preproc_lhs = float(np.vdot(preproc_cotangent, preproc_jvp))
    preproc_rhs = float(
        np.vdot(preproc_vjp_raw, raw_direction)
        + np.vdot(preproc_vjp_solid, solid_direction)
        + np.vdot(preproc_vjp_polarization, polarization_direction)
        + preproc_vjp_normalization * normalization_direction
    )
    preproc_fd_step = 1e-5
    preproc_plus = preproc(
        raw.astype(np.float64) + preproc_fd_step * raw_direction,
        solidangle=solid_angle + preproc_fd_step * solid_direction,
        polarization=polarization + preproc_fd_step * polarization_direction,
        mask=run_mask, normalization_factor=1.0 + preproc_fd_step * normalization_direction,
        dtype=np.float64,
    )
    preproc_minus = preproc(
        raw.astype(np.float64) - preproc_fd_step * raw_direction,
        solidangle=solid_angle - preproc_fd_step * solid_direction,
        polarization=polarization - preproc_fd_step * polarization_direction,
        mask=run_mask, normalization_factor=1.0 - preproc_fd_step * normalization_direction,
        dtype=np.float64,
    )
    preproc_fd = float(np.vdot(preproc_cotangent, preproc_plus - preproc_minus) / (2.0 * preproc_fd_step))

    sparse_engine = next(
        wrapper.engine for method, wrapper in ai.engines.items()
        if method.dimension == 1 and method.algo_lower == "csr" and method.split_lower == "full"
    )
    weights, indices, indptr = sparse_engine.lut
    plan = csr_matrix((weights, indices, indptr), shape=(sparse.intensity.size, raw.size))
    sum_signal = sparse.sum_signal.astype(np.float64)
    sum_normalization = sparse.sum_normalization.astype(np.float64)
    integration_sum_signal_direction = plan @ raw_direction.reshape(-1)
    integration_sum_normalization_direction = plan @ pixel_norm_direction.reshape(-1)
    integration_jvp = (
        integration_sum_signal_direction / sum_normalization
        - sum_signal * integration_sum_normalization_direction / sum_normalization**2
    )
    bin_index = np.arange(sparse.intensity.size, dtype=np.float64)
    integration_cotangent = np.sin((bin_index + 0.5) * 0.017) + 0.2 * np.cos((bin_index + 0.5) * 0.011)
    signal_bar = integration_cotangent / sum_normalization
    normalization_bar = -integration_cotangent * sum_signal / sum_normalization**2
    integration_vjp_raw = plan.T @ signal_bar
    integration_pixel_norm_bar = plan.T @ normalization_bar
    integration_vjp_solid = integration_pixel_norm_bar * polarization.reshape(-1)
    integration_vjp_polarization = integration_pixel_norm_bar * solid_angle.reshape(-1)
    integration_vjp_normalization = float(np.dot(integration_pixel_norm_bar, pixel_norm.reshape(-1)))
    integration_lhs = float(np.dot(integration_cotangent, integration_jvp))
    integration_rhs = float(
        np.dot(integration_vjp_raw, raw_direction.reshape(-1))
        + np.dot(integration_vjp_solid, solid_direction.reshape(-1))
        + np.dot(integration_vjp_polarization, polarization_direction.reshape(-1))
        + integration_vjp_normalization * normalization_direction
    )
    raw_fd_step = 10.0
    plus_profile = ai.integrate1d(raw.astype(np.float64) + raw_fd_step * raw_direction, method=("full", "csr", "cython"), **common)
    minus_profile = ai.integrate1d(raw.astype(np.float64) - raw_fd_step * raw_direction, method=("full", "csr", "cython"), **common)
    integration_raw_fd = float(np.dot(integration_cotangent, plus_profile.intensity - minus_profile.intensity) / (2.0 * raw_fd_step))
    integration_raw_exact = float(np.dot(integration_vjp_raw, raw_direction.reshape(-1)))

    position = fit_profile[:, 0]
    observed = fit_profile[:, 1]
    model = fit_profile[:, 2]
    metric_original = float(rwp((position, observed), (position, model), scale=1.0))
    metric_formula, metric_gradient = rwp_gradient(position, observed, model, 1.0)
    profile_index = np.arange(position.size, dtype=np.float64)
    profile_direction = (
        0.01 * np.sin((profile_index + 0.5) * 0.013),
        0.01 * np.cos((profile_index + 0.5) * 0.019),
        0.002,
    )
    profile_directional_exact = float(
        np.dot(metric_gradient[0], profile_direction[0])
        + np.dot(metric_gradient[1], profile_direction[1])
        + metric_gradient[2] * profile_direction[2]
    )
    profile_fd_step = 1e-5
    profile_plus = float(rwp(
        (position, observed + profile_fd_step * profile_direction[0]),
        (position, model + profile_fd_step * profile_direction[1]),
        scale=1.0 + profile_fd_step * profile_direction[2],
    ))
    profile_minus = float(rwp(
        (position, observed - profile_fd_step * profile_direction[0]),
        (position, model - profile_fd_step * profile_direction[1]),
        scale=1.0 - profile_fd_step * profile_direction[2],
    ))
    profile_directional_fd = (profile_plus - profile_minus) / (2.0 * profile_fd_step)
    hvp = profile_hvp(position, observed, model, 1.0, profile_direction, 2e-5)
    hvp_half = profile_hvp(position, observed, model, 1.0, profile_direction, 1e-5)
    hvp_difference = math.sqrt(
        np.linalg.norm(hvp[0] - hvp_half[0])**2
        + np.linalg.norm(hvp[1] - hvp_half[1])**2
        + (hvp[2] - hvp_half[2])**2
    )
    hvp_norm = math.sqrt(np.linalg.norm(hvp_half[0])**2 + np.linalg.norm(hvp_half[1])**2 + hvp_half[2]**2)

    return {
        "dataset": {
            "raw_shape": list(raw.shape), "raw_dtype": str(raw.dtype),
            "raw_sum": float(raw.sum(dtype=np.float64)),
            "global_masked_pixels": int(global_mask.sum()),
            "run_masked_pixels": int(run_mask.sum()),
            "run_only_masked_pixels": int(np.count_nonzero(run_mask & ~global_mask)),
            "global_only_masked_pixels": int(np.count_nonzero(global_mask & ~run_mask)),
            "detector": ai.detector.name, "detector_orientation": int(ai.detector.orientation),
            "distance_m": float(ai.dist), "wavelength_m": float(ai.wavelength),
            "published_json": config,
            "replay_radial_range_source": "inferred half-bin edges from published 5001-point .dat",
            "replay_radial_range_deg": list(radial_range),
        },
        "strict_paper_profile": {
            "radial": array_record(histogram.radial),
            "intensity": array_record(histogram.intensity),
            "sum_signal": array_record(histogram.sum_signal),
            "sum_normalization": array_record(histogram.sum_normalization),
            "count": array_record(histogram.count),
            "published_pyfai_rwp": published_pyfai_rwp,
            "published_correlation": published_correlation,
            "published_normalized_rmse": published_normalized_rmse,
            "published_profile_delta": array_record(profile_delta),
        },
        "preprocess_derivative_route": {
            "corrected_pixels": array_record(corrected_pixels),
            "jvp": array_record(preproc_jvp),
            "vjp_raw": array_record(preproc_vjp_raw),
            "vjp_solid_angle": array_record(preproc_vjp_solid),
            "vjp_polarization": array_record(preproc_vjp_polarization),
            "vjp_normalization": preproc_vjp_normalization,
            "adjoint_lhs": preproc_lhs, "adjoint_rhs": preproc_rhs,
            "adjoint_relative": relative(preproc_lhs, preproc_rhs),
            "directional_fd": preproc_fd, "directional_exact": preproc_lhs,
            "directional_fd_relative": relative(preproc_fd, preproc_lhs),
        },
        "integration_derivative_route": {
            "histogram_csr_intensity_max_abs": float(np.max(np.abs(histogram.intensity - sparse.intensity))),
            "csr_plan_shape": [int(plan.shape[0]), int(plan.shape[1])],
            "csr_plan_nonzero_count": int(plan.nnz),
            "csr_plan_weights_sha256": hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest(),
            "csr_plan_indices_sha256": hashlib.sha256(np.ascontiguousarray(indices).tobytes()).hexdigest(),
            "csr_plan_indptr_sha256": hashlib.sha256(np.ascontiguousarray(indptr).tobytes()).hexdigest(),
            "jvp_intensity": array_record(integration_jvp),
            "vjp_raw": array_record(integration_vjp_raw),
            "vjp_solid_angle": array_record(integration_vjp_solid),
            "vjp_polarization": array_record(integration_vjp_polarization),
            "vjp_normalization": integration_vjp_normalization,
            "adjoint_lhs": integration_lhs, "adjoint_rhs": integration_rhs,
            "adjoint_relative": relative(integration_lhs, integration_rhs),
            "raw_directional_fd": integration_raw_fd,
            "raw_directional_exact": integration_raw_exact,
            "raw_directional_fd_relative": relative(integration_raw_fd, integration_raw_exact),
        },
        "published_rietveld_profile_metric": {
            "bgmn_reported_rwp_percent": 6.78,
            "pyfai_rwp": metric_original,
            "formula_value": metric_formula,
            "gradient_observed": array_record(metric_gradient[0]),
            "gradient_model": array_record(metric_gradient[1]),
            "gradient_scale": metric_gradient[2],
            "directional_exact": profile_directional_exact,
            "directional_fd": profile_directional_fd,
            "directional_fd_relative": relative(profile_directional_exact, profile_directional_fd),
            "hvp_observed": array_record(hvp_half[0]),
            "hvp_model": array_record(hvp_half[1]),
            "hvp_scale": hvp_half[2],
            "hvp_step_halving_relative": hvp_difference / max(hvp_norm, 1e-300),
        },
        "ad_relevance": {
            "continuous_inputs": ["raw detector pixels", "solid-angle field", "polarization field", "normalization", "observed/model profile intensities"],
            "continuous_outputs": ["corrected pixels", "integrated Pd profile", "profile-fit scalar"],
            "required_api_ids": [
                "preprocess_pixels_jvp", "preprocess_pixels_vjp",
                "integrate1d_fixed_plan_jvp", "integrate1d_fixed_plan_vjp",
                "profile_metrics_gradient", "profile_metrics_hvp"
            ],
        },
        "original_call_counts": {
            "preproc": 3, "AzimuthalIntegrator.integrate1d": 6, "mathutil.rwp": 4,
        },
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
    for key, digest in INPUT_SHA256.items():
        if sha256_file(EXTRACTED / FILES[key]) != digest:
            raise RuntimeError(f"input identity mismatch: {key}")
    upstream = WORKSPACE / "pyfai-upstream-v2026.05"
    commit = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD^{tree}"], text=True).strip()
    if commit != "21e00b81a8240fc1236432794d7f82d5fa005345" or tree != "80de95ae77da660f46685035a84cf2856150e866":
        raise RuntimeError("original source identity mismatch")

    started = time.perf_counter()
    output = calculate()
    scientific_wall = time.perf_counter() - started
    published = json.loads(PUBLISHED.read_text())
    tolerances = published["tolerances"]
    profile = output["strict_paper_profile"]
    preprocess_route = output["preprocess_derivative_route"]
    integration_route = output["integration_derivative_route"]
    metric = output["published_rietveld_profile_metric"]
    checks = {
        "paper_profile_rwp": profile["published_pyfai_rwp"] <= tolerances["published_profile_pyfai_rwp_upper"],
        "paper_profile_correlation": profile["published_correlation"] >= tolerances["published_profile_correlation_lower"],
        "paper_profile_nrmse": profile["published_normalized_rmse"] <= tolerances["published_profile_normalized_rmse_upper"],
        "histogram_csr": integration_route["histogram_csr_intensity_max_abs"] <= tolerances["histogram_csr_intensity_max_abs"],
        "preprocess_adjoint": preprocess_route["adjoint_relative"] <= tolerances["preprocess_adjoint_relative"],
        "preprocess_fd": preprocess_route["directional_fd_relative"] <= tolerances["preprocess_fd_relative"],
        "integration_adjoint": integration_route["adjoint_relative"] <= tolerances["integration_adjoint_relative"],
        "integration_raw_fd": integration_route["raw_directional_fd_relative"] <= tolerances["integration_raw_fd_relative"],
        "profile_formula": abs(metric["pyfai_rwp"] - metric["formula_value"]) <= 1e-12,
        "profile_gradient_fd": metric["directional_fd_relative"] <= tolerances["profile_gradient_fd_relative"],
        "profile_hvp": metric["hvp_step_halving_relative"] <= tolerances["profile_hvp_step_halving_relative"],
        "mask_superset": output["dataset"]["global_only_masked_pixels"] == 0,
    }
    if not all(checks.values()):
        raise AssertionError({key: value for key, value in checks.items() if not value})

    record = {
        "schema_version": "pyfai-pdsi-original-expected-v1",
        "original_implementation": {"package": "pyFAI", "version": "2026.5.0", "commit": commit, "tree": tree},
        "input_sha256": INPUT_SHA256,
        "scientific_output": output,
    }
    if args.record_expected:
        ORIGINAL_EXPECTED.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps({"status": "RECORDED", "profile_rwp": profile["published_pyfai_rwp"], "api_count": 6}, indent=2))
        return 0
    frozen = json.loads(ORIGINAL_EXPECTED.read_text())
    fresh_difference = maximum_difference(record, frozen)
    if fresh_difference > tolerances["fresh_numeric_abs"]:
        raise AssertionError(fresh_difference)

    fresh = {
        "schema_version": "pyfai-pdsi-paper-fresh-v1",
        "status": "PASS", "evidence_class": "strict_paper_reproduction_with_disclosed_fixed_plan_derivative_projection",
        "paper_doi": published["paper"]["doi"], "dataset_doi": published["dataset"]["doi"],
        "input_sha256": INPUT_SHA256, "checks": checks, "scientific_output": output,
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference, "tolerances": tolerances,
        "candidate_imports": 0, "candidate_calls": 0,
    }
    metadata = {
        "schema_version": "pyfai-pdsi-run-metadata-v1", "status": "PASS",
        "started_at_utc": started_at.isoformat(), "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).resolve()}", "working_directory": os.getcwd(),
        "python": sys.version, "platform": platform.platform(),
        "versions": {name: importlib.metadata.version(name) for name in ["pyFAI", "numpy", "scipy", "fabio", "h5py"]},
        "scientific_calculation_wall_s": scientific_wall,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "input_bytes": sum((EXTRACTED / FILES[key]).stat().st_size for key in FILES),
        "candidate_imports": 0, "candidate_calls": 0,
    }
    FRESH.write_text(json.dumps(fresh, indent=2, sort_keys=True, allow_nan=False) + "\n")
    METADATA.write_text(json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({
        "status": "PASS", "paper": published["paper"]["doi"],
        "published_profile_pyfai_rwp": profile["published_pyfai_rwp"],
        "published_profile_correlation": profile["published_correlation"],
        "pyfai_rietveld_metric": metric["pyfai_rwp"],
        "paper_reproduction_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference,
        "scientific_wall_s": scientific_wall,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
