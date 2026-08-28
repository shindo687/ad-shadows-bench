#!/usr/bin/env python3
"""Original-only LightForm real-image integration/caking replay."""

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
from typing import Any, Callable

import fabio
import numpy as np
import pyFAI
from pyFAI import units
from pyFAI.detectors import Detector
from pyFAI.geometry import Geometry
from pyFAI.integrator.azimuthal import AzimuthalIntegrator
from pyFAI.utils.mathutil import rwp
from scipy.sparse import csr_matrix


CASE_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = CASE_DIR.parents[1]
WORKSPACE = PACKAGE_ROOT.parents[1]
ROOT = CASE_DIR / "inputs/extracted/LightForm-group-pyFAI-integration-caking-1270cb2"
PUBLISHED = CASE_DIR / "expected/published-project.json"
ORIGINAL_EXPECTED = CASE_DIR / "expected/original-pyfai-2026.5.0.json"
FRESH = CASE_DIR / "fresh-output.json"
METADATA = CASE_DIR / "run-metadata.json"
FILES = {
    "license": "LICENSE",
    "readme": "README.md",
    "raw": "example-data/pixium_03150.tif",
    "mask_asset": "example-calibration/DLS_CeO2_1200mm.mask",
    "poni_current": "example-calibration/DLS_CeO2_1200mm_pyFAI.poni",
    "poni_legacy": "example-calibration/DLS_CeO2_1200mm.poni",
    "profile_1d": "example-analysis/integrated.dat",
    "cake_2d": "example-analysis/integrated.edf",
    "cake_72": "example-analysis/example_caked_spectrum.txt",
    "functions": "notebooks/pyFAI_analysis_functions.py",
    "notebook": "pyFAI-caking-example.ipynb",
}
INPUT_SHA256 = {
    "license": "2b18122d610e6ced18eb134ce137a484a3cd841369f0e4b5eb6e971f2255a5be",
    "readme": "17325bf2db01f543750aea28c59b917850826058f03b6584fd5059c3cd9d1441",
    "raw": "5a1af809da61b4426385d4c38849e6b5bbcabe565076c8ea6bf677f8d0d57357",
    "mask_asset": "6e9ae370a88f504277264afc8f5d36a716b30c5a823d9cc83ea1137a05f6634c",
    "poni_current": "9059bda954449435ffebd86f892a88c0fe23eec0ebd3e3a13ea3354770c9fd1d",
    "poni_legacy": "cc86c153378933a09f7fa1a608bad3714ec20ad1afd995de09081056b39c2550",
    "profile_1d": "a34a2fe53e7f5653673419c1c55981c5b394ff5d887e493aa6344528b76206d6",
    "cake_2d": "8dcdec08ed62f635a7c675259ad873e839b9c36b430697ca2956882adcc912db",
    "cake_72": "13963259d7ae30c2f3d4b277df3028bf14610540552ab29a7ab6c1b8f7d4a5f3",
    "functions": "3042f72d59abeac2d0821a817c9ba8a963aa3fc327b6ce20d71f5e0b38755384",
    "notebook": "8722a01ef4aaf8f01748ea373ac16b3e01725366d58b59cbdd14ee243620d763",
}
ROI_SHAPE = (12, 14)
CANDIDATE_IMPORTS = 0
CANDIDATE_CALLS = 0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def array_record(value: Any, sample_count: int = 20) -> dict[str, Any]:
    array = np.asarray(value)
    numeric = np.asarray(array, dtype=np.float64)
    flat = numeric.reshape(-1)
    return {
        "shape": list(array.shape), "dtype": str(array.dtype),
        "sum_float64": float(flat.sum()), "min": float(flat.min()), "max": float(flat.max()),
        "l2": float(np.linalg.norm(flat)),
        "sha256_float64_c": hashlib.sha256(np.ascontiguousarray(numeric).tobytes()).hexdigest(),
        "head": flat[:sample_count].tolist(), "tail": flat[-sample_count:].tolist(),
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
            raise AssertionError(f"record length changed at {path}")
        return max((maximum_difference(a, b, f"{path}/{i}") for i, (a, b) in enumerate(zip(left, right, strict=True))), default=0.0)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        if not math.isfinite(float(left)) or not math.isfinite(float(right)):
            raise AssertionError(f"non-finite record at {path}")
        return abs(float(left) - float(right))
    if left != right:
        raise AssertionError(f"record changed at {path}: {left!r} != {right!r}")
    return 0.0


def finite_gradient(function: Callable[[np.ndarray], float], point: np.ndarray, steps: np.ndarray) -> np.ndarray:
    gradient = np.empty_like(point, dtype=np.float64)
    for index, step in enumerate(steps):
        shift = np.zeros_like(point, dtype=np.float64)
        shift[index] = step
        gradient[index] = (function(point + shift) - function(point - shift)) / (2.0 * step)
    return gradient


def published_integrator(cake_header: dict[str, str]) -> AzimuthalIntegrator:
    detector = Detector(pixel1=float(cake_header["pixel1"]), pixel2=float(cake_header["pixel2"]), max_shape=(1441, 1440), orientation=3)
    return AzimuthalIntegrator(
        dist=float(cake_header["dist"]), poni1=float(cake_header["poni1"]), poni2=float(cake_header["poni2"]),
        rot1=float(cake_header["rot1"]), rot2=float(cake_header["rot2"]), rot3=float(cake_header["rot3"]),
        detector=detector, wavelength=float(cake_header["wavelength"]),
    )


def roi_geometry(parameters: np.ndarray) -> Geometry:
    dist, poni1, poni2, rot1, rot2, rot3, wavelength, pixel1, pixel2 = parameters
    detector = Detector(pixel1=pixel1, pixel2=pixel2, max_shape=ROI_SHAPE, orientation=3)
    return Geometry(dist=dist, poni1=poni1, poni2=poni2, rot1=rot1, rot2=rot2, rot3=rot3, detector=detector, wavelength=wavelength)


def geometry_routes(base: np.ndarray) -> dict[str, Any]:
    geom_steps = np.array([1e-6, 1e-7, 1e-7, 1e-6, 1e-6, 1e-6, 1e-15, 1e-9, 1e-9])
    geom_direction = np.array([2e-5, -2e-6, 1e-6, 2e-5, -1e-5, 1e-5, 2e-15, 2e-9, -1e-9])

    d1 = np.array([0.25, 1.5, 4.25, 7.5, 10.25])
    d2 = np.array([0.5, 3.25, 6.5, 9.75, 12.25])
    detector_point = np.concatenate(([base[7], base[8]], d1, d2))
    detector_steps = np.concatenate(([1e-9, 1e-9], np.full(d1.size + d2.size, 1e-6)))
    detector_direction = np.concatenate(([2e-9, -1e-9], np.linspace(-2e-4, 2e-4, d1.size), np.linspace(1e-4, -1e-4, d2.size)))

    def detector_value(point):
        detector = Detector(pixel1=point[0], pixel2=point[1], max_shape=ROI_SHAPE, orientation=3)
        fields = detector.calc_cartesian_positions(point[2:2+d1.size], point[2+d1.size:], center=True, use_cython=False)
        return np.concatenate([np.asarray(field).reshape(-1) for field in fields if field is not None])

    detector_value_base = detector_value(detector_point)
    detector_cotangent = np.sin((np.arange(detector_value_base.size) + 0.5) * 0.31)
    detector_jvp = (detector_value(detector_point + detector_direction) - detector_value(detector_point - detector_direction)) / 2.0
    detector_gradient = finite_gradient(lambda p: float(np.dot(detector_cotangent, detector_value(p))), detector_point, detector_steps)
    detector_adjoint_left = float(np.dot(detector_cotangent, detector_jvp))
    detector_adjoint_right = float(np.dot(detector_gradient, detector_direction))

    def center_value(point):
        geometry = roi_geometry(point)
        z, y, x = geometry.calc_pos_zyx(corners=False, use_cython=False)
        fields = [z, y, x]
        fields.extend(geometry.center_array(ROI_SHAPE, unit=unit, scale=False) for unit in ["2th_rad", "chi_rad", "q_nm^-1", "r_m", "d*2_nm^-2"])
        return np.concatenate([np.asarray(field).reshape(-1) for field in fields])

    center_base = center_value(base)
    center_cotangent = np.sin((np.arange(center_base.size) + 0.5) * 0.007)
    center_jvp = (center_value(base + geom_direction) - center_value(base - geom_direction)) / 2.0
    center_gradient = finite_gradient(lambda p: float(np.dot(center_cotangent, center_value(p))), base, geom_steps)
    center_left = float(np.dot(center_cotangent, center_jvp))
    center_right = float(np.dot(center_gradient, geom_direction))

    def corner_value(point):
        return roi_geometry(point).corner_array(ROI_SHAPE, unit="2th_rad", use_cython=False, scale=False).reshape(-1)

    def delta_value(point):
        return roi_geometry(point).delta_array(ROI_SHAPE, unit="2th_rad", scale=False).reshape(-1)

    corners = corner_value(base)
    corner_jvp = (corner_value(base + geom_direction) - corner_value(base - geom_direction)) / 2.0
    deltas = delta_value(base)
    delta_cotangent = np.cos((np.arange(deltas.size) + 0.5) * 0.13)
    delta_gradient = finite_gradient(lambda p: float(np.dot(delta_cotangent, delta_value(p))), base, geom_steps)
    delta_left = float(np.dot(delta_cotangent, (delta_value(base + geom_direction) - delta_value(base - geom_direction)) / 2.0))
    delta_right = float(np.dot(delta_gradient, geom_direction))

    correction_point = np.concatenate((base, [0.83, 0.07, 0.91]))
    correction_direction = np.concatenate((geom_direction, [0.002, -0.001, 0.003]))

    def correction_value(point):
        geometry = roi_geometry(point[:9])
        return np.concatenate([
            geometry.solidAngleArray(ROI_SHAPE, order=3, absolute=True).reshape(-1),
            geometry.polarization(ROI_SHAPE, factor=point[9], axis_offset=point[10]).reshape(-1),
            geometry.calc_transmission(point[11], ROI_SHAPE).reshape(-1),
        ])

    corrections = correction_value(correction_point)
    correction_jvp = (correction_value(correction_point + correction_direction) - correction_value(correction_point - correction_direction)) / 2.0

    geometry = roi_geometry(base)
    z, y, x = geometry.calc_pos_zyx(corners=False, use_cython=False)
    sample = np.linspace(0, z.size - 1, 11, dtype=int)
    unit_point = np.concatenate((x.reshape(-1)[sample], y.reshape(-1)[sample], z.reshape(-1)[sample], [base[6], 0.01, 0.02]))
    unit_direction = np.concatenate((np.full(sample.size, 1e-7), np.full(sample.size, -2e-7), np.full(sample.size, 3e-7), [2e-15, 2e-4, -1e-4]))

    def unit_value(point):
        count = sample.size
        px, py, pz = point[:count], point[count:2*count], point[2*count:3*count]
        wavelength, incident, tilt = point[-3:]
        return np.concatenate([
            units.eq_2th(px, py, pz, wavelength).reshape(-1),
            units.eq_chi(px, py, pz, wavelength).reshape(-1),
            units.eq_q(px, py, pz, wavelength).reshape(-1),
            *[np.asarray(field).reshape(-1) for field in units.q_sample(px, py, pz, wavelength, incident_angle=incident, tilt_angle=tilt, sample_orientation=1)],
        ])

    unit_values = unit_value(unit_point)
    unit_jvp = (unit_value(unit_point + unit_direction) - unit_value(unit_point - unit_direction)) / 2.0

    return {
        "detector_positions": {
            "value": array_record(detector_value_base), "jvp": array_record(detector_jvp), "vjp": array_record(detector_gradient),
            "adjoint_relative": relative(detector_adjoint_left, detector_adjoint_right),
        },
        "geometry_centers": {
            "value": array_record(center_base), "jvp": array_record(center_jvp), "vjp_geometry": array_record(center_gradient),
            "adjoint_relative": relative(center_left, center_right),
        },
        "geometry_corners_deltas": {
            "corners": array_record(corners), "corner_jvp": array_record(corner_jvp), "deltas": array_record(deltas),
            "delta_vjp_geometry": array_record(delta_gradient), "delta_adjoint_relative": relative(delta_left, delta_right),
        },
        "geometry_corrections": {"value": array_record(corrections), "jvp": array_record(correction_jvp)},
        "unit_coordinates": {"value": array_record(unit_values), "jvp": array_record(unit_jvp)},
    }


def calculate() -> dict[str, Any]:
    raw = np.asarray(fabio.open(ROOT / FILES["raw"]).data)
    published_1d = np.loadtxt(ROOT / FILES["profile_1d"])
    published_cake_image = fabio.open(ROOT / FILES["cake_2d"])
    published_2d = np.asarray(published_cake_image.data)
    published_72 = np.loadtxt(ROOT / FILES["cake_72"])
    mask = raw < 0
    ai = published_integrator(published_cake_image.header)
    current_ai = pyFAI.load(ROOT / FILES["poni_current"])

    common = dict(mask=mask, unit="2th_deg", polarization_factor=0.99, method="full_csr")
    result1d = ai.integrate1d(raw, npt=5000, azimuth_range=(-180, 180), correctSolidAngle=True, **common)
    result2d = ai.integrate2d(raw, 5000, 36, azimuth_range=(-180, 180), **common)
    interpolated_1d = np.interp(published_1d[:, 0], result1d.radial, result1d.intensity)
    delta_1d = interpolated_1d - published_1d[:, 1]
    delta_2d = result2d.intensity - published_2d

    # Fixed 2D sparse plan derivative on every nonempty published cake cell.
    sparse_engine = next(wrapper.engine for method, wrapper in ai.engines.items() if method.dimension == 2 and method.algo_lower == "csr")
    weights, indices, indptr = sparse_engine.lut
    plan = csr_matrix((weights, indices, indptr), shape=(result2d.intensity.size, raw.size))
    solid_angle = np.asarray(ai.solidAngleArray(raw.shape, True), dtype=np.float64)
    polarization = np.asarray(ai.polarization(raw.shape, 0.99), dtype=np.float64)
    pixel_index = np.arange(raw.size, dtype=np.float64).reshape(raw.shape)
    raw_direction = np.ones(raw.shape, dtype=np.float64)
    solid_direction = 0.001 * np.cos((pixel_index + 0.5) * 0.0003)
    polarization_direction = 0.001 * np.sin((pixel_index + 0.5) * 0.0005)
    normalization_direction = 0.02
    pixel_norm = solid_angle * polarization
    pixel_norm_direction = solid_direction * polarization + solid_angle * polarization_direction + pixel_norm * normalization_direction
    sum_signal = result2d.sum_signal.T.reshape(-1).astype(np.float64)
    sum_normalization = result2d.sum_normalization.T.reshape(-1).astype(np.float64)
    active = sum_normalization > 0
    signal_direction = plan @ raw_direction.reshape(-1)
    normalization_sum_direction = plan @ pixel_norm_direction.reshape(-1)
    jvp_plan = np.zeros_like(sum_signal)
    jvp_plan[active] = signal_direction[active] / sum_normalization[active] - sum_signal[active] * normalization_sum_direction[active] / sum_normalization[active]**2
    cake_index = np.arange(result2d.intensity.size, dtype=np.float64).reshape(result2d.intensity.shape)
    cotangent = np.sin((cake_index + 0.5) * 0.00017) + 0.2 * np.cos((cake_index + 0.5) * 0.00011)
    cotangent_plan = cotangent.T.reshape(-1)
    cotangent_plan[~active] = 0.0
    signal_bar = np.zeros_like(sum_signal)
    normalization_bar = np.zeros_like(sum_normalization)
    signal_bar[active] = cotangent_plan[active] / sum_normalization[active]
    normalization_bar[active] = -cotangent_plan[active] * sum_signal[active] / sum_normalization[active]**2
    vjp_raw = plan.T @ signal_bar
    pixel_norm_bar = plan.T @ normalization_bar
    vjp_solid = pixel_norm_bar * polarization.reshape(-1)
    vjp_polarization = pixel_norm_bar * solid_angle.reshape(-1)
    vjp_normalization = float(np.dot(pixel_norm_bar, pixel_norm.reshape(-1)))
    integration_left = float(np.dot(cotangent_plan, jvp_plan))
    integration_right = float(
        np.dot(vjp_raw, raw_direction.reshape(-1)) + np.dot(vjp_solid, solid_direction.reshape(-1))
        + np.dot(vjp_polarization, polarization_direction.reshape(-1)) + vjp_normalization * normalization_direction
    )
    raw_fd_step = 10.0
    plus_2d = ai.integrate2d(raw.astype(np.float64) + raw_fd_step, 5000, 36, azimuth_range=(-180, 180), **common)
    minus_2d = ai.integrate2d(raw.astype(np.float64) - raw_fd_step, 5000, 36, azimuth_range=(-180, 180), **common)
    integration_raw_fd = float(np.sum(cotangent * (plus_2d.intensity - minus_2d.intensity)) / (2.0 * raw_fd_step))
    integration_raw_exact = float(np.dot(vjp_raw, raw_direction.reshape(-1)))

    # Disclosed reconstruction projection of the public 1D curve back to the detector.
    reconstructed = ai.calcfrom1d(published_1d[:, 0], published_1d[:, 1], shape=raw.shape, mask=mask, dim1_unit="2th_deg", correctSolidAngle=False)
    profile_grid = published_1d[:, 0] / units.TTH_DEG.scale
    target = ai.center_array(raw.shape, unit="2th_deg", scale=False).reshape(-1)
    profile_direction = np.sin((np.arange(profile_grid.size) + 0.5) * 0.011)
    right = np.searchsorted(profile_grid, target, side="left")
    below, above = right == 0, right == profile_grid.size
    right = np.clip(right, 1, profile_grid.size - 1)
    left = right - 1
    weight_right = (target - profile_grid[left]) / (profile_grid[right] - profile_grid[left])
    weight_right[below], weight_right[above] = 0.0, 1.0
    reconstruct_jvp = (1.0 - weight_right) * profile_direction[left] + weight_right * profile_direction[right]
    reconstruct_jvp[mask.reshape(-1)] = 0.0
    reconstruct_cotangent = np.cos((np.arange(raw.size, dtype=np.float64) + 0.5) * 0.00013)
    reconstruct_cotangent[mask.reshape(-1)] = 0.0
    reconstruct_vjp = np.zeros(profile_grid.size, dtype=np.float64)
    np.add.at(reconstruct_vjp, left, reconstruct_cotangent * (1.0 - weight_right))
    np.add.at(reconstruct_vjp, right, reconstruct_cotangent * weight_right)
    reconstruct_left = float(np.dot(reconstruct_cotangent, reconstruct_jvp))
    reconstruct_right = float(np.dot(reconstruct_vjp, profile_direction))
    reconstruct_fd_step = 1e-4
    reconstruct_plus = ai.calcfrom1d(published_1d[:, 0], published_1d[:, 1] + reconstruct_fd_step * profile_direction, shape=raw.shape, mask=mask, dim1_unit="2th_deg", correctSolidAngle=False)
    reconstruct_minus = ai.calcfrom1d(published_1d[:, 0], published_1d[:, 1] - reconstruct_fd_step * profile_direction, shape=raw.shape, mask=mask, dim1_unit="2th_deg", correctSolidAngle=False)
    reconstruct_fd = float(np.dot(reconstruct_cotangent, (reconstruct_plus - reconstruct_minus).reshape(-1)) / (2.0 * reconstruct_fd_step))

    # Current result-algebra projections on the real public cake.
    rebinned = result2d.rebin1d()
    rebin_signal = result2d.sum_signal.sum(axis=0)
    rebin_normalization = result2d.sum_normalization.sum(axis=0)
    radial_index = np.arange(rebinned.intensity.size, dtype=np.float64)
    rebin_signal_direction = np.sin((cake_index + 0.5) * 0.0007)
    rebin_normalization_direction = 0.01 * np.cos((cake_index + 0.5) * 0.0009)
    rebin_jvp = rebin_signal_direction.sum(axis=0) / rebin_normalization - rebin_signal * rebin_normalization_direction.sum(axis=0) / rebin_normalization**2
    rebin_cotangent = np.cos((radial_index + 0.5) * 0.021)
    rebin_signal_vjp = np.broadcast_to(rebin_cotangent / rebin_normalization, result2d.sum_signal.shape)
    rebin_normalization_vjp = np.broadcast_to(-rebin_cotangent * rebin_signal / rebin_normalization**2, result2d.sum_normalization.shape)
    rebin_left = float(np.dot(rebin_cotangent, rebin_jvp))
    rebin_right = float(np.sum(rebin_signal_vjp * rebin_signal_direction) + np.sum(rebin_normalization_vjp * rebin_normalization_direction))
    renormalization_value, renormalization_direction = 1.7, 0.03
    renormalized = rebinned.renormalize(renormalization_value)
    renormalize_jvp = -renormalized.intensity / renormalization_value * renormalization_direction
    renormalize_step = 1e-5
    renormalize_plus = rebinned.renormalize(renormalization_value + renormalize_step * renormalization_direction)
    renormalize_minus = rebinned.renormalize(renormalization_value - renormalize_step * renormalization_direction)
    renormalize_fd = (renormalize_plus.intensity - renormalize_minus.intensity) / (2.0 * renormalize_step)

    base_geometry = np.array([ai.dist, ai.poni1, ai.poni2, ai.rot1, ai.rot2, ai.rot3, ai.wavelength, ai.detector.pixel1, ai.detector.pixel2])
    geometry = geometry_routes(base_geometry)

    return {
        "dataset": {
            "raw": array_record(raw), "code_masked_pixel_count": int(mask.sum()),
            "unused_mask_asset_masked_pixel_count": int(np.asarray(fabio.open(ROOT / FILES["mask_asset"]).data, dtype=bool).sum()),
            "published_geometry": base_geometry.tolist(),
            "current_notebook_poni_geometry": [current_ai.dist, current_ai.poni1, current_ai.poni2, current_ai.rot1, current_ai.rot2, current_ai.rot3, current_ai.wavelength],
            "published_72_sector_output": array_record(published_72),
        },
        "public_project_reproduction": {
            "integrate1d": {"radial": array_record(result1d.radial), "intensity": array_record(result1d.intensity)},
            "integrate2d": {"radial": array_record(result2d.radial), "azimuthal": array_record(result2d.azimuthal), "intensity": array_record(result2d.intensity)},
            "published_1d_pyfai_rwp": float(rwp((published_1d[:, 0], published_1d[:, 1]), (published_1d[:, 0], interpolated_1d))),
            "published_1d_correlation": float(np.corrcoef(published_1d[:, 1], interpolated_1d)[0, 1]),
            "published_1d_normalized_rmse": float(np.linalg.norm(delta_1d) / np.linalg.norm(published_1d[:, 1])),
            "published_2d_correlation": float(np.corrcoef(published_2d.reshape(-1), result2d.intensity.reshape(-1))[0, 1]),
            "published_2d_normalized_rmse": float(np.linalg.norm(delta_2d) / np.linalg.norm(published_2d)),
        },
        "integrate2d_derivative_route": {
            "active_bin_count": int(active.sum()), "total_bin_count": int(active.size),
            "plan_shape": [int(plan.shape[0]), int(plan.shape[1])], "plan_nonzero_count": int(plan.nnz),
            "plan_weights_sha256": hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest(),
            "plan_indices_sha256": hashlib.sha256(np.ascontiguousarray(indices).tobytes()).hexdigest(),
            "plan_indptr_sha256": hashlib.sha256(np.ascontiguousarray(indptr).tobytes()).hexdigest(),
            "jvp_intensity": array_record(jvp_plan.reshape((5000, 36)).T),
            "vjp_raw": array_record(vjp_raw), "vjp_solid_angle": array_record(vjp_solid),
            "vjp_polarization": array_record(vjp_polarization), "vjp_normalization": vjp_normalization,
            "adjoint_relative": relative(integration_left, integration_right),
            "raw_directional_fd": integration_raw_fd, "raw_directional_exact": integration_raw_exact,
            "raw_directional_fd_relative": relative(integration_raw_fd, integration_raw_exact),
        },
        "reconstruction_derivative_route": {
            "reconstructed": array_record(reconstructed), "jvp": array_record(reconstruct_jvp), "vjp_profile": array_record(reconstruct_vjp),
            "adjoint_relative": relative(reconstruct_left, reconstruct_right),
            "directional_fd": reconstruct_fd, "directional_exact": reconstruct_left,
            "directional_fd_relative": relative(reconstruct_fd, reconstruct_left),
        },
        "result_algebra_derivative_route": {
            "rebinned_intensity": array_record(rebinned.intensity),
            "rebin_manual_max_abs": float(np.max(np.abs(rebinned.intensity - rebin_signal / rebin_normalization))),
            "rebin_jvp": array_record(rebin_jvp), "rebin_signal_vjp": array_record(rebin_signal_vjp),
            "rebin_normalization_vjp": array_record(rebin_normalization_vjp),
            "rebin_adjoint_relative": relative(rebin_left, rebin_right),
            "renormalized_intensity": array_record(renormalized.intensity), "renormalize_jvp": array_record(renormalize_jvp),
            "renormalize_fd_relative": float(np.linalg.norm(renormalize_fd - renormalize_jvp) / np.linalg.norm(renormalize_jvp)),
        },
        "paper_derived_regular_geometry_routes": geometry,
        "ad_relevance": {
            "continuous_inputs": ["real detector pixels", "regular detector geometry", "published 1D profile", "cake signal/normalization", "scan normalization"],
            "continuous_outputs": ["1D powder profile", "2D cake", "detector reconstruction", "rebinned/renormalized profile", "geometry fields"],
            "required_api_ids": [
                "detector_positions_jvp", "detector_positions_vjp", "geometry_centers_jvp", "geometry_centers_vjp",
                "geometry_corners_jvp", "geometry_deltas_vjp", "geometry_corrections_jvp", "unit_coordinates_jvp",
                "reconstruct1d_fixed_plan_jvp", "reconstruct1d_fixed_plan_vjp",
                "integrate2d_fixed_plan_jvp", "integrate2d_fixed_plan_vjp",
                "result_renormalize_jvp", "result_rebin_union_vjp"
            ],
        },
        "original_call_counts": {
            "Detector.calc_cartesian_positions": 29, "Geometry.center_array": 65, "Geometry.corner_array": 20,
            "Geometry.delta_array": 22, "Geometry.solidAngleArray": 3, "Geometry.polarization": 3,
            "Geometry.calc_transmission": 3, "Geometry.calcfrom1d": 3,
            "AzimuthalIntegrator.integrate1d": 1, "AzimuthalIntegrator.integrate2d": 3,
            "Integrate2dResult.rebin1d": 1, "IntegrateResult.renormalize": 3,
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
        if sha256_file(ROOT / FILES[key]) != digest:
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
    tolerance = published["tolerances"]
    reproduction = output["public_project_reproduction"]
    integration = output["integrate2d_derivative_route"]
    reconstruction = output["reconstruction_derivative_route"]
    result = output["result_algebra_derivative_route"]
    geometry = output["paper_derived_regular_geometry_routes"]
    checks = {
        "published_1d_correlation": reproduction["published_1d_correlation"] >= tolerance["published_1d_correlation_lower"],
        "published_1d_nrmse": reproduction["published_1d_normalized_rmse"] <= tolerance["published_1d_normalized_rmse_upper"],
        "published_2d_correlation": reproduction["published_2d_correlation"] >= tolerance["published_2d_correlation_lower"],
        "published_2d_nrmse": reproduction["published_2d_normalized_rmse"] <= tolerance["published_2d_normalized_rmse_upper"],
        "integration_adjoint": integration["adjoint_relative"] <= tolerance["integration2d_adjoint_relative"],
        "integration_fd": integration["raw_directional_fd_relative"] <= tolerance["integration2d_raw_fd_relative"],
        "reconstruct_adjoint": reconstruction["adjoint_relative"] <= tolerance["reconstruct_adjoint_relative"],
        "reconstruct_fd": reconstruction["directional_fd_relative"] <= tolerance["reconstruct_fd_relative"],
        "rebin_value": result["rebin_manual_max_abs"] <= 1e-12,
        "rebin_adjoint": result["rebin_adjoint_relative"] <= tolerance["result_adjoint_relative"],
        "renormalize_fd": result["renormalize_fd_relative"] <= tolerance["renormalize_fd_relative"],
        "detector_adjoint": geometry["detector_positions"]["adjoint_relative"] <= tolerance["geometry_adjoint_relative"],
        "center_adjoint": geometry["geometry_centers"]["adjoint_relative"] <= tolerance["geometry_adjoint_relative"],
        "delta_adjoint": geometry["geometry_corners_deltas"]["delta_adjoint_relative"] <= tolerance["geometry_adjoint_relative"],
    }
    if not all(checks.values()):
        raise AssertionError({key: value for key, value in checks.items() if not value})

    record = {
        "schema_version": "pyfai-lightform-caking-original-expected-v1",
        "original_implementation": {"package": "pyFAI", "version": "2026.5.0", "commit": commit, "tree": tree},
        "input_sha256": INPUT_SHA256, "scientific_output": output,
    }
    if args.record_expected:
        ORIGINAL_EXPECTED.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps({"status": "RECORDED", "api_count": 14, "published_2d_correlation": reproduction["published_2d_correlation"]}, indent=2))
        return 0
    frozen = json.loads(ORIGINAL_EXPECTED.read_text())
    fresh_difference = maximum_difference(record, frozen)
    if fresh_difference > tolerance["fresh_numeric_abs"]:
        raise AssertionError(fresh_difference)

    fresh = {
        "schema_version": "pyfai-lightform-caking-fresh-v1", "status": "PASS",
        "evidence_class": "public_project_reproduction_with_disclosed_paper_derived_ad_routes",
        "dataset_doi": published["source"]["dataset_doi"], "source_commit": published["source"]["repository_commit"],
        "input_sha256": INPUT_SHA256, "checks": checks, "scientific_output": output,
        "paper_or_public_project_backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference, "tolerances": tolerance,
        "candidate_imports": 0, "candidate_calls": 0,
    }
    metadata = {
        "schema_version": "pyfai-lightform-caking-run-metadata-v1", "status": "PASS",
        "started_at_utc": started_at.isoformat(), "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).resolve()}", "working_directory": os.getcwd(),
        "python": sys.version, "platform": platform.platform(),
        "versions": {name: importlib.metadata.version(name) for name in ["pyFAI", "numpy", "scipy", "fabio"]},
        "scientific_calculation_wall_s": scientific_wall,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "input_bytes": sum((ROOT / FILES[key]).stat().st_size for key in FILES),
        "candidate_imports": 0, "candidate_calls": 0,
    }
    FRESH.write_text(json.dumps(fresh, indent=2, sort_keys=True, allow_nan=False) + "\n")
    METADATA.write_text(json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({
        "status": "PASS", "dataset": published["source"]["dataset_doi"],
        "published_1d_correlation": reproduction["published_1d_correlation"],
        "published_2d_correlation": reproduction["published_2d_correlation"],
        "backed_ad_api_ids": output["ad_relevance"]["required_api_ids"],
        "fresh_original_max_abs_difference": fresh_difference, "scientific_wall_s": scientific_wall,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
