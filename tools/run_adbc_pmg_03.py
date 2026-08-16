"""Three-arm driver for ADBC-PMG-03. Writes one frozen snapshot.

    python tools/run_adbc_pmg_03.py --measure          # pass 1, no verdicts
    python tools/run_adbc_pmg_03.py --out <path.json>  # pass 2, graded

THE ONE PROBLEM IN THIS BATCH WITH A REAL SOLVER

ADBC-PMG-01, ADBC-PMG-02, ADBC-BLT2-01 and ADBC-QUSPIN-01 all satisfy the fair
contract's "same initial value, stopping condition and iteration cap" clause
VACUOUSLY -- none of them iterates. This one does: three Gauss-Newton refinements
share a start, a tolerance, a cap and a linear solver, and differ only in where the
Jacobian comes from. That makes the clause carry content, and it makes "the three
arms converged to the same cell" a gate rather than an observation.

THE PROBLEM EXPECTS AD TO LOSE, AND SAYS SO IN ADVANCE

Six parameters and a microsecond-scale function is the regime where a tuned finite
difference is entirely affordable and closed-form partials have been compiled into
refinement engines for decades. Charter section 7 asks for such counterexamples to
be reported honestly. The expectation is declared in the spec BEFORE the run so
that a contrary measurement would be reportable as a contrary measurement rather
than quietly reframed.

FORWARD MODE, NOT REVERSE, AND THAT IS ALSO A MEASUREMENT

The output is the reflection count and the input is six. Reverse mode would cost
the wrong one of the two, and using it here would hand the problem an artificial
handicap on top of the real one it is designed to expose.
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

CAPABILITY = "interplanar_spacing_jacobian"
PROBLEM_ID = "ADBC-PMG-03"
SPEC = "docs/problems/adbc-pmg-03.md"

#: Smallest representable relative separation, used as a floor when a
#: discrimination ratio would otherwise divide by an exactly-zero deviation. The
#: substitution is recorded in the snapshot rather than hidden: a ratio reported as
#: infinity says less than a ratio reported against one ulp.
_ULP = float(np.finfo(np.float64).eps)

WINDOWS = {
    "G0_value_atol": 1e-15,
    "G0_value_rtol": 1e-14,
    "G0_convention_discrimination_min_ratio": 1e6,
    "G0_gauge_rank_min_ratio": 1e6,
    "G0_gauge_min_singular_value": 1e-2,
    "G1_atol": 1e-18,
    "G1_rtol": 1e-14,
    "G2_atol": 1e-16,
    "G2_rtol": 1e-14,
    "G3_friedel_atol": 0.0,
    "G3_family_atol": 1e-15,
    "G3_family_rtol": 1e-14,
    "G4_length_atol_angstrom": 1e-13,
    "G4_angle_atol_degrees": 1e-12,
    "G4_arm_agreement_atol": 1e-14,
    "G4_min_abs_det_on_path": 1.0,
    "theory_arm_verification_rtol": 1e-5,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_pmg_03.py --measure, this machine, this env digest",
    "form": ("atol + rtol*scale everywhere the quantity has a scale; the recovery gate declares "
             "its length and angle windows SEPARATELY because angstrom and degree are different "
             "dimensions and one window across both would be meaningless"),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {
        "G0i": "allowed 8.91e-14 against measured 8.88e-16, about 100x",
        "G0ii": "floor 1e6 against measured 1.24e14; a tripwire against a future cell drifting "
                "to where the conventions agree, not a fit to this run",
        "G0iii": "floor 1e6 on the rank drop against measured 1.89e15, and floor 1e-2 on the "
                 "smallest singular value of the six-entry Jacobian against measured 0.880; "
                 "both are tripwires on well-posedness rather than fitted bounds",
        "G1": "allowed 1.00e-14 against measured 2.78e-16, about 36x",
        "G2": "allowed 8.82e-14 against measured 3.55e-15, about 25x",
        "G3i": "window is exactly zero and the measurement is exactly zero on all four "
               "readings; the two index triples give the same quadratic form term by term",
        "G3ii": "allowed 3.98e-14 against measured 8.88e-16, about 45x",
        "G4": "lengths allowed 1e-13 A against measured 1.78e-15, about 56x; angles allowed "
              "1e-12 deg against measured 1.42e-14, about 70x; arm agreement allowed 1e-14 "
              "against measured 4.44e-16, about 22x; the determinant floor of 1.0 A^3 against "
              "a measured path minimum of 281.76 A^3 is a tripwire against approaching the "
              "degenerate cell, not a fitted bound",
    },
    "independence_note": ("the recovery gate's windows are declared from the recovery "
                          "measurement, not inherited from the Jacobian gates"),
    "revised_after_measure_pass": (
        "G1's rtol was tightened from 1e-13 to 1e-14, the recovery length window from 1e-12 to "
        "1e-13 A and the arm-agreement window from 1e-12 to 1e-14, all because the measure "
        "pass left three-digit margins that would not catch a real regression. Recorded "
        "because the tightening happened between the two passes"),
}


def _spec_identity(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    return {
        "path": os.path.relpath(path, REPO),
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block; only the "
                             "frozen body is a stable join key"),
        "status": "frozen_v0",
    }


def _dev(a, b):
    return float(np.max(np.abs(np.asarray(a, dtype=np.float64)
                               - np.asarray(b, dtype=np.float64))))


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


def _wrong_convention_spacings(matrix, reflections, kind):
    """The two conventions a shadow can silently get wrong, computed here so gate
    G0(ii) can measure the discrimination on THIS cell instead of trusting the
    candidate's docstring about them."""
    matrix = np.asarray(matrix, dtype=np.float64)
    inverse = np.linalg.inv(matrix)
    if kind == "physics_reciprocal_with_2pi":
        metric = (2.0 * np.pi) ** 2 * (inverse.T @ inverse)
    elif kind == "inverse_transposed_on_the_other_side":
        metric = inverse @ inverse.T
    else:
        raise ValueError(kind)
    out = []
    for hkl in reflections:
        h = np.asarray(hkl, dtype=np.float64)
        out.append(1.0 / np.sqrt(float(h @ metric @ h)))
    return np.array(out, dtype=np.float64)


