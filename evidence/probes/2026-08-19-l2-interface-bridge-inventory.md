# L2 interface-bridge inventory

Status: `derived_inventory/non_authoritative`; independent review pending  
Date: 2026-08-19  
Result: `complete_with_input_gap` — 0 of 54 C-4 capability rows have a mechanically provable end-to-end bridge in the allowed inputs

## 1. Scope and boundary

This is the C-6a read-only bridge inventory requested by the project owner. It
tries to establish this exact chain:

```text
C-4 capability_id
  -> selected host entry slug in the corresponding MatrixHarness inventory
  -> public target / protocol_id / adapter route in ad-shadows-bench
```

It is evidence for a later registry view, not registry authority and not an
acceptance record. It changes no schema, core API, adapter, protocol, target,
grader, measurement, or verified result. It does not import or execute a host or
candidate package. No draft JSON is added: the Markdown inventory is sufficient
to expose the present join gap without creating a second data contract.

The C-7 registry-view implementation remains paused.

## 2. Bound inputs

The five inventory files were clean tracked bytes at MatrixHarness
`75300254b3bd341a38f10611774e378fccfb465f`. The public matrix, target manifest,
Protocol declarations, registry, and adapters were clean tracked bytes at
ad-shadows-bench `5f3a77a3a8454d705c4d9c0994dcce65cc3421fc`.

| input | SHA-256 |
|---|---|
| `MatrixHarness/analysis/adpkg-quspin-entry-inventory/inventory.json` | `75b4992096b987182675e71b009d64823e8b0c1a2b0ffd799af4830b6c17d55a` |
| `MatrixHarness/analysis/adpkg-fipy-entry-inventory/inventory.json` | `ee267dcc5c6483ecc31b8259d9c55964c898ed5662a511c82016205deffe520f` |
| `MatrixHarness/analysis/adpkg-blt2-entry-inventory/inventory.json` | `63c4dcf0cb887f4714146dbd930ed35049cb3fb40415aeb4081010c15c4d92d7` |
| `MatrixHarness/analysis/adpkg-mda-entry-inventory/inventory.json` | `9c730a5a0b2087bfef5b5d55ea013dc33e9882b3f59fec1fbc54dec13d712102` |
| `MatrixHarness/analysis/adpkg-pmg-entry-inventory/inventory.json` | `b023fa689933e9c4487b1da39d47159b4650d3f63c6b87047482a30082ced011` |
| `benchmark/lcm-capability-matrix.json` | `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` |
| `benchmark/problems.json` | `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579` |

The public adapter/Protocol source is bound by the ad-shadows-bench commit above.
The accepted static inventory at
`evidence/probes/2026-08-18-capability-consolidation.md` supplies the independently
reviewed 19-Protocol denominator and confirms that the BLT2 DOS-histogram route is
a method-level subprotocol of ADBC-BLT2-05, not a nineteenth target.

## 3. Mechanical derivation contract

### 3.1 Host-entry selection

Each source keeps its own vocabulary; this inventory does not invent a uniform
status field. The candidate entry set is extracted only from the source's explicit
first public/selected batch:

| host | source selector | entries |
|---|---|---:|
| QuSpin | `admitted_entries[*].entry` | 13 |
| FiPy | `s3_batch.selected[*].entry` | 15 |
| BoltzTraP2 | `batch1_entries[*].entry` | 8 |
| MDAnalysis | `entries[batch == 1].name` | 16 |
| pymatgen | `entries[batch == 1].entry` | 16 |
| **total** | | **68** |

The exact selected slugs are:

- QuSpin: `coherent_state`, `ed_state_vs_time`, `eigvalsh_spectrum`,
  `ent_entropy`, `evolve_schrodinger`, `expm_multiply_krylov`, `expt_value`,
  `groundstate_expt_value`, `groundstate_projector`, `hamiltonian_dense`,
  `matrix_ele_theta`, `partial_trace_rdm`, `quant_fluct`.
