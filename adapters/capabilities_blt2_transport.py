"""Capabilities for the BoltzTraP2 transport problems, ADBC-BLT2-02 and -03.

A sibling of `interface.py`, not a replacement for it. `interface.py` holds the
capabilities the pilot problems declared; this module holds the two the transport
problems needed, in a package-scoped file so parallel agents can add capabilities
without contending for one shared module. The rule it follows is `interface.py`'s,
verbatim, because that rule is the whole of charter section 3's neutrality clause:

    Host-built arrays in, plain numpy or python floats out. Never a framework
    object across the boundary -- no jax array, no torch tensor, no tracer. A
    candidate built on a different AD framework must be able to implement the same
    capability without the boundary changing shape, which is the only operational
    test of neutrality that does not depend on good intentions.

And, also from `interface.py`, the reason `prepare` is separate from the derivative
calls: both problems have a host-side setup cost that is constant in the
differentiation variable (energy grids, transport DOS, bin incidence matrices).
Folding it into a derivative call would put it inside the timed region for one arm
and outside it for another, and the fair contract's "same scientific product"
clause would then be measuring setup rather than differentiation. `prepare` runs
once, outside every timed region, for every arm.

WHAT A CAPABILITY HERE DELIBERATELY DOES NOT DO

It does not hand a candidate an objective and let it differentiate however it
likes. The differentiation variable, its coordinate, and the shape and axis order
of the answer are fixed here, because they are part of the scientific product the
fair contract requires every arm to share. Two candidates answering two different
questions must not both be able to pass.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class TransportChemicalPotentialCapability(Protocol):
    """Power factor and its mu-derivatives through the host's Onsager chain.

    Used by ADBC-BLT2-02. The host owns the energy grid, the density of states and
    the transport DOS; a candidate owns only how it differentiates the assembled
    power factor with respect to the chemical potential.

    The differentiation variable is mu in Hartree, and that is not the candidate's
    choice: the problem grades against a closed-form Fermi-integral oracle built on
    the same injected parameters, and that oracle is a function of mu.

    A NOTE THE PROBLEM MEASURED AND EVERY IMPLEMENTER SHOULD READ. The host's Fermi
    kernel is truncated, so the integration window moves with mu and the exact
    derivative of the continuum integral carries a Leibniz boundary term that an AD
    implementation standing on one branch of a `where` cannot see. An implementation
    of this capability is expected to return the derivative of the function as the
    host codes it -- the window-frozen one -- and ADBC-BLT2-02's gate G3c is
    declared against exactly that. The gap to the continuum derivative is a property
    of the host's kernel; the problem measures it separately rather than charging it
    to any candidate.
    """

    #: Stable identifier of the candidate implementation, e.g. "blt2-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, epsilon: np.ndarray, dos: np.ndarray, sigma: np.ndarray,
                temperature: float, vuc: float, dosweight: float) -> Any:
        """Host-built transport arrays -> an opaque candidate-side state.

        Run once, outside every timed region. The returned object is opaque to the
        problem: only the adapter that produced it may interpret it.
        """

    def seebeck(self, state: Any, mu: float) -> float:
        """S_xx(mu) in V/K."""

    def conductivity(self, state: Any, mu: float) -> float:
        """sigma_xx(mu) in the host's own output units, S/(m*s).

        The host's `uniform_tau` path returns sigma divided by the relaxation time;
        the capability keeps the host's convention rather than inventing one, and
        the problem spec's section 3 says why that makes the absolute magnitude a
        unit choice rather than a physical claim.
        """

    def power_factor(self, state: Any, mu: float) -> float:
        """PF_xx = S_xx^2 sigma_xx."""

    def d_power_factor(self, state: Any, mu: float) -> float:
        """d(PF_xx)/d(mu)."""

    def d2_power_factor(self, state: Any, mu: float) -> float:
        """d2(PF_xx)/d(mu)2, which the problem's shared Newton loop needs.

        Part of the capability rather than an extra, because the fair contract makes
        all three optimisation routes share one iteration rule: a candidate that
        could not supply the second order would force a different loop and stop
        being comparable.
        """


class ScatteringModelFitCapability(Protocol):
    """Transport products and their derivatives w.r.t. a scattering model's parameters.

    Used by ADBC-BLT2-03. theta = (p, log lambda0) parameterises the mean free path
    lambda_n = exp(log lambda0) * ((E_n - e_ref + delta_reg)/e_scale)^p. The map from
    theta to lambda lives INSIDE the differentiated function on the candidate's side,
    as the fair contract's "same parameter coordinate" clause requires: doing that
    chain rule outside would have the two arms differentiating in two different
    coordinates.

    `d_products` is separate from `misfit_gradient` because the problem's two
    strongest gates need it. dS/d(log lambda0) is exactly zero and
    dlog(sigma)/d(log lambda0) is exactly one, for reasons that survive any
    discretisation; those identities live in the PRODUCTS and are invisible once the
    products have been contracted into a scalar misfit.
    """

    name: str
    version: str

    def prepare(self, eband: np.ndarray, vvband: np.ndarray, erange: tuple,
                npts: int, mur: np.ndarray, temperatures: np.ndarray, vuc: float,
                dosweight: float, e_ref: float, delta_reg: float,
                e_scale: float) -> Any:
        """Host-built band data and grids -> an opaque candidate-side state.

        Run once, outside every timed region.
        """

    def products(self, state: Any, theta: np.ndarray):
        """(S_xx, log sigma_xx), each shape (nT, nmu), float64."""

    def d_products(self, state: Any, theta: np.ndarray):
        """(dS/dtheta, dlog(sigma)/dtheta), each shape (nT, nmu, 2), float64."""

    def misfit_gradient(self, state: Any, theta: np.ndarray,
                        seebeck_data: np.ndarray, log_sigma_data: np.ndarray,
                        s_scale: float) -> np.ndarray:
        """Gradient of the problem's frozen misfit. Shape (2,), float64."""

    def misfit_hessian(self, state: Any, theta: np.ndarray,
                       seebeck_data: np.ndarray, log_sigma_data: np.ndarray,
                       s_scale: float) -> np.ndarray:
        """Hessian of the same misfit. Shape (2, 2). Descriptive record only."""

    def crta_products(self, state: Any, log_tau0: float):
        """The constant-relaxation-time control's (S_xx, log sigma_xx).

        Part of the capability rather than the problem, because the control has to
        run through the SAME chain as the model it is a control for; assembling it
        problem-side would compare a candidate's chain against the benchmark's.
        """
