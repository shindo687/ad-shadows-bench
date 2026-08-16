"""The interface-neutral capability layer.

CHARTER 3's interface-neutrality clause, made mechanical. A problem is defined on
quantities the HOST owns; the shadow-AD arm reaches whatever candidate package is
under test only through a capability declared here. Problem code imports from this
module and from `registry`; it never imports a candidate package, and it never
names one.

WHAT A CAPABILITY IS, AND WHAT IT IS DELIBERATELY NOT

A capability is stated in terms of host-owned inputs and host-owned outputs:
host-built arrays in, plain numpy out. It is NOT "hand the candidate an objective
and let it differentiate however it likes" -- that would let two candidates answer
two different questions and still both pass. The differentiation variable, the
coordinate it is taken in, and the shape and axis order of the answer are fixed
here, because they are part of the scientific product the fair contract requires
all three arms to share.

A capability is also NOT allowed to accept a framework object (a jax array, a
torch tensor, a tracer). Everything crossing this boundary is numpy or a python
float. A candidate built on a different AD framework must therefore be able to
implement the same capability without the boundary changing shape -- which is the
only operational test of neutrality that does not depend on good intentions.

WHY `prepare` IS SEPARATE FROM THE DERIVATIVE CALLS

Both problems have a host-side setup cost that is constant in the differentiation
variable (interpolation coefficients; constant operator matrices). Folding it into
the derivative call would put it inside the timed region for one arm and outside
it for another, and the fair contract's "same scientific product" clause would
then be measuring setup, not differentiation. `prepare` runs once, outside every
timed region, for every arm.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class BandDerivativeCapability(Protocol):
    """First and second derivative of an interpolated band energy w.r.t. Cartesian k.

    Used by ADBC-BLT2-01. The host owns the star structure, the lattice and the
    fitted coefficients; a candidate owns only how it differentiates the sum.

    The differentiation variable is CARTESIAN k and that is not the candidate's
    choice: the problem grades against a host analytic derivative, and once that
    oracle is switched on the variable is fixed by the host. See the problem
    spec's parameter section and gate G0, which re-measures the convention on the
    benchmark's own fixture rather than trusting this docstring.
    """

    #: Stable identifier of the candidate implementation, e.g. "blt2-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, equivalences: Any, lattvec: np.ndarray,
                coeffs: np.ndarray, band_index: int) -> Any:
        """Host-built interpolation data -> an opaque candidate-side state.

        Run once, outside every timed region. The returned object is opaque to the
        problem: only this adapter may interpret it.
        """

    def energy(self, state: Any, kcart: np.ndarray) -> float:
        """Band energy at one Cartesian k point. Scalar."""

    def gradient(self, state: Any, kcart: np.ndarray) -> np.ndarray:
        """Group velocity dE/dk_cartesian at one k point. Shape (3,), float64."""

    def hessian(self, state: Any, kcart: np.ndarray) -> np.ndarray:
        """Band curvature d2E/dk_cartesian2 at one k point. Shape (3,3), float64."""


class ScalarCouplingSpectrumCapability(Protocol):
    """Ground-state energy and its derivative w.r.t. a scalar coupling.

    Used by ADBC-QUSPIN-01. The host owns the operator matrices; the Hamiltonian
    family is H(h) = sum_k theta_k(h) M_k with the map h -> theta supplied by the
    problem as plain coefficients, so the chain rule lives INSIDE the differentiated
    function on the candidate's side. That is required by the fair contract's "same
    parameter coordinate" clause: if the problem differentiated w.r.t. theta and
    then converted outside, the AD arm and the finite-difference arm would be
    differentiating in two different coordinates.

    `theta_of_h` is given as (offset, slope) per operator: theta_k(h) = a_k + b_k*h.
    Two numbers per operator is enough for every affine coupling sweep, and being
    affine rather than a callback keeps a framework object out of the boundary.
    """

    name: str
    version: str

    def prepare(self, operators: np.ndarray) -> Any:
        """Host-built constant operator matrices, shape (n_ops, Ns, Ns) -> state.

        Run once, outside every timed region.
        """

    def ground_energy(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                      h: float) -> float:
        """Lowest eigenvalue of H(h) = sum_k (offsets[k] + slopes[k]*h) M_k."""

    def d_ground_energy(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                        h: float) -> float:
        """dE_0/dh through the candidate's differentiated eigensolver."""

    def d_spectrum_sum(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                       h: float) -> float:
        """d/dh of the SUM of all eigenvalues.

        Separate from `d_ground_energy` because it is what gate G3 needs: the trace
        identity covers every level including the exactly degenerate ones, and a
        candidate whose derivative rule breaks inside a degenerate subspace fails
        here while `d_ground_energy` alone would not notice.
        """