- FiPy: `arithmetic_face_value`, `harmonic_face_value`, `minmod_face_value`,
  `scharfetter_gummel_face_value`, `gauss_cell_grad`,
  `least_squares_cell_grad`, `face_grad`, `add_over_faces`, `mesh_face_areas`,
  `mesh_face_normals`, `mesh_cell_volumes`, `mesh_cell_centers`,
  `mesh_cell_distances`, `solve_linear_diffusion`,
  `sweep_nonlinear_diffusion`.
- BoltzTraP2: `getbands_energy`, `getbands_velocity`, `fd_occupancy`,
  `fd_dfdde`, `dos_weights`, `lambda_to_tau`, `calc_cv`,
  `onsager_seebeck`.
- MDAnalysis: `rmsd`, `CalcRMSDRotationalMatrix`, `rotation_matrix`,
  `radius_of_gyration`, `moment_of_inertia`, `gyration_moments`,
  `principal_axes`, `pnorm`, `pdot`, `angle`, `dihedral`, `stp`,
  `sarrus_det`, `vector_of_best_fit`, `rmsip`, `get_hbond_map`.
- pymatgen: `coord_pbc_diff`, `coord_pbc_shortest_vectors`,
  `elastic_compliance_tensor`, `elastic_g_vrh`, `elastic_k_reuss`,
  `elastic_k_voigt`, `elastic_k_vrh`, `elastic_universal_anisotropy`,
  `elastic_y_mod`, `ewald_forces`, `ewald_total_energy`, `lattice_d_hkl`,
  `lattice_get_all_distances`, `lattice_get_cartesian_coords`,
  `lattice_get_fractional_coords`, `lattice_volume`.

### 3.2 Public route extraction

For each concrete public adapter class, a syntax-tree walk reads only literal
entry slugs passed to `_entry(...)` or present in literal
`entries/<slug>/shadow.py` locators. The one loop-built pymatgen elasticity family
is expanded from its literal `_ENTRY_FOR` / `_HELPER_FOR` tables and explicit
compliance entry. No module is imported. The target is joined by exact
`benchmark/problems.json.problems[*].capability == protocol_id`.

`loaded entries` therefore means a public adapter literally loads the entry. It
does not mean the entry is the primary graded route: some are explicitly
descriptive, and this inventory does not promote them. It also deliberately does
not use the wider `problems.json.entries_used` lists as proof that the adapter
loads an entry.

### 3.3 End-to-end join rule

A C-4 row is `matched` only when all three conditions hold:

1. host names agree exactly;
2. a selected inventory slug appears as a case-sensitive whole identifier token
   in C-4 `entry_composition`, or C-4 `new_entry` equals that slug byte for byte;
3. the same slug is literally loaded by a public adapter whose exact
   `protocol_id` resolves to the public target.

There is no lower-casing, prefix stripping, singular/plural rewrite, wildcard
expansion, callable-name inference, class-to-method inference, or semantic
similarity. In particular, `eigh` is not silently rewritten as
`eigvalsh_spectrum`, `solve` is not rewritten as `solve_linear_diffusion`, and
`ElasticTensor` is not expanded to its many inventory methods. MDAnalysis public
adapter slugs such as `atomgroup_radius_of_gyration` are not equated to the bare
inventory name `radius_of_gyration` because no allowed input freezes that alias.

Failure of any condition is recorded as `unmatched/input_gap`, not guessed.

## 4. Existing public entry-to-route surface

This is the mechanically observed right-hand side of the bridge. The table is
ordered by the source walk; its 19 Protocol rows cover 18 targets plus the one
method-level BLT2-05 subprotocol.

