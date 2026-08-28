"""Candidate-neutral capability for the APBS-compatible binding-energy slice.

The boundary contains only host-owned NumPy arrays and Python scalars.  It does
not expose a PQR parser, APBS object, or AD-framework value.  The implementation
behind this protocol is intentionally a surrogate and is documented as such in
``docs/problems/adbc-apbs-01.md``.
"""

from __future__ import absolute_import

try:
    from typing import Any, Protocol
except ImportError:  # pragma: no cover - Python 3.6 typing has no Protocol
    Any = object
    Protocol = object


class ScreenedBindingEnergyGradientCapability(Protocol):
    """Screened binding energy and full gradient wrt (epsilon, ionic_strength, scale)."""

    name = ""
    version = ""

    def prepare(self, ligand_xyzq, receptor_xyzq):
        """Return opaque state from ``(x,y,z,q)`` float64 arrays."""
        raise NotImplementedError

    def value_and_gradient(self, state, epsilon, ionic_strength, charge_scale):
        """Return ``(energy_kj_mol: float, gradient: ndarray(shape=(3,)))``."""
        raise NotImplementedError

