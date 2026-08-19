# AD shadow registry view v0

Status: `generated_non_authoritative` — deterministic public projection, not registry authority.

## Source ledger

| Kind | Locator | Revision | SHA-256 |
|---|---|---|---|
| `capability_matrix` | `benchmark/lcm-capability-matrix.json` | `518036b0c6c5dec4b894170117a3e69b82aac8fc` | `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` |
| `reviewed_relation_manifest` | `evidence/probes/2026-08-19-reviewed-relation-manifest.md` | `d33ac49df71e25ef7b834cf81bb3ee9664eed7d7` | `1fbbde562bf4aaa0eec6691ef4c2e5e0a2d7d124f8e158d83f2a0a91fe6d41d4` |
| `relation_review` | `evidence/probes/2026-08-19-reviewed-relation-manifest-review.md` | `d9b051eb3973f297263e3543dac503288e38c6ee` | `ba9584201d4ecf7403e42df576be166fe820b256849e76c5d213825af60f7768` |
| `problem_manifest` | `benchmark/problems.json` | `518036b0c6c5dec4b894170117a3e69b82aac8fc` | `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579` |
| `public_adapter_metadata` | `adapters/` | `518036b0c6c5dec4b894170117a3e69b82aac8fc` | `1dccf411f2ea77acef6327211aaa5c8b656ed6b1322f54da707ff1d77623d391` |
| `verified_snapshot_index` | `results/verified/` | `518036b0c6c5dec4b894170117a3e69b82aac8fc` | `2d8129661ce6fd7bbeabc15d1cb29bc6dc3671472e1dfb5ed41be80a165d125c` |

## Summary

- benchmark targets: 18
- capability candidates: 54 (QuSpin/FiPy first wave: 20)
- public task IDs from verified references: 1
- public Protocol/adapter routes: 19 (without a benchmark target: 1)
- verified snapshot path/hash references: 24
- capability rows with one or more reviewed public component matches: 16
- relation status: exact=0, component=9, proposed_new_entry=15, unmatched=30

## Benchmark targets