| public target | protocol ID | literal adapter-loaded entries | adapter |
|---|---|---|---|
| `ADBC-BLT2-01` | `band_derivative` | `getbands_energy`, `getbands_velocity` | `adapters/candidates/blt2_ad.py::Blt2AdAdapter` |
| `ADBC-BLT2-04` | `blt2.heat_capacity_wrt_density_of_states` | `calc_cv` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacityDosAdapter` |
| `ADBC-BLT2-05` | `blt2.heat_capacity_wrt_dos_sample_weights` | `calc_cv`, `dos_weights` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdHeatCapacitySampleWeightsAdapter` |
| — (method-level subprotocol of ADBC-BLT2-05) | `blt2.dos_histogram_wrt_sample_weights` | `dos_weights` | `adapters/candidates/blt2_ad_heat_capacity.py::Blt2AdDosHistogramSampleWeightsAdapter` |
| `ADBC-BLT2-02` | `transport_chemical_potential` | `fd_dfdde`, `onsager_seebeck` | `adapters/candidates/blt2_ad_transport.py::Blt2AdTransportAdapter` |
| `ADBC-BLT2-03` | `scattering_model_fit` | `dos_weights`, `fd_dfdde`, `lambda_to_tau`, `onsager_seebeck` | `adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` |
| `ADBC-FIPY-01` | `block_diffusivity_solve` | `solve_linear_diffusion` | `adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` |
| `ADBC-FIPY-05` | `fipy.minmod_face_map_and_flux_objective_wrt_cell_field` | `minmod_face_value` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdMinmodFaceMapAdapter` |
| `ADBC-FIPY-10` | `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field` | `add_over_faces`, `arithmetic_face_value` | `adapters/candidates/fipy_ad_face_maps.py::FipyAdArithmeticFaceFluxAdapter` |
| `ADBC-FIPY-02` | `fixed_point_derivative` | `sweep_nonlinear_diffusion` | `adapters/candidates/fipy_ad_fixed_point.py::FipyAdFixedPointAdapter` |
| `ADBC-FIPY-03` | `vertex_shape_sensitivity` | `mesh_cell_distances`, `mesh_cell_volumes`, `mesh_face_areas`, `mesh_face_normals`, `solve_linear_diffusion` | `adapters/candidates/fipy_ad_vertex_shape.py::FipyAdVertexShapeAdapter` |
| `ADBC-MDA-01` | `coordinate_gradient` | `atomgroup_moment_of_inertia`, `atomgroup_radius_of_gyration` | `adapters/candidates/mda_ad_coordinate_gradient.py::MdaAdCoordinateGradientAdapter` |
| `ADBC-MDA-02` | `superposition_gradient` | `align_rotation_matrix`, `mdamath_sarrus_det`, `qcprot_calc_rmsd_rotational_matrix` | `adapters/candidates/mda_ad_superposition.py::MdaAdSuperpositionGradientAdapter` |
| `ADBC-PMG-03` | `interplanar_spacing_jacobian` | `lattice_d_hkl` | `adapters/candidates/pmg_ad_diffraction.py::PmgAdSpacingAdapter` |
| `ADBC-PMG-02` | `elastic_moduli_jacobian` | `elastic_compliance_tensor`, `elastic_g_vrh`, `elastic_k_reuss`, `elastic_k_voigt`, `elastic_k_vrh`, `elastic_universal_anisotropy`, `elastic_y_mod` | `adapters/candidates/pmg_ad_elasticity.py::PmgAdElasticAdapter` |
| `ADBC-PMG-01` | `periodic_electrostatic_force` | `ewald_total_energy` | `adapters/candidates/pmg_ad_electrostatics.py::PmgAdEwaldAdapter` |
| `ADBC-QUSPIN-01` | `scalar_coupling_spectrum` | `eigvalsh_spectrum` | `adapters/candidates/quspin_ad.py::QuspinAdAdapter` |
| `ADBC-QUSPIN-02` | `pulse_control_gradient` | `evolve_schrodinger` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter` |
| `ADBC-QUSPIN-03` | `ground_state_entanglement` | `ent_entropy`, `groundstate_projector`, `partial_trace_rdm` | `adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter` |

Thirty of the 68 selected inventory slugs occur literally in at least one adapter
route: BLT2 7/8, FiPy 9/15, MDAnalysis 0/16, pymatgen 9/16, and QuSpin 5/13.
This is only entry-to-route coverage. It is not a C-4 capability join.

## 5. C-4 capability crosswalk

