"""Three-arm driver for ADBC-MDA-01. Writes one frozen snapshot.

    python tools/run_adbc_mda_01.py --measure          # pass 1, no verdicts
    python tools/run_adbc_mda_01.py --out <path.json>  # pass 2, graded

WHY TWO PASSES, AND WHY THE FIRST ONE REFUSES TO GRADE

Charter section 5 forbids an unmeasured constant from entering a claim, and the
spec freezes the FORM of every gate while leaving its window to be appended after
measurement. A runner shipped with windows already in it would be asserting those
numbers, so `--measure` runs every arm and reports the deviations with no verdict
at all. The windows below are then filled from that run, appended to the spec with
their date, and only then does a graded pass mean anything.

WHAT IS TIMED AND WHAT IS NOT

`prepare` on every arm -- the chain build, the Universe construction, the
candidate's trace -- runs once, outside every timed region. The step scan and the
descriptive sweeps also run outside it: charter section 4's same-scientific-product
clause is about the derivative, and a timed region containing a fifteen-decade scan
would be measuring the scan.

THE ONE CONTROL THIS PROBLEM CANNOT BE READ WITHOUT

D2 runs the SAME finite-difference operator over the SAME step grid against a
float64 value function that differs from the host in exactly one respect: storage
dtype. Same framework (numpy), same formula, same evaluation point. The ratio of
the two valleys is the whole attribution, and spec sections 5 and 10 say in writing
that without it the problem is an overclaim rather than a measurement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from adapters import registry                                    # noqa: E402
from adapters.candidates import mda_ad_coordinate_gradient as mda_adapter  # noqa: E402
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import mda_fixture as mf                   # noqa: E402

CAPABILITY = "coordinate_gradient"
PROBLEM_ID = "ADBC-MDA-01"
SPEC = "docs/problems/adbc-mda-01.md"

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Each is the measured worst case, rounded UP
#: and then given the margin recorded in `WINDOW_PROVENANCE`. Rounding up rather
#: than to nearest is deliberate: a window that has to be re-tightened later would
#: invalidate an already frozen snapshot, and charter section 5 makes snapshots
#: append-only.
WINDOWS = {
    "G0i_value_atol": 1e-15,
    "G0i_value_rtol": 1e-14,
    "G1_atol": 1e-17,
    "G1_rtol": 1e-14,
    "G2_translation_atol": 1e-16,
    "G2_translation_rtol": 1e-15,
    "G3_euler_atol": 1e-15,
    "G3_euler_rtol": 1e-14,
    "G4_rotation_atol": 1e-16,
    "G4_rotation_rtol": 1e-15,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_mda_01.py --measure, this machine, this env digest",
    "form": ("every window is atol + rtol*scale, never atol alone. This project's "
             "cross-package checklist records an absolute-only window as a category error "
             "on a magnitude axis, and this problem has three magnitudes in play at once: "
             "Rg is O(10), the gradient is O(1e-2), and the rotation invariant carries a "
             "length factor on top of the gradient. G2 and G4 both have an exact zero for a "
             "true value, so neither takes a relative window against its own magnitude; each "
             "is declared against its CANCELLATION scale, which is reported beside the gate "
             "rather than folded into an rtol."),
    "cancellation_scales": {
        "G2_translation": "sum_i |g_i| -- the 3N component magnitudes that must cancel",
        "G4_rotation": ("sum_i |r_i - R_com| |g_i|. Because g_i is PARALLEL to (r_i - R_com) "
                        "for this gradient, that sum equals Rg exactly: "
                        "sum_i |r_i-R| m_i |r_i-R| / (M Rg) = Rg^2/Rg. So G3 and G4 share one "
                        "scale, and the coincidence is derived rather than observed"),
    },
    "measured_maxima_this_pass": {},
    "margins_over_measured": {},
}


def _sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _spec_identity(path):
    """Both hashes a snapshot needs to point back at its spec, and why there are two.

    A spec grows a dated append block carrying the windows this very run measured,
    so hashing the whole file makes the snapshot's pointer chase its own tail: the
    text changes right after grading, every time, by construction. `frozen_body` is
    the part ABOVE the first append -- the judgement frozen before any implementation
    existed, which is what the run actually graded against, and which is stable
    across every later append. The whole-file hash sits beside it so a reader can
    still tell which revision was on disk.
    """
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    return {
        "path": os.path.relpath(path, REPO),
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block; the "
                             "append blocks carry windows measured by runs like this one, "
                             "so only the frozen body is a stable join key"),
        "status": "frozen_v0",
    }


def _window(measured, atol, rtol, scale, statement=None):
    allowed = atol + rtol * abs(scale)
    block = {"measured_abs_deviation": float(measured), "allowed": float(allowed),
             "atol": atol, "rtol": rtol, "scale": float(abs(scale)),
             "pass": bool(measured <= allowed)}
    if statement:
        block["statement"] = statement
    return block


def _resolve_candidate(explicit):
    """Which candidate to grade. Charter section 3's neutrality clause, made operational."""
    registered = registry.available(CAPABILITY)
    if explicit:
        if explicit not in registered:
            raise SystemExit("candidate %r is not registered for capability %r; registered: %r"
                             % (explicit, CAPABILITY, registered))
        return explicit, "named on the command line"
    if len(registered) == 1:
        return registered[0], "sole candidate registered for this capability"
    raise SystemExit("capability %r has %d candidates registered (%r); pass --candidate"
                     % (CAPABILITY, len(registered), registered))


