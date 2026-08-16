"""Capability protocol: the derivative of a converged Picard fixed point (used by ADBC-FIPY-02).

Charter section 3's interface-neutrality clause, made mechanical, in the layout
the integrator set on 2026-08-16: one file per capability topic, next to the two
pilot capabilities in `adapters/interface.py`, with the candidate implementation
in `adapters/candidates/fipy_ad_fixed_point.py`.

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


class FixedPointDerivativeCapability(Protocol):
    """Derivative of a converged Picard/Newton fixed point w.r.t. a coefficient field.

    Used by ADBC-FIPY-02. `n_iterations` is part of the signature because the
    problem's scorable product is how the gradient's MEMORY behaves as the
    iteration count grows; a capability that hid the iteration count could not
    express the question.
    """

    name: str
    version: str

    def prepare(self, constants: dict) -> Any:
        """Host-built mesh constants -> opaque candidate state. Untimed."""

    def solution(self, state: Any, theta: np.ndarray, n_iterations: int) -> np.ndarray:
        """Converged solution field. Shape (n_cells,)."""

    def weighted_gradient(self, state: Any, theta: np.ndarray, weights: np.ndarray,
                          n_iterations: int) -> np.ndarray:
        """d/dtheta of <weights, solution>. Shape (n_cells,)."""

    def gradient_memory_bytes(self, state: Any, theta: np.ndarray,
                              weights: np.ndarray, n_iterations: int) -> dict:
        """Bytes the reverse pass must keep alive. See the problem spec section 6.

        Returns at least `reverse_tape_bytes` (the residuals the candidate's
        framework stores for the backward pass) and `compiled_temp_bytes` (what
        the compiler reserves). Both are structural, machine-independent counts;
        neither is a wall-clock measurement.
        """
