"""Capability: interplanar spacings and their Jacobian with respect to the cell.

Used by ADBC-PMG-03. Declared here rather than in `adapters/interface.py` for the
same reason as its sibling capability modules: that file is shared and read-only
for problem agents, and the integrator's 2026-08-16 convention gives each new
capability its own `adapters/capabilities_<pkg>_<topic>.py` plus
`adapters/candidates/<pkg>_ad_<topic>.py`.

THE DIFFERENTIATION VARIABLE IS THE FREE ENTRIES OF THE CELL MATRIX

Six of them, for the matrix pymatgen's `Lattice.from_parameters` returns. The
restriction is a WELL-POSEDNESS requirement, not a convenience, and the problem
measures it rather than arguing it: d_hkl depends on the cell only through its
metric, so it is exactly invariant under a rigid rotation, and a Jacobian over all
nine entries has exactly three null singular values. A nine-parameter refinement is
rank deficient. `jacobian_all_entries` exists so gate G0(iii) can measure that
gauge; no scoring gate uses it.

THE FLAT-VECTOR SCATTER LIVES INSIDE THE DIFFERENTIATED FUNCTION

Required by the fair contract's "same parameter coordinate" clause. If the problem
differentiated with respect to the whole matrix and projected afterwards, the AD
arm and the finite-difference arm would be differentiating in two different
coordinates while both reported a six-column Jacobian.

FORWARD MODE IS THE RIGHT MODE HERE, AND SAYING SO IS PART OF THE CONTRACT

The output dimension is the reflection count and the input dimension is six, so
reverse mode costs the wrong one of the two. The problem exists to measure a regime
where AD's usual parameter-count argument does not apply; using reverse mode would
hand it an artificial handicap on top of the real one, and the measurement would
then be of the implementation choice rather than of the regime.

WHAT IS DELIBERATELY NOT IN THIS CAPABILITY

Bragg's law. The conversion from spacing to peak position is a per-reflection
analytic scalar that the problem applies IDENTICALLY to all three arms, outside
every arm, so it cannot favour one. Putting it inside would hide a piece of shared
physics in one arm's implementation.

Everything crossing this boundary is numpy or a python float -- no jax array, no
tracer, no framework object.
"""

from __future__ import annotations

from typing import Any, Protocol, Sequence

import numpy as np


class InterplanarSpacingJacobianCapability(Protocol):
    """d_hkl over a reflection list, and its Jacobian w.r.t. the free cell entries."""

    name: str
    version: str

    def prepare(self, reflections: Sequence[tuple], free_entries: Sequence[tuple]) -> Any:
        """Reflection list and free-entry index list -> an opaque state.

        Runs once, outside every timed region. `free_entries` is a sequence of
        (row, column) index pairs into the 3x3 cell matrix; the problem supplies it
        because which entries are free is a property of the host's cell convention,
        not of the candidate.
        """

    def spacings(self, state: Any, matrix: np.ndarray) -> np.ndarray:
        """d for every reflection, shape (n_reflections,), angstrom, float64."""

    def jacobian(self, state: Any, matrix: np.ndarray) -> np.ndarray:
        """dd/d(free entries), shape (n_reflections, n_free), float64.

        Row order is the reflection order given to `prepare`; column order is the
        free-entry order given to `prepare`. Both are part of the shared scientific
        product the fair contract requires all three arms to agree on.
        """

    def jacobian_all_entries(self, state: Any, matrix: np.ndarray) -> np.ndarray:
        """dd/d(all nine matrix entries), shape (n_reflections, 9), float64.

        For gate G0(iii) only: it lets the problem MEASURE the three-dimensional
        rotation gauge instead of asserting it. Never used by a scoring gate.
        """
