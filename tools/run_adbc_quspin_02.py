"""Three-arm driver for ADBC-QUSPIN-02. Writes one frozen snapshot.

    python tools/run_adbc_quspin_02.py --measure          # pass 1, no verdicts
    python tools/run_adbc_quspin_02.py --out <path.json>  # pass 2, graded

WHY TWO PASSES, AND WHY THE FIRST ONE REFUSES TO GRADE

Charter section 5 forbids an unmeasured constant from entering a claim, and the
spec freezes the FORM of every gate while leaving its window to be appended after
measurement. A runner shipping with windows already in it would be asserting those
numbers, so `--measure` runs every arm and reports the deviations with no verdict.
The windows below are filled from that run, appended to the spec with their date,
and only then does a graded pass mean anything.

WHAT IS TIMED AND WHAT IS NOT

`prepare` on every arm runs once, outside every timed region. The scaling sweep
(gate G3) times a full gradient and a single value evaluation at each P, and the
GRADED quantity is their RATIO: a P-slice trajectory is itself O(P), so raw
seconds grow with P for every arm including reverse mode, and the only reading of
"gradient cost must not grow with the parameter count" that has content is the one
normalised by a function evaluation.

HOW THE CANDIDATE IS REACHED

By capability name through `adapters/registry`, exactly like the ADBC-QUSPIN-01
driver. This problem's capability and its adapter live in package-scoped files of
their own (`adapters/capabilities_quspin_control_entropy.py`,
`adapters/candidates/quspin_ad_control_entropy.py`), and `_ensure_registered()`
wires them up at startup -- the house convention, so that a problem agent never
edits the shared registry module. The snapshot records which registration path was
actually taken.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from adapters import registry                                    # noqa: E402
from adapters.candidates.quspin_ad_control_entropy import (      # noqa: E402
    QuspinAdPulseControlAdapter)
from adapters.capabilities_quspin_control_entropy import (       # noqa: E402
    PULSE_CONTROL_CAPABILITY)
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import quspin_fixture_ext as qx            # noqa: E402

CAPABILITY = PULSE_CONTROL_CAPABILITY
PROBLEM_ID = "ADBC-QUSPIN-02"
SPEC = "docs/problems/adbc-quspin-02.md"


def _ensure_registered():
    """Register this problem's capability at startup. Returns the provenance recorded.

    The house convention is for a driver to call `registry.register()` so a problem
    agent never edits the shared registry module. This problem's two rows were ALSO
    written directly into `adapters/registry.py` by the integrator, in parallel with
    `register()` being added -- both landed the same day. `register()` compares
    factory IDENTITY and is deliberately non-clobbering, so an unconditional call
    here would raise against the integrator's row rather than being a no-op.

    What the driver actually needs is the INVARIANT that the capability resolves to
    this candidate, so that is what is checked. Once the two quspin rows are removed
    from `registry.py` the check is vacuously true and the call below becomes the
    only registration path, matching the other four packages.
    """
    already = "quspin-ad" in registry.available(CAPABILITY)
    if not already:
        registry.register(CAPABILITY, "quspin-ad", QuspinAdPulseControlAdapter)
    return {
        "path": ("pre-registered in adapters/registry.py by the integrator"
                 if already else "adapters.registry.register(), called by this driver"),
        "capability": CAPABILITY,
        "candidate": "quspin-ad",
        "adapter_module": "adapters.candidates.quspin_ad_control_entropy",
        "adapter_class": "QuspinAdPulseControlAdapter",
        "capability_protocol_module": "adapters.capabilities_quspin_control_entropy",
        "note": ("an earlier revision of this driver loaded the adapter from a path given "
                 "on the command line, as a stopgap while adapters/ was read-only for the "
                 "problem agent; that stopgap is gone, and the frozen snapshots it produced "
                 "record a sha256 equal to the file now in the repository"),
    }


#: Frozen 2026-08-16 from the --measure pass on this machine; the same numbers are
#: appended to the spec under that date. Each is the measured worst case, rounded UP
#: and then given the margin recorded in `WINDOW_PROVENANCE`.
WINDOWS = {
    "G0i_value_atol": 1e-13,
    "G0i_value_rtol": 1e-11,
    "G0iii_norm_atol": 1e-13,
    "G1_atol": 1e-16,
    "G1_rtol": 1e-9,
    "G2_atol": 1e-16,
    "G2_rtol": 1e-9,
    "G3_ad_exponent_max": 0.35,
    "G3_fd_exponent_min": 0.80,
    "G3_separation_min": 0.45,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_quspin_02.py --measure, this machine, this env digest",
    "form": ("G0(i), G1 and G2 are atol + rtol*scale. G1's scale is the infinity norm of "
             "arm C's gradient at that control point, which moves by orders across the four "
             "points -- an absolute-only window would be a category error on that axis. G3 "
             "is not a tolerance at all: it is a pair of bounds on a fitted log-log slope, "
             "plus a required separation between them, and it is the one SCORED scaling "
             "statement in this problem per construction-task section 4a."),
    "measured_maxima_this_pass": {},
    "margins_over_measured": {
        "G0i_value": "allowed 1.0e-11 against measured 7.0e-13, about 14x",
        "G0iii_norm": "allowed 1e-13 against measured 2.4e-15, about 41x",
        "G1": ("allowed 4.4e-11 at the largest gradient scale against measured 6.2e-12, about "
               "7x. The window sits three decades above the measured 2.8e-15 "
               "implementation-independence floor ON PURPOSE, and the gate block's "
               "`attribution` field says why: the candidate's matrix exponential, not its "
               "differentiation, is what puts the disagreement there"),
        "G2": "allowed 3.5e-11 at u_deg's gradient scale against measured 2.8e-12, about 12x",
        "G3": ("AD normalised exponent measured 0.165 and 0.118 at the two sizes against a "
               "0.35 ceiling; FD measured 1.019 and 0.993 against a 0.80 floor; separation "
               "measured 0.854 and 0.875 against a 0.45 requirement. The bounds are tripwires "
               "for a future implementation drifting toward the wrong asymptotics, not a fit "
               "to this run"),
    },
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
        "frozen_body_note": ("hash of the spec above its first dated append block; the "
                             "append blocks carry windows measured by runs like this one, "
                             "so only the frozen body is a stable join key"),
        "status": "frozen_v0",
    }


def _window(measured, atol, rtol, scale):
    allowed = atol + rtol * abs(scale)
    return {"measured_abs_deviation": float(measured), "allowed": float(allowed),
            "atol": atol, "rtol": rtol, "scale": float(abs(scale)),
            "pass": bool(measured <= allowed)}


def _resolve_candidate(explicit):
    """Which candidate to grade. Charter section 3's neutrality clause, made operational.

    The problem is defined on host quantities and reaches a package only by CAPABILITY
    name, so which package answers is a runtime choice the problem does not know. With
    one candidate registered this resolves to it and says so in the snapshot; with two
    it REFUSES to pick, because silently grading one of them would put a name on a
    frozen snapshot that nobody chose.
    """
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


def _fit_exponent(xs, ys):
    """Least-squares log-log slope. Returns None rather than a plausible number
    if any sample is non-positive, because a silently-dropped point would change
    what the exponent is a fit of."""
    xs = np.asarray(xs, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    if np.any(xs <= 0) or np.any(ys <= 0) or xs.size < 3:
        return None
    slope, _ = np.polyfit(np.log(xs), np.log(ys), 1)
    return float(slope)


def _best_of(callable_, repeats=3):
    """Minimum wall time over a few runs. Used ONLY inside the scaling sweep, where
    the graded quantity is a fitted slope: the minimum is the least
    contention-contaminated estimator of the machine's cost, and the paired
    interleaved timing in `pairing` remains the reported speed measurement."""
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        callable_()
        best = min(best, time.perf_counter() - start)
    return best


def run_scaling(adapter, measure_only, repeats):
    """Gate G3. Cost against the number of time slices, at two system sizes."""
    blocks = []
    for L in qx.Q2_SCALING_SIZES:
        f = qx.q2_build(L)
        state = adapter.prepare(f["h0"], f["hc"], f["init"], f["target"])
        rows = []
        for P in qx.Q2_P_SWEEP:
            dt = qx.Q2_T / P
            u = qx.q2_control_modulated(P)
            adapter.gradient(state, u, dt)                        # warm
            qx.q2_infidelity_dense(f, u, dt)
            qx.q2_grad_exact(f, u, dt)

            t_value = _best_of(lambda: qx.q2_infidelity_dense(f, u, dt), repeats)
            t_ad = _best_of(lambda: adapter.gradient(state, u, dt), repeats)
            t_grape = _best_of(lambda: qx.q2_grad_exact(f, u, dt), repeats)

            # The FD arm's cost is 2P value evaluations by construction. Timing a
            # subset and scaling is not an estimate of something unknown: the loop
            # body is identical per component, and the full P is timed wherever it
            # is cheap enough. The subset size is recorded either way.
            n_probe = min(P, 16)
            start = time.perf_counter()
            for i in range(n_probe):
                up, um = u.copy(), u.copy()
                up[i] += 1e-5
                um[i] -= 1e-5
                qx.q2_infidelity_dense(f, up, dt)
                qx.q2_infidelity_dense(f, um, dt)
            t_fd = (time.perf_counter() - start) * P / n_probe

            rows.append({
                "P": int(P), "dt": float(dt),
                "t_one_value_seconds": t_value,
                "t_gradient_seconds": {"A_shadow_ad": t_ad, "B_tuned_fd": t_fd,
                                       "C_exact_grape": t_grape},
                "normalised_cost": {"A_shadow_ad": t_ad / t_value,
                                    "B_tuned_fd": t_fd / t_value,
                                    "C_exact_grape": t_grape / t_value},
                "fd_components_timed": int(n_probe),
                "fd_components_total": int(P),
            })

        ps = [r["P"] for r in rows]
        blocks.append({
            "L": L, "ns": f["ns"],
            "control": "u_mod (modulated pi-pulse, closed form, defined for every P)",
            "rows": rows,
            "raw_exponents": {
                "one_value": _fit_exponent(ps, [r["t_one_value_seconds"] for r in rows]),
                "A_shadow_ad": _fit_exponent(ps, [r["t_gradient_seconds"]["A_shadow_ad"] for r in rows]),
                "B_tuned_fd": _fit_exponent(ps, [r["t_gradient_seconds"]["B_tuned_fd"] for r in rows]),
                "C_exact_grape": _fit_exponent(ps, [r["t_gradient_seconds"]["C_exact_grape"] for r in rows]),
            },
            "normalised_exponents": {
                "A_shadow_ad": _fit_exponent(ps, [r["normalised_cost"]["A_shadow_ad"] for r in rows]),
                "B_tuned_fd": _fit_exponent(ps, [r["normalised_cost"]["B_tuned_fd"] for r in rows]),
                "C_exact_grape": _fit_exponent(ps, [r["normalised_cost"]["C_exact_grape"] for r in rows]),
            },
            "reading": ("the normalised exponent is the scored one: reverse mode should be "
                        "flat (a bounded multiple of one function evaluation) while finite "
                        "differences must pay 2P evaluations and therefore rise with slope 1"),
        })
    return blocks


def run(measure_only: bool, repetitions: int, candidate=None,
        scaling_repeats=3, skip_scaling=False):
    registration = _ensure_registered()
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)
    f = qx.q2_build(qx.Q2_L)
    state = adapter.prepare(f["h0"], f["hc"], f["init"], f["target"])   # outside timing
    P = qx.Q2_P
    dt = qx.Q2_T / P
    controls = qx.q2_frozen_controls(f, P)

    per_control = []
    for label in ("u_pi", "u_mod", "u_grape", "u_deg"):
        u = np.asarray(controls[label]["u"], dtype=np.float64)

        arm_c = qx.q2_grad_exact(f, u, dt)                     # analytic, exact
        arm_c_naive = qx.q2_grad_exact(f, u, dt, form="divided_difference")
        arm_a = adapter.gradient(state, u, dt)
        arm_a_value = adapter.infidelity(state, u, dt)
        host_value = qx.q2_infidelity_host(f, u, dt)
        first_order = qx.q2_grad_grape_first_order(f, u, dt)

        scan = fd.scan(
            lambda step, uu=u: fd.central_gradient(
                lambda v: qx.q2_infidelity_host(f, v, dt), uu, step),
            arm_c)

        finite_a = bool(np.all(np.isfinite(arm_a)))
        finite_c = bool(np.all(np.isfinite(arm_c)))
        per_control.append({
            "label": label,
            "provenance": controls[label]["generated_by"],
            "u": u.tolist(),
            "P": int(P), "dt": float(dt),
            "arm_a_shadow_ad": {"infidelity": arm_a_value, "gradient": arm_a.tolist(),
                                "all_finite": finite_a},
            "arm_b_tuned_fd": scan,
            "arm_c_exact_grape": {"gradient": arm_c.tolist(), "all_finite": finite_c,
                                  "inf_norm": float(np.abs(arm_c).max()),
                                  "evaluation_form": "half_angle (sinc); no cancellation, no branch"},
            "d5_divided_difference_form": {
                "max_abs_deviation_from_half_angle": float(np.abs(arm_c_naive - arm_c).max()),
                "relative_to_gradient_scale": float(
                    np.abs(arm_c_naive - arm_c).max() / max(np.abs(arm_c).max(), 1e-300)),
                "all_finite": bool(np.all(np.isfinite(arm_c_naive))),
                "meaning": ("the SAME exact formula evaluated as a divided difference with a "
                            "hand-patched confluent branch; the deviation is cancellation "
                            "loss near small level gaps, not a different derivative"),
            },
            "host_infidelity_krylov": host_value,
            "host_infidelity_ode": qx.q2_infidelity_host_ode(f, u, dt),
            "host_infidelity_dense": qx.q2_infidelity_dense(f, u, dt),
            "g0i_value_deviation_a_vs_host": abs(arm_a_value - host_value),
            "g1_deviation_a_vs_c": float(np.abs(arm_a - arm_c).max()) if finite_a and finite_c else None,
            "d2_first_order_grape": {
                "gradient": first_order.tolist(),
                "max_abs_deviation_from_exact": float(np.abs(first_order - arm_c).max()),
                "relative_to_gradient_scale": float(
                    np.abs(first_order - arm_c).max() / max(np.abs(arm_c).max(), 1e-300)),
                "meaning": ("the textbook small-dt GRAPE formula against the exact spectral "
                            "one; this is what AD replaces, and it is an APPROXIMATION"),
            },
            "trajectory": qx.q2_trajectory_probe(f, u, dt),
            "slice_degeneracy": qx.q2_slice_degeneracy(f, u, dt),
            "chain_conditioning": qx.q2_chain_conditioning(f, u, dt),
        })

    by_label = {row["label"]: row for row in per_control}
    deg = by_label["u_deg"]

    worst = {
        "g0i_value": max(r["g0i_value_deviation_a_vs_host"] for r in per_control),
        "g0iii_norm": max(r["trajectory"]["max_norm_deviation_from_one"] for r in per_control),
        "g1": max((r["g1_deviation_a_vs_c"] for r in per_control
                   if r["g1_deviation_a_vs_c"] is not None), default=float("nan")),
        "g1_scale": max(r["arm_c_exact_grape"]["inf_norm"] for r in per_control),
        "d1_oracle_tuned": max(r["arm_b_tuned_fd"]["oracle_tuned"]["abs_err_vs_analytic"]
                               for r in per_control),
        "d2_first_order": max(r["d2_first_order_grape"]["max_abs_deviation_from_exact"]
                              for r in per_control),
        "d3_krylov_vs_ode": max(abs(r["host_infidelity_krylov"] - r["host_infidelity_ode"])
                                for r in per_control),
        "d3_krylov_vs_dense": max(abs(r["host_infidelity_krylov"] - r["host_infidelity_dense"])
                                  for r in per_control),
        "d5_divided_difference": max(r["d5_divided_difference_form"]["max_abs_deviation_from_half_angle"]
                                     for r in per_control),
        "implementation_independence_floor": max(
            r["chain_conditioning"]["analytic_gradient_difference_between_routes"]
            for r in per_control),
        "implementation_independence_floor_relative": max(
            r["chain_conditioning"]["analytic_gradient_relative_difference"]
            for r in per_control),
        "max_chain_amplification": max(r["chain_conditioning"]["amplification_factor"]
                                       for r in per_control),
    }

    timing = []
    for row in per_control:
        u = np.asarray(row["u"], dtype=np.float64)
        step = row["arm_b_tuned_fd"]["oracle_tuned"]["h"]
        arms = {
            "A_shadow_ad": lambda uu=u: adapter.gradient(state, uu, dt),
            "B_tuned_fd": lambda uu=u, s=step: fd.central_gradient(
                lambda v: qx.q2_infidelity_host(f, v, dt), uu, s),
            "C_exact_grape": lambda uu=u: qx.q2_grad_exact(f, uu, dt),
        }
        block = pairing.paired_timing(arms, repetitions=repetitions)
        block["control"] = row["label"]
        block["arm_b_step_used"] = step
        block["ratios"] = pairing.ratios(block, "C_exact_grape")
        timing.append(block)

    scaling = None if skip_scaling else run_scaling(adapter, measure_only, scaling_repeats)

    snapshot = {
        "problem_id": PROBLEM_ID,
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "complexity_contract": "MatrixLab:docs/contracts/AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
        "snapshot_policy": "charter section 5: results are append-only; this file is never edited",
        "grading_mode": "measure_only_no_verdicts" if measure_only else "graded",
        "fingerprint": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "named_versions": machine.versions(
            ["quspin", "quspin-extensions", "parallel-sparse-tools", "jax", "jaxlib",
             "numpy", "scipy"]),
        "candidate": dict(adapter.describe(), selected_because=how_chosen,
                          candidates_registered_for_capability=registry.available(CAPABILITY),
                          registration=registration),
        "host": f["config"],
        "host_measured_facts": {
            "basis_labels": f["basis_labels"],
            "drift_max_offdiagonal_abs": f["drift_max_offdiagonal_abs"],
            "drift_distinct_diagonal_values": f["drift_distinct_diagonal_values"],
            "note": ("the drift being exactly diagonal is what makes the u=0 slice of the "
                     "u_deg control point exactly degenerate, which is gate G2's whole point"),
        },
        "convention_probe_g0ii": qx.single_site_probe(f["basis"], qx.Q2_DTYPE),
        "graded_domain_distance": {
            "candidate_ci_fixture": qx.Q2_GRADED_FIXTURE,
            "this_problem": {
                "L": qx.Q2_L, "ns": f["ns"],
                "differentiated_wrt": "the CONTROL VECTOR u, through the second argument "
                                      "of the entry (its h_matrix), which the entry's CI "
                                      "holds constant",
                "composition_depth": int(P),
                "n_differentiated_parameters": int(P),
                "spectrum": "exactly degenerate on the u=0 slice of u_deg; measured per slice",
            },
            "note": ("spec section 9a: the differentiation variable itself is the largest "
                     "distance -- this path is never exercised by the entry's own CI"),
        },
        "frozen_controls": {label: {"provenance": controls[label]["generated_by"],
                                    "u": np.asarray(controls[label]["u"]).tolist()}
                            for label in controls},
        "per_control": per_control,
        "measured_worst_case": worst,
        "scaling": scaling,
        "timing": timing,
        "complexity_policy": {
            "reference": "AD_PACKAGE_CONSTRUCTION_TASK_V0.md section 4a",
            "scoreable_scaling_exponent": ("APPLICABLE and scored here: the parameter-count "
                                           "axis is P, and gate G3 fits the log-log slope of "
                                           "gradient cost normalised by one value evaluation"),
            "feasibility_cap": "single-machine seconds per arm at the graded P; observed, see timing",
            "constant_factor_speed": "descriptive only, not scored",
        },
        "non_claims": [
            "no claim that any published number is reproduced; arm C is derived and "
            "implemented here, and is checked by G1/G2 and the FD scan rather than by literature",
            "no claim that these speed RATIOS extrapolate to other L, other P or other "
            "hardware; only the scaling exponent is scored",
            "no claim that AD is immune to every degeneracy: the result is limited to the "
            "dense matrix-exponential route (spec section 9b)",
            "no claim that the first-order GRAPE formula is inadequate in general; D2 "
            "reports its deviation at THIS dt range only",
            "no claim that this control problem corresponds to any real device",
            "no claim that the LKM node IDs are verified or that a WTN edge exists",
        ],
    }

    if not measure_only:
        scale = worst["g1_scale"]
        snapshot["window_provenance"] = dict(
            WINDOW_PROVENANCE,
            measured_maxima_this_pass={
                "G0i_value_consistency": worst["g0i_value"],
                "G0iii_norm_deviation": worst["g0iii_norm"],
                "G1_ad_vs_exact_grape": worst["g1"],
                "G1_gradient_scale": worst["g1_scale"],
                "G2_at_u_deg": deg["g1_deviation_a_vs_c"],
                "D2_first_order_grape_error": worst["d2_first_order"],
            })
        gates = {
            "G0i_value_consistency": dict(_window(
                worst["g0i_value"], WINDOWS["G0i_value_atol"], WINDOWS["G0i_value_rtol"],
                max(abs(r["host_infidelity_krylov"]) for r in per_control)),
                statement="arm A's infidelity equals the host Krylov chain's at every control point"),
            "G0ii_operator_convention": {
                "statement": "single-site sz is diag(+1,-1) and sx is offdiag(1,1) on THIS basis",
                "measured": snapshot["convention_probe_g0ii"]["sz_site0_diagonal_unique_values"],
                "measured_sx": snapshot["convention_probe_g0ii"]["sx_site0_unique_nonzero_abs"],
                "pass": (snapshot["convention_probe_g0ii"]["sz_site0_diagonal_unique_values"] == [-1.0, 1.0]
                         and snapshot["convention_probe_g0ii"]["sx_site0_unique_nonzero_abs"] == [1.0]),
            },
            "G0iii_unitarity": {
                "statement": ("the propagated state norm is conserved along the whole "
                              "trajectory and the infidelity lies in [0,1]"),
                "max_norm_deviation": worst["g0iii_norm"],
                "allowed": WINDOWS["G0iii_norm_atol"],
                "all_infidelities_in_unit_interval": all(
                    r["trajectory"]["infidelity_in_unit_interval"] for r in per_control),
                "pass": bool(worst["g0iii_norm"] <= WINDOWS["G0iii_norm_atol"]
                             and all(r["trajectory"]["infidelity_in_unit_interval"]
                                     for r in per_control)),
            },
            "G0iv_basis_labels": {
                "statement": ("|init> and |target> carry basis integers Ns-1 and 0; measured "
                              "from basis.states rather than inferred from the ordering convention"),
                "measured": f["basis_labels"],
                "pass": bool(f["basis_labels"]["init_integer"] == f["basis_labels"]["expected_init_integer"]
                             and f["basis_labels"]["target_integer"] == f["basis_labels"]["expected_target_integer"]),
            },
            "G1_ad_vs_exact_grape": dict(_window(
                worst["g1"], WINDOWS["G1_atol"], WINDOWS["G1_rtol"], scale),
                statement=("max |arm A - arm C| over all P components at every control point; "
                           "the spectral formula for d/du expm is an identity, so this gate "
                           "is against truth -- but its FLOOR is set by the chain, not by "
                           "either rule, and the window is declared against that floor"),
                implementation_independence_floor=worst["implementation_independence_floor"],
                implementation_independence_floor_relative=worst[
                    "implementation_independence_floor_relative"],
                max_chain_amplification=worst["max_chain_amplification"],
                floor_derivation=(
                    "two host-side propagator routes (dense Pade and eigendecomposition), no "
                    "candidate involved, differ by this much in arm C's own gradient. Any two "
                    "independent implementations of this chain are limited by it, so a window "
                    "below it would be grading floating-point weather"),
                window_exceeds_floor=bool(
                    (WINDOWS["G1_atol"] + WINDOWS["G1_rtol"] * abs(scale))
                    >= worst["implementation_independence_floor"]),
                attribution={
                    "host_route_vs_host_route_gradient": worst["implementation_independence_floor"],
                    "candidate_vs_host_value": worst["g0i_value"],
                    "candidate_vs_host_gradient": worst["g1"],
                    "reading": (
                        "two host propagator routes agree to the first number in arm C's own "
                        "gradient, so the chain is well conditioned and the floor is NOT the "
                        "problem. The candidate's VALUE already differs from the host by the "
                        "second number, and its GRADIENT by the third -- the same order. The "
                        "gradient disagreement is therefore inherited from the candidate's "
                        "matrix exponential, not introduced by differentiating it. That is a "
                        "statement about the AD framework's expm, not about reverse mode, and "
                        "it is the reason G1's window sits three decades above the "
                        "implementation-independence floor"),
                }),
            "G2_confluent_branch": {
                "statement": ("at u_deg one slice sits at u = 0 exactly, where H_p is the "
                              "diagonal drift and its spectrum is exactly degenerate; arm C "
                              "must take the confluent branch of its divided difference and "
                              "arm A must not need to"),
                "n_slices_with_exact_degeneracy": deg["slice_degeneracy"]["n_slices_with_exact_degeneracy"],
                "max_bitwise_equal_pairs_in_a_slice": deg["slice_degeneracy"]["max_bitwise_equal_pairs"],
                "min_gap_over_slices": deg["slice_degeneracy"]["min_gap_over_slices"],
                "agreement": dict(_window(
                    deg["g1_deviation_a_vs_c"] if deg["g1_deviation_a_vs_c"] is not None else float("inf"),
                    WINDOWS["G2_atol"], WINDOWS["G2_rtol"],
                    deg["arm_c_exact_grape"]["inf_norm"])),
                "arm_a_all_finite": deg["arm_a_shadow_ad"]["all_finite"],
                "arm_c_all_finite": deg["arm_c_exact_grape"]["all_finite"],
                "pass": bool(deg["arm_a_shadow_ad"]["all_finite"]
                             and deg["arm_c_exact_grape"]["all_finite"]
                             and deg["g1_deviation_a_vs_c"] is not None
                             and deg["g1_deviation_a_vs_c"] <= (
                                 WINDOWS["G2_atol"] + WINDOWS["G2_rtol"]
                                 * deg["arm_c_exact_grape"]["inf_norm"])),
                "asymmetry": ("arm C needs an explicit analytic continuation at w_m == w_n; "
                              "arm A goes through Pade and scaling-and-squaring and forms no "
                              "eigendecomposition, so it has no 1/(w_m - w_n) to protect"),
            },
        }
        if scaling is not None:
            ad_exponents = [b["normalised_exponents"]["A_shadow_ad"] for b in scaling]
            fd_exponents = [b["normalised_exponents"]["B_tuned_fd"] for b in scaling]
            usable = all(e is not None for e in ad_exponents + fd_exponents)
            gates["G3_scaling_exponent"] = {
                "statement": ("log-log slope of gradient cost NORMALISED by one value "
                              "evaluation, against P; reverse mode must stay flat while "
                              "finite differences must rise with slope 1"),
                "per_size": [{"L": b["L"], "ns": b["ns"],
                              "normalised_exponents": b["normalised_exponents"],
                              "raw_exponents": b["raw_exponents"]} for b in scaling],
                "ad_exponents": ad_exponents,
                "fd_exponents": fd_exponents,
                "required_ad_exponent_max": WINDOWS["G3_ad_exponent_max"],
                "required_fd_exponent_min": WINDOWS["G3_fd_exponent_min"],
                "required_separation_min": WINDOWS["G3_separation_min"],
                "measured_separation": (
                    [float(fdx - adx) for adx, fdx in zip(ad_exponents, fd_exponents)]
                    if usable else None),
                "pass": bool(usable
                             and all(e <= WINDOWS["G3_ad_exponent_max"] for e in ad_exponents)
                             and all(e >= WINDOWS["G3_fd_exponent_min"] for e in fd_exponents)
                             and all(fdx - adx >= WINDOWS["G3_separation_min"]
                                     for adx, fdx in zip(ad_exponents, fd_exponents))),
                "two_sizes_note": ("the exponent is a structural property and must not depend "
                                   "on Ns; both sizes are required to pass, and a disagreement "
                                   "between them would make this gate not hold"),
            }
        snapshot["gates"] = gates
        snapshot["gates"]["all_gates_pass"] = all(
            g["pass"] for g in gates.values() if isinstance(g, dict) and "pass" in g)
        snapshot["descriptive"] = {
            "D1_fd_baseline": {
                "statement": "arm B at its scan valley versus arm C, per control point, full scan kept",
                "worst_oracle_tuned_abs_err": worst["d1_oracle_tuned"],
                "per_control": [{"label": r["label"],
                                 "oracle_tuned_step": r["arm_b_tuned_fd"]["oracle_tuned"]["h"],
                                 "oracle_tuned_err": r["arm_b_tuned_fd"]["oracle_tuned"]["abs_err_vs_analytic"],
                                 "minimum_is_interior": r["arm_b_tuned_fd"]["oracle_tuned"]["minimum_is_interior"],
                                 "self_tuned": (None if r["arm_b_tuned_fd"]["self_tuned"] is None else
                                                {"step": r["arm_b_tuned_fd"]["self_tuned"]["h"],
                                                 "abs_err": r["arm_b_tuned_fd"]["self_tuned"]["abs_err_vs_analytic"]})}
                                for r in per_control],
            },
            "D2_first_order_grape": {
                "statement": ("the textbook small-dt GRAPE gradient against the exact spectral "
                              "one -- the quantitative answer to what AD replaces"),
                "worst_abs_deviation": worst["d2_first_order"],
                "per_control": [{"label": r["label"],
                                 "abs_deviation": r["d2_first_order_grape"]["max_abs_deviation_from_exact"],
                                 "relative": r["d2_first_order_grape"]["relative_to_gradient_scale"]}
                                for r in per_control],
            },
            "D3_host_propagator_cross_check": {
                "statement": "the host's two propagator algorithms compared at value level only",
                "max_krylov_vs_ode": worst["d3_krylov_vs_ode"],
                "max_krylov_vs_dense": worst["d3_krylov_vs_dense"],
                "note": ("the ODE route is never an arm: its tolerance is a real control and "
                         "admitting it would put a solver tolerance inside the fair contract"),
            },
            "D5_analytic_arm_evaluation_form": {
                "statement": ("the same exact spectral formula evaluated two algebraically "
                              "identical ways: half-angle sinc versus divided difference with "
                              "a hand-patched confluent branch"),
                "worst_abs_deviation": worst["d5_divided_difference"],
                "per_control": [{"label": r["label"],
                                 "abs_deviation": r["d5_divided_difference_form"]["max_abs_deviation_from_half_angle"],
                                 "relative": r["d5_divided_difference_form"]["relative_to_gradient_scale"],
                                 "min_slice_gap": r["slice_degeneracy"]["min_gap_over_slices"]}
                                for r in per_control],
                "note": ("this is a property of the HAND-DERIVED arm, not of AD. It is recorded "
                         "because 'AD replaces a hand-derived gradient' understates the case: "
                         "the replacement also removes a numerical-stability decision that the "
                         "published form does not mention and that costs digits where the "
                         "spectrum crowds"),
            },
            "D4_workflow": {
                "statement": ("fidelity reached by L-BFGS-B driven by arm A's gradient, from "
                              "the frozen u_pi start; descriptive, since convergence depends "
                              "on the optimiser settings and not on the package"),
                "record": _workflow_record(adapter, state, f, P, dt),
            },
        }
    return snapshot


def _workflow_record(adapter, state, f, P, dt, iterations=(0, 5, 10, 20, 40, 80)):
    """D4. Utility evidence: can the gradient actually drive an optimiser here?"""
    from scipy.optimize import minimize
    rows = []
    for n in iterations:
        x0 = qx.q2_control_pi(P)
        if n == 0:
            u = x0
        else:
            res = minimize(lambda v: qx.q2_infidelity_dense(f, v, dt), x0,
                           jac=lambda v: adapter.gradient(state, v, dt),
                           method="L-BFGS-B",
                           options={"maxiter": n, "ftol": 0.0, "gtol": 0.0})
            u = res.x
        rows.append({"iterations": int(n),
                     "fidelity": 1.0 - qx.q2_infidelity_dense(f, u, dt),
                     "max_abs_control": float(np.abs(u).max())})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true",
                        help="report measurements with no verdicts (window-finding pass)")
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--scaling-repeats", type=int, default=3)
    parser.add_argument("--skip-scaling", action="store_true")
    parser.add_argument("--candidate", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    snapshot = run(args.measure, args.repetitions, args.candidate,
                   args.scaling_repeats, args.skip_scaling)
    text = json.dumps(snapshot, indent=2, sort_keys=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("wrote %s (%d bytes)" % (args.out, len(text)))
    else:
        print(text)


if __name__ == "__main__":
    main()
