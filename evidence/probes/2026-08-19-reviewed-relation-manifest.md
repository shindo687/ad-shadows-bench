# Reviewed relation manifest v0

Status: `derived_review_candidate/non_authoritative`; independent review pending  
Date: 2026-08-19  
Result: `complete` — all 54 C-4 capability rows have an explicit conservative relation status

## 1. Purpose and boundary

This is the C-6b read-only relation manifest requested by the project owner. It
reviews whether each C-4 capability has an evidenced relation to exact entry
slugs in the five host inventories and to the existing public adapter surface.
It follows C-6a, which correctly found zero byte-exact whole-token joins; this
second pass may recognize an explicit component relation, but it never treats
same-host placement, similar names, or a shared mathematical family as proof.

This document is a review projection, not registry authority, a schema, an API,
an executable crosswalk, or a benchmark verdict. It changes no schema, core API,
adapter, protocol, target, grader, measurement, or `results/verified` record. It
does not import or execute a host or candidate package. No JSON companion or
generator is added: a second machine contract is not needed for this review.

The C-7 registry-view implementation remains paused. A future C-7 consumer may
use this manifest only after independent review, and must preserve its statuses
and nonclaims rather than promote partial components into complete routes.

## 2. Bound inputs

The public-side base is ad-shadows-bench
`d09e770f8498099b2f40a9dd6f797d4cb9153086`. Its adapter tree is
`1d4731ee4949a6182fc8b8ed43cd3b81d2e0a387`. The five inventory files are
tracked bytes at MatrixHarness
`75300254b3bd341a38f10611774e378fccfb465f`.

| input | SHA-256 |
|---|---|
| `MatrixHarness/analysis/orchestration-queue/FOR_CODEX.md` (uncommitted C-6b work-order authority) | `dc4b0b6f0983318267e55e8da87036ebaa25fc7cfd324a1cb92070ebe432ad2c` |
| `benchmark/lcm-capability-matrix.json` | `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` |
| `evidence/probes/2026-08-19-l2-interface-bridge-inventory.md` | `a0b1ab3abf367fcd6d8a9cc420190b60d4f20a8f328f483c6a035732ac9e22b3` |
| `MatrixHarness/analysis/adpkg-quspin-entry-inventory/inventory.json` | `75b4992096b987182675e71b009d64823e8b0c1a2b0ffd799af4830b6c17d55a` |
| `MatrixHarness/analysis/adpkg-fipy-entry-inventory/inventory.json` | `ee267dcc5c6483ecc31b8259d9c55964c898ed5662a511c82016205deffe520f` |
| `MatrixHarness/analysis/adpkg-blt2-entry-inventory/inventory.json` | `63c4dcf0cb887f4714146dbd930ed35049cb3fb40415aeb4081010c15c4d92d7` |
| `MatrixHarness/analysis/adpkg-mda-entry-inventory/inventory.json` | `9c730a5a0b2087bfef5b5d55ea013dc33e9882b3f59fec1fbc54dec13d712102` |
| `MatrixHarness/analysis/adpkg-pmg-entry-inventory/inventory.json` | `b023fa689933e9c4487b1da39d47159b4650d3f63c6b87047482a30082ced011` |

The queue SHA binds the exact live work-order bytes read by the author; because
that queue file is not yet a committed authority artifact, this document does
not silently promote it into repository authority.

## 3. Review rule

Statuses are applied with this precedence:

1. `proposed_new_entry` when C-4 has a non-null `new_entry`. Any listed existing
   slugs are components only; they do not implement or close the proposal.
2. `exact` only when an allowed input freezes an alias or decomposition edge
   that closes the capability to the public route. No row meets that test.
3. `component` only when C-4 explicitly describes a multi-step composition and
   an exact selected inventory slug is literally loaded by the cited public
   adapter as one named step.
4. `unmatched` when the permitted inputs still do not mechanically establish a
   relation.

Every non-empty slug list below uses byte-exact slugs from the host's selected
first batch and stays inside C-6a's 30-slug public adapter-route surface.
`component` is deliberately partial: it does not assert an executable end-to-end
target, completeness of the capability, differentiability, grading coverage, or
scientific acceptance.

Source-locator abbreviations:

- `C4`: `benchmark/lcm-capability-matrix.json`.
- `C6A`: `evidence/probes/2026-08-19-l2-interface-bridge-inventory.md`.
- `QINV`, `FINV`, `BINV`, `MINV`, `PINV`: respectively the QuSpin, FiPy,
  BoltzTraP2, MDAnalysis, and pymatgen inventory files listed above.
- `AD`: a public adapter class in this repository.

