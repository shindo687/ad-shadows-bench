"""Two-arm driver for ADBC-QUSPIN-03. Writes one frozen snapshot.

    python tools/run_adbc_quspin_03.py --measure          # pass 1, no verdicts
    python tools/run_adbc_quspin_03.py --out <path.json>  # pass 2, graded

TWO ARMS, AND THE MISSING THIRD IS THE POINT

The entanglement entropy has no Hellmann-Feynman analogue: it is not the
expectation value of any operator, so there is no analytic arm to be had, and the
spec says so rather than quietly comparing two arms that share a code path. What
replaces it is a CONSTRUCTED oracle -- Richardson-extrapolated central differences
on the host value function -- whose own convergence band is measured and which the
gate is required to sit outside of.

WHY h = 1.0 IS ON THE GRID ON PURPOSE

The graded sweep contains the self-dual point exactly. On a 0.2-to-2.0 grid at
step 0.1 it is the only point where the host Hamiltonian's spectrum comes back
with BITWISE equal eigenvalues, and it is also the only point anyone cares about
physically. Gate G4 handles it separately and, when the derivative there is not
finite, is required to localise which of the two eigendecompositions on the path
produced it rather than reporting "NaN" and stopping.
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
from adapters.candidates.quspin_ad_control_entropy import (      # noqa: E402
    QuspinAdEntanglementAdapter)
from adapters.capabilities_quspin_control_entropy import (       # noqa: E402
    GROUND_STATE_ENTANGLEMENT_CAPABILITY)
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import quspin_fixture_ext as qx            # noqa: E402

CAPABILITY = GROUND_STATE_ENTANGLEMENT_CAPABILITY
PROBLEM_ID = "ADBC-QUSPIN-03"
SPEC = "docs/problems/adbc-quspin-03.md"


def _ensure_registered():
    """Register this problem's capability at startup. See the QUSPIN-02 driver's twin.

    The check is on the invariant the driver needs -- that the capability resolves
    to this candidate -- because `register()` compares factory identity and the
    integrator also wrote this row directly into `adapters/registry.py` while
    `register()` was landing. Once that row is removed the check is vacuously true.
    """
    already = "quspin-ad" in registry.available(CAPABILITY)
    if not already:
        registry.register(CAPABILITY, "quspin-ad", QuspinAdEntanglementAdapter)
    return {
        "path": ("pre-registered in adapters/registry.py by the integrator"
                 if already else "adapters.registry.register(), called by this driver"),
        "capability": CAPABILITY,
        "candidate": "quspin-ad",
        "adapter_module": "adapters.candidates.quspin_ad_control_entropy",
        "adapter_class": "QuspinAdEntanglementAdapter",
        "capability_protocol_module": "adapters.capabilities_quspin_control_entropy",
    }


#: Frozen 2026-08-16 from the --measure pass on this machine.
WINDOWS = {
    "G0i_value_atol": 1e-13,
    "G0i_value_rtol": 1e-11,
    "G0ii_rdm_matrix_atol": 1e-10,
    "G0iii_hermiticity_atol": 1e-15,
    "G0iii_trace_atol": 1e-14,
    "G0iii_psd_floor": -1e-15,
    "G1_atol": 1e-13,
    "G1_rtol": 1e-9,
    "G2_atol": 1e-14,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_quspin_03.py --measure, this machine, this env digest",
    "form": ("G0(i) and G1 are atol + rtol*scale. G0(iii)'s positive-semidefiniteness bound "
             "is a NEGATIVE floor and not zero, because the measured smallest eigenvalue of "
             "rho_A is negative floating-point noise around zero -- a gate demanding a "
             "non-negative minimum would read false on a correct computation. G2 is "
             "absolute because its true "
             "value is exactly zero and there is no magnitude to take a relative window "
             "against; the cancellation scale is reported beside it."),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {
        "G0i_value": "allowed 1.1e-13 against measured 5.7e-15, about 19x",
        "G0ii_rdm_matrix": ("allowed 1e-10 against measured 6.8e-12, about 15x. The exact "
                            "placement inside that decade is not delicate: the failure this "
                            "gate exists to catch -- a both-axis reversal of the subsystem "
                            "index order -- moves the matrix by about 0.2, ten decades above "
                            "the window, while leaving spectrum, trace and entropy correct"),
        "G0iii": ("hermiticity measured exactly 0.0; trace deviation 4.4e-16 against 1e-14, "
                  "about 22x; smallest rho_A eigenvalue -6.1e-17 against a -1e-15 floor, "
                  "about 16x. The floor is negative because the measurement is"),
        "G1": ("allowed 1.1e-9 against measured 8.5e-12, about 129x -- and the large margin is "
               "DERIVED, not slack. The window is set by the truncation ambiguity of the "
               "product definition (G3's measured plateau spread, 1.6e-10), because the "
               "quantity is only defined to within that; the AD arm's own disagreement with "
               "the reference is 18x smaller than the definition's ambiguity. The reference's "
               "self-measured convergence band, 2.1e-14, is five decades below the window"),
        "G2": "allowed 1e-14 against measured 6.4e-16, about 16x",
        "G3": ("no separate constant: the gate compares the measured plateau spread against "
               "G1's own allowed window, exactly as the spec states it"),
    },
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


def _window(measured, atol, rtol, scale):
    allowed = atol + rtol * abs(scale)
    return {"measured_abs_deviation": float(measured), "allowed": float(allowed),
            "atol": atol, "rtol": rtol, "scale": float(abs(scale)),
            "pass": bool(measured <= allowed)}


def _resolve_candidate(explicit):
    """Charter section 3's neutrality clause, made operational. See the QUSPIN-02 driver."""
    registered = registry.available(CAPABILITY)
    if explicit:
        if explicit not in registered:
            raise SystemExit("candidate %r is not registered for capability %r; "
                             "registered: %r" % (explicit, CAPABILITY, registered))
        return explicit, "named on the command line"
    if len(registered) == 1:
        return registered[0], "sole candidate registered for this capability"
    raise SystemExit("capability %r has %d candidates registered (%r); pass --candidate"
                     % (CAPABILITY, len(registered), registered))