| Target | Host | Protocol | Public adapter | Source-preserving state | Verified refs |
|---|---|---|---|---|---:|
| `ADBC-BLT2-01` | BoltzTraP2 | `band_derivative` | `adapters/candidates/blt2_ad.py::Blt2AdAdapter` | role=calibration, graded=true | 1 |
| `ADBC-QUSPIN-01` | QuSpin | `scalar_coupling_spectrum` | `adapters/candidates/quspin_ad.py::QuspinAdAdapter` | role=calibration, graded=true | 1 |
| `ADBC-BLT2-02` | BoltzTraP2 | `transport_chemical_potential` | `adapters/candidates/blt2_ad_transport.py::Blt2AdTransportAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-BLT2-03` | BoltzTraP2 | `scattering_model_fit` | `adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-FIPY-01` | FiPy | `block_diffusivity_solve` | `adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | role=first_batch, graded=true | 3 |
| `ADBC-FIPY-02` | FiPy | `fixed_point_derivative` | `adapters/candidates/fipy_ad_fixed_point.py::FipyAdFixedPointAdapter` | role=first_batch, graded=true | 2 |
| `ADBC-FIPY-03` | FiPy | `vertex_shape_sensitivity` | `adapters/candidates/fipy_ad_vertex_shape.py::FipyAdVertexShapeAdapter` | role=first_batch, graded=true | 2 |
| `ADBC-MDA-01` | MDAnalysis | `coordinate_gradient` | `adapters/candidates/mda_ad_coordinate_gradient.py::MdaAdCoordinateGradientAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-MDA-02` | MDAnalysis | `superposition_gradient` | `adapters/candidates/mda_ad_superposition.py::MdaAdSuperpositionGradientAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-PMG-01` | pymatgen | `periodic_electrostatic_force` | `adapters/candidates/pmg_ad_electrostatics.py::PmgAdEwaldAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-PMG-02` | pymatgen | `elastic_moduli_jacobian` | `adapters/candidates/pmg_ad_elasticity.py::PmgAdElasticAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-PMG-03` | pymatgen | `interplanar_spacing_jacobian` | `adapters/candidates/pmg_ad_diffraction.py::PmgAdSpacingAdapter` | role=first_batch, graded=true | 1 |
| `ADBC-QUSPIN-02` | QuSpin | `pulse_control_gradient` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter` | role=first_batch, graded=true | 3 |
| `ADBC-QUSPIN-03` | QuSpin | `ground_state_entanglement` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter` | role=first_batch, graded=true | 2 |
| `ADBC-FIPY-05` | FiPy | `fipy.minmod_face_map_and_flux_objective_wrt_cell_field` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdMinmodFaceMapAdapter` | role=wave2a_mechanical_scaffold_unrun, graded=false, runner_status=pending_frozen_fixture_measurement_authority_and_numeric_windows, fixture_status=proposed_requires_owner_review, dtype_status=proposed_float64_requires_owner_review, mechanical_check_status=non_timing_non_grading | 0 |
| `ADBC-FIPY-10` | FiPy | `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdArithmeticFaceFluxAdapter` | role=wave2a_mechanical_scaffold_unrun, graded=false, runner_status=pending_frozen_fixture_measurement_authority_and_numeric_windows, fixture_status=proposed_requires_owner_review, dtype_status=proposed_float64_requires_owner_review, mechanical_check_status=non_timing_non_grading | 0 |
| `ADBC-BLT2-04` | BoltzTraP2 | `blt2.heat_capacity_wrt_density_of_states` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacityDosAdapter` | role=wave2a_mechanical_scaffold_unrun, graded=false, runner_status=pending_frozen_fixture_measurement_authority_and_numeric_windows, fixture_status=proposed_requires_owner_review, dtype_status=proposed_float64_requires_owner_review, mechanical_check_status=non_timing_non_grading | 0 |
| `ADBC-BLT2-05` | BoltzTraP2 | `blt2.heat_capacity_wrt_dos_sample_weights` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacitySampleWeightsAdapter` | role=wave2a_mechanical_scaffold_unrun, graded=false, runner_status=pending_frozen_fixture_measurement_authority_and_numeric_windows, fixture_status=proposed_requires_owner_review, dtype_status=proposed_float64_requires_owner_review, mechanical_check_status=non_timing_non_grading | 0 |

## Public Protocol/adapter routes

| Protocol | Public adapter | Benchmark target |
|---|---|---|
| `band_derivative` | `adapters/candidates/blt2_ad.py::Blt2AdAdapter` | ADBC-BLT2-01 |
| `blt2.dos_histogram_wrt_sample_weights` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdDosHistogramSampleWeightsAdapter` | — |
| `blt2.heat_capacity_wrt_density_of_states` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacityDosAdapter` | ADBC-BLT2-04 |
| `blt2.heat_capacity_wrt_dos_sample_weights` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacitySampleWeightsAdapter` | ADBC-BLT2-05 |
| `scattering_model_fit` | `adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | ADBC-BLT2-03 |
| `transport_chemical_potential` | `adapters/candidates/blt2_ad_transport.py::Blt2AdTransportAdapter` | ADBC-BLT2-02 |
| `block_diffusivity_solve` | `adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | ADBC-FIPY-01 |
| `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdArithmeticFaceFluxAdapter` | ADBC-FIPY-10 |
| `fipy.minmod_face_map_and_flux_objective_wrt_cell_field` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdMinmodFaceMapAdapter` | ADBC-FIPY-05 |
| `fixed_point_derivative` | `adapters/candidates/fipy_ad_fixed_point.py::FipyAdFixedPointAdapter` | ADBC-FIPY-02 |
| `vertex_shape_sensitivity` | `adapters/candidates/fipy_ad_vertex_shape.py::FipyAdVertexShapeAdapter` | ADBC-FIPY-03 |
| `coordinate_gradient` | `adapters/candidates/mda_ad_coordinate_gradient.py::MdaAdCoordinateGradientAdapter` | ADBC-MDA-01 |
| `superposition_gradient` | `adapters/candidates/mda_ad_superposition.py::MdaAdSuperpositionGradientAdapter` | ADBC-MDA-02 |
| `interplanar_spacing_jacobian` | `adapters/candidates/pmg_ad_diffraction.py::PmgAdSpacingAdapter` | ADBC-PMG-03 |
| `elastic_moduli_jacobian` | `adapters/candidates/pmg_ad_elasticity.py::PmgAdElasticAdapter` | ADBC-PMG-02 |
| `periodic_electrostatic_force` | `adapters/candidates/pmg_ad_electrostatics.py::PmgAdEwaldAdapter` | ADBC-PMG-01 |
| `scalar_coupling_spectrum` | `adapters/candidates/quspin_ad.py::QuspinAdAdapter` | ADBC-QUSPIN-01 |
| `ground_state_entanglement` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter` | ADBC-QUSPIN-03 |
| `pulse_control_gradient` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter` | ADBC-QUSPIN-02 |

