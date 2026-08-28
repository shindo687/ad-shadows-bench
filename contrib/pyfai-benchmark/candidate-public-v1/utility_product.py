"""Candidate-free construction of the paired pyFAI utility product."""

from __future__ import annotations

import math

import numpy as np
from pyFAI.detectors import Detector
from pyFAI.integrator.azimuthal import AzimuthalIntegrator


CASES = {
    "pixels-64-p4": {"shape": [64, 64], "bins": 128, "parameters": 4},
    "pixels-128-p4": {"shape": [128, 128], "bins": 256, "parameters": 4},
    "pixels-256-p4": {"shape": [256, 256], "bins": 512, "parameters": 4},
    "params-128-p1": {"shape": [128, 128], "bins": 256, "parameters": 1},
    "params-128-p8": {"shape": [128, 128], "bins": 256, "parameters": 8},
    "params-128-p16": {"shape": [128, 128], "bins": 256, "parameters": 16},
}
FD_STEPS = [1.0e-2, 3.0e-3, 1.0e-3, 3.0e-4, 1.0e-4, 3.0e-5, 1.0e-5]
WARMUPS = 2
REPETITIONS = 7


def build_integrator(case_id: str):
    case = CASES[case_id]
    rows, cols = case["shape"]
    shape = (rows, cols)
    detector = Detector(pixel1=1.0e-4, pixel2=1.2e-4, max_shape=shape)
    integrator = AzimuthalIntegrator(
        0.205,
        rows * 1.0e-4 * 0.48,
        cols * 1.2e-4 * 0.52,
        0.008,
        -0.011,
        0.003,
        detector=detector,
        wavelength=1.0e-10,
    )
    return case, shape, integrator


def build_host_engine(case_id: str):
    case, shape, integrator = build_integrator(case_id)
    mask = np.zeros(shape, dtype=bool)
    engine = integrator.setup_sparse_integrator(
        shape=shape,
        npt=int(case["bins"]),
        mask=mask,
        pos0_range=None,
        pos1_range=None,
        unit="q_nm^-1",
        split="bbox",
        algo="CSR",
        empty=0.0,
        scale=True,
    )
    return case, shape, integrator, engine


def build_host_product(case_id: str):
    case, shape, integrator, engine = build_host_engine(case_id)
    rows, cols = shape
    parameters = case["parameters"]
    rng = np.random.default_rng(20260828 + rows + parameters)
    slow, fast = np.meshgrid(
        np.linspace(-1.0, 1.0, rows),
        np.linspace(-1.0, 1.0, cols),
        indexing="ij",
    )
    image = (
        50.0
        + 120.0 * np.exp(-((slow + 0.22) / 0.17) ** 2)
        + 85.0 * np.exp(-((fast - 0.31) / 0.21) ** 2)
        + rng.normal(0.0, 0.8, shape)
    ).astype(np.float64)
    basis = []
    for index in range(parameters):
        sx = index % 4 + 1
        sy = index // 4 + 1
        field = np.cos(sx * math.pi * fast / 2.0) * np.cos(
            sy * math.pi * slow / 2.0
        )
        basis.append(field / float(np.sqrt(np.mean(field * field))))
    basis = np.asarray(basis, dtype=np.float64)
    base_flat = 1.0 + 0.03 * fast * fast + 0.02 * slow * slow
    truth = np.linspace(0.015, -0.012, parameters, dtype=np.float64)
    origin = np.linspace(-0.006, 0.004, parameters, dtype=np.float64)

    def flat(coefficients):
        return base_flat * np.exp(np.tensordot(coefficients, basis, axes=1))

    target = np.asarray(
        engine.integrate(image.copy(), flat=flat(truth).copy()).intensity,
        dtype=np.float64,
    )
    weights = np.linspace(0.7, 1.3, target.size, dtype=np.float64)

    def loss(coefficients):
        profile = engine.integrate(
            image.copy(), flat=flat(np.asarray(coefficients)).copy()
        ).intensity
        return float(np.mean(((np.asarray(profile) - target) * weights) ** 2))

    return {
        "case": case,
        "shape": shape,
        "integrator": integrator,
        "engine": engine,
        "image": image,
        "basis": basis,
        "base_flat": base_flat,
        "origin": origin,
        "target": target,
        "weights": weights,
        "loss": loss,
        "nnz": int(np.asarray(engine.lut[0]).size),
    }