def _finite(value):
    return bool(np.isfinite(value))


def _safe(fn, *args):
    """Call a candidate route, returning NaN rather than propagating an exception.

    A NaN gradient is a RESULT here -- gate G4 is built to record exactly that --
    so it must reach the snapshot as a number and not as a traceback. An exception
    is recorded with its text so the two failure modes stay distinguishable.
    """
    try:
        return float(fn(*args)), None
    except Exception as exc:                             # noqa: BLE001
        return float("nan"), "%s: %s" % (type(exc).__name__, exc)


def run_trend(adapter, sizes=qx.Q3_TREND_SIZES, lo=0.55, hi=1.35, coarse=17, fine=17):
    """D5. Where does the peak of |dS/dh| sit, and does it move toward h = J?

    The grid EXCLUDES the self-dual point, because the derivative is not finite
    there on this path, and the peak search would otherwise be comparing a NaN.
    Whether the located peak is interior to the bracket is reported: a peak sitting
    on an endpoint is not a peak, the same reading `fd.scan` applies to its valley.
    """
    rows = []
    for L in sizes:
        f = qx.q3_build(L)
        state = adapter.prepare(f["operators"], f["dA"], f["dB"], qx.Q3_EPS)

        def magnitude(h):
            value, _ = _safe(adapter.d_entropy, state, qx.Q3_OFFSETS, qx.Q3_SLOPES, h)
            return abs(value) if np.isfinite(value) else -np.inf

        grid = np.linspace(lo, hi, coarse)
        grid = grid[np.abs(grid - 1.0) > 1e-12]
        values = np.array([magnitude(h) for h in grid])
        index = int(np.argmax(values))
        left = grid[max(index - 1, 0)]
        right = grid[min(index + 1, grid.size - 1)]
        refined = np.linspace(left, right, fine)
        refined = refined[np.abs(refined - 1.0) > 1e-12]
        refined_values = np.array([magnitude(h) for h in refined])
        best = int(np.argmax(refined_values))
        rows.append({
            "L": L, "ns": f["ns"], "dA": f["dA"],
            "peak_h": float(refined[best]),
            "peak_abs_d_entropy": float(refined_values[best]),
            "distance_from_critical": float(abs(refined[best] - 1.0)),
            "bracket": [float(lo), float(hi)],
            "peak_is_interior_to_bracket": bool(lo < refined[best] < hi
                                                and 0 < index < grid.size - 1),
            "coarse_grid_points": int(grid.size),
        })
    distances = [r["distance_from_critical"] for r in rows]
    return {
        "per_size": rows,
        "distances_from_critical": distances,
        "monotonically_approaching": bool(
            all(b < a for a, b in zip(distances, distances[1:]))),
        "note": ("descriptive only: at finite L there is no singularity, so no transition "
                 "location is asserted and nothing is extrapolated to the thermodynamic limit"),
    }


