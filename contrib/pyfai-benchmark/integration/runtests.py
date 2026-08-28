#!/usr/bin/env python3
"""Execute three Candidate-independent pyFAI scientific workflows."""

from __future__ import annotations

import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

import numpy as np

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PACKAGE_ROOT))
from common import assert_original_identity, ring_fixture, write_json  # noqa: E402


CASE_DIRS = {
    "PYFAI-WF1-powder-ring-roundtrip": "powder-ring-roundtrip",
    "PYFAI-WF2-preprocess-cake-rebin": "preprocess-cake-rebin",
    "PYFAI-WF3-bragg-parallax-calibration": "bragg-parallax-calibration",
}


def workflow_powder_ring_roundtrip() -> dict:
    geometry, integrator, calibrant = ring_fixture()
    image = calibrant.fake_calibration_image(
        integrator,
        shape=(64, 64),
        Imax=100.0,
        Imin=1.0,
        resolution=0.01,
    )
    profile = integrator.integrate1d_ng(
        image,
        64,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    reconstructed = geometry.calcfrom1d(
        profile.radial,
        profile.intensity,
        (64, 64),
        dim1_unit="2th_rad",
        correctSolidAngle=False,
    )
    replay = integrator.integrate1d_ng(
        reconstructed,
        64,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    first_ring = float(calibrant.get_2th()[0])
    peak = float(profile.radial[np.argmax(profile.intensity)])
    valid = (profile.intensity > 0) & (replay.intensity > 0)
    correlation = float(np.corrcoef(profile.intensity[valid], replay.intensity[valid])[0, 1])
    assert np.all(np.isfinite(image)) and np.all(np.isfinite(reconstructed))
    assert abs(peak - first_ring) < 0.01
    assert correlation > 0.95
    return {
        "status": "PASS",
        "workflow_id": "PYFAI-WF1-powder-ring-roundtrip",
        "first_bragg_ring_rad": first_ring,
        "integrated_peak_rad": peak,
        "peak_abs_error_rad": abs(peak - first_ring),
        "roundtrip_profile_correlation": correlation,
        "input_image_sum": float(np.sum(image)),
        "reconstructed_image_sum": float(np.sum(reconstructed)),
        "assertions": [
            "integrated peak agrees with the independent Bragg-law ring",
            "integrate1d/calcfrom1d/reintegrate profile correlation exceeds 0.95",
            "all image and profile values are finite",
        ],
        "candidate_imports": 0,
        "candidate_calls": 0,
    }


def workflow_preprocess_cake_rebin() -> dict:
    from pyFAI.detectors import Detector
    from pyFAI.engines.preproc import preproc
    from pyFAI.geometry import Geometry

    shape = (48, 64)
    detector = Detector(pixel1=2e-4, pixel2=2e-4, max_shape=shape)
    integrator = Geometry(
        dist=0.2,
        poni1=0.0048,
        poni2=0.0064,
        detector=detector,
        wavelength=1e-10,
    ).promote("AzimuthalIntegrator")
    slow, fast = np.indices(shape, dtype=np.float64)
    two_theta = integrator.center_array(shape, unit="2th_rad", scale=False)
    chi = integrator.center_array(shape, unit="chi_rad", scale=False)
    truth = 5.0 + 30.0 * np.exp(-((two_theta - 0.025) / 0.002) ** 2) * (
        1.0 + 0.25 * np.cos(2.0 * chi)
    )
    dark = 0.3 + 0.01 * slow
    flat = 1.0 + 0.05 * np.sin(fast / 7.0)
    solid_angle = np.full(shape, 0.98)
    polarization = np.full(shape, 0.95)
    absorption = np.full(shape, 0.97)
    normalization = 1.7
    raw = truth * flat * solid_angle * polarization * absorption * normalization + dark
    corrected = preproc(
        raw,
        dark=dark,
        flat=flat,
        solidangle=solid_angle,
        polarization=polarization,
        absorption=absorption,
        normalization_factor=normalization,
        apply_normalization=True,
        dtype=np.float64,
    )
    preproc_error = float(np.max(np.abs(corrected - truth)))
    cake = integrator.integrate2d_ng(
        corrected,
        32,
        36,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    rebinned = cake.rebin1d()
    direct = integrator.integrate1d_ng(
        corrected,
        32,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    rebin_error = float(np.max(np.abs(rebinned.intensity - direct.intensity)))
    correlation = float(np.corrcoef(rebinned.intensity, direct.intensity)[0, 1])
    assert preproc_error < 1e-12
    assert cake.intensity.shape == (36, 32) and np.all(np.isfinite(cake.intensity))
    assert rebin_error < 1e-5 and correlation > 0.999999
    return {
        "status": "PASS",
        "workflow_id": "PYFAI-WF2-preprocess-cake-rebin",
        "preprocess_manual_max_abs_error": preproc_error,
        "cake_shape": list(cake.intensity.shape),
        "cake_max": float(np.max(cake.intensity)),
        "rebin_vs_direct_max_abs_error": rebin_error,
        "rebin_vs_direct_correlation": correlation,
        "assertions": [
            "preprocessing equals the independent correction quotient",
            "2D cake is finite with the frozen radial/azimuthal topology",
            "cake rebin agrees with direct 1D integration",
        ],
        "candidate_imports": 0,
        "candidate_calls": 0,
    }


def workflow_bragg_parallax_calibration() -> dict:
    from pyFAI.crystallography.calibrant import Calibrant
    from pyFAI.crystallography.cell import Cell
    from pyFAI.crystallography.resolution import Caglioti
    from pyFAI.parallax import Parallax, ThinSensor

    lattice_a = 5.4
    cell = Cell.cubic(lattice_a)
    hkls = [(1, 0, 0), (1, 1, 0), (1, 1, 1)]
    dspacing = np.asarray([cell.d(hkl) for hkl in hkls])
    analytic_d = np.asarray(
        [lattice_a / np.sqrt(sum(index * index for index in hkl)) for hkl in hkls]
    )
    wavelength = 1e-10
    calibrant = Calibrant(dspacing=dspacing.tolist(), wavelength=wavelength)
    two_theta = np.asarray(calibrant.get_2th())
    analytic_two_theta = 2.0 * np.arcsin(wavelength / (2.0 * dspacing * 1e-10))
    widths = np.asarray(Caglioti(0.01, 0.002, 0.003).fwhm(two_theta))
    sensor = ThinSensor(thickness=450e-6, mu=5000.0)
    incidence = np.asarray([0.15, 0.4, 0.7, 0.95])
    displacement = np.asarray(
        [sensor.measure_displacement_integrate(angle) for angle in np.arcsin(incidence)]
    )
    corrected = np.asarray(Parallax(sensor=sensor).correct(incidence, 0.2))
    d_error = float(np.max(np.abs(dspacing - analytic_d)))
    bragg_error = float(np.max(np.abs(two_theta - analytic_two_theta)))
    volume_error = abs(float(cell.volume) - lattice_a**3)
    assert d_error < 1e-12 and bragg_error < 1e-14 and volume_error < 1e-12
    assert np.all(widths > 0.0) and np.all(np.diff(displacement) > 0.0)
    assert np.all(np.isfinite(corrected))
    return {
        "status": "PASS",
        "workflow_id": "PYFAI-WF3-bragg-parallax-calibration",
        "cell_volume_angstrom3": float(cell.volume),
        "cell_volume_abs_error": volume_error,
        "dspacing_angstrom": dspacing.tolist(),
        "dspacing_max_abs_error": d_error,
        "two_theta_rad": two_theta.tolist(),
        "bragg_max_abs_error_rad": bragg_error,
        "resolution_fwhm_rad": widths.tolist(),
        "sensor_displacement_m": displacement.tolist(),
        "parallax_correction_m": corrected.tolist(),
        "assertions": [
            "cubic-cell spacings agree with the reciprocal-metric analytic formula",
            "Bragg angles agree with independent Bragg law",
            "resolution is positive and sensor displacement is monotonic",
        ],
        "candidate_imports": 0,
        "candidate_calls": 0,
    }


def main() -> int:
    assert_original_identity()
    started = time.perf_counter()
    workflows = [
        workflow_powder_ring_roundtrip(),
        workflow_preprocess_cake_rebin(),
        workflow_bragg_parallax_calibration(),
    ]
    wall_seconds = time.perf_counter() - started
    metadata = {
        "status": "PASS",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "workflow_count": len(workflows),
        "wall_seconds": wall_seconds,
        "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    for workflow in workflows:
        target = Path(__file__).resolve().parent / CASE_DIRS[workflow["workflow_id"]]
        write_json(target / "fresh-output.json", workflow)
        write_json(target / "run-metadata.json", {**metadata, "workflow_id": workflow["workflow_id"]})
    write_json(Path(__file__).resolve().parent / "fresh-output.json", metadata)
    print(f"pyFAI integration workflows PASS: {len(workflows)}/{len(workflows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