## Capability candidates

Rows preserve C-4 source order, so QuSpin and FiPy remain the first wave. A public match is a reviewed component route only; it is not complete coverage.

| Capability | Host | Evidence | Relation | Proposed entry | Exact inventory slugs | Public target/protocol matches | Rationale |
|---|---|---|---|---|---|---|---|
| `quspin.dft_to_dynamical_sf` | QuSpin | direct | `component` | — | `eigvalsh_spectrum` | ADBC-QUSPIN-01 / scalar_coupling_spectrum / adapters/candidates/quspin_ad.py::QuspinAdAdapter | The C-4 chain explicitly has an exact-diagonalization step; the public spectrum adapter supplies only that spectral component, not eigenvectors or DSF. |
| `quspin.spin_stm_simulation` | QuSpin | direct | `proposed_new_entry` | site_resolved_transition_weights | — | — | C-4 explicitly proposes `site_resolved_transition_weights`; no existing C-6a public-route slug is reviewed as its implementation. |
| `quspin.exact_benchmark_observables` | QuSpin | direct | `component` | — | `groundstate_projector` | ADBC-QUSPIN-03 / ground_state_entanglement / adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter | C-4 explicitly asks for ground-state observables after eigh; the public entanglement adapter supplies the ground-state projector component, not mag/corr. |
| `quspin.floquet_time_evolution` | QuSpin | direct | `proposed_new_entry` | floquet_hamiltonian | `evolve_schrodinger` | ADBC-QUSPIN-02 / pulse_control_gradient / adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter | C-4 explicitly proposes `floquet_hamiltonian`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.semiclassical_spin_benchmark` | QuSpin | direct | `component` | — | `eigvalsh_spectrum` | ADBC-QUSPIN-01 / scalar_coupling_spectrum / adapters/candidates/quspin_ad.py::QuspinAdAdapter | The exact QuSpin side of the stated exact-vs-classical comparison needs a spectrum component; no DSF entry is exposed. |
| `quspin.symmetry_resolved_diagonalization` | QuSpin | direct | `component` | — | `eigvalsh_spectrum` | ADBC-QUSPIN-01 / scalar_coupling_spectrum / adapters/candidates/quspin_ad.py::QuspinAdAdapter | The public spectrum entry covers diagonal eigenvalues only; symmetry-basis construction and per-sector eigenstates remain absent. |
| `quspin.entanglement_spectrum` | QuSpin | direct | `proposed_new_entry` | entanglement_entropy | `groundstate_projector`, `partial_trace_rdm`, `ent_entropy` | ADBC-QUSPIN-03 / ground_state_entanglement / adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter | C-4 explicitly proposes `entanglement_entropy`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.quench_dynamics` | QuSpin | direct | `component` | — | `evolve_schrodinger` | ADBC-QUSPIN-02 / pulse_control_gradient / adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter | C-4 explicitly includes time evolution and the public pulse adapter literally loads the Schrödinger-evolution entry; quench setup and observables remain outside it. |
| `quspin.thermal_observables` | QuSpin | direct | `proposed_new_entry` | thermal_average | `eigvalsh_spectrum` | ADBC-QUSPIN-01 / scalar_coupling_spectrum / adapters/candidates/quspin_ad.py::QuspinAdAdapter | C-4 explicitly proposes `thermal_average`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.disorder_averaged_observables` | QuSpin | direct | `proposed_new_entry` | disorder_ensemble | `eigvalsh_spectrum` | ADBC-QUSPIN-01 / scalar_coupling_spectrum / adapters/candidates/quspin_ad.py::QuspinAdAdapter | C-4 explicitly proposes `disorder_ensemble`; listed slugs are only existing public components and do not close that composite entry. |
| `fipy.pinn_reference_pipeline` | FiPy | direct | `proposed_new_entry` | export_to_numpy_grid | — | — | C-4 explicitly proposes `export_to_numpy_grid`; no existing C-6a public-route slug is reviewed as its implementation. |
| `fipy.inverse_parameter_estimation` | FiPy | direct | `unmatched` | — | — | — | C-4 names only a generic solve; FINV supplies no host callable or locator that freezes it as solve_linear_diffusion. |
| `fipy.hybrid_unet_timestepping` | FiPy | direct | `proposed_new_entry` | set_field_from_external | — | — | C-4 explicitly proposes `set_field_from_external`; no existing C-6a public-route slug is reviewed as its implementation. |
| `fipy.surrogate_model_training_data` | FiPy | direct | `proposed_new_entry` | parametric_sweep_runner | — | — | C-4 explicitly proposes `parametric_sweep_runner`; no existing C-6a public-route slug is reviewed as its implementation. |
| `fipy.multigrid_convergence_study` | FiPy | direct | `unmatched` | — | — | — | The public linear-solve entry exposes no PyAMG selector; a generic solve is not enough to freeze the requested multigrid relation. |
| `fipy.reaction_diffusion_advection` | FiPy | direct | `unmatched` | — | — | — | C-4 names generic DiffusionTerm/solve steps; FINV supplies no host callable or locator that freezes them as solve_linear_diffusion. |
| `fipy.bc_hard_constraint_validation` | FiPy | direct | `unmatched` | — | — | — | C-4 names only a generic solve; FINV supplies no host callable or locator that freezes it as solve_linear_diffusion. |
| `fipy.phase_field_solidification` | FiPy | direct | `unmatched` | — | — | — | C-4 names a coupled solve; FINV supplies no host callable or locator that freezes it as sweep_nonlinear_diffusion. |
| `fipy.electrochemical_transport` | FiPy | direct | `unmatched` | — | — | — | C-4 names generic diffusion/convection/coupled-solve steps; FINV supplies no host callable or locator that freezes them as solve_linear_diffusion. |
| `fipy.sensitivity_analysis_pde` | FiPy | direct | `proposed_new_entry` | sensitivity_runner | — | — | C-4 explicitly proposes `sensitivity_runner`; no existing C-6a public-route slug is reviewed as its implementation. |
| `boltztrap2.dft_to_thermoelectric_fom` | BoltzTraP2 | inferred | `component` | — | `getbands_energy`, `getbands_velocity`, `onsager_seebeck` | ADBC-BLT2-01 / band_derivative / adapters/candidates/blt2_ad.py::Blt2AdAdapter, ADBC-BLT2-03 / scattering_model_fit / adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter | Listed package entries cover getBands-derived band quantities and Seebeck; conductivity is adapter-side quadrature/glue rather than a listed package entry, while parsing, kappa_e, and assembled ZT remain absent. |
| `boltztrap2.doping_scan_zt` | BoltzTraP2 | inferred | `proposed_new_entry` | chemical_potential_sweep | `onsager_seebeck` | ADBC-BLT2-03 / scattering_model_fit / adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter | C-4 explicitly proposes `chemical_potential_sweep`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.effective_mass_tensor` | BoltzTraP2 | inferred | `proposed_new_entry` | effective_mass_from_bands | `getbands_energy`, `getbands_velocity` | ADBC-BLT2-01 / band_derivative / adapters/candidates/blt2_ad.py::Blt2AdAdapter | C-4 explicitly proposes `effective_mass_from_bands`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.temperature_sweep_transport` | BoltzTraP2 | inferred | `component` | — | `fd_dfdde`, `onsager_seebeck` | ADBC-BLT2-03 / scattering_model_fit / adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter | The public route covers Fermi/Seebeck/log-conductivity components on a supplied temperature grid; BT2 interpolation, kappa(T), and the complete capability remain outside it. |
| `boltztrap2.band_convergence_zt` | BoltzTraP2 | inferred | `component` | — | `getbands_energy`, `onsager_seebeck` | ADBC-BLT2-01 / band_derivative / adapters/candidates/blt2_ad.py::Blt2AdAdapter, ADBC-BLT2-03 / scattering_model_fit / adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter | Public band/transport entries cover band and Seebeck components; multi-band convergence and full zT composition remain absent. |
| `boltztrap2.lattice_thermal_conductivity_integration` | BoltzTraP2 | inferred | `proposed_new_entry` | kappa_lattice_combiner | — | — | C-4 explicitly proposes `kappa_lattice_combiner`; no existing C-6a public-route slug is reviewed as its implementation. |
| `boltztrap2.deformation_potential_mobility` | BoltzTraP2 | inferred | `proposed_new_entry` | deformation_potential_pipeline | `getbands_energy`, `getbands_velocity` | ADBC-BLT2-01 / band_derivative / adapters/candidates/blt2_ad.py::Blt2AdAdapter | C-4 explicitly proposes `deformation_potential_pipeline`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.constant_relaxation_time_validation` | BoltzTraP2 | inferred | `proposed_new_entry` | crta_vs_epw_comparison | — | — | C-4 explicitly proposes `crta_vs_epw_comparison`; no existing C-6a public-route slug is reviewed as its implementation. |
| `boltztrap2.spin_resolved_transport` | BoltzTraP2 | inferred | `unmatched` | — | — | — | No allowed source proves that the public band/transport entries preserve the C-4 spin-channel structure; generic transport similarity is insufficient. |
| `boltztrap2.hall_coefficient` | BoltzTraP2 | inferred | `unmatched` | — | — | — | No selected public-route entry implements calc_hall; conductivity-family similarity is not a reviewed Hall relation. |
| `mdanalysis.trajectory_to_rdf` | MDAnalysis | inferred | `unmatched` | — | — | — | No first-batch inventory slug on the C-6a public route surface implements InterRDF. |
| `mdanalysis.membrane_analysis_suite` | MDAnalysis | inferred | `unmatched` | — | — | — | No first-batch inventory slug on the C-6a public route surface implements the membrane analysis module. |
| `mdanalysis.ion_distribution_analysis` | MDAnalysis | inferred | `unmatched` | — | — | — | No first-batch inventory slug on the C-6a public route surface implements InterRDF or a density-profile workflow. |
| `mdanalysis.protein_rmsd_rmsf` | MDAnalysis | inferred | `unmatched` | — | — | — | Inventory names such as rmsd are not frozen aliases of the public namespaced adapter slugs or of the C-4 RMSD/RMSF workflow. |
| `mdanalysis.hydrogen_bond_analysis` | MDAnalysis | inferred | `unmatched` | — | — | — | get_hbond_map and HydrogenBondAnalysis are different named APIs; no allowed source freezes a decomposition edge. |
| `mdanalysis.pca_essential_dynamics` | MDAnalysis | inferred | `unmatched` | — | — | — | rmsip is a PCA comparison metric, not a frozen alias or decomposition edge for the PCA workflow. |
| `mdanalysis.solvent_accessible_surface` | MDAnalysis | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements SASA. |
| `mdanalysis.contact_analysis` | MDAnalysis | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements Contacts; same-domain geometry entries are insufficient. |
| `mdanalysis.gmx_to_mdanalysis_pipeline` | MDAnalysis | inferred | `unmatched` | — | — | — | The pipeline names only broad analysis modules; no exact reviewed entry decomposition is present. |
| `mdanalysis.amber_to_mdanalysis_pipeline` | MDAnalysis | inferred | `unmatched` | — | — | — | The pipeline names only broad membrane analysis; no exact reviewed entry decomposition is present. |
| `mdanalysis.free_energy_landscape` | MDAnalysis | inferred | `proposed_new_entry` | free_energy_surface | — | — | C-4 explicitly proposes `free_energy_surface`; no existing C-6a public-route slug is reviewed as its implementation. |
| `mdanalysis.clustering_conformational_states` | MDAnalysis | inferred | `unmatched` | — | — | — | No reviewed edge connects the public RMSD/superposition entries to the unspecified clustering operation. |
| `pymatgen.structure_to_vasp_input` | pymatgen | inferred | `unmatched` | — | — | — | Lattice/coordinate entries are not frozen components of InputSet/write_input by the allowed sources. |
| `pymatgen.structure_to_qe_input` | pymatgen | inferred | `unmatched` | — | — | — | Lattice/coordinate entries are not frozen components of QEInput/write_input by the allowed sources. |
| `pymatgen.phase_diagram_construction` | pymatgen | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements ComputedEntry, PhaseDiagram, or PDPlotter. |
| `pymatgen.pourbaix_diagram` | pymatgen | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements PourbaixDiagram or PourbaixPlotter. |
| `pymatgen.high_throughput_structure_generation` | pymatgen | inferred | `unmatched` | — | — | — | Structure-level similarity does not establish an entry edge to Substitutor or ordered/disordered generation. |
| `pymatgen.cif_to_structure_analysis` | pymatgen | inferred | `unmatched` | — | — | — | No reviewed edge connects the available lattice entries to from_file, SpacegroupAnalyzer, or CrystalNN. |
| `pymatgen.elastic_tensor_workflow` | pymatgen | inferred | `component` | — | `elastic_compliance_tensor`, `elastic_g_vrh`, `elastic_k_reuss`, `elastic_k_voigt`, `elastic_k_vrh`, `elastic_universal_anisotropy`, `elastic_y_mod` | ADBC-PMG-02 / elastic_moduli_jacobian / adapters/candidates/pmg_ad_elasticity.py::PmgAdElasticAdapter | C-4 explicitly names ElasticTensor and every listed inventory locator is an ElasticTensor member loaded by the public elasticity adapter; Stress workflow steps remain absent. |
| `pymatgen.diffusion_analysis` | pymatgen | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements DiffusionAnalyzer or MigrationHop. |
| `pymatgen.xrd_pattern_simulation` | pymatgen | inferred | `unmatched` | — | — | — | lattice_d_hkl is physically related to diffraction, but C-4 names XRDCalculator/DiffractionPattern and no allowed source freezes the decomposition edge. |
| `pymatgen.electronic_structure_analysis` | pymatgen | inferred | `unmatched` | — | — | — | The selected public-route surface has no Dos, BandStructure, or BSPlotter entry. |
| `pymatgen.surface_slab_generation` | pymatgen | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements SlabGenerator. |
| `pymatgen.defect_formation_energy` | pymatgen | inferred | `unmatched` | — | — | — | No first-batch inventory/public-adapter entry implements Defect or DefectFormationEnergy. |