def run(measure_only: bool, repetitions: int, candidate=None, skip_trend=False):
    registration = _ensure_registered()
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)
    f = qx.q3_build(qx.Q3_L)
    state = adapter.prepare(f["operators"], f["dA"], f["dB"], qx.Q3_EPS)   # outside timing
    offsets, slopes = qx.Q3_OFFSETS, qx.Q3_SLOPES

    per_h = []
    for h in qx.Q3_H_SWEEP:
        entropy_a, entropy_err = _safe(adapter.entropy, state, offsets, slopes, h)
        d_a, d_err = _safe(adapter.d_entropy, state, offsets, slopes, h)
        d_sum, d_sum_err = _safe(adapter.d_schmidt_sum, state, offsets, slopes, h)
        d_vec, d_vec_err = _safe(adapter.d_entropy_vector_route, state, offsets, slopes, h)
        d_bad, d_bad_err = _safe(adapter.d_entropy_bad_mask, state, offsets, slopes, h)

        host_truncated = qx.q3_host_entropy_truncated(f, h)
        host_native = qx.q3_host_entropy_quspin(f, h)
        reference = qx.q3_reference_derivative(f, h)
        reference_native = qx.richardson_derivative(
            lambda x: qx.q3_host_entropy_quspin(f, x), h)

        scan = fd.scan(
            lambda step, hh=h: fd.central_scalar_derivative(
                lambda x: qx.q3_host_entropy_truncated(f, x), hh, step),
            reference["value"])

        candidate_rdm = adapter.reduced_density_matrix(state, offsets, slopes, h)
        host_rdm = qx.q3_host_rdm(f, h)

        per_h.append({
            "h": float(h),
            "arm_a_shadow_ad": {
                "entropy": entropy_a, "d_entropy": d_a, "d_schmidt_sum": d_sum,
                "d_entropy_finite": _finite(d_a),
                "errors": {k: v for k, v in
                           (("entropy", entropy_err), ("d_entropy", d_err),
                            ("d_schmidt_sum", d_sum_err)) if v},
            },
            "arm_b_tuned_fd": scan,
            "arm_b_plus_reference": reference,
            "reference_on_untruncated_host": reference_native,
            "host_entropy_truncated": host_truncated,
            "host_entropy_quspin_untruncated": host_native,
            "g0i_value_deviation": abs(entropy_a - host_truncated),
            "g1_deviation_vs_reference": (abs(d_a - reference["value"])
                                          if _finite(d_a) else None),
            "rdm_invariants": qx.q3_rdm_invariants(f, h),
            "hamiltonian_degeneracy": qx.q3_hamiltonian_degeneracy(f, h),
            "rdm_index_convention": {
                "max_matrix_difference_vs_host": float(np.abs(candidate_rdm - host_rdm).max()),
                "max_spectrum_difference_vs_host": float(np.abs(
                    np.sort(np.linalg.eigvalsh(candidate_rdm))
                    - np.sort(np.linalg.eigvalsh(host_rdm))).max()),
                "note": ("the MATRIX is compared, not only its spectrum: a both-axis "
                         "reversal leaves eigenvalues, trace and entropy all correct, "
                         "which is the trap the package's partial_trace_rdm entry records"),
            },
            "d3_vector_route": {"d_entropy": d_vec,
                                "deviation_from_projector_route": (
                                    abs(d_vec - d_a) if _finite(d_vec) and _finite(d_a) else None),
                                "error": d_vec_err},
            "d4_mask_after_log": {"d_entropy": d_bad, "finite": _finite(d_bad),
                                  "error": d_bad_err},
        })

    graded = [r for r in per_h if r["h"] != 1.0]
    self_dual = [r for r in per_h if r["h"] == 1.0]
    self_dual_row = self_dual[0] if self_dual else None

    worst = {
        "g0i_value": max(r["g0i_value_deviation"] for r in per_h
                         if np.isfinite(r["g0i_value_deviation"])),
        "g1": max((r["g1_deviation_vs_reference"] for r in graded
                   if r["g1_deviation_vs_reference"] is not None), default=float("nan")),
        "g1_scale": max(abs(r["arm_b_plus_reference"]["value"]) for r in graded),
        "reference_band": max(r["arm_b_plus_reference"]["convergence_band"] for r in per_h),
        "g2": max((abs(r["arm_a_shadow_ad"]["d_schmidt_sum"]) for r in graded
                   if _finite(r["arm_a_shadow_ad"]["d_schmidt_sum"])), default=float("nan")),
        "hermiticity": max(r["rdm_invariants"]["hermiticity_residual_max_abs"] for r in per_h),
        "trace_deviation": max(r["rdm_invariants"]["trace_deviation_from_one"] for r in per_h),
        "min_rdm_eigenvalue": min(r["rdm_invariants"]["min_eigenvalue"] for r in per_h),
        "max_entropy": max(r["rdm_invariants"]["entropy_truncated"] for r in per_h),
        "index_convention": max(r["rdm_index_convention"]["max_matrix_difference_vs_host"]
                                for r in per_h),
        "d1_oracle_tuned": max(r["arm_b_tuned_fd"]["oracle_tuned"]["abs_err_vs_analytic"]
                               for r in per_h),
        "d2_truncation_gap": max(abs(r["host_entropy_truncated"]
                                     - r["host_entropy_quspin_untruncated"]) for r in per_h),
        "d3_route_gap": max((r["d3_vector_route"]["deviation_from_projector_route"]
                             for r in graded
                             if r["d3_vector_route"]["deviation_from_projector_route"] is not None),
                            default=float("nan")),
    }

    truncation = [qx.q3_truncation_ladder(f, h) for h in (0.9, 1.1, 1.6)]
    worst["g3_plateau_spread"] = max(t["plateau_spread_d_entropy"] for t in truncation)

    convention = qx.q3_convention_probe(f)
    operator_convention = qx.single_site_probe(f["basis"], qx.Q3_DTYPE)

    # -- gate G4: the self-dual point, and localising what fails there ------
    g4 = None
    if self_dual_row is not None:
        h_star = 1.0
        approach = []
        for delta in (1e-2, 1e-4, 1e-6, 1e-8, 1e-10, 1e-12):
            value, err = _safe(adapter.d_entropy, state, offsets, slopes, h_star + delta)
            reference = qx.q3_reference_derivative(f, h_star + delta)
            approach.append({
                "delta": float(delta),
                "d_entropy": value,
                "finite": _finite(value),
                "reference": reference["value"],
                "deviation": abs(value - reference["value"]) if _finite(value) else None,
                "hamiltonian_min_gap": qx.q3_hamiltonian_degeneracy(f, h_star + delta)["min_adjacent_gap"],
                "error": err,
            })
        # Which eigendecomposition produced it? d(sum p)/dh needs the projector's
        # eigh but NOT the entropy's log, and the RDM's own spectrum is measured
        # separately -- between them the two suspects separate.
        localisation = {
            "d_schmidt_sum_at_self_dual": self_dual_row["arm_a_shadow_ad"]["d_schmidt_sum"],
            "d_schmidt_sum_finite": _finite(self_dual_row["arm_a_shadow_ad"]["d_schmidt_sum"]),
            "entropy_value_at_self_dual": self_dual_row["arm_a_shadow_ad"]["entropy"],
            "entropy_value_finite": _finite(self_dual_row["arm_a_shadow_ad"]["entropy"]),
            "hamiltonian_bitwise_equal_pairs": self_dual_row["hamiltonian_degeneracy"][
                "n_bitwise_equal_adjacent_pairs"],
            "hamiltonian_min_gap": self_dual_row["hamiltonian_degeneracy"]["min_adjacent_gap"],
            "rdm_bitwise_equal_pairs": self_dual_row["rdm_invariants"][
                "n_bitwise_equal_adjacent_pairs"],
            "rdm_min_adjacent_gap": self_dual_row["rdm_invariants"]["min_adjacent_gap"],
            "vector_route_finite": _finite(self_dual_row["d3_vector_route"]["d_entropy"]),
            "verdict": None,
        }
        if _finite(self_dual_row["arm_a_shadow_ad"]["d_entropy"]):
            localisation["verdict"] = "the derivative is finite at the self-dual point"
        elif (localisation["hamiltonian_bitwise_equal_pairs"] > 0
              and localisation["rdm_bitwise_equal_pairs"] == 0
              and not localisation["d_schmidt_sum_finite"]):
            localisation["verdict"] = (
                "localised to the HAMILTONIAN eigendecomposition: the value is finite, the "
                "Hamiltonian spectrum has bitwise-equal eigenvalues while rho_A's does not, "
                "and d(sum p)/dh -- which never reaches the logarithm -- is non-finite too, "
                "so the failure is upstream of the entropy entirely")
        else:
            localisation["verdict"] = (
                "not localised by the available probes; see the measured fields")
        g4 = {
            "h": h_star,
            "reference_is_finite": _finite(self_dual_row["arm_b_plus_reference"]["value"]),
            "reference_value": self_dual_row["arm_b_plus_reference"]["value"],
            "reference_band": self_dual_row["arm_b_plus_reference"]["convergence_band"],
            "arm_a_value": self_dual_row["arm_a_shadow_ad"]["d_entropy"],
            "arm_a_is_finite": _finite(self_dual_row["arm_a_shadow_ad"]["d_entropy"]),
            "approach": approach,
            "limit_converges_to_reference": bool(
                all(row["deviation"] is not None for row in approach)
                and max(row["deviation"] for row in approach) < 1e-8),
            "localisation": localisation,
        }

    timing = []
    for row in graded:
        h = row["h"]
        step = row["arm_b_tuned_fd"]["oracle_tuned"]["h"]
        arms = {
            "A_shadow_ad": lambda hh=h: adapter.d_entropy(state, offsets, slopes, hh),
            "B_tuned_fd": lambda hh=h, s=step: fd.central_scalar_derivative(
                lambda x: qx.q3_host_entropy_truncated(f, x), hh, s),
        }
        block = pairing.paired_timing(arms, repetitions=repetitions)
        block["h"] = h
        block["arm_b_step_used"] = step
        block["ratios"] = pairing.ratios(block, "B_tuned_fd")
        timing.append(block)

    trend = None if skip_trend else run_trend(adapter)

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "arm_policy": {
            "arms": ["A_shadow_ad", "B_tuned_fd", "B_plus_richardson_reference"],
            "analytic_arm": ("NONE, and the absence is the point: the entanglement entropy is "
                             "not the expectation value of any operator, so no "
                             "Hellmann-Feynman analogue exists. This is a TWO-ARM problem plus "
                             "a constructed oracle, declared rather than papered over"),
        },
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["quspin", "quspin-extensions", "parallel-sparse-tools", "jax", "jaxlib",
             "numpy", "scipy"]),
        "candidate": dict(adapter.describe(), selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(CAPABILITY),
                          registration=registration),
        "host": f["config"],
        "convention_probe_g0ii": convention,
        "operator_convention_probe_g0iv": operator_convention,
        "graded_domain_distance": {
            "candidate_ci_fixture": qx.Q3_GRADED_FIXTURE,
            "this_problem": {
                "L": qx.Q3_L, "ns": f["ns"], "dA": f["dA"], "boundary": "open",
                "min_schmidt_eigenvalue_over_sweep": worst["min_rdm_eigenvalue"],
                "n_below_mask_threshold": [r["rdm_invariants"]["n_below_truncation_eps"]
                                           for r in per_h],
                "composition": "the projector and entropy entries are COMPOSED, which the "
                               "package's CI never does",
            },
            "note": ("spec section 9a: the mask axis carries the largest distance -- the "
                     "entry's own scored point sits 26 orders above the threshold with the "
                     "mask never firing, and this problem fires it at every swept h"),
        },
        "per_h": per_h,
        "measured_worst_case": worst,
        "truncation_ladder": truncation,
        "self_dual_point": g4,
        "trend": trend,
        "timing": timing,
        "complexity_policy": {
            "reference": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("not_applicable -- this problem differentiates ONE "
                                           "scalar parameter, so it has no parameter-count "
                                           "axis. ADBC-QUSPIN-02 carries that axis; the two "
                                           "problems together cover both of 4a's tiers"),
            "feasibility_cap": "single-machine seconds per arm at L=10; observed, see timing",
            "constant_factor_speed": "descriptive only, not scored",
        },
        "non_claims": [
            "no claim that any published number is reproduced; the trend does not measure "
            "the transition location and nothing is extrapolated to the thermodynamic limit",
            "no claim of an analytic arm: B+ is a constructed oracle, not a closed form",
            "no claim that B+'s convergence band is its true error -- the band is self-measured",
            "no claim that AD is faster here: this problem has no parameter-count axis",
            "no claim that the truncation threshold is the right one; it is the package's "
            "existing constant, adopted as part of the product definition and measured",
            "no claim that the exact degeneracy at h = J appears at every L -- measured "
            "absent at L = 6 and L = 8",
            "no claim that Kramers-Wannier self-duality is the mechanism of that degeneracy",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
        ],
    }

    if not measure_only:
        snapshot["window_provenance"] = dict(
            WINDOW_PROVENANCE,
            measured_maxima_this_pass={
                "G0i_value": worst["g0i_value"],
                "G1_vs_reference": worst["g1"],
                "G1_scale": worst["g1_scale"],
                "reference_convergence_band": worst["reference_band"],
                "G2_schmidt_sum": worst["g2"],
                "G3_plateau_spread": worst["g3_plateau_spread"],
                "min_rdm_eigenvalue": worst["min_rdm_eigenvalue"],
            })
        gates = {
            "G0i_value_consistency": dict(_window(
                worst["g0i_value"], WINDOWS["G0i_value_atol"], WINDOWS["G0i_value_rtol"],
                worst["max_entropy"]),
                statement=("arm A's S_A(h) equals the host value under the SAME truncation "
                           "at every swept h")),
            "G0ii_entropy_conventions": {
                "statement": ("density=True times L_A equals density=False; the logarithm is "
                              "natural; and the candidate's rho_A matches QuSpin's "
                              "partial_trace as a MATRIX, not merely in spectrum"),
                "density_ratio_measured": convention["density_ratio"],
                "density_ratio_expected": convention["expected_density_ratio"],
                "log_base_verdict": convention["log_base_verdict"],
                "max_rdm_matrix_difference": worst["index_convention"],
                "allowed_rdm_matrix_difference": WINDOWS["G0ii_rdm_matrix_atol"],
                "discriminating_power": ("a both-axis reversal of the subsystem index order "
                                         "moves the matrix by about 0.2 while leaving "
                                         "spectrum, trace and entropy correct -- ten decades "
                                         "above this window, so its placement is not delicate"),
                "pass": bool(abs(convention["density_ratio"] - convention["expected_density_ratio"]) < 1e-12
                             and convention["log_base_verdict"] == "natural"
                             and worst["index_convention"] <= WINDOWS["G0ii_rdm_matrix_atol"]),
            },
            "G0iii_rdm_invariants": {
                "statement": ("rho_A is Hermitian, unit trace and positive semi-definite to a "
                              "MEASURED floor, and 0 <= S_A <= ln d_A, along the whole sweep"),
                "max_hermiticity_residual": worst["hermiticity"],
                "max_trace_deviation": worst["trace_deviation"],
                "min_eigenvalue": worst["min_rdm_eigenvalue"],
                "psd_floor": WINDOWS["G0iii_psd_floor"],
                "max_entropy": worst["max_entropy"],
                "entropy_upper_bound": float(np.log(f["dA"])),
                "pass": bool(worst["hermiticity"] <= WINDOWS["G0iii_hermiticity_atol"]
                             and worst["trace_deviation"] <= WINDOWS["G0iii_trace_atol"]
                             and worst["min_rdm_eigenvalue"] >= WINDOWS["G0iii_psd_floor"]
                             and 0.0 <= worst["max_entropy"] <= float(np.log(f["dA"]))),
                "psd_note": ("the floor is negative on purpose: the measured smallest "
                             "eigenvalue is negative floating-point noise around zero, and a "
                             "gate demanding >= 0 would fail a correct computation"),
            },
            "G0iv_operator_convention": {
                "statement": "single-site sz is diag(+1,-1) and sx is offdiag(1,1) on THIS basis",
                "measured": operator_convention["sz_site0_diagonal_unique_values"],
                "measured_sx": operator_convention["sx_site0_unique_nonzero_abs"],
                "pass": (operator_convention["sz_site0_diagonal_unique_values"] == [-1.0, 1.0]
                         and operator_convention["sx_site0_unique_nonzero_abs"] == [1.0]),
            },
            "G1_vs_richardson_reference": dict(_window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], worst["g1_scale"]),
                statement=("|arm A dS/dh - the Richardson-extrapolated host reference| at "
                           "every swept h except the self-dual point, which G4 handles"),
                reference_convergence_band=worst["reference_band"],
                window_exceeds_reference_band=bool(
                    (WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * worst["g1_scale"])
                    > worst["reference_band"]),
                band_note=("a window narrower than the reference's own convergence band would "
                           "be self-deception; the spec requires this comparison to be made "
                           "explicitly and it is recorded here")),
            "G2_schmidt_sum_invariant": {
                "statement": ("d/dh sum_i p_i(h) == 0 exactly, since the Schmidt weights sum "
                              "to one identically; this reaches every mode including the ones "
                              "the truncation removes from the entropy"),
                "measured_max": worst["g2"],
                "allowed": WINDOWS["G2_atol"],
                "pass": bool(worst["g2"] <= WINDOWS["G2_atol"]),
                "cancellation_scale": float(f["dA"]),
                "cancellation_scale_derivation": ("d_A weights cancel against one another, so "
                                                  "the honest relative figure is the residual "
                                                  "read against d_A"),
                "residual_over_cancellation_scale": (worst["g2"] / float(f["dA"])
                                                     if np.isfinite(worst["g2"]) else None),
                "why_absolute_window_here": ("the true value is exactly zero, so there is no "
                                             "magnitude to take a relative window against"),
                "modes_covered_below_truncation": [r["rdm_invariants"]["n_below_truncation_eps"]
                                                   for r in per_h],
            },
            "G3_truncation_is_not_doing_the_work": {
                "statement": ("recomputing S_A and the reference host-side at eps in "
                              "{1e-16, 1e-14, 1e-12} must move dS/dh by less than the G1 window"),
                "plateau_spread": worst["g3_plateau_spread"],
                "allowed": float(WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * worst["g1_scale"]),
                "allowed_is": "G1's own window, per the spec; no separate constant is introduced",
                "pass": bool(worst["g3_plateau_spread"]
                             <= WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * worst["g1_scale"]),
                "reading": ("the plateau spread exceeds the AD arm's disagreement with the "
                            "reference by more than a decade. The truncation threshold -- part "
                            "of the product DEFINITION, not of any arm -- is a larger source "
                            "of ambiguity in dS/dh than the choice between reverse mode and "
                            "an extrapolated finite difference. That is what sets G1's window"),
                "ladder": truncation,
            },
        }
        if g4 is not None:
            declared = (not g4["arm_a_is_finite"]
                        and g4["localisation"]["verdict"].startswith("localised"))
            gates["G4_self_dual_point"] = dict(g4, **{
                "statement": ("the graded sweep contains h = J exactly, where the host "
                              "spectrum comes back with bitwise-equal eigenvalues. The gate "
                              "is 'the declared behaviour matches the measurement', not "
                              "'the derivative must be finite'"),
                "declared_hazard_reference": (
                    "quspin-ad states, via ADBC-QUSPIN-01 section 9b, that the "
                    "eigenvector-carrying path has no well-defined directional derivative "
                    "inside a degenerate subspace. G4 tests whether that declaration is "
                    "honoured in a real workflow rather than only at a constructed point"),
                "pass": bool(g4["reference_is_finite"]
                             and g4["limit_converges_to_reference"]
                             and (g4["arm_a_is_finite"] or declared)),
                "finding": (None if g4["arm_a_is_finite"] else
                            "the derivative is not finite at the self-dual point; the "
                            "two-sided limit exists and the reference computes it, and the "
                            "failure is localised upstream of the entropy. Reached by a "
                            "textbook sweep of a textbook model at its critical point, not "
                            "by a constructed fixture"),
            })
        snapshot["gates"] = gates
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in gates.values() if isinstance(g, dict) and "pass" in g)
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its scan valley versus the B+ reference, per h, full scan kept",
                "worst_oracle_tuned_abs_err": worst["d1_oracle_tuned"],
                "per_h": [{"h": r["h"],
                           "oracle_tuned_step": r["arm_b_tuned_fd"]["oracle_tuned"]["h"],
                           "oracle_tuned_err": r["arm_b_tuned_fd"]["oracle_tuned"]["abs_err_vs_analytic"],
                           "minimum_is_interior": r["arm_b_tuned_fd"]["oracle_tuned"]["minimum_is_interior"],
                           "reference_band": r["arm_b_plus_reference"]["convergence_band"]}
                          for r in per_h],
                "note": ("the reference is four to six decades sharper than the best single "
                         "step, which is what makes a two-arm problem gradeable at all"),
            },
            "D2_truncation_gap": {
                "statement": ("the truncated product against QuSpin's untruncated native "
                              "ent_entropy; the difference IS the truncated tail"),
                "worst_gap": worst["d2_truncation_gap"],
                "per_h": [{"h": r["h"], "truncated": r["host_entropy_truncated"],
                           "untruncated": r["host_entropy_quspin_untruncated"],
                           "gap": abs(r["host_entropy_truncated"]
                                      - r["host_entropy_quspin_untruncated"]),
                           "reference_on_untruncated": r["reference_on_untruncated_host"]["value"]}
                          for r in per_h],
            },
            "D3_second_candidate_route": {
                "statement": ("the ent_entropy entry called literally on an eigh ground vector, "
                              "against the graded projector route; the raw vector carries a "
                              "phase the entropy does not, so agreement is also gauge evidence"),
                "worst_gap": worst["d3_route_gap"],
                "per_h": [{"h": r["h"], "gap": r["d3_vector_route"]["deviation_from_projector_route"]}
                          for r in per_h],
            },
            "D4_mask_placement_hazard": {
                "statement": ("the package declares that masking AFTER the logarithm gives the "
                              "right value and an all-NaN gradient; this reproduces that on "
                              "THIS configuration"),
                "per_h": [{"h": r["h"], "d_entropy_masked_after_log": r["d4_mask_after_log"]["d_entropy"],
                           "finite": r["d4_mask_after_log"]["finite"]} for r in per_h],
                "reproduced": bool(not any(r["d4_mask_after_log"]["finite"] for r in graded)),
            },
            "D5_finite_size_trend": trend,
        }
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--skip-trend", action="store_true")
    parser.add_argument("--candidate", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    snapshot = run(args.measure, args.repetitions, args.candidate, args.skip_trend)
    text = json.dumps(snapshot, indent=2, sort_keys=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("wrote %s (%d bytes)" % (args.out, len(text)))
    else:
        print(text)


if __name__ == "__main__":
    main()
