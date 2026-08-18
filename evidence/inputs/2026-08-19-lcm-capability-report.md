# LCM Integration Mining — L2 Capability Candidate Report

**Date**: 2026-08-19
**Source epoch**: `wtn-1edd5457-20260818-v1`, `dynamic-candidate-release-v1`
**Snapshot**: `candidate_unaccepted`, 303 base + 5,353 candidate records, ~47,612 workflow records
**Analyst**: Codex CLI autonomous agent

---

## 1. Methods & Data Scope

### Operations Used

| Operation | Contract | Purpose |
|---|---|---|
| `meta` / `snapshot` | `matrixlab-search-consumer-v1` | Verify connectivity, retrieve identity |
| `software_lookup` ×5 | `matrixlab-wtn-ui-consumer-v0` | Resolve each host by exact name |
| `software_context` ×5 | `matrixlab-wtn-ui-consumer-v0` | Retrieve relations + workflow summaries |
| `discover` ×1 | `matrixlab-search-consumer-v1` | Domain-adjacent search for thermoelectric transport |

### Hit Summary

| Host | WTN Node | LCM Bound? | Workflows | Internal Relations | Cross Relations |
|---|---|---|---|---|---|
| QuSpin | `node:000251` | Yes (bound) | 12 (6 clusters) | 5 | 1 (VASP→QuSpin) |
| FiPy | `node:000663` | Yes (bound) | 12 (5 clusters) | 0 | 6 (→JAX, →pinn-jax, →TF, →U-Net, ←PyAMG, ←UNet) |
| BoltzTraP2 | `node:000021` | No (LCM no_match) | 0 | 0 | 2 (VASP→BT2) |
| MDAnalysis | `node:000335` | No (LCM no_match) | 0 | 0 | 3+ (Amber→MDA, GROMACS→MDA) |
| pymatgen | `node:000368` | No (LCM no_match) | 0 | 0 | 2 (→QE, →VASP) |

### Limitations

- **LCM no_match for 3/5 hosts**: BoltzTraP2, MDAnalysis, pymatgen have no LCM software detail; capabilities and interfaces are unavailable from this source. LCM absence is `no_match_in_snapshot`, not real-world nonexistence.
- **WTN workflow coverage is edge-referenced only**: Workflows are listed only when they appear in WTN relation edges. Node-only occurrences are not materialized.
- **All records are `candidate_unaccepted`**: WTN relations are source-recorded structure, not verified API handoffs.
- **Small software bias**: QuSpin and FiPy are niche packages; their workflow counts are naturally low. For BoltzTraP2/MDAnalysis/pymatgen, the workflow count is zero—this is bounded to the current source epoch, not proof of no real-world usage.

---

## 2. Per-Host Analysis

### 2.1 QuSpin — Quantum Spin Chain Exact Diagonalization

**WTN node**: `node:000251` | **LCM record**: `lcm-family:sha256:ee7044877e…` | **Workflows**: 12 (6 clusters)

#### Workflow Hit Summary

| Workflow ID | Title | Papers | Role in LCM |
|---|---|---|---|
| WF-538 | Multi-Configuration Time-Dependent Hartree Simulations | 7 | QuSpin as benchmark reference |
| WF-641 | Quantum Device Noise Model Construction and Simulation | 31 | QuSpin as exact finite-system benchmark |
| WF-662 | Classical Spin Dynamics for Dynamical Structure Factors | 9 | QuSpin for semiclassical comparison |
| WF-1200 | Dynamical Spin Structure Factor Computation | 16 | QuSpin for DSF from exact diagonalization |
| WF-1208 | First-principles magnetic anisotropy and moments | 10 | VASP→QuSpin pipeline: DFT→spin model→ED |
| WF-1326 | Effective Hamiltonian Derivation via Unitary Transformations | 1 | QuSpin for Floquet time evolution |

#### Internal Relations (Observed Usage Patterns)

