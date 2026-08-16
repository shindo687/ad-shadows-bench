"""Three-arm driver for ADBC-BLT2-01. Writes one frozen snapshot.

    python tools/run_adbc_blt2_01.py --measure          # pass 1, no verdicts
    python tools/run_adbc_blt2_01.py --out <path.json>  # pass 2, graded

Same two-pass discipline as the QuSpin driver, for the same reason: charter
section 5 forbids an unmeasured constant from entering a claim, so the first pass
reports deviations with no verdict and the windows below are filled from it and
appended to the spec under their measurement date.

THE TWO MAIN GATES CONTAIN NO FINITE DIFFERENCE, AND THAT IS THE POINT OF THE PROBLEM

G1 and G2 compare the candidate against the host's own analytic derivatives, which
ship in the same `getBands(curvature=True)` call. There is no step, no truncation
floor and no step-scan valley anywhere in either gate. The finite-difference arm is
here to be described (D1) and to re-measure the differentiation convention (G0), not
to grade. That is what makes this a calibration problem: the gate is against truth,
so a failure indicts the candidate or this pipeline and nothing else.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from adapters import registry                                    # noqa: E402
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import blt2_fixture as bf                  # noqa: E402

CAPABILITY = "band_derivative"
PROBLEM_ID = "ADBC-BLT2-01"
SPEC = "docs/problems/adbc-blt2-01.md"

#: A reciprocal lattice vector for the translational-invariance gate G3.
G_INDICES = (1, 0, 1)
#: Fractional coordinate for the descriptive effective-mass read D3. Near Gamma but
#: not on it: the curvature is well defined at Gamma, but keeping the read off the
#: symmetry point means the same point can also be quoted next to a nonzero velocity.
D3_FRACTIONAL = (0.02, 0.02, 0.02)

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. G2's window is declared INDEPENDENTLY of
#: G1's, per spec section 6: the second-order quantity has a different scale and a
#: deeper AD path, and inheriting the first-order window would be an assumption.
WINDOWS = {
    "G1_atol": 1e-15,
    "G1_rtol": 1e-13,
    "G2_atol": 1e-14,
    "G2_rtol": 1e-13,
    "G3_atol": 1e-13,
    "G3_rtol": 1e-12,
    "G4_atol": 1e-16,
    "G4_rtol": 1e-14,
    "G0_convention_discrimination_min_ratio": 1e4,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_blt2_01.py --measure, this machine, this env digest",
    "form": ("every window is atol + rtol*scale, never atol alone: the quantities here span "
             "orders of magnitude across components and derivative orders, and this project's "
             "cross-package checklist records absolute-only windows as a category error on "
             "such an axis. G4 was in fact first written atol-only at 1e-16 and the measure "
             "pass rejected it at 1.33e-15 -- kept here because it is the clause earning its "
             "place, not a hypothetical"),
    "measured_maxima_this_pass": {
        "G1_first_order": 5.218048e-15,
        "G2_second_order": 1.310063e-14,
        "G3_translation_exact_arms": 1.221245e-14,
        "G4_curvature_symmetry": 1.332268e-15,
        "G0_min_discrimination_ratio": 1.379372e+08,
        "velocity_scale": 4.060314e-01,
        "curvature_scale": 2.947732e+00,
    },
    "margins_over_measured": {
        "G1": "allowed 4.2e-14 against measured 5.2e-15, about 8x",
        "G2": "allowed 3.0e-13 against measured 1.3e-14, about 23x",
        "G3": "allowed 3.1e-12 against measured 1.2e-14, about 250x -- looser on purpose: "
              "the identity is exact, so the window only has to exclude a real breakage",
        "G4": "allowed 3.0e-14 against measured 1.3e-15, about 22x",
        "G0": "floor 1e4 against measured 1.4e8; a tripwire for a future evaluation point "
              "drifting to where the two conventions agree, not a fit to this run",
    },
    "independence_note": ("G2 is declared from its own measurement and does not inherit "
                          "G1's numbers, per spec section 6"),
}


def _sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _spec_identity(path):
    """Both hashes a snapshot needs to point back at its spec, and why there are two.

    A spec grows a dated append block carrying the windows this very run measured,
    so hashing the whole file makes the snapshot's pointer chase its own tail: the
    text changes right after grading, every time, by construction. `frozen_body`
    is the part ABOVE the first append -- the judgement that was frozen before any
    implementation existed, which is what the run actually graded against, and which
    is stable across every later append. The whole-file hash is kept beside it so a
    reader can still tell which revision of the document was on disk.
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