def run(measure_only: bool, repetitions: int, candidate=None):
    registration = pmg_ad.register(registry)
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)

    host = pf.dhkl_build()
    matrix, reflections = host["matrix"], host["reflections"]
    state = adapter.prepare(reflections, pf.DHKL_FREE_ENTRIES)

    spacings_a = adapter.spacings(state, matrix)
    spacings_c = pf.dhkl_host_spacings(matrix)
    observed = pf.dhkl_two_theta(spacings_c)

    # ---- G0(ii): the two wrong conventions, on this triclinic cell --------
    correct_rel = _dev(spacings_a, spacings_c) / float(np.max(np.abs(spacings_c)))
    conventions = {}
    for kind in ("physics_reciprocal_with_2pi", "inverse_transposed_on_the_other_side"):
        wrong = _wrong_convention_spacings(matrix, reflections, kind)
        wrong_rel = _dev(wrong, spacings_c) / float(np.max(np.abs(spacings_c)))
        conventions[kind] = {
            "relative_deviation_from_host": wrong_rel,
            "discrimination_ratio": wrong_rel / max(correct_rel, _ULP),
        }
    # The orthogonal control: without it the triclinic choice would look decorative.
    orthogonal = pf.dhkl_orthogonal_control_matrix()
    orthogonal_host = pf.dhkl_host_spacings(orthogonal)
    orthogonal_wrong = _wrong_convention_spacings(
        orthogonal, reflections, "inverse_transposed_on_the_other_side")
    orthogonal_collapse = (_dev(orthogonal_wrong, orthogonal_host)
                           / float(np.max(np.abs(orthogonal_host))))
    discrimination = min(c["discrimination_ratio"] for c in conventions.values())

    # ---- G0(iii): the rotation gauge, measured -----------------------------
    gauge = pf.dhkl_gauge_rank(lambda m: adapter.jacobian_all_entries(state, m))
    singular = gauge["singular_values_9_entries"]
    gauge_ratio = singular[5] / max(singular[6], _ULP * singular[0])
    gauge["rank_drop_ratio_with_ulp_floor"] = gauge_ratio
    gauge["ulp_floor_note"] = (
        "the three gauge directions come back at or below one ulp of the largest singular "
        "value, so the ratio is computed against that floor rather than reported as infinity; "
        "a ratio against one ulp is a statement, infinity is not")

    # ---- arm C: the theory closed form, and arm B: tuned FD ---------------
    theory = pf.dhkl_theory_jacobian(matrix)

    def fd_jacobian(m, h):
        columns = []
        for (p, q) in pf.DHKL_FREE_ENTRIES:
            plus, minus = np.array(m, copy=True), np.array(m, copy=True)
            plus[p, q] += h
            minus[p, q] -= h
            columns.append((pf.dhkl_host_spacings(plus) - pf.dhkl_host_spacings(minus))
                           / (2.0 * h))
        return np.stack(columns, axis=1)

    scan = fd.scan(lambda h: fd_jacobian(matrix, h), theory)
    step = scan["oracle_tuned"]["h"]
    arm_b_jacobian = fd_jacobian(matrix, step)

    theory_scale = float(np.max(np.abs(theory)))
    theory_verification = {
        "closed_form_vs_tuned_fd_abs": scan["oracle_tuned"]["abs_err_vs_analytic"],
        "closed_form_vs_tuned_fd_rel": (scan["oracle_tuned"]["abs_err_vs_analytic"]
                                        / theory_scale),
        "jacobian_scale": theory_scale,
        "step_at_valley": step,
        "minimum_is_interior": scan["oracle_tuned"]["minimum_is_interior"],
        "verified": bool(scan["oracle_tuned"]["abs_err_vs_analytic"] / theory_scale
                         <= WINDOWS["theory_arm_verification_rtol"]),
        "rule": ("the closed form must agree with the tuned finite-difference arm before G1 may "
                 "use it as an oracle; otherwise a transcription slip here would be graded as a "
                 "defect in the candidate"),
    }

    arm_a_jacobian = adapter.jacobian(state, matrix)

    # ---- G2: Euler degree one, per reflection, on the Jacobian ------------
    free_values = np.array([matrix[p, q] for (p, q) in pf.DHKL_FREE_ENTRIES])
    euler = {}
    for arm_name, jacobian in (("arm_a", arm_a_jacobian), ("arm_c_theory", theory),
                               ("arm_b_tuned_fd", arm_b_jacobian)):
        contraction = jacobian @ free_values
        euler[arm_name] = {
            "max_abs_deviation": float(np.max(np.abs(contraction - spacings_c))),
            "max_rel_deviation": float(np.max(np.abs(contraction - spacings_c)
                                              / np.abs(spacings_c))),
        }

    # ---- G3(i): Friedel pairs -------------------------------------------
    negated = [tuple(-x for x in hkl) for hkl in reflections]
    friedel_state = adapter.prepare(negated, pf.DHKL_FREE_ENTRIES)
    friedel = {
        "arm_a_spacing_deviation": _dev(adapter.spacings(friedel_state, matrix), spacings_a),
        "arm_a_jacobian_deviation": _dev(adapter.jacobian(friedel_state, matrix),
                                         arm_a_jacobian),
        "arm_c_spacing_deviation": _dev(pf.dhkl_host_spacings(matrix, negated), spacings_c),
        "arm_c_jacobian_deviation": _dev(pf.dhkl_theory_jacobian(matrix, negated), theory),
        "statement": ("d(hkl) = d(-h-k-l) and the two Jacobian rows are identical, for any "
                      "cell, exactly. Both the spacing and its derivative are graded"),
    }

    # ---- G3(ii): symmetry-equivalent families on a hexagonal metric ------
    hexagonal = pf.dhkl_hexagonal_families()
    family_rows = []
    for invariant, members in hexagonal["families"].items():
        hex_state = adapter.prepare(members, pf.DHKL_FREE_ENTRIES)
        values_a = adapter.spacings(hex_state, hexagonal["matrix"])
        values_c = pf.dhkl_host_spacings(hexagonal["matrix"], members)
        family_rows.append({
            "h2_plus_hk_plus_k2": invariant,
            "members": [list(m) for m in members],
            "arm_a_spread": float(np.max(values_a) - np.min(values_a)),
            "arm_c_host_spread": float(np.max(values_c) - np.min(values_c)),
            "spacing": float(np.mean(values_c)),
        })
    families = {
        "matrix": hexagonal["matrix"].tolist(),
        "criterion": hexagonal["criterion"],
        "rows": family_rows,
        "statement": ("family membership is decided by measuring the hexagonal metric, not by "
                      "transcribing a symmetry table; only the fact that d depends on "
                      "(h^2 + hk + k^2)/a^2 + l^2/c^2 is used, and that is checkable from the "
                      "metric alone"),
    }

    # ---- G4: the refinement, three arms, one solver ----------------------
    refinements = {}
    for arm_name, jacobian_fn in (
            ("A_shadow_ad", lambda m: adapter.jacobian(state, m)),
            ("B_tuned_fd", lambda m: fd_jacobian(m, step)),
            ("C_theory_closed_form", lambda m: pf.dhkl_theory_jacobian(m))):
        result = pf.dhkl_refine(jacobian_fn, observed)
        refinements[arm_name] = {
            "cell_parameters": list(result["cell_parameters"]),
            "iterations": result["iterations"],
            "converged": result["converged"],
            "history": result["history"],
            "final_residual_rms_degrees": result["final_residual_rms_degrees"],
            "min_abs_det_on_path": result["min_abs_det_on_path"],
            "matrix": result["matrix"].tolist(),
            "solver": result["solver"],
        }
    generating = list(pf.DHKL_PARAMETERS)
    recovery = {}
    for arm_name, result in refinements.items():
        recovered = result["cell_parameters"]
        recovery[arm_name] = {
            "max_length_deviation_angstrom": max(
                abs(recovered[i] - generating[i]) for i in range(3)),
            "max_angle_deviation_degrees": max(
                abs(recovered[i] - generating[i]) for i in range(3, 6)),
        }
    matrices = {k: np.asarray(v["matrix"]) for k, v in refinements.items()}
    arm_agreement = max(_dev(matrices[a], matrices[b])
                        for a in matrices for b in matrices if a < b)
    min_det = min(r["min_abs_det_on_path"] for r in refinements.values())

    # ---- D4: the noise run, which is what says whether any of this matters
    rng = np.random.default_rng(pf.DHKL_NOISE_SEED)
    noisy = observed + rng.normal(0.0, pf.DHKL_NOISE_SIGMA_DEGREES, size=observed.shape)
    noisy_refinements = {}
    for arm_name, jacobian_fn in (
            ("A_shadow_ad", lambda m: adapter.jacobian(state, m)),
            ("C_theory_closed_form", lambda m: pf.dhkl_theory_jacobian(m))):
        result = pf.dhkl_refine(jacobian_fn, noisy)
        noisy_refinements[arm_name] = {
            "cell_parameters": list(result["cell_parameters"]),
            "iterations": result["iterations"], "converged": result["converged"],
            "final_residual_rms_degrees": result["final_residual_rms_degrees"],
            "matrix": result["matrix"].tolist(),
        }
    noisy_shift = {
        "max_length_shift_angstrom": max(
            abs(noisy_refinements["A_shadow_ad"]["cell_parameters"][i] - generating[i])
            for i in range(3)),
        "max_angle_shift_degrees": max(
            abs(noisy_refinements["A_shadow_ad"]["cell_parameters"][i] - generating[i])
            for i in range(3, 6)),
        "arm_a_vs_arm_c_under_noise": _dev(
            np.asarray(noisy_refinements["A_shadow_ad"]["matrix"]),
            np.asarray(noisy_refinements["C_theory_closed_form"]["matrix"])),
    }
    noisy_shift["noise_over_arm_difference"] = (
        noisy_shift["max_length_shift_angstrom"] / arm_agreement
        if arm_agreement > 0 else float("inf"))

    worst = {
        "g0_value": _dev(spacings_a, spacings_c),
        "g0_value_relative": correct_rel,
        "g0_discrimination_ratio": discrimination,
        "g0_gauge_ratio": gauge_ratio,
        "g0_gauge_min_singular_value_6": gauge["smallest_singular_value_6"],
        "g1": _dev(arm_a_jacobian, theory),
        "g1_relative": _dev(arm_a_jacobian, theory) / theory_scale,
        "g2_arm_a": euler["arm_a"]["max_abs_deviation"],
        "g2_arm_c": euler["arm_c_theory"]["max_abs_deviation"],
        "g2_arm_b": euler["arm_b_tuned_fd"]["max_abs_deviation"],
        "g3_friedel": max(friedel[k] for k in friedel if k.endswith("_deviation")),
        "g3_family_spread": max(r["arm_a_spread"] for r in family_rows),
        "g4_length": max(r["max_length_deviation_angstrom"] for r in recovery.values()),
        "g4_angle": max(r["max_angle_deviation_degrees"] for r in recovery.values()),
        "g4_arm_agreement": arm_agreement,
        "g4_min_abs_det": min_det,
        "d1_fd_floor": scan["oracle_tuned"]["abs_err_vs_analytic"],
        "spacing_scale": float(np.max(np.abs(spacings_c))),
        "jacobian_scale": theory_scale,
        "theory_arm_relative_vs_fd": theory_verification["closed_form_vs_tuned_fd_rel"],
    }

    jacobian_arms = {
        "A_shadow_ad": lambda: adapter.jacobian(state, matrix),
        "B_tuned_fd": lambda: fd_jacobian(matrix, step),
        "C_theory_closed_form": lambda: pf.dhkl_theory_jacobian(matrix),
    }
    jacobian_timing = pairing.paired_timing(jacobian_arms, repetitions=repetitions)
    jacobian_timing["workload"] = ("one (%d, 6) Jacobian at the frozen cell, identical "
                                   "scientific product on every arm" % len(reflections))
    jacobian_timing["ratios"] = pairing.ratios(jacobian_timing, "C_theory_closed_form")

    refinement_arms = {
        "A_shadow_ad": lambda: pf.dhkl_refine(lambda m: adapter.jacobian(state, m), observed),
        "B_tuned_fd": lambda: pf.dhkl_refine(lambda m: fd_jacobian(m, step), observed),
        "C_theory_closed_form": lambda: pf.dhkl_refine(pf.dhkl_theory_jacobian, observed),
    }
    refinement_timing = pairing.paired_timing(refinement_arms, repetitions=repetitions)
    refinement_timing["workload"] = ("the whole Gauss-Newton refinement from the frozen start "
                                     "to the frozen stopping rule; the host spacing evaluation "
                                     "is inside every arm's loop and is identical across them")
    refinement_timing["ratios"] = pairing.ratios(refinement_timing, "C_theory_closed_form")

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
        "host": host["config"],
        "graded_domain_distance": {
            "candidate_ci_fixture": pf.DHKL_GRADED_FIXTURE,
            "this_problem": {
                "cell_parameters": generating,
                "differentiation_variable": "the 6 free entries of the from_parameters matrix",
                "n_reflections": len(reflections),
                "fd_step": "scanned, not declared",
                "iterative": True,
                "second_configuration": "a hexagonal cell for the family gate",
            },
            "note": ("spec section 9a: same host API, same convention, same differentiated "
                     "function -- a different parameterisation that is measurably well posed "
                     "where the CI's nine-entry one is rank deficient, two orders more "
                     "reflections, and an entire iterative layer the CI does not cover"),
        },
        "values": {
            "arm_a_spacings": spacings_a.tolist(),
            "arm_c_host_spacings": spacings_c.tolist(),
            "abs_deviation": worst["g0_value"],
            "relative_deviation": correct_rel,
            "observed_two_theta_degrees": observed.tolist(),
        },
        "g0_convention": {
            "correct_relative_deviation": correct_rel,
            "wrong_conventions": conventions,
            "discrimination_ratio": discrimination,
            "ulp_floor_used": _ULP,
            "ulp_floor_note": ("the correct convention's deviation from the host is at or below "
                               "one ulp, so the ratio is taken against that floor rather than "
                               "reported as infinity"),
            "orthogonal_control": {
                "matrix": orthogonal.tolist(),
                "transpose_side_relative_deviation": orthogonal_collapse,
                "statement": ("on an orthogonal cell inv(M) inv(M)^T and inv(M)^T inv(M) "
                              "coincide, so this discrimination collapses. That is why the "
                              "problem's cell is triclinic with no 90 degree angle, and the "
                              "collapse is measured rather than argued"),
            },
        },
        "g0_gauge_rank": gauge,
        "theory_arm_verification": theory_verification,
        "arms": {
            "arm_a_shadow_ad_jacobian": arm_a_jacobian.tolist(),
            "arm_b_tuned_fd": {"jacobian_at_valley": arm_b_jacobian.tolist(),
                               "step_at_valley": step, "scan": scan},
            "arm_c_theory_jacobian": theory.tolist(),
        },
        "g2_euler_dilation": dict(
            euler,
            statement=("d has the dimension of a length, so d(lambda M) = lambda d(M) exactly "
                       "and sum_pq M_pq dd/dM_pq = d holds for EVERY reflection. This grades "
                       "the Jacobian itself with no oracle involved. The three identically "
                       "zero matrix entries contribute exactly zero, so summing over six free "
                       "entries and over all nine give the same thing")),
        "g3_friedel": friedel,
        "g3_families": families,
        "g4_refinement": {
            "generating_cell_parameters": generating,
            "start_cell_parameters": list(pf.dhkl_cell_parameters(pf.dhkl_perturbed_start())),
            "per_arm": refinements,
            "recovery": recovery,
            "arm_agreement_max_matrix_deviation": arm_agreement,
            "min_abs_det_on_any_path": min_det,
            "shared": {
                "start": "identical for all three arms",
                "stopping_rule": "max|delta| < %g" % pf.DHKL_STOP_TOLERANCE,
                "iteration_cap": pf.DHKL_MAX_ITERATIONS,
                "solver": "numpy.linalg.lstsq on the Gauss-Newton normal equations",
                "only_difference": "where the Jacobian comes from",
            },
        },
        "d4_noise": {
            "sigma_degrees": pf.DHKL_NOISE_SIGMA_DEGREES,
            "sigma_is_a_constructed_parameter": (
                "a declared construction, NOT any instrument's measured resolution "
                "(spec section 10)"),
            "seed": pf.DHKL_NOISE_SEED,
            "per_arm": noisy_refinements,
            "shift": noisy_shift,
            "reading": ("the cell moves by the shift reported here when the peak positions "
                        "carry noise, while the three arms disagree with each other by "
                        "arm_agreement_max_matrix_deviation. The ratio between those two says "
                        "whether the choice of arm can affect a real refinement at all"),
        },
        "timing_jacobian": jacobian_timing,
        "timing_refinement": refinement_timing,
        "measured_worst_case": worst,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("not_applicable -- six differentiation variables, "
                                           "fixed. The absence of a parameter-count axis is the "
                                           "point of the problem, not a gap in it"),
            "feasibility_cap": "single-machine milliseconds per arm; observed, see timing",
            "constant_factor_speed": ("descriptive only. The problem was chosen expecting AD to "
                                      "lose here and the expectation was declared in the spec "
                                      "before the run"),
        },
        "non_claims": [
            "no claim that any published cell or any measured diffraction pattern is "
            "reproduced; the cell and the pattern are constructed",
            "no claim that these speed ratios extrapolate to other parameter counts, reflection "
            "counts or hardware",
            "no claim of covering Rietveld refinement: intensities, peak shapes, zero-point "
            "offset and preferred orientation are all out of scope",
            "no claim that the D4 noise amplitude is any instrument's resolution",
            "no claim about GSAS-II, TOPAS or FullProf internals: arm C is derived "
            "independently here and is only of the same METHOD class",
            "no claim that the LKM node IDs are verified; the two anchors this problem added "
            "have NO LKM node id, which is a recorded gap",
            "no claim that a WTN edge exists",
            "no claim of covering pmg-ad's scientific value: one of 16 entries",
        ],
    }

    if not measure_only:
        provenance = dict(WINDOW_PROVENANCE)
        provenance["measured_maxima_this_pass"] = worst
        snapshot["window_provenance"] = provenance

        spacing_scale = worst["spacing_scale"]
        jacobian_scale = worst["jacobian_scale"]
        gates = {
            "G0i_value_parity": {
                "statement": "arm A's spacings equal the host's on every reflection",
                "measured_abs_deviation": worst["g0_value"],
                "allowed": WINDOWS["G0_value_atol"] + WINDOWS["G0_value_rtol"] * spacing_scale,
                "scale": spacing_scale,
                "pass": bool(worst["g0_value"] <= WINDOWS["G0_value_atol"]
                             + WINDOWS["G0_value_rtol"] * spacing_scale),
            },
            "G0ii_convention_recheck": {
                "statement": ("both rival conventions must be decisively worse on THIS "
                              "triclinic cell, and the transpose-side discrimination must be "
                              "shown to collapse on an orthogonal one"),
                "discrimination_ratio": discrimination,
                "required_min_ratio": WINDOWS["G0_convention_discrimination_min_ratio"],
                "orthogonal_collapse_relative_deviation": orthogonal_collapse,
                "pass": bool(discrimination
                             >= WINDOWS["G0_convention_discrimination_min_ratio"]),
            },
            "G0iii_gauge_rank": {
                "statement": ("the nine-entry Jacobian has exactly three null directions -- the "
                              "rigid-rotation gauge -- and the six free entries remove exactly "
                              "that gauge, so the refinement in them is well posed"),
                "singular_values_9": singular,
                "rank_drop_ratio": gauge_ratio,
                "required_min_ratio": WINDOWS["G0_gauge_rank_min_ratio"],
                "smallest_singular_value_6": gauge["smallest_singular_value_6"],
                "required_min_singular_value": WINDOWS["G0_gauge_min_singular_value"],
                "pass": bool(gauge_ratio >= WINDOWS["G0_gauge_rank_min_ratio"]
                             and gauge["smallest_singular_value_6"]
                             >= WINDOWS["G0_gauge_min_singular_value"]),
            },
            "G1_jacobian_vs_theory": {
                "statement": ("arm A's Jacobian equals the closed form on every reflection and "
                              "every parameter; no finite difference appears in this gate"),
                "measured_abs_deviation": worst["g1"],
                "allowed": WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * jacobian_scale,
                "scale": jacobian_scale,
                "theory_arm_verified": theory_verification["verified"],
                "pass": bool(theory_verification["verified"]
                             and worst["g1"] <= WINDOWS["G1_atol"]
                             + WINDOWS["G1_rtol"] * jacobian_scale),
            },
            "G2_euler_dilation": {
                "statement": ("sum_pq M_pq dd/dM_pq = d exactly, per reflection. Arms A and C "
                              "are graded, arm B is reported"),
                "arm_a": worst["g2_arm_a"], "arm_c": worst["g2_arm_c"],
                "arm_b_reported_not_graded": worst["g2_arm_b"],
                "allowed": WINDOWS["G2_atol"] + WINDOWS["G2_rtol"] * spacing_scale,
                "scale": spacing_scale,
                "pass": bool(max(worst["g2_arm_a"], worst["g2_arm_c"])
                             <= WINDOWS["G2_atol"] + WINDOWS["G2_rtol"] * spacing_scale),
            },
            "G3i_friedel": {
                "statement": ("d(hkl) = d(-h-k-l) and the Jacobian rows are identical, exactly, "
                              "for arms A and C"),
                "measured_max_deviation": worst["g3_friedel"],
                "allowed": WINDOWS["G3_friedel_atol"],
                "pass": bool(worst["g3_friedel"] <= WINDOWS["G3_friedel_atol"]),
                "note": ("the window is exactly zero because the two index triples produce the "
                         "same quadratic form term by term; anything else would be a real "
                         "difference and not a rounding one"),
            },
            "G3ii_symmetry_families": {
                "statement": ("on a hexagonal metric the spacings within each measured family "
                              "are identical; membership is decided from the metric, not from a "
                              "transcribed symmetry table"),
                "rows": family_rows,
                "measured_max_spread": worst["g3_family_spread"],
                "allowed": WINDOWS["G3_family_atol"] + WINDOWS["G3_family_rtol"] * max(
                    r["spacing"] for r in family_rows),
                "pass": bool(worst["g3_family_spread"] <= WINDOWS["G3_family_atol"]
                             + WINDOWS["G3_family_rtol"] * max(r["spacing"]
                                                               for r in family_rows)),
            },
            "G4_recovery": {
                "statement": ("all three arms recover the generating cell from the frozen "
                              "perturbed start, agree with each other, and never approach the "
                              "degenerate cell where d_hkl is singular"),
                "max_length_deviation_angstrom": worst["g4_length"],
                "allowed_length_angstrom": WINDOWS["G4_length_atol_angstrom"],
                "max_angle_deviation_degrees": worst["g4_angle"],
                "allowed_angle_degrees": WINDOWS["G4_angle_atol_degrees"],
                "arm_agreement": arm_agreement,
                "allowed_arm_agreement": WINDOWS["G4_arm_agreement_atol"],
                "min_abs_det_on_any_path": min_det,
                "required_min_abs_det": WINDOWS["G4_min_abs_det_on_path"],
                "all_arms_converged": all(r["converged"] for r in refinements.values()),
                "iterations_per_arm": {k: v["iterations"] for k, v in refinements.items()},
                "pass": bool(worst["g4_length"] <= WINDOWS["G4_length_atol_angstrom"]
                             and worst["g4_angle"] <= WINDOWS["G4_angle_atol_degrees"]
                             and arm_agreement <= WINDOWS["G4_arm_agreement_atol"]
                             and min_det >= WINDOWS["G4_min_abs_det_on_path"]
                             and all(r["converged"] for r in refinements.values())),
                "window_note": ("lengths and angles carry separate windows because angstrom and "
                                "degree are different dimensions; one window across both would "
                                "be meaningless"),
            },
        }
        gates["all_gates_pass"] = all(g["pass"] for g in gates.values()
                                      if isinstance(g, dict) and "pass" in g)
        snapshot["gates"] = gates
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "oracle_tuned": scan["oracle_tuned"],
                "self_tuned": scan["self_tuned"],
            },
            "D2_regime": {
                "jacobian_ratios": jacobian_timing["ratios"]["median_ratio_to_baseline"],
                "refinement_ratios": refinement_timing["ratios"]["median_ratio_to_baseline"],
                "iterations_per_arm": {k: v["iterations"] for k, v in refinements.items()},
                "iteration_traces_identical": all(
                    len(refinements["A_shadow_ad"]["history"]) == len(v["history"])
                    for v in refinements.values()),
                "reading": ("the honest regime statement the spec asks for: with six parameters "
                            "and a microsecond-scale function, report what the ratio actually "
                            "is, and note that if the three arms take the same iterations then "
                            "AD's contribution here is not speed but not having to tune a step "
                            "-- for which the evidence is D1's scan"),
            },
            "D3_residuals": {
                "per_arm_history": {k: v["history"] for k, v in refinements.items()},
                "recovery": recovery,
            },
            "D4_noise": snapshot["d4_noise"],
        }
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true")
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