## 4. Reviewed manifest

Rows preserve C-4 order, with QuSpin and FiPy first as the requested first wave.

| capability ID | host | exact inventory entry slug(s) | source locator | relation status | reviewer-visible rationale |
|---|---|---|---|---|---|
| `quspin.dft_to_dynamical_sf` | QuSpin | [`eigvalsh_spectrum`] | `C4#/capabilities/0`<br>`QINV#/admitted_entries/2`<br>`AD:adapters/candidates/quspin_ad.py::QuspinAdAdapter` | `component` | The C-4 chain explicitly has an exact-diagonalization step; the public spectrum adapter supplies only that spectral component, not eigenvectors or DSF. |
| `quspin.spin_stm_simulation` | QuSpin | [] | `C4#/capabilities/1/new_entry`<br>`C6A#5` | `proposed_new_entry` | C-4 explicitly proposes `site_resolved_transition_weights`; no existing C-6a public-route slug is reviewed as its implementation. |
| `quspin.exact_benchmark_observables` | QuSpin | [`groundstate_projector`] | `C4#/capabilities/2`<br>`QINV#/admitted_entries/8`<br>`AD:adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter` | `component` | C-4 explicitly asks for ground-state observables after eigh; the public entanglement adapter supplies the ground-state projector component, not mag/corr. |
| `quspin.floquet_time_evolution` | QuSpin | [`evolve_schrodinger`] | `C4#/capabilities/3/new_entry`<br>`QINV#/admitted_entries/4`<br>`AD:adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter` | `proposed_new_entry` | C-4 explicitly proposes `floquet_hamiltonian`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.semiclassical_spin_benchmark` | QuSpin | [`eigvalsh_spectrum`] | `C4#/capabilities/4`<br>`QINV#/admitted_entries/2`<br>`AD:adapters/candidates/quspin_ad.py::QuspinAdAdapter` | `component` | The exact QuSpin side of the stated exact-vs-classical comparison needs a spectrum component; no DSF entry is exposed. |
| `quspin.symmetry_resolved_diagonalization` | QuSpin | [`eigvalsh_spectrum`] | `C4#/capabilities/5`<br>`QINV#/admitted_entries/2`<br>`AD:adapters/candidates/quspin_ad.py::QuspinAdAdapter` | `component` | The public spectrum entry covers diagonal eigenvalues only; symmetry-basis construction and per-sector eigenstates remain absent. |
| `quspin.entanglement_spectrum` | QuSpin | [`groundstate_projector`, `partial_trace_rdm`, `ent_entropy`] | `C4#/capabilities/6/new_entry`<br>`QINV#/admitted_entries/8`<br>`QINV#/admitted_entries/11`<br>`QINV#/admitted_entries/3`<br>`AD:adapters/candidates/quspin_ad_control_entropy.py::QuspinAdEntanglementAdapter` | `proposed_new_entry` | C-4 explicitly proposes `entanglement_entropy`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.quench_dynamics` | QuSpin | [`evolve_schrodinger`] | `C4#/capabilities/7`<br>`QINV#/admitted_entries/4`<br>`AD:adapters/candidates/quspin_ad_control_entropy.py::QuspinAdPulseControlAdapter` | `component` | C-4 explicitly includes time evolution and the public pulse adapter literally loads the Schrödinger-evolution entry; quench setup and observables remain outside it. |
| `quspin.thermal_observables` | QuSpin | [`eigvalsh_spectrum`] | `C4#/capabilities/8/new_entry`<br>`QINV#/admitted_entries/2`<br>`AD:adapters/candidates/quspin_ad.py::QuspinAdAdapter` | `proposed_new_entry` | C-4 explicitly proposes `thermal_average`; listed slugs are only existing public components and do not close that composite entry. |
| `quspin.disorder_averaged_observables` | QuSpin | [`eigvalsh_spectrum`] | `C4#/capabilities/9/new_entry`<br>`QINV#/admitted_entries/2`<br>`AD:adapters/candidates/quspin_ad.py::QuspinAdAdapter` | `proposed_new_entry` | C-4 explicitly proposes `disorder_ensemble`; listed slugs are only existing public components and do not close that composite entry. |
| `fipy.pinn_reference_pipeline` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/10/new_entry`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `proposed_new_entry` | C-4 explicitly proposes `export_to_numpy_grid`; listed slugs are only existing public components and do not close that composite entry. |
| `fipy.inverse_parameter_estimation` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/11`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `component` | C-4 explicitly composes a solve with an external optimizer; the public block-diffusivity adapter supplies the solve component only. |
| `fipy.hybrid_unet_timestepping` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/12/new_entry`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `proposed_new_entry` | C-4 explicitly proposes `set_field_from_external`; listed slugs are only existing public components and do not close that composite entry. |
| `fipy.surrogate_model_training_data` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/13/new_entry`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `proposed_new_entry` | C-4 explicitly proposes `parametric_sweep_runner`; listed slugs are only existing public components and do not close that composite entry. |
| `fipy.multigrid_convergence_study` | FiPy | [] | `C4#/capabilities/14`<br>`C6A#5` | `unmatched` | The public linear-solve entry exposes no PyAMG selector; a generic solve is not enough to freeze the requested multigrid relation. |
| `fipy.reaction_diffusion_advection` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/15`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `component` | The C-4 chain explicitly includes DiffusionTerm plus solve; the public entry supplies only linear diffusion, not reaction or advection. |
| `fipy.bc_hard_constraint_validation` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/16`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `component` | The public entry supplies the solve component; constrain and error-evaluation components are not bridged. |
| `fipy.phase_field_solidification` | FiPy | [`sweep_nonlinear_diffusion`] | `C4#/capabilities/17`<br>`FINV#/s3_batch/selected/14`<br>`AD:adapters/candidates/fipy_ad_fixed_point.py::FipyAdFixedPointAdapter` | `component` | The public fixed-point adapter supplies a nonlinear sweep component; the phase-field coupled system is not exposed. |
| `fipy.electrochemical_transport` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/18`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `component` | The public entry supplies the diffusion/solve component; convection and electrochemical coupling remain unbridged. |
| `fipy.sensitivity_analysis_pde` | FiPy | [`solve_linear_diffusion`] | `C4#/capabilities/19/new_entry`<br>`FINV#/s3_batch/selected/13`<br>`AD:adapters/candidates/fipy_ad_block_diffusivity.py::FipyAdBlockDiffusivityAdapter` | `proposed_new_entry` | C-4 explicitly proposes `sensitivity_runner`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.dft_to_thermoelectric_fom` | BoltzTraP2 | [`getbands_energy`, `getbands_velocity`, `onsager_seebeck`] | `C4#/capabilities/20`<br>`BINV#/batch1_entries/0`<br>`BINV#/batch1_entries/1`<br>`BINV#/batch1_entries/7`<br>`AD:adapters/candidates/blt2_ad.py::Blt2AdAdapter`<br>`AD:adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | `component` | Public band and transport adapters expose interpolation-derived band quantities and Seebeck; parsing, conductivity, and the complete figure of merit remain absent. |
| `boltztrap2.doping_scan_zt` | BoltzTraP2 | [`onsager_seebeck`] | `C4#/capabilities/21/new_entry`<br>`BINV#/batch1_entries/7`<br>`AD:adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | `proposed_new_entry` | C-4 explicitly proposes `chemical_potential_sweep`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.effective_mass_tensor` | BoltzTraP2 | [`getbands_energy`, `getbands_velocity`] | `C4#/capabilities/22/new_entry`<br>`BINV#/batch1_entries/0`<br>`BINV#/batch1_entries/1`<br>`AD:adapters/candidates/blt2_ad.py::Blt2AdAdapter` | `proposed_new_entry` | C-4 explicitly proposes `effective_mass_from_bands`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.temperature_sweep_transport` | BoltzTraP2 | [`fd_dfdde`, `onsager_seebeck`] | `C4#/capabilities/23`<br>`BINV#/batch1_entries/3`<br>`BINV#/batch1_entries/7`<br>`AD:adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | `component` | The public transport adapter composes these transport primitives; the multi-temperature sweep controller is absent. |
| `boltztrap2.band_convergence_zt` | BoltzTraP2 | [`getbands_energy`, `onsager_seebeck`] | `C4#/capabilities/24`<br>`BINV#/batch1_entries/0`<br>`BINV#/batch1_entries/7`<br>`AD:adapters/candidates/blt2_ad.py::Blt2AdAdapter`<br>`AD:adapters/candidates/blt2_ad_transport.py::Blt2AdScatteringFitAdapter` | `component` | Public band/transport entries cover band and Seebeck components; multi-band convergence and full zT composition remain absent. |
| `boltztrap2.lattice_thermal_conductivity_integration` | BoltzTraP2 | [] | `C4#/capabilities/25/new_entry`<br>`C6A#5` | `proposed_new_entry` | C-4 explicitly proposes `kappa_lattice_combiner`; no existing C-6a public-route slug is reviewed as its implementation. |
| `boltztrap2.deformation_potential_mobility` | BoltzTraP2 | [`getbands_energy`, `getbands_velocity`] | `C4#/capabilities/26/new_entry`<br>`BINV#/batch1_entries/0`<br>`BINV#/batch1_entries/1`<br>`AD:adapters/candidates/blt2_ad.py::Blt2AdAdapter` | `proposed_new_entry` | C-4 explicitly proposes `deformation_potential_pipeline`; listed slugs are only existing public components and do not close that composite entry. |
| `boltztrap2.constant_relaxation_time_validation` | BoltzTraP2 | [] | `C4#/capabilities/27/new_entry`<br>`C6A#5` | `proposed_new_entry` | C-4 explicitly proposes `crta_vs_epw_comparison`; no existing C-6a public-route slug is reviewed as its implementation. |
| `boltztrap2.spin_resolved_transport` | BoltzTraP2 | [] | `C4#/capabilities/28`<br>`C6A#5` | `unmatched` | No allowed source proves that the public band/transport entries preserve the C-4 spin-channel structure; generic transport similarity is insufficient. |
| `boltztrap2.hall_coefficient` | BoltzTraP2 | [] | `C4#/capabilities/29`<br>`C6A#5` | `unmatched` | No selected public-route entry implements calc_hall; conductivity-family similarity is not a reviewed Hall relation. |
| `mdanalysis.trajectory_to_rdf` | MDAnalysis | [] | `C4#/capabilities/30`<br>`C6A#5` | `unmatched` | No first-batch inventory slug on the C-6a public route surface implements InterRDF. |
| `mdanalysis.membrane_analysis_suite` | MDAnalysis | [] | `C4#/capabilities/31`<br>`C6A#5` | `unmatched` | No first-batch inventory slug on the C-6a public route surface implements the membrane analysis module. |
| `mdanalysis.ion_distribution_analysis` | MDAnalysis | [] | `C4#/capabilities/32`<br>`C6A#5` | `unmatched` | No first-batch inventory slug on the C-6a public route surface implements InterRDF or a density-profile workflow. |
| `mdanalysis.protein_rmsd_rmsf` | MDAnalysis | [] | `C4#/capabilities/33`<br>`C6A#5` | `unmatched` | Inventory names such as rmsd are not frozen aliases of the public namespaced adapter slugs or of the C-4 RMSD/RMSF workflow. |
| `mdanalysis.hydrogen_bond_analysis` | MDAnalysis | [] | `C4#/capabilities/34`<br>`C6A#5` | `unmatched` | get_hbond_map and HydrogenBondAnalysis are different named APIs; no allowed source freezes a decomposition edge. |
| `mdanalysis.pca_essential_dynamics` | MDAnalysis | [] | `C4#/capabilities/35`<br>`C6A#5` | `unmatched` | rmsip is a PCA comparison metric, not a frozen alias or decomposition edge for the PCA workflow. |
| `mdanalysis.solvent_accessible_surface` | MDAnalysis | [] | `C4#/capabilities/36`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements SASA. |
| `mdanalysis.contact_analysis` | MDAnalysis | [] | `C4#/capabilities/37`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements Contacts; same-domain geometry entries are insufficient. |
| `mdanalysis.gmx_to_mdanalysis_pipeline` | MDAnalysis | [] | `C4#/capabilities/38`<br>`C6A#5` | `unmatched` | The pipeline names only broad analysis modules; no exact reviewed entry decomposition is present. |
| `mdanalysis.amber_to_mdanalysis_pipeline` | MDAnalysis | [] | `C4#/capabilities/39`<br>`C6A#5` | `unmatched` | The pipeline names only broad membrane analysis; no exact reviewed entry decomposition is present. |
| `mdanalysis.free_energy_landscape` | MDAnalysis | [] | `C4#/capabilities/40/new_entry`<br>`C6A#5` | `proposed_new_entry` | C-4 explicitly proposes `free_energy_surface`; no existing C-6a public-route slug is reviewed as its implementation. |
| `mdanalysis.clustering_conformational_states` | MDAnalysis | [] | `C4#/capabilities/41`<br>`C6A#5` | `unmatched` | No reviewed edge connects the public RMSD/superposition entries to the unspecified clustering operation. |
| `pymatgen.structure_to_vasp_input` | pymatgen | [] | `C4#/capabilities/42`<br>`C6A#5` | `unmatched` | Lattice/coordinate entries are not frozen components of InputSet/write_input by the allowed sources. |
| `pymatgen.structure_to_qe_input` | pymatgen | [] | `C4#/capabilities/43`<br>`C6A#5` | `unmatched` | Lattice/coordinate entries are not frozen components of QEInput/write_input by the allowed sources. |
| `pymatgen.phase_diagram_construction` | pymatgen | [] | `C4#/capabilities/44`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements ComputedEntry, PhaseDiagram, or PDPlotter. |
| `pymatgen.pourbaix_diagram` | pymatgen | [] | `C4#/capabilities/45`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements PourbaixDiagram or PourbaixPlotter. |
| `pymatgen.high_throughput_structure_generation` | pymatgen | [] | `C4#/capabilities/46`<br>`C6A#5` | `unmatched` | Structure-level similarity does not establish an entry edge to Substitutor or ordered/disordered generation. |
| `pymatgen.cif_to_structure_analysis` | pymatgen | [] | `C4#/capabilities/47`<br>`C6A#5` | `unmatched` | No reviewed edge connects the available lattice entries to from_file, SpacegroupAnalyzer, or CrystalNN. |
| `pymatgen.elastic_tensor_workflow` | pymatgen | [`elastic_compliance_tensor`, `elastic_g_vrh`, `elastic_k_reuss`, `elastic_k_voigt`, `elastic_k_vrh`, `elastic_universal_anisotropy`, `elastic_y_mod`] | `C4#/capabilities/48`<br>`PINV#/entries/2`<br>`PINV#/entries/3`<br>`PINV#/entries/4`<br>`PINV#/entries/5`<br>`PINV#/entries/6`<br>`PINV#/entries/7`<br>`PINV#/entries/8`<br>`AD:adapters/candidates/pmg_ad_elasticity.py::PmgAdElasticAdapter` | `component` | C-4 explicitly names ElasticTensor and every listed inventory locator is an ElasticTensor member loaded by the public elasticity adapter; Stress workflow steps remain absent. |
| `pymatgen.diffusion_analysis` | pymatgen | [] | `C4#/capabilities/49`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements DiffusionAnalyzer or MigrationHop. |
| `pymatgen.xrd_pattern_simulation` | pymatgen | [] | `C4#/capabilities/50`<br>`C6A#5` | `unmatched` | lattice_d_hkl is physically related to diffraction, but C-4 names XRDCalculator/DiffractionPattern and no allowed source freezes the decomposition edge. |
| `pymatgen.electronic_structure_analysis` | pymatgen | [] | `C4#/capabilities/51`<br>`C6A#5` | `unmatched` | The selected public-route surface has no Dos, BandStructure, or BSPlotter entry. |
| `pymatgen.surface_slab_generation` | pymatgen | [] | `C4#/capabilities/52`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements SlabGenerator. |
| `pymatgen.defect_formation_energy` | pymatgen | [] | `C4#/capabilities/53`<br>`C6A#5` | `unmatched` | No first-batch inventory/public-adapter entry implements Defect or DefectFormationEnergy. |

