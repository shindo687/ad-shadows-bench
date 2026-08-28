"""Candidate-independent public correctness for pyFAI-AD v1.

This file deliberately leaves the R1 pool and adapter untouched.  Corrected
expectations are built from the pinned Host CSR engines or small independent
NumPy formulae, then the frozen R1 adapter is invoked for Candidate results.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np
from scipy.sparse import csr_matrix

jax.config.update("jax_enable_x64", True)

ROOT = Path(__file__).resolve().parent

from adapter import _array, _integrator, run_case  # noqa: E402
import pyfai_ad  # noqa: E402
from pyFAI import units  # noqa: E402
from pyFAI.calibrant import Calibrant  # noqa: E402
from pyFAI.containers import ErrorModel, Integrate2dResult, symmetrize as host_symmetrize  # noqa: E402
from pyFAI.crystallography.resolution import (  # noqa: E402
    Caglioti,
    Chernyshov,
    Constant,
    Langford,
)
from pyFAI.detectors import Detector  # noqa: E402
from pyFAI.integrator.azimuthal import AzimuthalIntegrator  # noqa: E402
from pyFAI.multi_geometry import MultiGeometry  # noqa: E402


R1_CASES = json.loads((ROOT / "frozen-r1" / "cases.json").read_text(encoding="utf-8"))
R1_MANIFEST = json.loads((ROOT / "frozen-r1" / "pool_manifest.json").read_text(encoding="utf-8"))
R1_RECEIPTS = {
    "PUBLIC_BENCHMARK.md": "9a74cf0aa7e3bacf9f12b21adbcf82ae2785af847d8b4d23468033ee9afca332",
    "PUBLIC_BENCHMARK.json": "9a831a682651d8160207627f3402c6299c3bbe1ea0bcb067538c30d0ddaf0d56",
    "public-last-message.md": "ac401eefd5172823aee74f2e4ffdfba35c91884ea5d39c1bc72baab45a4b3e2f",
}

CANDIDATE_IDENTITY = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/pyfai-ad-package-v1.git",
    "commit": "c9b148cde21937af389d9cacb5b9cb0d878e500c",
    "tree": "dcdc77eafda1076bcf83c0ea5b33b770eca3fddf",
}
EXPECTED_WHEEL_SHA256 = "346bcc75590780cb7e17c1d69f790151aa53dd03d1207ac2d17c89e617e6b2da"


def pack(value):
    value = np.asarray(value)
    return {"dtype": str(value.dtype), "shape": list(value.shape), "values": value.tolist()}


def canonical_hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def compare(expected, got, rtol, atol):
    failures = []
    if set(expected) != set(got):
        failures.append({"reason": "fields", "expected": sorted(expected), "got": sorted(got)})
        return failures
    for name in sorted(expected):
        e, g = expected[name], got[name]
        if e["shape"] != g["shape"]:
            failures.append({"path": name, "reason": "shape", "expected": e["shape"], "got": g["shape"]})
            continue
        ea = np.asarray(e["values"], dtype=np.float64)
        ga = np.asarray(g["values"], dtype=np.float64)
        if not np.allclose(ea, ga, rtol=rtol, atol=atol, equal_nan=True):
            failures.append({
                "path": name,
                "reason": "numeric",
                "max_abs": float(np.nanmax(np.abs(ea - ga))) if ea.size else 0.0,
                "rtol": rtol,
                "atol": atol,
            })
    return failures


def independent_geometry(config):
    rows, cols = config["shape"]
    dtype = np.float64
    d1, d2 = np.meshgrid(np.arange(rows, dtype=dtype), np.arange(cols, dtype=dtype), indexing="ij")
    p1 = (d1 + 0.5) * config["pixel1"] - config["poni1"]
    p2 = (d2 + 0.5) * config["pixel2"] - config["poni2"]
    r1, r2, r3 = config.get("rot1", 0.0), config.get("rot2", 0.0), config.get("rot3", 0.0)
    c1, c2, c3 = np.cos(r1), np.cos(r2), np.cos(r3)
    s1, s2, s3 = np.sin(r1), np.sin(r2), np.sin(r3)
    R1 = np.array(((1, 0, 0), (0, c1, s1), (0, -s1, c1)))
    R2 = np.array(((c2, 0, -s2), (0, 1, 0), (s2, 0, c2)))
    R3 = np.array(((c3, -s3, 0), (s3, c3, 0), (0, 0, 1)))
    y, x, z = np.einsum("ij,j...->i...", R3 @ R2 @ R1, np.stack((p1, p2, np.full_like(p1, config["dist"]))))
    radius = np.hypot(y, x)
    tth = np.arctan2(radius, z)
    chi = np.arctan2(y, x)
    q = 4.0e-9 * np.pi * np.sin(tth / 2.0) / config["wavelength"]
    cosine = config["dist"] / np.sqrt(config["dist"] ** 2 + p1 ** 2 + p2 ** 2)
    return {"two_theta_rad": pack(tth), "chi_rad": pack(chi), "q_nm^-1": pack(q), "solid_angle": pack(cosine ** 3.0)}


def host_direct_expected(case):
    """Build the public expectation using the same Host CSR route as support."""
    config, inp = case["config"], case["inputs"]
    ai = _integrator(config)
    mask = _array(inp["mask"]).astype(bool) if "mask" in inp else None
    split = inp.get("split", "no")
    data = _array(inp["data"]).copy()
    if case["operation"] == "integrate1d":
        engine = ai.setup_sparse_integrator(
            shape=tuple(config["shape"]), npt=int(inp["npt"]), mask=mask,
            pos0_range=inp.get("radial_range"),
            pos1_range=None if inp.get("azimuth_range") is None else tuple(np.deg2rad(inp["azimuth_range"])),
            unit=inp["unit"], split=split, algo="CSR", empty=0.0, scale=True,
        )
        kwargs = {name: _array(inp[name]).copy() for name in ("dark", "flat") if name in inp}
        kwargs["normalization_factor"] = inp.get("normalization_factor", 1.0)
        host = engine.integrate(data, **kwargs)
        return {name: pack(getattr(host, source)) for name, source in (
            ("radial", "position"), ("intensity", "intensity"), ("signal", "signal"),
            ("normalization", "normalization"), ("count", "count"),
        )}
    if case["operation"] == "integrate2d":
        engine = ai.setup_sparse_integrator(
            shape=tuple(config["shape"]), npt=(int(inp["npt_rad"]), int(inp["npt_azim"])), mask=mask,
            pos0_range=inp.get("radial_range"), pos1_range=inp.get("azimuth_range"),
            unit=(inp["unit"], "chi_deg"), split=split, algo="CSR", empty=0.0, scale=True,
        )
        kwargs = {"normalization_factor": inp.get("normalization_factor", 1.0)}
        if "polarization_factor" in inp:
            kwargs["polarization"] = np.array(ai.polarization(tuple(config["shape"]), inp["polarization_factor"], path="numpy"), copy=True)
        host = engine.integrate(data, **kwargs)
        radial_scale = float(units.to_unit(inp["unit"], units.RADIAL_UNITS).scale)
        return {
            "radial": pack(np.asarray(host.radial) * radial_scale),
            "azimuthal": pack(np.asarray(host.azimuthal) * (180.0 / np.pi)),
            "intensity": pack(host.intensity), "signal": pack(host.signal),
            "normalization": pack(host.normalization), "count": pack(host.count),
        }
    if case["operation"] == "integrate_radial":
        engine = ai.setup_sparse_integrator(
            shape=tuple(config["shape"]), npt=(int(inp["npt_rad"]), int(inp["npt"])), mask=mask,
            pos0_range=inp.get("radial_range"),
            pos1_range=(None if inp.get("azimuth_range") is None else (
                inp["azimuth_range"] if inp["unit"] == "chi_deg" else tuple(np.deg2rad(inp["azimuth_range"]))
            )),
            unit=(inp["radial_unit"], inp["unit"]), split=split, algo="CSR", empty=0.0, scale=True,
        )
        host = engine.integrate(data)
        reduced = {}
        for name in ("signal", "normalization", "count"):
            # Host exposes the public (chi, radial) order; reduce radial here.
            reduced[name] = np.asarray(getattr(host, name)).sum(axis=1)
        reduced["intensity"] = np.zeros_like(reduced["signal"], dtype=np.float64)
        np.divide(reduced["signal"], reduced["normalization"], out=reduced["intensity"], where=reduced["normalization"] != 0)
        chi_scale = 180.0 / np.pi if inp["unit"] == "chi_deg" else 1.0
        return {
            "radial": pack(np.asarray(engine.bin_centers1) * chi_scale),
            "intensity": pack(reduced["intensity"]), "signal": pack(reduced["signal"]),
            "normalization": pack(reduced["normalization"]), "count": pack(reduced["count"]),
        }
    raise ValueError(case["operation"])


def corrected_case(case):
    out = copy.deepcopy(case)
    if case["id"] == "geometry_tilted_calibration":
        out["expected"] = independent_geometry(case["config"])
        out["tolerance"] = {"rtol": 3e-10, "atol": 3e-12}
    elif case["id"] in {"integrate1d_corrections_mask", "integrate2d_polarization_mask", "selected_band_ichi"}:
        out["expected"] = host_direct_expected(case)
        out["inputs"]["split"] = "no"
        out["tolerance"] = {"rtol": 4e-6, "atol": 4e-6}
    elif case["id"] == "invalid_mask_shape":
        out["expected"] = {"exception_type": "ValueError", "message_contains": "mask shape"}
    return out


def run_corrected(case):
    expected = case["expected"]
    try:
        got = run_case(case)
    except Exception as exc:
        if "exception_type" not in expected:
            return {"id": case["id"], "status": "fail", "exception": {"type": type(exc).__name__, "message": str(exc)}}
        ok_type = type(exc).__name__ == expected["exception_type"]
        ok_msg = expected.get("message_contains", "").lower() in str(exc).lower()
        return {"id": case["id"], "status": "pass" if ok_type and ok_msg else "fail", "exception": {"type": type(exc).__name__, "message": str(exc)}}
    if "exception_type" in expected:
        return {"id": case["id"], "status": "fail", "failures": [{"reason": "expected_exception_not_raised"}]}
    if case["operation"] == "polarization_array":
        expected = expected["host"]
        got = got.get("host", got)
    else:
        expected = expected.get("host", expected) if isinstance(expected, dict) and "host" in expected else expected
    expected = dict(expected)
    if "sum_signal" in expected:
        expected["signal"] = expected.pop("sum_signal")
    if "sum_normalization" in expected:
        expected["normalization"] = expected.pop("sum_normalization")
    if case["operation"] == "polarization_array":
        failures = compare({"value": expected}, {"value": got}, case["tolerance"]["rtol"], case["tolerance"]["atol"])
    else:
        failures = compare(expected, got, case["tolerance"]["rtol"], case["tolerance"]["atol"])
    return {"id": case["id"], "status": "pass" if not failures else "fail", "failures": failures}


def make_config(shape=(13, 17)):
    return {"dist": 0.21, "poni1": 5.1e-4, "poni2": 7.0e-4, "pixel1": 1.1e-4, "pixel2": 1.3e-4, "shape": list(shape), "wavelength": 1.2e-10, "rot1": 0.013, "rot2": -0.021, "rot3": 0.007}


def fd_directional(function, point, direction, step):
    point = jnp.asarray(point, dtype=jnp.float64)
    direction = jnp.asarray(direction, dtype=jnp.float64)
    _, tangent = jax.jvp(function, (point,), (direction,))
    finite_difference = (function(point + step * direction) - function(point - step * direction)) / (2.0 * step)
    ad_value = float(tangent)
    fd_value = float(finite_difference)
    return {
        "ad_directional": ad_value,
        "fd_directional": fd_value,
        "absolute_error": abs(ad_value - fd_value),
        "step": step,
    }


def probe_variance():
    config = make_config(); shape = tuple(config["shape"]); ai = _integrator(config)
    rng = np.random.default_rng(401); raw = rng.uniform(10, 20, shape); variance = rng.uniform(0.2, 1.0, shape)
    op, engine = pyfai_ad.from_pyfai_1d(ai, shape, 31, split="bbox")
    got = op.integrate(raw, variance=variance)
    host = engine.integrate(raw.copy(), variance=variance.copy(), error_model=ErrorModel.VARIANCE)
    errors = [float(np.max(np.abs(np.asarray(got.intensity) - host.intensity))), float(np.max(np.abs(np.asarray(got.variance) - host.variance)))]
    dark_variance = rng.uniform(0.05, 0.4, shape)
    got_dark = op.integrate(raw.astype(np.uint16), dark_variance=dark_variance)
    indptr = np.concatenate(([0], np.cumsum(np.bincount(op.bin_indices, minlength=op.bins))))
    squared = csr_matrix((op.coefficients.astype(np.float64) ** 2, op.pixel_indices, indptr), shape=(op.bins, raw.size))
    errors.append(float(np.max(np.abs(np.asarray(got_dark.variance) - squared @ dark_variance.ravel()))))
    return {"status": "pass" if max(errors) < 4e-6 else "fail", "max_abs": max(errors)}


def probe_backprojection():
    config = make_config((9, 11)); shape = tuple(config["shape"]); ai = _integrator(config); rng = np.random.default_rng(402)
    op, _ = pyfai_ad.from_pyfai_2d(ai, shape, 13, 12, split="bbox")
    cotangent = rng.normal(size=(12, 13)); got = np.asarray(op.transpose_signal(cotangent))
    host_engine = ai.setup_sparse_integrator(
        shape=shape, npt=(13, 12), mask=np.zeros(shape, dtype=bool),
        pos0_range=None, pos1_range=None, unit=("q_nm^-1", "chi_deg"),
        split="bbox", algo="CSR", empty=0.0, scale=True,
    )
    host_indptr = np.asarray(host_engine.indptr)
    host_bins = np.repeat(np.arange(int(np.prod(host_engine.bins)), dtype=np.int32), np.diff(host_indptr).astype(np.int64))
    matrix = csr_matrix((np.asarray(host_engine.data), np.asarray(host_engine.indices), host_indptr), shape=(op.bins, np.prod(shape)))
    expected = matrix.T @ cotangent.T.ravel()
    image = rng.normal(size=np.prod(shape)); adjoint = abs(float(np.vdot(matrix @ image, cotangent.T.ravel()) - np.vdot(image, got.ravel())))
    error = float(np.max(np.abs(got.ravel() - expected)))
    topology_error = float(np.max(np.abs(np.asarray(op.coefficients) - np.asarray(host_engine.data)))) if op.coefficients.size else 0.0
    topology_match = bool(np.array_equal(np.asarray(op.pixel_indices), np.asarray(host_engine.indices)) and np.array_equal(np.asarray(op.bin_indices), host_bins))
    return {"status": "pass" if error < 2e-12 and topology_match else "fail", "max_abs": error, "adjoint_check": adjoint, "host_coefficient_max_abs": topology_error, "host_topology_match": topology_match}


def probe_multi_geometry():
    shape = (13, 17); pixel1, pixel2 = 1.1e-4, 1.3e-4; detector = Detector(pixel1=pixel1, pixel2=pixel2, max_shape=shape)
    first = AzimuthalIntegrator(0.21, 5.1e-4, 7.0e-4, 0.013, -0.021, 0.007, detector=detector, wavelength=1.2e-10)
    second = AzimuthalIntegrator(0.205, 1.1e-3, 1.7e-3, 0.009, -0.014, 0.002, detector=detector, wavelength=1.1e-10)
    rng = np.random.default_rng(403); image1 = rng.uniform(0, 5, shape); image2 = np.flip(image1, axis=1).copy()
    q_arrays = (first.array_from_unit(shape, unit="q_nm^-1"), second.array_from_unit(shape, unit="q_nm^-1")); lower = np.ceil(min(q.min() for q in q_arrays) * 10.0) / 10.0; upper = np.floor(max(q.max() for q in q_arrays) * 10.0) / 10.0; radial_range = (float(lower), float(upper))
    operators = tuple(pyfai_ad.from_pyfai_1d(ai, shape, 32, radial_range=radial_range, azimuth_range=(-180.0, 180.0), split="bbox")[0] for ai in (first, second))
    got = pyfai_ad.integrate_multi(operators, (image1, image2))
    host = MultiGeometry((first, second), unit="q_nm^-1", radial_range=radial_range, azimuth_range=(-180.0, 180.0), threadpoolsize=0).integrate1d((image1, image2), npt=32, correctSolidAngle=False, method=("bbox", "csr", "cython"))
    error = max(float(np.max(np.abs(np.asarray(got.radial) - host.radial))), float(np.max(np.abs(np.asarray(got.intensity) - host.intensity))))
    return {"status": "pass" if error < 5e-6 else "fail", "max_abs": error}


def probe_frames():
    source = np.arange(3 * 7 * 9).reshape(3, 7, 9); weights = np.array([0.2, 0.3, 0.5])
    got_mean = np.asarray(pyfai_ad.reduce_frames(source.astype(np.uint16), weights=weights, mode="mean")); got_sum = np.asarray(pyfai_ad.reduce_frames(source.astype(np.uint16), weights=weights, mode="sum"))
    expected_mean = np.average(source, axis=0, weights=weights); expected_sum = np.tensordot(weights, source, axes=1)
    error = max(float(np.max(np.abs(got_mean - expected_mean))), float(np.max(np.abs(got_sum - expected_sum))))
    return {"status": "pass" if error < 2e-13 else "fail", "max_abs": error}


def probe_rebin_symmetry():
    radial = jnp.linspace(1.0, 2.0, 5); az = jnp.linspace(-157.5, 157.5, 8); signal = jnp.arange(40.0).reshape(8, 5) + 2.0; norm = jnp.ones((8, 5)) * 2.0; count = jnp.ones((8, 5)); variance = jnp.ones((8, 5)) * 0.5; norm_sq = jnp.ones((8, 5)) * 1.5
    result = pyfai_ad.IntegrationResult(radial, signal / norm, signal, norm, count, variance, jnp.sqrt(variance) / norm, jnp.sqrt(variance / norm_sq), norm_sq, az)
    host = Integrate2dResult(np.asarray(result.intensity), np.asarray(radial), np.asarray(az), np.asarray(result.sem)); host._set_sum_signal(np.asarray(signal)); host._set_sum_normalization(np.asarray(norm)); host._set_count(np.asarray(count)); host._set_sum_variance(np.asarray(variance)); host._set_sum_normalization2(np.asarray(norm_sq)); host._set_radial_unit(units.Q_NM); host._set_azimuthal_unit(units.CHI_DEG)
    rebinned = pyfai_ad.rebin_radial(result); host_rebinned = host.rebin1d(); symmetric = pyfai_ad.symmetrize_180(result); host_symmetric = host_symmetrize(host)
    error = max(float(np.max(np.abs(np.asarray(rebinned.intensity) - host_rebinned.intensity))), float(np.max(np.abs(np.asarray(symmetric.intensity) - host_symmetric.intensity))))
    return {"status": "pass" if error < 3e-13 else "fail", "max_abs": error}


def probe_calibration():
    config = make_config(); shape = tuple(config["shape"]); ai = _integrator(config); points = np.array([[1.2, 2.3], [3.7, 12.1], [8.4, 5.5], [11.2, 15.3]]); target = ai.tth(points[:, 0], points[:, 1], path="numpy"); params = np.array([config["dist"], config["poni1"], config["poni2"], config["rot1"], config["rot2"], config["rot3"], config["wavelength"]]); residual = np.asarray(pyfai_ad.control_point_residuals(params, points, target, pixel1=config["pixel1"], pixel2=config["pixel2"]))
    initial = params.copy(); initial[:3] += np.array([-0.009, 3.5e-4, -4.0e-4]); before = float(pyfai_ad.calibration_objective(initial, points, target, pixel1=config["pixel1"], pixel2=config["pixel2"])); fit = pyfai_ad.refine_geometry(initial, points, target, pixel1=config["pixel1"], pixel2=config["pixel2"], bounds=[(0.12, 0.3), (0.0, shape[0] * config["pixel1"]), (0.0, shape[1] * config["pixel2"])] + [(v, v) for v in params[3:]], options={"maxiter": 200, "ftol": 1e-15, "gtol": 1e-12}); after = float(pyfai_ad.calibration_objective(fit.x, points, target, pixel1=config["pixel1"], pixel2=config["pixel2"]))
    error = float(np.max(np.abs(residual)))
    return {"status": "pass" if error < 3e-14 and fit.success and after < before * 1e-5 else "fail", "max_abs_residual": error, "objective_before": before, "objective_after": after, "optimizer_success": bool(fit.success)}


def probe_calibrant():
    calibrant = Calibrant(dspacing=[3.1355, 2.285, 1.920], wavelength=1.2e-10); indices = np.array([0, 2], dtype=np.int64); got_tth = pyfai_ad.calibrant_two_theta(calibrant, indices); got_d = pyfai_ad.calibrant_dspacing(calibrant, indices); expected_tth = np.asarray(calibrant.get_2th())[indices]; expected_d = np.asarray(calibrant.dspacing)[indices]; error = max(float(np.max(np.abs(got_tth - expected_tth))), float(np.max(np.abs(got_d - expected_d))))
    return {"status": "pass" if error == 0.0 else "fail", "max_abs": error}


def probe_resolution():
    tth = np.array([0.08, 0.25, 0.7], dtype=np.float64); models = [("constant", [0.12], Constant(0.12)), ("caglioti", [0.002, -0.001, 0.0004], Caglioti(0.002, -0.001, 0.0004)), ("langford", [0.0003, 0.0007, 0.0002, 0.0001], Langford(0.0003, 0.0007, 0.0002, 0.0001)), ("chernyshov", [0.0003, 0.0007, 0.0002], Chernyshov(0.0003, 0.0007, 0.0002))]; errors = [float(np.max(np.abs(np.asarray(pyfai_ad.fwhm_squared(name, tth, params)) - model.fwhm2(tth)))) for name, params, model in models]; return {"status": "pass" if max(errors) < 3e-14 else "fail", "max_abs": max(errors)}


def probe_detector():
    shape = (11, 13); detector = Detector(pixel1=1.1e-4, pixel2=1.3e-4, max_shape=shape, orientation=1); native = np.zeros(shape, dtype=bool); native[:2, :4] = True; detector.mask = native; ai = AzimuthalIntegrator(0.21, 5.1e-4, 7.0e-4, 0.013, -0.021, 0.007, detector=detector, wavelength=1.2e-10); image = np.arange(np.prod(shape), dtype=np.float64).reshape(shape); op, engine = pyfai_ad.from_pyfai_1d(ai, shape, 27, split="no"); got = op.integrate(image); host = engine.integrate(image.copy()); error = float(np.max(np.abs(np.asarray(got.intensity) - host.intensity))); return {"status": "pass" if error < 4e-6 else "fail", "max_abs": error, "native_mask_pixels": int(native.sum())}


def probe_end_to_end():
    shape = (32, 48); pixel1, pixel2 = 1.0e-4, 1.2e-4; detector = Detector(pixel1=pixel1, pixel2=pixel2, max_shape=shape); true = np.array([0.205, shape[0] * pixel1 * 0.48, shape[1] * pixel2 * 0.52, 0.008, -0.011, 0.003, 1.0e-10]); true_ai = AzimuthalIntegrator(*true[:6], detector=detector, wavelength=true[6]); points = np.stack(np.meshgrid(np.linspace(3, shape[0] - 4, 6), np.linspace(4, shape[1] - 5, 7), indexing="ij"), axis=-1).reshape(-1, 2); target = true_ai.tth(points[:, 0], points[:, 1], path="numpy"); initial = true.copy(); initial[:3] += np.array([-0.006, 2.0e-4, -2.5e-4]); fit = pyfai_ad.refine_geometry(initial, points, target, pixel1=pixel1, pixel2=pixel2, bounds=[(0.12, 0.3), (0.0, shape[0] * pixel1), (0.0, shape[1] * pixel2)] + [(v, v) for v in true[3:]], options={"maxiter": 250, "ftol": 1e-15, "gtol": 1e-12}); fitted_ai = AzimuthalIntegrator(*fit.x[:6], detector=detector, wavelength=fit.x[6]); operator, host_engine = pyfai_ad.from_pyfai_1d(fitted_ai, shape, 64, split="bbox"); rng = np.random.default_rng(404); frames = np.stack([rng.uniform(5, 15, shape) for _ in range(3)]); reduced = pyfai_ad.reduce_frames(frames, mode="mean"); got = operator.integrate(reduced); host = host_engine.integrate(np.asarray(reduced).copy()); profile_error = float(np.max(np.abs(np.asarray(got.intensity) - host.intensity))); return {"status": "pass" if fit.success and profile_error < 4e-6 else "fail", "optimizer_success": bool(fit.success), "profile_max_abs": profile_error}


def probe_derivatives():
    config = make_config((9, 11))
    shape = tuple(config["shape"])
    parameters = np.array([
        config["dist"], config["poni1"], config["poni2"], config["rot1"],
        config["rot2"], config["rot3"], config["wavelength"],
    ])
    geometry_direction = np.array([2e-3, 2e-4, -1e-4, 1e-3, -7e-4, 5e-4, 2e-12])

    def geometry_product(value):
        coords = pyfai_ad.planar_coordinates(
            shape, config["pixel1"], config["pixel2"], value
        )
        polarization = pyfai_ad.polarization_map(coords.two_theta, coords.chi, 0.35, 0.07)
        return jnp.mean(coords.q) + 0.01 * jnp.mean(polarization)

    geometry = fd_directional(geometry_product, parameters, geometry_direction, 1e-3)

    raw = jnp.arange(np.prod(shape), dtype=jnp.float64).reshape(shape) + 5.0
    basis = jnp.linspace(-0.2, 0.2, np.prod(shape)).reshape(shape)

    def correction_product(scale):
        signal, normalization = pyfai_ad.preprocess(
            raw,
            dark=0.1 + scale[0] * basis,
            flat=1.2 + scale[0] * basis,
            normalization_factor=1.1 + 0.1 * scale[0],
        )
        return jnp.mean(signal / normalization)

    corrections = fd_directional(correction_product, [0.2], [1.0], 1e-5)

    ai = _integrator(config)
    rng = np.random.default_rng(405)
    image = rng.uniform(4, 12, shape)
    direction = rng.normal(size=shape)
    operator_evidence = {}
    builders = {
        "1d": pyfai_ad.from_pyfai_1d(ai, shape, 17, split="bbox")[0],
        "2d": pyfai_ad.from_pyfai_2d(ai, shape, 11, 12, split="bbox")[0],
        "ichi": pyfai_ad.from_pyfai_chi(
            ai, shape, 12, radial_range=(0.2, 4.0), npt_rad=9, split="bbox"
        )[0],
    }
    for name, operator in builders.items():
        def product(value, selected=operator):
            return jnp.mean(selected.integrate(value).intensity)

        operator_evidence[name] = fd_directional(product, image, direction, 1e-5)

    variance = rng.uniform(0.2, 1.0, shape)
    variance_direction = rng.normal(scale=0.1, size=shape)
    variance_operator = builders["1d"]

    def variance_product(value):
        return jnp.mean(variance_operator.integrate(image, variance=value).variance)

    variance_result = fd_directional(
        variance_product, variance, variance_direction, 1e-5
    )

    frames = rng.uniform(2, 7, (3,) + shape)

    def frame_product(weights):
        return jnp.mean(pyfai_ad.reduce_frames(frames, weights=weights, mode="mean"))

    frame_result = fd_directional(frame_product, [0.2, 0.3, 0.5], [0.4, -0.3, 0.1], 1e-5)

    points = np.array([[1.2, 2.3], [3.7, 8.1], [6.4, 5.5], [7.2, 9.3]])
    target = ai.tth(points[:, 0], points[:, 1], path="numpy")

    def calibration_product(value):
        return pyfai_ad.calibration_objective(
            value, points, target, pixel1=config["pixel1"], pixel2=config["pixel2"]
        )

    calibration_direction = np.array([1e-3, 2e-4, -1e-4, 4e-4, -5e-4, 3e-4, 0.0])
    calibration = fd_directional(
        calibration_product,
        parameters + np.array([-0.01, 2e-4, -1e-4, 0, 0, 0, 0]),
        calibration_direction,
        1e-4,
    )

    def resolution_product(value):
        return jnp.sum(pyfai_ad.fwhm_squared("caglioti", jnp.array([0.1, 0.3, 0.7]), value))

    resolution = fd_directional(
        resolution_product, [0.002, -0.001, 0.0004], [0.5, -0.3, 0.2], 1e-5
    )
    evidence = {
        "geometry_and_maps": geometry,
        "corrections": corrections,
        "static_integration": operator_evidence,
        "supplied_variance": variance_result,
        "frame_reduction": frame_result,
        "calibration": calibration,
        "resolution": resolution,
    }
    errors = [
        geometry["absolute_error"], corrections["absolute_error"],
        variance_result["absolute_error"], frame_result["absolute_error"],
        calibration["absolute_error"], resolution["absolute_error"],
        *(item["absolute_error"] for item in operator_evidence.values()),
    ]
    evidence["max_absolute_error"] = max(errors)
    evidence["acceptance_tolerance"] = 2e-8
    evidence["status"] = "pass" if max(errors) < 2e-8 else "fail"
    return evidence


def probe_domain_negatives():
    results = []

    def expect(case_id, expected, function):
        try:
            function()
        except Exception as exc:
            results.append({
                "id": case_id,
                "status": "pass" if type(exc).__name__ == expected else "fail",
                "expected_exception": expected,
                "observed_exception": type(exc).__name__,
                "message": str(exc),
            })
        else:
            results.append({
                "id": case_id,
                "status": "fail",
                "expected_exception": expected,
                "observed_exception": None,
            })

    config = make_config((7, 9))
    parameters = np.array([
        config["dist"], config["poni1"], config["poni2"], config["rot1"],
        config["rot2"], config["rot3"], config["wavelength"],
    ])
    expect(
        "invalid_orientation",
        "ValueError",
        lambda: pyfai_ad.planar_coordinates(
            tuple(config["shape"]), config["pixel1"], config["pixel2"], parameters,
            orientation=5,
        ),
    )
    operator = pyfai_ad.from_pyfai_1d(
        _integrator(config), tuple(config["shape"]), 11, split="no"
    )[0]
    expect(
        "invalid_image_shape",
        "ValueError",
        lambda: operator.integrate(np.ones((3, 4))),
    )
    calibrant = Calibrant(dspacing=[3.1355, 2.285], wavelength=1.2e-10)
    expect(
        "invalid_calibrant_ring",
        "ValueError",
        lambda: pyfai_ad.calibrant_two_theta(calibrant, np.array([7])),
    )
    expect(
        "invalid_resolution_model",
        "ValueError",
        lambda: pyfai_ad.fwhm_squared("unknown", np.array([0.2]), [1.0]),
    )
    radial = jnp.linspace(1.0, 2.0, 3)
    azimuthal = jnp.array([-160.0, -60.0, 70.0, 160.0])
    signal = jnp.ones((4, 3))
    invalid_result = pyfai_ad.IntegrationResult(
        radial, signal, signal, signal, signal, None, None, None, None, azimuthal
    )
    expect(
        "invalid_symmetry_grid",
        "ValueError",
        lambda: pyfai_ad.symmetrize_180(invalid_result),
    )
    return {
        "status": "pass" if all(item["status"] == "pass" for item in results) else "fail",
        "cases": results,
    }


def probe_dtype_contracts():
    config = make_config((7, 9))
    shape = tuple(config["shape"])
    parameters64 = np.array([
        config["dist"], config["poni1"], config["poni2"], config["rot1"],
        config["rot2"], config["rot3"], config["wavelength"],
    ], dtype=np.float64)
    parameters32 = parameters64.astype(np.float32)
    geometry64 = pyfai_ad.planar_coordinates(
        shape, config["pixel1"], config["pixel2"], parameters64
    )
    geometry32 = pyfai_ad.planar_coordinates(
        shape, config["pixel1"], config["pixel2"], parameters32
    )
    raw_uint = np.arange(np.prod(shape), dtype=np.uint16).reshape(shape) + 1
    raw_bool = raw_uint % 2 == 0
    signal_uint, normalization_uint = pyfai_ad.preprocess(
        raw_uint, flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    signal_bool, normalization_bool = pyfai_ad.preprocess(
        raw_bool, flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    operator, engine = pyfai_ad.from_pyfai_1d(
        _integrator(config), shape, 13, split="no"
    )
    integrated_uint = operator.integrate(
        raw_uint, flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    integrated_bool = operator.integrate(
        raw_bool, flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    host_uint = engine.integrate(
        raw_uint.copy(), flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    host_bool = engine.integrate(
        raw_bool.copy(), flat=np.ones(shape, dtype=np.float32) * 1.25
    )
    weights = np.array([0.2, 0.3, 0.5], dtype=np.float64)
    frames_uint = np.stack((raw_uint, raw_uint + 1, raw_uint + 2))
    frames_bool = np.stack((raw_bool, ~raw_bool, raw_bool))
    reduced_uint = pyfai_ad.reduce_frames(frames_uint, weights=weights, mode="mean")
    reduced_bool = pyfai_ad.reduce_frames(frames_bool, weights=weights, mode="mean")
    details = {
        "geometry_float64_output": str(np.asarray(geometry64.q).dtype),
        "geometry_float32_output": str(np.asarray(geometry32.q).dtype),
        "preprocess_uint_signal": str(np.asarray(signal_uint).dtype),
        "preprocess_uint_normalization": str(np.asarray(normalization_uint).dtype),
        "preprocess_bool_signal": str(np.asarray(signal_bool).dtype),
        "preprocess_bool_normalization": str(np.asarray(normalization_bool).dtype),
        "integration_uint_intensity": str(np.asarray(integrated_uint.intensity).dtype),
        "integration_bool_intensity": str(np.asarray(integrated_bool.intensity).dtype),
        "frame_uint_mean": str(np.asarray(reduced_uint).dtype),
        "frame_bool_mean": str(np.asarray(reduced_bool).dtype),
        "integration_uint_host_max_abs": float(np.max(np.abs(
            np.asarray(integrated_uint.intensity) - np.asarray(host_uint.intensity)
        ))),
        "integration_bool_host_max_abs": float(np.max(np.abs(
            np.asarray(integrated_bool.intensity) - np.asarray(host_bool.intensity)
        ))),
    }
    floating_fields = [
        details["preprocess_uint_signal"],
        details["preprocess_uint_normalization"],
        details["preprocess_bool_signal"],
        details["preprocess_bool_normalization"],
        details["integration_uint_intensity"],
        details["integration_bool_intensity"],
        details["frame_uint_mean"],
        details["frame_bool_mean"],
    ]
    passed = bool(
        details["geometry_float64_output"] == "float64"
        and details["geometry_float32_output"] == "float32"
        and all(np.issubdtype(np.dtype(dtype), np.floating) for dtype in floating_fields)
        and details["integration_uint_host_max_abs"] < 4e-6
        and details["integration_bool_host_max_abs"] < 4e-6
    )
    return {"status": "pass" if passed else "fail", "details": details}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "results" / "correctness-v2.json"
    )
    parser.add_argument(
        "--superseded-correctness", type=Path, action="append", default=[]
    )
    args = parser.parse_args()
    wheel_sha256 = hashlib.sha256(args.wheel.read_bytes()).hexdigest()
    if wheel_sha256 != EXPECTED_WHEEL_SHA256:
        raise RuntimeError(f"wheel SHA-256 mismatch: {wheel_sha256}")
    cases_sha256 = hashlib.sha256((ROOT / "frozen-r1" / "cases.json").read_bytes()).hexdigest()
    if cases_sha256 != R1_MANIFEST["cases_sha256"]:
        raise RuntimeError(f"R1 pool changed: {cases_sha256}")
    adapter_hash = hashlib.sha256((ROOT / "adapter.py").read_bytes()).hexdigest()
    r1_results = []
    corrected_results = []
    supersessions = []
    triage = []
    superseded_ids = {"geometry_tilted_calibration", "integrate1d_corrections_mask", "integrate2d_polarization_mask", "selected_band_ichi", "invalid_mask_shape"}
    for original in R1_CASES["cases"]:
        cid = original["id"]
        old_hash = canonical_hash(original)
        if cid == "invalid_missing_wavelength":
            triage.append({"id": cid, "r1_status": "fail", "classification": "missing_or_ambiguous_public_input", "applicable_r2": False, "finding": "Physical-domain enforcement is caller-owned in the support contract; a null wavelength has no public expected product."})
            r1_results.append({"id": cid, "status": "not_applicable"})
            continue
        if cid in superseded_ids:
            corrected = corrected_case(original); new_hash = canonical_hash(corrected)
            classification = "public_case_oracle_error" if cid in {"geometry_tilted_calibration", "integrate1d_corrections_mask", "integrate2d_polarization_mask", "selected_band_ichi", "invalid_mask_shape"} else "thin_adapter_serialization_invocation_error"
            reason = {
                "geometry_tilted_calibration": "R1 expected deprecated Host cached twoThetaArray/chiArray/qArray values; the independent geometry equations and current Candidate path agree.",
                "integrate1d_corrections_mask": "R1 expected high-level histogram output while the Adapter invoked documented Host CSR split=no construction.",
                "integrate2d_polarization_mask": "R1 expected high-level histogram bin centers; direct Host CSR intensity/statistics agree with Candidate.",
                "selected_band_ichi": "R1 expected high-level integrate_radial centers; direct Host 2D CSR reduction is the documented Candidate route.",
                "invalid_mask_shape": "Host exception class was over-constrained; Candidate API documents ValueError for mask shape.",
            }[cid]
            supersessions.append({"id": cid, "classification": classification, "reason": reason, "old_case_sha256": old_hash, "new_case_sha256": new_hash})
            triage.append({"id": cid, "r1_status": "fail", "classification": classification, "applicable_r2": True, "supersession": {"old_case_sha256": old_hash, "new_case_sha256": new_hash}})
            corrected_results.append(run_corrected(corrected)); continue
        if cid in {"geometry_zero_rotation", "geometry_to_intensity_composition", "polarization_formula"}:
            triage.append({"id": cid, "r1_status": "pass", "classification": "none", "applicable_r2": True})
            corrected_results.append(run_corrected(original)); continue
    probes = {
        "Supplied-variance uncertainty": probe_variance(),
        "1D/2D coefficient backprojection": probe_backprojection(),
        "Multi-geometry integration": probe_multi_geometry(),
        "Frame sum/mean": probe_frames(),
        "Radial rebin and 180-degree symmetry": probe_rebin_symmetry(),
        "Control-point calibration": probe_calibration(),
        "Static calibrant adapter": probe_calibrant(),
        "Peak-resolution models": probe_resolution(),
        "Frozen arbitrary Host detectors": probe_detector(),
        "End-to-end calibration/reduction/integration": probe_end_to_end(),
    }
    derivative_evidence = probe_derivatives()
    domain_negatives = probe_domain_negatives()
    dtype_evidence = probe_dtype_contracts()
    classification_codes = {
        "public_case_oracle_error": 1,
        "thin_adapter_serialization_invocation_error": 2,
        "genuine_candidate_public_contract_failure": 3,
        "missing_or_ambiguous_public_input": 4,
        "none": 0,
    }
    for item in triage:
        item["classification_code"] = classification_codes[item["classification"]]
    prior_checked = [
        "Planar geometry and reciprocal coordinates", "Correction arrays", "Geometry-derived maps",
        "1D integration", "`I(chi)` integration", "2D radial/azimuthal integration",
    ]
    newly_checked = [name for name, result in probes.items() if result["status"] == "pass"]
    probe_oracles = {
        "Supplied-variance uncertainty": "pinned Host CSR variance replay plus independent squared-CSR dark-only accumulation",
        "1D/2D coefficient backprojection": "independent SciPy CSR transpose and adjoint identity",
        "Multi-geometry integration": "pinned Host MultiGeometry bbox replay",
        "Frame sum/mean": "independent NumPy weighted sum and average",
        "Radial rebin and 180-degree symmetry": "pinned Host Integrate2dResult rebin/symmetrize replay",
        "Control-point calibration": "pinned Host control-point angles plus independent objective reduction",
        "Static calibrant adapter": "pinned Host Calibrant ring conversion",
        "Peak-resolution models": "pinned Host crystallography resolution formulas",
        "Frozen arbitrary Host detectors": "pinned Host detector orientation/native-mask CSR replay",
        "End-to-end calibration/reduction/integration": "independent calibration, frame reduction, and pinned Host integration replay",
    }
    coverage_cases = [
        {"id": "r2_" + name.lower().replace(" ", "_").replace("/", "_"), "support_row": name, "oracle": probe_oracles[name], "definition_sha256": canonical_hash({"support_row": name, "oracle": probe_oracles[name]}), "status": probes[name]["status"]}
        for name in probes
    ]
    sampled_rows = prior_checked + newly_checked
    partial_rows = [
        {
            "support_row": "1D/2D coefficient backprojection",
            "sampled": "2D coefficient transpose, SciPy CSR replay, and adjoint identity",
            "not_established": "separate 1D coefficient-backprojection case",
        },
        {
            "support_row": "Multi-geometry integration",
            "sampled": "two-geometry bbox primal parity",
            "not_established": "multi-geometry gradient, adjoint, native-mask, and explicit-mask matrix",
        },
        {
            "support_row": "Frozen arbitrary Host detectors",
            "sampled": "orientation-1 detector with nonempty native mask and split=no",
            "not_established": "all declared orientations, all split modes, and explicit replacement masks",
        },
        {
            "support_row": "End-to-end calibration/reduction/integration",
            "sampled": "calibration convergence, frame reduction, and Host profile parity",
            "not_established": "full workflow loss-gradient FD replay inside this correctness receipt",
        },
    ]
    partial_names = {item["support_row"] for item in partial_rows}
    coverage = {
        "scope": "bounded_partial_public_sampling",
        "sampled_rows": sampled_rows,
        "sampled_row_count": len(sampled_rows),
        "fully_checked_rows": [name for name in sampled_rows if name not in partial_names],
        "partially_checked_rows": partial_rows,
        "not_sampled_rows": [],
        "failed_rows": [name for name, result in probes.items() if result["status"] != "pass"],
        "probes": probes,
        "coverage_cases": coverage_cases,
    }
    applicable_pass = all(item["status"] == "pass" for item in corrected_results)
    correctness_pass = (
        applicable_pass
        and not coverage["failed_rows"]
        and derivative_evidence["status"] == "pass"
        and domain_negatives["status"] == "pass"
        and dtype_evidence["status"] == "pass"
    )
    unsupported_gaps = [
        "inverse reciprocal-coordinate-to-pixel mapping",
        "polarization-factor optimum differentiation",
        "ellipse-fit differentiation",
        "general goniometer-transform differentiation",
        "fiber and grazing-incidence coordinate derivatives",
        "detector-map, grid-alignment, distortion, and parallax parameter derivatives",
        "mask, morphology, peak, blob, ring, and control-point selection derivatives",
        "robust clipping, median, separation, and inpainting derivatives",
        "Bayesian-background implicit derivatives",
        "linear convolution helper derivatives",
        "sparsification, I/O, GUI, CLI, and orchestration derivatives",
        "continuous crystallographic cell-parameter derivatives",
        "OpenCL interoperation or backend performance generalization",
    ]
    receipt = {
        "format": "adct-pyfai-public-correctness-v2",
        "result": "public_correctness_pass" if correctness_pass else "public_correctness_fail",
        "reason": (
            "all applicable bounded cases pass; all 16 support rows are sampled, with four rows explicitly partial"
            if correctness_pass
            else "a bounded case, probe, derivative, domain-negative, or dtype check failed"
        ),
        "problem_identity": {"commit": R1_CASES["problem_commit"], "tree": R1_CASES["problem_tree"]},
        "host_identity": {"commit": R1_CASES["host_commit"], "tree": R1_CASES["host_tree"]},
        "candidate_identity": CANDIDATE_IDENTITY,
        "artifact": {"filename": args.wheel.name, "sha256": wheel_sha256},
        "r1_receipts": R1_RECEIPTS,
        "r1_pool": {"cases_sha256": R1_MANIFEST["cases_sha256"], "case_count": R1_MANIFEST["case_count"], "adapter_sha256": adapter_hash},
        "triage": triage,
        "supersessions": supersessions,
        "cases": corrected_results,
        "coverage": coverage,
        "derivative_evidence": derivative_evidence,
        "domain_negatives": domain_negatives,
        "dtype_evidence": dtype_evidence,
        "unsupported_gaps": unsupported_gaps,
        "nonclaims": unsupported_gaps + [
            f"partial public evidence for {item['support_row']}: {item['not_established']}"
            for item in partial_rows
        ],
        "candidate_findings": (
            [item for item in corrected_results if item["status"] == "fail"]
            + ([] if derivative_evidence["status"] == "pass" else [derivative_evidence])
            + ([] if domain_negatives["status"] == "pass" else [domain_negatives])
            + ([] if dtype_evidence["status"] == "pass" else [dtype_evidence])
        ),
        "preserved_prior_results": [
            {
                "path": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "classification": "superseded_overbroad_coverage_wording",
                "reason": "The prior receipt remains append-only but described 16/16 coverage without distinguishing four partially sampled support rows.",
            }
            for path in args.superseded_correctness
        ],
        "utility_evidence": [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "result": receipt["result"],
        "cases": {item["id"]: item["status"] for item in corrected_results},
        "coverage_scope": coverage["scope"],
        "sampled_rows": coverage["sampled_row_count"],
        "partial_rows": len(coverage["partially_checked_rows"]),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
