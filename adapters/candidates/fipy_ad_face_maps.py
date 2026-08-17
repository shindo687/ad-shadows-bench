"""fipy-ad adapters for the two Wave-2A face-map capabilities."""

from __future__ import annotations

import numpy as np

from adapters.capabilities_fipy_face_maps import (
    ARITHMETIC_PROTOCOL,
    MINMOD_PROTOCOL,
    NonsmoothPointError,
)
from adapters.candidates.fipy_ad_base import DEFAULT_PACKAGE_ROOT, _FipyAdBase


def _branch_status(state: dict, cell_field: np.ndarray) -> tuple:
    x = np.asarray(cell_field, dtype=np.float64)
    id1, id2 = state["id1"], state["id2"]
    c1, c2 = x[id1], x[id2]
    exterior = id1 == id2
    positive = (c1 > 0.0) & (c2 > 0.0)
    negative = (c1 < 0.0) & (c2 < 0.0)
    tie = (~exterior) & (c1 == c2) & (positive | negative)
    sign_surface = (~exterior) & ((c1 == 0.0) | (c2 == 0.0))

    labels = np.full(id1.shape, "mixed_sign_zero", dtype=object)
    labels[exterior] = "exterior_identity"
    labels[positive & (c1 < c2)] = "positive_choose_cell1"
    labels[positive & (c2 < c1)] = "positive_choose_cell2"
    labels[negative & (c1 > c2)] = "negative_choose_cell1"
    labels[negative & (c2 > c1)] = "negative_choose_cell2"
    labels[tie] = "minmax_tie_surface"
    labels[sign_surface] = "sign_agreement_surface"
    return labels, np.flatnonzero(tie | sign_surface)


def _nonsmooth_faces(state: dict, cell_field: np.ndarray) -> np.ndarray:
    return _branch_status(state, cell_field)[1]


class FipyAdMinmodFaceMapAdapter(_FipyAdBase):
    """``minmod_face_value`` behind the host-specific FIPY-05 protocol."""

    capability = MINMOD_PROTOCOL
    entries_used = ["minmod_face_value"]
    route = ("jax.jacobian of entries/minmod_face_value/shadow.py and jax.grad "
             "of the frozen face-weighted scalar composition")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._minmod = self._entry("minmod_face_value")

    def prepare(self, constants: dict):
        import jax.numpy as jnp
        id1 = np.asarray(constants["id1"], dtype=np.int64)
        id2 = np.asarray(constants["id2"], dtype=np.int64)
        q = np.asarray(constants["face_objective_weights"], dtype=np.float64)

        def face_fn(x):
            return self._minmod.minmod_face_value(x, id1, id2)

        def objective_fn(x):
            return jnp.dot(jnp.asarray(q), face_fn(x))

        return {
            "id1": id1,
            "id2": id2,
            "q": q,
            "n_cells": int(constants["n_cells"]),
            "n_faces": int(constants["n_faces"]),
            "face_fn": face_fn,
            "face_jacobian_fn": self._jax.jacobian(face_fn),
            "objective_fn": objective_fn,
            "objective_gradient_fn": self._jax.grad(objective_fn),
        }

    @staticmethod
    def _x(cell_field):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(cell_field, dtype=np.float64))

    def differentiability_status(self, state, cell_field) -> dict:
        labels, faces = _branch_status(state, cell_field)
        return {
            "classical_derivative": "excluded" if faces.size else "defined",
            "nonsmooth_faces": faces.tolist(),
            "active_branch_labels": labels.tolist(),
            "policy": "surface points are values-only negative controls",
        }

    def _require_interior(self, state, cell_field) -> None:
        faces = _nonsmooth_faces(state, cell_field)
        if faces.size:
            raise NonsmoothPointError(
                "minmod classical derivative excluded at faces %s" % faces.tolist())

    def face_map(self, state, cell_field) -> np.ndarray:
        return np.asarray(state["face_fn"](self._x(cell_field)), dtype=np.float64)

    def face_map_jacobian(self, state, cell_field) -> np.ndarray:
        self._require_interior(state, cell_field)
        return np.asarray(state["face_jacobian_fn"](self._x(cell_field)),
                          dtype=np.float64)

    def flux_objective(self, state, cell_field) -> float:
        return float(state["objective_fn"](self._x(cell_field)))

    def flux_gradient(self, state, cell_field) -> np.ndarray:
        self._require_interior(state, cell_field)
        return np.asarray(state["objective_gradient_fn"](self._x(cell_field)),
                          dtype=np.float64)


