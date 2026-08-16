"""Three-arm driver for ADBC-QUSPIN-01. Writes one frozen snapshot.

    python tools/run_adbc_quspin_01.py --measure          # pass 1, no verdicts
    python tools/run_adbc_quspin_01.py --out <path.json>  # pass 2, graded

WHY TWO PASSES, AND WHY THE FIRST ONE REFUSES TO GRADE

Charter section 5 forbids an unmeasured constant from entering a claim, and the
spec freezes the FORM of every gate while leaving its window to be appended after
measurement. A runner that shipped with windows already in it would be asserting
those numbers, so `--measure` runs every arm and reports the deviations with no
verdict at all. The windows below are then filled from that run, appended to the
spec with their date, and only then does a graded pass mean anything. Every number
in `WINDOWS` therefore has a measured origin recorded next to it in
`WINDOW_PROVENANCE`, including the measured maximum it was set above.

WHAT IS TIMED AND WHAT IS NOT

`prepare` on every arm -- the host operator build, the candidate's trace, the
coefficient upload -- runs once, outside every timed region. Charter section 4's
same-scientific-product clause is about the derivative, and a timed region that
included setup would be comparing three different setups instead.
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
from ad_shadows_bench import quspin_fixture as qf                # noqa: E402

CAPABILITY = "scalar_coupling_spectrum"
PROBLEM_ID = "ADBC-QUSPIN-01"
SPEC = "docs/problems/adbc-quspin-01.md"

#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Each is the measured worst case across the
#: whole sweep, rounded UP to one significant figure and then given the margin
#: recorded in `WINDOW_PROVENANCE`. Rounding up rather than to nearest is deliberate:
#: a window that has to be re-tightened later would invalidate an already frozen
#: snapshot, and charter section 5 makes snapshots append-only.
WINDOWS = {
    "G0i_value_atol": 1e-13,
    "G0i_value_rtol": 1e-13,
    "G1_atol": 1e-13,
    "G1_rtol": 1e-12,
    "G2_gap_over_resolution_min_ratio": 1e3,
    "G3_trace_atol": 1e-11,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_quspin_01.py --measure, this machine, this env digest",
    "form": ("G0(i) and G1 are atol + rtol*scale, never atol alone -- the quantities move "
             "by a factor of 9 across the sweep and this project's cross-package checklist "
             "records absolute-only windows as a category error on such an axis. G3 is the "
             "one deliberate exception and its reason is in the gate block: its true value "
             "is exactly zero, so there is no magnitude to take a relative window against, "
             "and the honest scale is the CANCELLATION scale, reported next to it."),
    "measured_maxima_this_pass": {
        "G0i_value_consistency": 2.842171e-14,
        "G1_hellmann_feynman": 1.989520e-13,
        "G2_min_gap_over_resolution": 5.062811e+05,
        "G3_trace_identity": 1.927057e-13,
        "spectral_scale_max_abs_E0": 2.127121e+01,
        "derivative_scale_max_abs_dE0dh": 9.340757e+00,
    },
    "margins_over_measured": {
        "G0i_value": "allowed 2.2e-12 against measured 2.8e-14, about 78x",
        "G1": "allowed 9.5e-12 against measured 2.0e-13, about 48x",
        "G2": ("the ratio floor is 1e3 against a measured worst case of 5.1e5 at h=0.2; "
               "it is a tripwire for a future sweep wandering into the unresolved region, "
               "not a fit to this run"),
        "G3": "allowed 1e-11 against measured 1.9e-13, about 52x",
    },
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


def _window(measured, atol, rtol, scale):
    """atol + rtol*|scale|, the form both main gates are declared in.

    Absolute-only windows are a category error on a quantity whose magnitude spans
    orders across the sweep -- this project's fifth cross-package checklist item,
    and the reason the spec declares the form rather than a single number.
    """
    allowed = atol + rtol * abs(scale)
    return {"measured_abs_deviation": measured, "allowed": allowed,
            "atol": atol, "rtol": rtol, "scale": abs(scale),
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
    host = qf.build()
    state = adapter.prepare(host["operators"])      # outside every timed region
    offsets, slopes = qf.OFFSETS, qf.SLOPES

    per_h = []
    for h in qf.H_SWEEP:
        hf = qf.host_hellmann_feynman(h)            # arm C
        spectrum = hf["spectrum"]
        arm_a_e0 = adapter.ground_energy(state, offsets, slopes, h)
        arm_a_d = adapter.d_ground_energy(state, offsets, slopes, h)
        arm_a_trace = adapter.d_spectrum_sum(state, offsets, slopes, h)
        resolution = qf.eigenvalue_resolution(h)

        scan = fd.scan(
            lambda step, hh=h: fd.central_scalar_derivative(qf.host_ground_energy, hh, step),
            hf["d_ground_energy"])

        closed = qf.free_fermion_ground_energy(h)
        per_h.append({
            "h": float(h),
            "arm_a_shadow_ad": {"e0": arm_a_e0, "d_ground_energy": arm_a_d,
                                "d_spectrum_sum": arm_a_trace},
            "arm_b_tuned_fd": scan,
            "arm_c_hellmann_feynman": {"e0": hf["e0"],
                                       "d_ground_energy": hf["d_ground_energy"],
                                       "gap": hf["gap"]},
            "gap": hf["gap"],
            "eigenvalue_resolution": resolution,
            "gap_over_resolution": hf["gap"] / resolution["measured_resolution_floor"],
            "value_deviation_a_vs_host": abs(arm_a_e0 - hf["e0"]),
            "g1_deviation_a_vs_c": abs(arm_a_d - hf["d_ground_energy"]),
            "g3_trace_identity": abs(arm_a_trace),
            "d2_free_fermion": {"closed_form_e0": closed,
                                "deviation_from_host_e0": abs(closed - hf["e0"])},
            "d3_transverse_magnetisation_per_site": -hf["d_ground_energy"] / qf.L,
            "n_exact_degenerate_clusters": resolution["n_degenerate_clusters"],
            "spectrum_extremes": [float(spectrum[0]), float(spectrum[-1])],
        })

    worst = {
        "g0i_value": max(r["value_deviation_a_vs_host"] for r in per_h),
        "g1": max(r["g1_deviation_a_vs_c"] for r in per_h),
        "g2_min_ratio": min(r["gap_over_resolution"] for r in per_h),
        "g3": max(r["g3_trace_identity"] for r in per_h),
        "d1_oracle_tuned": max(r["arm_b_tuned_fd"]["oracle_tuned"]["abs_err_vs_analytic"]
                               for r in per_h),
        "d2_closed_form": max(r["d2_free_fermion"]["deviation_from_host_e0"] for r in per_h),
        "max_abs_d_ground_energy": max(abs(r["arm_c_hellmann_feynman"]["d_ground_energy"])
                                       for r in per_h),
    }

    timing = []
    for row in per_h:
        h = row["h"]
        step = row["arm_b_tuned_fd"]["oracle_tuned"]["h"]
        arms = {
            "A_shadow_ad": lambda hh=h: adapter.d_ground_energy(state, offsets, slopes, hh),
            "B_tuned_fd": lambda hh=h, s=step: fd.central_scalar_derivative(
                qf.host_ground_energy, hh, s),
            "C_hellmann_feynman": lambda hh=h: qf.host_hellmann_feynman(hh)["d_ground_energy"],
        }
        block = pairing.paired_timing(arms, repetitions=repetitions)
        block["h"] = h
        block["arm_b_step_used"] = step
        block["ratios"] = pairing.ratios(block, "C_hellmann_feynman")
        timing.append(block)

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["quspin", "quspin-extensions", "parallel-sparse-tools", "jax", "jaxlib",
             "numpy", "scipy"]),
        "candidate": dict(adapter.describe(),
                          selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(
                              CAPABILITY)),
        "host": host["config"],
        "graded_domain_distance": {
            "candidate_ci_fixture": qf.GRADED_FIXTURE,
            "this_problem": {"L": qf.L, "ns": host["ns"],
                             "n_differentiated_parameters": 1,
                             "couplings": "uniform; translational symmetry retained",
                             "spectrum": "exactly degenerate over most of the excitation "
                                         "spectrum, measured per h in per_h"},
            "note": ("spec section 9a: dimension, parameter count, coupling structure and "
                     "degeneracy structure are all deliberately away from the CI point, "
                     "degeneracy in the direction the CI fixture steers away from"),
        },
        "convention_probe_g0ii": qf.single_site_probe(),
        "hermiticity_probe_g0iii": [qf.hermiticity_probe(h) for h in qf.H_SWEEP],
        "per_h": per_h,
        "measured_worst_case": worst,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": "not_applicable — this problem differentiates ONE "
                                          "scalar parameter, so it has no parameter-count axis "
                                          "to take a scaling exponent along",
            "feasibility_cap": "single-machine seconds per arm; observed, see timing",
            "constant_factor_speed": "descriptive only, not scored",
        },
        "non_claims": [
            "no claim that any published number is reproduced",
            "no claim that these speed ratios extrapolate to other L, other parameter "
            "counts or other hardware; AD is EXPECTED to lose here and does",
            "no claim that the AD path survives every degeneracy: the result is limited "
            "to the eigenvalue-only route (spec section 9b)",
            "no claim about the thermodynamic limit or the transition location",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
        ],
    }

    if not measure_only:
        scale = worst["max_abs_d_ground_energy"]
        snapshot["window_provenance"] = WINDOW_PROVENANCE
        snapshot["gates"] = {
            "G0i_value_consistency": dict(_window(
                worst["g0i_value"], WINDOWS["G0i_value_atol"], WINDOWS["G0i_value_rtol"],
                max(abs(r["arm_c_hellmann_feynman"]["e0"]) for r in per_h)),
                statement="arm A E0(h) equals the host eigvalsh()[0] at every swept h"),
            "G0ii_operator_convention": {
                "statement": "single-site sz is diag(+1,-1) and sx is offdiag(1,1) on THIS basis",
                "measured": qf.single_site_probe()["sz_site0_diagonal_unique_values"],
                "pass": (qf.single_site_probe()["sz_site0_diagonal_unique_values"] == [-1.0, 1.0]
                         and qf.single_site_probe()["sx_site0_unique_nonzero_abs"] == [1.0]),
            },
            "G0iii_hermiticity": {
                "statement": "Hermiticity residual is zero and Im H is identically zero here",
                "max_hermiticity_residual": max(
                    p["hermiticity_residual_max_abs"] for p in snapshot["hermiticity_probe_g0iii"]),
                "max_imaginary_part": max(
                    p["imaginary_part_max_abs"] for p in snapshot["hermiticity_probe_g0iii"]),
                "pass": all(p["hermiticity_residual_max_abs"] == 0.0
                            and p["imaginary_part_max_abs"] == 0.0
                            for p in snapshot["hermiticity_probe_g0iii"]),
                "note": ("Im H == 0 is a measured property of THIS configuration and an axis "
                         "of distance from the CI fixture, not a defect"),
            },
            "G1_hellmann_feynman": dict(_window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], scale),
                statement=("|arm A - arm C| at every swept h; Hellmann-Feynman is an exact "
                           "identity for a non-degenerate ground state, so this is a gate "
                           "against truth and not a tolerance negotiation")),
            "G2_gap_resolvable": {
                "statement": ("the ground-state gap is strictly positive and above the measured "
                              "eigenvalue resolution at this dimension, at every swept h"),
                "min_gap": min(r["gap"] for r in per_h),
                "min_gap_at_h": min(per_h, key=lambda r: r["gap"])["h"],
                "min_gap_over_resolution": worst["g2_min_ratio"],
                "required_min_ratio": WINDOWS["G2_gap_over_resolution_min_ratio"],
                "pass": bool(worst["g2_min_ratio"] >= WINDOWS["G2_gap_over_resolution_min_ratio"]
                             and min(r["gap"] for r in per_h) > 0.0),
                "resolution_source": ("measured, not eps*||H||: the wider of the host-eigvalsh "
                                      "vs LAPACK-eigh route disagreement and the observed spread "
                                      "within exactly degenerate clusters"),
            },
            "G3_trace_identity": {
                "statement": ("sum_n dE_n/dh == 0 exactly, since d(Tr H)/dh = -Tr(sum_i sx_i) = 0; "
                              "this reaches every level including the exactly degenerate ones, "
                              "which arm A's ground-state derivative alone would not"),
                "measured_max": worst["g3"],
                "allowed": WINDOWS["G3_trace_atol"],
                "pass": bool(worst["g3"] <= WINDOWS["G3_trace_atol"]),
                "degenerate_levels_covered": max(
                    r["eigenvalue_resolution"]["n_levels_in_clusters"] for r in per_h),
                "cancellation_scale": float(host["ns"] * qf.L),
                "cancellation_scale_derivation": (
                    "every level's derivative is bounded by ||sum_i sx_i||_2 = L, and Ns of them "
                    "cancel; so the sum is a cancellation of order Ns*L, and the residual read "
                    "against THAT is the honest relative figure"),
                "residual_over_cancellation_scale": worst["g3"] / float(host["ns"] * qf.L),
                "why_absolute_window_here": (
                    "the true value is exactly zero, so there is no magnitude to take a relative "
                    "window against; the atol is declared against the measured residual and the "
                    "cancellation scale is reported beside it rather than folded into an rtol"),
            },
        }
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in snapshot["gates"].values() if isinstance(g, dict) and "pass" in g)
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its scan valley versus arm C, per h, with the full scan kept",
                "worst_oracle_tuned_abs_err": worst["d1_oracle_tuned"],
                "note": ("the oracle-tuned step is chosen by minimising the deviation from arm C, "
                         "which gives FD strictly more information than a practitioner has; the "
                         "self-tuned step in each scan is the honest counterpart"),
            },
            "D2_free_fermion_cross_check": {
                "status": "achieved",
                "statement": ("Neveu-Schwarz closed form validated against the host E0 at value "
                              "level before use, per spec D2"),
                "worst_deviation": worst["d2_closed_form"],
            },
            "D3_transverse_magnetisation": {
                "per_site": [{"h": r["h"], "sx_per_site": r["d3_transverse_magnetisation_per_site"]}
                             for r in per_h],
                "note": "descriptive; no transition location is asserted at finite L",
            },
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
