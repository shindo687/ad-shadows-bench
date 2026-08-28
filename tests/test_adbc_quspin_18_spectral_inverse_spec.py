"""Structural tests for the Candidate-independent Q18 spectral inverse spec.

These tests read only the specification, schema, documentation, and already
frozen Q18 provenance artifacts.  They do not import, inspect, or execute an
automatic-differentiation Candidate, run QuSpin, or measure performance.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "benchmark/adbc-quspin-18-spectral-inverse-v1.json"
SCHEMA_PATH = ROOT / "benchmark/adbc-quspin-18-spectral-inverse-v1.schema.json"
DOC_PATH = (
    ROOT
    / "docs/performance/quspin/adbc-quspin-18-spectral-inverse-v1.md"
)


def _spec() -> dict:
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


def _validator() -> jsonschema.Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _git_blob(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _must_reject(mutated: dict) -> None:
    with pytest.raises(jsonschema.ValidationError):
        _validator().validate(mutated)


def test_spec_validates_and_extension_remains_construction_only() -> None:
    spec = _spec()
    _validator().validate(spec)
    assert spec["problem_id"] == "ADBC-QUSPIN-18"
    assert spec["workflow_id"] == "QUSPIN-WF-15"
    assert spec["capability_extension_id"] == (
        "QUSPIN-WF-15-SPECTRAL-INVERSE-V1"
    )
    assert spec["source_workflow_status"] == (
        "candidate_independent_reproduction_passed_review_passed"
    )
    assert spec["capability_extension_workflow_status"] == "workflow_lead"
    assert spec["source_status_inheritance_forbidden"] is True
    assert spec["definition_status"] == (
        "candidate_independent_construction_spec_only"
    )
    assert spec["performance_release_ready"] is False
    assert spec[
        "representative_high_value_performance_application_established"
    ] is False
    assert spec["branch_distance_from_graded_domain"] == (
        "pending_until_release_scope_freeze"
    )


def test_candidate_and_governance_boundaries_are_explicit() -> None:
    spec = _spec()
    assert spec["candidate_boundary"] == {
        "candidate_accessed": False,
        "candidate_observations_used": False,
        "candidate_call_count": 0,
        "performance_measured": False,
        "official_performance_trial_count": 0,
    }
    assert spec["governance_review"] == {
        "status": "pending_upper_level_contract_review",
        "ad_bench_charter_available_in_this_workspace": False,
        "extraction_protocol_available_in_this_workspace": False,
        "required_before_formal_release": True,
    }
    classification = spec["companion_classification"]
    assert classification["classification"] == "helpful"
    assert classification["formal_release_decision_made"] is False
    assert classification["source_classification_inherited"] is False
    assert "solvable without" in classification["counterfactual_reason"]

    review = spec["independent_failure_review"]
    review_data = (ROOT / review["path"]).read_bytes()
    assert hashlib.sha256(review_data).hexdigest() == review["sha256"]
    assert _git_blob(review_data) == review["git_blob"]
    assert review["decision"] == "FAIL"
    assert review["receipt_modified_by_repair"] is False
    assert len(review["finding_ids"]) == 6


def test_host_identity_and_frozen_source_artifacts_are_exactly_bound() -> None:
    spec = _spec()
    assert spec["host_identity"] == {
        "name": "QuSpin",
        "version": "1.0.1",
        "repository": "https://github.com/QuSpin/QuSpin.git",
        "source_commit": "f0a5bf4adeb84a12855760059ee20078d2aa0d63",
        "source_tree": "ff0516a4ef8a97222c470569bc83a80d9a8f3cfb",
        "source_tag": "v1.0.1",
        "license": "BSD-3-Clause",
        "license_file": "LICENSE.rst",
        "environment_status": (
            "source_Q18_forward_reproduction_recorded; "
            "spectral_inverse_extension_environment_pending_exact_freeze"
        ),
    }

    artifacts = spec["provenance_quartet"]["executable_workflow_artifact"]
    for key in (
        "source_workflow_spec",
        "source_input",
        "source_reproduction_contract",
        "source_calibration",
        "source_independent_review",
        "source_identity_review",
    ):
        binding = artifacts[key]
        data = (ROOT / binding["path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == binding["sha256"]
        assert _git_blob(data) == binding["git_blob"]

    assert artifacts["spectral_inverse_extension_execution"] == {
        "status": "pending",
        "exact_commit_and_tree_binding": (
            "pending_after_candidate_independent_numeric_calibration_and_review"
        ),
    }


def test_final_paper_v2_is_numeric_authority_and_wtn_v1_is_isolated() -> None:
    spec = _spec()
    science = spec["provenance_quartet"]["primary_science"]
    assert science["doi"] == "10.1103/PhysRevB.108.085407"
    assert science["arxiv"] == "2212.08772v2"

    isolation = spec["version_isolation"]
    assert isolation["authoritative_parameters_meV"] == {
        "J1": -0.101,
        "J2": 0.021,
        "A": 0.05,
    }
    early = isolation["wtn_early_arxiv_v1_values_forbidden_for_numeric_use"]
    assert early == {
        "J1_approximately_kelvin": -0.9,
        "J2_approximately_kelvin": 4.3,
        "allowed_role": "workflow_discovery_context_only",
        "may_seed_targets_domains_windows_or_expected_results": False,
    }
    assert isolation["mixed_v1_v2_parameter_set_is_valid"] is False
    assert spec["provenance_quartet"]["discovery_connection"]["role"] == (
        "workflow_discovery_and_paper_identity_only_not_numeric_authority"
    )


def test_inverse_is_honestly_separated_from_the_reproduced_paper_workflow() -> None:
    source = _spec()["source_scope"]
    assert "inverse recovery of J1, J2, or A" in source[
        "not_supported_by_final_primary_source"
    ]
    assert "the P6 and P12 parameter families" in source[
        "not_supported_by_final_primary_source"
    ]
    assert "the L2 and L6 system-size proposals" in source[
        "not_supported_by_final_primary_source"
    ]
    statement = source["extension_statement"]
    assert "synthetic inverse extension" in statement
    assert "not a parameter-inversion result reported in the paper" in statement
    assert "not a fit to raw experimental STM data" in statement


def test_Hamiltonian_basis_and_spectral_consumer_are_complete() -> None:
    spec = _spec()
    system = spec["system_definition"]
    assert system["base_hamiltonian_formula"] == (
        "H=sum_(i=0)^(L-2) J1_i S_i dot S_(i+1) + "
        "sum_(i=0)^(L-3) J2_i S_i dot S_(i+2) + "
        "sum_(i=0)^(L-1) A_i (S_i^z)^2"
    )
    assert system["exchange_formula"] == (
        "S_i dot S_j=S_i^z S_j^z+"
        "(S_i^+ S_j^-+S_i^- S_j^+)/2"
    )
    assert system["P12_L4_extension_formula"] == (
        "H_P12=sum_((i,j) in NN) [J1xy_ij*(S_i^+ S_j^-+S_i^- S_j^+)/2+"
        "J1z_ij*S_i^z*S_j^z] + sum_((i,j) in NNN) "
        "[J2xy_ij*(S_i^+ S_j^-+S_i^- S_j^+)/2+J2z_ij*S_i^z*S_j^z] + "
        "A_end*((S_0^z)^2+(S_3^z)^2) + "
        "A_inner*((S_1^z)^2+(S_2^z)^2)"
    )
    assert system["local_spin"] == "7/2"
    assert system["local_dimension"] == 8
    assert system["boundary"] == "open"
    assert system["external_field"] == 0.0
    assert system["total_Sz_conserved"] is True
    assert system["paper_site_count"] == 4
    assert system["paper_hilbert_dimension"] == 4096
    assert system["successive_raising_orders"] == [1, 2, 3, 4]
    coordinate = system["inverse_spectral_coordinate_contract"]
    assert coordinate == {
        "dimensionless_coordinate": "x",
        "x_minimum": 0.0,
        "x_maximum": 5.5,
        "point_count": 5501,
        "physical_energy_grid_formula": "omega=x*E_scale_star",
        "gaussian_fwhm_formula": "FWHM=0.02*E_scale_star",
        "energy_scale_freeze_rule": (
            "E_scale_star must be frozen in each Candidate-independent "
            "target manifest before target generation"
        ),
        "P3_L4_E_scale_star_meV": 0.101,
        "P3_L4_scale_authority": (
            "E_scale_star=abs(J1_star)=0.101 meV from the final "
            "DOI/arXiv-v2 target"
        ),
        "current_optimization_J1_changes_grid_or_fwhm": False,
        "grid_and_fwhm_derivatives_with_respect_to_current_J1": 0.0,
    }

    flow = spec["producer_consumer_contract"]
    assert flow["scientific_consumer_requires_all_three_observation_families"]
    assert flow["partial_consumer_is_not_comparable"]
    assert flow["forward_chain"][-1] == (
        "externally_recompute_complete_outputs_at_the_recovered_parameters"
    )


def test_parameter_families_are_explicit_nested_scientific_extensions() -> None:
    families = _spec()["parameter_families"]
    assert families["P3"]["parameter_names"] == ["J1", "J2", "A"]
    assert families["P3"]["paper_supported"] is True
    assert families["P3"]["paper_anchor_meV"] == [-0.101, 0.021, 0.05]
    assert families["P3"]["execution_registration"] == (
        "registered_for_correctness_at_L4_only"
    )
    assert families["P6"]["parameter_names"] == [
        "J1_01",
        "J1_12",
        "J1_23",
        "J2_02",
        "J2_13",
        "A",
    ]
    assert families["P6"]["paper_supported"] is False
    assert families["P6"]["execution_registration"] == (
        "proposed_not_registered_for_execution"
    )
    assert len(families["P12"]["parameter_names"]) == 12
    assert len(set(families["P12"]["parameter_names"])) == 12
    assert families["P12"]["paper_supported"] is False
    assert families["P12"]["execution_registration"] == (
        "proposed_not_registered_for_execution"
    )
    assert "transverse" in families["P12"]["definition"]
    assert "longitudinal" in families["P12"]["definition"]
    assert "A_end=A_inner=A" in families["P12"]["P3_embedding"]


def test_synthetic_target_is_complete_but_not_yet_numerically_released() -> None:
    target = _spec()["synthetic_target_contract"]
    assert target["target_kind"] == (
        "noiseless_candidate_independent_forward_generated_synthetic_target"
    )
    assert target["P3_L4_parameter_authority"] == (
        "final DOI/arXiv v2 coefficients only"
    )
    assert target["P3_L4_target_parameter_vector_meV"] == [
        -0.101,
        0.021,
        0.05,
    ]
    assert len(target["observation_families"]) == 3
    assert all(
        word in " ".join(target["observation_families"])
        for word in ("complete", "multiplicities", "one through four", "5501")
    )
    assert target["inverse_target_manifest_status"] == (
        "pending_candidate_independent_numeric_calibration"
    )
    for key in ("P6_target_rule", "P12_target_rule", "L2_target_rule", "L6_target_rule"):
        assert target[key] == (
            "proposed_not_registered_for_execution; complete numeric target "
            "is NO_MEASURED_BASIS"
        )
    assert target["experimental_data_claimed"] is False
    assert target["paper_reported_inverse_result_claimed"] is False
    assert target["candidate_output_may_define_or_update_target"] is False


def test_degenerate_subspace_outputs_are_rotation_invariant() -> None:
    contract = _spec()["degenerate_subspace_contract"]
    assert contract["simple_spectrum_assumed"] is False
    assert contract["excitation_hamiltonian"] == "K=H-E_g*I"
    assert contract["cluster_projector"] == (
        "P_c=sum_(a in cluster c) |v_a><v_a|"
    )
    assert contract["cluster_weight"] == "w_(c,n)=<r_n|P_c|r_n>"
    assert "r=1,...,d_c" in contract["cluster_energy_invariants"]
    assert "Tr(P_c K^r)" in contract["cluster_energy_invariants"]
    assert "determine its excitation-energy multiset" in contract[
        "cluster_energy_invariants"
    ]
    assert contract["excitation_hamiltonian_directional_derivative"] == (
        "D K[Delta theta]=D H[Delta theta]-D E_g[Delta theta]*I"
    )
    assert "DK includes -D E_g*I" in contract[
        "cluster_trace_directional_derivative"
    ]
    assert contract["ground_energy_derivative_must_be_included"] is True
    assert "complete cluster-aggregated spectral measure" in contract[
        "broadened_profile"
    ]
    assert "contour_integral" in contract["projector_directional_derivative"]
    assert "R(z) DeltaH R(z)" in contract["projector_directional_derivative"]
    assert "unordered eigenvalues" in contract[
        "within_cluster_first_order_splitting"
    ]
    assert "not represented as an ordinary linear Jacobian" in contract[
        "within_cluster_first_order_splitting"
    ]
    assert contract[
        "ordered_eigenvector_columns_are_scientific_outputs"
    ] is False
    assert contract[
        "phase_or_basis_dependent_vector_derivatives_are_accepted"
    ] is False
    assert contract[
        "ground_state_and_ground_energy_response_included_in_all_dependent_derivatives"
    ] is True
    assert contract["cluster_gap_threshold"] == "NO_MEASURED_BASIS"


def test_valid_domain_rejects_crossings_and_arbitrary_vector_derivatives() -> None:
    domain = _spec()["valid_domain"]
    branch = domain["L4_P3_physical_branch"]
    assert "J1 is negative" in branch
    assert "J2 is nonnegative" in branch
    assert "A is nonnegative" in branch
    assert "every registered low-energy cluster remains separated" in branch[-1]
    assert domain["ordinary_derivative_claim_allowed_on_boundaries"] is False
    assert domain[
        "odd_site_single_non_degenerate_Sz_zero_ground_claim_allowed"
    ] is False
    assert domain[
        "odd_site_counts_forbidden_for_this_single_ground_state_consumer"
    ] == [3, 5]
    assert "Kramers degeneracy" in domain["half_integer_zero_field_parity_rule"]
    assert "never report an ordinary derivative" in domain["boundary_behavior"]
    assert set(domain["discrete_or_nondifferentiable_boundaries"]) == {
        "ground-state branch change or ground-state degeneracy",
        "registered cluster merge or split",
        "change of total-Sz block membership",
        "change of L, local spin, boundary condition, raising site, or raising order",
    }


def test_complete_outputs_cannot_collapse_to_peaks_objective_or_gradient() -> None:
    outputs = _spec()["scientific_outputs"]
    correctness = outputs["correctness_archive_L4_P3"]
    performance = outputs["performance_scientific_comparison"]
    assert len(correctness) == len(set(correctness)) == 13
    assert len(performance) == len(set(performance)) == 9
    required_correctness_fragments = (
        "complete_4096_by_4096_Hermitian_Hamiltonian",
        "all_4096_absolute_eigenvalues_as_non_objective_forward_receipt_and_all_excitation_energies",
        "all_cluster_aggregated_local_raising_weights_for_orders_one_through_four",
        "all_four_5501_point_broadened_profiles",
        "complete_parameter_gradient",
    )
    assert all(fragment in correctness for fragment in required_correctness_fragments)
    assert "external_recomputation_of_all_scientific_outputs_at_recovered_parameters" in performance
    assert outputs["partial_spectrum_peak_list_only_is_complete"] is False
    assert outputs["objective_or_gradient_only_is_complete"] is False
    assert outputs["outputs_must_be_identical_between_AD_and_non_AD_methods"]
    legacy = outputs["legacy_forward_per_eigenstate_weight_artifact"]
    assert legacy["authoritative_inverse_scientific_output"] is False
    assert legacy["per_eigenvector_weight_derivative_allowed"] is False
    assert "K=H-E_g*I" in legacy["absolute_eigenvalues_role"]


def test_objective_and_optimizer_are_fair_and_numerically_pending() -> None:
    spec = _spec()
    objective = spec["objective_contract"]
    assert all(symbol in objective["formula"] for symbol in ("W_E", "W_w", "W_I"))
    assert "complete registered cluster" in objective["energy_feature_m"]
    assert "Tr(P_c*(H-E_g*I)^r)" in objective["energy_feature_m"]
    assert "D E_g is included" in objective["energy_feature_m"]
    assert "all cluster-aggregated weights" in objective["weight_feature_w"]
    assert "all samples of all four" in objective["profile_feature_I"]
    assert objective["normalization_and_weight_matrices"] == "NO_MEASURED_BASIS"
    assert objective["same_objective_for_AD_and_non_AD_methods"] is True
    assert objective["external_recomputation_required"] is True
    assert objective["objective_numeric_definition_ready"] is False

    optimizer = spec["optimizer_contract"]
    assert optimizer["algorithm_family"] == (
        "deterministic_bound_constrained_L_BFGS_B"
    )
    assert optimizer[
        "same_implementation_and_settings_for_AD_and_non_AD_methods"
    ] is True
    assert optimizer["multistart_required"] is True
    for key in (
        "initial_points",
        "numeric_parameter_bounds",
        "gradient_tolerance",
        "objective_tolerance",
        "iteration_limit",
    ):
        assert optimizer[key] == "NO_MEASURED_BASIS"
    assert optimizer["optimizer_numeric_definition_ready"] is False


def test_strong_baseline_is_block_subspace_perturbation_not_finite_difference() -> None:
    spec = _spec()
    baseline = spec["strong_non_ad_baseline"]
    assert baseline["name"] == (
        "exact_total_Sz_block_eigensubspace_perturbation"
    )
    assert "Hermitian eigensubspace perturbation" in baseline["method"]
    assert "Hellmann-Feynman" in baseline["isolated_level_rule"]
    assert "Kato spectral-projector perturbation" in baseline[
        "degenerate_cluster_rule"
    ]
    assert baseline["same_forward_model_required"] is True
    assert baseline["same_total_Sz_blocks_required"] is True
    assert baseline[
        "same_target_objective_optimizer_starts_bounds_and_stopping_required"
    ] is True
    assert baseline["same_saved_scientific_outputs_required"] is True
    assert baseline["dense_unblocked_diagonalization_is_the_strong_baseline"] is False
    assert baseline["implementation_status"].endswith("implementation_pending")
    assert baseline["implementation_status_semantics"] == (
        "scientific_specification_repair_complete_implementation_stage_not_started"
    )
    assert baseline["independent_numeric_implementation_review_status"] == "pending"
    assert baseline[
        "performance_release_allowed_while_implementation_or_review_is_pending"
    ] is False

    finite_difference = spec["finite_difference_correctness_check"]
    assert finite_difference["role"] == (
        "correctness_check_only_not_performance_baseline"
    )
    assert finite_difference["may_support_acceleration_claim"] is False
    assert finite_difference["may_support_newly_tractable_claim_by_failure"] is False
    assert finite_difference["step_ladder"] == "NO_MEASURED_BASIS"
    assert finite_difference["acceptance_windows"] == "NO_MEASURED_BASIS"


def test_execution_registration_separates_L4_P3_from_scale_proposals() -> None:
    spec = _spec()
    registration = spec["execution_registration"]
    assert registration["executable_correctness_scale_count"] == 1
    assert registration["executable_correctness_scales"] == [
        {
            "name": "L4_P3",
            "site_count": 4,
            "hilbert_space_dimension": 4096,
            "control_count": 3,
            "status": "registered_for_correctness_execution",
            "enabled_for_official_timing": False,
        }
    ]

    proposed = registration["proposed_not_registered_for_execution"]
    assert [point["name"] for point in proposed] == [
        "L4_P6",
        "L4_P12",
        "L2_P3",
        "L6_P3",
    ]
    assert [(point["site_count"], point["hilbert_space_dimension"]) for point in proposed] == [
        (4, 4096),
        (4, 4096),
        (2, 64),
        (6, 262144),
    ]
    required_missing = {
        "complete_numeric_target",
        "cluster_partition",
        "positive_cluster_gap",
        "bounded_differentiable_neighborhood",
    }
    assert all(set(point["missing"]) == required_missing for point in proposed)
    assert all(
        point["status"] == "proposed_not_registered_for_execution"
        for point in proposed
    )
    assert all(point["enabled_for_official_timing"] is False for point in proposed)
    assert registration["executable_performance_scale_count"] == 0

    scaling = spec["scaling_axes"]
    assert scaling["registration_status"] == "not_registered"
    assert scaling["registered_axis_count"] == 0
    assert scaling["registered_scale_count"] == 0
    assert scaling["parameter_count_proposal"]["proposed_points"] == [
        "L4_P6",
        "L4_P12",
    ]
    assert scaling["even_system_size_proposal"]["proposed_points"] == [
        "L2_P3",
        "L6_P3",
    ]
    assert scaling["formal_scaling_measurement_count"] == 0


def test_all_performance_claims_and_measurement_remain_disabled() -> None:
    spec = _spec()
    claims = spec["claim_registration"]
    assert claims["claims_to_evaluate_after_release"] == [
        "acceleration",
        "scaling",
        "newly_tractable",
    ]
    assert "P3/P6/P12" in claims["scaling_rule"]
    assert "L2/L4/L6" in claims["scaling_rule"]
    assert "insufficient" in claims["newly_tractable_rule"]
    assert claims["claims_enabled"] is False
    assert claims["formal_performance_measurements_completed"] == 0
    assert claims["formal_scaling_registrations_completed"] == 0

    measurement = spec["measurement_contract"]
    assert measurement["status"].startswith("disabled_until_")
    assert measurement["warmup_enabled"] is False
    assert measurement["timing_enabled"] is False
    assert measurement["scaling_measurement_enabled"] is False
    assert measurement["new_tractability_measurement_enabled"] is False
    assert measurement["official_trial_count"] == 0
    for key in (
        "wall_time_budget",
        "memory_budget",
        "paired_repeat_count",
        "thread_environment_and_machine_identity",
    ):
        assert measurement[key] == "NO_MEASURED_BASIS"
    assert measurement["construction_machine_observations_are_scores"] is False


def test_release_capability_is_candidate_independent_and_not_module_bound() -> None:
    requirements = _spec()["release_capability_requirements"]
    assert requirements["candidate_independent"] is True
    assert requirements[
        "bound_to_current_candidate_version_or_module_layout"
    ] is False
    assert len(requirements["required_public_capabilities"]) == 6
    joined = " ".join(requirements["required_public_capabilities"])
    assert "degenerate clusters" in joined
    assert "forward- or reverse-mode derivatives" in joined
    assert "external scientific recomputation" in joined
    assert requirements["not_required"] == [
        "a particular package name",
        "a particular Python module path",
        "the interface names of any present Candidate",
        "ordered derivatives of arbitrary vectors inside a degenerate eigenspace",
    ]
    assert requirements["release_interface_mapping_status"] == "pending"


def test_negative_mutation_set_covers_science_fairness_and_governance() -> None:
    mutations = _spec()["negative_mutations"]
    ids = [mutation["id"] for mutation in mutations]
    assert len(ids) == len(set(ids)) == 18
    assert set(ids) == {
        "use_wtn_v1_parameters",
        "mix_v1_v2_parameters",
        "simple_spectrum_assumption",
        "rotate_degenerate_basis",
        "drop_low_energy_cluster",
        "drop_raising_order",
        "alter_broadening",
        "wrong_Hamiltonian_term",
        "finite_difference_as_strong_baseline",
        "enable_uncalibrated_timing",
        "candidate_defined_target_or_window",
        "odd_L_single_Sz_zero_ground",
        "absolute_energy_cluster_trace",
        "omit_ground_energy_derivative",
        "current_J1_rescales_spectral_grid",
        "per_eigenvector_weight_as_inverse_output",
        "execute_unregistered_proposed_scale",
        "release_with_pending_strong_baseline",
    }
    rejection_stages = {mutation["required_rejection"] for mutation in mutations}
    assert {
        "source_version_gate",
        "degenerate_subspace_gate",
        "rotation_invariance_gate",
        "complete_output_gate",
        "consumer_identity_gate",
        "Hamiltonian_identity_gate",
        "baseline_strength_gate",
        "measurement_gate",
        "candidate_independence_gate",
        "physical_domain_gate",
        "excitation_energy_semantics_gate",
        "fixed_consumer_coordinate_gate",
        "execution_registration_gate",
        "baseline_readiness_gate",
    } <= rejection_stages


def test_blockers_nonclaims_and_application_risk_are_honest() -> None:
    spec = _spec()
    risk = spec["representative_application_risk"]
    assert risk["status"] == (
        "scientifically_representative_high_value_candidate_not_yet_a_"
        "proven_performance_application"
    )
    assert "remains unmeasured" in risk["performance_value_hypothesis"]
    assert len(risk["principal_risks"]) == 4

    blockers = " ".join(spec["current_blockers"])
    assert "NO_MEASURED_BASIS" in blockers
    assert "not been implemented" in blockers
    assert "passing independent non-constructor re-review" in blockers
    assert "no official performance measurement" in blockers

    nonclaims = " ".join(spec["nonclaims"])
    for statement in (
        "does not read, run, grade, or describe",
        "did not report recovery",
        "not raw STM experimental data",
        "not numeric evidence",
        "No acceleration",
        "not formal performance results",
        "not yet a representative high-value performance application claim",
    ):
        assert statement in nonclaims


def test_schema_rejects_critical_contradictory_mutations() -> None:
    mutations: list[dict] = []

    changed = deepcopy(_spec())
    changed["candidate_boundary"]["candidate_accessed"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["source_status_inheritance_forbidden"] = False
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["performance_release_ready"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["representative_high_value_performance_application_established"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["version_isolation"]["authoritative_parameters_meV"]["J1"] = -0.9
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["version_isolation"][
        "wtn_early_arxiv_v1_values_forbidden_for_numeric_use"
    ]["may_seed_targets_domains_windows_or_expected_results"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["source_scope"]["not_supported_by_final_primary_source"].remove(
        "inverse recovery of J1, J2, or A"
    )
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["degenerate_subspace_contract"]["simple_spectrum_assumed"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["degenerate_subspace_contract"][
        "ordered_eigenvector_columns_are_scientific_outputs"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["parameter_families"]["P12"]["paper_supported"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["synthetic_target_contract"]["experimental_data_claimed"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["objective_contract"]["normalization_and_weight_matrices"] = [1.0]
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["optimizer_contract"]["initial_points"] = [[-0.1, 0.02, 0.05]]
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["strong_non_ad_baseline"]["name"] = "coordinate_finite_difference"
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["finite_difference_correctness_check"][
        "may_support_acceleration_claim"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["execution_registration"]["executable_correctness_scales"][0][
        "enabled_for_official_timing"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["measurement_contract"]["timing_enabled"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["claim_registration"]["claims_enabled"] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["release_capability_requirements"][
        "bound_to_current_candidate_version_or_module_layout"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["negative_mutations"].pop()
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["unexpected_claim"] = "performance is established"
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["valid_domain"][
        "odd_site_single_non_degenerate_Sz_zero_ground_claim_allowed"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["valid_domain"][
        "odd_site_counts_forbidden_for_this_single_ground_state_consumer"
    ] = [5]
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["degenerate_subspace_contract"]["excitation_hamiltonian"] = "K=H"
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["degenerate_subspace_contract"]["cluster_energy_invariants"] = (
        "use absolute-energy traces Tr(P_c H^r)"
    )
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["degenerate_subspace_contract"][
        "ground_energy_derivative_must_be_included"
    ] = False
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["system_definition"]["inverse_spectral_coordinate_contract"][
        "current_optimization_J1_changes_grid_or_fwhm"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["scientific_outputs"]["legacy_forward_per_eigenstate_weight_artifact"][
        "authoritative_inverse_scientific_output"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["scaling_axes"]["registration_status"] = "registered"
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["strong_non_ad_baseline"][
        "performance_release_allowed_while_implementation_or_review_is_pending"
    ] = True
    mutations.append(changed)

    changed = deepcopy(_spec())
    changed["independent_failure_review"]["decision"] = "PASS"
    mutations.append(changed)

    assert len(mutations) == 31
    for mutation in mutations:
        _must_reject(mutation)


def test_r1_fail_01_odd_half_integer_chains_are_rejected() -> None:
    spec = _spec()
    prohibited = spec["execution_registration"][
        "prohibited_odd_site_scales_for_single_ground_state_consumer"
    ]
    assert [(item["name"], item["site_count"]) for item in prohibited] == [
        ("L3_P3", 3),
        ("L5_P3", 5),
    ]
    assert all("Kramers-degenerate" in item["reason"] for item in prohibited)
    changed = deepcopy(spec)
    changed["valid_domain"][
        "odd_site_single_non_degenerate_Sz_zero_ground_claim_allowed"
    ] = True
    _must_reject(changed)
    changed = deepcopy(spec)
    changed["scaling_axes"]["even_system_size_proposal"]["proposed_points"] = [
        "L3_P3",
        "L5_P3",
    ]
    _must_reject(changed)


def test_r1_fail_02_pending_strong_baseline_blocks_release() -> None:
    spec = _spec()
    baseline = spec["strong_non_ad_baseline"]
    assert baseline["implementation_status"].endswith("implementation_pending")
    assert baseline["independent_numeric_implementation_review_status"] == "pending"
    assert spec["performance_release_ready"] is False
    changed = deepcopy(spec)
    changed["strong_non_ad_baseline"][
        "performance_release_allowed_while_implementation_or_review_is_pending"
    ] = True
    _must_reject(changed)


def test_r1_fail_03_energy_invariants_use_K_and_include_ground_energy_response() -> None:
    spec = _spec()
    contract = spec["degenerate_subspace_contract"]
    assert contract["excitation_hamiltonian"] == "K=H-E_g*I"
    assert "Tr(P_c K^r)" in contract["cluster_energy_invariants"]
    assert "-D E_g[Delta theta]*I" in contract[
        "excitation_hamiltonian_directional_derivative"
    ]
    assert contract["ground_energy_derivative_must_be_included"] is True
    changed = deepcopy(spec)
    changed["degenerate_subspace_contract"][
        "excitation_hamiltonian_directional_derivative"
    ] = "D K[Delta theta]=D H[Delta theta]"
    _must_reject(changed)


def test_r1_fail_04_spectral_grid_and_width_use_frozen_target_scale() -> None:
    spec = _spec()
    coordinate = spec["system_definition"]["inverse_spectral_coordinate_contract"]
    assert (coordinate["x_minimum"], coordinate["x_maximum"], coordinate["point_count"]) == (
        0.0,
        5.5,
        5501,
    )
    assert coordinate["P3_L4_E_scale_star_meV"] == 0.101
    assert coordinate["physical_energy_grid_formula"] == "omega=x*E_scale_star"
    assert coordinate["gaussian_fwhm_formula"] == "FWHM=0.02*E_scale_star"
    assert coordinate["current_optimization_J1_changes_grid_or_fwhm"] is False
    changed = deepcopy(spec)
    changed["synthetic_target_contract"]["spectral_scale_contract"][
        "current_J1_may_rescale_grid_or_fwhm_during_optimization"
    ] = True
    _must_reject(changed)


def test_r1_fail_05_only_cluster_aggregated_weights_are_authoritative() -> None:
    spec = _spec()
    outputs = spec["scientific_outputs"]
    archive = outputs["correctness_archive_L4_P3"]
    assert "all_cluster_aggregated_local_raising_weights_for_orders_one_through_four" in archive
    assert all("full_4096_entry_local_raising_weight_rows" not in item for item in archive)
    legacy = outputs["legacy_forward_per_eigenstate_weight_artifact"]
    assert legacy["authoritative_inverse_scientific_output"] is False
    assert legacy["per_eigenvector_weight_derivative_allowed"] is False
    changed = deepcopy(spec)
    changed["scientific_outputs"]["legacy_forward_per_eigenstate_weight_artifact"][
        "per_eigenvector_weight_derivative_allowed"
    ] = True
    _must_reject(changed)


def test_r1_fail_06_only_L4_P3_is_registered_for_correctness_execution() -> None:
    spec = _spec()
    registration = spec["execution_registration"]
    assert registration["executable_correctness_scale_count"] == 1
    assert [item["name"] for item in registration["executable_correctness_scales"]] == [
        "L4_P3"
    ]
    assert [
        item["name"] for item in registration["proposed_not_registered_for_execution"]
    ] == ["L4_P6", "L4_P12", "L2_P3", "L6_P3"]
    assert spec["scaling_axes"]["registered_axis_count"] == 0
    assert spec["scaling_axes"]["registered_scale_count"] == 0
    changed = deepcopy(spec)
    changed["scaling_axes"]["registered_axis_count"] = 2
    _must_reject(changed)


def test_document_states_science_boundaries_formulas_and_pending_work() -> None:
    text = DOC_PATH.read_text(encoding="utf-8")
    for heading in (
        "## 当前状态和适用边界",
        "## 数值权威和早期来源隔离",
        "## 科研问题和生产者—消费者流程",
        "## Hamiltonian、基矢和系统范围",
        "## 合成目标的边界",
        "## 简并子空间的值和导数定义",
        "## 参数域和参数数目",
        "## 完整输出合同",
        "## 目标函数和优化器",
        "## 强非自动微分对照和有限差分的角色",
        "## 正确性规模和性能规模登记",
        "## 负向变异和发布前门槛",
        "## 候选软件包无关的发布能力",
        "## 当前未声明事项",
    ):
        assert heading in text

    for fragment in (
        "J1 = -0.101 meV",
        "J2 = 0.021 meV",
        "A = 0.05 meV",
        "arXiv `2212.08772v2`",
        "只证明",
        "不能提供本题的目标数值",
        "反演任务本身是新增的合成科研任务",
        "本题明确不假定简单谱",
        "P_c = sum_(a in c) |v_a><v_a|",
        "K=H-E_g I",
        "D K[Delta theta] = D H[Delta theta] - D E_g[Delta theta] I",
        "E_scale_star=|J1_star|=0.101 meV",
        "优化过程中的当前",
        "逐列权重及其逐列导数不是反演科学输出",
        "总 `Sz` 精确分块本征子空间微扰",
        "中心有限差分只用于正确性检查",
        "`L2/P3`、`L6/P3`",
        "64、262,144 维",
        "`L=3` 和 `L=5` 不能声称具有唯一的",
        "正式登记的规模轴数为 0",
        "所有点的 `enabled_for_official_timing=false`",
        "正式性能测量次数为 0",
    ):
        assert fragment in text


def test_public_spec_material_has_no_current_candidate_identity_or_timing() -> None:
    material = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (SPEC_PATH, SCHEMA_PATH, DOC_PATH)
    ).lower()
    forbidden_current_identity_markers = (
        "quspin" + "-ad",
        "quspin" + "_ad",
        "candidate" + "_v2",
        "candidate" + "-v2",
        "0." + "1.2",
    )
    assert all(marker not in material for marker in forbidden_current_identity_markers)
    assert '"official_performance_trial_count": 0' in material
    assert '"formal_performance_measurements_completed": 0' in material
    assert '"formal_scaling_registrations_completed": 0' in material
    assert '"registered_axis_count": 0' in material
    assert '"timing_enabled": false' in material
    assert '"paired_repeat_count": "no_measured_basis"' in material
