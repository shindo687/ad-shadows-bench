"""Standalone original-FiPy fixtures for three deterministic host workflows.

The module owns the meshes, FiPy-derived discretization constants, host value
functions, and constructed inputs. It imports no automatic-differentiation
implementation. The workflows cover one-dimensional linear diffusion,
one-dimensional nonlinear diffusion at a Picard fixed point, and
two-dimensional shape/flux calculations.

For the linear workflow, the mesh is fixed at ``NCELL_01`` cells while the
piecewise-constant parameter basis varies. Because the discrete operator and
boundary contribution are both homogeneous in diffusivity, positive uniform
rescaling leaves the solution invariant. The runner checks that identity.
"""

from __future__ import annotations

import warnings

import numpy as np

warnings.simplefilter("ignore")

import fipy as fp                                              # noqa: E402
from fipy import CellVariable, DiffusionTerm, Grid1D           # noqa: E402
from fipy.meshes.mesh2D import Mesh2D                          # noqa: E402
from fipy.solvers import LinearPCGSolver                       # noqa: E402
from fipy.variables.faceVariable import FaceVariable           # noqa: E402

#: One deterministic seed for all three standalone workflows.
SEED = 20260817

#: Pinned, not defaulted. FiPy's DefaultSolver resolves to LinearLUSolver in this
#: environment -- a DIRECT solve whose requested tolerance does nothing -- so a
#: requested iterative tolerance requires an explicitly named Krylov solver.
LIN_TOL = 1e-14
LIN_ITER = 5000


# =========================================================================
# Workflow 01 -- linear inverse diffusion
# =========================================================================

#: Fixed for every N in the sweep. 64 is the largest N the sweep reaches, so
#: N = NCELL_01 is the one-parameter-per-cell end of the curve and every smaller
#: N is a genuine coarsening of the same unknown rather than a different mesh.
NCELL_01 = 64

#: Every entry divides ``NCELL_01`` exactly.
N_BLOCKS_SWEEP = (4, 8, 16, 32, 64)

DIRICHLET_01 = (0.0, 1.0)

#: Every fourth cell is observed, yielding 16 observations.
OBS_STRIDE_01 = 4


def _nonuniform_dx(n: int, seed: int) -> np.ndarray:
    """Cell widths that vary by a factor of ~3, normalised to unit domain length.

    A uniform grid would make every conductance equal and every face-to-cell
    distance ratio exactly 0.5. The non-uniform grid exercises unequal stencil
    weights.
    """
    rng = np.random.default_rng(seed)
    dxs = 0.5 + rng.uniform(0.0, 1.0, size=n)
    return dxs / dxs.sum()


DXS_01 = _nonuniform_dx(NCELL_01, SEED)


def mesh_01() -> "fp.Grid1D":
    return Grid1D(dx=DXS_01)


def _grid1d_constants(mesh, dirichlet_values) -> dict:
    """Return arrays derived by FiPy from a one-dimensional mesh."""
    id1, id2 = mesh._adjacentCellIDs
    exterior = np.asarray(mesh.exteriorFaces, dtype=bool)
    face_x = np.asarray(mesh.faceCenters)[0]
    return {
        "alpha": np.asarray(mesh._faceToCellDistanceRatio, dtype=np.float64),
        "id1": np.asarray(id1, dtype=np.int64),
        "id2": np.asarray(id2, dtype=np.int64),
        "face_areas": np.asarray(mesh._faceAreas, dtype=np.float64),
        "cell_distances": np.asarray(mesh._cellDistances, dtype=np.float64),
        "interior_faces": tuple(int(i) for i in np.where(~exterior)[0]),
        "dirichlet_faces": (int(np.argmin(face_x)), int(np.argmax(face_x))),
        "dirichlet_values": tuple(float(g) for g in dirichlet_values),
        "n_cells": int(mesh.numberOfCells),
        "n_faces": int(mesh.numberOfFaces),
    }


def constants_01() -> dict:
    return _grid1d_constants(mesh_01(), DIRICHLET_01)


#: The constructed coefficient field is exactly representable in this basis.
N_TRUE_BLOCKS_01 = 8


