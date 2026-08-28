"""Construction tests for the Candidate-independent Q07 spatial reference."""

from __future__ import annotations

import ast
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from ad_shadows_bench.quspin_performance_q07_spatial import (
    Q07SpatialDefinitionError,
    periodic_bond_control_basis,
    spatial_curve_and_jacobian,
    spatial_curve_value,
    spatial_hamiltonian_directions,
    spatial_loss_and_gradient,
    spatial_strong_loss_and_gradient,
)
from ad_shadows_bench.quspin_workflow_07_independent import run_reference


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "benchmark/adbc-quspin-07-spatial-v1.json"
CONTRACT_SHA256 = (
    "6994e640bc8feca83c62e6040a55c98b9a4b0a257b98d6191990720cfaf626f2"
)
INPUT_PATH = ROOT / "evidence/inputs/adbc-quspin-07/input.json"
SOURCE_PATH = (
    ROOT / "src/ad_shadows_bench/quspin_performance_q07_spatial.py"
)
CHECKER_PATH = ROOT / "tools/check_quspin_performance_q07_spatial.py"
FORMAL_RECEIPT_PATH = (
    ROOT / "evidence/probes/adbc-quspin-07/spatial-formal-20260828.json"
)
FORMAL_RECEIPT_SHA256 = (
    "b69013f60082fca98bf7765cb5905c91d3bb05df43251bebd47d45141a3a87c4"
)


def _checker_module():
    specification = importlib.util.spec_from_file_location(
        "q07_spatial_checker", CHECKER_PATH
    )
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def bounded_receipt():
    return _checker_module().build_receipt(formal_full_scales=False)


def test_contract_is_exact_candidate_free_and_does_not_claim_performance():
    raw = CONTRACT_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CONTRACT_SHA256
    contract = json.loads(raw)
    assert contract["problem_id"] == "ADBC-QUSPIN-07"
    assert contract["workflow_id"] == "QUSPIN-WF-04"
    assert contract["candidate_accessed"] is False
    assert contract["performance_measured"] is False
    assert [
        row["control_count"] for row in contract["spatial_parameterizations"]
    ] == [16, 100]
    assert contract["verification"]["bounded_all_coordinate_case"] == {
        "site_count": 16,
        "control_count": 16,
        "time_point_count": 61,
        "time_stop": 6.0,
    }


def test_smooth_and_bondwise_bases_have_exact_registered_shapes():
    smooth = periodic_bond_control_basis(100, 16)
    bondwise = periodic_bond_control_basis(100, 100)
    assert smooth.shape == (16, 100)
    assert bondwise.shape == (100, 100)
    np.testing.assert_allclose(smooth @ smooth.T, np.eye(16), atol=2e-14)
    np.testing.assert_array_equal(bondwise, np.eye(100))
    assert spatial_hamiltonian_directions(smooth).shape == (16, 100, 100)
    assert spatial_hamiltonian_directions(bondwise).shape == (100, 100, 100)


def test_zero_bondwise_controls_recover_complete_frozen_paper_curve():
    config = json.loads(INPUT_PATH.read_bytes())
    reference = run_reference(config)
    observed = spatial_curve_value(
        100, reference["times"], np.zeros(100, dtype=np.float64)
    )
    np.testing.assert_allclose(
        observed,
        reference["finite_temperature_correlator_complex"],
        rtol=0.0,
        atol=5.0e-15,
    )


def test_complex_curve_jacobian_matches_all_small_coordinates():
    length = 8
    times = np.linspace(0.0, 2.0, 13)
    point = np.asarray(
        [0.01, -0.006, 0.004, -0.008, 0.003, 0.005, -0.002, 0.007]
    )
    result = spatial_curve_and_jacobian(
        length, times, point, inverse_temperature=5.0
    )
    step = 1.0e-5
    reference = np.empty_like(result.complex_curve_jacobian)
    for coordinate in range(point.size):
        displacement = np.zeros_like(point)
        displacement[coordinate] = step
        reference[:, coordinate] = (
            spatial_curve_value(
                length,
                times,
                point + displacement,
                inverse_temperature=5.0,
            )
            - spatial_curve_value(
                length,
                times,
                point - displacement,
                inverse_temperature=5.0,
            )
        ) / (2.0 * step)
    np.testing.assert_allclose(
        result.complex_curve_jacobian,
        reference,
        atol=5.0e-10,
        rtol=5.0e-9,
    )


def test_strong_loss_gradient_matches_full_jacobian_without_constructing_it():
    length = 8
    times = np.linspace(0.0, 2.0, 17)
    point = np.asarray(
        [0.002, -0.003, 0.004, -0.005, 0.006, -0.007, 0.008, -0.009]
    )
    target = spatial_curve_value(
        length,
        times,
        -0.4 * point,
        inverse_temperature=6.0,
    ).real
    full = spatial_loss_and_gradient(
        length,
        times,
        point,
        target,
        inverse_temperature=6.0,
    )
    strong = spatial_strong_loss_and_gradient(
        length,
        times,
        point,
        target,
        inverse_temperature=6.0,
    )
    assert strong.objective == pytest.approx(full.objective, abs=2.0e-16)
    np.testing.assert_allclose(
        strong.gradient, full.gradient, atol=2.0e-15, rtol=2.0e-12
    )
    assert strong.operation_counts["loss_sensitivity_matrix_count"] == 1
    assert strong.operation_counts["complete_curve_jacobian_constructed"] == 0
    assert strong.operation_counts[
        "final_hamiltonian_direction_contraction_count"
    ] == point.size