def _host_fd_gradient(coords, step, n, seed):
    """Central first difference of the HOST value function over the full (N,3) array.

    Flattened so the shared `fd.central_gradient` can be reused unchanged: it indexes
    x0 by flat position, which on a 2-D array would step whole rows. Flattening here
    keeps the shared module untouched (specs section 12).
    """
    flat = np.asarray(coords, dtype=np.float64).ravel()
    grad = fd.central_gradient(
        lambda v: mf.host_rgyr(v.reshape(n, 3), n, seed), flat, step)
    return grad.reshape(n, 3)


def _float64_fd_gradient(coords, step, n, seed):
    """The same operator against the float64 value function. Spec D2's control."""
    flat = np.asarray(coords, dtype=np.float64).ravel()
    grad = fd.central_gradient(
        lambda v: mf.rgyr_float64(v.reshape(n, 3), n, seed), flat, step)
    return grad.reshape(n, 3)


def run(measure_only: bool, repetitions: int, candidate=None):
    registry_provenance = mda_adapter.register(registry)
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)

    fixture = mf.build_rg()
    n, seed = mf.RG_N, mf.RG_SEED
    coords = fixture["coords"]
    state = adapter.prepare(fixture["masses"])       # outside every timed region

    # -- arms ---------------------------------------------------------------
    arm_a_value = adapter.value(state, coords)
    arm_a = adapter.gradient(state, coords)
    host_value = mf.host_rgyr(coords, n, seed)
    arm_c_block = mf.rgyr_closed_form_gradient(coords, n, seed)
    arm_c = arm_c_block["gradient"]

    scan_host = fd.scan(lambda h: _host_fd_gradient(coords, h, n, seed),
                        arm_c, steps=mf.RG_STEPS)
    scan_float64 = fd.scan(lambda h: _float64_fd_gradient(coords, h, n, seed),
                           arm_c, steps=mf.RG_STEPS)
    arm_b_step = scan_host["oracle_tuned"]["h"]
    arm_b = np.asarray(scan_host["oracle_tuned"]["value"], dtype=np.float64).reshape(n, 3)

    # -- D3: the quantisation staircase, read off the scan we already ran ----
    staircase = []
    for row in scan_host["rows"]:
        if row["status"] != "ok":
            staircase.append({"h": row["h"], "status": row["status"]})
            continue
        values = np.asarray(row["value"], dtype=np.float64)
        staircase.append({"h": row["h"],
                          "n_exactly_zero": int((values == 0.0).sum()),
                          "n_components": int(values.size),
                          "abs_err_vs_analytic": row["abs_err_vs_analytic"]})
    fully_collapsed = [s["h"] for s in staircase
                       if s.get("n_exactly_zero") == s.get("n_components")]

    invariants = {
        "arm_a_shadow_ad": mf.rgyr_invariants(coords, arm_a, n, seed),
        "arm_c_closed_form": mf.rgyr_invariants(coords, arm_c, n, seed),
        "arm_b_tuned_fd": dict(mf.rgyr_invariants(coords, arm_b, n, seed),
                               step_used=arm_b_step,
                               reading=("arm B is subject to the same identities, but its "
                                        "residuals are dominated by the finite-difference "
                                        "floor rather than by any breach of the identity; "
                                        "the two readings are listed apart and never merged "
                                        "into one verdict")),
    }

    moi_route = adapter.moment_of_inertia_route(state, coords)
    scale_grad = float(np.abs(arm_c).max())
    cancellation_scale = float(np.abs(arm_c).sum())
    centred = coords - arm_c_block["com"]
    rotation_cancellation_scale = float(
        (np.linalg.norm(centred, axis=1) * np.linalg.norm(arm_c, axis=1)).sum())

    # -- D5: what the gradient error means for a bias force ------------------
    bias_k, bias_target = 10.0, 12.0        # kcal/mol/A^2, A -- descriptive only
    bias_prefactor = bias_k * abs(host_value - bias_target)
    d1_valley = scan_host["oracle_tuned"]["abs_err_vs_analytic"]

    # -- D6: the parameter-count axis (descriptive) --------------------------
    scaling = []
    for size in mf.RG_SCALING_SIZES:
        sub = mf.build_rg(size, seed)
        sub_state = adapter.prepare(sub["masses"])
        adapter.gradient(sub_state, sub["coords"])                 # warm-up
        t0 = time.perf_counter()
        adapter.gradient(sub_state, sub["coords"])
        arm_a_seconds = time.perf_counter() - t0
        t0 = time.perf_counter()
        _host_fd_gradient(sub["coords"], arm_b_step, size, seed)
        arm_b_seconds = time.perf_counter() - t0
        scaling.append({"n_atoms": size, "n_parameters": 3 * size,
                        "arm_a_seconds": arm_a_seconds, "arm_b_seconds": arm_b_seconds,
                        "arm_b_host_calls": 6 * size,
                        "ratio_b_over_a": arm_b_seconds / arm_a_seconds})
    logs_n = np.log(np.array([r["n_parameters"] for r in scaling], dtype=np.float64))
    exponents = {
        arm: float(np.polyfit(logs_n, np.log(np.array([r[arm] for r in scaling])), 1)[0])
        for arm in ("arm_a_seconds", "arm_b_seconds")
    }
    mf.build_rg(n, seed)                                    # restore the graded fixture

    worst = {
        "g0i_value": abs(arm_a_value - host_value),
        "g1": float(np.abs(arm_a - arm_c).max()),
        "g2_translation": max(invariants["arm_a_shadow_ad"]["translation_residual_max_abs"],
                              invariants["arm_c_closed_form"]["translation_residual_max_abs"]),
        "g3_euler": max(invariants["arm_a_shadow_ad"]["euler_residual_abs"],
                        invariants["arm_c_closed_form"]["euler_residual_abs"]),
        "g4_rotation": max(invariants["arm_a_shadow_ad"]["rotation_residual_max_abs"],
                           invariants["arm_c_closed_form"]["rotation_residual_max_abs"]),
        "d1_host_fd_valley": d1_valley,
        "d2_float64_fd_valley": scan_float64["oracle_tuned"]["abs_err_vs_analytic"],
        "gradient_scale_absmax": scale_grad,
        "rg_scale": host_value,
    }
    worst["d2_valley_ratio_host_over_float64"] = (
        worst["d1_host_fd_valley"] / worst["d2_float64_fd_valley"])

    # -- paired timing -------------------------------------------------------
    arms = {
        "A_shadow_ad": lambda: adapter.gradient(state, coords),
        "B_tuned_fd": lambda: _host_fd_gradient(coords, arm_b_step, n, seed),
        "C_closed_form": lambda: mf.rgyr_closed_form_gradient(coords, n, seed)["gradient"],
    }
    timing = pairing.paired_timing(arms, repetitions=repetitions)
    timing["arm_b_step_used"] = arm_b_step
    timing["ratios"] = pairing.ratios(timing, "C_closed_form")
    timing["descriptive_jit_variant"] = {
        "note": ("both pilot problems time arm A eagerly; this one keeps that comparable "
                 "rather than switching one arm to a faster route, and reports the jit "
                 "number here instead"),
        "seconds": _time_once(lambda: adapter.gradient_jit(state, coords)),
    }

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["MDAnalysis", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(),
                          selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(CAPABILITY),
                          **registry_provenance),
        "host": fixture["config"],
        "graded_domain_distance": {
            "candidate_ci_fixture": mf.RG_GRADED_FIXTURE,
            "this_problem": {
                "n_atoms": n,
                "geometry": fixture["config"]["geometry"],
                "coord_absmax_angstrom": fixture["config"]["coord_absmax_angstrom"],
                "masses": fixture["config"]["masses"],
                "seed": seed,
                "oracle": "closed-form analytic gradient plus three exact invariants",
                "invariant_gates": "G2 translation, G3 Euler homogeneity, G4 rotation",
            },
            "note": ("spec section 9a: size, geometry, coordinate scale, mass distribution "
                     "and ORACLE TYPE are all away from the CI point. The oracle axis is the "
                     "qualitative one -- CI asks whether AD resembles finite differences, "
                     "this problem asks how far finite differences are from truth"),
        },
        "arm_policy": {
            "arm_c_is_a_theory_arm_not_a_host_arm": True,
            "reason": ("MDAnalysis ships no analytic Rg gradient. Arm C is the closed form "
                       "written down from the definition, implemented in numpy against the "
                       "candidate's JAX. Its credibility comes from gates G2/G3/G4 and from "
                       "control D2, not from the host -- spec sections 4 and 10"),
            "closed_form": "dRg/dr_i = m_i (r_i - R_com) / (M * Rg), M = sum(m)",
            "draft_correction": ("the candidate draft writes the equal-mass special case "
                                 "(x_i - x_com)/(N*Rg); the host is mass-weighted"),
        },
        "value_pregate": {"arm_a": arm_a_value, "host": host_value,
                          "abs_deviation": worst["g0i_value"]},
        "quantisation_probe_g0ii": mf.quantisation_probe(n, seed),
        "no_float64_route_probe_g0iii": mf.no_float64_route_probe(n, seed),
        "universe_reuse_probe": mf.universe_reuse_probe(n, seed),
        "arm_b_step_scan_vs_host": scan_host,
        "arm_b_step_scan_float64_control": scan_float64,
        "invariants_per_arm": invariants,
        "measured_worst_case": worst,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "parameter_count_axis": "EXISTS here (3N coordinate components), unlike both pilot "
                                    "problems, so a scaling exponent is measurable and is "
                                    "measured in descriptive item D6",
            "scoreable_scaling_exponent": "not_scored_here — AD-BENCH charter section 4 keeps "
                                          "speed descriptive; scoring a scaling exponent "
                                          "belongs to the construction task's acceptance, "
                                          "not to a utility benchmark",
            "feasibility_cap": "single-machine seconds per arm; observed, see timing",
            "constant_factor_speed": "descriptive only, not scored",
        },
        "non_claims": [
            "no claim that any published number is reproduced",
            "no claim that AD beats finite differences in general: the measured floor gap is "
            "attributed to the host's float32 STORAGE by control D2, and disappears on a host "
            "with a float64 route",
            "no claim that arm C is a host-shipped analytic derivative; the host ships none",
            "no claim that these speed ratios or the D6 exponent extrapolate to other sizes, "
            "hosts or hardware; the exponent is not scored",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
            "no claim of coverage beyond one of the package's sixteen entries (D4 touches a "
            "second)",
        ],
    }

    # Descriptive records are emitted by BOTH passes. `--measure` withholds verdicts,
    # not measurements: a window-finding pass that hid its own scans would make the
    # numbers that set the windows unrecoverable.
    snapshot["descriptive"] = {
        "D1_honest_fd_baseline": {
            "statement": "arm B at its scan valley versus arm C, with the whole "
                         "fifteen-decade scan kept",
            "oracle_tuned_step": scan_host["oracle_tuned"]["h"],
            "oracle_tuned_abs_err": d1_valley,
            "minimum_is_interior": scan_host["oracle_tuned"]["minimum_is_interior"],
            "self_tuned": scan_host["self_tuned"],
            "grid_note": ("the shared fd.DEFAULT_STEPS grid starts at 1e-1 and this problem's "
                          "valley sits there, so the default grid would report the optimum at "
                          "its own coarse edge. The grid is extended four decades upward per "
                          "spec section 4, and the interiority flag above is what makes that "
                          "a measurement rather than a hope"),
            "self_tuned_rule_is_DEFEATED_here": {
                "finding": ("the self-consistency rule -- keep the step whose estimate moves "
                            "least under one decade of refinement, the rule a practitioner can "
                            "actually apply without an oracle -- selects a step whose relative "
                            "error is 1.0, i.e. the estimate is IDENTICALLY ZERO"),
                "selected_step": scan_host["self_tuned"]["h"],
                "selected_abs_err": scan_host["self_tuned"]["abs_err_vs_analytic"],
                "selected_rel_err": scan_host["self_tuned"]["rel_err_vs_analytic"],
                "self_consistency_move": scan_host["self_tuned"]["self_consistency_move"],
                "mechanism": ("below the quantisation floor the perturbation is rounded away "
                              "entirely, so f(x+h) == f(x-h) and the estimate is exactly 0.0 "
                              "at EVERY such step. The move between consecutive steps is then "
                              "exactly 0.0 -- perfect self-consistency -- so the rule is not "
                              "merely degraded, it is MAXIMALLY CONFIDENT precisely where the "
                              "answer is entirely wrong"),
                "float64_control_comparison": {
                    "selected_step": scan_float64["self_tuned"]["h"],
                    "selected_abs_err": scan_float64["self_tuned"]["abs_err_vs_analytic"],
                    "selected_rel_err": scan_float64["self_tuned"]["rel_err_vs_analytic"],
                    "reading": "on the float64 control the same rule lands on the true valley; "
                               "the failure belongs to the quantisation floor, not to the rule",
                },
                "lineage": ("the package's own engineering already hit this class of hazard "
                            "and it triggered a two-repository fix with regressions "
                            "(MatrixHarness:analysis/adbatch1-fd-integrity-audit/). This is "
                            "the same hazard reproduced at the BENCHMARK layer, where it "
                            "attacks the step-selection rule rather than a single check"),
                "proposal": ("fd.py's self-tuned selection should refuse a row whose estimate "
                             "is identically zero, or at minimum flag it; the shared module is "
                             "outside this agent's write set, so this is recorded as spec "
                             "section 12 proposal P5 and NOT worked around here -- the "
                             "unmodified rule's output is reported as measured"),
            },
        },
        "D2_float64_attribution_control": {
            "statement": ("the SAME finite-difference operator over the SAME grid against a "
                          "float64 value function differing from the host in exactly one "
                          "respect: storage dtype"),
            "oracle_tuned_step": scan_float64["oracle_tuned"]["h"],
            "oracle_tuned_abs_err": worst["d2_float64_fd_valley"],
            "minimum_is_interior": scan_float64["oracle_tuned"]["minimum_is_interior"],
            "valley_ratio_host_over_float64": worst["d2_valley_ratio_host_over_float64"],
            "step_decades_apart": float(np.log10(scan_host["oracle_tuned"]["h"])
                                        - np.log10(scan_float64["oracle_tuned"]["h"])),
            "why_this_is_load_bearing": (
                "it is the entire attribution. Without it the headline reads as 'AD beats "
                "finite differences', which this problem does not measure and does not claim; "
                "with it the headline is 'the host's float32 storage costs finite differences "
                "this much', which is what was measured"),
            "control_is_numpy_not_jax": True,
            "control_differs_from_host_in": "storage dtype only -- same framework, same "
                                            "formula, same evaluation point",
        },
        "D3_quantisation_staircase": {
            "statement": ("the number of arm-B components that come back EXACTLY zero, per "
                          "step. Not a single threshold: the float32 quantisation step scales "
                          "with each coordinate's absolute magnitude, so components collapse "
                          "at different steps"),
            "per_step": staircase,
            "first_fully_collapsed_step": max(fully_collapsed) if fully_collapsed else None,
            "draft_comparison": ("the candidate draft reports 'identically zero for h <= 1e-8' "
                                 "from a smaller-coordinate configuration; the staircase above "
                                 "is what that looks like measured component by component at "
                                 "chain scale"),
        },
        "D4_moment_of_inertia_route": {
            "statement": "Rg^2 == tr(I)/(2M), an exact identity, reached through a second "
                         "entry of the same package",
            "route_value": moi_route["value"],
            "value_deviation": abs(moi_route["value"] - arm_a_value),
            "gradient_deviation": float(np.abs(moi_route["gradient"] - arm_a).max()),
            "not_a_gate_because": ("both routes run through the same package and the same AD "
                                   "engine, so agreement is a routing check and not an "
                                   "independent oracle"),
        },
        "D5_bias_force_reading": {
            "statement": "what the arm-B floor costs a biasing workflow, descriptively",
            "assumed_force_constant_kcal_per_mol_A2": bias_k,
            "assumed_target_rg_angstrom": bias_target,
            "measured_rg_angstrom": host_value,
            "bias_force_prefactor": bias_prefactor,
            "arm_b_force_error_max_abs": bias_prefactor * d1_valley,
            "arm_a_force_error_max_abs": bias_prefactor * worst["g1"],
            "caveat": "the force constant and target are illustrative constants chosen for "
                      "this reading only; no sampling or convergence consequence is asserted",
        },
        "D6_parameter_count_axis": {
            "statement": "wall time of arm A and arm B against the number of differentiated "
                         "parameters; descriptive, not scored",
            "per_size": scaling,
            "fitted_log_log_exponents": exponents,
            "reading": ("arm B costs 6N host calls by construction, so an exponent near 1 is "
                        "expected there; arm A's is a property of this engine on this shape. "
                        "Charter section 4 keeps both descriptive"),
        },
    }

    if not measure_only:
        WINDOW_PROVENANCE["measured_maxima_this_pass"] = {
            k: v for k, v in worst.items()}
        WINDOW_PROVENANCE["margins_over_measured"] = {
            "G0i": "allowed %.3e against measured %.3e" % (
                WINDOWS["G0i_value_atol"] + WINDOWS["G0i_value_rtol"] * host_value,
                worst["g0i_value"]),
            "G1": "allowed %.3e against measured %.3e" % (
                WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * scale_grad, worst["g1"]),
            "G2": "allowed %.3e against measured %.3e; scale is the CANCELLATION scale "
                  "sum|g_i|, not max|g_i|, because the true value is exactly zero" % (
                      WINDOWS["G2_translation_atol"]
                      + WINDOWS["G2_translation_rtol"] * cancellation_scale,
                      worst["g2_translation"]),
            "G3": "allowed %.3e against measured %.3e" % (
                WINDOWS["G3_euler_atol"] + WINDOWS["G3_euler_rtol"] * host_value,
                worst["g3_euler"]),
            "G4": "allowed %.3e against measured %.3e; its cancellation scale carries a length "
                  "factor on top of the gradient and equals Rg exactly (derivation in the "
                  "gate block)" % (
                      WINDOWS["G4_rotation_atol"]
                      + WINDOWS["G4_rotation_rtol"] * rotation_cancellation_scale,
                      worst["g4_rotation"]),
        }
        quant = snapshot["quantisation_probe_g0ii"]
        route = snapshot["no_float64_route_probe_g0iii"]
        snapshot["window_provenance"] = WINDOW_PROVENANCE
        snapshot["gates"] = {
            "G0i_value_consistency": _window(
                worst["g0i_value"], WINDOWS["G0i_value_atol"], WINDOWS["G0i_value_rtol"],
                host_value,
                "arm A's Rg equals the host AtomGroup.radius_of_gyration() at the "
                "float32-quantised evaluation point"),
            "G0ii_quantisation_measured": {
                "statement": "the float32 round-trip loss and the ulp at this coordinate "
                             "magnitude, measured on THIS fixture rather than cited",
                "float32_roundtrip_loss_max_abs": quant["float32_roundtrip_loss_max_abs"],
                "float32_ulp_at_coord_absmax": quant["float32_ulp_at_coord_absmax"],
                "pass": bool(quant["float32_roundtrip_loss_max_abs"] > 0.0),
                "pass_meaning": "a measurement, not a threshold: the gate records that the "
                                "mechanism is present and quantified on this fixture",
            },
            "G0iii_no_float64_route": {
                "statement": route["statement"],
                "readback_equals_float32_roundtrip_exactly":
                    route["readback_equals_float32_roundtrip_exactly"],
                "assign_float64_readback_loss_max_abs":
                    route["assign_float64_readback_loss_max_abs"],
                "pass": bool(route["readback_equals_float32_roundtrip_exactly"]),
                "why_exact_equality_not_a_window": (
                    "the claim is about representability, not closeness. Every conclusion in "
                    "this problem rests on the host having no float64 route, so the test is "
                    "bitwise and a tolerance here would be meaningless"),
            },
            "G1_closed_form": _window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], scale_grad,
                "arm A versus the closed-form analytic gradient, componentwise; no finite "
                "difference enters this gate, so it carries no step and no truncation floor"),
            "G2_translation_invariance": dict(_window(
                worst["g2_translation"], WINDOWS["G2_translation_atol"],
                WINDOWS["G2_translation_rtol"], cancellation_scale,
                "sum_i dRg/dr_i == 0 exactly, since Rg is invariant under a rigid "
                "translation; arms A and C are each subject to it"),
                cancellation_scale=cancellation_scale,
                cancellation_scale_derivation=(
                    "the true value is exactly zero, so the honest scale is the sum of the "
                    "3N component magnitudes that must cancel, sum|g_i| -- reported here "
                    "rather than folded into an rtol against max|g_i|"),
                arm_b_residual=invariants["arm_b_tuned_fd"]["translation_residual_max_abs"],
                arm_b_reading=invariants["arm_b_tuned_fd"]["reading"]),
            "G3_euler_homogeneity": dict(_window(
                worst["g3_euler"], WINDOWS["G3_euler_atol"], WINDOWS["G3_euler_rtol"],
                host_value,
                "sum_i (r_i - R_com).dRg/dr_i == Rg exactly, since Rg is homogeneous of "
                "degree one in the centred coordinates"),
                why_this_is_the_sharpest=(
                    "it is the only one of the three identities sensitive to an overall scale "
                    "error in the gradient: a wrong 1/Rg factor passes G2 and G4 and fails here"),
                arm_b_residual=invariants["arm_b_tuned_fd"]["euler_residual_abs"]),
            "G4_rotation_invariance": dict(_window(
                worst["g4_rotation"], WINDOWS["G4_rotation_atol"], WINDOWS["G4_rotation_rtol"],
                rotation_cancellation_scale,
                "sum_i (r_i - R_com) x dRg/dr_i == 0 exactly, since Rg is invariant under a "
                "rigid rotation; it catches axis mixing that G2 and G3 do not"),
                cancellation_scale=rotation_cancellation_scale,
                cancellation_scale_derivation=(
                    "sum_i |r_i - R_com| |g_i|, which for THIS gradient equals Rg exactly: g_i "
                    "is parallel to (r_i - R_com), so the sum telescopes to "
                    "sum_i m_i |r_i-R|^2/(M Rg) = Rg. G3 and G4 therefore share one scale, and "
                    "that is derived rather than noticed after the fact"),
                arm_b_residual=invariants["arm_b_tuned_fd"]["rotation_residual_max_abs"]),
        }
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in snapshot["gates"].values()
            if isinstance(g, dict) and "pass" in g)
    return snapshot


def _time_once(fn):
    fn()
    start = time.perf_counter()
    fn()
    return time.perf_counter() - start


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