def _dev(a, b):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    return float(np.max(np.abs(a - b)))


def _window(measured, atol, rtol, scale, statement):
    allowed = atol + rtol * abs(scale)
    return {"statement": statement, "measured_abs_deviation": measured,
            "allowed": allowed, "atol": atol, "rtol": rtol, "scale": abs(scale),
            "pass": bool(measured <= allowed)}


def _resolve_candidate(explicit):
    """Which candidate to grade. Charter section 3's neutrality clause, made operational.

    The problem is defined on host quantities and reaches a package only by CAPABILITY
    name, so which package answers is a runtime choice, not something the problem knows.
    With one candidate registered this resolves to it and says so in the snapshot; with
    two it REFUSES to pick, because silently grading one of them would put a name on a
    frozen snapshot that nobody chose.
    """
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


def run(measure_only: bool, repetitions: int, candidate=None):
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)
    host = bf.build()
    state = adapter.prepare(host["equivalences"], host["lattvec"], host["coeffs"],
                            bf.BAND_INDEX)          # outside every timed region
    points = bf.evaluation_points()
    g_vector = bf.reciprocal_lattice_vector(G_INDICES)

    per_point = []
    for k in points:
        v_c, c_c = bf.host_velocity_and_curvature(k)          # arm C, one host call
        v_a = adapter.gradient(state, k)                      # arm A
        c_a = adapter.hessian(state, k)
        e_a, e_c = adapter.energy(state, k), bf.host_energy(k)

        scan_v = fd.scan(lambda s, kk=k: fd.central_gradient(bf.host_energy, kk, s), v_c)
        scan_c = fd.scan(lambda s, kk=k: fd.central_hessian(bf.host_energy, kk, s), c_c)

        # G0: does this evaluation point actually discriminate the convention? The
        # fractional reading is scanned too, so "decisively worse" is a comparison of
        # two tuned floors and not of a tuned number against an untuned one.
        kfrac = bf.fractional_from_cartesian(k)
        scan_frac = fd.scan(
            lambda s, kf=kfrac: fd.central_gradient(bf.host_energy_of_fractional, kf, s), v_c)

        # D2 instrument comparison: differentiating the host's ANALYTIC velocity once
        # versus differentiating the host's VALUE twice. Descriptive only -- the second
        # instrument needs the host to ship a first analytic derivative, which is
        # exactly the assumption the frozen no-AD arm refuses to make.
        scan_c_from_v = fd.scan(
            lambda s, kk=k: fd.central_gradient_of_vector(bf.host_velocity, kk, s), c_c)

        # G3 at the translated point, all three arms.
        kg = k + g_vector
        v_c_g, c_c_g = bf.host_velocity_and_curvature(kg)
        v_a_g, c_a_g = adapter.gradient(state, kg), adapter.hessian(state, kg)
        step_v = scan_v["oracle_tuned"]["h"]
        step_c = scan_c["oracle_tuned"]["h"]
        v_b = fd.central_gradient(bf.host_energy, k, step_v)
        v_b_g = fd.central_gradient(bf.host_energy, kg, step_v)
        c_b = fd.central_hessian(bf.host_energy, k, step_c)
        c_b_g = fd.central_hessian(bf.host_energy, kg, step_c)

        c_alt = adapter.alternative_hessian(state, k)

        per_point.append({
            "k_cartesian": k.tolist(),
            "k_fractional": kfrac.tolist(),
            "energy": {"arm_a": e_a, "arm_c_host": e_c, "abs_deviation": abs(e_a - e_c)},
            "arm_a_shadow_ad": {"velocity": v_a.tolist(), "curvature": c_a.tolist()},
            "arm_b_tuned_fd": {"velocity_scan": scan_v, "curvature_scan": scan_c,
                               "velocity_at_valley": v_b.tolist(),
                               "curvature_at_valley": c_b.tolist()},
            "arm_c_host_analytic": {"velocity": v_c.tolist(), "curvature": c_c.tolist()},
            "g1_deviation": _dev(v_a, v_c),
            "g2_deviation": _dev(c_a, c_c),
            "g4_symmetry_residual": {"arm_a": _dev(c_a, c_a.T), "arm_c": _dev(c_c, c_c.T)},
            "g3_translation": {
                "G_cartesian": g_vector.tolist(),
                "arm_a": {"velocity": _dev(v_a, v_a_g), "curvature": _dev(c_a, c_a_g)},
                "arm_b": {"velocity": _dev(v_b, v_b_g), "curvature": _dev(c_b, c_b_g)},
                "arm_c": {"velocity": _dev(v_c, v_c_g), "curvature": _dev(c_c, c_c_g)},
                "energy_arm_c": abs(bf.host_energy(k) - bf.host_energy(kg)),
                "reading": ("arm B's residual is dominated by its finite-difference floor, "
                            "not by any breakdown of periodicity; arms A and C carry the "
                            "exact-identity reading"),
            },
            "g0_convention": {
                "cartesian_tuned_floor": scan_v["oracle_tuned"]["abs_err_vs_analytic"],
                "fractional_tuned_floor": scan_frac["oracle_tuned"]["abs_err_vs_analytic"],
                "discrimination_ratio": (
                    scan_frac["oracle_tuned"]["abs_err_vs_analytic"]
                    / scan_v["oracle_tuned"]["abs_err_vs_analytic"]),
                "fractional_scan": scan_frac,
                "statement": ("the host analytic velocity is +dE/dk_cartesian; the ratio shows "
                              "this evaluation point separates the two conventions rather than "
                              "sitting where they happen to agree"),
            },
            "d2_instrument_comparison": {
                "second_order_from_value_function": {
                    "best_step": scan_c["oracle_tuned"]["h"],
                    "abs_err_vs_analytic": scan_c["oracle_tuned"]["abs_err_vs_analytic"]},
                "second_order_from_analytic_velocity": {
                    "best_step": scan_c_from_v["oracle_tuned"]["h"],
                    "abs_err_vs_analytic": scan_c_from_v["oracle_tuned"]["abs_err_vs_analytic"],
                    "full_scan": scan_c_from_v},
                "floor_ratio_value_over_velocity": (
                    scan_c["oracle_tuned"]["abs_err_vs_analytic"]
                    / scan_c_from_v["oracle_tuned"]["abs_err_vs_analytic"]),
                "why_not_an_arm": ("this instrument needs the host to ship a first analytic "
                                   "derivative; the frozen no-AD arm must not assume that, so "
                                   "this stays descriptive (spec section 4)"),
            },
            "candidate_route_cross_check": {
                "alternative_curvature": c_alt.tolist(),
                "deviation_from_primary_route": _dev(c_alt, c_a),
                "note": ("second order by the package's OTHER entry (Jacobian of its closed-form "
                         "velocity) instead of the second derivative of its energy; recorded so a "
                         "route disagreement would be visible, never used by a gate"),
            },
        })

    worst = {
        "g1": max(p["g1_deviation"] for p in per_point),
        "g2": max(p["g2_deviation"] for p in per_point),
        "g3_exact_arms": max(max(p["g3_translation"][a][q] for a in ("arm_a", "arm_c")
                                 for q in ("velocity", "curvature")) for p in per_point),
        "g3_arm_b": max(max(p["g3_translation"]["arm_b"][q] for q in ("velocity", "curvature"))
                        for p in per_point),
        "g4": max(max(p["g4_symmetry_residual"].values()) for p in per_point),
        "g0_min_discrimination_ratio": min(p["g0_convention"]["discrimination_ratio"]
                                           for p in per_point),
        "energy": max(p["energy"]["abs_deviation"] for p in per_point),
        "d1_velocity": max(p["arm_b_tuned_fd"]["velocity_scan"]["oracle_tuned"]
                           ["abs_err_vs_analytic"] for p in per_point),
        "d1_curvature": max(p["arm_b_tuned_fd"]["curvature_scan"]["oracle_tuned"]
                            ["abs_err_vs_analytic"] for p in per_point),
        "route_cross_check": max(p["candidate_route_cross_check"]
                                 ["deviation_from_primary_route"] for p in per_point),
        "velocity_scale": max(float(np.max(np.abs(p["arm_c_host_analytic"]["velocity"])))
                              for p in per_point),
        "curvature_scale": max(float(np.max(np.abs(p["arm_c_host_analytic"]["curvature"])))
                               for p in per_point),
    }

    # D3: the effective-mass read, descriptive. Compared against the INJECTED mass,
    # a constructed oracle -- spec section 6 keeps this off the gate list because its
    # residual is dominated by interpolation error, not by differentiation error.
    k_d3 = host["rlattvec"] @ np.asarray(D3_FRACTIONAL, dtype=np.float64)
    c_d3_a, c_d3_c = adapter.hessian(state, k_d3), bf.host_curvature(k_d3)
    c_gamma = bf.host_curvature(np.zeros(3))
    d3 = {
        "near_gamma_fractional": list(D3_FRACTIONAL),
        "near_gamma_cartesian": k_d3.tolist(),
        "injected_effective_mass": bf.INJECTED_EFFECTIVE_MASS,
        "effective_mass_eigenvalues_arm_a": sorted(
            np.linalg.eigvalsh(np.linalg.inv(c_d3_a)).tolist()),
        "effective_mass_eigenvalues_arm_c": sorted(
            np.linalg.eigvalsh(np.linalg.inv(c_d3_c)).tolist()),
        "effective_mass_eigenvalues_at_gamma_arm_c": sorted(
            np.linalg.eigvalsh(np.linalg.inv(c_gamma)).tolist()),
        "why_not_a_gate": ("the residual against the injected mass is dominated by "
                           "interpolation error -- finite mesh plus bump damping -- not by "
                           "differentiation error; gating on it would judge the derivative "
                           "with a number that measures the fit"),
    }

    arms = {
        "A_shadow_ad": lambda: [(adapter.gradient(state, k), adapter.hessian(state, k))
                                for k in points],
        "B_tuned_fd": lambda: [
            (fd.central_gradient(bf.host_energy, k,
                                 p["arm_b_tuned_fd"]["velocity_scan"]["oracle_tuned"]["h"]),
             fd.central_hessian(bf.host_energy, k,
                                p["arm_b_tuned_fd"]["curvature_scan"]["oracle_tuned"]["h"]))
            for k, p in zip(points, per_point)],
        "C_host_analytic": lambda: [bf.host_velocity_and_curvature(k) for k in points],
    }
    timing = pairing.paired_timing(arms, repetitions=repetitions)
    timing["workload"] = ("velocity and curvature at all %d frozen evaluation points, "
                          "identical scientific product on every arm" % len(points))
    timing["ratios"] = pairing.ratios(timing, "C_host_analytic")

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["BoltzTraP2", "jax", "jaxlib", "numpy", "scipy", "spglib", "ase"]),
        "candidate": dict(adapter.describe(),
                          selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(
                              CAPABILITY)),
        "host": dict(host["config"],
                     n_irreducible_k=host["n_irreducible_k"],
                     n_equivalence_classes=host["n_equivalence_classes"],
                     n_star_members_total=host["n_star_members_total"]),
        "graded_domain_distance": {
            "candidate_ci_fixture": bf.GRADED_FIXTURE,
            "this_problem": {"a_lattice_angstrom": bf.A_LATTICE, "nk": bf.NK,
                             "interpolation_factor": bf.INTERPOLATION_FACTOR,
                             "injected_effective_mass": bf.INJECTED_EFFECTIVE_MASS,
                             "n_star_members_total": host["n_star_members_total"]},
            "note": ("spec section 9a: same host API, same convention, same dtype path, same "
                     "differentiated function object -- a different fixture instance and "
                     "different evaluation points"),
        },
        "per_point": per_point,
        "measured_worst_case": worst,
        "d3_effective_mass": d3,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("not_applicable — three differentiation variables, "
                                           "fixed; this problem has no parameter-count axis"),
            "feasibility_cap": "single-machine seconds per arm; observed, see timing",
            "constant_factor_speed": ("descriptive only, not scored; here it is close to "
                                      "meaningless on its own terms -- the host analytic "
                                      "derivative is free and the two measured routes sit in "
                                      "two different runtimes"),
        },
        "non_claims": [
            "no claim that any BoltzTraP/BoltzTraP2 published number is reproduced",
            "no claim that these speed ratios extrapolate to other hardware, band counts "
            "or fixtures",
            "no claim that AD beats FD or beats the host analytic derivative here; the host "
            "derivative is free and this problem exists to calibrate",
            "no claim beyond branch-free entries: the conclusion does not extrapolate to "
            "entries that do have a branch (spec section 9b)",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
            "no claim of covering blt2-ad's scientific value: one route through one of 8 entries",
        ],
    }

    if not measure_only:
        snapshot["window_provenance"] = WINDOW_PROVENANCE
        snapshot["gates"] = {
            "G0_convention_recheck": {
                "statement": ("the host analytic velocity is +dE/dk_cartesian, re-measured on "
                              "THIS fixture; the fractional reading must be decisively worse, "
                              "which proves the evaluation points discriminate"),
                "min_discrimination_ratio": worst["g0_min_discrimination_ratio"],
                "required_min_ratio": WINDOWS["G0_convention_discrimination_min_ratio"],
                "pass": bool(worst["g0_min_discrimination_ratio"]
                             >= WINDOWS["G0_convention_discrimination_min_ratio"]),
                "note": ("both readings are step-scanned, so this compares two tuned floors "
                         "and not a tuned number against an untuned one"),
            },
            "G1_first_order": _window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], worst["velocity_scale"],
                "arm A velocity equals arm C analytic velocity componentwise; no finite "
                "difference appears anywhere in this gate"),
            "G2_second_order": _window(
                worst["g2"], WINDOWS["G2_atol"], WINDOWS["G2_rtol"], worst["curvature_scale"],
                "arm A curvature equals arm C analytic curvature componentwise; window declared "
                "independently of G1"),
            "G3_translational_invariance": {
                "statement": ("E, v and C are invariant under a reciprocal lattice vector. The "
                              "star-function interpolant is periodic by construction, so this is "
                              "an exact identity and needs no external reference"),
                "measured_max_exact_arms": worst["g3_exact_arms"],
                "allowed": WINDOWS["G3_atol"] + WINDOWS["G3_rtol"] * worst["curvature_scale"],
                "pass": bool(worst["g3_exact_arms"] <= WINDOWS["G3_atol"]
                             + WINDOWS["G3_rtol"] * worst["curvature_scale"]),
                "measured_max_arm_b": worst["g3_arm_b"],
                "arm_b_reading": ("arm B is held to the same identity but its residual is "
                                  "dominated by the finite-difference floor rather than by any "
                                  "breakage of periodicity; the two readings are kept apart "
                                  "rather than pooled into one verdict"),
            },
            "G4_curvature_symmetry": _window(
                worst["g4"], WINDOWS["G4_atol"], WINDOWS["G4_rtol"], worst["curvature_scale"],
                "the curvature tensor is symmetric; exact identity, arms A and C separately"),
        }
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in snapshot["gates"].values() if isinstance(g, dict) and "pass" in g)
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its scan valley versus arm C, both orders, full scans kept",
                "worst_first_order_abs_err": worst["d1_velocity"],
                "worst_second_order_abs_err": worst["d1_curvature"],
                "note": ("the oracle-tuned step is chosen by minimising the deviation from arm C, "
                         "which hands FD more information than a practitioner has; each scan "
                         "also carries a self-tuned step chosen without the oracle"),
            },
            "D2_instrument_comparison": "per point, see per_point[*].d2_instrument_comparison",
            "D3_effective_mass": d3,
            "candidate_route_cross_check_worst": worst["route_cross_check"],
        }
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true",
                        help="report measurements with no verdicts (window-finding pass)")
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--candidate", default=None,
                        help="which registered candidate to grade; defaults to the "
                             "sole one registered for this capability")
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
