"""Three-arm (and, for one product, two-arm) driver for ADBC-MDA-02.

    python tools/run_adbc_mda_02.py --measure          # pass 1, no verdicts
    python tools/run_adbc_mda_02.py --out <path.json>  # pass 2, graded

WHY TWO PASSES, AND WHY THE FIRST ONE REFUSES TO GRADE

Charter section 5 forbids an unmeasured constant from entering a claim, and the
spec freezes the FORM of every gate while leaving its window to be appended after
measurement. `--measure` therefore runs every arm and reports the deviations with
no verdict at all; the windows below are filled from that run and appended to the
spec with their date.

THE ARM COUNT IS NOT THE SAME FOR THE TWO PRODUCTS, AND THAT IS THE PROBLEM

The RMSD product has three arms: the candidate, a tuned finite difference on the
host, and an analytic arm -- the envelope closed form, which is exact because the
optimal rotation is stationary on SO(3). The ROTATION product has two: nothing
standard exposes an analytic gradient of the optimal-superposition rotation, so
there is no third arm to have. The candidate draft's arm policy requires that be
said out loud rather than papered over by comparing two arms and calling it three,
and it is why the rotation product is graded by EXACT INVARIANTS (G2 orthogonality,
G3 degree-zero homogeneity) instead of against a reference: those need no reference
implementation to exist.

WHAT IS TIMED AND WHAT IS NOT

`prepare` -- the fixture build and the candidate's trace -- runs once, outside every
timed region, as do both step scans and every descriptive sweep.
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
from adapters.candidates import mda_ad_superposition as mda_adapter        # noqa: E402
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import mda_fixture as mf                   # noqa: E402

CAPABILITY = "superposition_gradient"
PROBLEM_ID = "ADBC-MDA-02"
SPEC = "docs/problems/adbc-mda-02.md"

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Rounded UP and then given the margin
#: recorded in `WINDOW_PROVENANCE`, because a window that has to be re-tightened
#: later would invalidate an already frozen snapshot.
WINDOWS = {
    "G0i_rmsd_atol": 1e-13,
    "G0i_rmsd_rtol": 1e-12,
    "G0ii_rotation_atol": 1e-15,
    "G0ii_rotation_rtol": 1e-14,
    "G0iv_stationarity_atol": 1e-12,
    "G0iv_stationarity_rtol": 1e-14,
    "G1_envelope_atol": 1e-15,
    "G1_envelope_rtol": 1e-12,
    "G2_antisymmetry_atol": 1e-18,
    "G2_antisymmetry_rtol": 1e-14,
    "G3_homogeneity_atol": 1e-16,
    "G3_homogeneity_rtol": 1e-14,
    # G4 floors are DIMENSIONLESS. An absolute Angstrom floor would not be a distance to
    # a degeneracy at all: doubling the fixture's coordinate scale doubles every absolute
    # margin while leaving the configuration exactly as close to collinear as before.
    "G4_collinearity_relative_min": 1e-2,
    "G4_coincidence_relative_min": 1e-3,
    "G4_singular_gap_relative_min": 1e-3,
    "G4_min_points": 3,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_mda_02.py --measure, this machine, this env digest",
    "form": ("every numeric window is atol + rtol*scale. G2 and G3 both have an exact zero "
             "for a true value and so take no relative window against their own magnitude: "
             "each is declared against the magnitude of the object whose structure it "
             "constrains -- the rotation Jacobian for G2, the rotation matrix for G3 -- and "
             "that scale is reported beside the gate. G4 is not an accuracy window at all: it "
             "is a TRIPWIRE on distance to declared degenerate configurations, so its floors "
             "are chosen to catch a future fixture wandering in, not fitted to this run."),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {},
}


def _spec_identity(path):
    """Both hashes a snapshot needs to point back at its spec. See the twin runner."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    return {
        "path": os.path.relpath(path, REPO),
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block; the append "
                             "blocks carry windows measured by runs like this one, so only the "
                             "frozen body is a stable join key"),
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


