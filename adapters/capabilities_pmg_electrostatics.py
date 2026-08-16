"""Capability: Ewald electrostatic energy and its force on periodic site positions.

Used by ADBC-PMG-01. Declared here rather than in `adapters/interface.py` because
that file is shared and read-only for problem agents; the integrator's 2026-08-16
convention gives each new capability its own `adapters/capabilities_<pkg>_<topic>.py`
plus `adapters/candidates/<pkg>_ad_<topic>.py`.

THE DIFFERENTIATION VARIABLE IS CARTESIAN, AND IT IS NOT THE CANDIDATE'S CHOICE

The problem grades against the host's own hand-coded analytic force, and once that
oracle is switched on the variable is fixed by the host. The package measured the
same thing on its own fixture (F = -dE/d(cartesian) agrees with host finite
differences to 1.27e-10 while -dE/d(fractional) is off by 8.98); the problem's gate
G0(ii) re-measures it on the benchmark's own configuration rather than trusting
either this docstring or the package's meta.json.

`charges` IS A CALL ARGUMENT, NOT PART OF THE PREPARED STATE

Gate G3 grades charge-scaling homogeneity, E(lambda q) = lambda^2 E(q), which is
exact because every Ewald term is bilinear in the charges. A capability that baked
the charges into `prepare` could not express that gate at all -- and that gate
covers a class of error the force comparison cannot see, since a term carrying the
wrong power of the charge still matches the analytic force at one charge set.

WHAT `prepare` OWNS AND WHY IT IS SEPARATE

The reciprocal-vector set and the real-space image set depend only on the (fixed)
cell, so they are constants of the differentiation. Building them inside the
differentiated call would put a setup cost inside the timed region for one arm and
outside it for another. `window` is an argument rather than a constant so the
problem can SCAN it: gate G0(iii) requires the frozen window to give a bit-identical
energy to a larger one, and a window chosen for speed would put a truncation error
inside arm A that no other arm carries.

Everything crossing this boundary is numpy or a python float. No jax array, no
tracer, no framework object -- which is the only operational test of neutrality
that does not depend on good intentions.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class PeriodicElectrostaticForceCapability(Protocol):
    """Ewald energy and force for a periodic point-charge lattice."""

    #: Stable identifier of the candidate implementation, e.g. "pmg-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, matrix: np.ndarray, n_sites: int, acc_factor: float,
                window: int) -> Any:
        """Host-built cell -> an opaque candidate-side state.

        Runs once, outside every timed region. The returned object is opaque to
        the problem: only this adapter may interpret it.
        """

    def energy(self, state: Any, cartesian: np.ndarray,
               charges: np.ndarray) -> float:
        """Ewald total energy in eV. Scalar."""

    def forces(self, state: Any, cartesian: np.ndarray,
               charges: np.ndarray) -> np.ndarray:
        """F = -dE/d(Cartesian), shape (n_sites, 3), eV/angstrom, float64."""

    def energy_gradient(self, state: Any, cartesian: np.ndarray,
                        charges: np.ndarray) -> np.ndarray:
        """dE/d(Cartesian) with NO sign convention applied.

        Separate from `forces` because gate G0(ii) has to compare the host's
        analytic force against three rival sign-and-coordinate conventions. Handing
        the gate the raw gradient keeps the convention choice in the problem, where
        the gate can see it, instead of inside the adapter where it would be an
        assumption.
        """

    def parameters(self, state: Any) -> dict:
        """The Ewald parameters the candidate derived: eta, rmax, gmax, and the
        sizes of the two summation sets. Plain floats and ints.

        Reported so the problem can show that arm A and the host stand on
        bit-identical splitting parameters rather than on "the same formula".
        """
