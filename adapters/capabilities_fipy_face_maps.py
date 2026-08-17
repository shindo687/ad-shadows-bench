"""Interface-neutral capabilities for ADBC-FIPY-05 and ADBC-FIPY-10.

Only host-owned NumPy arrays and Python scalars cross this boundary.  Candidate
framework arrays, tracers, package entry names, and fixture construction remain
behind the adapter.  The exact protocol IDs are the registry keys so a caller
cannot confuse two host quantities that happen to share a mathematical
``signature_id``.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np


MINMOD_PROTOCOL = "fipy.minmod_face_map_and_flux_objective_wrt_cell_field"
ARITHMETIC_PROTOCOL = "fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field"


class NonsmoothPointError(ValueError):
    """A classical derivative was requested on a frozen non-smooth surface."""


class MinmodFaceMapCapability(Protocol):
    """FiPy minmod face map and a linear flux objective, both w.r.t. cells."""

    name: str
    version: str

    def prepare(self, constants: dict) -> Any:
        """Freeze host adjacency and the face objective outside derivative calls."""

    def face_map(self, state: Any, cell_field: np.ndarray) -> np.ndarray:
        """Minmod cell-to-face values in FiPy face order, shape ``(nf,)``."""

    def face_map_jacobian(self, state: Any, cell_field: np.ndarray) -> np.ndarray:
        """Full ``d(face values)/d(cell field)``, shape ``(nf, nc)``."""

    def flux_objective(self, state: Any, cell_field: np.ndarray) -> float:
        """Frozen face-weighted scalar objective."""

    def flux_gradient(self, state: Any, cell_field: np.ndarray) -> np.ndarray:
        """Full objective gradient in FiPy cell order, shape ``(nc,)``."""

    def differentiability_status(self, state: Any,
                                 cell_field: np.ndarray) -> dict:
        """Exact branch status; derivative methods reject excluded surfaces."""


class ArithmeticFaceFluxCapability(Protocol):
    """FiPy arithmetic face map, add-over-faces map, and their composition."""

    name: str
    version: str

    def prepare(self, constants: dict) -> Any:
        """Freeze mesh operators and objective coefficients."""

    def arithmetic_face_map(self, state: Any,
                            cell_field: np.ndarray) -> np.ndarray:
        """Arithmetic interpolation in FiPy face order, shape ``(nf,)``."""

    def arithmetic_face_jacobian(self, state: Any,
                                 cell_field: np.ndarray) -> np.ndarray:
        """Full face-map Jacobian, shape ``(nf, nc)``."""

    def face_to_cell_map(self, state: Any,
                         face_field: np.ndarray) -> np.ndarray:
        """FiPy volume-normalized oriented face sum, shape ``(nc,)``."""

    def face_to_cell_jacobian(self, state: Any,
                              face_field: np.ndarray) -> np.ndarray:
        """Full assembly Jacobian, shape ``(nc, nf)``."""

    def linear_flux_objective(self, state: Any,
                              cell_field: np.ndarray) -> float:
        """Frozen ``c.T @ S @ W @ arithmetic_face_map(cell_field)``."""

    def linear_flux_gradient(self, state: Any,
                             cell_field: np.ndarray) -> np.ndarray:
        """Gradient of the composed scalar objective, shape ``(nc,)``."""