def _host_rmsd_fd(ref, step, n, seed):
    """Central first difference of the host RMSD over the full (N,3) ref array."""
    flat = np.asarray(ref, dtype=np.float64).ravel()
    grad = fd.central_gradient(
        lambda v: mf.host_rmsd(v.reshape(n, 3), n, seed), flat, step)
    return grad.reshape(n, 3)


def _host_rotation_fd(ref, step, n, seed):
    """Central first difference of the host ROTATION over the full (N,3) ref array.

    Shape (3,3,N,3). Written here rather than in `fd.py` because the shared module's
    vector helper is (m,)-valued against (n,)-valued and this product is matrix
    valued; specs section 12 proposal P5 offers it upward if a second problem needs
    the same shape. One pair of host calls serves all nine output elements, which is
    also what makes the finite-difference arm affordable on this product.
    """
    ref = np.asarray(ref, dtype=np.float64)
    out = np.zeros((3, 3, n, 3), dtype=np.float64)
    for i in range(n):
        for c in range(3):
            plus, minus = ref.copy(), ref.copy()
            plus[i, c] += step
            minus[i, c] -= step
            out[:, :, i, c] = (mf.host_rotation(plus, n, seed)
                               - mf.host_rotation(minus, n, seed)) / (2.0 * step)
    return out


def _antisymmetry_residual(rotation, jacobian):
    """max over every differentiation coordinate of ||R^T dR + (R^T dR)^T||_max.

    R^T dR must be antisymmetric because R^T R is identically the identity for all
    inputs; differentiating that identity gives R^T dR + (R^T dR)^T = 0. The rotation
    used here is the CANDIDATE's own, so the gate asks whether its Jacobian is
    consistent with its own value -- and gate G0(ii) separately pins that value to
    the host's, so the pair cannot be satisfied by a matched pair of wrong answers.
    """
    rotation = np.asarray(rotation, dtype=np.float64)
    n = jacobian.shape[2]
    worst, worst_at = 0.0, None
    for i in range(n):
        for c in range(3):
            m = rotation.T @ jacobian[:, :, i, c]
            residual = float(np.abs(m + m.T).max())
            if residual > worst:
                worst, worst_at = residual, {"atom": i, "component": c}
    return worst, worst_at


