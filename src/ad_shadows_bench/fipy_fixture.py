"""Host-owned fixtures for the three fipy-ad problems. FiPy in, numpy out.

WHAT THIS MODULE OWNS AND WHAT IT REFUSES TO OWN

Everything here is the HOST's: the meshes, the discretisation constants FiPy
derives from them, the host value functions each problem's frozen no-AD arm
differences, and the constructed oracles. No jax is imported anywhere in this
file, and that is a rule rather than an accident -- the fair contract's "same
model" clause is only a fact if all arms read the same host-built arrays, and the
cheapest way to guarantee it is to build them in a module that cannot express a
candidate's data types.

THREE FIXTURES, THREE DIFFERENTIATION VARIABLES

  ADBC-FIPY-01  1-D steady LINEAR diffusion; differentiate w.r.t. an N-block
                diffusivity parameterisation, N swept independently of the mesh.
  ADBC-FIPY-02  1-D steady NONLINEAR diffusion driven to a Picard fixed point;
                differentiate w.r.t. the coefficient field.
  ADBC-FIPY-03  2-D steady diffusion on an explicit Mesh2D; differentiate w.r.t.
                the VERTEX COORDINATES.

WHY THE PARAMETER COUNT IS DECOUPLED FROM THE MESH IN FIXTURE 01

The obvious reading of "one unknown diffusivity per cell" ties the parameter
count N to the mesh size, and then the primal solve grows as N grows. The
adjoint's whole claim is that the gradient costs O(1) solves in N, so measuring
it on a fixture where the SOLVE itself grows in N would confound the structural
exponent with the cost of the thing being differentiated, and the resulting
curve would be uninterpretable. The mesh is therefore fixed at NCELL_01 cells
and N indexes a piecewise-constant BLOCK basis over it: N is the number of
unknowns and nothing else moves when it changes. Every N in the frozen sweep
divides NCELL_01 exactly, so no block is ragged and no N is a special case.

THE EXACT SCALE INVARIANCE THAT FIXTURE 01 IS BUILT AROUND

For the linear problem, A(theta) v = b(theta) with A and b both homogeneous of
degree ONE in theta -- every conductance is D_face * area / distance and D_face
is linear in the cell diffusivities. So v(c*theta) = v(theta) EXACTLY, for every
c > 0, at the discrete level and not merely in the continuum. Measured on this
fixture at c = 2, 7.5 and 1000: the host reproduces it to 1.6e-14 and the
candidate to 5.6e-15.

That single fact does two jobs, and they pull in opposite directions, which is
why it is stated here once rather than twice in the problem spec:

  it gives an EXACT invariant gate that needs no oracle -- the Jacobian
  annihilates theta, J . theta = 0, so any arm that gets the chain rule wrong
  fails without anything external to compare against;

  and it makes the inverse problem SINGULAR along that same direction. A
  recovery gate that asked for theta itself would be asking for a quantity the
  data cannot determine. The recovery gate is therefore stated in the scale
  quotient, and the null direction is reported rather than hidden.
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

#: One seed for the whole file. Distinct from the candidate package's own
#: SEED (20260816) on purpose: reusing it would make the benchmark's meshes
#: coincide with the CI fixture's random draws for no reason, and section 9(a)
#: of every spec here is an argument about distance from the graded domain.
SEED = 20260817

#: Pinned, not defaulted. FiPy's DefaultSolver resolves to LinearLUSolver in this
#: environment -- a DIRECT solve whose requested tolerance does nothing -- so a
#: tolerance that is meant to be a control has to name a Krylov solver. Same
#: reasoning the candidate package records for its own T2 entries; restated here
#: because this repo must not inherit a solver choice by reference.
LIN_TOL = 1e-14
LIN_ITER = 5000


# =========================================================================
# ADBC-FIPY-01 -- linear inverse problem, parameter count as the swept axis
# =========================================================================

#: Fixed for every N in the sweep. 64 is the largest N the sweep reaches, so
#: N = NCELL_01 is the one-parameter-per-cell end of the curve and every smaller
#: N is a genuine coarsening of the same unknown rather than a different mesh.
NCELL_01 = 64

#: Every entry divides NCELL_01. Five points, which is one more than the four the
#: scaling-exponent fit needs, so a single outlying N cannot set the exponent.
N_BLOCKS_SWEEP = (4, 8, 16, 32, 64)

DIRICHLET_01 = (0.0, 1.0)

#: Every 4th cell. "Sparse" in the candidate draft's sense: 16 observations for
#: up to 64 unknowns, so the recovery gate is not a well-posed interpolation
#: dressed up as an inverse problem.
OBS_STRIDE_01 = 4


def _nonuniform_dx(n: int, seed: int) -> np.ndarray:
    """Cell widths that vary by a factor of ~3, normalised to unit domain length.

    Non-uniform for the same reason the candidate package's own fixtures are: a
    uniform 1-D grid makes every conductance equal and every face-to-cell
    distance ratio exactly 0.5, which would let a stencil-weighting error pass
    the value pre-gate.
    """
    rng = np.random.default_rng(seed)
    dxs = 0.5 + rng.uniform(0.0, 1.0, size=n)
    return dxs / dxs.sum()


DXS_01 = _nonuniform_dx(NCELL_01, SEED)


def mesh_01() -> "fp.Grid1D":
    return Grid1D(dx=DXS_01)


def _grid1d_constants(mesh, dirichlet_values) -> dict:
    """The arrays FiPy derives from a 1-D mesh, in the argument order the
    candidate's linear-solve entry takes them. Every one is a function of the
    MESH alone, hence constant with respect to the differentiation variable."""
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


#: The truth field is piecewise constant on THIS many blocks, and the recovery
#: gate runs at the same N. Corrected after the first --measure pass, which is the
#: reason it is stated as a constant rather than left implicit.
#:
#: The first version of this fixture used a SMOOTH truth field and recovered it in
#: an 8-block space. Measured: the optimiser converged in 28 iterations to a
#: residual objective of 2.0e-5 and a shape deviation of 2.7e-2 -- not because the
#: gradient was wrong, but because the smooth truth is not representable in the
#: block basis at all, so the optimum is not attainable and the leftover is the
#: BASIS's approximation error. Gating that number would use a measurement of the
#: block basis to judge the correctness of a derivative, which is exactly the
#: mistake ADBC-BLT2-01 refused to make with its effective-mass cross-check (its
#: D3 is deliberately descriptive for the same reason). Making the truth piecewise
#: constant on the recovery's own basis makes the optimum attainable and the gate a
#: statement about the gradient again.
N_TRUE_BLOCKS_01 = 8


def theta_true_cells_01() -> np.ndarray:
    """The constructed oracle's coefficient field: a layered, strictly positive medium.

    Deterministic and closed-form rather than drawn: the recovery gate compares
    against it, and a gate whose target came out of a random stream is one
    transcription away from being ungradeable. Piecewise constant on
    `N_TRUE_BLOCKS_01` blocks so that it is EXACTLY representable at every N in the
    sweep that is a multiple of that -- see the constant's note for what the first
    version measured and why it was replaced.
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
    """N block parameters -> NCELL_01 cell values. The host-side reference.

    The candidate does this inside its differentiated function; this copy exists
    so the finite-difference arm, which never touches the candidate, expands the
    same way. Two implementations of one convention, deliberately, because a
    shared helper would make the agreement a fact about the helper.
    """
    params = np.asarray(params, dtype=np.float64)
    return np.repeat(params, NCELL_01 // n_blocks)


def obs_index_01() -> np.ndarray:
    return np.arange(0, NCELL_01, OBS_STRIDE_01, dtype=np.int64)


#: How many times FiPy has actually been asked to solve. Incremented by
#: `host_solve_01` and read by the drivers around a region.
#:
#: MEASURED, NOT ASSERTED. The frozen no-AD arm's cost is "two host solves per
#: parameter", which is obvious from the central-difference formula and is exactly
#: the kind of obvious thing this project has a rule about: a declared fact has to
#: come from the implementation being graded. The counter turns the arm's solve
#: count from an arithmetic claim into a reading.
_HOST_SOLVE_COUNT_01 = {"calls": 0}


def host_solve_count_01() -> int:
    return _HOST_SOLVE_COUNT_01["calls"]


def reset_host_solve_count_01() -> None:
    _HOST_SOLVE_COUNT_01["calls"] = 0


def host_solve_01(theta_cells, tolerance: float = LIN_TOL,
                  iterations: int = LIN_ITER, record: bool = False):
    """FiPy's own answer. The value the pre-gate compares against and the
    function the frozen no-AD arm takes central differences of."""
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
    """Half the summed squared misfit, computed entirely on the host.

    This is the function arm B differences. It goes through FiPy end to end, so
    the no-AD arm never touches the candidate package -- which is what makes it
    a control rather than a second reading of the same code.
    """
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
# ADBC-FIPY-02 -- differentiating a Picard fixed point
# =========================================================================

#: Twice the candidate package's own 8-cell T2 fixture, and smaller than fixture
#: 01's mesh. The mesh is not the swept axis here; the ITERATION COUNT is.
#:
#: SIZED BY A MEASURED FEASIBILITY WALL, NOT BY TASTE. The unrolled positive
#: control costs one dense Jacobian per iteration and, unrolled 32 deep, produces
#: a graph whose COMPILE time -- not its run time -- is the binding constraint. At
#: 24 cells a single such compile was measured at 5m55s and the sweep did not
#: finish inside its budget; at 16 cells the same sweep completes. The wall is
#: recorded here because it is itself a result: the naive route is not merely
#: memory-hungry at depth, it becomes expensive to even build, and that cost falls
#: on the strategy this problem exists to compare against.
NCELL_02 = 16

#: The unrolled control's COMPILER analysis is only run up to this K. Above it the
#: compile cost is the wall described above, and `compiled_temp_bytes` is a
#: descriptive quantity (spec section 4.2, D2) rather than the scored one. The
#: scored quantity -- `reverse_tape_bytes` -- needs no compilation and is measured
#: at every K, so the cap costs the gate nothing. Stated as a frozen constant so
#: that which points carry a compiler reading is a declared fact and not an
#: accident of how long a machine was willing to wait.
UNROLLED_COMPILE_K_CAP = 8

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

#: The iteration counts the memory curve is fitted over. Five points spanning a
#: factor of 16, geometric so the log-log fit is evenly weighted.
K_SWEEP_02 = (2, 4, 8, 16, 32)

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
    """The linear functional whose gradient is graded.

    A fixed pseudo-random vector rather than a sum: summing the solution field
    would make the functional invariant under permutations of the cells, and a
    gradient error that moved weight between neighbouring cells would cancel.
    """
    return np.asarray(np.random.default_rng(SEED + 2).normal(size=NCELL_02),
                      dtype=np.float64)


def host_sweep_02(theta, sweep_tol: float = SWEEP_TOL_02,
                  max_sweeps: int = MAX_SWEEPS_02, lin_tol: float = LIN_TOL,
                  record: bool = False):
    """Picard sweeps of D(phi) = theta (1 + phi^2) until the residual falls.

    This is the host's fixed point, reached by a different iteration from the
    candidate's. The value pre-gate is the statement that two different
    iterations find the same root; the science gate differences THIS function.
    """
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
# ADBC-FIPY-03 -- shape sensitivity to every vertex
# =========================================================================

#: 6 x 5 quadrilaterals: 42 vertices / 84 coordinates / 71 faces / 30 cells.
#: Sized by the arm that costs, which is the finite-difference one: it re-solves
#: on the host twice per coordinate per step, and the step scan multiplies that
#: again. 84 coordinates keeps an exhaustive five-step scan under a minute,
#: which is what "small enough for the FD arm to be run exhaustively" -- the
#: candidate draft's own condition -- has to mean in measured terms.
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

#: THE ADMISSIBLE PERTURBATION RANGE, DECLARED IN ADVANCE AND LOCATED BY
#: MEASUREMENT. The candidate draft's risk entry requires exactly this: "vertex
#: perturbations can invert or degenerate cells; the admissible perturbation range
#: must be declared in advance."
#:
#: The bound is not a guess. Running the step scan over this repo's default decade
#: grid, which starts at 1e-1, the geometric checker reported a minimum cell
#: volume of -0.10136 at that step: cells INVERT. At 1e-2 the minimum volume is
#: 0.00936, still positive though down from the base shape's 0.01027, and every
#: finer step is closer to the base shape than that.
#:
#: So the grid starts at 1e-2, and the excluded step is probed separately and
#: recorded rather than silently dropped -- the inversion is what makes the
#: declared bound a located fact instead of an assertion. Nothing is lost by the
#: restriction: the scan's valley sits at 1e-6, four decades inside the range.
FD_STEPS_03 = tuple(10.0 ** -k for k in range(2, 12))

#: Probed on its own so the snapshot can show WHY the grid starts where it does.
FD_STEP_EXCLUDED_03 = 1e-1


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
    """Face-normal norms, minimum face area and minimum cell volume, from the HOST.

    The candidate reports the same three through its capability; both are
    recorded, because the geometric gate is a statement about the SHAPE being
    admissible and a statement about the two implementations agreeing that it is.
    """
    mesh = mesh_03(vertex_coords)
    normals = np.asarray(mesh.faceNormals, dtype=np.float64)
    norms = np.sqrt(np.sum(normals * normals, axis=0))
    return {
        "max_abs_normal_norm_deviation": float(np.max(np.abs(norms - 1.0))),
        "min_face_area": float(np.min(np.asarray(mesh._faceAreas, dtype=np.float64))),
        "min_cell_volume": float(np.min(np.asarray(mesh.cellVolumes, dtype=np.float64))),
    }


# =========================================================================
# Shared descriptive helper
# =========================================================================

def fit_linear_slope(x, y) -> dict:
    """Least-squares slope of y against x, in the units y is measured in.

    Kept beside the log-log fit because for one of these problems the log-log
    exponent is the WEAKER reading. ADBC-FIPY-02's unrolled reverse tape is
    exactly affine in the iteration count -- measured 30424*K - 15216 bytes,
    reproducing all five points to the byte -- and a negative intercept pushes its
    log-log slope to 1.09 over the swept range even though the growth is exactly
    linear. Reporting only the exponent would make an exact result look like an
    approximate one, and would then need a loose tolerance to accommodate an
    artefact of the fit rather than of the thing measured.

    The slope here is "bytes per iteration", which is the quantity the O(1)
    versus O(K) claim is actually about.
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 2:
        return {"slope": None, "status": "fewer than two finite points"}
    slope, intercept = np.polyfit(x[ok], y[ok], 1)
    resid = y[ok] - (slope * x[ok] + intercept)
    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "n_points": int(ok.sum()),
        "max_abs_residual": float(np.max(np.abs(resid))),
        "range": float(np.max(y[ok]) - np.min(y[ok])),
        "points": {"x": x[ok].tolist(), "y": y[ok].tolist()},
    }


def fit_log_log_exponent(x, y) -> dict:
    """Least-squares slope of log(y) against log(x), with the residual kept.

    The scorable product of two of these problems is a scaling EXPONENT, which
    per the construction contract's section 4a is a structural, machine-
    independent property. The fit residual travels with the exponent because an
    exponent quoted without evidence that the points lie on a line is a number
    with a curve hidden behind it.
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ok = (x > 0) & (y > 0)
    if ok.sum() < 2:
        return {"exponent": None, "status": "fewer than two positive points"}
    lx, ly = np.log(x[ok]), np.log(y[ok])
    slope, intercept = np.polyfit(lx, ly, 1)
    predicted = slope * lx + intercept
    resid = ly - predicted
    denom = float(np.sum((ly - ly.mean()) ** 2))
    return {
        "exponent": float(slope),
        "prefactor": float(np.exp(intercept)),
        "n_points": int(ok.sum()),
        "max_abs_log_residual": float(np.max(np.abs(resid))),
        "r_squared": (float(1.0 - np.sum(resid ** 2) / denom) if denom > 0 else None),
        "points": {"x": x[ok].tolist(), "y": y[ok].tolist()},
        "excluded_non_positive": int((~ok).sum()),
    }
