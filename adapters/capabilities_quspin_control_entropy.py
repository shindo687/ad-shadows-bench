"""Capabilities: piecewise-constant pulse control, and ground-state entanglement.

Used by ADBC-QUSPIN-02 and ADBC-QUSPIN-03. Declared here rather than in
`adapters/interface.py` for the reason the sibling capability modules give: that
file is shared and read-only for problem agents, and the integrator's 2026-08-16
convention gives each new capability its own `adapters/capabilities_<pkg>_<topic>.py`
plus `adapters/candidates/<pkg>_ad_<topic>.py`.

TWO CAPABILITIES IN ONE MODULE, BECAUSE ONE ADAPTER FILE SERVES BOTH

They share a host, a version stamp and an operator convention, and nothing else:
QUSPIN-02 differentiates P control amplitudes through a chain of propagators,
QUSPIN-03 differentiates one scalar through an eigendecomposition, a partial trace
and a logarithm. They are separate Protocols because a candidate may well implement
one and not the other, and `registry.available()` has to be able to say so.

WHAT THESE TWO PROBLEMS ADD TO THE INTERFACE-NEUTRALITY STORY

The existing `ScalarCouplingSpectrumCapability` hands over host operator matrices
and asks for an eigenvalue derivative. These two go further in opposite directions
and it is worth saying which is which:

  * `PulseControlGradientCapability` fixes the differentiation variable as a VECTOR
    whose length the problem chooses at call time. `prepare` therefore may not bake
    P in -- the scaling gate calls `gradient` with seven different lengths against
    one prepared state, and an adapter that specialised on the first length would
    be timing recompilation instead of differentiation.

  * `GroundStateEntanglementCapability` names a TRUNCATION THRESHOLD in `prepare`.
    That is unusual for a capability and it is deliberate: the half-chain Schmidt
    spectrum here has most of its weight numerically at zero, so "the entropy" is
    only defined once the threshold is, and the threshold is part of the shared
    scientific product rather than an implementation detail. Both arms use the same
    one, and the problem measures whether the choice moves the answer.

Nothing crossing either boundary may be a framework object: host-built numpy in,
numpy or python floats out. That is the only operational test of neutrality that
does not depend on good intentions.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np

PULSE_CONTROL_CAPABILITY = "pulse_control_gradient"
GROUND_STATE_ENTANGLEMENT_CAPABILITY = "ground_state_entanglement"


class PulseControlGradientCapability(Protocol):
    """Infidelity of a piecewise-constant control pulse, and its gradient in u.

    Used by ADBC-QUSPIN-02. The host owns the drift, the control operator and both
    endpoint states; a candidate owns only how it differentiates the composed
    propagator chain.

    The differentiation variable is the CONTROL VECTOR u and the slice map
    H_p = drift + u_p*control is applied INSIDE the differentiated function. That is
    required by the fair contract's same-parameter-coordinate clause: if the problem
    differentiated with respect to the slice Hamiltonians and converted outside, the
    AD arm and the finite-difference arm would be working in two different
    coordinates even though the arithmetic would agree.
    """

    #: Stable identifier of the candidate implementation, e.g. "quspin-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, drift: np.ndarray, control: np.ndarray,
                init_state: np.ndarray, target_state: np.ndarray) -> Any:
        """Host-built constant matrices and endpoint states -> opaque candidate state.

        Run once, outside every timed region. MUST NOT bake in the number of time
        slices: the scaling gate reuses one prepared state across P = 4 .. 256.
        """

    def infidelity(self, state: Any, u: np.ndarray, dt: float) -> float:
        """1 - |<target| U_P ... U_1 |init>|^2 for the control vector u. Scalar."""

    def gradient(self, state: Any, u: np.ndarray, dt: float) -> np.ndarray:
        """d(infidelity)/du. Shape (len(u),), float64 -- one component per time slice.

        The whole point of the problem is that this comes back in ONE reverse pass
        whatever len(u) is; the scaling gate measures the cost of this call against
        the cost of `infidelity` and fits the exponent.
        """


class GroundStateEntanglementCapability(Protocol):
    """Half-chain entanglement entropy of a ground state, and its derivative.

    Used by ADBC-QUSPIN-03. The host owns the operator matrices and the subsystem
    split; the Hamiltonian family is H(h) = sum_k theta_k(h) M_k with the map
    h -> theta supplied as plain affine coefficients, so the chain rule lives inside
    the differentiated function on the candidate's side -- same argument, and the
    same (offset, slope) encoding, as `ScalarCouplingSpectrumCapability`.
    """

    name: str
    version: str

    def prepare(self, operators: np.ndarray, dA: int, dB: int,
                truncation_eps: float) -> Any:
        """Host operator stack (n_ops, Ns, Ns), subsystem dimensions, threshold -> state.

        Run once, outside every timed region. `truncation_eps` is part of the shared
        product definition rather than a candidate setting: see this module's header.
        """

    def entropy(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                h: float) -> float:
        """S_A(h) = -sum_i p_i ln p_i over the retained Schmidt weights. Undivided.

        Undivided by the subsystem site count -- the host's own default divides, and
        the problem re-measures that factor rather than trusting either docstring.
        """

    def d_entropy(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                  h: float) -> float:
        """dS_A/dh through the candidate's differentiated eigendecomposition.

        MAY LEGITIMATELY BE NON-FINITE, and callers must not treat that as an error
        to be swallowed. This problem's swept grid contains a point where the host
        spectrum is exactly degenerate, where an eigenvector-carrying reverse rule
        has no well-defined value; the problem grades what is measured there.
        """

    def d_schmidt_sum(self, state: Any, offsets: np.ndarray, slopes: np.ndarray,
                      h: float) -> float:
        """d/dh of the SUM of the reduced density matrix's eigenvalues.

        Separate from `d_entropy` because it is what the oracle-free invariant gate
        needs: the weights sum to one identically, so this is exactly zero, and it
        reaches every Schmidt mode INCLUDING the ones the truncation removes from
        the entropy entirely. A candidate whose rule breaks on those is invisible to
        `d_entropy` alone.
        """


#: Methods outside these Protocols -- `reduced_density_matrix`, `schmidt_spectrum`,
#: `entropy_vector_route`, `d_entropy_vector_route`, `d_entropy_bad_mask` -- are
#: DESCRIPTIVE cross-route and hazard-reproduction checks named in the problem
#: spec's D items. Not part of either capability, for the same reason as the
#: sibling modules: a second candidate must be able to satisfy the capability
#: without implementing this problem's diagnostics.