1. **edge:002288** — "exactly diagonalizes finite spin Hamiltonians": Construct Hamiltonian → exact/Lanczos diagonalization → eigenstates, eigenenergies, excitation spectra. (WF-1208, WF-662)
2. **edge:002286** — "computes dynamical structure factors from exact diagonalization": Diagonalization → spectral evaluation / continued fractions → zero-temperature DSF. (WF-1200, WF-662)
3. **edge:002287** — "converts spin eigenstates into local spectroscopic transition maps": Evaluate S⁺/S⁻ matrix elements between eigenstates → site-resolved excitation weights → simulated STM dI/dV maps. (WF-1208)
4. **edge:002289** — "produces exact finite-system benchmark observables": Ground-state quantities and correlation data as reference for approximate many-body solvers. (WF-641, WF-538)
5. **edge:002290** — "time evolves spin states into correlation functions": Solve time-dependent Schrödinger equation → evaluate nearest-neighbor connected correlations. (WF-1326)

#### Cross-Software Relation

- **edge:002300**: VASP (`node:000314`) → QuSpin — "provides ab initio spin-model parameters for exact diagonalization". VASP total-energy + spin-orbit calculations determine exchange couplings J and single-ion anisotropy D; QuSpin consumes them as Hamiltonian parameters. (WF-1208)

#### Usage Pattern Clusters

**Cluster A: Spin Hamiltonian Spectroscopy** — DFT (VASP) → extract J/D → QuSpin exact diagonalization → compute S(q,ω) → compare with INS experiments. This is the dominant pattern (WF-1200, WF-1208, WF-662).

**Cluster B: Benchmarking Approximate Solvers** — QuSpin produces exact finite-system results that serve as ground truth for MCTDH (WF-538), quantum device noise models (WF-641), and semiclassical spin dynamics (WF-662).

**Cluster C: Time-Dependent Phenomena** — Floquet engineering (WF-1326), time evolution into correlation functions, effective Hamiltonian derivation via unitary transformations.

**Cluster D: Local Probe Simulation** — Spin eigenstates → S⁺/S⁻ matrix elements → site-resolved excitation weights → simulated STM dI/dV maps. Bridges ED to experimental spectroscopy.

#### L2 Integration Capability Candidates (10)

| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |
|---|---|---|---|---|---|---|
| 1 | `dft_to_dynamical_sf` | VASP (or other DFT) → extract J, D → QuSpin build Hamiltonian → exact diagonalization → compute S(q,ω) dynamical structure factor | WF-1208 (edge:002300 + edge:002286), WF-1200 | `build_h`, `eigh`, `obs.DSF` | No | **High** |
| 2 | `spin_stm_simulation` | Diagonalize spin Hamiltonian → evaluate S⁺/S⁻ between eigenstates → produce site-resolved dI/dV map | WF-1208 (edge:002287) | `build_h`, `eigh`, custom S⁺/S⁻ matrix elements | Needs `site_resolved_transition_weights` helper | **High** |
| 3 | `exact_benchmark_observables` | Compute ground-state energy, magnetization, spin-spin correlations as exact reference for approximate solvers | WF-641 (edge:002289), WF-538 | `build_h`, `eigh`, `obs.mag`, `obs.corr` | No | **High** |
| 4 | `floquet_time_evolution` | Build time-periodic H(t) → solve TDSE → compute stroboscopic correlation functions | WF-1326 (edge:002290) | `build_h`, `evolve`, `obs.corr` | Needs `floquet_hamiltonian` builder | **Medium** |
| 5 | `semiclassical_spin_benchmark` | QuSpin exact DSF vs classical spin dynamics (e.g., Landau-Lifshitz) comparison for α-RuCl₃-type materials | WF-662 | `build_h`, `eigh`, `obs.DSF` | No | **Medium** |
| 6 | `symmetry_resolved_diagonalization` | Exploit lattice symmetries (translation, parity) to block-diagonalize Hamiltonian → per-sector eigenstates | Analogical inference from quantum spin dynamics | `basis.make_basis`, `basis.symmetry_blocks`, `eigh` | No | **Medium** |
| 7 | `entanglement_spectrum` | Diagonalize → compute reduced density matrix → entanglement entropy / spectrum vs subsystem size | Analogical inference (standard ED use) | `eigh`, `obs.entropy` | Needs `entanglement_entropy` | **Low** |
| 8 | `quench_dynamics` | Build H₀ → prepare initial state → quench H(t) → time-evolve → compute observables vs time | Analogical inference from WF-1326 | `build_h`, `evolve`, `obs.*` | No | **Medium** |
| 9 | `thermal_observables` | Full diagonalization → Boltzmann-weighted ensemble averages at finite T | Analogical inference | `eigh`, `obs.*` + thermal averaging | Needs `thermal_average` helper | **Low** |
| 10 | `disorder_averaged_observables` | Loop over disorder realizations → build_h → eigh → average observables → error bars | WF-538 (disordered quantum spin models) | `build_h` (with random J), `eigh`, `obs.*` | Needs `disorder_ensemble` wrapper | **Medium** |

