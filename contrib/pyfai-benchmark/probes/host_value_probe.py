#!/usr/bin/env python3
"""Candidate-independent pyFAI 2026.5.0 public-family value probes.

The script prints strict JSON to stdout.  It never imports or inspects a
Candidate package.  A representative host-call failure is evidence for more
investigation, not evidence that a family is permanently non-differentiable.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import platform
import sys
from typing import Any, Callable

import numpy
import pyFAI


SHAPE = (8, 10)
PIXEL1 = 100e-6
PIXEL2 = 120e-6
WAVELENGTH = 1.0e-10


def _array_summary(value: Any) -> dict[str, Any]:
    if value is None:
        return {"kind": "none"}
    array = numpy.asarray(value)
    numeric = numpy.asarray(array, dtype=numpy.float64)
    finite = bool(numpy.isfinite(numeric).all())
    return {
        "dtype": str(array.dtype),
        "finite": finite,
        "max": float(numeric.max()) if numeric.size and finite else None,
        "min": float(numeric.min()) if numeric.size and finite else None,
        "sha256_float64_c": hashlib.sha256(
            numpy.ascontiguousarray(numeric).tobytes()
        ).hexdigest(),
        "shape": list(array.shape),
        "sum": float(numeric.sum()) if finite else None,
    }


def _summaries(*values: Any) -> list[dict[str, Any]]:
    return [_array_summary(value) for value in values]


def _detector():
    from pyFAI.detectors import Detector

    return Detector(
        pixel1=PIXEL1,
        pixel2=PIXEL2,
        max_shape=SHAPE,
        orientation=1,
    )


def _geometry():
    from pyFAI.geometry import Geometry

    return Geometry(
        dist=0.2,
        poni1=0.00041,
        poni2=0.00063,
        rot1=0.01,
        rot2=-0.015,
        rot3=0.004,
        detector=_detector(),
        wavelength=WAVELENGTH,
    )


def _image() -> numpy.ndarray:
    slow, fast = numpy.indices(SHAPE, dtype=numpy.float64)
    return 2.0 + 0.3 * slow + 0.2 * fast + numpy.exp(
        -((slow - 3.0) ** 2 + (fast - 5.0) ** 2) / 3.0
    )


def _calibrant():
    from pyFAI.crystallography.calibrant import Calibrant

    return Calibrant(dspacing=[3.2, 2.3, 1.8, 1.4], wavelength=WAVELENGTH)


def probe_detector_regular_positions() -> Any:
    d1 = numpy.array([0.0, 1.5, 4.0, 7.0])
    d2 = numpy.array([0.0, 2.0, 6.5, 9.0])
    return _summaries(
        *_detector().calc_cartesian_positions(d1, d2, center=True, use_cython=False)
    )


def probe_detector_distortion_lookup() -> Any:
    detector = _detector()
    detector.set_dx(numpy.zeros((SHAPE[0] + 1, SHAPE[1] + 1)))
    detector.set_dy(numpy.zeros((SHAPE[0] + 1, SHAPE[1] + 1)))
    d1 = numpy.array([0.25, 3.5, 6.75])
    d2 = numpy.array([0.25, 4.5, 8.75])
    return _summaries(
        *detector.calc_cartesian_positions(d1, d2, center=True, use_cython=False)
    )


def probe_detector_mask_topology() -> Any:
    from pyFAI.detectors import Pilatus100k

    detector = Pilatus100k()
    return _summaries(detector.calc_mask())


def probe_geometry_center_fields() -> Any:
    geometry = _geometry()
    return {
        unit: _array_summary(geometry.center_array(SHAPE, unit=unit, scale=False))
        for unit in ("2th_rad", "chi_rad", "q_nm^-1", "r_m", "d*2_nm^-2")
    }


def probe_geometry_corner_delta() -> Any:
    geometry = _geometry()
    return {
        "corner": _array_summary(
            geometry.corner_array(SHAPE, unit="2th_rad", use_cython=False, scale=False)
        ),
        "delta": _array_summary(
            geometry.delta_array(SHAPE, unit="2th_rad", scale=False)
        ),
    }


def probe_geometry_corrections() -> Any:
    geometry = _geometry()
    return {
        "polarization": _array_summary(
            geometry.polarization(SHAPE, factor=0.83, axis_offset=0.07)
        ),
        "solid_angle": _array_summary(
            geometry.solidAngleArray(SHAPE, order=3, absolute=True)
        ),
        "transmission": _array_summary(geometry.calc_transmission(0.91, SHAPE)),
    }


def probe_geometry_reconstruction() -> Any:
    geometry = _geometry()
    radial = numpy.linspace(0.0, float(geometry.qArray(SHAPE).max()), 12)
    intensity = 1.0 + 0.2 * radial
    return _summaries(
        geometry.calcfrom1d(
            radial,
            intensity,
            SHAPE,
            dim1_unit="q_nm^-1",
            mask=None,
            correctSolidAngle=False,
        )
    )


def probe_unit_numeric_transforms() -> Any:
    from pyFAI import units

    x = numpy.array([0.001, 0.002, 0.003])
    y = numpy.array([0.002, -0.001, 0.0005])
    z = numpy.array([0.2, 0.21, 0.19])
    return {
        "chi": _array_summary(units.eq_chi(x, y, z, WAVELENGTH)),
        "q": _array_summary(units.eq_q(x, y, z, WAVELENGTH)),
        "q_sample": _summaries(
            *units.q_sample(
                x,
                y,
                z,
                WAVELENGTH,
                incident_angle=0.01,
                tilt_angle=0.02,
                sample_orientation=1,
            )
        ),
        "two_theta": _array_summary(units.eq_2th(x, y, z, WAVELENGTH)),
    }


def probe_unit_registry_parse() -> Any:
    from pyFAI import units

    unit = units.to_unit("q_nm^-1")
    return {"name": unit.name, "scale": float(unit.scale), "space": unit.space}


def probe_parallax_sensor() -> Any:
    from pyFAI.parallax import Parallax, ThinSensor

    sensor = ThinSensor(thickness=450e-6, mu=5000.0)
    incidence = numpy.array([0.15, 0.4, 0.7, 0.95])
    displacement = numpy.array(
        [sensor.measure_displacement_integrate(angle) for angle in numpy.arcsin(incidence)]
    )
    parallax = Parallax(sensor=sensor)
    return {
        "sensor_displacement": _array_summary(displacement),
        "parallax_corrected": _array_summary(parallax.correct(incidence, 0.2)),
    }


def probe_calibrant_bragg() -> Any:
    calibrant = _calibrant()
    return {
        "max_wavelength": float(calibrant.get_max_wavelength()),
        "two_theta": _array_summary(calibrant.get_2th()),
    }


def probe_cell_dspacing() -> Any:
    from pyFAI.crystallography.cell import Cell

    cell = Cell(a=5.1, b=5.4, c=5.8, alpha=88.0, beta=93.0, gamma=91.0)
    return {
        "d111": float(cell.d((1, 1, 1))),
        "volume": float(cell.volume),
    }


def probe_resolution_profiles() -> Any:
    from pyFAI.crystallography.resolution import Caglioti, Chernyshov, Langford

    tth = numpy.array([0.1, 0.3, 0.6])
    return {
        "caglioti": _array_summary(Caglioti(0.01, 0.002, 0.003).fwhm(tth)),
        "chernyshov": _array_summary(Chernyshov(0.01, 0.002, 0.003).fwhm(tth)),
        "langford": _array_summary(Langford(0.01, 0.002, 0.003, 0.004).fwhm(tth)),
    }


def _refinement():
    from pyFAI.geometryRefinement import GeometryRefinement

    d1 = numpy.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    d2 = numpy.array([1.5, 3.0, 4.5, 6.0, 7.5, 8.5])
    rings = numpy.array([0, 0, 1, 1, 2, 2], dtype=numpy.int64)
    data = numpy.column_stack((d1, d2, rings))
    return GeometryRefinement(
        data=data,
        calibrant=_calibrant(),
        dist=0.2,
        poni1=0.00041,
        poni2=0.00063,
        rot1=0.01,
        rot2=-0.015,
        rot3=0.0,
        detector=_detector(),
        wavelength=WAVELENGTH,
    ), d1, d2, rings


def probe_geometry_refinement_residuals() -> Any:
    refinement, d1, d2, rings = _refinement()
    param = numpy.array([0.2, 0.00041, 0.00063, 0.01, -0.015, 0.0])
    residual = refinement.residu1(param, d1, d2, rings)
    return {
        "chi2": float(refinement.residu2(param, d1, d2, rings)),
        "residual": _array_summary(residual),
    }


def probe_geometry_refinement_optimizers() -> Any:
    refinement, _, _, _ = _refinement()
    return {
        "chi2_at_initial": float(refinement.chi2()),
        "confidence_signature": str(inspect.signature(refinement.confidence)),
        "refine2_signature": str(inspect.signature(refinement.refine2)),
    }


def probe_goniometer_transform() -> Any:
    from pyFAI.goniometer import GeometryTransformation

    transform = GeometryTransformation(
        "dist0 + dist1 * pos",
        "poni10 + poni11 * pos",
        "poni20 + poni21 * pos",
        "rot10 + rot11 * pos",
        "rot20 + rot21 * pos",
        "0.0",
        param_names=(
            "dist0",
            "dist1",
            "poni10",
            "poni11",
            "poni20",
            "poni21",
            "rot10",
            "rot11",
            "rot20",
            "rot21",
        ),
        pos_names=("pos",),
    )
    parameters = numpy.array([0.2, 0.01, 0.0004, 1e-5, 0.0006, -2e-5, 0.01, 0.001, -0.015, 0.002])
    return _array_summary(transform(parameters, (0.3,)))


def probe_goniometer_extended() -> Any:
    from pyFAI.goniometer import ExtendedTransformation

    transform = ExtendedTransformation(
        dist_expr="d0 + d1 * pos",
        poni1_expr="p1",
        poni2_expr="p2",
        rot1_expr="r1",
        rot2_expr="r2",
        rot3_expr="r3",
        wavelength_expr="wl",
        param_names=("d0", "d1", "p1", "p2", "r1", "r2", "r3", "wl"),
        pos_names=("pos",),
    )
    return _array_summary(
        transform((0.2, 0.01, 0.0004, 0.0006, 0.01, -0.015, 0.0, WAVELENGTH), (0.4,))
    )


def probe_preprocess_pixels() -> Any:
    from pyFAI.engines.preproc import preproc

    image = _image()
    return _array_summary(
        preproc(
            image,
            dark=numpy.full(SHAPE, 0.2),
            flat=numpy.full(SHAPE, 1.1),
            solidangle=numpy.full(SHAPE, 0.97),
            polarization=numpy.full(SHAPE, 0.93),
            absorption=numpy.full(SHAPE, 0.98),
            normalization_factor=1.7,
            apply_normalization=True,
            dtype=numpy.float64,
        )
    )


def probe_integrate1d_histogram() -> Any:
    result = _geometry().promote("AzimuthalIntegrator").integrate1d(
        _image(),
        12,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    return {"intensity": _array_summary(result.intensity), "radial": _array_summary(result.radial)}


def probe_integrate2d_histogram() -> Any:
    result = _geometry().promote("AzimuthalIntegrator").integrate2d_ng(
        _image(),
        10,
        8,
        method=("no", "histogram", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    return {
        "azimuthal": _array_summary(result.azimuthal),
        "intensity": _array_summary(result.intensity),
        "radial": _array_summary(result.radial),
    }


def probe_integration_sparse_plan() -> Any:
    result = _geometry().promote("AzimuthalIntegrator").integrate1d(
        _image(),
        12,
        method=("no", "csr", "cython"),
        unit="2th_rad",
        correctSolidAngle=False,
    )
    return {"engine": str(result.compute_engine), "intensity": _array_summary(result.intensity)}


def probe_robust_integration() -> Any:
    integrator = _geometry().promote("AzimuthalIntegrator")
    median = integrator.medfilt1d_ng(
        _image(), npt=12, method=("no", "csr", "cython"), unit="2th_rad"
    )
    clipped = integrator.sigma_clip(
        _image(), npt=12, method=("no", "csr", "cython"), unit="2th_rad", max_iter=2
    )
    return {"median": _array_summary(median.intensity), "sigma_clip": _array_summary(clipped.intensity)}


def probe_fiber_integration() -> Any:
    from pyFAI.integrator.fiber import FiberIntegrator

    integrator = FiberIntegrator(
        dist=0.2,
        poni1=0.00041,
        poni2=0.00063,
        rot1=0.01,
        rot2=-0.015,
        rot3=0.004,
        detector=_detector(),
        wavelength=WAVELENGTH,
    )
    integrator.reset_integrator(0.01, 0.02, 1)
    result = integrator.integrate_fiber(
        _image(),
        npt_ip=10,
        unit_ip="qip_nm^-1",
        npt_oop=8,
        unit_oop="qoop_nm^-1",
        method=("no", "histogram", "cython"),
        correctSolidAngle=False,
    )
    return {"integrated": _array_summary(result.integrated), "intensity": _array_summary(result.intensity)}


def probe_multigeometry() -> Any:
    from pyFAI.multi_geometry import MultiGeometry

    first = _geometry().promote("AzimuthalIntegrator")
    second = _geometry().promote("AzimuthalIntegrator")
    second.poni1 += 0.00005
    result = MultiGeometry([first, second], unit="2th_rad").integrate1d(
        [_image(), 1.1 * _image()],
        npt=12,
        correctSolidAngle=False,
        method=("no", "histogram", "cython"),
    )
    return {"intensity": _array_summary(result.intensity), "radial": _array_summary(result.radial)}


def _distortion():
    from pyFAI.distortion import Distortion

    return Distortion(
        detector=_detector(),
        shape=SHAPE,
        resize=False,
        method="csr",
        mask=numpy.zeros(SHAPE, dtype=numpy.int8),
    )


def probe_distortion_fixed_lut() -> Any:
    distortion = _distortion()
    distortion.calc_LUT(use_common=True)
    return _array_summary(distortion.correct(_image()))


def probe_distortion_topology() -> Any:
    distortion = _distortion()
    lut = distortion.calc_LUT(use_common=True)
    return {
        "lut": _summaries(*lut),
        "positions": _array_summary(distortion.calc_pos(use_cython=False)),
        "size": _array_summary(distortion.calc_size(use_cython=False)),
    }


def probe_result_algebra() -> Any:
    result2d = _geometry().promote("AzimuthalIntegrator").integrate2d_ng(
        _image(), 10, 8, method=("no", "histogram", "cython"), unit="2th_rad"
    )
    result1d = result2d.rebin1d()
    renormalized = result1d.renormalize(2.0)
    unioned = result1d.union(result1d)
    return {
        "rebin": _array_summary(result1d.intensity),
        "renormalized": _array_summary(renormalized.intensity),
        "union": _array_summary(unioned.intensity),
    }


def probe_sparse_frame() -> Any:
    from pyFAI.containers import SparseFrame

    frame = SparseFrame(
        numpy.array([1, 5, 9], dtype=numpy.int32),
        numpy.array([2.0, 3.0, 4.0], dtype=numpy.float32),
    )
    return {"index": _array_summary(frame.index), "intensity": _array_summary(frame.intensity)}


def probe_average_linear_stack() -> Any:
    from pyFAI.average import average_dark

    return _array_summary(average_dark([_image(), 1.1 * _image()], center_method="mean"))


def probe_average_robust_stack() -> Any:
    from pyFAI.average import average_dark

    return _array_summary(
        average_dark([_image(), 1.1 * _image(), 0.9 * _image()], center_method="median")
    )


def probe_profile_metrics() -> Any:
    from pyFAI.utils.mathutil import chi_square, rwp

    position = numpy.array([0.1, 0.2, 0.3, 0.4])
    observed = numpy.array([1.0, 1.7, 2.2, 2.9])
    reference = numpy.array([1.1, 1.6, 2.4, 2.8])
    standard_deviation = numpy.full(4, 0.1)
    return {
        "chi_square": float(
            chi_square(
                (position, observed, standard_deviation),
                (position, reference, standard_deviation),
            )
        ),
        "rwp": float(rwp((position, observed), (position, reference))),
    }


def probe_math_filters() -> Any:
    from pyFAI.utils.mathutil import gaussian, shift_fft

    return {
        "gaussian": _array_summary(gaussian(9, 1.3)),
        "shift_fft": _array_summary(shift_fft(_image(), (0.25, -0.4))),
    }


def probe_peak_selection() -> Any:
    from pyFAI.massif import Massif

    image = _image()
    massif = Massif(image)
    mask = numpy.ones(SHAPE, dtype=numpy.int8)
    numpy.random.seed(20260825)
    peaks = massif.peaks_from_area(mask, keep=8, dmin=1.0, seed=[(3, 5)])
    return _array_summary(peaks)


def probe_opencl_capability() -> Any:
    import pyopencl  # type: ignore[import-not-found]

    return {"module_version": getattr(pyopencl, "VERSION_TEXT", "unknown")}


def probe_extended_detector() -> Any:
    from pyFAI.detectors import Pilatus100k

    detector = Pilatus100k()
    d1 = numpy.array([0.0, 10.0, 100.0])
    d2 = numpy.array([0.0, 25.0, 400.0])
    return _summaries(*detector.calc_cartesian_positions(d1, d2, center=True))


def probe_calibrant_synthetic_pattern() -> Any:
    return _summaries(*_calibrant().fake_xrpdp(nbpt=128, tth_range=(0.0, 35.0)))


def probe_polarization_guess() -> Any:
    integrator = _geometry().promote("AzimuthalIntegrator")
    return {"factor": float(integrator.guess_polarization(_image(), npt_rad=10, npt_azim=8))}


PROBES: tuple[tuple[str, Callable[[], Any]], ...] = (
    ("probe_detector_regular_positions", probe_detector_regular_positions),
    ("probe_detector_distortion_lookup", probe_detector_distortion_lookup),
    ("probe_detector_mask_topology", probe_detector_mask_topology),
    ("probe_geometry_center_fields", probe_geometry_center_fields),
    ("probe_geometry_corner_delta", probe_geometry_corner_delta),
    ("probe_geometry_corrections", probe_geometry_corrections),
    ("probe_geometry_reconstruction", probe_geometry_reconstruction),
    ("probe_unit_numeric_transforms", probe_unit_numeric_transforms),
    ("probe_unit_registry_parse", probe_unit_registry_parse),
    ("probe_parallax_sensor", probe_parallax_sensor),
    ("probe_calibrant_bragg", probe_calibrant_bragg),
    ("probe_cell_dspacing", probe_cell_dspacing),
    ("probe_resolution_profiles", probe_resolution_profiles),
    ("probe_geometry_refinement_residuals", probe_geometry_refinement_residuals),
    ("probe_geometry_refinement_optimizers", probe_geometry_refinement_optimizers),
    ("probe_goniometer_transform", probe_goniometer_transform),
    ("probe_goniometer_extended", probe_goniometer_extended),
    ("probe_preprocess_pixels", probe_preprocess_pixels),
    ("probe_integrate1d_histogram", probe_integrate1d_histogram),
    ("probe_integrate2d_histogram", probe_integrate2d_histogram),
    ("probe_integration_sparse_plan", probe_integration_sparse_plan),
    ("probe_robust_integration", probe_robust_integration),
    ("probe_fiber_integration", probe_fiber_integration),
    ("probe_multigeometry", probe_multigeometry),
    ("probe_distortion_fixed_lut", probe_distortion_fixed_lut),
    ("probe_distortion_topology", probe_distortion_topology),
    ("probe_result_algebra", probe_result_algebra),
    ("probe_sparse_frame", probe_sparse_frame),
    ("probe_average_linear_stack", probe_average_linear_stack),
    ("probe_average_robust_stack", probe_average_robust_stack),
    ("probe_profile_metrics", probe_profile_metrics),
    ("probe_math_filters", probe_math_filters),
    ("probe_peak_selection", probe_peak_selection),
    ("probe_opencl_capability", probe_opencl_capability),
    ("probe_extended_detector", probe_extended_detector),
    ("probe_calibrant_synthetic_pattern", probe_calibrant_synthetic_pattern),
    ("probe_polarization_guess", probe_polarization_guess),
)


def main() -> int:
    rows: list[dict[str, Any]] = []
    for probe_id, function in PROBES:
        try:
            observation = function()
        except Exception as error:  # Probe failures are evidence, not verdicts.
            rows.append(
                {
                    "error_message": str(error),
                    "error_type": type(error).__name__,
                    "probe_id": probe_id,
                    "status": "observed_error",
                }
            )
        else:
            rows.append(
                {
                    "observation": observation,
                    "probe_id": probe_id,
                    "status": "value_observed",
                }
            )
    document = {
        "environment": {
            "numpy_version": numpy.__version__,
            "platform": platform.platform(),
            "pyfai_version": pyFAI.version,
            "python_version": sys.version.split()[0],
        },
        "family_probes": rows,
        "host_commit": "21e00b81a8240fc1236432794d7f82d5fa005345",
        "host_tree": "80de95ae77da660f46685035a84cf2856150e866",
        "schema_version": "adct-pyfai-host-value-probes-v2",
    }
    print(
        json.dumps(
            document,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