## 5. Summary and C-7 handoff

| host | exact | component | proposed new entry | unmatched | total |
|---|---:|---:|---:|---:|---:|
| QuSpin | 0 | 5 | 5 | 0 | 10 |
| FiPy | 0 | 5 | 4 | 1 | 10 |
| BoltzTraP2 | 0 | 3 | 5 | 2 | 10 |
| MDAnalysis | 0 | 0 | 1 | 11 | 12 |
| pymatgen | 0 | 1 | 0 | 11 | 12 |
| **total** | **0** | **14** | **15** | **25** | **54** |

The actionable result for a later registry-view design is deliberately small:

- no row has a reviewed complete or exact public route;
- 14 rows have one or more reviewed public components, always with a stated
  remainder;
- all 15 C-4 `new_entry` proposals retain `proposed_new_entry` status even when
  an existing component is listed;
- 25 rows remain unmatched rather than being upgraded by analogy.

Any later structured projection should carry these four statuses verbatim and
keep the exact source locators. It must not turn a non-empty slug list into a
boolean claim that the capability is implemented.

## 6. Checks and nonclaims

The author mechanically checked row order and coverage against C-4, confirmed
that the 15 proposal rows equal the 15 non-null `new_entry` fields, and confirmed
that every listed slug belongs both to the relevant selected inventory batch and
to C-6a's literal public adapter-route surface. These checks validate document
consistency only; they do not create relation evidence.

The temporary author-side audit helper and its output are not delivered, are not
canonical bytes, and are not a frozen serialization contract.

This manifest does **not** claim:

- benchmark execution, measurement, grading, performance, or correctness;
- a complete interface bridge for any of the 54 capabilities;
- that an existing component implements a proposed new entry;
- that public adapter loading proves native host coverage or differentiability;
- that unmatched relationships are impossible; only that they are absent from
  the allowed frozen inputs;
- registry, schema, core-API, target, protocol, or authority changes.