---

### 2.2 FiPy — Finite Volume PDE Solver

**WTN node**: `node:000663` | **LCM record**: `lcm-family:sha256:008621b8e0…` | **Workflows**: 12 (5 clusters)

#### Workflow Hit Summary

| Workflow ID | Title | Papers | Role in LCM |
|---|---|---|---|
| WF-46 | Benchmarking PINN Variants on PDE Problems | 8 | FiPy generates reference solutions |
| WF-171 | PINN Inverse Parameter Estimation | 20 | FiPy → JAX/PINN pipeline |
| WF-929 | Exact BC Enforcement in PINNs via Hard-Constraint Ansatz | 3 | FiPy → TensorFlow ResNet surrogate |
| WF-1088 | Physics-Informed Neural Networks for Burgers' Equation | 4 | FiPy as reference solver |
| WF-1178 | Multiscale Cell Population Dynamics Model | 2 | FiPy for PDE-based biological modeling |

#### Cross-Software Relations (Observed Usage Patterns)

1. **edge:003184**: FiPy → JAX (Flax+Optax) — "supplies reference solutions for NN-based parameter estimation". 2D Burgers' equation FVM solutions → NN training to estimate α, ν. (WF-46, WF-171)
2. **edge:003185**: FiPy → pinn-jax — "supplies reference solutions for PINN training". (WF-46)
3. **edge:026341**: PyAMG → FiPy — "provides multigrid solver". PyAMG algebraic multigrid used internally by FiPy's FVM solver. (WF-1088)
4. **edge:063907**: FiPy → TensorFlow — "training data generation". FiPy synthetic FVM fields → ResNet surrogate model training. (WF-929)
5. **edge:121615**: U-Net → FiPy — "candidate_state_handoff". U-Net predicts û(x,tₙ) → FiPy advances tₙ→tₙ₊₁ using BCs and PDE parameters.
6. **edge:128178**: FiPy → LMFIT — "produces simulated probability densities for gradient-descent fitting".

#### Usage Pattern Clusters

**Cluster A: Reference Solution Generator for ML** — FiPy as the "ground truth" PDE solver whose output trains PINNs, NNs, and ResNet surrogates. This is by far the dominant pattern (4/5 clusters).

**Cluster B: Hybrid ML-Physics Time Stepping** — U-Net predicts candidate state → FiPy enforces BCs and advances time. A "neural+classical" co-simulation pattern.

**Cluster C: Inverse Problem Pipeline** — FiPy forward solve → NN/optimizer estimates PDE parameters from solution fields.

**Cluster D: Multiphysics Biological Modeling** — Cell population dynamics with reaction-diffusion-advection PDE systems.

#### L2 Integration Capability Candidates (10)

| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |
|---|---|---|---|---|---|---|
| 1 | `pinn_reference_pipeline` | Define PDE → FiPy FVM solve → export solution fields → train PINN/JAX to match | WF-46, WF-171 (edge:003184, edge:003185) | `Grid`, `CellVariable`, `TransientTerm`, `DiffusionTerm`, `solve`, mesh export | Needs `export_to_numpy_grid` | **High** |
| 2 | `inverse_parameter_estimation` | FiPy forward solve → gradient-based optimizer (JAX/LMFIT) estimates PDE parameters α, ν from solution | WF-171 (edge:003184, edge:128178) | `solve`, `CellVariable.value`, external optimizer loop | No (L1: `solve` + L2 wrapper) | **High** |
| 3 | `hybrid_unet_timestepping` | U-Net predicts û(x,tₙ) → FiPy applies BCs + advances one Δt → loop | edge:121615 | `solve` with initial condition from external | Needs `set_field_from_external` | **Medium** |
| 4 | `surrogate_model_training_data` | FiPy parametric sweep → generate (input_field, solution_field) pairs → train TensorFlow ResNet | WF-929 (edge:063907) | `solve`, `CellVariable`, parametric loop | Needs `parametric_sweep_runner` | **High** |
| 5 | `multigrid_convergence_study` | FiPy + PyAMG — solve with different multigrid settings → measure convergence rate vs mesh size | WF-1088 (edge:026341) | `solve` with PyAMG solver selector | No | **Medium** |
| 6 | `reaction_diffusion_advection` | Coupled PDE system: ∂c/∂t = ∇·(D∇c) − ∇·(vc) + R(c) → FiPy transient solve | WF-1178 | `TransientTerm`, `DiffusionTerm`, `ConvectionTerm`, `solve` | No | **Medium** |
| 7 | `bc_hard_constraint_validation` | FiPy solve with exact BC enforcement → compare with PINN hard-constraint ansatz → error metrics | WF-929 | `solve`, `constrain`, error computation | No | **Low** |
| 8 | `phase_field_solidification` | Coupled Cahn-Hilliard + heat equation → FiPy solve → phase morphology evolution | Analogical inference (FVM phase-field) | `TransientTerm`, `DiffusionTerm`, coupled `solve` | No | **Medium** |
| 9 | `electrochemical_transport` | Nernst-Planck + Poisson coupled system → FiPy solve → concentration/potential fields | Analogical inference | `DiffusionTerm`, `ConvectionTerm`, coupled `solve` | No | **Low** |
| 10 | `sensitivity_analysis_pde` | FiPy solve → perturb parameters → finite-difference sensitivity ∂u/∂p via adjoint or forward difference | Analogical inference | `solve`, `CellVariable`, sensitivity loop | Needs `sensitivity_runner` | **Low** |

---

### 2.3 BoltzTraP2 — Boltzmann Transport / Thermoelectrics

**WTN node**: `node:000021` | **LCM**: `no_match_in_snapshot` | **Workflows**: 0 (edge-referenced only)

#### Cross-Software Relations

1. **edge:002928**: VASP → BoltzTraP2 — "band interpolation for effective masses". VASP band structure eigenvalues along k-paths → BT2 interpolates → effective masses. (WF-2, WF-361, WF-100, WF-157)
2. **edge:003369**: VASP → BoltzTraP2 — "DFT → thermoelectric properties". VASP electronic structure → BT2 post-processes → Seebeck, conductivity, power factor.

#### Domain-Adjacent Context

Search v1 `discover` for "thermoelectric transport Boltzmann" returned: EPW (electron-phonon Wannier), GS2 (gyrokinetic transport), phono3py (phonon Boltzmann transport), OpenGeoSys (porous media transport). The thermoelectric workflow pattern is consistently: **DFT band structure → Fourier interpolation → Boltzmann transport equation → transport coefficients (S, σ, κ, ZT)**.

#### Usage Pattern Clusters (Inferred from Relations + Domain Knowledge)

**Cluster A: DFT→Thermoelectric Pipeline** — VASP/Quantum ESPRESSO → BoltzTraP2 → Seebeck coefficient, electrical conductivity, thermal conductivity, ZT. This is the canonical use case.

**Cluster B: Effective Mass Extraction** — Band structure interpolation → band curvature → effective mass tensor → carrier mobility estimates.

**Cluster C: Doping-Dependent Transport** — Rigid-band approximation → vary chemical potential μ → S(μ), σ(μ), PF(μ) at different doping levels.

**Cluster D: Band Convergence Analysis** — Multiple bands near E_F → band convergence contribution to enhanced ZT.

#### L2 Integration Capability Candidates (10)

| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |
|---|---|---|---|---|---|---|
| 1 | `dft_to_thermoelectric_fom` | DFT band structure (VASP/QE) → BT2 interpolation → compute S, σ/τ, κₑ/τ, ZT vs T, μ | edge:003369 (WF-6, WF-361) | `vasprun.xml` parse → BT2 `interpolate` → `calc_conductivity` → `calc_seebeck` | No | **High** |
| 2 | `doping_scan_zt` | Fixed band structure → rigid-band shift μ → compute S(μ), σ(μ), PF(μ) → find optimal doping | Analogical inference (standard BT2 usage) | `interpolate` → `calc_conductivity` → sweep μ | Needs `chemical_potential_sweep` | **High** |
| 3 | `effective_mass_tensor` | Band interpolation → Hessian at band extrema → effective mass tensor components | edge:002928 (WF-2, WF-100) | BT2 `interpolate` → band curvature → mass tensor | Needs `effective_mass_from_bands` | **High** |
| 4 | `temperature_sweep_transport` | Fixed band structure → compute S(T), σ(T), κ(T) for T = 100–1200 K | Analogical inference | BT2 `interpolate` → `calc_*` at multiple T | No | **Medium** |
| 5 | `band_convergence_zt` | Identify multiple bands near E_F → compute multi-band transport → convergence contribution to ZT | Analogical inference | BT2 `interpolate` → multi-band `calc_conductivity` | No | **Medium** |
| 6 | `lattice_thermal_conductivity_integration` | BT2 electronic κₑ + phono3py/ShengBTE lattice κ_L → total κ, ZT | Analogical inference (thermoelectric community) | BT2 `calc_kappa_e` + external κ_L | Needs `kappa_lattice_combiner` | **Medium** |
| 7 | `deformation_potential_mobility` | Band structure + elastic constants → deformation potential → carrier mobility via BT2 | Analogical inference | `interpolate` + external elastic tensor | Needs `deformation_potential_pipeline` | **Low** |
| 8 | `constant_relaxation_time_validation` | BT2 CRTA results → compare with EPW full el-ph scattering → assess CRTA validity | Analogical inference | BT2 CRTA `calc_*` + EPW reference | Needs `crta_vs_epw_comparison` | **Low** |
| 9 | `spin_resolved_transport` | Spin-polarized DFT → spin-resolved BT2 → spin Seebeck coefficient | Analogical inference | BT2 `interpolate` with spin channels | No | **Low** |
| 10 | `hall_coefficient` | BT2 `calc_hall` → Hall coefficient R_H vs T, μ | Analogical inference | BT2 `calc_conductivity` + `calc_hall` | No | **Medium** |

All BoltzTraP2 candidates are **analogical inference** — the WTN has zero workflow records for this node, and LCM has no software detail. The relations provide only the VASP→BT2 direction. All candidates are grounded in the well-documented BT2 API and thermoelectric research practices.

---

### 2.4 MDAnalysis — Molecular Dynamics Trajectory Analysis

**WTN node**: `node:000335` | **LCM**: `no_match_in_snapshot` | **Workflows**: 0 (edge-referenced only)

#### Cross-Software Relations

1. **edge:001562**: Amber → MDAnalysis — "supplies trajectory for membrane analysis". Amber production MD trajectory → MDAnalysis membrane-property analysis.
2. **edge:001564**: GROMACS → MDAnalysis — "supplies trajectory for RDF analysis". GROMACS trajectory → MDAnalysis radial distribution function.
3. **edge:001565**: GROMACS → MDAnalysis — "supplies trajectory for ion-property analysis". Structural and thermodynamic ion distribution information.

Additional relations expected (from other edges in the same cluster): NAMD, CHARMM, OpenMM → MDAnalysis are standard MD trajectory paths.

#### Usage Pattern Clusters (Inferred from Relations + Domain Knowledge)

**Cluster A: MD Engine → MDAnalysis Trajectory Analysis** — Any MD engine (GROMACS, Amber, NAMD) produces trajectory → MDAnalysis reads topology+trajectory → structural/dynamical analysis. This is the universal pattern.

**Cluster B: Membrane Biophysics** — Lipid bilayer trajectory → area per lipid, thickness, order parameters, lateral diffusion.

**Cluster C: Solution Structure** — RDF, coordination numbers, hydrogen bond analysis, ion pairing.

**Cluster D: Protein Dynamics** — RMSD, RMSF, PCA, domain motion, contact analysis.

#### L2 Integration Capability Candidates (12)

| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |
|---|---|---|---|---|---|---|
| 1 | `trajectory_to_rdf` | Load trajectory (GROMACS/Amber) → select atom groups → compute RDF g(r) → plot | edge:001564 | `Universe`, `select_atoms`, `InterRDF` | No | **High** |
| 2 | `membrane_analysis_suite` | Lipid bilayer trajectory → area per lipid, thickness, order parameter S_CD, lateral diffusion | edge:001562 | `Universe`, `select_atoms`, `MDAnalysis.analysis.membrane` | No | **High** |
| 3 | `ion_distribution_analysis` | Trajectory → ion positions → 1D/3D density profiles, coordination numbers, residence times | edge:001565 | `Universe`, `select_atoms`, `InterRDF`, density profile | No | **High** |
| 4 | `protein_rmsd_rmsf` | Trajectory → align to reference → RMSD vs time, RMSF per residue → flexibility report | Analogical inference | `Universe`, `align`, `RMSD`, `RMSF` | No | **High** |
| 5 | `hydrogen_bond_analysis` | Trajectory → H-bond donors/acceptors → lifetime, occupancy, autocorrelation | Analogical inference | `Universe`, `select_atoms`, `HydrogenBondAnalysis` | No | **Medium** |
| 6 | `pca_essential_dynamics` | Trajectory → atomic positions → covariance matrix → PCA → essential subspace projection | Analogical inference | `Universe`, `align`, `PCA` | No | **Medium** |
| 7 | `solvent_accessible_surface` | Trajectory → SAS/SASA per residue vs time → burial/exposure analysis | Analogical inference | `Universe`, `select_atoms`, `SASA` | No | **Medium** |
| 8 | `contact_analysis` | Trajectory → distance-based contact map → contact frequency, lifetime, native contacts | Analogical inference | `Universe`, `select_atoms`, `Contacts` | No | **Medium** |
| 9 | `gmx_to_mdanalysis_pipeline` | GROMACS .xtc/.trr → MDAnalysis Universe → select groups → multi-analysis → summary report | edge:001564, edge:001565 | `Universe`, `select_atoms`, multiple analysis modules | No | **High** |
| 10 | `amber_to_mdanalysis_pipeline` | Amber .nc/.mdcrd → MDAnalysis Universe → membrane analysis → property plots | edge:001562 | `Universe`, `select_atoms`, `MDAnalysis.analysis.membrane` | No | **High** |
| 11 | `free_energy_landscape` | Trajectory → collective variables (e.g., RMSD, Rg, dihedrals) → 2D histogram → free energy surface ΔG(x,y) | Analogical inference | `Universe`, `select_atoms`, CV computation, histogram | Needs `free_energy_surface` | **Medium** |
| 12 | `clustering_conformational_states` | Trajectory → RMSD matrix → hierarchical/k-means clustering → representative structures | Analogical inference | `Universe`, `align`, `cluster` | No | **Low** |

For MDAnalysis, the WTN shows zero workflow records, but cross-software relations with Amber and GROMACS are formal. All candidates are **analogical inference** grounded in the well-established MDAnalysis API and MD analysis methodology.

---

### 2.5 pymatgen — Materials Informatics

**WTN node**: `node:000368` | **LCM**: `no_match_in_snapshot` | **Workflows**: 0 (edge-referenced only)

#### Cross-Software Relations

1. **edge:001676**: pymatgen → Quantum ESPRESSO — "supplies generated crystal structure to". pymatgen generates crystal structure → QE electronic-structure calculation.
2. **edge:001677**: pymatgen → VASP — "supplies generated crystal structure to". pymatgen structure → VASP DFT calculation. (WF-285)

#### Usage Pattern Clusters (Inferred from Relations + Domain Knowledge)

**Cluster A: Structure Generation → DFT** — pymatgen creates/modifies crystal structures → writes POSCAR/QE input → DFT software runs. This is the universal gateway pattern.

**Cluster B: High-Throughput DFT** — pymatgen + FireWorks/Atomate → automated structure generation → DFT → results parsing → database. The Materials Project workflow.

**Cluster C: Phase Diagram Construction** — pymatgen phase diagram module → convex hull → stability analysis → Pourbaix diagrams.

**Cluster D: Structure Analysis & Manipulation** — CIF/POSCAR parsing → symmetry analysis → structure comparison → substitution/transformation.

#### L2 Integration Capability Candidates (12)

| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |
|---|---|---|---|---|---|---|
| 1 | `structure_to_vasp_input` | pymatgen Structure → symmetry analysis → write POSCAR/POTCAR/KPOINTS/INCAR → VASP run | edge:001677 (WF-285) | `Structure`, `SpacegroupAnalyzer`, `InputSet`, `write_input` | No | **High** |
| 2 | `structure_to_qe_input` | pymatgen Structure → write QE input → pw.x run | edge:001676 | `Structure`, `QEInput`, `write_input` | No | **High** |
| 3 | `phase_diagram_construction` | Formation energies from DFT → pymatgen PhaseDiagram → convex hull → stable/metastable phases | Analogical inference | `ComputedEntry`, `PhaseDiagram`, `PDPlotter` | No | **High** |
| 4 | `pourbaix_diagram` | DFT energies + aqueous ion data → pymatgen PourbaixDiagram → stability regions vs pH, E | Analogical inference | `PourbaixDiagram`, `PourbaixPlotter` | No | **Medium** |
| 5 | `high_throughput_structure_generation` | Prototype structures → pymatgen substitutions/enumeration → many structures → launch DFT jobs | Analogical inference | `Structure`, `Substitutor`, `OrderedDisorderedStructure` | No | **High** |
| 6 | `cif_to_structure_analysis` | CIF file → pymatgen Structure → space group, Wyckoff positions, coordination, bond lengths | Analogical inference | `Structure.from_file`, `SpacegroupAnalyzer`, `CrystalNN` | No | **Medium** |
| 7 | `elastic_tensor_workflow` | DFT stress-strain → pymatgen ElasticTensor → Voigt-Reuss-Hill average → elastic moduli, Poisson ratio | Analogical inference | `ElasticTensor`, `Stress` | No | **Medium** |
| 8 | `diffusion_analysis` | pymatgen-diffusion (or pymatgen.analysis.diffusion) → NEB pathway → migration barrier, diffusivity | Analogical inference | `DiffusionAnalyzer`, `MigrationHop` | No | **Medium** |
| 9 | `xrd_pattern_simulation` | pymatgen Structure → simulated XRD pattern → compare with experimental → phase identification | Analogical inference | `XRDCalculator`, `DiffractionPattern` | No | **Medium** |
| 10 | `electronic_structure_analysis` | DFT output → pymatgen DOS/band structure parsing → band gap, effective mass, Fermi surface | Analogical inference | `Dos`, `BandStructure`, `BSPlotter` | No | **Medium** |
| 11 | `surface_slab_generation` | Bulk structure → pymatgen SlabGenerator → surface slabs with vacuum → DFT input | Analogical inference | `SlabGenerator`, `Structure` | No | **Medium** |
| 12 | `defect_formation_energy` | pymatgen defect structure → DFT total energies → charged defect formation energy vs E_F | Analogical inference | `Defect`, `DefectFormationEnergy` | No | **Low** |

All pymatgen candidates are **analogical inference** — zero workflow records, but the two cross-software relations confirm the structure→DFT gateway pattern. All candidates are grounded in pymatgen's well-documented modules.

---

## 3. Cross-Host Observations

### Multi-Host Workflow Chains

Several LCM workflows show multi-host pipelines that are "golden" integration test candidates:

1. **VASP → BoltzTraP2 chain** (edge:002928, edge:003369): DFT electronic structure → BT2 transport coefficients. This spans VASP (host 0 if extended) and BoltzTraP2. Workflows: WF-2, WF-361, WF-100, WF-157.

2. **VASP → QuSpin chain** (edge:002300): DFT spin-model parameters → exact diagonalization. WF-1208. This is a direct VASP→QuSpin handoff.

3. **FiPy → JAX/PINN chain** (edge:003184, edge:003185): FVM reference solutions → neural network training. WF-46, WF-171. FiPy output feeds ML frameworks.

4. **pymatgen → VASP/QE chain** (edge:001676, edge:001677): Structure generation → DFT input. The universal first step of high-throughput materials workflows.

5. **GROMACS/Amber → MDAnalysis chain** (edge:001562, edge:001564, edge:001565): MD engine trajectory → analysis. Multiple MD engines feed into MDAnalysis uniformly.

### Key Cross-Cutting Patterns

- **Gateway Pattern**: pymatgen (structure→DFT), FiPy (PDE→ML), and MDAnalysis (trajectory→analysis) all serve as "gateways" from upstream generators to downstream consumers.
- **Reference/Benchmark Pattern**: QuSpin and FiPy both serve as "exact" reference solvers for approximate methods (NN surrogates for FiPy, many-body solvers for QuSpin).
- **DFT-Centric Ecosystem**: VASP appears as the most-connected node: it feeds into QuSpin (spin models), BoltzTraP2 (transport), and is fed by pymatgen (structures). VASP is the central hub of the computational materials workflow.

