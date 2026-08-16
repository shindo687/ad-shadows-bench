"""Capability: gradient of a scalar collective variable w.r.t. an atomic coordinate array.

Used by ADBC-MDA-01. Declared here rather than in `adapters/interface.py` because
that module is shared and read-only for problem agents; the integrator's 2026-08-16
convention puts a new capability's Protocol in `adapters/capabilities_<pkg>_<topic>.py`
and its candidate implementations in `adapters/candidates/<pkg>_ad_<topic>.py`, so
parallel agents never contend for one file. The boundary rules below are the ones
`interface.py` already states, restated because they are the contract, not decoration.

WHAT THIS CAPABILITY IS, AND WHAT IT IS DELIBERATELY NOT

It is stated in terms of host-owned inputs and host-owned outputs: host-built numpy
arrays in, plain numpy out. It is NOT "hand the candidate a collective variable and
let it differentiate however it likes" -- that would let two candidates answer two
different questions and both pass. The differentiation variable (the full (N,3)
coordinate array), the coordinate it is taken in (Cartesian, the host's own axis
order), and the shape of the answer are fixed here, because they are part of the
scientific product the fair contract requires all three arms to share.

Nothing crossing this boundary may be a framework object -- no jax array, no torch
tensor, no tracer. A candidate built on a different AD framework must be able to
implement this without the boundary changing shape, which is the only test of
neutrality that does not rest on good intentions.

THE EVALUATION POINT IS THE HOST'S, NOT THE CANDIDATE'S

ADBC-MDA-01's host stores coordinates in float32 and has no bare-array route, so the
only point it can be probed at is a float32-quantised one. The problem passes that
point to every arm; a candidate that silently re-quantised or de-quantised on its
side of this boundary would break the fair contract's same-parameter-coordinate
clause. Quantisation is the problem's business (`mda_fixture.to_float32_roundtrip`),
never the adapter's.

WHY `prepare` IS SEPARATE FROM THE GRADIENT CALL

The masses are constant in the differentiation variable, and a candidate may want to
trace or compile against them once. Folding that into the gradient call would put
setup inside the timed region for one arm and outside it for another, and the fair
contract's same-scientific-product clause would then be measuring setup. `prepare`
runs once, outside every timed region, for every arm.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class CoordinateGradientCapability(Protocol):
    """Value and gradient of a mass-weighted collective variable over atom positions."""

    #: Stable identifier of the candidate implementation, e.g. "mda-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, masses: np.ndarray) -> Any:
        """Host-built masses, shape (N,) float64 -> an opaque candidate-side state.

        Run once, outside every timed region. The returned object is opaque to the
        problem: only the adapter may interpret it.
        """

    def value(self, state: Any, coords: np.ndarray) -> float:
        """The collective variable at one (N,3) coordinate array. Python float."""

    def gradient(self, state: Any, coords: np.ndarray) -> np.ndarray:
        """d(CV)/d(coords) at that array. Shape (N,3), float64, host axis order."""


#: Methods outside the Protocol are DESCRIPTIVE cross-route checks named in the
#: problem spec's D items (`moment_of_inertia_route`, `gradient_jit`). They are
#: deliberately not part of the capability: a second candidate must be able to
#: implement the capability without owning the same set of entries, and a
#: cross-route check only one package can answer is evidence, never a gate.
CAPABILITY_NAME = "coordinate_gradient"
