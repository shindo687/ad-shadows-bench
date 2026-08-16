"""Capability: derivatives of an optimal-superposition RMSD and of its rotation matrix.

Used by ADBC-MDA-02. Declared here rather than in `adapters/interface.py` for the
same reason as the sibling capability module: that file is shared and read-only for
problem agents, and the integrator's 2026-08-16 convention gives each new capability
its own `adapters/capabilities_<pkg>_<topic>.py` plus
`adapters/candidates/<pkg>_ad_<topic>.py`.

TWO PRODUCTS, AND ONLY ONE OF THEM HAS A REFERENCE ANYWHERE

`rmsd_gradient` has a mature analytic counterpart -- the Kearsley quaternion-fit
derivative shipped by production CV engines -- so the problem grades it against an
exact envelope identity. `rotation_jacobian` has none: no standard tool exposes an
analytic gradient of the optimal-superposition rotation. That is why the problem
grades it against exact invariants instead (R^T dR antisymmetric, R homogeneous of
degree zero in ref), and why both products are declared here as separate calls
rather than as one fused return: the snapshot has to time and grade them apart.

THE DIFFERENTIATION VARIABLE IS `ref`, AND CONF AND WEIGHTS ARE FIXED IN `prepare`

Fixed here, not left to the candidate, because it is part of the shared scientific
product. `conf` and `weights` are constant in the differentiation variable, so they
belong in `prepare` and outside every timed region; a candidate that re-uploaded
them per call would be timing data movement against another arm's arithmetic.

HOST CONVENTIONS ARE THE PROBLEM'S TO ENFORCE, NOT THE ADAPTER'S TO ASSUME

The host kernel does not centre its inputs, uses weights RAW, and divides by N
rather than by sum(w). A candidate implementing this capability must reproduce its
own host faithfully; the problem re-measures all of that on its own fixture (gate
G0(iii)) rather than trusting either side's docstring. Nothing crossing this
boundary may be a framework object.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


class SuperpositionGradientCapability(Protocol):
    """RMSD and rotation of an optimal superposition, and both of their derivatives."""

    #: Stable identifier of the candidate implementation, e.g. "mda-ad".
    name: str
    #: Version stamp of the candidate, recorded into the frozen snapshot.
    version: str

    def prepare(self, conf: np.ndarray, weights: np.ndarray) -> Any:
        """Host-built target coordinates (N,3) and raw weights (N,) -> opaque state.

        Run once, outside every timed region.
        """

    def rmsd(self, state: Any, ref: np.ndarray) -> float:
        """Superposed RMSD at one (N,3) reference array. Python float."""

    def rotation(self, state: Any, ref: np.ndarray) -> np.ndarray:
        """The optimal rotation. Shape (3,3), float64, in the host's orientation."""

    def rmsd_gradient(self, state: Any, ref: np.ndarray) -> np.ndarray:
        """d(RMSD)/d(ref), differentiating THROUGH the optimal rotation. Shape (N,3)."""

    def rotation_jacobian(self, state: Any, ref: np.ndarray) -> np.ndarray:
        """d(R)/d(ref). Shape (3,3,N,3), float64, host axis order.

        Separate from `rmsd_gradient` because it is the product with no analytic arm
        anywhere: the problem grades it by exact invariants, and a candidate whose
        rotation derivative is wrong while its RMSD derivative is right fails there
        while the scalar product alone would not notice.
        """


#: Methods outside the Protocol are DESCRIPTIVE cross-route checks named in the
#: problem spec's D items (`det_gradient_route`, `alt_convention_rmsd`, the `*_jit`
#: variants). Not part of the capability, for the same reason as the sibling module.
CAPABILITY_NAME = "superposition_gradient"
