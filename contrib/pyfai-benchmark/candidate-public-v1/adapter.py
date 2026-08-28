"""Thin post-freeze adapter for the pyfai_ad public surface.

The adapter only deserializes frozen case data, constructs the pinned Host
integrator required by the Candidate builders, and calls documented exports.
It contains no expected-value computation or output repair.
"""

from __future__ import annotations

import numpy as np
from pyFAI.detectors import Detector
from pyFAI.integrator.azimuthal import AzimuthalIntegrator

import pyfai_ad


def _array(record):
    return np.asarray(record["values"], dtype=np.dtype(record["dtype"]))


def _integrator(config):
    detector = Detector(
        pixel1=config["pixel1"],
        pixel2=config["pixel2"],
        max_shape=tuple(config["shape"]),
    )
    return AzimuthalIntegrator(
        config["dist"],
        config["poni1"],
        config["poni2"],
        config.get("rot1", 0.0),
        config.get("rot2", 0.0),
        config.get("rot3", 0.0),
        detector=detector,
        wavelength=config.get("wavelength"),
    )


def _parameters(config):
    return np.asarray([
        config["dist"], config["poni1"], config["poni2"],
        config.get("rot1", 0.0), config.get("rot2", 0.0),
        config.get("rot3", 0.0), config.get("wavelength"),
    ], dtype=np.float64)


def _result(result):
    fields = {}
    for public_name, source_name in (
        ("radial", "radial"),
        ("intensity", "intensity"),
        ("signal", "signal"),
        ("normalization", "normalization"),
        ("count", "count"),
        ("azimuthal", "azimuthal"),
        ("variance", "variance"),
        ("sem", "sem"),
        ("std", "std"),
    ):
        value = getattr(result, source_name, None)
        if value is not None:
            value = np.asarray(value)
            fields[public_name] = {
                "dtype": str(value.dtype),
                "shape": list(value.shape),
                "values": value.tolist(),
            }
    return fields


def _pack(value):
    value = np.asarray(value)
    return {"dtype": str(value.dtype), "shape": list(value.shape), "values": value.tolist()}


def run_case(case):
    """Call the Candidate entry selected by a frozen case definition."""
    op = case["operation"]
    config = case["config"]
    inputs = case["inputs"]
    if op == "geometry_centers":
        coords = pyfai_ad.planar_coordinates(
            tuple(config["shape"]), config["pixel1"], config["pixel2"], _parameters(config)
        )
        out = {"two_theta_rad": coords.two_theta, "chi_rad": coords.chi, "q_nm^-1": coords.q}
        if "solid_angle" in case["expected"]:
            out["solid_angle"] = pyfai_ad.solid_angle_map(coords.cos_incidence)
        return {name: _pack(value) for name, value in out.items()}
    if op == "polarization_array":
        coords = pyfai_ad.planar_coordinates(
            tuple(config["shape"]), config["pixel1"], config["pixel2"], _parameters(config)
        )
        return {"host": _pack(pyfai_ad.polarization_map(
            coords.two_theta, coords.chi, inputs["factor"], inputs["axis_offset"]
        ))}
    if op in {"integrate1d", "integrate2d", "integrate_radial", "compose_q_then_integrate1d"}:
        ai = _integrator(config)
        mask = None
        if "mask" in inputs:
            mask = _array(inputs["mask"]).astype(bool)
        split = inputs.get("split", "no")
        if op in {"integrate1d", "compose_q_then_integrate1d"}:
            operator, _ = pyfai_ad.from_pyfai_1d(
                ai, tuple(config["shape"]), inputs["npt"], unit=inputs["unit"],
                mask=mask, split=split,
            )
        elif op == "integrate2d":
            operator, _ = pyfai_ad.from_pyfai_2d(
                ai, tuple(config["shape"]), inputs["npt_rad"], inputs["npt_azim"],
                unit=inputs["unit"], mask=mask, split=split,
            )
        else:
            operator, _ = pyfai_ad.from_pyfai_chi(
                ai, tuple(config["shape"]), inputs["npt"],
                azimuth_range=inputs.get("azimuth_range"), radial_range=inputs.get("radial_range"),
                radial_unit=inputs["radial_unit"], unit=inputs["unit"],
                npt_rad=inputs["npt_rad"], mask=mask, split=split,
            )
        kwargs = {}
        if "dark" in inputs:
            kwargs["dark"] = _array(inputs["dark"])
        if "flat" in inputs:
            kwargs["flat"] = _array(inputs["flat"])
        if "normalization_factor" in inputs:
            kwargs["normalization_factor"] = inputs["normalization_factor"]
        if "polarization_factor" in inputs:
            coords = pyfai_ad.planar_coordinates(
                tuple(config["shape"]), config["pixel1"], config["pixel2"], _parameters(config)
            )
            kwargs["polarization"] = pyfai_ad.polarization_map(
                coords.two_theta, coords.chi, inputs["polarization_factor"]
            )
        result = operator.integrate(_array(inputs["data"]), **kwargs)
        return _result(result)
    if op == "geometry_q":
        return _pack(pyfai_ad.planar_coordinates(
            tuple(config["shape"]), config["pixel1"], config["pixel2"], _parameters(config)
        ).q)
    raise ValueError(f"unregistered frozen operation: {op}")
