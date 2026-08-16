"""Capability: derived elastic moduli and their Jacobians w.r.t. the Voigt stiffness.

Used by ADBC-PMG-02. Declared here rather than in `adapters/interface.py` for the
same reason as its sibling capability modules: that file is shared and read-only
for problem agents, and the integrator's 2026-08-16 convention gives each new
capability its own `adapters/capabilities_<pkg>_<topic>.py` plus
`adapters/candidates/<pkg>_ad_<topic>.py`.

THE DIFFERENTIATION VARIABLE IS THE 36 UNCONSTRAINED VOIGT ENTRIES

Not the 21 independent components of a symmetric tensor, and that is settled by
measurement rather than by convention. A stiffness tensor is physically symmetric,
so whether "the partial derivative with respect to C_ij alone" means anything
depends on whether the host symmetrises an asymmetric input on the way in. The
package's own CI test file asserts that pymatgen does; the problem's gate G0(ii)
measures that it does NOT, on pymatgen 2026.5.4. All three arms therefore
differentiate the same mathematical object, and an implementation of this
capability that quietly symmetrised here would make the AD arm answer a different
question from the finite-difference arm while both looked plausible.

A CONSEQUENCE WORTH DECLARING: THE JACOBIANS ARE NOT ALL SYMMETRIC

The shear branch uses an upper-triangular sum, so d(g_vrh)/dC and d(y_mod)/dC are
measurably asymmetric while the bulk ones are symmetric to machine precision. That
is not a defect -- an unconstrained partial derivative may be asymmetric, and its
symmetric projection is a different and also meaningful object. The problem grades
the unconstrained form on all three arms and reports the projection descriptively.

`name` IS A STRING, AND `api_surface` EXISTS FOR A REASON

The problem grades eight moduli and the fair contract needs all of them to travel
the same path, so one method taking a name beats eight methods. `api_surface`
reports which of those names are REGISTERED package entries and which are helper
functions living inside an entry's module: pmg-ad's README states that its API
surface is the entry list and that there is no claim outside it, so a benchmark
must not silently promote a helper into a claim.

Everything crossing this boundary is numpy or a python float -- no jax array, no
tracer, no framework object.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class ElasticModuliJacobianCapability(Protocol):
    """Voigt-Reuss-Hill moduli, the anisotropy index, and their Jacobians."""

    name: str
    version: str

    def prepare(self) -> Any:
        """Build the differentiated callables once, outside every timed region.

        Takes no host data: unlike the other two capabilities in this batch there
        is no setup that depends on the configuration -- the whole input is the
        6x6 matrix handed to each call.
        """

    def value(self, state: Any, name: str, c_voigt: np.ndarray) -> float:
        """Forward value of one modulus.

        UNITS ARE NOT UNIFORM ACROSS `name`, by the host's design: `y_mod` comes
        back in PASCALS while every sibling is in GPa, and the anisotropy index is
        dimensionless. The capability reproduces the host rather than tidying it,
        so the problem's windows are declared per quantity.
        """

    def jacobian(self, state: Any, name: str, c_voigt: np.ndarray) -> np.ndarray:
        """d(modulus)/dC over the 36 unconstrained Voigt entries. Shape (6, 6)."""

    def compliance(self, state: Any, c_voigt: np.ndarray) -> np.ndarray:
        """The Voigt-notation compliance matrix, shape (6, 6), 1/GPa.

        Value only. Its derivative is a four-index object and grading that is a
        different problem; the capability does not pretend otherwise by offering a
        Jacobian it would then have to reshape into something misleading.
        """

    def api_surface(self, state: Any) -> dict:
        """Which graded names are registered entries and which are helpers.

        Load-bearing for what the snapshot may claim, not decoration: a gate
        result on a helper is reported outside the package's own claim rather
        than as a defect against it.
        """
