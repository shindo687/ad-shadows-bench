"""Host-owned fixtures and exact operators for ADBC-FIPY-05 and -10.

This module imports FiPy and NumPy only.  It neither imports nor names a
candidate package.  The fixture numbers below are deterministic constructed
problem data, not measured windows.  No tolerance, FD step, timing repetition,
or acceptance threshold is defined here.
"""

from __future__ import annotations

import numpy as np
import numpy.ma as ma

import fipy as fp
from fipy import CellVariable
from fipy.variables.addOverFacesVariable import _AddOverFacesVariable
from fipy.variables.faceVariable import FaceVariable
from fipy.variables.minmodCellToFaceVariable import _MinmodCellToFaceVariable

from adapters.capabilities_fipy_face_maps import NonsmoothPointError


# Dyadic cell widths make the independent affine operators exactly auditable.
MESH_DX = (0.5, 1.5, 0.5)
MESH_DY = (0.5, 1.5)
FIXTURE_STATUS = "proposed_requires_owner_review"
DTYPE_STATUS = "proposed_float64_requires_owner_review"

# Constructed branch-interior fields.  No value is a measured benchmark result.
CELL_FIELD_05_POSITIVE = np.array([0.5, 1.0, 1.75, 2.5, 3.25, 4.5])
CELL_FIELD_05_MIXED = np.array([-4.0, -2.0, 3.0, -1.0, -3.0, 5.0])
CELL_FIELD_10 = np.array([0.5, -0.75, 1.25, -1.5, 2.0, -2.25])


def mesh():
    """A fresh non-uniform 3-by-2 FiPy mesh with frozen ordering."""
    return fp.Grid2D(dx=np.asarray(MESH_DX), dy=np.asarray(MESH_DY),
                     nx=len(MESH_DX), ny=len(MESH_DY))


def mesh_constants() -> dict:
    """All conventions needed to reproduce the two FiPy linear maps.

    Masked cell-face slots are filled with face zero and orientation zero.  The
    current quadrilateral fixture has no masked slots, but the representation
    freezes FiPy's full ``MA.filled(..., 0)`` semantics rather than a bare sum.
    """
    msh = mesh()
    id1, id2 = msh._adjacentCellIDs
    cell_face_ids_ma = ma.asarray(msh.cellFaceIDs)
    orientations_ma = ma.asarray(msh._cellToFaceOrientations)
    return {
        "alpha": np.asarray(msh._faceToCellDistanceRatio, dtype=np.float64),
        "id1": np.asarray(id1, dtype=np.int64),
        "id2": np.asarray(id2, dtype=np.int64),
        "cell_face_ids": np.asarray(ma.filled(cell_face_ids_ma, 0), dtype=np.int64),
        "cell_face_mask": np.asarray(ma.getmaskarray(cell_face_ids_ma), dtype=bool),
        "orientations": np.asarray(ma.filled(orientations_ma, 0.0),
                                   dtype=np.float64),
        "cell_volumes": np.asarray(msh.cellVolumes, dtype=np.float64),
        "n_cells": int(msh.numberOfCells),
        "n_faces": int(msh.numberOfFaces),
        "boundary_policy": "unconstrained exterior face uses its adjacent cell",
        "cell_order": "FiPy native",
        "face_order": "FiPy native",
        "fixture_status": FIXTURE_STATUS,
        "dtype_status": DTYPE_STATUS,
    }


def _frozen_vector(length: int, modulus: int, offset: int,
                   denominator: int) -> np.ndarray:
    """Deterministic, non-random, non-zero-pattern fixture coefficients."""
    raw = ((np.arange(length, dtype=np.int64) + offset) % modulus) - modulus // 2
    raw[raw == 0] = modulus // 2
    return raw.astype(np.float64) / float(denominator)


def fixture_05(cell_field=CELL_FIELD_05_POSITIVE) -> dict:
    constants = mesh_constants()
    constants.update({
        "cell_field": np.asarray(cell_field, dtype=np.float64).copy(),
        "face_objective_weights": _frozen_vector(
            constants["n_faces"], modulus=7, offset=2, denominator=4),
        "field_units": "dimensionless bare-array path",
        "objective_units": "dimensionless constructed linear functional",
    })
    return constants


def fixture_10() -> dict:
    constants = mesh_constants()
    constants.update({
        "cell_field": CELL_FIELD_10.copy(),
        "face_field": _frozen_vector(
            constants["n_faces"], modulus=9, offset=1, denominator=8),
        "face_coefficients": _frozen_vector(
            constants["n_faces"], modulus=5, offset=3, denominator=4),
        "cell_objective_weights": _frozen_vector(
            constants["n_cells"], modulus=7, offset=1, denominator=4),
        "field_units": "dimensionless bare-array path",
        "objective_units": "dimensionless constructed linear functional",
    })
    return constants


def host_minmod_face_map(cell_field: np.ndarray) -> np.ndarray:
    var = CellVariable(mesh=mesh(), value=np.asarray(cell_field, dtype=np.float64))
    return np.asarray(_MinmodCellToFaceVariable(var), dtype=np.float64)


def minmod_branch_trace(cell_field: np.ndarray, constants: dict | None = None) -> dict:
    """Trace the predicates in FiPy's actual 4.0.3 host expression."""
    constants = mesh_constants() if constants is None else constants
    x = np.asarray(cell_field, dtype=np.float64)
    id1, id2 = constants["id1"], constants["id2"]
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
    return {
        "labels": labels,
        "nonsmooth_faces": np.flatnonzero(tie | sign_surface),
        "classical_derivative": "excluded" if np.any(tie | sign_surface)
        else "defined",
    }