QuSpin and FiPy appear first, preserving the requested first-wave priority and the
source matrix order. All 15 non-null `new_entry` proposals are shown explicitly.

| capability ID | evidence | C-4 entry composition | `new_entry` proposal | status | reason |
|---|---|---|---|---|---|
| `quspin.dft_to_dynamical_sf` | direct | `build_h, eigh, obs.DSF` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.spin_stm_simulation` | direct | `build_h, eigh, custom S⁺/S⁻ matrix elements` | `site_resolved_transition_weights` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.exact_benchmark_observables` | direct | `build_h, eigh, obs.mag, obs.corr` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.floquet_time_evolution` | direct | `build_h, evolve, obs.corr` | `floquet_hamiltonian` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.semiclassical_spin_benchmark` | direct | `build_h, eigh, obs.DSF` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.symmetry_resolved_diagonalization` | direct | `basis.make_basis, basis.symmetry_blocks, eigh` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.entanglement_spectrum` | direct | `eigh, obs.entropy` | `entanglement_entropy` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.quench_dynamics` | direct | `build_h, evolve, obs.*` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.thermal_observables` | direct | `eigh, obs.* + thermal averaging` | `thermal_average` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `quspin.disorder_averaged_observables` | direct | `build_h (with random J), eigh, obs.*` | `disorder_ensemble` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.pinn_reference_pipeline` | direct | `Grid, CellVariable, TransientTerm, DiffusionTerm, solve, mesh export` | `export_to_numpy_grid` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.inverse_parameter_estimation` | direct | `solve, CellVariable.value, external optimizer loop` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.hybrid_unet_timestepping` | direct | `solve with initial condition from external` | `set_field_from_external` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.surrogate_model_training_data` | direct | `solve, CellVariable, parametric loop` | `parametric_sweep_runner` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.multigrid_convergence_study` | direct | `solve with PyAMG solver selector` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.reaction_diffusion_advection` | direct | `TransientTerm, DiffusionTerm, ConvectionTerm, solve` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.bc_hard_constraint_validation` | direct | `solve, constrain, error computation` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.phase_field_solidification` | direct | `TransientTerm, DiffusionTerm, coupled solve` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.electrochemical_transport` | direct | `DiffusionTerm, ConvectionTerm, coupled solve` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `fipy.sensitivity_analysis_pde` | direct | `solve, CellVariable, sensitivity loop` | `sensitivity_runner` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.dft_to_thermoelectric_fom` | inferred | `vasprun.xml parse → BT2 interpolate → calc_conductivity → calc_seebeck` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.doping_scan_zt` | inferred | `interpolate → calc_conductivity → sweep μ` | `chemical_potential_sweep` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.effective_mass_tensor` | inferred | `BT2 interpolate → band curvature → mass tensor` | `effective_mass_from_bands` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.temperature_sweep_transport` | inferred | `BT2 interpolate → calc_* at multiple T` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.band_convergence_zt` | inferred | `BT2 interpolate → multi-band calc_conductivity` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.lattice_thermal_conductivity_integration` | inferred | `BT2 calc_kappa_e + external κ_L` | `kappa_lattice_combiner` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.deformation_potential_mobility` | inferred | `interpolate + external elastic tensor` | `deformation_potential_pipeline` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.constant_relaxation_time_validation` | inferred | `BT2 CRTA calc_* + EPW reference` | `crta_vs_epw_comparison` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.spin_resolved_transport` | inferred | `BT2 interpolate with spin channels` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `boltztrap2.hall_coefficient` | inferred | `BT2 calc_conductivity + calc_hall` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.trajectory_to_rdf` | inferred | `Universe, select_atoms, InterRDF` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.membrane_analysis_suite` | inferred | `Universe, select_atoms, MDAnalysis.analysis.membrane` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.ion_distribution_analysis` | inferred | `Universe, select_atoms, InterRDF, density profile` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.protein_rmsd_rmsf` | inferred | `Universe, align, RMSD, RMSF` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.hydrogen_bond_analysis` | inferred | `Universe, select_atoms, HydrogenBondAnalysis` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.pca_essential_dynamics` | inferred | `Universe, align, PCA` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.solvent_accessible_surface` | inferred | `Universe, select_atoms, SASA` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.contact_analysis` | inferred | `Universe, select_atoms, Contacts` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.gmx_to_mdanalysis_pipeline` | inferred | `Universe, select_atoms, multiple analysis modules` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.amber_to_mdanalysis_pipeline` | inferred | `Universe, select_atoms, MDAnalysis.analysis.membrane` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.free_energy_landscape` | inferred | `Universe, select_atoms, CV computation, histogram` | `free_energy_surface` | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `mdanalysis.clustering_conformational_states` | inferred | `Universe, align, cluster` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.structure_to_vasp_input` | inferred | `Structure, SpacegroupAnalyzer, InputSet, write_input` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.structure_to_qe_input` | inferred | `Structure, QEInput, write_input` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.phase_diagram_construction` | inferred | `ComputedEntry, PhaseDiagram, PDPlotter` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.pourbaix_diagram` | inferred | `PourbaixDiagram, PourbaixPlotter` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.high_throughput_structure_generation` | inferred | `Structure, Substitutor, OrderedDisorderedStructure` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.cif_to_structure_analysis` | inferred | `Structure.from_file, SpacegroupAnalyzer, CrystalNN` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.elastic_tensor_workflow` | inferred | `ElasticTensor, Stress` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.diffusion_analysis` | inferred | `DiffusionAnalyzer, MigrationHop` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.xrd_pattern_simulation` | inferred | `XRDCalculator, DiffractionPattern` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.electronic_structure_analysis` | inferred | `Dos, BandStructure, BSPlotter` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.surface_slab_generation` | inferred | `SlabGenerator, Structure` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |
| `pymatgen.defect_formation_energy` | inferred | `Defect, DefectFormationEnergy` | — | `unmatched/input_gap` | `no_exact_inventory_entry_in_c4_fields` |