class FipyAdArithmeticFaceFluxAdapter(_FipyAdBase):
    """Arithmetic interpolation + add-over-faces behind FIPY-10's protocol."""

    capability = ARITHMETIC_PROTOCOL
    entries_used = ["arithmetic_face_value", "add_over_faces"]
    route = ("jax.jacobian of both direct entries and jax.grad of the frozen "
             "arithmetic-face -> diagonal face coefficient -> add-over-faces "
             "-> scalar objective composition")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._arithmetic = self._entry("arithmetic_face_value")
        self._assembly = self._entry("add_over_faces")

    def prepare(self, constants: dict):
        import jax.numpy as jnp
        alpha = np.asarray(constants["alpha"], dtype=np.float64)
        id1 = np.asarray(constants["id1"], dtype=np.int64)
        id2 = np.asarray(constants["id2"], dtype=np.int64)
        cell_face_ids = np.asarray(constants["cell_face_ids"], dtype=np.int64)
        orientations = np.asarray(constants["orientations"], dtype=np.float64)
        cell_volumes = np.asarray(constants["cell_volumes"], dtype=np.float64)
        W = np.asarray(constants["face_coefficients"], dtype=np.float64)
        c = np.asarray(constants["cell_objective_weights"], dtype=np.float64)

        def face_fn(x):
            return self._arithmetic.arithmetic_face_value(x, alpha, id1, id2)

        def assembly_fn(xf):
            return self._assembly.add_over_faces(
                xf, cell_face_ids, orientations, cell_volumes)

        def objective_fn(x):
            return jnp.dot(jnp.asarray(c), assembly_fn(jnp.asarray(W) * face_fn(x)))

        return {
            "face_fn": face_fn,
            "face_jacobian_fn": self._jax.jacobian(face_fn),
            "assembly_fn": assembly_fn,
            "assembly_jacobian_fn": self._jax.jacobian(assembly_fn),
            "objective_fn": objective_fn,
            "objective_gradient_fn": self._jax.grad(objective_fn),
            "n_cells": int(constants["n_cells"]),
            "n_faces": int(constants["n_faces"]),
        }

    @staticmethod
    def _x(values):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(values, dtype=np.float64))

    def arithmetic_face_map(self, state, cell_field) -> np.ndarray:
        return np.asarray(state["face_fn"](self._x(cell_field)), dtype=np.float64)

    def arithmetic_face_jacobian(self, state, cell_field) -> np.ndarray:
        return np.asarray(state["face_jacobian_fn"](self._x(cell_field)),
                          dtype=np.float64)

    def face_to_cell_map(self, state, face_field) -> np.ndarray:
        return np.asarray(state["assembly_fn"](self._x(face_field)), dtype=np.float64)

    def face_to_cell_jacobian(self, state, face_field) -> np.ndarray:
        return np.asarray(state["assembly_jacobian_fn"](self._x(face_field)),
                          dtype=np.float64)

    def linear_flux_objective(self, state, cell_field) -> float:
        return float(state["objective_fn"](self._x(cell_field)))

    def linear_flux_gradient(self, state, cell_field) -> np.ndarray:
        return np.asarray(state["objective_gradient_fn"](self._x(cell_field)),
                          dtype=np.float64)