def independent_minmod_jacobian(cell_field: np.ndarray,
                                constants: dict | None = None) -> np.ndarray:
    """Independently assemble the active branch matrix from host predicates."""
    constants = mesh_constants() if constants is None else constants
    trace = minmod_branch_trace(cell_field, constants)
    if trace["classical_derivative"] != "defined":
        raise NonsmoothPointError(
            "minmod classical derivative excluded at faces %s"
            % trace["nonsmooth_faces"].tolist())
    x = np.asarray(cell_field, dtype=np.float64)
    id1, id2 = constants["id1"], constants["id2"]
    c1, c2 = x[id1], x[id2]
    jac = np.zeros((constants["n_faces"], constants["n_cells"]), dtype=np.float64)
    for face, (left, right) in enumerate(zip(id1, id2)):
        if left == right:
            jac[face, left] = 1.0
        elif c1[face] > 0.0 and c2[face] > 0.0:
            jac[face, left if c1[face] < c2[face] else right] = 1.0
        elif c1[face] < 0.0 and c2[face] < 0.0:
            jac[face, left if c1[face] > c2[face] else right] = 1.0
        # Mixed-sign branches are the exact constant-zero row.
    return jac


def host_minmod_objective(cell_field: np.ndarray, constants: dict) -> float:
    return float(np.dot(constants["face_objective_weights"],
                        host_minmod_face_map(cell_field)))


def surface_controls_05() -> dict:
    """Surface values and dtype-derived guard points on their two sides.

    The offsets are not acceptance distances.  A tie uses the immediately
    adjacent float64 values around its surface value.  The zero/sign surface
    uses ``spacing`` of the non-zero neighbour to avoid a subnormal probe that a
    backend may flush.  These are proposed mechanical controls; their fixture
    identity remains owner-review pending.
    """
    constants = fixture_05()
    interior = np.flatnonzero(constants["id1"] != constants["id2"])
    face = int(interior[0])
    left, right = int(constants["id1"][face]), int(constants["id2"][face])
    tie = constants["cell_field"].copy()
    tie[right] = tie[left]
    tie_lower = tie.copy()
    tie_upper = tie.copy()
    tie_lower[right] = np.nextafter(tie[left], -np.inf)
    tie_upper[right] = np.nextafter(tie[left], np.inf)
    sign = constants["cell_field"].copy()
    sign[left] = 0.0
    sign_step = np.spacing(abs(sign[right]))
    sign_lower = sign.copy()
    sign_upper = sign.copy()
    sign_lower[left] = -sign_step
    sign_upper[left] = sign_step
    return {
        "tie": {
            "surface": tie,
            "lower": tie_lower,
            "upper": tie_upper,
            "face": face,
            "cells": (left, right),
            "distance_status": "dtype-derived diagnostic_not_an_acceptance_window",
        },
        "sign_surface": {
            "surface": sign,
            "lower": sign_lower,
            "upper": sign_upper,
            "face": face,
            "cells": (left, right),
            "distance_status": "dtype-derived diagnostic_not_an_acceptance_window",
        },
    }


def host_arithmetic_face_map(cell_field: np.ndarray) -> np.ndarray:
    var = CellVariable(mesh=mesh(), value=np.asarray(cell_field, dtype=np.float64))
    return np.asarray(var.arithmeticFaceValue, dtype=np.float64)


def host_face_to_cell_map(face_field: np.ndarray) -> np.ndarray:
    msh = mesh()
    face = FaceVariable(mesh=msh, value=np.asarray(face_field, dtype=np.float64))
    return np.asarray(_AddOverFacesVariable(face, mesh=msh), dtype=np.float64)


def independent_arithmetic_operator(constants: dict | None = None) -> tuple:
    constants = mesh_constants() if constants is None else constants
    A = np.zeros((constants["n_faces"], constants["n_cells"]), dtype=np.float64)
    alpha = constants["alpha"]
    for face, (left, right) in enumerate(zip(constants["id1"], constants["id2"])):
        A[face, left] += 1.0 - alpha[face]
        A[face, right] += alpha[face]
    a = np.zeros(constants["n_faces"], dtype=np.float64)
    return A, a


def independent_face_to_cell_operator(constants: dict | None = None) -> np.ndarray:
    constants = mesh_constants() if constants is None else constants
    S = np.zeros((constants["n_cells"], constants["n_faces"]), dtype=np.float64)
    ids = constants["cell_face_ids"]
    orientations = constants["orientations"]
    mask = constants["cell_face_mask"]
    for slot in range(ids.shape[0]):
        for cell in range(ids.shape[1]):
            if not mask[slot, cell]:
                S[cell, ids[slot, cell]] += (
                    orientations[slot, cell] / constants["cell_volumes"][cell])
    return S


def host_linear_flux_objective(cell_field: np.ndarray, constants: dict) -> float:
    faces = host_arithmetic_face_map(cell_field)
    assembled = host_face_to_cell_map(constants["face_coefficients"] * faces)
    return float(np.dot(constants["cell_objective_weights"], assembled))


def independent_linear_flux_gradient(constants: dict) -> np.ndarray:
    A, _ = independent_arithmetic_operator(constants)
    S = independent_face_to_cell_operator(constants)
    return A.T @ (constants["face_coefficients"] *
                  (S.T @ constants["cell_objective_weights"]))
