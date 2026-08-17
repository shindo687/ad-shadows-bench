"""Exact/discrete mechanical checks for ADBC-FIPY-05 and ADBC-FIPY-10.

This is not a benchmark runner.  It performs no FD scan, timing, window
calibration, or snapshot write.  Floating cross-backend differences are emitted
only as raw diagnostics and never decide pass/fail.  ``checks`` contains exact
array, branch-label, shape, rejection-policy, and algebraic identities only.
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
from adapters.capabilities_fipy_face_maps import (                 # noqa: E402
    ARITHMETIC_PROTOCOL, MINMOD_PROTOCOL, NonsmoothPointError)
from ad_shadows_bench import fipy_face_map_problems as fx          # noqa: E402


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


def _expect_nonsmooth(call, label):
    try:
        call()
    except NonsmoothPointError:
        return True
    raise AssertionError("surface derivative was not rejected: %s" % label)


def _labels(adapter, state, x):
    return adapter.differentiability_status(state, x)["active_branch_labels"]


def run(candidate="fipy-ad") -> dict:
    minmod = registry.get(MINMOD_PROTOCOL, candidate)
    affine = registry.get(ARITHMETIC_PROTOCOL, candidate)
    checks = {}
    diagnostics = {}

    # FIPY-05: two branch-interior fields, including mixed-sign zero rows.
    for name, fixture in (("positive", fx.fixture_05()),
                          ("mixed", fx.fixture_05(fx.CELL_FIELD_05_MIXED))):
        x = fixture["cell_field"]
        q = fixture["face_objective_weights"]
        state = minmod.prepare(fixture)
        A = fx.independent_minmod_jacobian(x, fixture)
        host_values = fx.host_minmod_face_map(x)
        candidate_values = minmod.face_map(state, x)
        host_trace = fx.minmod_branch_trace(x, fixture)

        checks["FIPY05_%s_host_value_vs_branch_matrix" % name] = _exact(
            host_values, A @ x, "FIPY-05 host branch matrix")
        checks["FIPY05_%s_candidate_value" % name] = _exact(
            candidate_values, host_values, "FIPY-05 candidate value")
        checks["FIPY05_%s_candidate_jacobian" % name] = _exact(
            minmod.face_map_jacobian(state, x), A,
            "FIPY-05 candidate Jacobian")
        checks["FIPY05_%s_candidate_gradient" % name] = _exact(
            minmod.flux_gradient(state, x), A.T @ q,
            "FIPY-05 objective transpose identity")
        checks["FIPY05_%s_scalar_objective" % name] = _exact(
            minmod.flux_objective(state, x),
            fx.host_minmod_objective(x, fixture),
            "FIPY-05 scalar objective")
        checks["FIPY05_%s_objective_is_face_contraction" % name] = _exact(
            minmod.flux_objective(state, x), np.dot(q, candidate_values),
            "FIPY-05 candidate objective contraction")
        checks["FIPY05_%s_active_branch_labels" % name] = _exact(
            _labels(minmod, state, x), host_trace["labels"].tolist(),
            "FIPY-05 active branch labels")
        checks["FIPY05_%s_branch_status" % name] = (
            minmod.differentiability_status(state, x)["classical_derivative"]
            == "defined")

    # Exact surface values are value-only controls.  Each has dtype-derived
    # lower/upper guards on the same surface; no distance is graded.
    surface_fixture = fx.fixture_05()
    surface_state = minmod.prepare(surface_fixture)
    for name, control in fx.surface_controls_05().items():
        surface = control["surface"]
        status = minmod.differentiability_status(surface_state, surface)
        host_trace = fx.minmod_branch_trace(surface, surface_fixture)
        checks["FIPY05_%s_declared_excluded" % name] = (
            status["classical_derivative"] == "excluded"
            and bool(status["nonsmooth_faces"]))
        checks["FIPY05_%s_surface_labels" % name] = _exact(
            status["active_branch_labels"], host_trace["labels"].tolist(),
            "FIPY-05 surface labels")
        checks["FIPY05_%s_surface_value" % name] = _exact(
            minmod.face_map(surface_state, surface),
            fx.host_minmod_face_map(surface), "FIPY-05 surface value")
        checks["FIPY05_%s_surface_objective" % name] = _exact(
            minmod.flux_objective(surface_state, surface),
            fx.host_minmod_objective(surface, surface_fixture),
            "FIPY-05 surface objective")
        checks["FIPY05_%s_jacobian_rejected" % name] = _expect_nonsmooth(
            lambda surface=surface: minmod.face_map_jacobian(
                surface_state, surface), name)
        checks["FIPY05_%s_gradient_rejected" % name] = _expect_nonsmooth(
            lambda surface=surface: minmod.flux_gradient(
                surface_state, surface), name)

        side_labels = {}
        for side in ("lower", "upper"):
            x = control[side]
            side_status = minmod.differentiability_status(surface_state, x)
            side_trace = fx.minmod_branch_trace(x, surface_fixture)
            A = fx.independent_minmod_jacobian(x, surface_fixture)
            side_labels[side] = side_trace["labels"][control["face"]]
            checks["FIPY05_%s_%s_defined" % (name, side)] = (
                side_status["classical_derivative"] == "defined")
            checks["FIPY05_%s_%s_labels" % (name, side)] = _exact(
                side_status["active_branch_labels"],
                side_trace["labels"].tolist(), "FIPY-05 guard labels")
            checks["FIPY05_%s_%s_value" % (name, side)] = _exact(
                minmod.face_map(surface_state, x), fx.host_minmod_face_map(x),
                "FIPY-05 guard value")
            diagnostics["FIPY05_%s_%s_objective" % (name, side)] = _diagnostic(
                minmod.flux_objective(surface_state, x),
                fx.host_minmod_objective(x, surface_fixture))
            checks["FIPY05_%s_%s_jacobian" % (name, side)] = _exact(
                minmod.face_map_jacobian(surface_state, x), A,
                "FIPY-05 guard Jacobian")
        checks["FIPY05_%s_two_sides_select_different_branches" % name] = (
            side_labels["lower"] != side_labels["upper"])

    # FIPY-10: direct maps and Jacobians at multiple deterministic points.
    fixture = fx.fixture_10()
    x1 = fixture["cell_field"]
    x2 = np.array([1.0, 0.25, -0.5, 2.0, -1.25, 0.75],
                  dtype=np.float64)
    xf1 = fixture["face_field"]
    xf2 = np.roll(xf1, 3)
    state = affine.prepare(fixture)
    A, a = fx.independent_arithmetic_operator(fixture)
    S = fx.independent_face_to_cell_operator(fixture)
    # Exact dyadic 2-by-2 minors make non-collinearity a discrete fixture
    # invariant rather than a norm/tolerance judgment.
    checks["FIPY10_cell_points_non_collinear"] = bool(
        x1[0] * x2[1] != x1[1] * x2[0])
    checks["FIPY10_face_points_non_collinear"] = bool(
        xf1[0] * xf2[1] != xf1[1] * xf2[0])

    face_values = {}
    assembly_values = {}
    objectives = {}
    gradients = {}
    for name, x, xf in (("point1", x1, xf1), ("point2", x2, xf2)):
        candidate_face = affine.arithmetic_face_map(state, x)
        host_face = fx.host_arithmetic_face_map(x)
        candidate_assembly = affine.face_to_cell_map(state, xf)
        host_assembly = fx.host_face_to_cell_map(xf)
        candidate_objective = affine.linear_flux_objective(state, x)
        host_objective = fx.host_linear_flux_objective(x, fixture)
        candidate_gradient = affine.linear_flux_gradient(state, x)
        face_values[name] = candidate_face
        assembly_values[name] = candidate_assembly
        objectives[name] = candidate_objective
        gradients[name] = candidate_gradient

        checks["FIPY10_%s_host_arithmetic_operator" % name] = _exact(
            host_face, A @ x + a, "FIPY-10 host arithmetic operator")
        checks["FIPY10_%s_candidate_arithmetic_value" % name] = _exact(
            candidate_face, host_face, "FIPY-10 candidate arithmetic value")
        checks["FIPY10_%s_candidate_arithmetic_jacobian" % name] = _exact(
            affine.arithmetic_face_jacobian(state, x), A,
            "FIPY-10 candidate arithmetic Jacobian")
        checks["FIPY10_%s_candidate_assembly_jacobian" % name] = _exact(
            affine.face_to_cell_jacobian(state, xf), S,
            "FIPY-10 candidate assembly Jacobian")
        checks["FIPY10_%s_composed_values_finite" % name] = bool(
            np.isfinite(candidate_objective) and np.isfinite(host_objective))
        diagnostics["FIPY10_%s_host_assembly_operator" % name] = _diagnostic(
            host_assembly, S @ xf)
        diagnostics["FIPY10_%s_candidate_assembly_value" % name] = _diagnostic(
            candidate_assembly, host_assembly)
        diagnostics["FIPY10_%s_candidate_host_composed_objective" % name] = (
            _diagnostic(candidate_objective, host_objective))

    checks["FIPY10_arithmetic_jacobian_point_invariant"] = _exact(
        affine.arithmetic_face_jacobian(state, x1),
        affine.arithmetic_face_jacobian(state, x2),
        "FIPY-10 arithmetic Jacobian point invariance")
    checks["FIPY10_assembly_jacobian_point_invariant"] = _exact(
        affine.face_to_cell_jacobian(state, xf1),
        affine.face_to_cell_jacobian(state, xf2),
        "FIPY-10 assembly Jacobian point invariance")
    checks["FIPY10_composed_gradient_point_invariant"] = _exact(
        gradients["point1"], gradients["point2"],
        "FIPY-10 composed gradient point invariance")
    checks["FIPY10_arithmetic_superposition"] = _exact(
        affine.arithmetic_face_map(state, x1 + x2),
        face_values["point1"] + face_values["point2"],
        "FIPY-10 arithmetic superposition")
    checks["FIPY10_assembly_superposition"] = _exact(
        affine.face_to_cell_map(state, xf1 + xf2),
        assembly_values["point1"] + assembly_values["point2"],
        "FIPY-10 assembly superposition")
    checks["FIPY10_composed_objective_additivity"] = _exact(
        affine.linear_flux_objective(state, x1 + x2),
        objectives["point1"] + objectives["point2"],
        "FIPY-10 composed objective additivity")
    checks["FIPY10_host_composed_objective_additivity"] = _exact(
        fx.host_linear_flux_objective(x1 + x2, fixture),
        fx.host_linear_flux_objective(x1, fixture)
        + fx.host_linear_flux_objective(x2, fixture),
        "FIPY-10 host objective additivity")
    checks["FIPY10_arithmetic_affine_residual"] = _exact(
        face_values["point2"] - face_values["point1"],
        A @ (x2 - x1), "FIPY-10 arithmetic affine residual")
    diagnostics["FIPY10_candidate_gradient_vs_exact_transpose"] = _diagnostic(
        gradients["point1"], fx.independent_linear_flux_gradient(fixture))
    diagnostics["FIPY10_composed_affine_residual"] = _diagnostic(
        objectives["point2"] - objectives["point1"],
        np.dot(gradients["point1"], x2 - x1))

    registered = {
        MINMOD_PROTOCOL: registry.available(MINMOD_PROTOCOL),
        ARITHMETIC_PROTOCOL: registry.available(ARITHMETIC_PROTOCOL),
    }
    if not all(checks.values()):
        raise AssertionError("one or more exact/discrete mechanical checks failed")
    return {
        "scope": ["ADBC-FIPY-05", "ADBC-FIPY-10"],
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
    parser.add_argument("--candidate", default="fipy-ad")
    args = parser.parse_args()
    print(json.dumps(run(args.candidate), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
