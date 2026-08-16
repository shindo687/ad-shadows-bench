"""Candidate adapter: fipy-ad -> VertexShapeSensitivityCapability (ADBC-FIPY-03).

The chain is vertices -> (face areas, cell distances) -> conductances -> solve ->
outlet flux, and every link except the last is a shipped entry.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates.fipy_ad_base import (
    DEFAULT_PACKAGE_ROOT, _FipyAdBase)


class FipyAdVertexShapeAdapter(_FipyAdBase):
    """fipy-ad's mesh-geometry and linear-solve entries, chained.

    Behind VertexShapeSensitivityCapability. The chain is
    vertices -> (face areas, cell distances) -> conductances -> solve -> flux,
    and every link except the last is a shipped entry.

    WHY `_faceToCellDistanceRatio` IS PASSED AS A CONSTANT AND WHY THAT IS EXACT.
    FiPy's arithmetic face value weights the two adjacent cell diffusivities by
    that ratio, which is itself a function of the vertices, and the package ships
    no entry for it. It would therefore be a hole in the chain -- except that
    this problem uses a UNIFORM diffusivity, and with a uniform field the
    arithmetic face value equals the field on every face for ANY value of the
    ratio. Its derivative contribution is exactly zero, not small. The problem's
    value pre-gate against the host, which recomputes the ratio at every
    perturbed shape, is what turns that argument into a measurement.
    """

    capability = "vertex_shape_sensitivity"
    entries_used = ["mesh_face_areas", "mesh_cell_distances", "mesh_face_normals",
                    "mesh_cell_volumes", "solve_linear_diffusion"]
    route = ("jax reverse mode over the composition "
             "mesh_face_areas + mesh_cell_distances -> solve_linear_diffusion -> "
             "outlet flux, differentiated w.r.t. the full vertex coordinate array")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._areas = self._entry("mesh_face_areas")
        self._distances = self._entry("mesh_cell_distances")
        self._normals = self._entry("mesh_face_normals")
        self._volumes = self._entry("mesh_cell_volumes")
        self._solve = self._entry("solve_linear_diffusion")

    def prepare(self, constants: dict):
        topology = {
            "face_vertex_ids": np.asarray(constants["face_vertex_ids"], dtype=np.int64),
            "cell_face_ids": np.asarray(constants["cell_face_ids"], dtype=np.int64),
            "face_cell_ids": np.asarray(constants["face_cell_ids"], dtype=np.int64),
            "interior_face": np.asarray(constants["interior_face"], dtype=bool),
        }
        return {
            "topology": topology,
            "alpha": np.asarray(constants["alpha"], dtype=np.float64),
            "id1": np.asarray(constants["id1"], dtype=np.int64),
            "interior_faces": tuple(constants["interior_faces"]),
            "dirichlet_faces": tuple(constants["dirichlet_faces"]),
            "dirichlet_values": tuple(constants["dirichlet_values"]),
            "outlet_faces": tuple(constants["outlet_faces"]),
            "outlet_value": float(constants["dirichlet_values"][-1]),
            "diffusivity": float(constants["diffusivity"]),
            "n_cells": int(constants["n_cells"]),
            "id2": np.asarray(constants["id2"], dtype=np.int64),
            "cell_to_face_orientations": constants.get("cell_to_face_orientations"),
        }

    @staticmethod
    def _v(vertex_coords):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(vertex_coords, dtype=np.float64).reshape(2, -1))

    def _geometry(self, state, vc):
        topo = state["topology"]
        areas = self._areas.mesh_face_areas(vc, topo["face_vertex_ids"])
        distances = self._distances.mesh_cell_distances(
            vc, topo["face_vertex_ids"], topo["cell_face_ids"],
            topo["face_cell_ids"], topo["interior_face"])
        return areas, distances

    def _objective_fn(self, state):
        import jax.numpy as jnp

        def objective(vertex_coords):
            vc = jnp.asarray(vertex_coords).reshape(2, -1)
            areas, distances = self._geometry(state, vc)
            theta = jnp.full(state["n_cells"], state["diffusivity"])
            solution = self._solve.solve_linear_diffusion(
                theta, state["alpha"], state["id1"], state["id2"],
                areas, distances, state["interior_faces"],
                state["dirichlet_faces"], state["dirichlet_values"],
                state["n_cells"])
            total = 0.0
            for face in state["outlet_faces"]:
                conductance = state["diffusivity"] * areas[face] / distances[face]
                total = total + conductance * (state["outlet_value"]
                                               - solution[state["id1"][face]])
            return total

        return objective

    def objective(self, state, vertex_coords) -> float:
        return float(self._objective_fn(state)(self._v(vertex_coords).ravel()))

    def objective_gradient(self, state, vertex_coords) -> np.ndarray:
        fn = self._objective_fn(state)
        flat = self._v(vertex_coords).ravel()
        return np.asarray(self._jax.grad(fn)(flat),
                          dtype=np.float64).reshape(2, -1)

    def geometry_admissibility(self, state, vertex_coords) -> dict:
        import jax.numpy as jnp
        topo = state["topology"]
        vc = self._v(vertex_coords)
        normals = np.asarray(self._normals.mesh_face_normals(
            vc, topo["face_vertex_ids"], topo["cell_face_ids"],
            topo["face_cell_ids"], topo["interior_face"]), dtype=np.float64)
        areas = np.asarray(self._areas.mesh_face_areas(
            vc, topo["face_vertex_ids"]), dtype=np.float64)
        norms = np.sqrt(np.sum(normals * normals, axis=0))
        out = {
            "max_abs_normal_norm_deviation": float(np.max(np.abs(norms - 1.0))),
            "min_face_area": float(np.min(areas)),
        }
        orientations = state.get("cell_to_face_orientations")
        if orientations is not None:
            volumes = np.asarray(self._volumes.mesh_cell_volumes(
                vc, topo["face_vertex_ids"], topo["cell_face_ids"],
                jnp.asarray(orientations), topo["face_cell_ids"],
                topo["interior_face"]), dtype=np.float64)
            out["min_cell_volume"] = float(np.min(volumes))
        else:
            out["min_cell_volume"] = None
            out["min_cell_volume_status"] = "orientations not supplied by the fixture"
        return out


def build():
    """Factory handed to `registry.register()` by the ADBC-FIPY-03 driver.

    A module-level function rather than a lambda so that repeated
    registration is idempotent: `register()` refuses to overwrite a
    DIFFERENT factory object, and a fresh lambda each call would look
    like a different one.
    """
    return FipyAdVertexShapeAdapter()