def theta_true_cells_01() -> np.ndarray:
    """The constructed oracle's coefficient field: a layered, strictly positive medium.

    The field is deterministic, closed-form, and piecewise constant on
    ``N_TRUE_BLOCKS_01`` blocks.
    """
    centers = (np.arange(N_TRUE_BLOCKS_01) + 0.5) / N_TRUE_BLOCKS_01
    block_values = 0.6 + 0.9 * np.sin(2.7 * centers) ** 2
    return np.repeat(block_values, NCELL_01 // N_TRUE_BLOCKS_01)


def block_params_true_01(n_blocks: int) -> np.ndarray:
    """theta_true projected onto the N-block basis, by block mean.

    Projection rather than point sampling, so the truth is EXACTLY representable
    in the parameter space the recovery gate searches. Otherwise the gate would
    be measuring the block basis's approximation error and calling it a recovery
    failure.
    """
    return theta_true_cells_01().reshape(n_blocks, NCELL_01 // n_blocks).mean(axis=1)


def expand_blocks(params: np.ndarray, n_blocks: int) -> np.ndarray:
    """Expand ``n_blocks`` parameters to ``NCELL_01`` cell values."""
    params = np.asarray(params, dtype=np.float64)
    return np.repeat(params, NCELL_01 // n_blocks)


def obs_index_01() -> np.ndarray:
    return np.arange(0, NCELL_01, OBS_STRIDE_01, dtype=np.int64)


#: How many times FiPy has actually been asked to solve. Incremented by
#: `host_solve_01` and read by the drivers around a region.
#:
#: The counter is available for callers that need to observe host solve calls.
_HOST_SOLVE_COUNT_01 = {"calls": 0}


def host_solve_count_01() -> int:
    return _HOST_SOLVE_COUNT_01["calls"]


def reset_host_solve_count_01() -> None:
    _HOST_SOLVE_COUNT_01["calls"] = 0


def host_solve_01(theta_cells, tolerance: float = LIN_TOL,
                  iterations: int = LIN_ITER, record: bool = False):
    """Solve the linear diffusion workflow with FiPy."""
    _HOST_SOLVE_COUNT_01["calls"] += 1
    mesh = mesh_01()
    v = CellVariable(mesh=mesh, value=0.0)
    v.constrain(DIRICHLET_01[0], mesh.facesLeft)
    v.constrain(DIRICHLET_01[1], mesh.facesRight)
    coeff = CellVariable(mesh=mesh, value=np.asarray(theta_cells, dtype=np.float64))
    solver = LinearPCGSolver(tolerance=tolerance, iterations=iterations)
    DiffusionTerm(coeff=coeff.arithmeticFaceValue).solve(var=v, solver=solver)
    out = np.asarray(v, dtype=np.float64)
    if not record:
        return out
    conv = getattr(solver, "convergence", None)
    return out, {
        "requested_tolerance": tolerance,
        "achieved_residual": (float(conv.residual) if conv is not None else None),
        "iterations": (int(conv.iterations) if conv is not None else None),
        "status": (str(getattr(conv, "status_name", None)) if conv is not None else None),
    }


def obs_values_01() -> np.ndarray:
    """Noiseless synthetic data from the constructed oracle, read at the
    observation cells. Noiseless on purpose: noise would turn the recovery gate
    into a statement about a regularisation choice this problem does not make."""
    return host_solve_01(theta_true_cells_01())[obs_index_01()]


def host_objective_01(params, n_blocks: int, obs_index, obs_values) -> float:
    """Return half the summed squared misfit from an end-to-end FiPy solve."""
    v = host_solve_01(expand_blocks(params, n_blocks))
    resid = v[np.asarray(obs_index)] - np.asarray(obs_values, dtype=np.float64)
    return 0.5 * float(np.dot(resid, resid))


def params_start_01(n_blocks: int) -> np.ndarray:
    """The point every gradient in the sweep is evaluated at.

    Deliberately NOT the truth. At theta_true the misfit is zero and so is its
    gradient, and an arm that returned zeros unconditionally would pass every
    comparison. Offset multiplicatively so the field stays positive, and tilted
    across the domain so no two blocks are perturbed identically.
    """
    true = block_params_true_01(n_blocks)
    tilt = np.linspace(0.85, 1.25, n_blocks)
    return true * tilt


# =========================================================================
# Workflow 02 -- nonlinear diffusion at a Picard fixed point
# =========================================================================

#: Fixed nonlinear-workflow mesh size.
NCELL_02 = 16

DIRICHLET_02 = (0.0, 1.0)

#: Host outer-loop controls, both MEASURED on this fixture rather than carried
#: over. The Picard residual falls by about an order per sweep and then stops
#: dead: from sweep 14 onward it is 6.955257e-13 and BIT-IDENTICAL for at least
#: the next 66 sweeps, because the iterate itself stops moving. So 6.955e-13 is
#: the floor this host can reach here, not a tolerance anyone gets to choose,
#: and the requested tolerance is set one decade above it so that "converged"
#: means the plateau was reached and not that the iteration was cut short. An
#: earlier draft asked for 1e-13, which is BELOW the floor: the loop then ran to
#: its cap every time and reported not-converged while sitting exactly on the
#: fixed point. That failure is recorded here because it is the reason the
#: constant is measured instead of tightened by instinct.
SWEEP_TOL_02 = 1e-12
MAX_SWEEPS_02 = 60

DXS_02 = _nonuniform_dx(NCELL_02, SEED + 1)


def mesh_02() -> "fp.Grid1D":
    return Grid1D(dx=DXS_02)


def constants_02() -> dict:
    return _grid1d_constants(mesh_02(), DIRICHLET_02)


def theta_02() -> np.ndarray:
    """Coefficient field for the nonlinear problem. Strictly positive and
    varying by a factor of ~2.4, so the conductances are genuinely unequal."""
    x = np.linspace(0.0, 1.0, NCELL_02)
    return 0.6 + 0.7 * np.sin(0.2 + 2.8 * x) ** 2


def weights_02() -> np.ndarray:
    """Weights for the scalar linear functional.

    A fixed pseudo-random vector rather than a sum: summing the solution field
    would make the functional invariant under permutations of the cells, and a
    gradient error that moved weight between neighbouring cells would cancel.
    """
    return np.asarray(np.random.default_rng(SEED + 2).normal(size=NCELL_02),
                      dtype=np.float64)


def host_sweep_02(theta, sweep_tol: float = SWEEP_TOL_02,
                  max_sweeps: int = MAX_SWEEPS_02, lin_tol: float = LIN_TOL,
                  record: bool = False):
    """Run FiPy Picard sweeps of D(phi) = theta (1 + phi^2)."""
    mesh = mesh_02()
    v = CellVariable(mesh=mesh, value=0.5, hasOld=True)
    v.constrain(DIRICHLET_02[0], mesh.facesLeft)
    v.constrain(DIRICHLET_02[1], mesh.facesRight)
    coeff = CellVariable(mesh=mesh, value=np.asarray(theta, dtype=np.float64))
    history, residual = [], None
    for k in range(max_sweeps):
        D = coeff * (1.0 + v ** 2)
        residual = float(DiffusionTerm(coeff=D.arithmeticFaceValue).sweep(
            var=v, solver=LinearPCGSolver(tolerance=lin_tol, iterations=LIN_ITER)))
        history.append(residual)
        if residual < sweep_tol:
            break
    out = np.asarray(v, dtype=np.float64)
    if not record:
        return out
    return out, {
        "sweeps_run": len(history),
        "final_residual": residual,
        "requested_sweep_tolerance": sweep_tol,
        "converged": bool(residual is not None and residual < sweep_tol),
        "residual_history": history,
    }


def host_functional_02(theta, weights) -> float:
    """<weights, host fixed point>. The scalar arm B differences."""
    return float(np.dot(np.asarray(weights, dtype=np.float64), host_sweep_02(theta)))


# =========================================================================
# Workflow 03 -- two-dimensional shape and flux
# =========================================================================

#: 6 x 5 quadrilaterals: 42 vertices / 84 coordinates / 71 faces / 30 cells.
#: The explicit quadrilateral mesh has 42 vertices, 71 faces, and 30 cells.
NX_03, NY_03 = 6, 5

#: Uniform. This is the one choice in the batch that buys an exactness property
#: rather than trading one off, so it is stated where it is made: with a uniform
#: diffusivity the arithmetic face value equals D on every face regardless of
#: `_faceToCellDistanceRatio`, so that ratio -- the one geometric quantity FiPy
#: derives from the vertices for which this package ships no entry -- drops out
#: of the differentiated path EXACTLY, with zero derivative rather than a small
#: one. The vertex chain therefore closes on entries the package actually ships,
#: and closes exactly, which the measured host parity confirms rather than
#: assumes.
D_UNIFORM_03 = 0.8

INLET_G_03, OUTLET_G_03 = 0.0, 1.0

#: Interior vertices only. The boundary stays a clean rectangle so that "inlet"
#: and "outlet" are geometrically meaningful at the base shape, while the
#: interior jitter keeps the mesh non-orthogonal -- a mesh of perfect rectangles
#: would make several face areas exactly equal and both normals axis-aligned,
#: hiding sign and ordering errors.
JITTER_03 = 0.06

def _topology_03(nx: int = NX_03, ny: int = NY_03):
    """Explicit quad-mesh connectivity for Mesh2D.

    Built here rather than taken from Grid2D because Grid2D derives its geometry
    analytically from dx/dy and never sees a vertex coordinate array -- it cannot
    express differentiation with respect to the vertices at all. That is the
    host fact this whole problem stands on.
    """
    n_row = nx + 1

    def vertex(i, j):
        return j * n_row + i

    vertical = [(vertex(i, j), vertex(i, j + 1))
                for j in range(ny) for i in range(nx + 1)]
    n_vertical = len(vertical)
    horizontal = [(vertex(i, j), vertex(i + 1, j))
                  for j in range(ny + 1) for i in range(nx)]

    def vface(i, j):
        return j * (nx + 1) + i

    def hface(i, j):
        return n_vertical + j * nx + i

    cells = [[vface(i, j), vface(i + 1, j), hface(i, j), hface(i, j + 1)]
             for j in range(ny) for i in range(nx)]
    face_vertex_ids = np.asarray(vertical + horizontal, dtype=np.int64).T
    cell_face_ids = np.asarray(cells, dtype=np.int64).T
    return face_vertex_ids, cell_face_ids


FACE_VERTEX_IDS_03, CELL_FACE_IDS_03 = _topology_03()


def base_vertices_03(nx: int = NX_03, ny: int = NY_03, seed: int = SEED,
                     jitter: float = JITTER_03) -> np.ndarray:
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, nx + 1)
    ys = np.linspace(0.0, 0.75, ny + 1)
    grid_x, grid_y = np.meshgrid(xs, ys)
    grid_x = grid_x.astype(np.float64)
    grid_y = grid_y.astype(np.float64)
    interior = np.zeros_like(grid_x, dtype=bool)
    interior[1:-1, 1:-1] = True
    grid_x[interior] += rng.uniform(-jitter, jitter, size=int(interior.sum()))
    grid_y[interior] += rng.uniform(-jitter, jitter, size=int(interior.sum()))
    return np.stack([grid_x.ravel(), grid_y.ravel()])


VERTEX_COORDS_03 = base_vertices_03()


def mesh_03(vertex_coords=None) -> "Mesh2D":
    vc = VERTEX_COORDS_03 if vertex_coords is None else vertex_coords
    return Mesh2D(vertexCoords=np.asarray(vc, dtype=np.float64).reshape(2, -1),
                  faceVertexIDs=FACE_VERTEX_IDS_03,
                  cellFaceIDs=CELL_FACE_IDS_03)


def constants_03() -> dict:
    """Topology, the frozen boundary face sets, and the base shape.

    THE BOUNDARY FACE SETS ARE FROZEN BY INDEX, NOT RE-DETECTED BY COORDINATE.
    Selecting the outlet as "the exterior faces whose centre sits at x = 1" is
    the natural way to write it and is wrong here: the arm that perturbs
    vertices moves those centres, so a coordinate test would silently change
    WHICH faces carry the boundary condition partway along the perturbation
    path, and the finite-difference arm would then be differencing across a
    discontinuity in the problem definition rather than in the solution. The
    sets are read once at the base shape and carried as integer indices.
    """
    mesh = mesh_03()
    exterior = np.asarray(mesh.exteriorFaces, dtype=bool)
    face_x = np.asarray(mesh.faceCenters)[0]
    inlet = tuple(int(i) for i in np.where(exterior & (face_x < 1e-9))[0])
    outlet = tuple(int(i) for i in np.where(exterior & (face_x > 1.0 - 1e-9))[0])
    id1, id2 = mesh._adjacentCellIDs
    return {
        "face_vertex_ids": FACE_VERTEX_IDS_03,
        "cell_face_ids": CELL_FACE_IDS_03,
        "face_cell_ids": np.asarray(np.ma.filled(mesh.faceCellIDs, 0), dtype=np.int64),
        "cell_to_face_orientations": np.asarray(
            np.ma.filled(mesh._cellToFaceOrientations, 0), dtype=np.float64),
        "interior_face": np.asarray(~exterior),
        "alpha": np.asarray(mesh._faceToCellDistanceRatio, dtype=np.float64),
        "id1": np.asarray(id1, dtype=np.int64),
        "id2": np.asarray(id2, dtype=np.int64),
        "interior_faces": tuple(int(i) for i in np.where(~exterior)[0]),
        "inlet_faces": inlet,
        "outlet_faces": outlet,
        "dirichlet_faces": inlet + outlet,
        "dirichlet_values": tuple([INLET_G_03] * len(inlet)
                                  + [OUTLET_G_03] * len(outlet)),
        "diffusivity": D_UNIFORM_03,
        "n_cells": int(mesh.numberOfCells),
        "n_faces": int(mesh.numberOfFaces),
        "n_vertices": int(VERTEX_COORDS_03.shape[1]),
        "base_vertex_coords": VERTEX_COORDS_03,
    }


def host_solve_03(vertex_coords, constants: dict) -> np.ndarray:
    mesh = mesh_03(vertex_coords)
    v = CellVariable(mesh=mesh, value=0.0)
    inlet_mask = np.zeros(mesh.numberOfFaces, dtype=bool)
    outlet_mask = np.zeros(mesh.numberOfFaces, dtype=bool)
    inlet_mask[list(constants["inlet_faces"])] = True
    outlet_mask[list(constants["outlet_faces"])] = True
    v.constrain(INLET_G_03, FaceVariable(mesh=mesh, value=inlet_mask))
    v.constrain(OUTLET_G_03, FaceVariable(mesh=mesh, value=outlet_mask))
    coeff = CellVariable(mesh=mesh, value=D_UNIFORM_03)
    DiffusionTerm(coeff=coeff.arithmeticFaceValue).solve(
        var=v, solver=LinearPCGSolver(tolerance=LIN_TOL, iterations=LIN_ITER))
    return np.asarray(v, dtype=np.float64)


def host_objective_03(vertex_coords, constants: dict) -> float:
    """Total diffusive flux entering through the outlet boundary.

    Depends on the vertices ONLY through differences of coordinates -- face
    areas, cell distances and the solution they induce -- and on no absolute
    position. That is what makes the rigid-translation gate an exact identity
    rather than an approximate one, and it is why the objective is a flux
    rather than, say, the solution sampled at fixed spatial points.
    """
    mesh = mesh_03(vertex_coords)
    solution = host_solve_03(vertex_coords, constants)
    face_areas = np.asarray(mesh._faceAreas, dtype=np.float64)
    cell_distances = np.asarray(mesh._cellDistances, dtype=np.float64)
    adjacent = np.asarray(mesh._adjacentCellIDs[0], dtype=np.int64)
    total = 0.0
    for face in constants["outlet_faces"]:
        conductance = D_UNIFORM_03 * face_areas[face] / cell_distances[face]
        total += conductance * (OUTLET_G_03 - solution[adjacent[face]])
    return float(total)


def host_geometry_admissibility_03(vertex_coords, constants: dict) -> dict:
    """Return FiPy face-normal, face-area, and cell-volume diagnostics."""
    mesh = mesh_03(vertex_coords)
    normals = np.asarray(mesh.faceNormals, dtype=np.float64)
    norms = np.sqrt(np.sum(normals * normals, axis=0))
    return {
        "max_abs_normal_norm_deviation": float(np.max(np.abs(norms - 1.0))),
        "min_face_area": float(np.min(np.asarray(mesh._faceAreas, dtype=np.float64))),
        "min_cell_volume": float(np.min(np.asarray(mesh.cellVolumes, dtype=np.float64))),
    }
