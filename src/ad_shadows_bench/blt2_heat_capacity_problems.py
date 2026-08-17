"""Host-owned fixtures and analytic companions for ADBC-BLT2-04 and -05.

The arrays are constructed, deterministic problem data.  This module defines no
acceptance windows, FD scan, timing path, or measured constant.  BoltzTraP2 is
the only scientific host imported; no candidate package is named or reachable.
"""

from __future__ import annotations

import numpy as np

import BoltzTraP2.bandlib as bandlib
from BoltzTraP2.fd import dFDde
from BoltzTraP2.units import BOLTZMANN, BOLTZMANN_SI


FIXTURE_STATUS = "proposed_requires_owner_review"
DTYPE_STATUS = "proposed_float64_requires_owner_review"

# Proposed asymmetric BLT2-04 controls.  The grid remains uniform as calc_cv
# requires, but neither it nor the DOS is symmetric about mu.  This makes an
# energy-axis reversal a discrete, observable ordering error.  The identity is
# proposed for owner review and is not definition-frozen by this implementation.
ENERGY_GRID_04 = (np.arange(9, dtype=np.float64) - 5.0) / 1024.0
DOS_04 = np.array([1.0, 2.0, 4.0, 7.0, 11.0, 8.0, 5.0, 3.0, 2.0])
TEMPERATURE_04 = 256.0
CHEMICAL_POTENTIAL_04 = 1.0 / 4096.0
DOSWEIGHT = 2.0

ERANGE_05 = (-1.0 / 256.0, 1.0 / 256.0)
N_BINS_05 = 4
ENERGY_SAMPLES_05 = np.array([
    -1.0 / 256.0,
    -3.0 / 1024.0,
    -1.0 / 512.0,
    -1.0 / 1024.0,
    0.0,
    1.0 / 1024.0,
    1.0 / 512.0,
    3.0 / 1024.0,
    1.0 / 256.0,
])
SAMPLE_WEIGHTS_05 = np.array([1.0, 0.5, 1.5, 2.0, 0.75,
                              1.25, 2.5, 1.75, 0.25])
TEMPERATURE_05 = 256.0
CHEMICAL_POTENTIAL_05 = 0.0


def fixture_04() -> dict:
    return {
        "epsilon": ENERGY_GRID_04.copy(),
        "dos": DOS_04.copy(),
        "temperature": TEMPERATURE_04,
        "mu": CHEMICAL_POTENTIAL_04,
        "dosweight": DOSWEIGHT,
        "epsilon_units": "Hartree (BoltzTraP2 host convention)",
        "temperature_units": "K",
        "heat_capacity_units": "J / (unit cell K)",
        "axis_order": "energy-grid order",
        "fixture_status": FIXTURE_STATUS,
        "dtype_status": DTYPE_STATUS,
    }


def host_heat_capacity(dos: np.ndarray, fixture: dict) -> float:
    values = bandlib.calc_cv(
        fixture["epsilon"], np.asarray(dos, dtype=np.float64),
        np.asarray([fixture["mu"]], dtype=np.float64),
        np.asarray([fixture["temperature"]], dtype=np.float64),
        dosweight=float(fixture["dosweight"]),
    )
    return float(np.asarray(values, dtype=np.float64)[0, 0])


def independent_heat_capacity_weights(fixture: dict) -> np.ndarray:
    """Algebraic ``a`` in ``C_v(g) = a.T @ g`` for frozen controls.

    The Fermi kernel is a fixed host convention because epsilon, T, and mu are
    controls rather than differentiation variables.  The assembly here is
    independent of ``bandlib.calc_cv`` and never calls a candidate derivative.
    """
    epsilon = np.asarray(fixture["epsilon"], dtype=np.float64)
    kbt = BOLTZMANN * float(fixture["temperature"])
    de = epsilon[1] - epsilon[0]
    kernel = dFDde(epsilon, float(fixture["mu"]), kbt)
    return (-BOLTZMANN_SI * float(fixture["dosweight"]) * kernel
            * (epsilon - float(fixture["mu"])) ** 2 / kbt * de)


def fixture_05() -> dict:
    edges = np.linspace(ERANGE_05[0], ERANGE_05[1], N_BINS_05 + 1)
    return {
        "energy_samples": ENERGY_SAMPLES_05.copy(),
        "sample_weights": SAMPLE_WEIGHTS_05.copy(),
        "erange": ERANGE_05,
        "n_bins": N_BINS_05,
        "bin_edges": edges,
        "epsilon": 0.5 * (edges[:-1] + edges[1:]),
        "temperature": TEMPERATURE_05,
        "mu": CHEMICAL_POTENTIAL_05,
        "dosweight": DOSWEIGHT,
        "epsilon_units": "Hartree (BoltzTraP2 host convention)",
        "temperature_units": "K",
        "heat_capacity_units": "J / (unit cell K)",
        "bin_policy": "left-closed/right-open, final bin closed",
        "axis_order": "rows=bins, columns=original sample order",
        "fixture_status": FIXTURE_STATUS,
        "dtype_status": DTYPE_STATUS,
    }


def host_dos_histogram(sample_weights: np.ndarray, fixture: dict) -> np.ndarray:
    values = bandlib.DOS(
        np.asarray(fixture["energy_samples"], dtype=np.float64).reshape(-1, 1),
        erange=tuple(fixture["erange"]), npts=int(fixture["n_bins"]),
        weights=np.asarray(sample_weights, dtype=np.float64).reshape(-1, 1),
    )
    return np.asarray(values[1], dtype=np.float64)


def independent_histogram_jacobian(fixture: dict) -> np.ndarray:
    samples = np.asarray(fixture["energy_samples"], dtype=np.float64)
    edges = np.asarray(fixture["bin_edges"], dtype=np.float64)
    n_bins = int(fixture["n_bins"])
    membership = np.searchsorted(edges, samples, side="right") - 1
    membership = np.where(samples == edges[-1], n_bins - 1, membership)
    inside = (samples >= edges[0]) & (samples <= edges[-1])
    H = np.zeros((n_bins, samples.size), dtype=np.float64)
    H[membership[inside], np.flatnonzero(inside)] = 1.0
    de = edges[1] - edges[0]
    return H / float(samples.size) / de


def host_composed_heat_capacity(sample_weights: np.ndarray,
                                fixture: dict) -> float:
    dos = host_dos_histogram(sample_weights, fixture)
    return host_heat_capacity(dos, fixture)


def independent_composed_gradient(fixture: dict) -> np.ndarray:
    histogram_jacobian = independent_histogram_jacobian(fixture)
    downstream = independent_heat_capacity_weights(fixture)
    return histogram_jacobian.T @ downstream
