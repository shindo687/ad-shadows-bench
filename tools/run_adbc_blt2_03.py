"""Two-arm driver for ADBC-BLT2-03. Writes one frozen snapshot.

    python tools/run_adbc_blt2_03.py --measure          # pass 1, no verdicts
    python tools/run_adbc_blt2_03.py --out <path.json>  # pass 2, graded

TWO ARMS, AND THE MISSING THIRD IS A RESULT RATHER THAN A GAP

BoltzTraP2 ships no analytic derivative of the transport coefficients with respect
to a scattering model's parameters, so there is no host-analytic arm here and the
snapshot records `arms.host_analytic = "absent"` rather than quietly promoting the
finite-difference arm to a reference. What replaces it is three EXACT IDENTITIES --
gates G1, G2 and G3 -- which are truth without needing anything shipped:

    G1   dS/d(log lambda0)      == 0 exactly   (S is a ratio; tau's scale cancels)
    G2   dlog(sigma)/d(log lambda0) == 1 exactly
    G3   grad(misfit) at the injected parameters == 0 exactly (noiseless data)

G1 and G2 are a pair on purpose. G1 alone says "the dependence that should not be
there is not there", which an implementation that computed the whole lambda0 path
as zero would also satisfy; G2 is the same path with a nonzero answer. Neither is
worth much without the other.

THE ONE GATE WITH NO TRUTH BEHIND IT SAYS SO. G5 compares the two arms' gradients
at a deliberately non-stationary point. It can refute an implementation and cannot
confirm one, and it is labelled that way in the snapshot.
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
import scipy.optimize as so

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from adapters import registry                                    # noqa: E402
from adapters.candidates.blt2_ad_transport import Blt2AdScatteringFitAdapter   # noqa: E402
from ad_shadows_bench import fd, machine, pairing                # noqa: E402
from ad_shadows_bench import blt2_fixture_ext as ex              # noqa: E402

CAPABILITY = "scattering_model_fit"
PROBLEM_ID = "ADBC-BLT2-03"
SPEC = "docs/problems/adbc-blt2-03.md"

# Runtime registration, per the integrator's 2026-08-16 convention: the capability
# rows go into the shared lookup here rather than as an import side effect in the
# adapter, so the dependency is visible in the file that has it. `register()` is
# idempotent for an identical factory and refuses to overwrite a different one, so
# passing the CLASS -- not a fresh lambda -- is what lets a second driver in the same
# process register the same adapter without raising.
registry.register(CAPABILITY, "blt2-ad", Blt2AdScatteringFitAdapter)

#: Grid ladder for descriptive record D2, over the frozen (p, log lambda0) box.
D2_GRID_LADDER = (8, 16, 32, 64)

#: Raised thresholds for descriptive record D3. The host's own cut is 1e-8; these
#: are used ONLY in this repo's own re-derivation of tau (the host is not patched
#: and the candidate is not touched) to measure what that cut is worth here.
D3_THRESHOLDS = (1e-8, 1e-7, 1e-6, 1e-5, 1e-4)

#: Frozen 2026-08-16 from the --measure pass on this machine.
WINDOWS = {
    "G0_atol": 1e-18, "G0_rtol": 1e-11,
    "G1_atol": 1e-18, "G1_rtol": 1e-12,
    "G2_atol": 0.0, "G2_rtol": 1e-12,
    "G3_atol": 0.0, "G3_rtol": 1e-11,
    "G4_p_atol": 1e-9, "G4_loglambda_atol": 1e-9,
    "G4_armb_p_atol": 1e-9, "G4_armb_loglambda_atol": 1e-9,
    "G5_atol": 0.0, "G5_rtol": 1e-8,
    "G6_min_misfit_ratio": 1e6, "G6_min_seebeck_residual_rms_volts_per_kelvin": 1e-6,
}

WINDOW_PROVENANCE = {
    "measured_on": "2026-08-16",
    "measured_by": "tools/run_adbc_blt2_03.py --measure, this machine, this env digest",
    "form": "every window is atol + rtol*scale, never atol alone",
    "G3_scale_choice": (
        "the gradient window's scale is the LARGEST |grad(misfit)| over the three "
        "declared starting points, not the gradient at the injected point itself. "
        "Scaling by the quantity being gated would let an implementation whose "
        "gradient is identically zero pass for free, which is exactly the failure "
        "G1 and G2 are paired against elsewhere in this problem"),
    "G5_is_not_truth": (
        "G5's window is measured from an arm-to-arm comparison, so passing it is "
        "evidence of consistency and not of correctness. The correctness gates here "
        "are G1, G2, G3 and G4"),
}


def _frozen_body(text):
    """The spec text above its first dated append block, normalised.

    WHY THE NORMALISATION IS NOT COSMETIC. `frozen_body_sha256` exists to be a join
    key that survives every later append; splitting on the append heading alone does
    NOT give one. An append block is introduced by a markdown horizontal rule, so the
    text above the first `## Append` heading grows a trailing "\n---\n\n" the moment
    the first append lands -- and the "stable" key changes exactly once, silently, at
    the one moment it was supposed to hold still. Measured on this problem's own spec
    before the fix. Trailing whitespace and a trailing rule are therefore stripped, so
    the key computed before the first append equals the key computed after it.
    """
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    body = body.rstrip()
    if re.search(r"\n-{3,}$", body):
        body = re.sub(r"\n-{3,}$", "", body).rstrip()
    return body


def _spec_identity(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = _frozen_body(text)
    return {
        "path": os.path.relpath(path, REPO),
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block, "
                             "with trailing whitespace and the separating horizontal "
                             "rule stripped so the key is identical before and after "
                             "the first append; see _frozen_body"),
        "status": "frozen_v0",
    }


def _window(measured, atol, rtol, scale, statement):
    allowed = atol + rtol * abs(scale)
    return {"statement": statement, "measured_abs_deviation": float(measured),
            "allowed": float(allowed), "atol": atol, "rtol": rtol,
            "scale": float(abs(scale)), "pass": bool(measured <= allowed)}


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
    name, how_chosen = _resolve_candidate(candidate)
    adapter = registry.get(CAPABILITY, name)

    bands = ex.p3_bands()
    mur = ex.p3_chemical_potentials()
    Tr = ex.p3_temperatures()
    state = adapter.prepare(bands["eband"], bands["vvband"], bands["erange"],
                            ex.P3_NPTS, mur, Tr, bands["vuc"], 2.0,
                            bands["e_ref"], ex.P3_DELTA_REG, ex.P3_E_SCALE)

    datasets = {inj["name"]: ex.p3_make_data(inj) for inj in ex.P3_INJECTIONS}
    thetas_true = {inj["name"]: np.array([inj["p"], inj["log_lambda0"]])
                   for inj in ex.P3_INJECTIONS}
    probe = np.array(ex.P3_PROBE_THETA, dtype=np.float64)

    # -- G0: the AD arm's values against the host's own chain --------------
    g0_rows = []
    g0_worst = 0.0
    for label, theta in list((k, v) for k, v in thetas_true.items()) + [("probe", probe)]:
        host = ex.p3_host_forward(theta)
        arm_seebeck, arm_log_sigma = adapter.products(state, theta)
        seebeck_relative = float(np.max(np.abs(arm_seebeck - host["seebeck_xx"]))
                                 / np.max(np.abs(host["seebeck_xx"])))
        sigma_relative = float(np.max(np.abs(arm_log_sigma - np.log(host["sigma_xx"]))))
        g0_worst = max(g0_worst, seebeck_relative, sigma_relative)
        g0_rows.append({"theta_label": label, "theta": theta.tolist(),
                        "seebeck_relative_deviation": seebeck_relative,
                        "log_sigma_abs_deviation": sigma_relative,
                        "seebeck_host_xx": host["seebeck_xx"].tolist(),
                        "sigma_host_xx": host["sigma_xx"].tolist(),
                        "L11_condition_numbers": [
                            float(np.linalg.cond(host["L11"][i, j]))
                            for i in range(host["L11"].shape[0])
                            for j in range(host["L11"].shape[1])]})

    # -- G1 / G2: the two exact scaling identities -------------------------
    g1_worst = 0.0
    g2_worst = 0.0
    seebeck_scale = 0.0
    identity_rows = []
    for label, theta in list(thetas_true.items()) + [("probe", probe)]:
        d_seebeck, d_log_sigma = adapter.d_products(state, theta)
        seebeck, _ = adapter.products(state, theta)
        g1 = float(np.max(np.abs(d_seebeck[..., 1])))
        g2 = float(np.max(np.abs(d_log_sigma[..., 1] - 1.0)))
        g1_worst = max(g1_worst, g1)
        g2_worst = max(g2_worst, g2)
        seebeck_scale = max(seebeck_scale, float(np.max(np.abs(seebeck))))
        identity_rows.append({
            "theta_label": label, "theta": theta.tolist(),
            "max_abs_dS_dloglambda0": g1,
            "max_abs_dlogsigma_dloglambda0_minus_one": g2,
            "max_abs_dS_dp": float(np.max(np.abs(d_seebeck[..., 0]))),
            "max_abs_dlogsigma_dp": float(np.max(np.abs(d_log_sigma[..., 0])))})

    # -- G3: the gradient vanishes at the injected parameters --------------
    start_gradients = {}
    for label, theta_true in thetas_true.items():
        data = datasets[label]
        start_gradients[label] = [
            float(np.max(np.abs(adapter.misfit_gradient(
                state, np.array(s), data["seebeck_xx"], data["log_sigma_xx"],
                ex.P3_S_SCALE)))) for s in ex.P3_STARTS]
    gradient_scale = max(max(v) for v in start_gradients.values())

    g3_rows = []
    for label, theta_true in thetas_true.items():
        data = datasets[label]
        gradient = adapter.misfit_gradient(state, theta_true, data["seebeck_xx"],
                                           data["log_sigma_xx"], ex.P3_S_SCALE)
        g3_rows.append({"injection": label, "theta_true": theta_true.tolist(),
                        "gradient_at_truth": gradient.tolist(),
                        "max_abs": float(np.max(np.abs(gradient))),
                        "gradient_scale_over_declared_starts":
                            start_gradients[label]})
    g3_worst = max(r["max_abs"] for r in g3_rows)

    # -- D1 / arm B: the honest finite-difference baseline ------------------
    fd_steps = tuple(10.0 ** (-k) for k in range(1, 10))
    fd_scans = []
    for label, theta_true in thetas_true.items():
        data = datasets[label]
        reference = adapter.misfit_gradient(state, probe, data["seebeck_xx"],
                                            data["log_sigma_xx"], ex.P3_S_SCALE)
        for component in (0, 1):
            def estimator(h, c=component, d=data):
                plus, minus = probe.copy(), probe.copy()
                plus[c] += h
                minus[c] -= h
                return ((ex.p3_host_misfit(plus, d) - ex.p3_host_misfit(minus, d))
                        / (2.0 * h))

            scan = fd.scan(estimator, reference[component], steps=fd_steps)
            scan["injection"] = label
            scan["component"] = ["p", "log_lambda0"][component]
            scan["theta"] = probe.tolist()
            scan["reference"] = ("arm A's AD gradient component. There is no host "
                                 "analytic arm in this problem, so this scan's 'oracle' "
                                 "is the OTHER ARM and not truth; read accordingly")
            fd_scans.append(scan)

    # The graded arm-B step is the SELF-tuned one, for the reason the 02 driver
    # states: a no-AD arm that picks its step by consulting the AD arm's answer is
    # not a no-AD arm. The oracle-tuned steps stay in the scan as the accuracy floor.
    fd_step = float(np.median([s["self_tuned"]["h"] for s in fd_scans]))
    fd_step_oracle = float(np.median([s["oracle_tuned"]["h"] for s in fd_scans]))

    def arm_b_gradient(theta, data, h=None):
        h = fd_step if h is None else h
        out = np.zeros(2, dtype=np.float64)
        for component in range(2):
            plus, minus = np.array(theta, dtype=np.float64), np.array(theta, dtype=np.float64)
            plus[component] += h
            minus[component] -= h
            out[component] = ((ex.p3_host_misfit(plus, data)
                               - ex.p3_host_misfit(minus, data)) / (2.0 * h))
        return out

    # -- G5: the two arms agree at a non-stationary point -------------------
    g5_rows = []
    for label in thetas_true:
        data = datasets[label]
        arm_a = adapter.misfit_gradient(state, probe, data["seebeck_xx"],
                                        data["log_sigma_xx"], ex.P3_S_SCALE)
        arm_b = arm_b_gradient(probe, data)
        g5_rows.append({"injection": label, "theta": probe.tolist(),
                        "arm_a": arm_a.tolist(), "arm_b": arm_b.tolist(),
                        "max_abs_difference": float(np.max(np.abs(arm_a - arm_b))),
                        "max_abs_relative": float(np.max(np.abs(arm_a - arm_b))
                                                  / np.max(np.abs(arm_a)))})
    g5_worst = max(r["max_abs_relative"] for r in g5_rows)

    # -- G4: recovery, two injections x three starts x two arms ------------
    def fit(gradient_of, label, start, tag):
        data = datasets[label]
        calls = {"value": 0, "gradient": 0}

        def value(x):
            calls["value"] += 1
            seebeck, log_sigma = adapter.products(state, np.asarray(x))
            return ex.p3_misfit_from_products(seebeck, log_sigma, data)

        def gradient(x):
            calls["gradient"] += 1
            return np.asarray(gradient_of(np.asarray(x), data), dtype=np.float64)

        result = so.minimize(value, np.array(start, dtype=np.float64), jac=gradient,
                             method="BFGS",
                             options={"gtol": ex.P3_GTOL, "maxiter": ex.P3_MAX_ITER})
        theta_true = thetas_true[label]
        return {"arm": tag, "injection": label, "start": list(start),
                "theta_hat": result.x.tolist(), "misfit": float(result.fun),
                "iterations": int(result.nit), "value_calls": calls["value"],
                "gradient_calls": calls["gradient"],
                "success": bool(result.success), "message": str(result.message),
                "error_p": float(result.x[0] - theta_true[0]),
                "error_log_lambda0": float(result.x[1] - theta_true[1]),
                "final_gradient_max_abs": float(np.max(np.abs(gradient(result.x))))}

    fits_a, fits_b = [], []
    for label in thetas_true:
        for start in ex.P3_STARTS:
            fits_a.append(fit(
                lambda t, d: adapter.misfit_gradient(state, t, d["seebeck_xx"],
                                                     d["log_sigma_xx"], ex.P3_S_SCALE),
                label, start, "A_shadow_ad"))
            fits_b.append(fit(lambda t, d: arm_b_gradient(t, d), label, start,
                              "B_tuned_fd"))
    g4a_p = max(abs(f["error_p"]) for f in fits_a)
    g4a_l = max(abs(f["error_log_lambda0"]) for f in fits_a)
    g4b_p = max(abs(f["error_p"]) for f in fits_b)
    g4b_l = max(abs(f["error_log_lambda0"]) for f in fits_b)

    # -- G6: the CRTA negative control -------------------------------------
    crta_rows = []
    for label in thetas_true:
        data = datasets[label]

        def crta_misfit(x):
            seebeck, log_sigma = adapter.crta_products(state, float(x[0]))
            return ex.p3_misfit_from_products(seebeck, log_sigma, data)

        result = so.minimize(crta_misfit, np.array([0.0]), method="Nelder-Mead",
                             options={"xatol": 1e-12, "fatol": 1e-14, "maxiter": 500})
        seebeck, _ = adapter.crta_products(state, float(result.x[0]))
        free = min(f["misfit"] for f in fits_a if f["injection"] == label)
        crta_rows.append({
            "injection": label, "log_tau0_hat": float(result.x[0]),
            "crta_best_misfit": float(result.fun),
            "free_exponent_best_misfit": free,
            "misfit_ratio": float(result.fun / free) if free > 0 else float("inf"),
            "seebeck_residual_rms_volts_per_kelvin": float(
                np.sqrt(np.mean((seebeck - data["seebeck_xx"]) ** 2))),
            "seebeck_residual_rms_microvolts_per_kelvin": float(
                np.sqrt(np.mean((seebeck - data["seebeck_xx"]) ** 2)) * 1e6)})

    # -- D2: cost of recovering the exponent -------------------------------
    grid_rows = []
    (p_lo, p_hi), (l_lo, l_hi) = ex.P3_GRID_RANGE
    for n in D2_GRID_LADDER:
        ps = np.linspace(p_lo, p_hi, n)
        ls = np.linspace(l_lo, l_hi, n)
        data = datasets["I1"]
        best = None
        for p in ps:
            for l in ls:
                seebeck, log_sigma = adapter.products(state, np.array([p, l]))
                value = ex.p3_misfit_from_products(seebeck, log_sigma, data)
                if best is None or value < best[0]:
                    best = (value, float(p), float(l))
        grid_rows.append({"n_per_axis": int(n), "evaluations": int(n * n),
                          "spacing_p": float(ps[1] - ps[0]),
                          "best_misfit": best[0], "p_hat": best[1],
                          "log_lambda0_hat": best[2],
                          "error_p": abs(best[1] - thetas_true["I1"][0]),
                          "injection": "I1"})

    # -- D3: what the host's mask is worth on this configuration ------------
    census = ex.p3_mask_census()
    baseline = ex.p3_host_forward(thetas_true["I1"])
    d_seebeck, _ = adapter.d_products(state, thetas_true["I1"])
    sensitivity = d_seebeck[..., 0].reshape(-1)
    threshold_rows = []
    for threshold in D3_THRESHOLDS:
        moved = ex.p3_host_forward(thetas_true["I1"], mask_threshold=threshold)
        delta = (moved["seebeck_xx"] - baseline["seebeck_xx"]).reshape(-1)
        denominator = float(sensitivity @ sensitivity)
        threshold_rows.append({
            "threshold": threshold,
            "modes_masked": int((bands["vsquared"] < threshold).sum()),
            "seebeck_rms_shift_volts_per_kelvin": float(np.sqrt(np.mean(delta ** 2))),
            "sigma_max_relative_shift": float(np.max(np.abs(
                moved["sigma_xx"] / baseline["sigma_xx"] - 1.0))),
            "implied_delta_p_linearised": (
                float(-(sensitivity @ delta) / denominator) if denominator > 0 else None),
            "where_the_masked_modes_live": ex.p3_masked_mode_bins(threshold)})

    # -- D4: identifiability from the AD Hessian ----------------------------
    hessian_rows = []
    for label, theta_true in thetas_true.items():
        data = datasets[label]
        hessian = adapter.misfit_hessian(state, theta_true, data["seebeck_xx"],
                                         data["log_sigma_xx"], ex.P3_S_SCALE)
        eigenvalues = np.linalg.eigvalsh(hessian)
        covariance = np.linalg.inv(hessian)
        hessian_rows.append({
            "injection": label, "hessian": hessian.tolist(),
            "eigenvalues": eigenvalues.tolist(),
            "condition_number": float(eigenvalues.max() / eigenvalues.min()),
            "symmetry_residual": float(np.max(np.abs(hessian - hessian.T))),
            "parameter_correlation": float(
                covariance[0, 1] / np.sqrt(covariance[0, 0] * covariance[1, 1])),
            "reading": ("curvature of the frozen misfit at the injected point. A read "
                        "AD gives for the price of one extra pass and finite differences "
                        "do not; recorded as description, not as a utility claim")})

    # -- speed, paired and interleaved -------------------------------------
    speed_data = datasets["I1"]

    def workload_a():
        return adapter.misfit_gradient(state, probe, speed_data["seebeck_xx"],
                                       speed_data["log_sigma_xx"], ex.P3_S_SCALE)

    def workload_b():
        return arm_b_gradient(probe, speed_data)

    timing = pairing.paired_timing({"A_shadow_ad": workload_a,
                                    "B_tuned_fd": workload_b},
                                   repetitions=repetitions)
    ratios = pairing.ratios(timing, "A_shadow_ad")

    snapshot = {
        "problem_id": PROBLEM_ID,
        "schema_version": 1,
        "measure_only": bool(measure_only),
        "spec": _spec_identity(os.path.join(REPO, SPEC)),
        "governing_charter": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "candidate": {"name": name, "how_chosen": how_chosen, **adapter.describe()},
        "adapter_layer": {
            "capabilities_module": "adapters/capabilities_blt2_transport.py",
            "candidate_module": "adapters/candidates/blt2_ad_transport.py",
            "registration": ("adapters.registry.register(), called by this driver at "
                             "startup; adapters/registry.py, adapters/interface.py and "
                             "adapters/candidates/blt2_ad.py are unedited"),
            "note": ("the integrator's 2026-08-16 convention for this wave: new "
                     "capabilities live in a package-scoped module rather than in the "
                     "shared interface.py, and rows enter the registry at runtime, so "
                     "parallel problem agents do not contend for one file. An earlier "
                     "pass of this driver wrote into registry._REGISTRY directly as a "
                     "stopgap before register() was available; that stopgap is gone and "
                     "no snapshot was frozen from it"),
        },
        "configuration": {
            "host_fixture": ("ADBC-BLT2-01's frozen configuration, reused; see that "
                             "spec's section 9a for its distance from the candidate's "
                             "CI-graded domain, which this problem inherits"),
            "n_modes": bands["n_modes"], "erange": list(bands["erange"]),
            "n_irreducible_k": bands["n_irreducible_k"],
            "n_equivalence_classes": bands["n_equivalence_classes"],
            "n_star_members_total": bands["n_star_members_total"],
            "vuc_bohr3": bands["vuc"], "npts_dos_bins": ex.P3_NPTS,
            "chemical_potentials_hartree": mur.tolist(),
            "temperatures_kelvin": Tr.tolist(),
            "mean_free_path_model": (
                "lambda_n = exp(log lambda0) * ((E_n - e_ref + delta_reg)/e_scale)^p"),
            "e_ref_hartree": bands["e_ref"], "delta_reg_hartree": ex.P3_DELTA_REG,
            "e_scale_hartree": ex.P3_E_SCALE,
            "injections": list(ex.P3_INJECTIONS),
            "starts": [list(s) for s in ex.P3_STARTS],
            "probe_theta": probe.tolist(),
            "s_scale_volts_per_kelvin": ex.P3_S_SCALE,
            "gtol": ex.P3_GTOL, "iteration_cap": ex.P3_MAX_ITER,
            "units_note": ("the host's transport output is sigma/tau in S/(m s); the "
                           "absolute magnitudes are not physical claims"),
        },
        "arms": {
            "A_shadow_ad": "candidate package, jax.grad of the frozen misfit",
            "B_tuned_fd": "central differences of the host's own chain, step scanned",
            "host_analytic": "absent",
            "host_analytic_reason": (
                "BoltzTraP2 ships no analytic derivative of the transport coefficients "
                "with respect to a scattering model's parameters. Recorded rather than "
                "papered over by promoting arm B to a reference; the truth in this "
                "problem comes from gates G1, G2 and G3 instead"),
        },
        "gate_inputs": {
            "G0_value_equivalence": g0_rows,
            "G1_G2_scaling_identities": identity_rows,
            "G3_gradient_at_injected_parameters": g3_rows,
            "G3_gradient_scale_over_declared_starts": start_gradients,
            "G4_fits_arm_a": fits_a,
            "G4_fits_arm_b": fits_b,
            "G5_two_arm_gradient_agreement": g5_rows,
            "G6_crta_negative_control": crta_rows,
            "arm_b_step_policy": {
                "graded_self_tuned_step": fd_step,
                "oracle_tuned_step_not_used_in_the_loop": fd_step_oracle,
                "why": ("the oracle-tuned step is chosen against arm A's gradient; using "
                        "it inside arm B's own fit would make the no-AD arm consume the "
                        "AD arm's answer. It stays in D1 as the accuracy floor")},
        },
        "descriptive": {
            "D1_fd_step_scans": fd_scans,
            "D2_cost_of_recovering_the_exponent": {
                "arm_a_iterations": [f["iterations"] for f in fits_a],
                "arm_a_gradient_calls": [f["gradient_calls"] for f in fits_a],
                "arm_b_iterations": [f["iterations"] for f in fits_b],
                "arm_b_host_calls_per_gradient": 4,
                "grid_ladder": grid_rows,
                "reading": ("the grid scan's accuracy in p is bounded by its own spacing "
                            "over the frozen box, so its cost to match the fits is "
                            "quadratic in the accuracy demanded while both fits are "
                            "logarithmic; the numbers, not the shape, are what is "
                            "reported here")},
            "D3_mask": {"census": census, "threshold_sweep": threshold_rows,
                        "fermi_window_bins": ex.p3_fermi_window_bins(),
                        "why_the_shift_is_exactly_zero": (
                            "an exactly-zero shift is either a deep fact or a broken "
                            "pipeline, so it is explained rather than reported. The "
                            "modes the mask removes sit in two places: the band minimum "
                            "and the bump-damped zone-boundary plateau, where the "
                            "interpolated band is flat and |v| is therefore small. The "
                            "plateau's bins are OUTSIDE every Fermi window in this "
                            "configuration -- the host's kernel is identically zero "
                            "there -- so however much transport weight the mask moves "
                            "in those bins, it is multiplied by zero before it reaches "
                            "L0 or L1. Compare fermi_window_bins with each sweep row's "
                            "where_the_masked_modes_live. This is a property of THIS "
                            "configuration, not a guarantee about the mask"),
                        "sweep_method": ("tau is re-derived in THIS repository by the "
                                         "host's own formula at raised thresholds. The "
                                         "host is not patched and the candidate package "
                                         "is not touched; this measures what the cut is "
                                         "worth on this configuration, it does not grade "
                                         "anyone"),
                        "graded_configuration_uses": "the host's own threshold, 1e-8"},
            "D4_identifiability": hessian_rows,
            "D5_fd_truncation_window": {
                "note": ("theta does not enter dFDde's arguments, so the fd_dfdde "
                         "truncation branch affects this problem's VALUES and not its "
                         "derivatives -- unlike ADBC-BLT2-02, where mu does enter them "
                         "and the branch dominates the derivative gate"),
                "bins_total": ex.P3_NPTS},
        },
        "speed_descriptive_not_scored": {
            "timing": timing, "ratios": ratios,
            "workload": "grad(misfit) at the frozen probe point, identical for both arms",
            "note": ("arm A is jit-compiled and warmed before timing. Two parameters is "
                     "the regime where finite differences are cheap; charter section 4 "
                     "keeps this descriptive and section 7 forbids extrapolating it to "
                     "higher parameter counts"),
        },
        "machine": machine.fingerprint(REPO),
        "jax": machine.jax_backend(),
        "versions": machine.versions(["BoltzTraP2", "jax", "jaxlib", "numpy", "scipy",
                                      "spglib", "ase"]),
        "fixture_digest": machine.file_digest(
            os.path.join(REPO, "src/ad_shadows_bench/blt2_fixture_ext.py")),
        "base_fixture_digest": machine.file_digest(
            os.path.join(REPO, "src/ad_shadows_bench/blt2_fixture.py")),
        "adapter_digest": machine.file_digest(
            os.path.join(REPO, "adapters/candidates/blt2_ad_transport.py")),
        "capabilities_digest": machine.file_digest(
            os.path.join(REPO, "adapters/capabilities_blt2_transport.py")),
        "driver_digest": machine.file_digest(os.path.abspath(__file__)),
    }

    if not measure_only:
        snapshot["window_provenance"] = WINDOW_PROVENANCE
        snapshot["gates"] = {
            "G0_value_equivalence": _window(
                g0_worst, WINDOWS["G0_atol"], WINDOWS["G0_rtol"], 1.0,
                "the AD arm's products equal the host's own chain"),
            "G1_seebeck_invariant_under_tau_scaling": _window(
                g1_worst, WINDOWS["G1_atol"], WINDOWS["G1_rtol"], seebeck_scale,
                "dS/d(log lambda0) is exactly zero: S is a ratio and tau's scale cancels"),
            "G2_conductivity_linear_in_tau_scaling": _window(
                g2_worst, WINDOWS["G2_atol"], WINDOWS["G2_rtol"], 1.0,
                "dlog(sigma)/d(log lambda0) is exactly one. Paired with G1: alone, G1 "
                "would be satisfied by an implementation that zeroed the whole lambda0 "
                "path"),
            "G3_gradient_vanishes_at_injected_parameters": _window(
                g3_worst, WINDOWS["G3_atol"], WINDOWS["G3_rtol"], gradient_scale,
                "the noiseless misfit is stationary at the parameters that generated "
                "the data; scaled by the largest gradient over the declared starts"),
            "G4_recovery_arm_a_exponent": _window(
                g4a_p, WINDOWS["G4_p_atol"], 0.0, 1.0,
                "arm A recovers the injected exponent from every declared start, for "
                "both injections"),
            "G4_recovery_arm_a_log_lambda0": _window(
                g4a_l, WINDOWS["G4_loglambda_atol"], 0.0, 1.0,
                "arm A recovers the injected mean-free-path scale"),
            "G4_recovery_arm_b_exponent": _window(
                g4b_p, WINDOWS["G4_armb_p_atol"], 0.0, 1.0,
                "arm B recovers the injected exponent, at the accuracy its own "
                "finite-difference gradient supports"),
            "G4_recovery_arm_b_log_lambda0": _window(
                g4b_l, WINDOWS["G4_armb_loglambda_atol"], 0.0, 1.0,
                "arm B recovers the injected mean-free-path scale"),
            "G5_two_arm_gradient_agreement": dict(_window(
                g5_worst, WINDOWS["G5_atol"], WINDOWS["G5_rtol"], 1.0,
                "the two arms' gradients agree at a deliberately non-stationary point"),
                epistemic_status=("NO TRUTH BEHIND THIS GATE. Two numerical arms "
                                  "agreeing can refute an implementation and cannot "
                                  "confirm one; the correctness gates here are G1, G2, "
                                  "G3 and G4")),
            "G6_crta_cannot_express_the_exponent": {
                "statement": ("the constant-relaxation-time control cannot fit data "
                              "generated with an energy-dependent mean free path: its "
                              "best misfit exceeds the free-exponent fit's by at least "
                              "%g, and its Seebeck residual exceeds %g V/K rms. Without "
                              "this the problem would be vacuous"
                              % (WINDOWS["G6_min_misfit_ratio"],
                                 WINDOWS["G6_min_seebeck_residual_rms_volts_per_kelvin"])),
                "rows": crta_rows,
                "pass": bool(all(
                    r["misfit_ratio"] >= WINDOWS["G6_min_misfit_ratio"]
                    and r["seebeck_residual_rms_volts_per_kelvin"]
                    >= WINDOWS["G6_min_seebeck_residual_rms_volts_per_kelvin"]
                    for r in crta_rows))},
        }
        snapshot["verdict"] = {
            "all_gates_pass": bool(all(g.get("pass", False)
                                       for g in snapshot["gates"].values())),
            "gate_results": {k: bool(v.get("pass", False))
                             for k, v in snapshot["gates"].items()},
        }
    return snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--candidate", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    started = time.perf_counter()
    snapshot = run(args.measure, args.repetitions, args.candidate)
    snapshot["wall_clock_seconds"] = time.perf_counter() - started
    text = json.dumps(snapshot, indent=2, sort_keys=False, default=float)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("wrote %s (%d bytes)" % (args.out, len(text)))
    else:
        print(text)


if __name__ == "__main__":
    main()
