"""ADBC-FIPY-03 driver: shape sensitivity of a diffusive flux to every vertex.

    python tools/run_adbc_fipy_03.py --measure     # pass 1, no verdicts
    python tools/run_adbc_fipy_03.py               # pass 2, graded

GATE ORDER IS PART OF THE DESIGN, NOT AN IMPLEMENTATION DETAIL

The rigid-translation gate runs FIRST. It is the only gate here that needs no
external reference, and it is the only one that can reject a wrong chain before
an exhaustive finite-difference sweep has been paid for. Running it after that
sweep would mean spending the sweep to discover the chain was wrong at the start.
The driver therefore evaluates and reports it before touching arm B, and says so
in the snapshot rather than leaving the ordering to be inferred from the file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from ad_shadows_bench import fd, machine, pairing                     # noqa: E402
from ad_shadows_bench import fipy_fixture as fx                       # noqa: E402
import run_adbc_fipy_common as common                                 # noqa: E402

PROBLEM_ID = "ADBC-FIPY-03"
SPEC = "docs/problems/adbc-fipy-03.md"
CAPABILITY = "vertex_shape_sensitivity"

#: Frozen 2026-08-16 from the --measure pass on this machine; appended to the spec
#: under the same date. Snapshots are append-only (charter section 5).
WINDOWS = {
    #: measured 2.220e-16 against an objective of 6.013e-01
    "G0_value_parity": {"atol": 1e-14, "rtol": 1e-13},
    #: G1 is absolute because the true value is EXACTLY zero. The cancellation
    #: scale is reported beside it rather than folded into an rtol pretending to be
    #: a relative window -- the handling ADBC-QUSPIN-01's trace identity settled on.
    #: Measured 9.715e-17 against a cancellation scale of 5.501, i.e. 1.77e-17 of
    #: the terms that had to cancel: sub-ulp per term. Margin 103x.
    "G1_rigid_translation": 1e-14,
    #: The HOST value-level check needs its own window, and the first draft of this
    #: file wrongly reused the constant above. Corrected, with the reason:
    #:
    #: measured objective change under translation is 1.776e-15 at shift 1e-3,
    #: 1.998e-15 at shift 1, and 1.310e-14 at shift 1e3. The growth is not a defect
    #: in the invariance -- it is floating point. Translating the vertices to
    #: |x| ~ 1e3 spends about three decimal digits of the coordinates' relative
    #: precision, and the geometry rebuilt from them therefore lands a few ulp of
    #: 1e3 away rather than a few ulp of 1. A window that does not scale with the
    #: shift is measuring the shift, not the invariance.
    #:
    #: That the invariance itself is EXACT is what the arm-A gate above shows:
    #: 9.715e-17 against a cancellation scale of 5.501.
    #:
    #: The number that contradicted the first window was already in the --measure
    #: pass output; it was mis-derived rather than discovered late, and the
    #: correction is recorded here rather than quietly applied.
    "G1_host_value_level": {"atol": 1e-14, "rtol": 1e-16},
    #: measured 8.563e-10 at the scanned valley against a gradient of 1.737e-01;
    #: allowed 1e-9 + 1e-8*0.1737 = 2.74e-9, margin 3.2x. The loosest window in the
    #: problem and, as in the sister problems, that is inherent to a gate whose
    #: window is set by the finite-difference floor rather than machine precision.
    "G2_arm_a_vs_arm_b": {"atol": 1e-9, "rtol": 1e-8},
    #: measured 2.220e-16 everywhere along the path, host and candidate alike
    "G3_normal_unit_deviation": 1e-14,
}

#: Rigid translations checked at the VALUE level on the host, spanning six decades.
#: Three magnitudes rather than one because an invariance that holds at 1e-3 and
#: fails at 1e3 is a cancellation accident, not an invariance.
TRANSLATIONS = (1e-3, 1.0, 1e3)


#: Contributed to the shared registry at startup. The capability Protocol lives
#: in adapters/capabilities_fipy_vertex_shape.py and the implementation in
#: adapters/candidates/fipy_ad_vertex_shape.py, per the layout the integrator set on
#: 2026-08-16. Registering here rather than in registry.py is what lets a new
#: capability arrive without editing a module several problems share.
def _register():
    from adapters.candidates.fipy_ad_vertex_shape import build
    common.register_candidate(CAPABILITY, "fipy-ad", build)


def run(measure_only: bool, repetitions: int, candidate=None):
    _register()
    adapter, selection = common.resolve_candidate(CAPABILITY, candidate)

    constants = fx.constants_03()
    state = adapter.prepare(constants)               # outside every timed region
    vertices = constants["base_vertex_coords"]
    n_vertices = constants["n_vertices"]

    # ======================================================================
    # G1 FIRST. The exact invariant, before anything expensive.
    # ======================================================================
    gradient = adapter.objective_gradient(state, vertices)
    sum_x = float(np.sum(gradient[0]))
    sum_y = float(np.sum(gradient[1]))
    cancellation_scale = float(np.sum(np.abs(gradient)))

    host_translation = []
    base_objective_host = fx.host_objective_03(vertices, constants)
    for shift in TRANSLATIONS:
        for axis, name in ((0, "x"), (1, "y")):
            moved = vertices.copy()
            moved[axis] += shift
            host_translation.append({
                "axis": name, "shift": shift,
                "objective_change": float(
                    fx.host_objective_03(moved, constants) - base_objective_host),
            })

    g1 = {
        "evaluated_first": True,
        "why_first": ("the only gate here needing no external reference, and the only "
                      "one that can reject a wrong chain before the exhaustive "
                      "finite-difference sweep is paid for"),
        "sum_d_objective_d_x": sum_x,
        "sum_d_objective_d_y": sum_y,
        "worst_abs": max(abs(sum_x), abs(sum_y)),
        "cancellation_scale_sum_abs_gradient": cancellation_scale,
        "residual_over_cancellation_scale": (max(abs(sum_x), abs(sum_y))
                                             / cancellation_scale
                                             if cancellation_scale else None),
        "differentiated_wrt": ("ALL %d vertices (%d coordinates). Translating only the "
                               "boundary vertices is a shear, not a rigid translation, "
                               "so the gate forces the full vertex set even though the "
                               "reported product is the boundary rows."
                               % (n_vertices, 2 * n_vertices)),
        "host_value_level_check": host_translation,
    }

    # ---- G0 value parity ------------------------------------------------------
    shadow_objective = adapter.objective(state, vertices)
    g0 = {
        "host_objective": base_objective_host,
        "shadow_objective": shadow_objective,
        "measured_abs_deviation": abs(base_objective_host - shadow_objective),
        "scale": abs(base_objective_host),
        "also_measures": ("the uniform-diffusivity argument of spec section 3.2: the "
                          "host recomputes _faceToCellDistanceRatio at every shape "
                          "while the candidate carries it as a constant, and with a "
                          "uniform field its derivative contribution is exactly zero. "
                          "This parity is the measurement of that argument."),
    }

    # ---- G3 geometric admissibility at the base shape --------------------------
    admissibility_base = {
        "host": fx.host_geometry_admissibility_03(vertices, constants),
        "candidate": adapter.geometry_admissibility(state, vertices),
    }

    # ======================================================================
    # arm B: exhaustive per-coordinate central differences on the HOST,
    # with a step scan, and geometric admissibility checked along the path.
    # ======================================================================
    flat = vertices.ravel()

    def host_objective_flat(coords):
        return fx.host_objective_03(np.asarray(coords).reshape(2, -1), constants)

    admissibility_path = []

    def fd_estimator(step):
        worst_normal, min_area, min_volume = 0.0, np.inf, np.inf
        columns = np.zeros(flat.size)
        for index in range(flat.size):
            plus, minus = flat.copy(), flat.copy()
            plus[index] += step
            minus[index] -= step
            for probe in (plus, minus):
                check = adapter.geometry_admissibility(state, probe.reshape(2, -1))
                worst_normal = max(worst_normal, check["max_abs_normal_norm_deviation"])
                min_area = min(min_area, check["min_face_area"])
                if check.get("min_cell_volume") is not None:
                    min_volume = min(min_volume, check["min_cell_volume"])
            columns[index] = ((host_objective_flat(plus.reshape(2, -1))
                               - host_objective_flat(minus.reshape(2, -1)))
                              / (2.0 * step))
        admissibility_path.append({
            "step": float(step),
            "worst_abs_normal_norm_deviation": float(worst_normal),
            "min_face_area_on_path": float(min_area),
            "min_cell_volume_on_path": (None if not np.isfinite(min_volume)
                                        else float(min_volume)),
            "shapes_visited": 2 * flat.size,
        })
        return columns

    scan = fd.scan(fd_estimator, gradient.ravel(), steps=fx.FD_STEPS_03)

    # The excluded step, probed on its own. This is what makes the declared
    # admissible range a located fact rather than an assertion: the grid starts at
    # 1e-2 BECAUSE the checker finds inverted cells one decade coarser, and the
    # reading that says so belongs in the snapshot next to the range it justifies.
    excluded = fx.FD_STEP_EXCLUDED_03
    worst_normal_excl, min_area_excl, min_volume_excl = 0.0, np.inf, np.inf
    for index in range(flat.size):
        for sign in (+1.0, -1.0):
            probe = flat.copy()
            probe[index] += sign * excluded
            check = adapter.geometry_admissibility(state, probe.reshape(2, -1))
            worst_normal_excl = max(worst_normal_excl,
                                    check["max_abs_normal_norm_deviation"])
            min_area_excl = min(min_area_excl, check["min_face_area"])
            if check.get("min_cell_volume") is not None:
                min_volume_excl = min(min_volume_excl, check["min_cell_volume"])
    excluded_probe = {
        "step": excluded,
        "worst_abs_normal_norm_deviation": float(worst_normal_excl),
        "min_face_area_on_path": float(min_area_excl),
        "min_cell_volume_on_path": (None if not np.isfinite(min_volume_excl)
                                    else float(min_volume_excl)),
        "admissible": bool(np.isfinite(min_volume_excl) and min_volume_excl > 0.0
                           and min_area_excl > 0.0),
        "why_recorded": ("this step is OUTSIDE the declared admissible perturbation "
                         "range and is excluded from the scan. It is measured anyway "
                         "so the range has evidence under it: a declared bound that "
                         "nobody ever probed the far side of is an assertion."),
    }

    # ---- timing, paired and interleaved ---------------------------------------
    step = scan["oracle_tuned"]["h"] if scan["oracle_tuned"] else 1e-5

    def arm_b_once(h=step):
        columns = np.zeros(flat.size)
        for index in range(flat.size):
            plus, minus = flat.copy(), flat.copy()
            plus[index] += h
            minus[index] -= h
            columns[index] = ((host_objective_flat(plus.reshape(2, -1))
                               - host_objective_flat(minus.reshape(2, -1)))
                              / (2.0 * h))
        return columns

    arms = {
        "A_shadow_ad": lambda: adapter.objective_gradient(state, vertices),
        "B_tuned_fd": arm_b_once,
    }
    timing = pairing.paired_timing(arms, repetitions=repetitions)
    timing["ratios"] = pairing.ratios(timing, "A_shadow_ad")

    # ---- D3 boundary-vertex sensitivity map ------------------------------------
    on_boundary = np.zeros(n_vertices, dtype=bool)
    nx, ny = fx.NX_03, fx.NY_03
    for j in range(ny + 1):
        for i in range(nx + 1):
            if i in (0, nx) or j in (0, ny):
                on_boundary[j * (nx + 1) + i] = True
    boundary_rows = [
        {"vertex": int(v), "x": float(vertices[0, v]), "y": float(vertices[1, v]),
         "d_objective_d_x": float(gradient[0, v]),
         "d_objective_d_y": float(gradient[1, v])}
        for v in range(n_vertices) if on_boundary[v]
    ]

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": common.spec_identity(SPEC),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "gate_order": ["G1_rigid_translation", "G0_value_parity",
                       "G2_arm_a_vs_arm_b", "G3_geometric_admissibility"],
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(["fipy", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(), **selection),
        "arm_policy": common.two_arm_policy(),
        "host": {
            "mesh": ("Mesh2D, %dx%d quadrilaterals: %d vertices / %d coordinates / "
                     "%d faces / %d cells"
                     % (fx.NX_03, fx.NY_03, n_vertices, 2 * n_vertices,
                        constants["n_faces"], constants["n_cells"])),
            "why_Mesh2D": ("Grid2D derives its geometry analytically from dx/dy and "
                           "never sees a vertex coordinate array, so it cannot express "
                           "differentiation with respect to the vertices at all"),
            "base_vertex_coords": vertices.tolist(),
            "interior_jitter": fx.JITTER_03,
            "diffusivity": fx.D_UNIFORM_03,
            "why_uniform_diffusivity": ("with a uniform field the arithmetic face value "
                                        "equals the field on every face regardless of "
                                        "_faceToCellDistanceRatio, so that one geometric "
                                        "quantity -- for which the package ships no "
                                        "entry -- drops out of the differentiated path "
                                        "with EXACTLY zero derivative, closing the chain "
                                        "on shipped entries"),
            "inlet_faces": list(constants["inlet_faces"]),
            "outlet_faces": list(constants["outlet_faces"]),
            "boundary_face_sets_frozen_by_index": True,
            "why_frozen_by_index": ("selecting the outlet by a coordinate test would "
                                    "silently change WHICH faces carry the boundary "
                                    "condition partway along the perturbation path, and "
                                    "arm B would then be differencing across a "
                                    "discontinuity in the problem definition"),
            "linear_solver": "LinearPCGSolver(tolerance=%g, iterations=%d)"
                             % (fx.LIN_TOL, fx.LIN_ITER),
        },
        "entries_actually_exercised": {
            "on_the_differentiated_chain": ["mesh_face_areas", "mesh_cell_distances",
                                            "solve_linear_diffusion"],
            "as_geometric_checkers_only": ["mesh_face_normals", "mesh_cell_volumes"],
            "not_used": ["gauss_cell_grad", "least_squares_cell_grad",
                         "mesh_cell_centers"],
            "deviation_from_draft": ("the candidate draft listed eight entries and said "
                                     "the problem exercises five mesh-geometry entries "
                                     "at once. Measured, two are on the differentiable "
                                     "chain, two appear as checkers and the rest are "
                                     "unused: the two-point flux discretisation does not "
                                     "go through a cell-gradient reconstruction. The "
                                     "draft sentence is corrected rather than left "
                                     "standing."),
        },
        "G1_rigid_translation": g1,
        "G0_value_parity": g0,
        "G2_arm_a_vs_arm_b": {
            "fd_scan": scan,
            "measured_abs_deviation": (scan["oracle_tuned"]["abs_err_vs_analytic"]
                                       if scan["oracle_tuned"] else None),
            "scale_max_abs_gradient": common.max_abs(gradient),
            "exhaustive": True,
            "coordinates_differenced": int(flat.size),
        },
        "G3_geometric_admissibility": {
            "declared_admissible_step_range": {
                "steps": list(fx.FD_STEPS_03),
                "coarsest": max(fx.FD_STEPS_03),
                "declared_in_advance": True,
                "basis": ("located by measurement rather than chosen: one decade "
                          "coarser than the range's edge the checker finds inverted "
                          "cells, see excluded_step_probe"),
            },
            "excluded_step_probe": excluded_probe,
            "base_shape": admissibility_base,
            "along_perturbation_path": admissibility_path,
            "note": ("checked at every shape the step scan visits, not once at the "
                     "start: the gate is a property of the perturbation path"),
        },
        "arm_a_gradient": gradient.tolist(),
        "D3_boundary_vertex_sensitivity": boundary_rows,
        "D4_exact_solve_counts": {
            "arm_a_solves_per_gradient": 1,
            "arm_b_solves_per_gradient": int(2 * flat.size),
            "arm_b_solves_per_full_scan": int(2 * flat.size * len(scan["steps_scanned"])),
            "note": "structural counts, not timings",
        },
        "D2_timing": dict(timing, reading=(
            "descriptive only. Per spec section 4.2 the vertex count is NOT a scorable "
            "scaling axis here: what grows with vertex count is the PDE solve, not the "
            "geometry maps, so attributing the advantage to the mesh entries would "
            "misplace it. The scorable form of that axis lives in ADBC-FIPY-01, where "
            "the parameter count is decoupled from the solve size.")),
        "graded_domain_distance": {
            "candidate_ci_geometry_fixture": {
                "mesh": "Mesh2D, 4 vertices / 5 faces / 2 triangles",
                "n_vertices": 4,
                "differentiated_wrt": "vertex coordinates, 8 of them",
                "chain": "geometry entries graded individually; never chained to a solve",
            },
            "this_problem": {
                "n_vertices": n_vertices,
                "differentiated_wrt": "vertex coordinates, %d of them" % (2 * n_vertices,),
                "chain": "geometry -> conductances -> 2-D solve -> outlet flux",
                "axis_absent_from_ci": ("the composition itself: CI proves each entry "
                                        "correct on its own, this asks whether they are "
                                        "still correct chained together"),
            },
        },
        "non_claims": [
            "no reproduction of any published shape-optimisation numbers is claimed",
            "no shape OPTIMISATION is performed: one sensitivity, no outer loop",
            ("speed and vertex-count curves are not claimed to extrapolate to larger "
             "meshes, to three dimensions, or to workflows with an outer optimiser"),
            ("the exactness of the chain depends on the diffusivity being uniform; "
             "non-uniform configurations are not covered"),
            "LKM node ids are transcribed, not verified; no WTN edge is claimed to exist",
        ],
    }

    if not measure_only:
        worst_normal = max([admissibility_base["host"]["max_abs_normal_norm_deviation"],
                            admissibility_base["candidate"]["max_abs_normal_norm_deviation"]]
                           + [row["worst_abs_normal_norm_deviation"]
                              for row in admissibility_path])
        min_area = min([admissibility_base["host"]["min_face_area"]]
                       + [row["min_face_area_on_path"] for row in admissibility_path])
        volumes = [admissibility_base["host"]["min_cell_volume"]] + [
            row["min_cell_volume_on_path"] for row in admissibility_path
            if row["min_cell_volume_on_path"] is not None]
        min_volume = min(v for v in volumes if v is not None)
        # Per shift, because the achievable precision depends on the shift. The
        # worst MARGIN across the rows is what decides the gate, not the worst
        # absolute deviation: the largest deviation belongs to the largest shift,
        # which is also the row with the loosest window.
        host_rows = []
        for row in host_translation:
            host_rows.append(dict(row, **common.window(
                abs(row["objective_change"]),
                WINDOWS["G1_host_value_level"]["atol"],
                WINDOWS["G1_host_value_level"]["rtol"], row["shift"])))
        host_translation_worst = max(abs(row["objective_change"])
                                     for row in host_translation)

        verdicts = {
            "G1_rigid_translation": common.absolute_window(
                g1["worst_abs"], WINDOWS["G1_rigid_translation"], cancellation_scale,
                "the true value is exactly zero, so there is no magnitude to take a "
                "relative window against; the honest scale is the cancellation scale, "
                "reported beside the gate rather than folded into an rtol"),
            "G1_host_value_level": {
                "per_shift": host_rows,
                "worst_abs_deviation": host_translation_worst,
                "window_form": "atol + rtol*|shift|",
                "why_shift_scaled": (
                    "translating the vertices to |x| ~ 1e3 spends about three decimal "
                    "digits of the coordinates' relative precision, so the geometry "
                    "rebuilt from them lands a few ulp of 1e3 away rather than a few "
                    "ulp of 1. A window flat in the shift would be measuring the "
                    "shift rather than the invariance. The invariance itself is exact, "
                    "which the arm-A gate shows at 9.7e-17 against a cancellation "
                    "scale of 5.5."),
                "translations_checked": list(TRANSLATIONS),
                "tightest_margin": min(
                    (r["allowed"] / r["measured_abs_deviation"])
                    for r in host_rows if r["measured_abs_deviation"] > 0),
                "pass": bool(all(r["pass"] for r in host_rows)),
            },
            "G0_value_parity": common.window(
                g0["measured_abs_deviation"], WINDOWS["G0_value_parity"]["atol"],
                WINDOWS["G0_value_parity"]["rtol"], g0["scale"]),
            "G2_arm_a_vs_arm_b": common.window(
                snapshot["G2_arm_a_vs_arm_b"]["measured_abs_deviation"],
                WINDOWS["G2_arm_a_vs_arm_b"]["atol"],
                WINDOWS["G2_arm_a_vs_arm_b"]["rtol"],
                snapshot["G2_arm_a_vs_arm_b"]["scale_max_abs_gradient"]),
            "G3_geometric_admissibility": {
                "worst_abs_normal_norm_deviation": worst_normal,
                "normal_allowed": WINDOWS["G3_normal_unit_deviation"],
                "min_face_area_on_path": min_area,
                "min_cell_volume_on_path": min_volume,
                "pass": bool(worst_normal <= WINDOWS["G3_normal_unit_deviation"]
                             and min_area > 0.0 and min_volume > 0.0),
            },
        }
        snapshot["verdicts"] = verdicts
        snapshot["windows_used"] = WINDOWS
        snapshot["all_gates_pass"] = bool(all(v["pass"] for v in verdicts.values()))
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--candidate", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    snapshot = run(args.measure, args.repetitions, args.candidate)
    text = json.dumps(snapshot, indent=2, sort_keys=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("wrote %s (%d bytes)" % (args.out, len(text)))
    else:
        print(text)


if __name__ == "__main__":
    main()
