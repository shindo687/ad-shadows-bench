"""Capability protocol: boundary-flux sensitivity to every mesh vertex (used by ADBC-FIPY-03).

Charter section 3's interface-neutrality clause, made mechanical, in the layout
the integrator set on 2026-08-16: one file per capability topic, next to the two
pilot capabilities in `adapters/interface.py`, with the candidate implementation
in `adapters/candidates/fipy_ad_vertex_shape.py`.

WHAT A CAPABILITY IS, AND WHAT IT IS DELIBERATELY NOT. A capability is stated in
terms of host-owned inputs and host-owned outputs: host-built arrays in, plain
numpy out. It is NOT "hand the candidate an objective and let it differentiate
however it likes" -- that would let two candidates answer two different questions
and still both pass. The differentiation variable, the coordinate it is taken in,
and the shape and axis order of the answer are fixed here, because they are part
of the scientific product the fair contract requires every arm to share.

A capability is also NOT allowed to accept a framework object (a jax array, a
torch tensor, a tracer). Everything crossing this boundary is numpy or a python
float, so a candidate built on a different AD framework can implement the same
capability without the boundary changing shape -- the only operational test of
neutrality that does not depend on good intentions.

`prepare` is separate from the derivative calls because every fipy problem has a
host-side setup cost that is constant in the differentiation variable. Folding it
into the derivative call would put it inside the timed region for one arm and
outside it for another, and the fair contract's "same scientific product" clause
would then be measuring setup rather than differentiation. `prepare` runs once,
outside every timed region, for every arm.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class VertexShapeSensitivityCapability(Protocol):
    """Sensitivity of a boundary-flux objective to every mesh vertex coordinate.

    Used by ADBC-FIPY-03. The differentiation variable is the flattened vertex
    coordinate array (2, n_vertices) -- ALL vertices, not only the boundary ones.
    That is forced by the gate rather than chosen: the exact invariant is that a
    RIGID TRANSLATION of the whole mesh changes nothing, and translating only the
    boundary vertices is not a rigid translation, it is a shear. The product the
    problem reports is still the boundary rows.
    """

    name: str
    version: str

    def prepare(self, constants: dict) -> Any:
        """Host-built topology and problem constants -> opaque state. Untimed."""

    def objective(self, state: Any, vertex_coords: np.ndarray) -> float:
        """Outlet flux through the frozen outlet face set. Scalar."""

    def objective_gradient(self, state: Any, vertex_coords: np.ndarray) -> np.ndarray:
        """d(objective)/d(vertex coords), all coordinates at once. Shape (2, nv)."""

    def geometry_admissibility(self, state: Any, vertex_coords: np.ndarray) -> dict:
        """Face-normal norms, face areas and cell volumes at this shape.

        Gate G3 is a property of the PERTURBATION PATH, not of the base shape, so
        this is called at every point the finite-difference arm visits rather
        than once at the start.
        """