def test_bounded_checker_covers_all_coordinates_mixed_direction_and_mutants(
    bounded_receipt,
):
    bounded = bounded_receipt["bounded_all_coordinate_check"]
    assert bounded["scale"] == {
        "site_count": 16,
        "control_count": 16,
        "time_count": 61,
    }
    assert bounded["all_checks_passed"] is True
    assert all(bounded["checks"].values())
    assert len(bounded["gradient"]) == 16
    assert len(bounded["coordinate_max_abs_errors"]) == 5
    assert len(bounded["mixed_direction_abs_errors"]) == 5
    assert bounded["best_coordinate_error"] < 2.0e-8
    assert bounded["best_mixed_direction_error"] < 2.0e-8
    assert bounded_receipt["host_forward_binding"][
        "zero_spatial_controls_recover_frozen_forward"
    ] is True
    assert bounded_receipt["full_scale_complete"] is False
    assert bounded_receipt["performance_measured"] is False
    assert bounded_receipt["formal_resource_window"] is None


def test_formal_scales_cannot_run_without_verified_resource_window():
    with pytest.raises(
        Q07SpatialDefinitionError, match="verified resource window"
    ):
        _checker_module().build_receipt(formal_full_scales=True)


def test_frozen_formal_receipt_recomputes_every_recorded_scientific_field():
    raw = FORMAL_RECEIPT_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FORMAL_RECEIPT_SHA256
    frozen = json.loads(raw)
    resource = frozen["formal_resource_window"]
    assert resource["shared_lock"] == "codex-quspin-workflows-resource.lock"
    assert resource["observation_interval_seconds"] >= 15.0
    observed_at = [
        datetime.fromisoformat(row["observed_at_utc"])
        for row in resource["observations"]
    ]
    # Resource admission is based on the recorded monotonic interval.  UTC is
    # audit metadata and can be disciplined by WSL while the process runs.
    assert observed_at[1] > observed_at[0]
    assert resource["swap_writes_observed_between_checks"] is False
    assert all(
        not row["unrelated_processes_at_or_above_4_GiB"]
        for row in resource["observations"]
    )

    recomputed = _checker_module().build_receipt(
        formal_full_scales=True,
        resource_window=resource,
    )
    assert recomputed.keys() == frozen.keys()

    def compare(recorded, current, path="receipt"):
        if isinstance(recorded, dict):
            assert isinstance(current, dict), path
            assert recorded.keys() == current.keys(), path
            for key in recorded:
                compare(recorded[key], current[key], f"{path}.{key}")
        elif isinstance(recorded, list):
            assert isinstance(current, list), path
            assert len(recorded) == len(current), path
            for index, (left, right) in enumerate(zip(recorded, current)):
                compare(left, right, f"{path}[{index}]")
        elif isinstance(recorded, float):
            assert current == pytest.approx(
                recorded, rel=1.0e-10, abs=5.0e-14
            ), path
        else:
            assert current == recorded, path

    compare(frozen, recomputed)
    assert frozen["full_scale_complete"] is True
    assert [
        row["scale"]["control_count"] for row in frozen["full_scale_checks"]
    ] == [16, 100]
    assert all(
        all(row["checks"].values()) for row in frozen["full_scale_checks"]
    )


def test_frozen_formal_receipt_contains_no_local_absolute_path_or_credential():
    receipt_text = FORMAL_RECEIPT_PATH.read_text(encoding="utf-8")
    lowered = receipt_text.lower()
    path_markers = tuple(
        "/" + component + "/" for component in ("home", "mnt", "tmp")
    ) + ("file" + "://",)
    for marker in path_markers:
        assert marker not in receipt_text
    credential_markers = (
        "private" + "_token",
        "access" + "_token",
        "authorization:" + " bearer",
        "gl" + "pat-",
        "secret" + "_key",
    )
    for marker in credential_markers:
        assert marker not in lowered


def test_loss_rejects_invalid_target_and_weights():
    times = np.linspace(0.0, 1.0, 7)
    point = np.zeros(4)
    with pytest.raises(Q07SpatialDefinitionError, match="target_curve"):
        spatial_loss_and_gradient(8, times, point, np.zeros(6))
    with pytest.raises(Q07SpatialDefinitionError, match="weights"):
        spatial_loss_and_gradient(
            8,
            times,
            point,
            np.zeros(7),
            weights=np.asarray([1.0, 1.0, -1.0, 1.0, 1.0, 1.0, 1.0]),
        )


@pytest.mark.parametrize(
    ("length", "count"),
    [(5, 4), (2, 2), (8, 0), (8, 9), (True, 1), (8, True)],
)
def test_invalid_basis_dimensions_are_rejected(length, count):
    with pytest.raises(Q07SpatialDefinitionError):
        periodic_bond_control_basis(length, count)


def test_reference_and_checker_do_not_import_quspin_jax_or_candidate_modules():
    for path in (SOURCE_PATH, CHECKER_PATH):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".", 1)[0])
        assert "quspin" not in roots
        assert "jax" not in roots
        assert not any("candidate" in name.lower() for name in roots)
        text = path.read_text(encoding="utf-8")
        assert "/home/" not in text
        assert "/mnt/" not in text
