"""Three-arm driver for ADBC-PMG-01. Writes one frozen snapshot.

    python tools/run_adbc_pmg_01.py --measure          # pass 1, no verdicts
    python tools/run_adbc_pmg_01.py --out <path.json>  # pass 2, graded

Same two-pass discipline as the two pilot drivers, for the same reason: charter
section 5 forbids an unmeasured constant from entering a claim, so the first pass
reports deviations with no verdict and the windows below are filled from it and
appended to the spec under their measurement date.

THE MAIN GATE CONTAINS NO FINITE DIFFERENCE

G1 compares the candidate against the host's own hand-coded analytic force, which
ships in the same `EwaldSummation(..., compute_forces=True)` object. There is no
step, no truncation floor and no scan valley anywhere in it. The finite-difference
arm is here to be described (D1) and to re-measure the differentiation convention
(G0(ii)), not to grade.

WHAT THIS PROBLEM ADDS OVER THE TWO PILOTS

A real parameter-count axis: 24 differentiation variables against the pilots' 3
and 1. The speed ratios therefore mean something they did not mean before -- but
the opponent is a free host analytic derivative, so the conclusion is still stated
per arm rather than as a verdict about AD.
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
from adapters.candidates import pmg_ad                           # noqa: E402
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import pmg_fixture as pf                   # noqa: E402

CAPABILITY = "periodic_electrostatic_force"
PROBLEM_ID = "ADBC-PMG-01"
SPEC = "docs/problems/adbc-pmg-01.md"

#: Gate G3's charge-scaling factor. Not 1 and not 2: a factor whose square is not
#: representable as a short binary fraction, so an implementation that got the
#: power wrong cannot pass by accident.
CHARGE_SCALE = 1.7
#: Gate G4 moves this site by this lattice vector. The structure is unchanged.
TRANSLATION_SITE = 2
TRANSLATION_DIRECTION = 1
#: Gate G0(iii) scans these summation windows around the frozen one.
WINDOW_SCAN = (3, 4, 5, 6)
#: D4's splitting-parameter scan. w controls eta; the host default is 1/sqrt(2).
W_SCAN = (0.5, 0.7071067811865475, 1.0, 1.4)

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Every window is declared independently:
#: G2 and G3 grade quantities whose true value is exactly zero or an exact ratio,
#: and inheriting G1's numbers would be an assumption rather than a measurement.
WINDOWS = {
    "G0_value_atol": 1e-11,
    "G0_value_rtol": 1e-13,
    "G0_convention_discrimination_min_ratio": 1e4,
    "G1_atol": 1e-15,
    "G1_rtol": 1e-13,
    "G2_atol": 1e-14,
    "G2_rtol": 1e-14,
    "G3_atol": 1e-14,
    "G3_rtol": 1e-13,
    "G4_atol": 1e-15,
    "G4_rtol": 1e-12,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_pmg_01.py --measure, this machine, this env digest",
    "form": ("every window is atol + rtol*scale, never atol alone. G2 grades a sum whose true "
             "value is exactly zero, so its scale is the CANCELLATION scale -- the sum of the "
             "force magnitudes being cancelled -- reported beside the gate rather than folded "
             "into an rtol pretending to be relative, the same treatment ADBC-QUSPIN-01 gives "
             "its trace identity"),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {
        "G0i": "allowed 1.36e-11 against measured 4.62e-13, about 29x",
        "G0ii": "floor 1e4 against measured 1.52e9; a tripwire for a future configuration "
                "drifting to where the conventions agree, not a fit to this run",
        "G1": "allowed 2.66e-14 against measured 3.61e-15, about 7x",
        "G2": "allowed 3.92e-14 against measured 2.19e-15, about 18x",
        "G3": "allowed 8.38e-14 against measured 4.30e-15, about 19x",
        "G4": "allowed 2.56e-13 against measured 5.70e-15, about 45x -- looser on purpose, the "
              "same reason ADBC-BLT2-01 loosened its translation gate: the identity is exact, "
              "so the window only has to exclude a real breakage",
    },
    "independence_note": ("each gate's window is declared from its own measurement; none "
                          "inherits another's, per spec section 6"),
    "revised_after_measure_pass": (
        "G2 was first written with rtol 1e-15 and G4 with rtol 1e-13; the measure pass left "
        "them at 5.9x and 4.7x margin, tighter than any other exact-identity gate in this "
        "repository, so both were loosened before grading. Recorded because the loosening "
        "happened between the two passes and a reader is entitled to see it"),
}


def _sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _spec_identity(path):
    """Both hashes a snapshot needs to point back at its spec, and why there are two.

    A spec grows a dated append block carrying the windows this very run measured,
    so hashing the whole file makes the snapshot's pointer chase its own tail.
    `frozen_body` is the part ABOVE the first append -- the judgement frozen before
    any implementation existed, which is what the run actually graded against.
    """
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    return {
        "path": os.path.relpath(path, REPO),
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block; the append "
                             "blocks carry windows measured by runs like this one, so only "
                             "the frozen body is a stable join key"),
        "status": "frozen_v0",
    }


def _dev(a, b):
    return float(np.max(np.abs(np.asarray(a, dtype=np.float64)
                               - np.asarray(b, dtype=np.float64))))


def _window(measured, atol, rtol, scale, statement, extra=None):
    allowed = atol + rtol * abs(scale)
    out = {"statement": statement, "measured_abs_deviation": measured,
           "allowed": allowed, "atol": atol, "rtol": rtol, "scale": abs(scale),
           "pass": bool(measured <= allowed)}
    if extra:
        out.update(extra)
    return out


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


def run(measure_only: bool, repetitions: int, candidate=None):
    registration = pmg_ad.register(registry)
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)

    host = pf.ewald_build()
    matrix, cart, charges = host["matrix"], host["cartesian"], host["charges"]
    n_sites = len(pf.EWALD_SPECIES)
    state = adapter.prepare(matrix, n_sites, pf.EWALD_ACC_FACTOR, pf.EWALD_WINDOW)

    # ---- values and the three arms at the frozen configuration -------------
    energy_a = adapter.energy(state, cart, charges)
    energy_c = pf.ewald_host_energy(cart)
    terms = pf.ewald_host_terms(cart)
    forces_a = adapter.forces(state, cart, charges)
    forces_c = pf.ewald_host_forces(cart)

    flat = np.asarray(cart, dtype=np.float64).reshape(-1)

    def host_energy_flat(vector):
        return pf.ewald_host_energy(np.asarray(vector).reshape(n_sites, 3))

    def host_energy_fractional_flat(vector):
        fractional = np.asarray(vector).reshape(n_sites, 3)
        return pf.ewald_host_energy(fractional @ matrix)

    # Arm B: the honest finite-difference baseline, scanned. The reference is the
    # host's analytic force, so the scan's oracle-tuned step is chosen against the
    # same object gate G1 grades against.
    scan_cartesian = fd.scan(
        lambda h: -fd.central_gradient(host_energy_flat, flat, h).reshape(n_sites, 3),
        forces_c)
    # G0(ii): the two rival conventions, each scanned so the comparison is between
    # two tuned floors rather than a tuned number against an untuned one.
    scan_cartesian_wrong_sign = fd.scan(
        lambda h: fd.central_gradient(host_energy_flat, flat, h).reshape(n_sites, 3),
        forces_c)
    fractional_flat = np.asarray(host["fractional"], dtype=np.float64).reshape(-1)
    scan_fractional = fd.scan(
        lambda h: -fd.central_gradient(host_energy_fractional_flat, fractional_flat,
                                       h).reshape(n_sites, 3),
        forces_c)

    step = scan_cartesian["oracle_tuned"]["h"]
    forces_b = -fd.central_gradient(host_energy_flat, flat, step).reshape(n_sites, 3)

    cartesian_floor = scan_cartesian["oracle_tuned"]["abs_err_vs_analytic"]
    rivals = {
        "plus_dE_d_cartesian": scan_cartesian_wrong_sign["oracle_tuned"]["abs_err_vs_analytic"],
        "minus_dE_d_fractional": scan_fractional["oracle_tuned"]["abs_err_vs_analytic"],
    }
    discrimination = min(rivals.values()) / cartesian_floor

    # ---- G0(iii): summation-window convergence ----------------------------
    window_rows = []
    for window in WINDOW_SCAN:
        probe_state = adapter.prepare(matrix, n_sites, pf.EWALD_ACC_FACTOR, window)
        window_rows.append({
            "window": window,
            "n_reciprocal_vectors": probe_state["n_reciprocal_vectors"],
            "n_real_space_images": probe_state["n_real_space_images"],
            "energy": adapter.energy(probe_state, cart, charges),
        })
    frozen_row = next(r for r in window_rows if r["window"] == pf.EWALD_WINDOW)
    largest_row = window_rows[-1]
    window_converged = frozen_row["energy"] == largest_row["energy"]

    # ---- G2: translational invariance -> the forces sum to zero -----------
    sum_a = np.abs(np.sum(forces_a, axis=0))
    sum_c = np.abs(np.sum(forces_c, axis=0))
    sum_b = np.abs(np.sum(forces_b, axis=0))
    cancellation_scale = float(np.sum(np.abs(forces_c)))

    # ---- G3: charge-scaling homogeneity, E(lq) = l^2 E(q) -----------------
    scaled = CHARGE_SCALE * charges
    energy_a_scaled = adapter.energy(state, cart, scaled)
    energy_c_scaled = pf.ewald_host_energy(cart, charges=scaled)
    forces_a_scaled = adapter.forces(state, cart, scaled)
    forces_c_scaled = pf.ewald_host_forces(cart, charges=scaled)
    factor = CHARGE_SCALE ** 2

    # ---- G4: lattice translation of one site ------------------------------
    translated = pf.ewald_lattice_translation(cart, TRANSLATION_SITE, TRANSLATION_DIRECTION)
    energy_a_translated = adapter.energy(state, translated, charges)
    energy_c_translated = pf.ewald_host_energy(translated)
    forces_a_translated = adapter.forces(state, translated, charges)
    forces_c_translated = pf.ewald_host_forces(translated)

    # ---- D2: the real-space cutoff shell, on THIS configuration -----------
    params = adapter.parameters(state)
    rmax = float(params["rmax"])
    shifts = np.asarray(
        [[i, j, k] for i in range(-pf.EWALD_WINDOW, pf.EWALD_WINDOW + 1)
         for j in range(-pf.EWALD_WINDOW, pf.EWALD_WINDOW + 1)
         for k in range(-pf.EWALD_WINDOW, pf.EWALD_WINDOW + 1)], dtype=np.float64) @ matrix
    separations = np.sqrt(np.sum((cart[None, :, None, :] - cart[:, None, None, :]
                                  + shifts[None, None, :, :]) ** 2, axis=-1))
    separations = separations[separations > 1e-8]
    margin = float(np.min(np.abs(separations - rmax)))
    import math
    from scipy.special import erfc as _erfc
    conv_fact = 14.399645468668
    shell_jump = float(0.5 * conv_fact * _erfc(math.sqrt(params["eta"]) * rmax) / rmax)
    crossing_steps = [h for h in fd.DEFAULT_STEPS if h >= margin]
    d2 = {
        "rmax_angstrom": rmax,
        "margin_angstrom": margin,
        "margin_in_fd_steps_at_1e_5": margin / 1e-5,
        "shell_jump_eV": shell_jump,
        "shell_jump_over_fd_floor": shell_jump / cartesian_floor,
        "scanned_steps_that_cross_the_shell": crossing_steps,
        "smallest_crossing_step": min(crossing_steps) if crossing_steps else None,
        "oracle_tuned_step": step,
        "valley_is_below_every_crossing_step": bool(
            not crossing_steps or step < min(crossing_steps)),
        "candidate_ci_declared": {
            "margin_angstrom": pf.EWALD_GRADED_FIXTURE["declared_cutoff_margin_angstrom"],
            "margin_in_fd_steps_at_1e_5":
                pf.EWALD_GRADED_FIXTURE["declared_cutoff_margin_in_fd_steps_at_1e_5"],
            "shell_jump_eV": pf.EWALD_GRADED_FIXTURE["declared_shell_jump_eV"],
            "note": ("the package declares its margin on ITS configuration; this problem "
                     "re-measures on its own and reports the difference rather than "
                     "inheriting the number"),
        },
        "reading": ("the branch is real mathematically and invisible numerically: the jump is "
                    "orders below the finite-difference floor because the host sizes rmax from "
                    "acc_factor=12. The coarse end of the scan does cross the shell, which is "
                    "why the crossing steps are enumerated and the valley shown to sit below "
                    "them rather than the crossing being waved away"),
    }

    # ---- D4: splitting-parameter independence -----------------------------
    d4_rows = []
    for w in W_SCAN:
        d4_rows.append({
            "w": w,
            "eta": pf.ewald_host_eta(cart, w=w),
            "energy_deviation": abs(pf.ewald_host_energy(cart, w=w) - energy_c),
            "force_deviation": _dev(pf.ewald_host_forces(cart, w=w), forces_c),
        })

    worst = {
        "g0_value": abs(energy_a - energy_c),
        "g0_discrimination_ratio": discrimination,
        "g1": _dev(forces_a, forces_c),
        "g2_arm_a": float(np.max(sum_a)),
        "g2_arm_c": float(np.max(sum_c)),
        "g2_arm_b": float(np.max(sum_b)),
        "g3_energy_arm_a": abs(energy_a_scaled - factor * energy_a),
        "g3_energy_arm_c": abs(energy_c_scaled - factor * energy_c),
        "g3_force_arm_a": _dev(forces_a_scaled, factor * forces_a),
        "g3_force_arm_c": _dev(forces_c_scaled, factor * forces_c),
        "g4_energy_arm_a": abs(energy_a_translated - energy_a),
        "g4_energy_arm_c": abs(energy_c_translated - energy_c),
        "g4_force_arm_a": _dev(forces_a_translated, forces_a),
        "g4_force_arm_c": _dev(forces_c_translated, forces_c),
        "d1_fd_floor": cartesian_floor,
        "force_scale": float(np.max(np.abs(forces_c))),
        "energy_scale": abs(energy_c),
        "scaled_force_scale": float(np.max(np.abs(forces_c_scaled))),
        "cancellation_scale": cancellation_scale,
    }
    worst["g3"] = max(worst["g3_force_arm_a"], worst["g3_force_arm_c"])
    worst["g4"] = max(worst["g4_force_arm_a"], worst["g4_force_arm_c"])
    worst["g2"] = max(worst["g2_arm_a"], worst["g2_arm_c"])

    arms = {
        "A_shadow_ad": lambda: adapter.forces(state, cart, charges),
        "B_tuned_fd": lambda: -fd.central_gradient(host_energy_flat, flat,
                                                   step).reshape(n_sites, 3),
        "C_host_analytic": lambda: pf.ewald_host_forces(cart),
    }
    timing = pairing.paired_timing(arms, repetitions=repetitions)
    timing["workload"] = ("the full (%d, 3) force matrix at the frozen configuration, "
                          "identical scientific product on every arm" % n_sites)
    timing["ratios"] = pairing.ratios(timing, "C_host_analytic")
    timing["parameter_count"] = n_sites * 3
    timing["parameter_count_note"] = (
        "24 differentiation variables, against 3 in ADBC-BLT2-01 and 1 in ADBC-QUSPIN-01. "
        "This is the first problem in the batch with a real parameter-count axis, so arm B's "
        "cost scales with it while arms A and C do not")

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["pymatgen", "pymatgen-core", "jax", "jaxlib", "numpy", "scipy"]),
        "candidate": dict(adapter.describe(),
                          selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(CAPABILITY)),
        "adapter_registration": registration,
        "host": dict(host["config"], ewald_parameters=adapter.parameters(state),
                     host_eta=terms["eta"], host_terms=terms),
        "graded_domain_distance": {
            "candidate_ci_fixture": pf.EWALD_GRADED_FIXTURE,
            "this_problem": {
                "n_sites": n_sites,
                "species": pf.EWALD_SPECIES,
                "net_cell_charge": float(np.sum(charges)),
                "matrix": matrix.tolist(),
                "eta": params["eta"], "rmax": params["rmax"], "gmax": params["gmax"],
                "n_reciprocal_vectors": state["n_reciprocal_vectors"],
                "cutoff_margin_angstrom": margin,
            },
            "note": ("spec section 9a: same host API, same convention, same dtype path, same "
                     "differentiated function object -- a different size, the opposite side of "
                     "the net-charge axis, a different structure type and different Ewald "
                     "parameters throughout"),
        },
        "arms": {
            "energy": {"arm_a": energy_a, "arm_c_host": energy_c,
                       "abs_deviation": abs(energy_a - energy_c),
                       "host_terms": terms,
                       "charged_cell_term_is_identically_zero":
                           bool(terms["charged_cell_energy"] == 0.0),
                       "charged_cell_note": (
                           "the package's CI sits on the charged side where this term is live "
                           "(-1.2926 eV); this problem sits on the neutral side where it is "
                           "identically zero. Both are measurements, not assumptions")},
            "arm_a_shadow_ad": {"forces": forces_a.tolist()},
            "arm_b_tuned_fd": {"scan": scan_cartesian, "forces_at_valley": forces_b.tolist(),
                               "step_at_valley": step},
            "arm_c_host_analytic": {"forces": forces_c.tolist()},
        },
        "g0_convention": {
            "cartesian_tuned_floor": cartesian_floor,
            "rival_tuned_floors": rivals,
            "discrimination_ratio": discrimination,
            "scan_plus_dE_d_cartesian": scan_cartesian_wrong_sign,
            "scan_minus_dE_d_fractional": scan_fractional,
            "statement": ("the host analytic force is -dE/d(Cartesian); both rivals are "
                          "step-scanned too, so the ratio compares tuned floors rather than a "
                          "tuned number against an untuned one"),
        },
        "g0_window_convergence": {
            "rows": window_rows,
            "frozen_window": pf.EWALD_WINDOW,
            "energy_bit_identical_to_largest_window": window_converged,
            "statement": ("the frozen summation window must give a bit-identical energy to the "
                          "largest window probed; a window chosen for speed would put a "
                          "truncation error inside arm A that no other arm carries"),
        },
        "g2_translational_invariance": {
            "arm_a_component_sums": sum_a.tolist(),
            "arm_b_component_sums": sum_b.tolist(),
            "arm_c_component_sums": sum_c.tolist(),
            "cancellation_scale": cancellation_scale,
            "reading": ("arm B's residual is dominated by its finite-difference floor, not by "
                        "any breakdown of translational invariance; arms A and C carry the "
                        "exact-identity reading and are graded, arm B is reported"),
        },
        "g3_charge_homogeneity": {
            "scale_factor": CHARGE_SCALE, "expected_ratio": factor,
            "arm_a": {"energy_ratio": energy_a_scaled / energy_a,
                      "energy_deviation": worst["g3_energy_arm_a"],
                      "force_deviation": worst["g3_force_arm_a"]},
            "arm_c": {"energy_ratio": energy_c_scaled / energy_c,
                      "energy_deviation": worst["g3_energy_arm_c"],
                      "force_deviation": worst["g3_force_arm_c"]},
            "statement": ("every Ewald term is bilinear in the charges, so E(lq) = l^2 E(q) and "
                          "F(lq) = l^2 F(q) exactly. This covers a class of error G1 and G2 "
                          "cannot see: a term carrying the wrong power of the charge still "
                          "matches the analytic force at one charge configuration"),
        },
        "g4_lattice_translation": {
            "site": TRANSLATION_SITE,
            "lattice_vector": matrix[TRANSLATION_DIRECTION].tolist(),
            "arm_a": {"energy_deviation": worst["g4_energy_arm_a"],
                      "force_deviation": worst["g4_force_arm_a"]},
            "arm_c": {"energy_deviation": worst["g4_energy_arm_c"],
                      "force_deviation": worst["g4_force_arm_c"]},
            "statement": ("displacing one site by a whole lattice vector gives the SAME periodic "
                          "structure, so E and every force are unchanged exactly. This is the "
                          "real-space counterpart of ADBC-BLT2-01's reciprocal-lattice gate"),
        },
        "d2_cutoff_shell": d2,
        "d3_madelung": pf.ewald_madelung_reference(),
        "d4_splitting_parameter": {
            "rows": d4_rows,
            "statement": ("the Ewald sum is mathematically independent of the splitting "
                          "parameter; the residual drift is the host's truncation, set by "
                          "acc_factor, and belongs to no arm -- which is why it is described "
                          "and not graded"),
        },
        "measured_worst_case": worst,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("not measured here -- this run fixes the system at "
                                           "24 differentiation variables. A scaling exponent "
                                           "would need a supercell series, which is a different "
                                           "problem"),
            "feasibility_cap": "single-machine seconds per arm; observed, see timing",
            "constant_factor_speed": ("descriptive only, not scored. Unlike the two pilots this "
                                      "problem has a real parameter-count axis, but the "
                                      "opponent is a free host analytic derivative"),
        },
        "non_claims": [
            "no claim that any published Ewald calculation or any measured NaCl lattice "
            "constant is reproduced; a0 is a constructed scale",
            "no claim that these speed ratios extrapolate to other hardware or system sizes",
            "no claim that AD beats the host analytic force here; the host derivative is free",
            "no claim that this problem carries matrix.json row ADB-PMG-011's `essential` "
            "verdict: that verdict is about backpropagating to many learned parameters, and "
            "this problem differentiates 24 coordinates against a free analytic oracle",
            "no claim beyond the stay-away side of the real-space cutoff (spec section 9b)",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
            "no claim that arXiv 2606.01598 exists: the arXiv API returned no entry for it",
            "no claim of covering pmg-ad's scientific value: one route through one of 16 entries",
        ],
    }

    if not measure_only:
        provenance = dict(WINDOW_PROVENANCE)
        provenance["measured_maxima_this_pass"] = {
            k: worst[k] for k in ("g0_value", "g0_discrimination_ratio", "g1", "g2_arm_a",
                                  "g2_arm_c", "g3", "g4", "d1_fd_floor", "force_scale",
                                  "energy_scale", "cancellation_scale")}
        snapshot["window_provenance"] = provenance
        snapshot["gates"] = {
            "G0i_value_parity": _window(
                worst["g0_value"], WINDOWS["G0_value_atol"], WINDOWS["G0_value_rtol"],
                worst["energy_scale"],
                "arm A's Ewald energy equals the host's; also the nail that pins the "
                "charged-cell term, which is identically zero on this neutral configuration",
                {"charged_cell_energy": terms["charged_cell_energy"]}),
            "G0ii_convention_recheck": {
                "statement": ("the host analytic force is -dE/d(Cartesian), re-measured on THIS "
                              "configuration; both rival conventions must be decisively worse, "
                              "which proves the configuration discriminates"),
                "discrimination_ratio": discrimination,
                "required_min_ratio": WINDOWS["G0_convention_discrimination_min_ratio"],
                "pass": bool(discrimination
                             >= WINDOWS["G0_convention_discrimination_min_ratio"]),
                "cartesian_tuned_floor": cartesian_floor,
                "rival_tuned_floors": rivals,
            },
            "G0iii_window_convergence": {
                "statement": ("the frozen summation window gives a bit-identical energy to the "
                              "largest window probed"),
                "frozen_window": pf.EWALD_WINDOW,
                "rows": window_rows,
                "pass": bool(window_converged),
            },
            "G1_force_vs_host_analytic": _window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], worst["force_scale"],
                "arm A's force equals the host's hand-coded analytic force componentwise; no "
                "finite difference appears anywhere in this gate"),
            "G2_forces_sum_to_zero": _window(
                worst["g2"], WINDOWS["G2_atol"], WINDOWS["G2_rtol"], worst["cancellation_scale"],
                "the Ewald energy is invariant under a rigid translation, so the forces sum to "
                "zero exactly; arms A and C are graded, arm B is reported",
                {"arm_a": worst["g2_arm_a"], "arm_c": worst["g2_arm_c"],
                 "arm_b_reported_not_graded": worst["g2_arm_b"],
                 "scale_is_a_cancellation_scale": (
                     "the true value is exactly zero, so there is no magnitude to take a "
                     "relative window against; the honest scale is the sum of force magnitudes "
                     "being cancelled, reported here rather than folded into an rtol")}),
            "G3_charge_homogeneity": _window(
                worst["g3"], WINDOWS["G3_atol"], WINDOWS["G3_rtol"],
                worst["scaled_force_scale"],
                "E and F are exactly quadratic in a global charge scaling; arms A and C",
                {"energy_arm_a": worst["g3_energy_arm_a"],
                 "energy_arm_c": worst["g3_energy_arm_c"]}),
            "G4_lattice_translation": _window(
                worst["g4"], WINDOWS["G4_atol"], WINDOWS["G4_rtol"], worst["force_scale"],
                "moving one site by a whole lattice vector leaves E and every force unchanged; "
                "arms A and C",
                {"energy_arm_a": worst["g4_energy_arm_a"],
                 "energy_arm_c": worst["g4_energy_arm_c"]}),
        }
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in snapshot["gates"].values() if isinstance(g, dict) and "pass" in g)
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its scan valley versus arm C, full scan kept",
                "oracle_tuned": scan_cartesian["oracle_tuned"],
                "self_tuned": scan_cartesian["self_tuned"],
                "note": ("the oracle-tuned step is chosen by minimising the deviation from arm "
                         "C, which hands FD more information than a practitioner has; the "
                         "self-tuned step is the rule a practitioner can actually apply"),
            },
            "D2_cutoff_shell": d2,
            "D3_madelung": snapshot["d3_madelung"],
            "D4_splitting_parameter": snapshot["d4_splitting_parameter"],
        }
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
