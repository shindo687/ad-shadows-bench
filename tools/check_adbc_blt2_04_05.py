"""Exact/discrete mechanical checks for ADBC-BLT2-04 and ADBC-BLT2-05.

This is not a benchmark runner.  It performs no FD scan, timing, window
calibration, or snapshot write.  Floating cross-backend differences are emitted
as raw diagnostics only.  Pass/fail checks are exact topology, axis ordering,
shape, finiteness, registry, and linear-structure identities.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "src"))

from adapters import registry                                      # noqa: E402
from adapters.capabilities_blt2_heat_capacity import (             # noqa: E402
    DOS_HISTOGRAM_WEIGHTS_PROTOCOL,
    HEAT_CAPACITY_DOS_PROTOCOL,
    HEAT_CAPACITY_WEIGHTS_PROTOCOL,
)
from ad_shadows_bench import blt2_heat_capacity_problems as fx     # noqa: E402


def _exact(actual, expected, label):
    if not np.array_equal(np.asarray(actual), np.asarray(expected)):
        raise AssertionError("exact identity failed: %s" % label)
    return True


def _diagnostic(actual, expected):
    actual = np.asarray(actual, dtype=np.float64)
    expected = np.asarray(expected, dtype=np.float64)
    delta = np.abs(actual - expected)
    return {
        "actual_shape": list(actual.shape),
        "expected_shape": list(expected.shape),
        "both_finite": bool(np.all(np.isfinite(actual))
                            and np.all(np.isfinite(expected))),
        "bitwise_equal": bool(np.array_equal(actual, expected)),
        "max_abs_difference_raw": float(np.max(delta)) if delta.size else 0.0,
        "pass_fail_role": "none_NO_MEASURED_BASIS",
    }


def _basis_values(fn, size):
    eye = np.eye(size, dtype=np.float64)
    return np.asarray([fn(row) for row in eye], dtype=np.float64)


def run(candidate="blt2-ad") -> dict:
    heat = registry.get(HEAT_CAPACITY_DOS_PROTOCOL, candidate)
    composed = registry.get(HEAT_CAPACITY_WEIGHTS_PROTOCOL, candidate)
    direct_histogram = registry.get(DOS_HISTOGRAM_WEIGHTS_PROTOCOL, candidate)
    checks = {}
    diagnostics = {}

    # BLT2-04: proposed asymmetric fixture plus sparse axis probes.  Ordering
    # comparisons are discrete; floating values remain diagnostics.
    f04 = fx.fixture_04()
    s04 = heat.prepare(f04["epsilon"], f04["temperature"], f04["mu"],
                       f04["dosweight"])
    a04 = fx.independent_heat_capacity_weights(f04)
    candidate_gradient = heat.heat_capacity_gradient(s04, f04["dos"])
    candidate_basis = _basis_values(
        lambda basis: heat.heat_capacity(s04, basis), f04["dos"].size)
    host_basis = _basis_values(
        lambda basis: fx.host_heat_capacity(basis, f04), f04["dos"].size)

    checks["BLT204_candidate_value_finite"] = bool(
        np.isfinite(heat.heat_capacity(s04, f04["dos"])))
    checks["BLT204_host_value_finite"] = bool(
        np.isfinite(fx.host_heat_capacity(f04["dos"], f04)))
    checks["BLT204_candidate_gradient_finite"] = bool(
        np.all(np.isfinite(candidate_gradient)))
    checks["BLT204_axis_shape"] = candidate_gradient.shape == f04["dos"].shape
    checks["BLT204_axis_oracle_not_palindromic"] = bool(
        not np.array_equal(a04, a04[::-1]))
    checks["BLT204_axis_oracle_components_unique"] = bool(
        np.unique(a04).size == a04.size)
    checks["BLT204_axis_reversal_moves_peak"] = bool(
        int(np.argmax(a04)) != int(np.argmax(a04[::-1])))
    checks["BLT204_candidate_gradient_peak_axis"] = bool(
        int(np.argmax(candidate_gradient)) == int(np.argmax(a04)))
    checks["BLT204_candidate_sparse_probe_peak_axis"] = bool(
        int(np.argmax(candidate_basis)) == int(np.argmax(a04)))
    checks["BLT204_host_sparse_probe_peak_axis"] = bool(
        int(np.argmax(host_basis)) == int(np.argmax(a04)))
    checks["BLT204_candidate_gradient_axis_order"] = _exact(
        np.argsort(candidate_gradient), np.argsort(a04),
        "BLT2-04 candidate gradient energy-axis order")
    checks["BLT204_candidate_sparse_probe_axis_order"] = _exact(
        np.argsort(candidate_basis), np.argsort(a04),
        "BLT2-04 sparse-probe energy-axis order")
    diagnostics["BLT204_host_linear_algebra"] = _diagnostic(
        fx.host_heat_capacity(f04["dos"], f04), a04 @ f04["dos"])
    diagnostics["BLT204_candidate_host_value"] = _diagnostic(
        heat.heat_capacity(s04, f04["dos"]),
        fx.host_heat_capacity(f04["dos"], f04))
    diagnostics["BLT204_candidate_gradient"] = _diagnostic(
        candidate_gradient, a04)
    diagnostics["BLT204_candidate_sparse_basis_values"] = _diagnostic(
        candidate_basis, a04)
    diagnostics["BLT204_host_sparse_basis_values"] = _diagnostic(host_basis, a04)

    # BLT2-05 direct lookup freezes histogram controls only.  It must work
    # without loading or accepting any calc_cv control.
    f05 = fx.fixture_05()
    direct_state = direct_histogram.prepare(
        f05["energy_samples"], f05["erange"], f05["n_bins"])
    checks["BLT205_direct_protocol_entries_only_histogram"] = _exact(
        direct_histogram.describe()["entries_used"], ["dos_weights"],
        "BLT2-05 direct protocol dependency surface")
    checks["BLT205_direct_protocol_has_no_calc_cv"] = bool(
        not hasattr(direct_histogram, "_cv"))

    compound_state = composed.prepare(
        f05["energy_samples"], f05["erange"], f05["n_bins"],
        f05["temperature"], f05["mu"], f05["dosweight"])
    J = fx.independent_histogram_jacobian(f05)
    downstream = fx.independent_heat_capacity_weights(f05)
    closed_form = fx.independent_composed_gradient(f05)

    weight_vectors = {
        "base": f05["sample_weights"],
        "reversed": f05["sample_weights"][::-1].copy(),
        "doubled": 2.0 * f05["sample_weights"],
        "zero": np.zeros_like(f05["sample_weights"]),
    }
    compound_gradients = {}
    for name, weights in weight_vectors.items():
        host_dos = fx.host_dos_histogram(weights, f05)
        candidate_dos = composed.dos_histogram(compound_state, weights)
        direct_dos = direct_histogram.dos_histogram(direct_state, weights)
        compound_gradient = composed.heat_capacity_gradient(
            compound_state, weights)
        compound_gradients[name] = compound_gradient

        checks["BLT205_%s_candidate_histogram_jacobian" % name] = _exact(
            composed.dos_histogram_jacobian(compound_state, weights), J,
            "BLT2-05 compound histogram Jacobian")
        checks["BLT205_%s_direct_histogram_jacobian" % name] = _exact(
            direct_histogram.dos_histogram_jacobian(direct_state, weights), J,
            "BLT2-05 direct histogram Jacobian")
        checks["BLT205_%s_direct_compound_same_histogram" % name] = _exact(
            direct_dos, candidate_dos,
            "BLT2-05 direct and compound histogram product")
        checks["BLT205_%s_outputs_finite" % name] = bool(
            np.all(np.isfinite(host_dos))
            and np.all(np.isfinite(candidate_dos))
            and np.isfinite(composed.heat_capacity(compound_state, weights))
            and np.all(np.isfinite(compound_gradient)))
        diagnostics["BLT205_%s_host_histogram_incidence" % name] = _diagnostic(
            host_dos, J @ weights)
        diagnostics["BLT205_%s_candidate_host_histogram" % name] = _diagnostic(
            candidate_dos, host_dos)
        diagnostics["BLT205_%s_candidate_composed_gradient" % name] = _diagnostic(
            compound_gradient, closed_form)
        diagnostics["BLT205_%s_candidate_host_composed_value" % name] = (
            _diagnostic(
                composed.heat_capacity(compound_state, weights),
                fx.host_composed_heat_capacity(weights, f05)))

    checks["BLT205_composed_gradient_point_invariant"] = bool(all(
        np.array_equal(compound_gradients["base"], gradient)
        for gradient in compound_gradients.values()))

    incidence = (J != 0.0)
    checks["BLT205_one_bin_per_sample"] = bool(np.all(incidence.sum(axis=0) == 1))
    checks["BLT205_lower_edge_in_first_bin"] = bool(incidence[0, 0])
    checks["BLT205_upper_edge_in_final_bin"] = bool(incidence[-1, -1])
    checks["BLT205_internal_edges_right_bin"] = bool(
        incidence[1, 2] and incidence[2, 4] and incidence[3, 6])

    # Explicit additivity and homogeneity on distinct sparse weight vectors.
    u = np.zeros_like(f05["sample_weights"])
    v = np.zeros_like(f05["sample_weights"])
    u[0] = 1.0
    v[4] = 1.0
    checks["BLT205_direct_histogram_additivity"] = _exact(
        direct_histogram.dos_histogram(direct_state, u + v),
        direct_histogram.dos_histogram(direct_state, u)
        + direct_histogram.dos_histogram(direct_state, v),
        "BLT2-05 direct histogram additivity")
    checks["BLT205_compound_histogram_additivity"] = _exact(
        composed.dos_histogram(compound_state, u + v),
        composed.dos_histogram(compound_state, u)
        + composed.dos_histogram(compound_state, v),
        "BLT2-05 compound histogram additivity")
    checks["BLT205_host_histogram_additivity"] = _exact(
        fx.host_dos_histogram(u + v, f05),
        fx.host_dos_histogram(u, f05) + fx.host_dos_histogram(v, f05),
        "BLT2-05 host histogram additivity")
    checks["BLT205_candidate_composed_additivity"] = _exact(
        composed.heat_capacity(compound_state, u + v),
        composed.heat_capacity(compound_state, u)
        + composed.heat_capacity(compound_state, v),
        "BLT2-05 candidate heat-capacity additivity")
    checks["BLT205_host_composed_additivity"] = _exact(
        fx.host_composed_heat_capacity(u + v, f05),
        fx.host_composed_heat_capacity(u, f05)
        + fx.host_composed_heat_capacity(v, f05),
        "BLT2-05 host heat-capacity additivity")
    base = weight_vectors["base"]
    checks["BLT205_direct_histogram_homogeneity"] = _exact(
        direct_histogram.dos_histogram(direct_state, 2.0 * base),
        2.0 * direct_histogram.dos_histogram(direct_state, base),
        "BLT2-05 direct histogram homogeneity")
    checks["BLT205_compound_histogram_homogeneity"] = _exact(
        composed.dos_histogram(compound_state, 2.0 * base),
        2.0 * composed.dos_histogram(compound_state, base),
        "BLT2-05 compound histogram homogeneity")
    checks["BLT205_candidate_composed_homogeneity"] = _exact(
        composed.heat_capacity(compound_state, 2.0 * base),
        2.0 * composed.heat_capacity(compound_state, base),
        "BLT2-05 candidate heat-capacity homogeneity")
    checks["BLT205_host_composed_homogeneity"] = _exact(
        fx.host_composed_heat_capacity(2.0 * base, f05),
        2.0 * fx.host_composed_heat_capacity(base, f05),
        "BLT2-05 host heat-capacity homogeneity")

    candidate_dos = composed.dos_histogram(compound_state, base)
    diagnostics["BLT205_candidate_downstream_gradient"] = _diagnostic(
        composed.heat_capacity_wrt_dos(compound_state, candidate_dos), downstream)
    diagnostics["BLT205_candidate_chain_identity"] = _diagnostic(
        composed.heat_capacity_gradient(compound_state, base),
        composed.dos_histogram_jacobian(compound_state, base).T
        @ composed.heat_capacity_wrt_dos(compound_state, candidate_dos))
    diagnostics["BLT205_host_closed_form_chain"] = _diagnostic(
        fx.host_composed_heat_capacity(base, f05), closed_form @ base)
    diagnostics["BLT205_candidate_directional_identity"] = _diagnostic(
        np.dot(compound_gradients["base"], u - v),
        composed.heat_capacity(compound_state, u - v))

    protocols = (
        HEAT_CAPACITY_DOS_PROTOCOL,
        DOS_HISTOGRAM_WEIGHTS_PROTOCOL,
        HEAT_CAPACITY_WEIGHTS_PROTOCOL,
    )
    registered = {protocol: registry.available(protocol) for protocol in protocols}
    if not all(checks.values()):
        raise AssertionError("one or more exact/discrete mechanical checks failed")
    return {
        "scope": ["ADBC-BLT2-04", "ADBC-BLT2-05"],
        "status": "mechanical_scaffold_checks_only_not_graded",
        "candidate": candidate,
        "registry_discovery": "public lazy adapters.registry; no manual injection",
        "registered": registered,
        "fixture_status": fx.FIXTURE_STATUS,
        "dtype_status": fx.DTYPE_STATUS,
        "checks": checks,
        "floating_diagnostics_not_gates": diagnostics,
        "benchmark_runner": None,
        "benchmark_windows": "NO_MEASURED_BASIS",
        "timing_performed": False,
        "snapshot_written": False,
        "non_claim": "passing mechanics is not AD-BENCH, L2, scientific, or release acceptance",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", default="blt2-ad")
    args = parser.parse_args()
    print(json.dumps(run(args.candidate), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