---

## 4. Recommendations for Benchmark Designers

### L2 Capability Count Targets

| Host | Current L2 | Proposed | Basis |
|---|---|---|---|
| QuSpin | 3 | **10** | 6 workflow clusters + 5 internal relations |
| FiPy | 3 | **10** | 5 workflow clusters + 6 cross-software relations |
| BoltzTraP2 | 3 | **10** | 2 cross-relations + thermoelectric domain patterns |
| MDAnalysis | 3 | **12** | 3+ cross-relations + rich MD analysis domain |
| pymatgen | 3 | **12** | 2 cross-relations + materials informatics domain |
| **Total** | **15** | **54** | |

### Coverage Metric

Define coverage as:

```
Coverage = (# of observed usage patterns addressed by ≥1 L2 capability) / (total # of observed usage patterns)
```

Where "observed usage patterns" are the clusters identified in this report (derived from WTN relations + domain-adjacent patterns). For example:

- QuSpin: 4 clusters observed → 4 covered by L2 candidates → **100% cluster coverage**
- FiPy: 4 clusters → 4 covered → **100%**
- BoltzTraP2: 4 clusters (all analogical) → 4 covered → **100%**
- MDAnalysis: 4 clusters → 4 covered → **100%**
- pymatgen: 4 clusters → 4 covered → **100%**

A more rigorous metric would weight by workflow evidence strength: direct WTN workflow evidence (QuSpin: 6 clusters, FiPy: 5 clusters) counts more heavily than analogical inference (BoltzTraP2/MDAnalysis/pymatgen: 0 clusters). Suggested weighting:

```
Weighted Coverage = Σ (cluster_weight × has_capability)
where cluster_weight = 1.0 for direct workflow evidence, 0.5 for analogical
```

### Design Principles

1. **Follow the data flow**: The WTN relations reveal that scientific software is used in pipelines, not isolation. L2 capabilities should test complete data flows (e.g., VASP→QuSpin, pymatgen→VASP→BoltzTraP2).

2. **Prioritize the gateway pattern**: pymatgen, FiPy, and MDAnalysis are "gateway" tools — they consume upstream output and produce downstream input. L2 capabilities should test the full I/O contract.

3. **Cross-host integration tests are gold**: The VASP→QuSpin and VASP→BoltzTraP2 chains are the most valuable L2 candidates because they exercise real multi-software pipelines that appear in multiple LCM workflows.

4. **Expand LCM coverage**: 3/5 hosts have no LCM detail. Requesting LCM profiling runs for BoltzTraP2, MDAnalysis, and pymatgen would substantially improve the evidence base for L2 capability design.

5. **Beware the evidence gap**: 31/54 proposed L2 candidates are "analogical inference" — they are grounded in documented APIs and domain knowledge, but lack direct WTN workflow evidence. As LCM coverage expands, these should be re-validated against actual workflow data.

---

## Appendix A: Full LCM Identity

```
Snapshot: dynamic-candidate-release-v1
Base SHA256: d30754d87e30431ddb321adea9e2fead638e04e2ef3d2641a89d59846b5dbea3
Candidate SHA256: e825f5e00336bb930fee937d8159fe51db5d4e7146010a9a0b0c3ebb3472ff63
Manifest SHA256: e32b416a12645a19a8d284132a9c5289b621edf708cd1850a0e3b29d486d485f
WTN Commit: 1edd5457286de456533c3c09c9d1c9305c608cc2
WTN Source Epoch: wtn-1edd5457-20260818-v1
```

## Appendix B: Query Execution Log

All queries were executed against the live MatrixLab service. Raw responses are available in the LCM session. Key queries:

1. `software_lookup` ×5: QuSpin, FiPy, BoltzTraP2, MDAnalysis, pymatgen
2. `software_context` ×5: all resolved WTN nodes
3. `discover` ×1: "thermoelectric transport Boltzmann transport properties Seebeck coefficient"
4. `meta` / `snapshot` ×1: connectivity verification

No `inspect_workflow` calls were needed — the `software_context` response provided sufficient workflow summaries and relation evidence.
