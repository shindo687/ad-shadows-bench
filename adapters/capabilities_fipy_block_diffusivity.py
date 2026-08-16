"""Capability protocol: steady linear diffusion from an N-block diffusivity (used by ADBC-FIPY-01).

Charter section 3's interface-neutrality clause, made mechanical, in the layout
the integrator set on 2026-08-16: one file per capability topic, next to the two
pilot capabilities in `adapters/interface.py`, with the candidate implementation
in `adapters/candidates/fipy_ad_block_diffusivity.py`.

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


class BlockDiffusivitySolveCapability(Protocol):
    """Steady linear diffusion solved from an N-block diffusivity, differentiated.

    Used by ADBC-FIPY-01. The host owns the mesh, the discretisation constants
    and the observation set; a candidate owns only how it propagates
    derivatives through the solve.

    The differentiation variable is the N-vector of BLOCK parameters, not the
    per-cell field: the whole point of the problem is that N is the swept axis,
    so N has to be what the candidate is handed. The block expansion therefore
    happens INSIDE the differentiated function, on the candidate's side, for the
    same reason the quspin capability puts its affine chain rule inside -- the
    fair contract's "same parameter coordinate" clause is about where the
    derivative is taken, not about whether the arithmetic agrees afterwards.
    """

    name: str
    version: str

    def prepare(self, constants: dict) -> Any:
        """Host-built mesh constants -> opaque candidate state. Untimed."""

    def solution(self, state: Any, params: np.ndarray, n_blocks: int) -> np.ndarray:
        """Solution field for an N-block diffusivity. Shape (n_cells,)."""

    def objective(self, state: Any, params: np.ndarray, n_blocks: int,
                  obs_index: np.ndarray, obs_values: np.ndarray) -> float:
        """Half the summed squared misfit at the observation cells. Scalar."""

    def objective_gradient(self, state: Any, params: np.ndarray, n_blocks: int,
                           obs_index: np.ndarray, obs_values: np.ndarray) -> np.ndarray:
        """d(objective)/d(params) in ONE reverse pass. Shape (n_blocks,)."""

    def gradient_cost_structure(self, state: Any, params: np.ndarray, n_blocks: int,
                                obs_index: np.ndarray,
                                obs_values: np.ndarray) -> dict:
        """Machine-independent structural cost of ONE gradient at this N.

        The scorable product of ADBC-FIPY-01 is a scaling exponent, and the
        construction contract's section 4a calls that tier "a machine-independent
        structural property". A wall clock is by definition not one: it carries
        the machine's contention, which this repo has already measured itself
        being wrong about once. So the exponent is scored on a structural count
        and wall clock is kept as corroboration.

        Returns at least `flops` -- the compiled gradient program's operation
        count -- and reports it as unavailable with a reason rather than
        estimating it from anything, because a fabricated structural count is
        worse than a missing one.
        """

    def jvp(self, state: Any, params: np.ndarray, n_blocks: int,
            tangent: np.ndarray) -> np.ndarray:
        """Forward-mode J @ tangent on the solution map. Shape (n_cells,)."""

    def vjp(self, state: Any, params: np.ndarray, n_blocks: int,
            cotangent: np.ndarray) -> np.ndarray:
        """Reverse-mode J^T @ cotangent on the solution map. Shape (n_blocks,).

        Separate from `objective_gradient` because gate G1 is the adjoint
        dot-product identity, which needs the two modes exposed individually.
        An implementation that only ever forms the gradient of a scalar can hide
        a transpose error that cancels; this pair cannot.
        """
