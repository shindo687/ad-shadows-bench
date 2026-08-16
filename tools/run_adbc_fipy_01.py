"""ADBC-FIPY-01 driver: inverse diffusion coefficient, parameter count as the swept axis.

    python tools/run_adbc_fipy_01.py --measure     # pass 1, no verdicts
    python tools/run_adbc_fipy_01.py               # pass 2, graded

TWO PASSES, AND WHY THE FIRST ONE REFUSES TO JUDGE

The spec freezes the FORM of every gate and leaves its window to a dated append,
because charter section 5 forbids unmeasured constants. A window chosen after
seeing a verdict is not a window, so `--measure` runs every arm and reports the
deviations with NO verdict at all. The windows below are filled from that run,
appended to the spec under the same date, and only then is the graded pass run.

WHAT THIS PROBLEM MEASURES THAT THE PILOT PROBLEMS DO NOT

A scaling exponent. The construction contract's section 4a separates a scorable
structural exponent from a descriptive constant factor, and this is the first
problem in the repo whose product is the former. The exponent is fitted over five
values of N with the fit residual kept, because an exponent quoted without
evidence that the points lie on a line is a number with a curve behind it.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from ad_shadows_bench import fd, machine, pairing                     # noqa: E402
from ad_shadows_bench import fipy_fixture as fx                       # noqa: E402
import run_adbc_fipy_common as common                                 # noqa: E402

PROBLEM_ID = "ADBC-FIPY-01"
SPEC = "docs/problems/adbc-fipy-01.md"
CAPABILITY = "block_diffusivity_solve"

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Each is the measured worst case across the
#: whole N sweep plus a recorded margin. Revising one means a NEW dated append and a
#: NEW snapshot: charter section 5 makes snapshots append-only.
WINDOWS = {
    #: worst 1.310e-14 across the sweep, tightest margin 84x
    "G0_value_parity": {"atol": 1e-13, "rtol": 1e-12},
    #: worst 1.235e-13, tightest margin 18x
    "G1_adjoint_dot_product": {"atol": 1e-12, "rtol": 1e-12},
    #: worst 2.027e-14, tightest margin 54x
    "G2_scale_null_solution": {"atol": 1e-13, "rtol": 1e-12},
    #: worst 8.775e-15 against the CANCELLATION scale, tightest margin 37x
    "G2_scale_null_objective": {"atol": 1e-13, "rtol": 1e-12},
    #: worst 4.130e-10, tightest margin 5.3x. Much the loosest window here, and
    #: that is the point: it is set by the finite-difference floor rather than by
    #: machine precision, which is why the spec labels G3 the weaker gate. The
    #: modest margin is affordable because the quantity is deterministic -- the
    #: five valley errors came out bit-identical across two --measure passes.
    "G3_arm_a_vs_arm_b": {"atol": 1e-9, "rtol": 1e-8},
    #: worst 4.112e-07, margin 35x. Set by the OPTIMISER's convergence, not by the
    #: gradient's accuracy: the residual objective at the recovered point is
    #: 2.24e-15, i.e. the optimum really is attained. The gate says the gradient is
    #: usable, which is a different statement from G1/G2's exactness.
    "G4_recovery_in_scale_quotient": {"atol": 1e-6, "rtol": 1e-5},
    #: "compatible with 0" and "compatible with 1" for the two SCORED structural
    #: exponents. Measured: arm A's compiled-flop exponent is -1.8e-5 with a
    #: max log-residual of 1e-5, and arm B's host-solve exponent is exactly
    #: 1.000000 with residual 0. A half-width of 0.05 therefore leaves three
    #: orders of margin on the quantity being gated, and is four times tighter
    #: than the 0.20 an earlier draft carried when this gate was still scored on
    #: wall clock -- which is the point of moving it onto a structural count.
    "scaling_exponent_tolerance": 0.05,
}

#: Fixed probe vectors for the adjoint identity. Frozen so the gate is reproducible;
#: drawn from a seed distinct from every fixture seed so the probe cannot accidentally
#: align with the block structure it is probing.
PROBE_SEED = 20260820

#: Recovery gate controls, frozen before the run.
RECOVERY_N = 8
RECOVERY_MAXITER = 200
RECOVERY_FTOL = 1e-14
RECOVERY_GTOL = 1e-12


def _probe_vectors(n_blocks, n_cells):
    rng = np.random.default_rng(PROBE_SEED)
    return (rng.normal(size=n_blocks), rng.normal(size=n_cells))


def _host_objective_fn(n_blocks, obs_index, obs_values):
    def objective(params):
        return fx.host_objective_01(params, n_blocks, obs_index, obs_values)
    return objective


def _recover(gradient_fn, n_blocks, obs_index, obs_values, start):
    """L-BFGS-B on LOG parameters, driven by whichever gradient is handed in.

    Log parameterisation keeps the diffusivity positive without a constraint that
    would put an active set between the gradient and the optimiser; the chain rule
    dJ/dq = p * dJ/dp is applied here, on the bench side, so both the AD-driven and
    the FD-driven recovery see exactly the same transformation.
    """
    from scipy.optimize import minimize
    host = _host_objective_fn(n_blocks, obs_index, obs_values)
    calls = {"objective": 0, "gradient": 0}

    def fun(q):
        calls["objective"] += 1
        return host(np.exp(q))

    def jac(q):
        calls["gradient"] += 1
        p = np.exp(q)
        return np.asarray(gradient_fn(p), dtype=np.float64) * p

    t0 = time.perf_counter()
    result = minimize(fun, np.log(np.asarray(start, dtype=np.float64)),
                      jac=jac, method="L-BFGS-B",
                      options={"maxiter": RECOVERY_MAXITER, "ftol": RECOVERY_FTOL,
                               "gtol": RECOVERY_GTOL})
    elapsed = time.perf_counter() - t0
    recovered = np.exp(result.x)
    truth = fx.block_params_true_01(n_blocks)

    # The scale quotient. Section 2.1 of the spec proves the overall scale is an
    # EXACT null direction of the data, so comparing the fields themselves would be
    # asking for a quantity the data cannot determine. Both sides are normalised to
    # unit mean and the residual scale ratio is reported beside the gate.
    recovered_shape = recovered / recovered.mean()
    truth_shape = truth / truth.mean()
    return {
        "n_blocks": n_blocks,
        "converged": bool(result.success),
        "status": str(result.message),
        "n_iterations": int(result.nit),
        "objective_calls": calls["objective"],
        "gradient_calls": calls["gradient"],
        "final_objective": float(result.fun),
        "seconds": elapsed,
        "recovered": recovered.tolist(),
        "truth": truth.tolist(),
        "recovered_shape": recovered_shape.tolist(),
        "truth_shape": truth_shape.tolist(),
        "max_abs_shape_deviation": common.max_abs(recovered_shape, truth_shape),
        "scale_ratio_recovered_over_truth": float(recovered.mean() / truth.mean()),
        "scale_note": ("the scale ratio is NOT a gate: section 2.1 of the spec proves "
                       "v(c*theta) = v(theta) exactly, so the data cannot determine it. "
                       "It is reported so a reader can see how far the optimiser drifted "
                       "along a direction that costs nothing."),
        "optimiser": {"method": "L-BFGS-B", "on": "log parameters",
                      "maxiter": RECOVERY_MAXITER, "ftol": RECOVERY_FTOL,
                      "gtol": RECOVERY_GTOL},
    }


#: Contributed to the shared registry at startup. The capability Protocol lives
#: in adapters/capabilities_fipy_block_diffusivity.py and the implementation in
#: adapters/candidates/fipy_ad_block_diffusivity.py, per the layout the integrator set on
#: 2026-08-16. Registering here rather than in registry.py is what lets a new
#: capability arrive without editing a module several problems share.
def _register():
    from adapters.candidates.fipy_ad_block_diffusivity import build
    common.register_candidate(CAPABILITY, "fipy-ad", build)


def run(measure_only: bool, repetitions: int, candidate=None):
    _register()
    adapter, selection = common.resolve_candidate(CAPABILITY, candidate)

    constants = fx.constants_01()
    state = adapter.prepare(constants)              # outside every timed region
    obs_index, obs_values = fx.obs_index_01(), fx.obs_values_01()
    n_cells = constants["n_cells"]

    _, solver_record = fx.host_solve_01(fx.theta_true_cells_01(), record=True)

    per_n = []
    for n_blocks in fx.N_BLOCKS_SWEEP:
        params = fx.params_start_01(n_blocks)

        # ---- G0 value parity -------------------------------------------------
        shadow_v = adapter.solution(state, params, n_blocks)
        host_v = fx.host_solve_01(fx.expand_blocks(params, n_blocks))
        parity = common.max_abs(shadow_v, host_v)

        # ---- G1 adjoint dot-product identity ---------------------------------
        tangent, cotangent = _probe_vectors(n_blocks, n_cells)
        forward = adapter.jvp(state, params, n_blocks, tangent)
        reverse = adapter.vjp(state, params, n_blocks, cotangent)
        lhs = float(np.dot(cotangent, forward))
        rhs = float(np.dot(reverse, tangent))

        # ---- G2 scale-invariance null direction ------------------------------
        # The Jacobian must annihilate theta itself. At the solution level the
        # tangent is the CELL field; at the objective level it is the parameter
        # vector, and the two are different readings so both are taken.
        null_solution = adapter.jvp(state, params, n_blocks, params)
        gradient = adapter.objective_gradient(state, params, n_blocks,
                                              obs_index, obs_values)
        null_objective = float(np.dot(gradient, params))

        # ---- G3 arm A vs arm B, with the full step scan -----------------------
        host_objective = _host_objective_fn(n_blocks, obs_index, obs_values)
        scan = fd.scan(lambda h: fd.central_gradient(host_objective, params, h),
                       gradient)

        # ---- D3 conditioning of the differentiated operator -------------------
        # The only data-dependent control flow on the path is LU pivoting, which is
        # not a branch of the solve map; the meaningful proximity reading is how
        # close the operator is to singular. Assembled through the host constants
        # so this is a property of the graded configuration, not of a rebuild.
        theta_cells = fx.expand_blocks(params, n_blocks)
        conductance = (theta_cells[constants["id2"]] - theta_cells[constants["id1"]])
        conductance = (conductance * constants["alpha"] + theta_cells[constants["id1"]])
        conductance = conductance * constants["face_areas"] / constants["cell_distances"]
        operator = np.zeros((n_cells, n_cells))
        for face in constants["interior_faces"]:
            p, q = int(constants["id1"][face]), int(constants["id2"][face])
            operator[p, p] -= conductance[face]; operator[p, q] += conductance[face]
            operator[q, q] -= conductance[face]; operator[q, p] += conductance[face]
        for face in constants["dirichlet_faces"]:
            p = int(constants["id1"][face])
            operator[p, p] -= conductance[face]
        condition_number = float(np.linalg.cond(operator))

        block = {
            "n_blocks": n_blocks,
            "n_cells": n_cells,
            "params_start": params.tolist(),
            "arm_a_gradient": gradient.tolist(),
            "arm_a_gradient_absmax": common.max_abs(gradient),
            "G0_value_parity": {"measured_abs_deviation": parity,
                                "scale_max_abs_solution": common.max_abs(host_v)},
            "G1_adjoint_dot_product": {
                "lhs_forward": lhs, "rhs_reverse": rhs,
                "measured_abs_deviation": abs(lhs - rhs),
                "meaning": ("<u, J w> from forward mode against <J^T u, w> from "
                            "reverse mode: one exact identity, no external reference, "
                            "no finite difference"),
            },
            "G2_scale_null_direction": {
                "solution_level_max_abs": common.max_abs(null_solution),
                "solution_level_scale": common.max_abs(host_v),
                "objective_level_abs": abs(null_objective),
                "objective_level_cancellation_scale": float(
                    np.sum(np.abs(gradient * params))),
                "meaning": ("A(theta) and b(theta) are both homogeneous of degree one, "
                            "so v(c*theta) = v(theta) exactly and J annihilates theta"),
            },
            "G3_arm_a_vs_arm_b": {
                "fd_scan": scan,
                "measured_abs_deviation": (scan["oracle_tuned"]["abs_err_vs_analytic"]
                                           if scan["oracle_tuned"] else None),
                "scale_max_abs_gradient": common.max_abs(gradient),
            },
            "D3_operator_condition_number": condition_number,
        }
        per_n.append(block)

    # ---- scaling measurement, paired and interleaved --------------------------
    scaling = []
    for block in per_n:
        n_blocks = block["n_blocks"]
        params = np.asarray(block["params_start"])
        step = block["G3_arm_a_vs_arm_b"]["fd_scan"]["oracle_tuned"]["h"]
        host_objective = _host_objective_fn(n_blocks, obs_index, obs_values)
        compiled = adapter.compiled_objective_gradient(state, n_blocks,
                                                       obs_index, obs_values)
        import jax.numpy as jnp
        compiled_args = jnp.asarray(params)

        arms = {
            "A_shadow_ad": (lambda p=params, n=n_blocks:
                            adapter.objective_gradient(state, p, n, obs_index, obs_values)),
            "B_tuned_fd": (lambda p=params, h=step:
                           fd.central_gradient(host_objective, p, h)),
        }
        timing = pairing.paired_timing(arms, repetitions=repetitions)
        timing["ratios"] = pairing.ratios(timing, "A_shadow_ad")

        # The structural counts, both MEASURED. Arm A's from the compiler's own
        # analysis of the compiled gradient; arm B's from a counter inside the host
        # solve itself, so "two solves per parameter" is a reading rather than an
        # arithmetic claim about a formula.
        structure = adapter.gradient_cost_structure(state, params, n_blocks,
                                                    obs_index, obs_values)
        fx.reset_host_solve_count_01()
        fd.central_gradient(host_objective, params, step)
        arm_b_solves = fx.host_solve_count_01()

        compiled_samples = []
        for _ in range(repetitions):
            start = time.perf_counter()
            np.asarray(compiled(compiled_args))
            compiled_samples.append(time.perf_counter() - start)

        scaling.append({
            "n_blocks": n_blocks,
            "arm_b_step_used": step,
            "timing": timing,
            "D5_compiled_arm_a": {
                "median_seconds": float(np.median(compiled_samples)),
                "samples_seconds": compiled_samples,
                "note": ("jax.jit compiled once OUTSIDE the timed region, exactly as "
                         "`prepare` is. Reported to separate the candidate's per-call "
                         "Python tracing -- a constant factor -- from the adjoint's "
                         "own scaling. Not a capability method; see the adapter."),
            },
            "structural_cost": {
                "arm_a": dict(structure, note=(
                    "operation count of the COMPILED gradient program, read from the "
                    "compiler's analysis. Machine-independent: this is the quantity "
                    "construction contract 4a puts in the scorable tier, and it is a "
                    "property of what runs rather than of how loaded the machine was")),
                "arm_b_host_solves_per_gradient": arm_b_solves,
                "arm_b_note": ("counted by a counter inside the host solve, not derived "
                               "from the central-difference formula"),
                "arm_b_predicted_by_formula": 2 * n_blocks,
                "arm_b_count_matches_formula": bool(arm_b_solves == 2 * n_blocks),
            },
        })

    exponents = {
        "scorable_structural": {
            "arm_a_compiled_flops": fx.fit_log_log_exponent(
                [s["n_blocks"] for s in scaling],
                [s["structural_cost"]["arm_a"]["flops"] for s in scaling]),
            "arm_b_host_solve_count": fx.fit_log_log_exponent(
                [s["n_blocks"] for s in scaling],
                [s["structural_cost"]["arm_b_host_solves_per_gradient"]
                 for s in scaling]),
            "expected": {"arm_a_compiled_flops": 0.0, "arm_b_host_solve_count": 1.0},
        },
        "descriptive_wall_clock": {
            "arm_a_eager": fx.fit_log_log_exponent(
                [s["n_blocks"] for s in scaling],
                [s["timing"]["arms"]["A_shadow_ad"]["median_seconds"] for s in scaling]),
            "arm_b": fx.fit_log_log_exponent(
                [s["n_blocks"] for s in scaling],
                [s["timing"]["arms"]["B_tuned_fd"]["median_seconds"] for s in scaling]),
            "arm_a_compiled": fx.fit_log_log_exponent(
                [s["n_blocks"] for s in scaling],
                [s["D5_compiled_arm_a"]["median_seconds"] for s in scaling]),
        },
        "reading": (
            "WHICH OF THESE IS THE SCORED PRODUCT, AND WHY IT IS NOT THE WALL CLOCK. "
            "Construction contract section 4a puts a 'machine-independent structural "
            "property' in the scorable tier. A wall clock is by definition not one: it "
            "carries whatever else the machine was doing, and this repo has already "
            "been wrong about that once -- the pilot problems' first graded passes were "
            "launched concurrently and had to be redone. The scored exponents are "
            "therefore the structural ones, both MEASURED: arm A's from the compiler's "
            "analysis of the compiled gradient program, arm B's from a counter inside "
            "the host solve. The wall-clock fits are reported beside them with their "
            "residuals and the sampled machine load, as corroboration whose quality the "
            "reader can judge rather than as the claim."),
    }

    # ---- G4 recovery ----------------------------------------------------------
    recovery_start = fx.params_start_01(RECOVERY_N)
    recovery_ad = _recover(
        lambda p: adapter.objective_gradient(state, p, RECOVERY_N, obs_index, obs_values),
        RECOVERY_N, obs_index, obs_values, recovery_start)

    fd_step = next(b for b in per_n if b["n_blocks"] == RECOVERY_N)
    fd_step = fd_step["G3_arm_a_vs_arm_b"]["fd_scan"]["oracle_tuned"]["h"]
    host_objective = _host_objective_fn(RECOVERY_N, obs_index, obs_values)
    recovery_fd = _recover(
        lambda p: fd.central_gradient(host_objective, p, fd_step),
        RECOVERY_N, obs_index, obs_values, recovery_start)
    recovery_fd["fd_step_used"] = fd_step
    recovery_fd["host_solves_used"] = int(
        recovery_fd["objective_calls"] + 2 * RECOVERY_N * recovery_fd["gradient_calls"])

    # The same recovery again with the COMPILED candidate gradient. Without this row
    # the utility comparison is dominated by the candidate's per-call Python tracing
    # -- a framework constant, not the adjoint -- and at this small N that constant
    # is large enough to reverse the ordering. Reporting only the eager row would be
    # as misleading as reporting only the compiled one.
    import jax.numpy as jnp
    compiled_gradient = adapter.compiled_objective_gradient(
        state, RECOVERY_N, obs_index, obs_values)
    compiled_gradient(jnp.asarray(recovery_start))          # compile, untimed
    recovery_compiled = _recover(
        lambda p: np.asarray(compiled_gradient(jnp.asarray(p))),
        RECOVERY_N, obs_index, obs_values, recovery_start)

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": common.spec_identity(SPEC),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "scoring_contract": ("MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md "
                             "section 4a -- scorable scaling exponent tier"),
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(["fipy", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(), **selection),
        "arm_policy": common.two_arm_policy(),
        "host": {
            "mesh": "Grid1D, %d cells, non-uniform dx from default_rng(%d), unit domain"
                    % (fx.NCELL_01, fx.SEED),
            "dx": fx.DXS_01.tolist(),
            "dirichlet_values": fx.DIRICHLET_01,
            "linear_solver": "LinearPCGSolver(tolerance=%g, iterations=%d)"
                             % (fx.LIN_TOL, fx.LIN_ITER),
            "solver_record_at_truth": solver_record,
            "theta_true_cells": fx.theta_true_cells_01().tolist(),
            "observation_cells": obs_index.tolist(),
            "observation_values": obs_values.tolist(),
            "n_blocks_sweep": list(fx.N_BLOCKS_SWEEP),
        },
        "per_n": per_n,
        "scaling": scaling,
        "scaling_exponents": exponents,
        "G4_recovery_ad_driven": recovery_ad,
        "D4_recovery_fd_driven": dict(
            recovery_fd,
            reading=("the utility statement this problem actually makes: the same "
                     "recovery, driven by the no-AD arm, and what it cost in host "
                     "solves. This is the comparison a single-point speed ratio "
                     "cannot express.")),
        "D5_recovery_compiled_ad_driven": dict(
            recovery_compiled,
            reading=("the same recovery with the candidate's gradient compiled once "
                     "outside the loop. Reported because at this N the eager path's "
                     "per-call tracing is the dominant constant and reverses the "
                     "wall-clock ordering against the no-AD arm; the three rows "
                     "together are the honest utility statement, and any one of them "
                     "alone is not.")),
        "graded_domain_distance": {
            "candidate_ci_t2_fixture": {
                "mesh": "Grid1D(dx=[0.20,0.35,0.15,0.40,0.25,0.30,0.10,0.45])",
                "n_cells": 8,
                "differentiated_wrt": "per-cell coefficient field, 8 components",
                "graded_product": "full Jacobian dv/dtheta",
                "linear_tolerance": 1e-13,
            },
            "this_problem": {
                "n_cells": fx.NCELL_01,
                "differentiated_wrt": "N block parameters, N in %s" % (list(fx.N_BLOCKS_SWEEP),),
                "graded_product": "gradient of a scalar misfit objective",
                "linear_tolerance": fx.LIN_TOL,
                "axis_absent_from_ci": "parameter count as a swept variable",
            },
        },
        "non_claims": [
            "no reproduction of any published inversion is claimed",
            ("the constant factors and absolute seconds are not claimed to extrapolate "
             "to other hardware, mesh sizes or N ranges; only the scaling exponent is "
             "claimed, and only over the measured N in [4, 64]"),
            ("the recovery gate is stated in the scale quotient; the problem does not "
             "claim the inverse problem is well posed"),
            "LKM node ids are transcribed, not verified; no WTN edge is claimed to exist",
        ],
    }

    if not measure_only:
        verdicts = {}
        for block in per_n:
            key = "N=%d" % block["n_blocks"]
            g0 = block["G0_value_parity"]
            g1 = block["G1_adjoint_dot_product"]
            g2 = block["G2_scale_null_direction"]
            g3 = block["G3_arm_a_vs_arm_b"]
            verdicts[key] = {
                "G0_value_parity": common.window(
                    g0["measured_abs_deviation"], WINDOWS["G0_value_parity"]["atol"],
                    WINDOWS["G0_value_parity"]["rtol"], g0["scale_max_abs_solution"]),
                "G1_adjoint_dot_product": common.window(
                    g1["measured_abs_deviation"],
                    WINDOWS["G1_adjoint_dot_product"]["atol"],
                    WINDOWS["G1_adjoint_dot_product"]["rtol"], abs(g1["lhs_forward"])),
                "G2_scale_null_solution": common.window(
                    g2["solution_level_max_abs"],
                    WINDOWS["G2_scale_null_solution"]["atol"],
                    WINDOWS["G2_scale_null_solution"]["rtol"], g2["solution_level_scale"]),
                "G2_scale_null_objective": common.window(
                    g2["objective_level_abs"],
                    WINDOWS["G2_scale_null_objective"]["atol"],
                    WINDOWS["G2_scale_null_objective"]["rtol"],
                    g2["objective_level_cancellation_scale"]),
                "G3_arm_a_vs_arm_b": common.window(
                    g3["measured_abs_deviation"], WINDOWS["G3_arm_a_vs_arm_b"]["atol"],
                    WINDOWS["G3_arm_a_vs_arm_b"]["rtol"], g3["scale_max_abs_gradient"]),
            }
        verdicts["G4_recovery_in_scale_quotient"] = common.window(
            recovery_ad["max_abs_shape_deviation"],
            WINDOWS["G4_recovery_in_scale_quotient"]["atol"],
            WINDOWS["G4_recovery_in_scale_quotient"]["rtol"],
            float(np.max(np.abs(recovery_ad["truth_shape"]))))

        tol = WINDOWS["scaling_exponent_tolerance"]
        structural = exponents["scorable_structural"]
        arm_a_exp = structural["arm_a_compiled_flops"]["exponent"]
        arm_b_exp = structural["arm_b_host_solve_count"]["exponent"]
        detector_sensitive = bool(abs(arm_b_exp - 1.0) <= tol)
        verdicts["scorable_scaling_exponents"] = {
            "tolerance_half_width": tol,
            "arm_a_compiled_flops_exponent": arm_a_exp,
            "arm_a_compatible_with_0": bool(abs(arm_a_exp) <= tol),
            "arm_a_fit_max_abs_log_residual":
                structural["arm_a_compiled_flops"]["max_abs_log_residual"],
            "arm_b_host_solve_exponent": arm_b_exp,
            "detector_sensitivity_compatible_with_1": detector_sensitive,
            "detector_note": ("arm B is the positive control for this measurement, the "
                              "same role the unrolled instrument plays in ADBC-FIPY-02: "
                              "an exponent of 0 for arm A means nothing unless the same "
                              "measurement reports 1 for a route that genuinely grows. "
                              "If arm B is not near 1 this gate fails as a whole."),
            "pass": bool(abs(arm_a_exp) <= tol and detector_sensitive),
        }
        snapshot["verdicts"] = verdicts
        snapshot["windows_used"] = WINDOWS
        snapshot["all_gates_pass"] = bool(
            all(v["pass"] for n in per_n
                for v in verdicts["N=%d" % n["n_blocks"]].values())
            and verdicts["G4_recovery_in_scale_quotient"]["pass"]
            and verdicts["scorable_scaling_exponents"]["pass"])
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true",
                        help="report measurements with no verdicts (window-finding pass)")
    parser.add_argument("--repetitions", type=int, default=7)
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