## 6. Mechanical result and next input

The exact result is:

| measure | result |
|---|---:|
| selected inventory entries | 68 |
| public Protocol/adapter routes | 19 |
| public targets | 18 |
| C-4 capabilities | 54 |
| direct rows | 20 |
| inferred rows | 34 |
| rows with a `new_entry` proposal | 15 |
| C-4 rows with an exact selected-entry match | 0 |
| complete end-to-end bridges | 0 |
| `unmatched/input_gap` | 54 |

An uncommitted, read-only AST/JSON helper was used to generate and check the
author's tables. Neither its bytes nor its serialization are a delivered or
frozen contract; independent review must reconstruct the result from the bound
inputs rather than trust that temporary output.

The gap is structural: C-4 records workflow-level composition vocabulary, while
the inventories/adapters record package entry slugs. None of the allowed inputs
contains a reviewed alias or decomposition edge between those two levels. The
smallest useful follow-up is therefore a reviewed projection with only:

```text
capability_id, host, exact inventory entry slug(s), source locator, relation status
```

Its relation status must distinguish `exact`, `component`, `proposed_new_entry`,
and `unmatched`; it need not modify the C-4 schema, adshadow core API, or public
adapter contracts. Until such evidence exists, a C-7 generator must preserve all
54 rows as unmatched instead of manufacturing a crosswalk.

## 7. Non-claims and checks

- No claim that name similarity proves an interface bridge.
- No claim that an adapter-loaded entry is a primary, graded, accepted, or
  scientifically sufficient route.
- No claim that C-4 workflow evidence validates an AD package entry.
- No alias table, public target, Protocol, adapter, schema, core API, authority,
  or result is created or changed here.
- No host, candidate, grader, benchmark, measurement, timing, or verified-result
  code was run.
- `results/verified` stayed at tree
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d` during authoring.

Author checks:

```text
python3 read-only AST/JSON reconstruction: 68 selected entries; 19 routes;
54 capability rows; 15 new-entry rows; 0 matched; 54 unmatched/input_gap
git diff --check -- evidence/probes/2026-08-19-l2-interface-bridge-inventory.md
git diff --name-only -- results/verified
```
