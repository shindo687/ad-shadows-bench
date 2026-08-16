"""Three-arm driver for ADBC-PMG-02. Writes one frozen snapshot.

    python tools/run_adbc_pmg_02.py --measure          # pass 1, no verdicts
    python tools/run_adbc_pmg_02.py --out <path.json>  # pass 2, graded

THE HOST SHIPS NO DERIVATIVE, AND THE THIRD ARM IS A THEORY ARM

Unlike ADBC-PMG-01 and ADBC-BLT2-01, pymatgen exposes no derivative of any derived
elastic modulus. Arm C is therefore a closed form derived and transcribed in
`src/ad_shadows_bench/pmg_fixture.py`, and it is not allowed to act as an oracle
until it has been checked against the tuned finite-difference arm -- otherwise a
transcription slip in arm C would be graded as a defect in the candidate. That
check runs first, per quantity, and any quantity failing it has its gate demoted
to a descriptive record rather than being quietly graded anyway.

TWO GATES NEED NO ORACLE AT ALL

G1 grades the two exactly-linear moduli against constant matrices that are known
in closed form with zero derivation risk. G3 grades the GRADIENT itself against
Euler's homogeneity identity, which the functions satisfy by construction. Between
them they bracket the theory arm: if arm C were wrong, G1 and G3 would still be
right, and the disagreement would be visible.

WHAT THE PROBLEM IS ACTUALLY ABOUT

D2. The AD chain is exact to machine precision everywhere below C, and C itself
comes out of a finite strain scan. D2 measures both ends of that and reports the
gap; the gates exist so that the measurement of the gap is trustworthy.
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

CAPABILITY = "elastic_moduli_jacobian"
PROBLEM_ID = "ADBC-PMG-02"
SPEC = "docs/problems/adbc-pmg-02.md"

#: The two quantities whose Jacobian is a constant matrix known exactly. G1.
EXACTLY_LINEAR = ("k_voigt", "g_voigt")
#: The rest, graded against the theory arm. G2.
THEORY_GRADED = ("k_reuss", "g_reuss", "k_vrh", "g_vrh", "y_mod", "universal_anisotropy")

#: Frozen 2026-08-16 from the --measure pass. Windows are declared PER QUANTITY:
#: y_mod is in pascals and universal_anisotropy is dimensionless, and a shared
#: absolute window across a thirteen-order span is the category error the draft's
#: third risk item names explicitly.
WINDOWS = {
    "G0_value_rtol": 1e-14,
    "G0_value_atol_relative_floor": 1e-14,
    "G1_atol": 1e-17,
    "G1_rtol": 1e-14,
    "G2_rtol": 1e-13,
    "G2_atol_relative_floor": 1e-15,
    "G3_degree1_rtol": 1e-13,
    "G3_degree0_atol": 1e-13,
    "G4_isotropic_anisotropy_atol": 1e-13,
    "G4_isotropic_gradient_rtol": 1e-13,
    #: A transcription check, not a precision bar: it asks whether the closed form
    #: is the SAME function as the host's, and the finite-difference floor is the
    #: sharpest instrument available for that question. Measured five orders inside
    #: it on every quantity.
    "theory_arm_verification_rtol": 1e-5,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_pmg_02.py --measure, this machine, this env digest",
    "form": ("every window is relative to the quantity's OWN measured scale. The graded "
             "quantities span from a dimensionless index of order 1 to a Young's modulus of "
             "order 1e11 Pa with a Jacobian of order 1e9, so a single absolute number could "
             "only ever be right for one of them"),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {
        "G0i": "allowed 1e-14 relative against measured 1.51e-16, about 66x",
        "G0ii": "exact equality; the asymmetric entry survives the round trip bit-for-bit and "
                "the derived modulus matches a raw inverse of the asymmetric matrix exactly",
        "G1": "measured deviation is EXACTLY 0.0 on both quantities -- the AD Jacobian of an "
              "exactly linear function reproduces the constant matrix bit-for-bit, so the "
              "window here is a tripwire rather than a fitted bound",
        "G2": "allowed 1e-13 relative against measured 8.74e-16 worst, about 114x",
        "G3": "degree one: allowed 1e-13 relative against measured 5.96e-16, about 168x. "
              "degree zero: allowed 1e-13 absolute against measured 4.00e-15, about 25x",
        "G4": "isotropic value allowed 1e-13 against measured 8.88e-16, about 113x; isotropic "
              "gradient allowed 1e-13 relative against measured 1.05e-15, about 95x",
    },
    "independence_note": ("G2's window is declared per quantity from that quantity's own "
                          "measurement; nothing inherits G1's numbers, per spec section 6"),
    "revised_after_measure_pass": (
        "G0(i) was first written at rtol 1e-12, G2 at 1e-11 and G4's isotropic gradient at "
        "1e-12; the measure pass left all three with four-digit margins, which is a window "
        "that would not catch a real regression, so all three were tightened before grading. "
        "Recorded because the tightening happened between the two passes"),
}


def _spec_identity(path):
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
    state = adapter.prepare()

    host = pf.elastic_build()
    c_aniso, c_iso = host["c_aniso"], host["c_iso"]
    theory = pf.elastic_theory_jacobians(c_aniso)
    theory_iso = pf.elastic_theory_jacobians(c_iso)
    flat = c_aniso.reshape(-1)

    # ---- G0(i): value parity, per quantity --------------------------------
    values = {}
    for quantity in pf.ELASTIC_SCALARS:
        arm_a = adapter.value(state, quantity, c_aniso)
        arm_c = pf.elastic_host_scalar(quantity, c_aniso)
        values[quantity] = {
            "arm_a": arm_a, "arm_c_host": arm_c,
            "abs_deviation": abs(arm_a - arm_c),
            "rel_deviation": abs(arm_a - arm_c) / abs(arm_c) if arm_c != 0.0 else None,
        }
    compliance_a = adapter.compliance(state, c_aniso)
    compliance_c = pf.elastic_host_compliance(c_aniso)
    values["compliance_tensor"] = {
        "abs_deviation": _dev(compliance_a, compliance_c),
        "rel_deviation": _dev(compliance_a, compliance_c) / float(np.max(np.abs(compliance_c))),
        "scale": float(np.max(np.abs(compliance_c))),
        "note": ("value only. Its derivative is a four-index object; grading that is a "
                 "different problem and this benchmark does not pretend otherwise"),
    }

    # ---- arm B: the honest finite-difference baseline, scanned per quantity
    scans, arm_b = {}, {}
    for quantity in pf.ELASTIC_SCALARS:
        def estimator(h, q=quantity):
            return fd.central_gradient(
                lambda v: pf.elastic_host_scalar(q, np.asarray(v).reshape(6, 6)),
                flat, h).reshape(6, 6)
        scans[quantity] = fd.scan(estimator, theory[quantity])
        arm_b[quantity] = estimator(scans[quantity]["oracle_tuned"]["h"])

    # ---- the theory arm has to earn the right to be an oracle -------------
    theory_verification = {}
    for quantity in pf.ELASTIC_SCALARS:
        floor = scans[quantity]["oracle_tuned"]["abs_err_vs_analytic"]
        scale = float(np.max(np.abs(theory[quantity])))
        relative = floor / scale if scale > 0 else float("nan")
        theory_verification[quantity] = {
            "closed_form_vs_tuned_fd_abs": floor,
            "closed_form_vs_tuned_fd_rel": relative,
            "jacobian_scale": scale,
            "step_at_valley": scans[quantity]["oracle_tuned"]["h"],
            "minimum_is_interior": scans[quantity]["oracle_tuned"]["minimum_is_interior"],
            "verified": bool(relative <= WINDOWS["theory_arm_verification_rtol"]),
        }
    theory_all_verified = all(v["verified"] for v in theory_verification.values())

    # ---- arm A --------------------------------------------------------------
    arm_a = {q: adapter.jacobian(state, q, c_aniso) for q in pf.ELASTIC_SCALARS}
    arm_a_iso = {q: adapter.jacobian(state, q, c_iso) for q in pf.ELASTIC_SCALARS}

    # ---- G1: the two exactly-linear Jacobians against constant matrices ----
    g1 = {}
    for quantity in EXACTLY_LINEAR:
        scale = float(np.max(np.abs(theory[quantity])))
        g1[quantity] = {"deviation": _dev(arm_a[quantity], theory[quantity]), "scale": scale}

    # ---- G2: everything else against the theory arm -----------------------
    g2 = {}
    for quantity in THEORY_GRADED:
        scale = float(np.max(np.abs(theory[quantity])))
        g2[quantity] = {
            "deviation": _dev(arm_a[quantity], theory[quantity]),
            "scale": scale,
            "relative": _dev(arm_a[quantity], theory[quantity]) / scale if scale > 0 else None,
            "theory_arm_verified": theory_verification[quantity]["verified"],
        }

    # ---- G3: Euler homogeneity, on the GRADIENT ---------------------------
    g3 = {}
    for quantity, degree in pf.ELASTIC_HOMOGENEITY_DEGREE.items():
        value = pf.elastic_host_scalar(quantity, c_aniso)
        row = {"degree": degree, "value": value}
        for arm_name, jacobians in (("arm_a", arm_a), ("arm_c_theory", theory),
                                    ("arm_b_tuned_fd", arm_b)):
            contraction = float(np.sum(c_aniso * jacobians[quantity]))
            row[arm_name] = {
                "contraction": contraction,
                "expected": value if degree == 1 else 0.0,
                "abs_deviation": abs(contraction - (value if degree == 1 else 0.0)),
                "cancellation_scale": float(np.sum(np.abs(c_aniso * jacobians[quantity]))),
            }
        g3[quantity] = row

    # ---- G4: bracketing, the isotropic point, and its gradient ------------
    bracket = {
        "k_reuss": pf.elastic_host_scalar("k_reuss", c_aniso),
        "k_vrh": pf.elastic_host_scalar("k_vrh", c_aniso),
        "k_voigt": pf.elastic_host_scalar("k_voigt", c_aniso),
        "g_reuss": pf.elastic_host_scalar("g_reuss", c_aniso),
        "g_vrh": pf.elastic_host_scalar("g_vrh", c_aniso),
        "g_voigt": pf.elastic_host_scalar("g_voigt", c_aniso),
        "universal_anisotropy": pf.elastic_host_scalar("universal_anisotropy", c_aniso),
    }
    bracket["bulk_bracket_holds"] = bool(
        bracket["k_reuss"] <= bracket["k_vrh"] <= bracket["k_voigt"])
    bracket["shear_bracket_holds"] = bool(
        bracket["g_reuss"] <= bracket["g_vrh"] <= bracket["g_voigt"])
    bracket["anisotropy_non_negative"] = bool(bracket["universal_anisotropy"] >= 0.0)

    anisotropy_iso_a = adapter.value(state, "universal_anisotropy", c_iso)
    anisotropy_iso_c = pf.elastic_host_scalar("universal_anisotropy", c_iso)
    grad_iso_a = arm_a_iso["universal_anisotropy"]
    grad_iso_c = theory_iso["universal_anisotropy"]
    isotropic = {
        "arm_a_value": anisotropy_iso_a,
        "arm_c_host_value": anisotropy_iso_c,
        "k_voigt": pf.elastic_host_scalar("k_voigt", c_iso),
        "k_reuss": pf.elastic_host_scalar("k_reuss", c_iso),
        "g_voigt": pf.elastic_host_scalar("g_voigt", c_iso),
        "g_reuss": pf.elastic_host_scalar("g_reuss", c_iso),
        "cancellation_scale": 6.0,
        "gradient_absmax_arm_a": float(np.max(np.abs(grad_iso_a))),
        "gradient_absmax_arm_c": float(np.max(np.abs(grad_iso_c))),
        "gradient_is_finite": bool(np.all(np.isfinite(grad_iso_a))),
        "gradient_deviation_a_vs_c": _dev(grad_iso_a, grad_iso_c),
        "draft_risk_correction": (
            "the draft's second risk item calls the isotropic limit a 0/0 structure. It is "
            "not: A^U is a difference of finite ratios whose denominators (g_reuss, k_reuss) "
            "are bounded away from zero for a positive-definite tensor. At isotropy "
            "g_voigt = g_reuss and k_voigt = k_reuss, so the value is exactly zero by "
            "CANCELLATION, not by an indeterminate form, and the gradient is finite. The spec "
            "therefore grades this point rather than excluding it, as section 6 G4 declares"),
    }

    # ---- D2: where the chain ends ------------------------------------------
    upstream_api = pf.elastic_upstream_api_facts()
    upstream_scan = pf.elastic_upstream_strain_scan()
    transfer = pf.elastic_sensitivity_transfer(
        lambda q, c: adapter.jacobian(state, q, c))

    at_one_percent = upstream_scan.get("at_one_percent_strain")
    downstream_agreement = max(g2[q]["relative"] for q in THEORY_GRADED
                               if g2[q]["relative"] is not None)

    # Push the upstream error through the measured transfer table to get the
    # precision the DOWNSTREAM Jacobian actually carries. The transfer is measured
    # at fixed perturbation sizes and is linear in them to within the spread of the
    # table itself, so the value at the upstream error is obtained by scaling from
    # the nearest measured row -- labelled as such rather than presented as a
    # direct measurement.
    propagated = None
    if at_one_percent:
        upstream_relative = at_one_percent["max_rel_error"]
        nearest = min(transfer["rows"],
                      key=lambda r: abs(np.log10(r["relative_perturbation"]
                                                 / upstream_relative)))
        factor = upstream_relative / nearest["relative_perturbation"]
        propagated = {
            "upstream_relative_error_on_C": upstream_relative,
            "nearest_measured_perturbation": nearest["relative_perturbation"],
            "linear_scaling_factor_applied": factor,
            "per_quantity_jacobian_relative_error": {
                q: v["jacobian_relative_change"] * factor
                for q, v in nearest["per_quantity"].items()},
            "method": ("linear scaling of the measured transfer row nearest in magnitude; the "
                       "transfer table is linear in the perturbation to within its own spread, "
                       "and this is labelled an extrapolation rather than a measurement"),
        }
        propagated["worst_jacobian_relative_error"] = max(
            propagated["per_quantity_jacobian_relative_error"].values())

    chain_end = {
        "upstream_relative_error_on_C_at_1pct_strain": (
            at_one_percent["max_rel_error"] if at_one_percent else None),
        "upstream_best_relative_error_on_C": (
            upstream_scan["best"]["max_rel_error"] if upstream_scan["best"] else None),
        "downstream_ad_vs_closed_form_worst_relative": downstream_agreement,
        "propagated_to_the_jacobian": propagated,
        "orders_of_magnitude_C_error_over_ad_agreement": (
            float(np.log10(at_one_percent["max_rel_error"] / downstream_agreement))
            if at_one_percent and downstream_agreement > 0 else None),
        "orders_of_magnitude_jacobian_error_over_ad_agreement": (
            float(np.log10(propagated["worst_jacobian_relative_error"] / downstream_agreement))
            if propagated and downstream_agreement > 0 else None),
        "statement": ("the AD arm and the closed form agree to the relative level reported as "
                      "downstream_ad_vs_closed_form_worst_relative. The stiffness tensor they "
                      "both differentiate is itself known only to the relative level the "
                      "upstream scan reports at the conventional strain step, and that error "
                      "reaches the Jacobians amplified by the transfer table. The difference "
                      "between the two is where the gradient chain ends"),
        "non_claim": ("the upstream number is measured on synthetic stresses from a "
                      "constructed tensor; it is a scaling law and an order of magnitude for "
                      "the standard workflow, not any real material's error"),
    }

    # ---- D3: the magnitude axis and the gradient symmetry -----------------
    magnitudes = {}
    for quantity in pf.ELASTIC_SCALARS:
        jacobian = arm_a[quantity]
        magnitudes[quantity] = {
            "value": values[quantity]["arm_a"],
            "jacobian_absmax": float(np.max(np.abs(jacobian))),
            "jacobian_min_nonzero": float(np.min(np.abs(jacobian[jacobian != 0.0])))
                                    if np.any(jacobian != 0.0) else None,
            "asymmetry": _dev(jacobian, jacobian.T),
            "symmetric_projection_absmax": float(np.max(np.abs(0.5 * (jacobian + jacobian.T)))),
        }
    magnitudes["compliance_tensor"] = {"value_absmax": float(np.max(np.abs(compliance_a))),
                                       "jacobian_absmax": None,
                                       "note": "value only, see G0(i)"}
    spread = {
        "largest_value": max(abs(m["value"]) for m in magnitudes.values() if "value" in m),
        "smallest_value_absmax": float(np.max(np.abs(compliance_a))),
        "reading": ("y_mod's value and Jacobian against the compliance tensor's, from the SAME "
                    "input; this is the draft's third risk item measured rather than asserted, "
                    "and it is why no window in this problem is a bare absolute number"),
    }

    worst = {
        "g0_value_worst_relative": max(
            v["rel_deviation"] for v in values.values()
            if v.get("rel_deviation") is not None),
        "g1_worst_relative": max(g1[q]["deviation"] / g1[q]["scale"] for q in EXACTLY_LINEAR),
        "g2_worst_relative": downstream_agreement,
        "g3_degree1_worst_relative": max(
            row["arm_a"]["abs_deviation"] / abs(row["value"])
            for row in g3.values() if row["degree"] == 1 and row["value"] != 0.0),
        "g3_degree0_worst_abs": max(
            row["arm_a"]["abs_deviation"] for row in g3.values() if row["degree"] == 0),
        "g3_arm_b_degree1_worst_relative": max(
            row["arm_b_tuned_fd"]["abs_deviation"] / abs(row["value"])
            for row in g3.values() if row["degree"] == 1 and row["value"] != 0.0),
        "g4_isotropic_anisotropy_abs": abs(anisotropy_iso_a),
        "g4_isotropic_gradient_relative": (
            isotropic["gradient_deviation_a_vs_c"] / isotropic["gradient_absmax_arm_c"]),
        "theory_arm_worst_relative_vs_fd": max(
            v["closed_form_vs_tuned_fd_rel"] for v in theory_verification.values()),
    }

    arms = {
        "A_shadow_ad": lambda: {q: adapter.jacobian(state, q, c_aniso)
                                for q in pf.ELASTIC_SCALARS},
        "B_tuned_fd": lambda: {q: fd.central_gradient(
            lambda v, qq=q: pf.elastic_host_scalar(qq, np.asarray(v).reshape(6, 6)),
            flat, scans[q]["oracle_tuned"]["h"]).reshape(6, 6) for q in pf.ELASTIC_SCALARS},
        "C_theory_closed_form": lambda: pf.elastic_theory_jacobians(c_aniso),
    }
    timing = pairing.paired_timing(arms, repetitions=repetitions)
    timing["workload"] = ("all %d graded Jacobians at the frozen anisotropic tensor, identical "
                          "scientific product on every arm" % len(pf.ELASTIC_SCALARS))
    timing["ratios"] = pairing.ratios(timing, "C_theory_closed_form")
    timing["baseline_is_not_a_host_arm"] = (
        "the baseline here is the THEORY arm, because the host ships no derivative. That is a "
        "different kind of baseline from ADBC-PMG-01's and the ratios must not be compared "
        "across the two problems")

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
        "host": dict(host["config"], conditioning=host["conditioning"]),
        "graded_domain_distance": {
            "candidate_ci_fixture": pf.ELASTIC_GRADED_FIXTURE,
            "this_problem": {
                "universal_anisotropy": bracket["universal_anisotropy"],
                "cond_2": host["conditioning"]["cond_2"],
                "min_eigenvalue_GPa": host["conditioning"]["min_eigenvalue_GPa"],
                "second_configuration": "an exactly isotropic constructed tensor",
                "fd_step": "scanned per quantity, not declared",
                "upstream_measured": True,
            },
            "note": ("spec section 9a: same host API, same dtype path, same differentiated "
                     "functions -- a far more anisotropic tensor, a second configuration the "
                     "CI has no counterpart for, and a whole upstream layer the CI does not "
                     "cover"),
        },
        "values": values,
        "arms": {
            "arm_a_shadow_ad": {q: arm_a[q].tolist() for q in pf.ELASTIC_SCALARS},
            "arm_b_tuned_fd": {q: {"jacobian_at_valley": arm_b[q].tolist(),
                                   "scan": scans[q]} for q in pf.ELASTIC_SCALARS},
            "arm_c_theory_closed_form": {q: theory[q].tolist() for q in pf.ELASTIC_SCALARS},
        },
        "theory_arm_verification": {
            "per_quantity": theory_verification,
            "all_verified": theory_all_verified,
            "rule": ("the closed form must agree with the tuned finite-difference arm to the "
                     "finite-difference floor before any gate may use it as an oracle. A "
                     "quantity failing this has its G2 demoted to a descriptive record, "
                     "because a transcription slip in arm C would otherwise be graded as a "
                     "defect in the candidate"),
            "edge_minimum_reading": (
                "k_voigt and g_voigt come back with minimum_is_interior FALSE, and here that is "
                "a signature rather than a failure: both are EXACTLY linear in C, so central "
                "differences carry no truncation error at any step and the scan has no valley "
                "to bracket -- the error just falls with the step until roundoff, and the "
                "optimum lands on an edge of the grid. Every quantity that actually goes "
                "through the matrix inverse brackets an interior valley. The distinction is "
                "recorded because 'the scan hit an edge' is normally the weaker statement the "
                "fd module warns about, and for these two it is the expected one"),
        },
        "g0_symmetrisation": pf.elastic_symmetrisation_probe(),
        "g1_exactly_linear": g1,
        "g2_theory_arm": g2,
        "g3_euler_homogeneity": g3,
        "g4_bracketing": bracket,
        "g4_isotropic_point": isotropic,
        "d2_chain_end": {
            "a_api_facts": upstream_api,
            "b_upstream_strain_scan": upstream_scan,
            "c_sensitivity_transfer": transfer,
            "conclusion": chain_end,
        },
        "d3_magnitude_axis": {"per_quantity": magnitudes, "spread": spread},
        "measured_worst_case": worst,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("not_applicable -- the differentiation variable is "
                                           "fixed at 36 Voigt entries and there is no "
                                           "parameter-count axis to scale"),
            "feasibility_cap": "single-machine milliseconds per arm; observed, see timing",
            "constant_factor_speed": ("descriptive only. The workload is pure 6x6 linear "
                                      "algebra, so the ratios are dominated by per-call "
                                      "overhead rather than by anything algorithmic, and they "
                                      "are reported with that said rather than left to be "
                                      "misread"),
        },
        "non_claims": [
            "no claim that any elastic database value or any published elastic constant is "
            "reproduced; both tensors are constructed",
            "no claim that these speed ratios measure an algorithm: the workload is "
            "microsecond-scale 6x6 linear algebra dominated by call overhead",
            "no claim that AD has a utility advantage here; the closed form exists and is easy "
            "to write, and arm C is the evidence",
            "no claim that D2's upstream number is any real material's error in C",
            "no claim about the first-principles step from structure to C: it is out of scope, "
            "and this problem only measures the ceiling it sets downstream",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
            "no claim of covering pmg-ad's scientific value: 7 of 16 entries, values and first "
            "derivatives only",
        ],
    }

    if not measure_only:
        provenance = dict(WINDOW_PROVENANCE)
        provenance["measured_maxima_this_pass"] = worst
        snapshot["window_provenance"] = provenance

        gates = {}
        gates["G0i_value_parity"] = {
            "statement": "arm A's eight moduli and the compliance matrix equal the host's",
            "per_quantity": {q: {"rel_deviation": values[q]["rel_deviation"],
                                 "allowed_relative": WINDOWS["G0_value_rtol"],
                                 "pass": bool(values[q]["rel_deviation"]
                                              <= WINDOWS["G0_value_rtol"])}
                             for q in list(pf.ELASTIC_SCALARS) + ["compliance_tensor"]},
        }
        gates["G0i_value_parity"]["pass"] = all(
            r["pass"] for r in gates["G0i_value_parity"]["per_quantity"].values())

        probe = snapshot["g0_symmetrisation"]
        gates["G0ii_symmetrisation_convention"] = {
            "statement": ("the host does not symmetrise a Voigt matrix on the way in, so all "
                          "three arms differentiate the same 36 unconstrained entries"),
            "asymmetry_preserved_exactly": probe["asymmetry_preserved_exactly"],
            "k_reuss_matches_raw_inverse": bool(
                probe["k_reuss_from_asymmetric_host"] == probe["k_reuss_from_raw_inverse"]),
            "pass": bool(probe["asymmetry_preserved_exactly"]
                         and probe["k_reuss_from_asymmetric_host"]
                         == probe["k_reuss_from_raw_inverse"]),
            "pipeline_finding": probe["candidate_ci_comment"],
        }
        gates["G0iii_domain"] = {
            "statement": "the graded tensor is positive definite; conditioning is recorded "
                         "because it, not the algorithm, sets the achievable inverse floor",
            "min_eigenvalue_GPa": host["conditioning"]["min_eigenvalue_GPa"],
            "cond_2": host["conditioning"]["cond_2"],
            "pass": bool(host["conditioning"]["min_eigenvalue_GPa"] > 0.0),
        }
        gates["G1_exactly_linear_constant_jacobians"] = {
            "statement": ("d(k_voigt)/dC and d(g_voigt)/dC are constant matrices known in "
                          "closed form with zero derivation risk; this is the hardest gate in "
                          "the problem"),
            "per_quantity": {q: {
                "deviation": g1[q]["deviation"], "scale": g1[q]["scale"],
                "allowed": WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * g1[q]["scale"],
                "pass": bool(g1[q]["deviation"] <= WINDOWS["G1_atol"]
                             + WINDOWS["G1_rtol"] * g1[q]["scale"])}
                for q in EXACTLY_LINEAR},
        }
        gates["G1_exactly_linear_constant_jacobians"]["pass"] = all(
            r["pass"] for r in
            gates["G1_exactly_linear_constant_jacobians"]["per_quantity"].values())

        g2_rows = {}
        for quantity in THEORY_GRADED:
            allowed = (WINDOWS["G2_atol_relative_floor"] * g2[quantity]["scale"]
                       + WINDOWS["G2_rtol"] * g2[quantity]["scale"])
            g2_rows[quantity] = {
                "deviation": g2[quantity]["deviation"],
                "scale": g2[quantity]["scale"],
                "relative": g2[quantity]["relative"],
                "allowed": allowed,
                "theory_arm_verified": g2[quantity]["theory_arm_verified"],
                "graded": bool(g2[quantity]["theory_arm_verified"]),
                "pass": bool(g2[quantity]["theory_arm_verified"]
                             and g2[quantity]["deviation"] <= allowed),
            }
        gates["G2_theory_arm"] = {
            "statement": ("arm A's Jacobian equals the closed form; window declared per "
                          "quantity from that quantity's own scale, never shared"),
            "per_quantity": g2_rows,
            "pass": all(r["pass"] for r in g2_rows.values()),
        }

        g3_rows = {}
        for quantity, row in g3.items():
            if row["degree"] == 1:
                allowed = WINDOWS["G3_degree1_rtol"] * abs(row["value"])
            else:
                allowed = WINDOWS["G3_degree0_atol"]
            g3_rows[quantity] = {
                "degree": row["degree"],
                "arm_a_abs_deviation": row["arm_a"]["abs_deviation"],
                "arm_c_abs_deviation": row["arm_c_theory"]["abs_deviation"],
                "arm_b_reported_not_graded": row["arm_b_tuned_fd"]["abs_deviation"],
                "cancellation_scale": row["arm_a"]["cancellation_scale"],
                "allowed": allowed,
                "pass": bool(row["arm_a"]["abs_deviation"] <= allowed
                             and row["arm_c_theory"]["abs_deviation"] <= allowed),
            }
        gates["G3_euler_homogeneity"] = {
            "statement": ("Euler's identity on the GRADIENT: sum(C * dF/dC) equals F for the "
                          "degree-one quantities and exactly zero for the degree-zero one. No "
                          "oracle is involved, so this gate stands even if the theory arm were "
                          "wrong. Arms A and C are graded, arm B is reported"),
            "per_quantity": g3_rows,
            "degree_zero_scale_note": ("the degree-zero identity's true value is exactly zero, "
                                       "so its window is absolute and the cancellation scale is "
                                       "reported beside it rather than folded into an rtol"),
            "pass": all(r["pass"] for r in g3_rows.values()),
        }
        gates["G4_bracketing_and_isotropic_point"] = {
            "statement": ("Reuss <= Hill <= Voigt on both moduli, A^U >= 0, A^U exactly zero at "
                          "the constructed isotropic tensor, and a finite gradient there"),
            "bulk_bracket_holds": bracket["bulk_bracket_holds"],
            "shear_bracket_holds": bracket["shear_bracket_holds"],
            "anisotropy_non_negative": bracket["anisotropy_non_negative"],
            "isotropic_anisotropy_abs": abs(anisotropy_iso_a),
            "isotropic_allowed": WINDOWS["G4_isotropic_anisotropy_atol"],
            "isotropic_cancellation_scale": 6.0,
            "isotropic_gradient_is_finite": isotropic["gradient_is_finite"],
            "isotropic_gradient_relative_deviation": worst["g4_isotropic_gradient_relative"],
            "isotropic_gradient_allowed_relative": WINDOWS["G4_isotropic_gradient_rtol"],
            "pass": bool(bracket["bulk_bracket_holds"] and bracket["shear_bracket_holds"]
                         and bracket["anisotropy_non_negative"]
                         and abs(anisotropy_iso_a) <= WINDOWS["G4_isotropic_anisotropy_atol"]
                         and isotropic["gradient_is_finite"]
                         and worst["g4_isotropic_gradient_relative"]
                         <= WINDOWS["G4_isotropic_gradient_rtol"]),
            "draft_risk_correction": isotropic["draft_risk_correction"],
        }
        gates["all_gates_pass"] = all(g["pass"] for g in gates.values()
                                      if isinstance(g, dict) and "pass" in g)
        snapshot["gates"] = gates
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its per-quantity scan valley versus arm C, full scans kept",
                "per_quantity": {q: {
                    "oracle_tuned_step": scans[q]["oracle_tuned"]["h"],
                    "oracle_tuned_abs_err": scans[q]["oracle_tuned"]["abs_err_vs_analytic"],
                    "minimum_is_interior": scans[q]["oracle_tuned"]["minimum_is_interior"],
                    "self_tuned_step": (scans[q]["self_tuned"] or {}).get("h"),
                    "self_tuned_abs_err": (scans[q]["self_tuned"] or {}).get(
                        "abs_err_vs_analytic")} for q in pf.ELASTIC_SCALARS},
            },
            "D2_chain_end": snapshot["d2_chain_end"],
            "D3_magnitude_axis": snapshot["d3_magnitude_axis"],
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