def run(measure_only: bool, repetitions: int, candidate=None):
    registry_provenance = mda_adapter.register(registry)
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)

    fixture = mf.build_superposition()
    n, seed = mf.SUP_N, mf.SUP_SEED
    ref = fixture["ref"]
    state = adapter.prepare(fixture["conf"], fixture["weights"])   # outside timed regions

    # -- arms ---------------------------------------------------------------
    arm_a_rmsd = adapter.rmsd(state, ref)
    arm_a_rotation = adapter.rotation(state, ref)
    arm_a_rmsd_grad = adapter.rmsd_gradient(state, ref)
    arm_a_rot_jac = adapter.rotation_jacobian(state, ref)

    host = mf.host_superposition(ref, n, seed)
    arm_c = mf.rmsd_closed_form_gradient(ref, None, n, seed)          # host R*
    arm_c_candidate_r = mf.rmsd_closed_form_gradient(ref, arm_a_rotation, n, seed)   # D5

    scan_rmsd = fd.scan(lambda h: _host_rmsd_fd(ref, h, n, seed), arm_c)
    scan_rotation = fd.scan(lambda h: _host_rotation_fd(ref, h, n, seed), arm_a_rot_jac)

    # -- invariants ----------------------------------------------------------
    antisym, antisym_at = _antisymmetry_residual(arm_a_rotation, arm_a_rot_jac)
    homogeneity = np.einsum("abic,ic->ab", arm_a_rot_jac, ref)
    scaled_rotation = adapter.rotation(state, ref * mf.SUP_HOMOGENEITY_ALPHA)

    convention = mf.convention_probe(n, seed)
    stationarity_host = mf.stationarity_probe(ref, host["rotation"], n, seed)
    stationarity_candidate = mf.stationarity_probe(ref, arm_a_rotation, n, seed)
    margins = mf.degeneracy_margins(ref, n, seed)
    det_route = adapter.det_gradient_route(state, ref)
    alt_readings = mf.alternative_convention_readings(n, seed)

    scale_rmsd_grad = float(np.abs(arm_c).max())
    scale_rot_jac = float(np.abs(arm_a_rot_jac).max())
    scale_rotation = float(np.abs(arm_a_rotation).max())

    worst = {
        "g0i_rmsd_value": abs(arm_a_rmsd - host["rmsd"]),
        "g0ii_rotation_value": float(np.abs(arm_a_rotation - host["rotation"]).max()),
        "g0iv_stationarity_host": stationarity_host["stationarity_residual_max_abs"],
        "g0iv_stationarity_candidate": stationarity_candidate["stationarity_residual_max_abs"],
        "g1_envelope": float(np.abs(arm_a_rmsd_grad - arm_c).max()),
        "g2_antisymmetry": antisym,
        "g3_homogeneity": float(np.abs(homogeneity).max()),
        "g3_direct_rescale_check": float(np.abs(scaled_rotation - arm_a_rotation).max()),
        "d1_rmsd_fd_valley": scan_rmsd["oracle_tuned"]["abs_err_vs_analytic"],
        "d2_rotation_fd_valley": scan_rotation["oracle_tuned"]["abs_err_vs_analytic"],
        "rmsd_gradient_scale": scale_rmsd_grad,
        "rotation_jacobian_scale": scale_rot_jac,
        "rmsd_scale": host["rmsd"],
    }

    # -- paired timing -------------------------------------------------------
    rmsd_step = scan_rmsd["oracle_tuned"]["h"]
    rotation_step = scan_rotation["oracle_tuned"]["h"]
    timing_rmsd = pairing.paired_timing({
        "A_shadow_ad": lambda: adapter.rmsd_gradient(state, ref),
        "B_tuned_fd": lambda: _host_rmsd_fd(ref, rmsd_step, n, seed),
        "C_envelope_closed_form": lambda: mf.rmsd_closed_form_gradient(ref, None, n, seed),
    }, repetitions=repetitions)
    timing_rmsd["product"] = "dRMSD/dref"
    timing_rmsd["arm_b_step_used"] = rmsd_step
    timing_rmsd["ratios"] = pairing.ratios(timing_rmsd, "C_envelope_closed_form")

    timing_rotation = pairing.paired_timing({
        "A_shadow_ad": lambda: adapter.rotation_jacobian(state, ref),
        "B_tuned_fd": lambda: _host_rotation_fd(ref, rotation_step, n, seed),
    }, repetitions=repetitions)
    timing_rotation["product"] = "dR/dref"
    timing_rotation["arm_b_step_used"] = rotation_step
    timing_rotation["ratios"] = pairing.ratios(timing_rotation, "B_tuned_fd")
    timing_rotation["arm_count_note"] = (
        "TWO arms, not three. No standard tool exposes an analytic gradient of the "
        "optimal-superposition rotation, so there is no arm C here and the baseline for the "
        "ratio is arm B. Spec section 4 requires this be stated rather than hidden")

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(["MDAnalysis", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(),
                          selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(CAPABILITY),
                          **registry_provenance),
        "host": fixture["config"],
        "arm_policy": {
            "rmsd_product_arms": 3,
            "rotation_product_arms": 2,
            "why_they_differ": ("the RMSD has a mature analytic gradient (the Kearsley "
                                "quaternion-fit derivative shipped by Colvars) and the "
                                "rotation matrix has none in any standard tool. A problem that "
                                "quietly compared two arms and called it three would be "
                                "reporting agreement between two approximations"),
            "rotation_product_oracle": ("exact invariants only: G2 orthogonality and G3 "
                                        "degree-zero homogeneity. Neither needs a reference "
                                        "implementation to exist, which is what makes this "
                                        "product gradeable at all"),
            "arm_c_uses_host_rotation": ("if arm C took R* from the package under test, arm A "
                                         "and arm C would share one JAX SVD and the gate would "
                                         "collapse into a package-versus-itself check. The "
                                         "candidate-R* variant is descriptive item D5"),
            "envelope_closed_form": "dRMSD/dref_i = w_i (ref_i - R^T conf_i) / (N * RMSD)",
        },
        "graded_domain_distance": {
            "candidate_ci_fixture": mf.SUP_GRADED_FIXTURE,
            "this_problem": {
                "n_points": n,
                "configuration": fixture["config"]["conf"],
                "scale": mf.SUP_SCALE,
                "seed": seed,
                "gradient_weights": "NON-UNIFORM, and the gradient is graded on them",
                "oracle": "envelope identity plus two exact invariants",
                "invariant_gates": "G2 orthogonality, G3 degree-zero homogeneity",
                "stationarity_residual": "measured and graded (G0(iv))",
            },
            "note": ("spec section 9a: size, configuration relationship, coordinate scale, "
                     "weight structure and ORACLE TYPE are all away from the CI point. Two of "
                     "those -- grading a gradient on non-uniform weights, and grading against "
                     "exact identities rather than against finite differences -- are "
                     "directions the CI fixture never goes"),
        },
        "value_pregate": {
            "arm_a_rmsd": arm_a_rmsd, "host_rmsd": host["rmsd"],
            "rmsd_abs_deviation": worst["g0i_rmsd_value"],
            "rotation_max_abs_deviation": worst["g0ii_rotation_value"],
            "host_rotation_determinant": float(np.linalg.det(host["rotation"])),
            "candidate_rotation_determinant": float(np.linalg.det(arm_a_rotation)),
        },
        "convention_probe_g0iii": convention,
        "stationarity_probe_g0iv": {"host_rotation": stationarity_host,
                                    "candidate_rotation": stationarity_candidate},
        "degeneracy_margins_g4": margins,
        "arm_b_step_scan_rmsd": scan_rmsd,
        "arm_b_step_scan_rotation": scan_rotation,
        "measured_worst_case": worst,
        "timing": {"rmsd_product": timing_rmsd, "rotation_product": timing_rotation},
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "parameter_count_axis": "exists (3N components of ref) but is NOT swept here; the "
                                    "sweep lives in ADBC-MDA-01's descriptive item D6, and "
                                    "duplicating it on a microsecond-per-call compiled kernel "
                                    "would measure dispatch overhead rather than scaling",
            "scoreable_scaling_exponent": "not_scored — charter section 4 keeps speed descriptive",
            "feasibility_cap": "single-machine milliseconds per arm; observed, see timing",
            "constant_factor_speed": "descriptive only, not scored",
        },
        "non_claims": [
            "no claim that any published number is reproduced",
            "no claim that 'no standard tool exposes this gradient' was re-verified in this "
            "session; it is carried from the package's 2026-08-14 R2 check and the companion "
            "matrix, flagged negative_claim_reverified: false",
            "no claim that the rotation Jacobian is obtainable ONLY by AD: a closed form is "
            "derivable, and the reading here is availability and effort, not feasibility",
            "no claim that G2 and G3 are sufficient for correctness; they are necessary "
            "conditions, and the spec's non-claims say so",
            "no claim that these speed ratios extrapolate; AD is EXPECTED to lose here and does",
            "no claim that any result extends into the declared degenerate domain",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
        ],
    }

    # Descriptive records are emitted by BOTH passes: `--measure` withholds verdicts,
    # not measurements.
    snapshot["descriptive"] = {
        "D1_honest_fd_baseline_rmsd": {
            "statement": "arm B on the RMSD product at its scan valley versus arm C, whole "
                         "scan kept",
            "oracle_tuned_step": scan_rmsd["oracle_tuned"]["h"],
            "oracle_tuned_abs_err": worst["d1_rmsd_fd_valley"],
            "minimum_is_interior": scan_rmsd["oracle_tuned"]["minimum_is_interior"],
            "self_tuned": scan_rmsd["self_tuned"],
        },
        "D2_fd_baseline_rotation_reference_is_arm_a": {
            "statement": ("arm B on the ROTATION product at its scan valley. THE REFERENCE IS "
                          "ARM A, because no analytic value exists -- that absence is the "
                          "problem's point, which is why this is a descriptive record and not "
                          "a gate"),
            "oracle_tuned_step": scan_rotation["oracle_tuned"]["h"],
            "oracle_tuned_abs_err": worst["d2_rotation_fd_valley"],
            "minimum_is_interior": scan_rotation["oracle_tuned"]["minimum_is_interior"],
            "self_tuned": scan_rotation["self_tuned"],
            "what_a_practitioner_without_ad_gets": {
                "best_achievable_abs_err": worst["d2_rotation_fd_valley"],
                "cost_in_host_calls": 6 * n,
                "reading": ("this is the honest measure of what the missing analytic arm "
                            "costs: not impossibility, but a finite-difference estimate whose "
                            "accuracy is bounded by a step scan the practitioner must run"),
            },
        },
        "D3_determinant_route": {
            "statement": "d(det R)/dref through the sarrus_det entry; det R is identically 1, "
                         "so the gradient is identically zero",
            "det_value": det_route["det_value"],
            "det_gradient_max_abs": det_route["det_gradient_max_abs"],
            "not_a_gate_because": ("same package, same AD engine; a routing check rather than "
                                   "an independent oracle. It is also implied by G2 -- the "
                                   "trace of an antisymmetric matrix vanishes -- so it adds "
                                   "route coverage, not logical strength"),
        },
        "D4_convention_divergence_predicted_then_measured": alt_readings,
        "D5_arm_c_with_candidate_rotation": {
            "statement": "the envelope closed form evaluated with the CANDIDATE's R* instead "
                         "of the host's; quantifies what arm C's independence costs",
            "deviation_from_arm_a": float(np.abs(arm_a_rmsd_grad - arm_c_candidate_r).max()),
            "deviation_of_graded_arm_c_from_arm_a": worst["g1_envelope"],
            "reading": ("the difference between the two is the G0(ii) rotation deviation "
                        "propagated through the closed form; the graded arm keeps the host's "
                        "R* because independence is worth more than the tighter number"),
        },
        "D6_rotation_jacobian_reading": {
            "statement": "magnitude of the rotation Jacobian, descriptively",
            "jacobian_absmax_per_angstrom": scale_rot_jac,
            "n_elements": int(arm_a_rot_jac.size),
            "reading": ("dR/dref is what an orientation-restraint bias force needs; its "
                        "magnitude sets how strongly the restraint couples back to the "
                        "coordinates. No sampling consequence is asserted"),
        },
    }

    if not measure_only:
        WINDOW_PROVENANCE["measured_maxima_this_pass"] = dict(worst)
        WINDOW_PROVENANCE["margins_over_measured"] = {
            "G0i": "allowed %.3e against measured %.3e" % (
                WINDOWS["G0i_rmsd_atol"] + WINDOWS["G0i_rmsd_rtol"] * host["rmsd"],
                worst["g0i_rmsd_value"]),
            "G0ii": "allowed %.3e against measured %.3e" % (
                WINDOWS["G0ii_rotation_atol"] + WINDOWS["G0ii_rotation_rtol"] * scale_rotation,
                worst["g0ii_rotation_value"]),
            "G0iv": "allowed %.3e against measured %.3e (host route)" % (
                WINDOWS["G0iv_stationarity_atol"]
                + WINDOWS["G0iv_stationarity_rtol"]
                * stationarity_host["objective_scale_max_abs_K"],
                worst["g0iv_stationarity_host"]),
            "G1": "allowed %.3e against measured %.3e" % (
                WINDOWS["G1_envelope_atol"] + WINDOWS["G1_envelope_rtol"] * scale_rmsd_grad,
                worst["g1_envelope"]),
            "G2": "allowed %.3e against measured %.3e" % (
                WINDOWS["G2_antisymmetry_atol"]
                + WINDOWS["G2_antisymmetry_rtol"] * scale_rot_jac, worst["g2_antisymmetry"]),
            "G3": "allowed %.3e against measured %.3e" % (
                WINDOWS["G3_homogeneity_atol"]
                + WINDOWS["G3_homogeneity_rtol"] * scale_rotation, worst["g3_homogeneity"]),
            "G4": ("dimensionless tripwire floors, not a fit: relative collinearity >= %.0e "
                   "against measured %.4f, relative RMSD >= %.0e against measured %.4f, "
                   "relative singular gap >= %.0e against measured %.4f, N > %d against %d" % (
                       WINDOWS["G4_collinearity_relative_min"],
                       margins["collinearity_margin_relative"],
                       WINDOWS["G4_coincidence_relative_min"],
                       margins["coincidence_margin_relative"],
                       WINDOWS["G4_singular_gap_relative_min"],
                       margins["h_min_singular_value_gap_relative"],
                       WINDOWS["G4_min_points"], n)),
        }
        snapshot["window_provenance"] = WINDOW_PROVENANCE
        snapshot["gates"] = {
            "G0i_rmsd_value": _window(
                worst["g0i_rmsd_value"], WINDOWS["G0i_rmsd_atol"], WINDOWS["G0i_rmsd_rtol"],
                host["rmsd"],
                "arm A's RMSD equals the host qcprot.CalcRMSDRotationalMatrix return value"),
            "G0ii_rotation_value_convention_lock": dict(_window(
                worst["g0ii_rotation_value"], WINDOWS["G0ii_rotation_atol"],
                WINDOWS["G0ii_rotation_rtol"], scale_rotation,
                "arm A's R equals the host's rot out-parameter elementwise"),
                why_this_is_the_convention_lock=(
                    "the orientation R = Vt.T diag(1,1,d) U.T cannot be identified from "
                    "superposition residuals: for non-superimposable inputs every candidate "
                    "orientation leaves a large residual. Value parity on the matrix itself "
                    "is the only thing that pins it"),
                host_determinant=float(np.linalg.det(host["rotation"]))),
            "G0iii_host_conventions": {
                "statement": ("four readings of the host on THIS fixture -- raw weights, "
                              "mean-normalised weights, uniform weights, centred inputs -- "
                              "must be mutually distinct, and the host must be the first"),
                "readings": convention["readings"],
                "all_readings_mutually_distinct": convention["all_readings_mutually_distinct"],
                "min_pairwise_separation": convention["min_pairwise_separation"],
                "host_matches_reading": convention["host_matches_reading"],
                "host_matches_exactly": convention["host_matches_exactly"],
                "pass": bool(convention["all_readings_mutually_distinct"]
                             and convention["host_matches_exactly"]),
                "why_discriminability_first": (
                    "on a fixture where two readings coincide, matching the host proves "
                    "nothing about which convention it follows; the gate therefore grades "
                    "that the fixture can tell them apart before it grades the attribution"),
                "measured_note": convention["measured_note"],
            },
            "G0iv_superposition_stationarity": dict(_window(
                worst["g0iv_stationarity_host"], WINDOWS["G0iv_stationarity_atol"],
                WINDOWS["G0iv_stationarity_rtol"],
                stationarity_host["objective_scale_max_abs_K"],
                "max|R^T K - (R^T K)^T| == 0 at the superposition optimum; this is the "
                "PREMISE of gate G1's envelope identity, measured rather than assumed"),
                candidate_route_residual=worst["g0iv_stationarity_candidate"],
                relative_residual_host=stationarity_host["relative_residual"],
                why_this_gate_exists=(
                    "the candidate draft's second risk item requires the problem to state how "
                    "converged the superposition is. This is that number, taken directly from "
                    "the tangential gradient of the objective rather than inferred from the "
                    "host's iteration count")),
            "G1_envelope_identity": dict(_window(
                worst["g1_envelope"], WINDOWS["G1_envelope_atol"], WINDOWS["G1_envelope_rtol"],
                scale_rmsd_grad,
                "arm A (differentiating THROUGH the optimal rotation) equals arm C "
                "(differentiating at FIXED optimal rotation), componentwise"),
                why_this_is_exact=(
                    "R* is the argmax over SO(3) of a smooth objective, so the objective's "
                    "derivative along every tangent direction vanishes there; dR*/dx is "
                    "tangent, so the chain-rule term through R* contributes exactly nothing. "
                    "Agreement is an identity, not a tolerance negotiation")),
            "G2_rotation_orthogonality": dict(_window(
                worst["g2_antisymmetry"], WINDOWS["G2_antisymmetry_atol"],
                WINDOWS["G2_antisymmetry_rtol"], scale_rot_jac,
                "R^T (dR/dx_k) is antisymmetric for every one of the 3N differentiation "
                "coordinates, since R^T R is identically the identity"),
                worst_at=antisym_at,
                n_coordinates_checked=3 * n,
                jacobian_scale=scale_rot_jac,
                why_no_reference_is_needed=(
                    "this is the rotation product's only true oracle and it needs no reference "
                    "implementation at all -- which is what lets the problem grade a derivative "
                    "that nothing standard exposes"),
                necessary_not_sufficient=(
                    "an implementation whose whole Jacobian carried the same wrong scalar would "
                    "pass this and fail G3; the spec's non-claims record that the pair is "
                    "necessary rather than sufficient")),
            "G3_rotation_homogeneity": dict(_window(
                worst["g3_homogeneity"], WINDOWS["G3_homogeneity_atol"],
                WINDOWS["G3_homogeneity_rtol"], scale_rotation,
                "sum_ic ref_ic dR/dref_ic == 0, since R is homogeneous of degree zero in ref"),
                direct_rescale_check={
                    "alpha": mf.SUP_HOMOGENEITY_ALPHA,
                    "max_abs_difference": worst["g3_direct_rescale_check"],
                    "statement": "R(alpha*ref, conf) equals R(ref, conf) directly, as well as "
                                 "in the derivative form above",
                },
                independent_of_g2=(
                    "G2 constrains the STRUCTURE of the Jacobian in each coordinate direction; "
                    "G3 constrains its integral along the radial direction. Neither implies "
                    "the other")),
            "G4_degenerate_domain_margins": {
                "statement": ("distance to every declared degenerate configuration, each above "
                              "a floor. A tripwire, not an accuracy window: the declared-error "
                              "policy excludes these configurations, and this gate is what "
                              "makes the exclusion a measurement rather than a promise"),
                "floors_are_dimensionless": (
                    "an absolute Angstrom floor would not measure distance to a degeneracy: "
                    "doubling the fixture's coordinate scale doubles every absolute margin "
                    "while leaving the configuration exactly as close to collinear as before. "
                    "Both forms are reported; the relative ones are what is graded"),
                "collinearity_margin_relative": margins["collinearity_margin_relative"],
                "collinearity_margin_absolute": margins["collinearity_margin"],
                "collinearity_floor": WINDOWS["G4_collinearity_relative_min"],
                "coincidence_margin_relative": margins["coincidence_margin_relative"],
                "coincidence_margin_rmsd": margins["coincidence_margin_rmsd"],
                "coincidence_floor": WINDOWS["G4_coincidence_relative_min"],
                "h_min_singular_value_gap_relative": margins["h_min_singular_value_gap_relative"],
                "h_min_singular_value_gap": margins["h_min_singular_value_gap"],
                "h_smallest_singular_value_relative": margins["h_smallest_singular_value_relative"],
                "singular_gap_floor": WINDOWS["G4_singular_gap_relative_min"],
                "n_points": n,
                "min_points_floor": WINDOWS["G4_min_points"],
                "arm_a_only_margin": ("the singular-value margin belongs to arm A alone: the "
                                      "host's QCP route has no explicit SVD and therefore no "
                                      "1/(sigma_i - sigma_j) and no sign(det) flip. Two routes "
                                      "equivalent in VALUE are not equivalent in SINGULARITY "
                                      "STRUCTURE, and only a cross-algorithm comparison sees it"),
                "pass": bool(margins["collinearity_margin_relative"]
                             >= WINDOWS["G4_collinearity_relative_min"]
                             and margins["coincidence_margin_relative"]
                             >= WINDOWS["G4_coincidence_relative_min"]
                             and margins["h_min_singular_value_gap_relative"]
                             >= WINDOWS["G4_singular_gap_relative_min"]
                             and n > WINDOWS["G4_min_points"]),
                "degenerate_domain_is_excluded_not_probed": (
                    "probing it is the package CI's section 3.4 job and charter section 1 "
                    "forbids repeating that here"),
            },
        }
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in snapshot["gates"].values()
            if isinstance(g, dict) and "pass" in g)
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
