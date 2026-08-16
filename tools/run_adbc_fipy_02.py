"""ADBC-FIPY-02 driver: differentiating a Picard fixed point without unrolling it.

    python tools/run_adbc_fipy_02.py --measure     # pass 1, no verdicts
    python tools/run_adbc_fipy_02.py               # pass 2, graded

THE SCORABLE PRODUCT IS A MEMORY EXPONENT, AND THE DETECTOR IS CALIBRATED

Construction contract section 4a puts "the gradient memory of an iterative solve
must not grow with the iteration count" in the scorable tier. Measuring O(1) for
the implicit route proves nothing on its own: an instrument that always reports a
constant would report exactly the same thing. The unrolled route -- built here
from the candidate's own residual function, and labelled an instrument rather
than an arm everywhere it appears -- supplies the second reading that makes the
first one evidence. If the instrument's exponent is not near 1, gate G4 fails as
a whole, because the measurement has been shown to be blind.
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

PROBLEM_ID = "ADBC-FIPY-02"
SPEC = "docs/problems/adbc-fipy-02.md"
CAPABILITY = "fixed_point_derivative"

#: Frozen 2026-08-16 from the --measure pass on this machine; appended to the spec
#: under the same date. Snapshots are append-only (charter section 5).
WINDOWS = {
    #: worst 4.519e-14 over the converged K, against a solution of order 1
    "G0_value_parity": {"atol": 1e-13, "rtol": 1e-12},
    #: worst 4.773e-10 at the scanned valley, against a gradient of order 3.9e-1.
    #: The loosest window here and, as in ADBC-FIPY-01's G3, that is inherent: it
    #: is set by the finite-difference floor, not by machine precision.
    "G1_arm_a_vs_arm_b": {"atol": 1e-9, "rtol": 1e-8},
    #: worst 5.940e-15
    "G2_k_independence": {"atol": 1e-14, "rtol": 1e-12},
    #: worst 5.218e-15
    "G3_implicit_vs_unrolled": {"atol": 1e-14, "rtol": 1e-12},
    #: The implicit route's tape growth, as a fraction of the growth the unrolled
    #: control shows on the same measurement. Measured: implicit 0 bytes per
    #: iteration (the tape is byte-identical, 15080 at every K, range 0), unrolled
    #: 30424 bytes per iteration with a linear-fit residual of 0 -- the unrolled
    #: tape is exactly 30424*K - 15216. The measured ratio is therefore 0 and any
    #: window at all passes; 0.01 is chosen as the loosest value that would still
    #: reject a route storing even one percent as much per iteration.
    "G4_implicit_over_unrolled_slope": 0.01,
    #: The detector has to be shown to grow LINEARLY, not just to grow: its
    #: linear-fit residual must be under this fraction of its slope. Measured
    #: residual is 0 against a slope of 30424.
    "G4_detector_linearity_residual_fraction": 0.05,
    #: Secondary only; see the verdict's `not_gated_because`.
    "G4_memory_exponent_tolerance": 0.20,
    #: The candidate's own residual norm below which its fixed point counts as
    #: converged. Measured: the residual norm falls 2.774e-01 (K=2), 1.836e-08
    #: (K=4), then 2.018e-14 (K=8) and stays at that floor. 1e-12 sits in the gap
    #: between the last unconverged point and the floor by six orders on either
    #: side, so K* is not sensitive to where in that gap the threshold is put.
    "converged_residual_threshold": 1e-12,
}


def _or_nan(value):
    """None -> nan, so a missing point drops out of a log-log fit instead of
    crashing it. `fit_log_log_exponent` excludes non-positive entries and counts
    how many it excluded, so the absence stays visible in the snapshot."""
    return float("nan") if value is None else float(value)


def _host_functional(theta):
    return fx.host_functional_02(theta, fx.weights_02())


#: Contributed to the shared registry at startup. The capability Protocol lives
#: in adapters/capabilities_fipy_fixed_point.py and the implementation in
#: adapters/candidates/fipy_ad_fixed_point.py, per the layout the integrator set on
#: 2026-08-16. Registering here rather than in registry.py is what lets a new
#: capability arrive without editing a module several problems share.
def _register():
    from adapters.candidates.fipy_ad_fixed_point import build
    common.register_candidate(CAPABILITY, "fipy-ad", build)


def run(measure_only: bool, repetitions: int, candidate=None):
    _register()
    adapter, selection = common.resolve_candidate(CAPABILITY, candidate)

    constants = fx.constants_02()
    state = adapter.prepare(constants)               # outside every timed region
    theta, weights = fx.theta_02(), fx.weights_02()

    host_solution, host_record = fx.host_sweep_02(theta, record=True)

    # ---- per-K sweep: value parity, gradient, memory, both routes -------------
    per_k = []
    for k in fx.K_SWEEP_02:
        shadow_solution = adapter.solution(state, theta, k)
        gradient = adapter.weighted_gradient(state, theta, weights, k)
        memory = adapter.gradient_memory_bytes(state, theta, weights, k)
        residual_norm = adapter.residual_norm(state, theta, k)
        unrolled = adapter.unrolled_weighted_gradient(
            state, theta, weights, k,
            analyze_compile=bool(k <= fx.UNROLLED_COMPILE_K_CAP))
        per_k.append({
            "n_iterations": k,
            "is_shipped_default": bool(k == adapter.shipped_iterations),
            "candidate_residual_norm": residual_norm,
            "value_parity_vs_host": common.max_abs(shadow_solution, host_solution),
            "arm_a_gradient": gradient.tolist(),
            "arm_a_gradient_absmax": common.max_abs(gradient),
            "implicit_memory": memory,
            "unrolled_instrument": {
                "gradient_absmax": common.max_abs(unrolled["gradient"]),
                "deviation_from_implicit": common.max_abs(unrolled["gradient"], gradient),
                "reverse_tape_bytes": unrolled["reverse_tape_bytes"],
                "reverse_tape_leaves": unrolled["reverse_tape_leaves"],
                "compiled_temp_bytes": unrolled["compiled_temp_bytes"],
                "compiled_temp_status": unrolled["compiled_temp_status"],
                "compile_seconds": unrolled["compile_seconds"],
                "role": ("POSITIVE CONTROL, not an arm. Built in this repo from the "
                         "candidate's own residual function so the two routes share a "
                         "discretisation exactly and the only difference measured is "
                         "the differentiation strategy."),
            },
        })

    # ---- converged subset: the K >= K* the self-consistency gates live on ------
    threshold = WINDOWS["converged_residual_threshold"]
    converged = [row for row in per_k if row["candidate_residual_norm"] <= threshold]
    k_star = min((row["n_iterations"] for row in converged), default=None)
    unconverged = [row for row in per_k if row["candidate_residual_norm"] > threshold]

    # G2: every converged K must give the same gradient. Compared against the
    # smallest converged K rather than pairwise, which is the same statement with
    # one reference instead of n^2 of them.
    if converged:
        reference_gradient = np.asarray(converged[0]["arm_a_gradient"])
        for row in converged:
            row["k_independence_deviation"] = common.max_abs(
                np.asarray(row["arm_a_gradient"]), reference_gradient)
        g2_worst = max(row["k_independence_deviation"] for row in converged)
        g3_worst = max(row["unrolled_instrument"]["deviation_from_implicit"]
                       for row in converged)
        g0_worst = max(row["value_parity_vs_host"] for row in converged)
    else:
        g2_worst = g3_worst = g0_worst = None
        reference_gradient = None

    # ---- G1: arm A against the tuned finite difference of the HOST -------------
    arm_a_gradient = (reference_gradient if reference_gradient is not None
                      else np.asarray(per_k[-1]["arm_a_gradient"]))
    scan = fd.scan(lambda h: fd.central_gradient(_host_functional, theta, h),
                   arm_a_gradient)

    # ---- G4: memory growth, both routes ---------------------------------------
    # The GATED reading is bytes per iteration, from a linear fit, because that is
    # the quantity "must not grow with the iteration count" is about. The log-log
    # exponents are kept beside it as a secondary reading with their own caveat.
    memory_slopes = {
        "implicit_reverse_tape": fx.fit_linear_slope(
            [row["n_iterations"] for row in per_k],
            [row["implicit_memory"]["reverse_tape_bytes"] for row in per_k]),
        "unrolled_reverse_tape": fx.fit_linear_slope(
            [row["n_iterations"] for row in per_k],
            [row["unrolled_instrument"]["reverse_tape_bytes"] for row in per_k]),
        "units": "bytes per fixed-point iteration",
        "reading": ("the scored form of construction contract 4a's memory clause. "
                    "`range` is the flat-out strongest version of the claim: if the "
                    "tape is byte-identical at every K then it does not grow, with no "
                    "tolerance argument needed at all."),
    }

    memory_exponents = {
        "implicit_reverse_tape": fx.fit_log_log_exponent(
            [row["n_iterations"] for row in per_k],
            [row["implicit_memory"]["reverse_tape_bytes"] for row in per_k]),
        "unrolled_reverse_tape": fx.fit_log_log_exponent(
            [row["n_iterations"] for row in per_k],
            [row["unrolled_instrument"]["reverse_tape_bytes"] for row in per_k]),
        "implicit_compiled_temp": fx.fit_log_log_exponent(
            [row["n_iterations"] for row in per_k],
            [_or_nan(row["implicit_memory"]["compiled_temp_bytes"]) for row in per_k]),
        "unrolled_compiled_temp": fx.fit_log_log_exponent(
            [row["n_iterations"] for row in per_k],
            [_or_nan(row["unrolled_instrument"]["compiled_temp_bytes"])
             for row in per_k]),
        "unrolled_compiled_temp_note": (
            "fitted only over the K at or below the frozen compile cap (%d); above it "
            "the unrolled graph's COMPILE time is the feasibility wall this problem "
            "measured, and this is a descriptive quantity rather than the scored one"
            % (fx.UNROLLED_COMPILE_K_CAP,)),
        "expected": {"implicit_reverse_tape": 0.0, "unrolled_reverse_tape": 1.0},
        "why_the_exponent_is_the_SECONDARY_reading": (
            "the unrolled tape is exactly AFFINE in K, so a negative intercept pushes "
            "its log-log slope above 1 over the swept range even though the growth is "
            "exactly linear. Gating on the exponent would then need a tolerance loose "
            "enough to absorb an artefact of the fit rather than of the measurement. "
            "The gate is therefore on bytes per iteration; see `memory_slopes`."),
        "reading": ("reverse_tape_bytes is the scorable quantity: the residuals the "
                    "framework keeps alive between the forward and backward passes, "
                    "read from the pullback closure itself. compiled_temp_bytes is "
                    "reported beside it and is NOT the same quantity -- it also "
                    "contains the forward iteration's working set, which every "
                    "implementation pays whether it differentiates or not."),
    }

    # ---- timing, paired and interleaved ---------------------------------------
    step = scan["oracle_tuned"]["h"] if scan["oracle_tuned"] else 1e-5
    timing_by_k = []
    for k in fx.K_SWEEP_02:
        arms = {
            "A_shadow_ad_implicit": (lambda kk=k:
                                     adapter.weighted_gradient(state, theta, weights, kk)),
            "B_tuned_fd": (lambda h=step:
                           fd.central_gradient(_host_functional, theta, h)),
            # analyze_compile=False is not an optimisation, it is a correctness
            # requirement: leaving it on would put an XLA compilation inside a
            # timed region for one participant and not the others.
            "instrument_unrolled": (lambda kk=k:
                                    adapter.unrolled_weighted_gradient(
                                        state, theta, weights, kk,
                                        analyze_compile=False)["gradient"]),
        }
        block = pairing.paired_timing(arms, repetitions=repetitions)
        block["n_iterations"] = k
        block["ratios"] = pairing.ratios(block, "A_shadow_ad_implicit")
        block["note"] = ("instrument_unrolled is timed alongside the two arms but is "
                         "NOT an arm; it is the positive control for the memory gate")
        timing_by_k.append(block)

    wall_clock_exponents = {
        "implicit": fx.fit_log_log_exponent(
            [b["n_iterations"] for b in timing_by_k],
            [b["arms"]["A_shadow_ad_implicit"]["median_seconds"] for b in timing_by_k]),
        "unrolled_instrument": fx.fit_log_log_exponent(
            [b["n_iterations"] for b in timing_by_k],
            [b["arms"]["instrument_unrolled"]["median_seconds"] for b in timing_by_k]),
        "reading": ("descriptive only. The scorable claim in this problem is about "
                    "MEMORY, not time: the implicit route still runs the forward "
                    "iteration K times, so its wall clock is expected to grow with K "
                    "and that is not a defect."),
    }

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": common.spec_identity(SPEC),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "scoring_contract": ("MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md "
                             "section 4a -- scorable scaling exponent tier (memory)"),
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(["fipy", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(), **selection,
                          shipped_iteration_count=adapter.shipped_iterations,
                          iteration_count_intervention=(
                              "the driver sets the candidate's module-level "
                              "NEWTON_STEPS around each call and restores it. Declared "
                              "rather than buried: the package ships 12 and its own "
                              "docstring records that the loop runs under stop_gradient "
                              "so its length affects the VALUE's accuracy and nothing "
                              "else, which is what makes the sweep lie inside the "
                              "semantics the package declares for itself.")),
        "arm_policy": common.two_arm_policy(),
        "host": {
            "mesh": "Grid1D, %d cells, non-uniform dx from default_rng(%d), unit domain"
                    % (fx.NCELL_02, fx.SEED + 1),
            "dx": fx.DXS_02.tolist(),
            "nonlinearity": "D(phi) = theta * (1 + phi**2)",
            "dirichlet_values": fx.DIRICHLET_02,
            "sweep_tolerance": fx.SWEEP_TOL_02,
            "max_sweeps": fx.MAX_SWEEPS_02,
            "linear_solver": "LinearPCGSolver(tolerance=%g, iterations=%d)"
                             % (fx.LIN_TOL, fx.LIN_ITER),
            "picard_record": host_record,
            "picard_plateau_note": ("the residual stops moving rather than merely "
                                    "falling below a threshold; the requested tolerance "
                                    "is set one decade above the measured floor"),
            "theta": theta.tolist(),
            "weights": weights.tolist(),
            "k_sweep": list(fx.K_SWEEP_02),
        },
        "per_k": per_k,
        "convergence": {
            "residual_threshold": threshold,
            "k_star": k_star,
            "converged_k": [row["n_iterations"] for row in converged],
            "unconverged_k": [row["n_iterations"] for row in unconverged],
            "note": ("the unconverged points are measured and kept rather than dropped: "
                     "they are the positive evidence that the derivative really is wrong "
                     "before the fixed point is reached, without which the K-independence "
                     "gate would be a tautology"),
        },
        "G1_arm_a_vs_arm_b": {
            "fd_scan": scan,
            "measured_abs_deviation": (scan["oracle_tuned"]["abs_err_vs_analytic"]
                                       if scan["oracle_tuned"] else None),
            "scale_max_abs_gradient": common.max_abs(arm_a_gradient),
        },
        "G2_k_independence_worst": g2_worst,
        "G3_implicit_vs_unrolled_worst": g3_worst,
        "G0_value_parity_worst": g0_worst,
        "memory_slopes": memory_slopes,
        "memory_exponents": memory_exponents,
        "timing_by_k": timing_by_k,
        "wall_clock_exponents": wall_clock_exponents,
        "graded_domain_distance": {
            "candidate_ci_t2_fixture": {
                "mesh": "Grid1D(dx=[0.20,0.35,0.15,0.40,0.25,0.30,0.10,0.45])",
                "n_cells": 8,
                "iteration_count": "fixed at the shipped 12",
                "graded_product": "full Jacobian dphi*/dtheta",
                "sweep_tolerance": 1e-11,
                "linear_tolerance": 1e-13,
            },
            "this_problem": {
                "n_cells": fx.NCELL_02,
                "iteration_count": "swept over %s" % (list(fx.K_SWEEP_02),),
                "graded_product": "gradient of <w, phi*> plus a memory exponent",
                "sweep_tolerance": fx.SWEEP_TOL_02,
                "linear_tolerance": fx.LIN_TOL,
                "axis_absent_from_ci": "iteration depth, and gradient memory",
            },
        },
        "non_claims": [
            "no reproduction of any published numbers is claimed",
            ("wall-clock ratios are not claimed to extrapolate; only the MEMORY "
             "exponent is claimed, and only over the measured K in [2, 32]"),
            ("no claim that implicit differentiation gives the correct derivative for "
             "every iterative solver: it was measured here on one nonlinear problem "
             "and one Newton route"),
            ("no claim that the unrolled route is wrong -- G3 is the measurement that "
             "it agrees for K >= K*; it is merely more expensive"),
            "compiled_temp_bytes is not claimed to be the gradient memory; see spec 4.2",
            "LKM node ids are transcribed, not verified; no WTN edge is claimed to exist",
        ],
    }

    if not measure_only:
        tol = WINDOWS["G4_memory_exponent_tolerance"]
        implicit_exp = memory_exponents["implicit_reverse_tape"]["exponent"]
        unrolled_exp = memory_exponents["unrolled_reverse_tape"]["exponent"]
        implicit_slope = memory_slopes["implicit_reverse_tape"]["slope"]
        unrolled_slope = memory_slopes["unrolled_reverse_tape"]["slope"]
        slope_ratio = (abs(implicit_slope) / abs(unrolled_slope)
                       if unrolled_slope else float("inf"))
        # The detector must be shown to grow, and to grow LINEARLY: a fit residual
        # that is a large fraction of the slope would mean the instrument is noisy
        # rather than that it is measuring O(K).
        detector_sensitive = bool(
            unrolled_slope > 0.0
            and memory_slopes["unrolled_reverse_tape"]["max_abs_residual"]
            <= WINDOWS["G4_detector_linearity_residual_fraction"] * abs(unrolled_slope))
        verdicts = {
            "G0_value_parity": common.window(
                g0_worst, WINDOWS["G0_value_parity"]["atol"],
                WINDOWS["G0_value_parity"]["rtol"], common.max_abs(host_solution)),
            "G1_arm_a_vs_arm_b": common.window(
                snapshot["G1_arm_a_vs_arm_b"]["measured_abs_deviation"],
                WINDOWS["G1_arm_a_vs_arm_b"]["atol"],
                WINDOWS["G1_arm_a_vs_arm_b"]["rtol"],
                snapshot["G1_arm_a_vs_arm_b"]["scale_max_abs_gradient"]),
            "G2_k_independence": common.window(
                g2_worst, WINDOWS["G2_k_independence"]["atol"],
                WINDOWS["G2_k_independence"]["rtol"], common.max_abs(arm_a_gradient)),
            "G3_implicit_vs_unrolled": common.window(
                g3_worst, WINDOWS["G3_implicit_vs_unrolled"]["atol"],
                WINDOWS["G3_implicit_vs_unrolled"]["rtol"],
                common.max_abs(arm_a_gradient)),
            "G4_memory_growth": {
                "gated_on": "bytes per fixed-point iteration (linear fit)",
                "implicit_bytes_per_iteration": implicit_slope,
                "implicit_tape_range_bytes": memory_slopes[
                    "implicit_reverse_tape"]["range"],
                "unrolled_bytes_per_iteration": unrolled_slope,
                "unrolled_linear_fit_max_abs_residual": memory_slopes[
                    "unrolled_reverse_tape"]["max_abs_residual"],
                "implicit_over_unrolled_slope": slope_ratio,
                "allowed_slope_ratio": WINDOWS["G4_implicit_over_unrolled_slope"],
                "window_is_relative_to_the_detector": (
                    "the implicit route's growth is gated as a FRACTION of the growth "
                    "the unrolled route shows on the same measurement, rather than "
                    "against an absolute byte count. That keeps the gate scale-free "
                    "and keeps it meaningful for a future candidate with a small but "
                    "genuine K-dependent overhead, which an exact-zero window would "
                    "reject for the wrong reason."),
                "detector_sensitive": detector_sensitive,
                "detector_note": ("if the unrolled instrument does not grow, the "
                                  "measurement is blind and this gate fails as a "
                                  "whole, not half of it"),
                "secondary_log_log_exponents": {
                    "implicit": implicit_exp, "unrolled": unrolled_exp,
                    "tolerance_half_width": tol,
                    "implicit_compatible_with_0": bool(abs(implicit_exp) <= tol),
                    "not_gated_because": memory_exponents[
                        "why_the_exponent_is_the_SECONDARY_reading"],
                },
                "pass": bool(slope_ratio <= WINDOWS["G4_implicit_over_unrolled_slope"]
                             and detector_sensitive),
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