## Public task references

- `ADCT-QUSPIN-pilot`: 3 verified path/hash refs; host/task_repo/package_repo remain null.

## Typed input gaps

- `repository_bindings` / `input_gap`: The authorized v0 inputs provide no exact public task_repo or package_repo binding; nullable repository fields remain null rather than inferred from names.
- `matrixharness_receipt_projection` / `deferred_by_scope`: MatrixHarness custody receipts are outside this non-custody v0 input set; verified snapshot references do not substitute for receipt records.

## Nonclaims

- this deterministic registry view is not an independent registry authority or hand-written fact source
- C-6b relation_status is preserved exactly and component, proposed_new_entry, or unmatched is never promoted to exact
- a public adapter match identifies an existing component route, not a complete capability implementation
- verified snapshot references expose only path and SHA-256 identity and do not copy or promote measurements, windows, gates, or verdicts
- task_repo and package_repo remain null without an explicit authorized binding
- candidate_unaccepted capability rows are not benchmark verdicts or scientific acceptance
- no online LCM or WTN query, host or candidate import, benchmark, grader, measurement, or timing is performed
- the operational lazy registry in adapters/registry.py remains a separate execution seam

## Rebuild and read-only CI

```sh
python3 -m pip install -r tools/requirements-capability-matrix.txt
python3 tools/build_adshadow_registry.py --check-schema
python3 tools/build_adshadow_registry.py --check
```

The two CI commands perform schema/semantic validation and byte comparison only. They do not run a benchmark, grader, measurement, or timing route.
