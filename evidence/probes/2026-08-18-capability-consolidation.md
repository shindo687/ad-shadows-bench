# Capability consolidation inventory and target design

Status: `complete`

Date: 2026-08-18

Authority: MatrixHarness `fb2ae942648a6d8b196c1f005088c8b20ec76eb1`, FOR_CODEX C-2

Scope: static bench-side inventory and target design only; no code migration, timing, scoring, custody inspection, or verified-result write.

## Method and boundaries

- Read the repository `AGENTS.md`, accepted AD-BENCH charter, and accepted extraction protocol before inventorying code.
- Evidence claims below are bound to the current checkout and cite code lines or machine-authoritative manifest lines. Names alone are not treated as proof of behavior.
- The inspection excludes MatrixHarness analysis lanes, gold/custody/hidden/red-team material, AD reference repositories, oracle code, scoring adapters/configuration, and `results/verified/`.
- Only this evidence file is modified. Static checks and a restricted diff check will be recorded after the inventory and design are complete.

## Inventory denominator

- **19 Protocol classes**: two pilot Protocols in `adapters/interface.py` and 17 Protocols in 12 topic modules `adapters/capabilities_*.py`. The defining-class enumeration is mechanical (`class *Capability(Protocol)`), not inferred from filenames.
- **19 concrete candidate adapter classes** in 14 topic implementation files. `adapters/candidates/` has 18 Python files total: the 14 implementation files plus three shared loaders/bases and the PMG compatibility registration aggregator.
- **18 unique problem IDs** in `benchmark/problems.json`. The apparent 19-to-18 difference is intentional: `blt2.dos_histogram_wrt_sample_weights` is a directly callable subprotocol of ADBC-BLT2-05, not a nineteenth problem (`adapters/capabilities_blt2_heat_capacity.py:33-48`; caller `tools/check_adbc_blt2_04_05.py:58-60,112-150`).
- **14 full runner scripts** (`tools/run_adbc_{blt2,fipy,mda,pmg,quspin}_*.py`) cover the original 14 problems. Two static/mechanical check tools cover the four later problems: `tools/check_adbc_fipy_05_10.py` and `tools/check_adbc_blt2_04_05.py`.
- Host denominator by protocol: BLT2 6, FiPy 5, MDAnalysis 2, pymatgen 3, QuSpin 3 = 19. Host denominator by problem: 5 + 5 + 2 + 3 + 3 = 18.

### Registry exposure denominator

- Seven rows are fresh-process static seeds: `band_derivative`, `scalar_coupling_spectrum`, two FiPy face-map protocols, and three BLT2 heat-capacity/histogram protocols (`adapters/registry.py:60-76`). The five late Wave-2A rows have a dedicated lazy-discovery check (`tools/check_frozen4_registry_discovery.py:1-5,20-33`; despite the historical filename, `EXPECTED` contains five routes).
- Twelve rows are installed only when a runner starts: BLT2 transport 2; FiPy original 3; MDA 2; PMG 3; QuSpin control/entropy 2. The public seam is idempotent only for the same factory and rejects replacement (`adapters/registry.py:79-94`). Lookup never falls back (`adapters/registry.py:97-116`).
- No executable data field or attribute named `signature_id` or `protocol_id` exists across `adapters/`, `tools/`, or `src/ad_shadows_bench/`; the terms appear only as prose in some code docstrings. Explicit stored metadata currently lives in the four later specs: BLT2-04/05 and FIPY-05/10 (`docs/problems/adbc-blt2-04.md:8-9`; `docs/problems/adbc-blt2-05.md:8-11`; `docs/problems/adbc-fipy-05.md:8-16`; `docs/problems/adbc-fipy-10.md:8-16`). For the other capabilities, the registry `CAPABILITY` string is a de facto protocol key, not a separately represented `protocol_id`.

## Capability inventory

Notation: where a legacy problem has no stored `signature_id`, the table gives an **inventory shape class** in parentheses. It is descriptive for consolidation only and is not retroactively asserted to be accepted metadata. `protocol` is the exact registry key.

### BoltzTraP2 / BLT2 (6 protocols, 5 problems)

| signature / protocol | definition and candidate driving logic | bench callers and host fixture | current duplication or gap | reusable three-arm driver? |
|---|---|---|---|---|
| (`grad_hessian_vector_to_scalar`, inventory only) / `band_derivative` | `BandDerivativeCapability` fixes scalar energy, `(3,)` gradient and `(3,3)` Hessian (`adapters/interface.py:42-75`). `Blt2AdAdapter` constructs one energy function and `jax.grad`/`jax.hessian` over Cartesian k (`adapters/candidates/blt2_ad.py:70-124`). | ADBC-BLT2-01 gets the adapter, builds `blt2_fixture`, prepares once, and calls energy/gradient/Hessian (`tools/run_adbc_blt2_01.py:163-177`); host A/B/C paths are explicit at `tools/run_adbc_blt2_01.py:174-205`. | Static registry row. A second Hessian route is deliberately outside the Protocol (`adapters/candidates/blt2_ad.py:126-135`), so it must not become a second driver implementation by accident. No stored `signature_id`/`protocol_id`. | **yes, retain**: the existing A/B/C scientific product and setup split are already explicit; only config loading and arm orchestration need extraction, not the math. |
| (`d1_d2_scalar_to_scalar`, inventory only) / `transport_chemical_potential` | `TransportChemicalPotentialCapability` fixes PF(mu), first and second derivatives (`adapters/capabilities_blt2_transport.py:39-99`). The adapter composes candidate Fermi/Onsager entries with bench-side rectangle quadrature and differentiates the assembled PF (`adapters/candidates/blt2_ad_transport.py:94-149,169-188`). | ADBC-BLT2-02 runtime-registers the class (`tools/run_adbc_blt2_02.py:49-66`), builds `p2_config_o`, and prepares from host arrays (`tools/run_adbc_blt2_02.py:242-250`). One Newton loop is shared across derivative routes (`tools/run_adbc_blt2_02.py:188-220`). | Runtime-only row; driver owns registration. The mathematical chain is split between candidate entries and a bench-side quadrature/PF assembly, which the adapter reports rather than hiding (`adapters/candidates/blt2_ad_transport.py:178-187`). No stored signature/protocol fields. | **yes, conditional**: its existing three workloads are reusable (`tools/run_adbc_blt2_02.py:535-547`), but C is a constructed analytic arm, not host-shipped; that role must remain data/config metadata (`tools/run_adbc_blt2_02.py:596-604`). |
| (`jacobian_vector_to_vector` + `grad_hessian_vector_to_scalar`, inventory only) / `scattering_model_fit` | `ScatteringModelFitCapability` returns transport-product Jacobians plus misfit gradient/Hessian (`adapters/capabilities_blt2_transport.py:102-153`). The adapter composes lambda-to-tau, weighted DOS, Fermi/Onsager quadrature, and a bench-owned misfit; it creates Jacobian/grad/Hessian callables (`adapters/candidates/blt2_ad_transport.py:244-301,303-358`). | ADBC-BLT2-03 runtime-registers and prepares the adapter from `blt2_fixture_ext` data (`tools/run_adbc_blt2_03.py:45-60,154-168`), then calls products/Jacobians and misfit gradients (`tools/run_adbc_blt2_03.py:170-223`). | Compound differential structure is hidden under one legacy name; model, quadrature and misfit glue live in the adapter alongside candidate entry calls. No stored signature/protocol fields. | **no three-arm reuse**: the runner has A/B only (`tools/run_adbc_blt2_03.py:415-424`) and explicitly records that the host analytic arm is absent (`tools/run_adbc_blt2_03.py:470-478`). Its two-arm driver mechanics can still use the common interface. |
| `grad_vector_to_scalar` / `blt2.heat_capacity_wrt_density_of_states` | Explicit IDs are frozen in `docs/problems/adbc-blt2-04.md:8-9`. `HeatCapacityDosCapability` fixes `C_v(g)` and full `dC_v/dg` (`adapters/capabilities_blt2_heat_capacity.py:15-30`); the adapter differentiates the candidate `calc_cv` entry (`adapters/candidates/blt2_ad_heat_capacity.py:49-85`). | The static check resolves the protocol, constructs `fixture_04`, and compares the candidate gradient, host sparse probes, and independent weights (`tools/check_adbc_blt2_04_05.py:58-74,88-110`). | Static row is discoverable, but there is no `run_adbc_blt2_04.py`; the current caller is a mechanical check, not a full benchmark driver. | **conditional, not yet**: the A/C algebra exists, but a versioned config and an honest B-arm policy must be wired before calling this a reusable three-arm runner. |
| `jacobian_vector_to_vector` / `blt2.dos_histogram_wrt_sample_weights` | Explicit subprotocol IDs are frozen in `docs/problems/adbc-blt2-05.md:10-11`. `DosHistogramSampleWeightsCapability` fixes DOS and its `(bins,samples)` Jacobian (`adapters/capabilities_blt2_heat_capacity.py:33-48`); its adapter loads only `dos_weights` (`adapters/candidates/blt2_ad_heat_capacity.py:157-193`). | BLT2-05's check resolves this direct route separately, prepares histogram-only state, and compares its Jacobian with the compound route and independent matrix (`tools/check_adbc_blt2_04_05.py:58-60,112-153`). | Intentional overlap with the compound protocol proves the direct map independently. It has no standalone problem/runner and must remain a method-level subprotocol, not inflate the problem denominator. | **no standalone driver**: reuse it as a verification unit inside BLT2-05; do not invent a nineteenth problem or separate three-arm workflow. |
| `grad_vector_to_scalar` (primary) plus the preceding Jacobian subprotocol / `blt2.heat_capacity_wrt_dos_sample_weights` | Explicit compound IDs are frozen in `docs/problems/adbc-blt2-05.md:8-11`. `HeatCapacitySampleWeightsCapability` exposes histogram/Jacobian, heat capacity, composed gradient, and downstream DOS gradient (`adapters/capabilities_blt2_heat_capacity.py:51-78`). The adapter differentiates both the direct histogram and the histogram-to-`calc_cv` composition (`adapters/candidates/blt2_ad_heat_capacity.py:88-154`). | The BLT2-05 check prepares one compound state and validates DOS, both Jacobian routes, host value, and composed gradient (`tools/check_adbc_blt2_04_05.py:123-168`). | The direct histogram map appears in both direct and compound adapters by design; without an interface-level relation this can drift. There is still no full runner. | **conditional, not yet**: the method-level direct/composed verification is reusable, but the arm scheduler and config provenance are absent. |

### FiPy (5 protocols, 5 problems)

| signature / protocol | definition and candidate driving logic | bench callers and host fixture | current duplication or gap | reusable three-arm driver? |
|---|---|---|---|---|
| (`jacobian_vector_to_vector` + `grad_vector_to_scalar`, inventory only) / `block_diffusivity_solve` | `BlockDiffusivitySolveCapability` fixes solution, objective gradient, JVP/VJP and structural cost (`adapters/capabilities_fipy_block_diffusivity.py:37-100`). The adapter expands block parameters inside the candidate solve, takes `jax.grad`, and exposes both modes (`adapters/candidates/fipy_ad_block_diffusivity.py:27-87,122-130`). | ADBC-FIPY-01 runtime-registers, consumes `fx.constants_01`, and evaluates value parity, adjoint identity, null direction and tuned FD (`tools/run_adbc_fipy_01.py:163-212`). | One broad capability combines solution-map differential actions, a scalar objective, and cost metadata. JIT closure is correctly outside the Protocol (`adapters/candidates/fipy_ad_block_diffusivity.py:132-145`). No stored IDs. | **no**: FiPy's shared policy explicitly records only A/B and no host analytic/adjoint arm (`tools/run_adbc_fipy_common.py:148-168`). Preserve two-arm semantics; reuse only preparation, FD and pairing mechanics. |
| (`grad_vector_to_scalar`, inventory only) / `fixed_point_derivative` | `FixedPointDerivativeCapability` fixes solution, weighted gradient and memory counters with iteration count in the signature (`adapters/capabilities_fipy_fixed_point.py:37-67`). The adapter temporarily sets/restores the candidate module's iteration constant, then differentiates one weighted functional (`adapters/candidates/fipy_ad_fixed_point.py:29-89`). | ADBC-FIPY-02 registers, consumes `constants_02`, sweeps K, and records candidate solution/gradient/memory plus a non-arm unrolled control (`tools/run_adbc_fipy_02.py:90-137`); tuned host FD is at `tools/run_adbc_fipy_02.py:161-165`. | Mutable module-global iteration state is adapter-local but concurrency-sensitive (`adapters/candidates/fipy_ad_fixed_point.py:63-74`). Residual and unrolled routes are diagnostics, not Protocol methods (`adapters/candidates/fipy_ad_fixed_point.py:132-164`). | **no**: same explicit FiPy two-arm policy; an unrolled positive control is not arm C. |
| (`grad_vector_to_scalar`, inventory only) / `vertex_shape_sensitivity` | `VertexShapeSensitivityCapability` fixes a scalar outlet-flux objective, all-vertex gradient, and path admissibility (`adapters/capabilities_fipy_vertex_shape.py:37-66`). The adapter composes mesh geometry, solve and flux, then differentiates flattened vertices (`adapters/candidates/fipy_ad_vertex_shape.py:15-111`). | ADBC-FIPY-03 registers, consumes `constants_03`, evaluates the gradient and exact translation invariant, then scans admissible host FD paths (`tools/run_adbc_fipy_03.py:88-167`). | The adapter contains a host-chain composition and one justified frozen geometry ratio; its value pre-gate is load-bearing (`adapters/candidates/fipy_ad_vertex_shape.py:15-30`). No stored IDs. | **no**: the actual timed arms are A/B only (`tools/run_adbc_fipy_03.py:229-248`); exact invariants do not create a third derivative implementation. |
| `jacobian_vector_to_vector` + `grad_vector_to_scalar` / `fipy.minmod_face_map_and_flux_objective_wrt_cell_field` | Explicit IDs are in `docs/problems/adbc-fipy-05.md:8-16`. `MinmodFaceMapCapability` fixes map/Jacobian, scalar contraction/gradient, and nonsmooth rejection (`adapters/capabilities_fipy_face_maps.py:17-48`). The adapter creates Jacobian/gradient functions and rejects derivative calls on branch surfaces (`adapters/candidates/fipy_ad_face_maps.py:40-110`). | Static checker resolves the protocol, constructs two branch-interior fixtures plus surface controls, and checks host values, independent branch matrices, candidate Jacobians/gradients and rejection (`tools/check_adbc_fipy_05_10.py:61-152`). | Static row and exact branch machinery exist, but there is no full benchmark runner/config. The Protocol intentionally carries two signatures under one host-specific key. | **no current three-arm driver**: static exact-algebra checks can become C-like verification, but A/B/C orchestration and FD policy are not implemented. |
| `jacobian_vector_to_vector` + `grad_vector_to_scalar` / `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field` | Explicit IDs are in `docs/problems/adbc-fipy-10.md:8-16`. `ArithmeticFaceFluxCapability` fixes two maps, two Jacobians and a scalar composition (`adapters/capabilities_fipy_face_maps.py:51-82`). Its adapter differentiates both direct entries and the composed objective (`adapters/candidates/fipy_ad_face_maps.py:113-183`). | The checker prepares `fixture_10`, builds independent arithmetic/assembly operators, and checks both direct Jacobians and the composed gradient at multiple points (`tools/check_adbc_fipy_05_10.py:154-215`). | Static row exists, but one protocol contains two vector maps and one scalar contraction. There is no full runner/config. | **no current three-arm driver**: reuse exact operator checks as verification units only until arm semantics are explicitly configured. |

### MDAnalysis / MDA (2 protocols, 2 problems)

| signature / protocol | definition and candidate driving logic | bench callers and host fixture | current duplication or gap | reusable three-arm driver? |
|---|---|---|---|---|
| (`grad_vector_to_scalar`, inventory only) / `coordinate_gradient` | `CoordinateGradientCapability` fixes a scalar CV over `(N,3)` Cartesian coordinates and its same-shape gradient (`adapters/capabilities_mda_coordinate_gradient.py:50-69`). The adapter takes `jax.grad` of radius of gyration; moment-of-inertia and JIT paths are descriptive only (`adapters/candidates/mda_ad_coordinate_gradient.py:28-92`). | ADBC-MDA-01 runtime-registers, builds `mf.build_rg`, prepares masses once, and evaluates candidate, host FD and closed form (`tools/run_adbc_mda_01.py:174-196`). | Runtime-only row; the second in-package formula is correctly non-Protocol. No stored IDs. | **yes, retain**: A/B/C are explicit and paired on the same product (`tools/run_adbc_mda_01.py:276-284`). |
| (`grad_vector_to_scalar` + rotation-manifold Jacobian, inventory only) / `superposition_gradient` | `SuperpositionGradientCapability` fixes RMSD/rotation and derivatives w.r.t. `ref` (`adapters/capabilities_mda_superposition.py:42-72`). The adapter uses `jax.grad` for RMSD and `jax.jacrev` for the 3x3 rotation (`adapters/candidates/mda_ad_superposition.py:28-97`). | ADBC-MDA-02 registers, builds `mf.build_superposition`, prepares fixed conf/weights and separately calls both products (`tools/run_adbc_mda_02.py:187-208`). | One protocol combines a Euclidean scalar gradient and an SO(3)-constrained rotation Jacobian; they must not be merged solely because both take coordinate arrays. Descriptive determinant/alternate-convention routes remain outside the Protocol (`adapters/candidates/mda_ad_superposition.py:99-139`). | **conditional by method**: RMSD already has A/B/C, while rotation has A/B only and says so (`tools/run_adbc_mda_02.py:242-264,280-297`). A consolidated driver must allow method-level arm availability. |

### pymatgen / PMG (3 protocols, 3 problems)

| signature / protocol | definition and candidate driving logic | bench callers and host fixture | current duplication or gap | reusable three-arm driver? |
|---|---|---|---|---|
| (`grad_vector_to_scalar`, inventory only) / `periodic_electrostatic_force` | `PeriodicElectrostaticForceCapability` fixes Ewald energy and `-dE/dCartesian`, with raw gradient and prepared truncation parameters (`adapters/capabilities_pmg_electrostatics.py:47-88`). The adapter differentiates one `ewald_total_energy` entry (`adapters/candidates/pmg_ad_electrostatics.py:28-82`). | ADBC-PMG-01 registers via the PMG aggregator, builds `pf.ewald_build`, prepares one state, and evaluates candidate, host FD and host analytic force (`tools/run_adbc_pmg_01.py:166-210`). | No stored IDs. The package has two byte-identical entry routes but the adapter intentionally chooses one (`adapters/candidates/pmg_ad_electrostatics.py:9-15`). Every PMG runner registers all three topics through the compatibility aggregator, wider than the caller needs (`adapters/candidates/pmg_ad.py:45-73`). | **yes, retain**: identical full force products are paired as A/B/C (`tools/run_adbc_pmg_01.py:332-341`). |
| (`grad_vector_to_scalar`, repeated named outputs; inventory only) / `elastic_moduli_jacobian` | `ElasticModuliJacobianCapability` fixes one named scalar modulus and its 6x6 derivative, plus value-only compliance/API surface (`adapters/capabilities_pmg_elasticity.py:49-89`). The adapter builds one Jacobian per registered/helper quantity and labels which are real entries (`adapters/candidates/pmg_ad_elasticity.py:24-102`). | ADBC-PMG-02 registers all PMG topics, builds `pf.elastic_build`, then evaluates all scalar values/Jacobians and a verified theory arm (`tools/run_adbc_pmg_02.py:146-223`). | Name-dispatched repetition avoids eight classes, but six registered entries and two helpers share one protocol; result claims must keep the API-surface distinction. Runtime aggregator exposure is broader than necessary. | **yes, retain**: A/B/C produce the same dictionary of Jacobians (`tools/run_adbc_pmg_02.py:387-402`); C is bench theory, not a host derivative. |
| (`jacobian_vector_to_vector`, inventory only) / `interplanar_spacing_jacobian` | `InterplanarSpacingJacobianCapability` fixes reflection-order outputs and free-cell-entry columns (`adapters/capabilities_pmg_diffraction.py:52-83`). The adapter vmaps the candidate scalar entry and uses `jax.jacfwd` with free-entry scatter inside the differentiated function (`adapters/candidates/pmg_ad_diffraction.py:31-92`). | ADBC-PMG-03 registers, builds `pf.dhkl_build`, prepares reflection/free-entry state, and evaluates candidate, FD and closed-form Jacobians (`tools/run_adbc_pmg_03.py:167-241`). | Runtime aggregator exposure is broader than needed. The nine-entry gauge Jacobian is diagnostic, not the graded protocol product. No stored IDs. | **yes, retain**: both Jacobian and whole-refinement A/B/C schedules already exist (`tools/run_adbc_pmg_03.py:292-308,376-395`). |

### QuSpin (3 protocols, 3 problems)

| signature / protocol | definition and candidate driving logic | bench callers and host fixture | current duplication or gap | reusable three-arm driver? |
|---|---|---|---|---|
| (`d1_scalar_to_scalar`, inventory only) / `scalar_coupling_spectrum` | `ScalarCouplingSpectrumCapability` fixes ground energy, `dE0/dh`, and derivative of spectrum sum (`adapters/interface.py:78-118`). The adapter keeps affine `h -> theta` inside the differentiated eigenspectrum (`adapters/candidates/quspin_ad.py:63-115`). | ADBC-QUSPIN-01 resolves the static row, builds `qf.build`, and evaluates candidate, tuned scalar FD and Hellmann-Feynman (`tools/run_adbc_quspin_01.py:155-189`). | Static row. Full spectrum is descriptive outside the Protocol. No stored IDs. | **yes, retain**: explicit A/B/C paired workloads exist (`tools/run_adbc_quspin_01.py:209-223`). |
| (`grad_vector_to_scalar`, inventory only) / `pulse_control_gradient` | `PulseControlGradientCapability` fixes infidelity and gradient w.r.t. a runtime-length control vector (`adapters/capabilities_quspin_control_entropy.py:47-88`). The adapter composes P candidate evolution calls and differentiates the entire chain (`adapters/candidates/quspin_ad_control_entropy.py:94-161`). | ADBC-QUSPIN-02 runtime-registers its class (`tools/run_adbc_quspin_02.py:65-88`), builds `qx.q2_build`, prepares fixed operators/states, and compares candidate, host FD and exact GRAPE (`tools/run_adbc_quspin_02.py:283-320`). | Runtime-only row. Composition across P calls is bench adapter logic, not a package-shipped assembled control driver. | **yes, retain**: A/B/C paired workloads already exist (`tools/run_adbc_quspin_02.py:379-390`). |
| (`d1_scalar_to_scalar`, inventory only) / `ground_state_entanglement` | `GroundStateEntanglementCapability` fixes entropy, `dS/dh`, and trace-normalisation derivative with truncation in prepared state (`adapters/capabilities_quspin_control_entropy.py:91-139`). The adapter composes candidate projector with adapter-side partial trace/Shannon glue and differentiates it (`adapters/candidates/quspin_ad_control_entropy.py:187-208,235-292`). | ADBC-QUSPIN-03 runtime-registers, builds `qx.q3_build`, and compares candidate against tuned FD plus a Richardson reference (`tools/run_adbc_quspin_03.py:218-264`). | The candidate module header still describes itself as staged/outside-repo with missing registry rows, which is stale relative to the current file and runtime registration (`adapters/candidates/quspin_ad_control_entropy.py:3-15`; `tools/run_adbc_quspin_03.py:53-68`). Adapter-side scientific glue is substantial and must stay explicitly attributed. | **no true three-arm reuse**: timed workloads are A/B only; the constructed reference is recorded separately, and the arm policy says no analytic arm (`tools/run_adbc_quspin_03.py:380-409`). |

## Consolidation findings

1. **The Protocol/candidate split is already the right seam.** Inputs and outputs are host-owned NumPy/Python values (`adapters/interface.py:9-23`), `prepare` is outside arm calls (`adapters/interface.py:25-32`), and candidate construction is lazy (`adapters/registry.py:1-13`). Consolidation should preserve these contracts, not replace them with a new abstraction language.
2. **Registry exposure is inconsistent, not absent.** Seven protocols are fresh-process discoverable while twelve appear only after one of four different startup patterns: direct `registry.register`, FiPy's wrapper, MDA per-topic `register`, or PMG's all-topics aggregator. The public non-clobbering registry is sound; the duplication is in wiring ownership.
3. **Runner orchestration is the principal duplicate.** `_resolve_candidate`, window helpers, spec identity, arm dictionaries and output assembly recur across host runners (for example `tools/run_adbc_blt2_01.py:99-163`, `tools/run_adbc_quspin_01.py:91-155`, `tools/run_adbc_pmg_01.py:111-166`). FiPy alone centralises part of this in `run_adbc_fipy_common.py`. Low-level FD and paired measurement are already single-source in `src/ad_shadows_bench/fd.py:44-117` and `src/ad_shadows_bench/pairing.py:52-108`; those utilities should be called by a capability driver, not copied.
4. **Arm cardinality is method-level data.** Complete A/B/C exists for BLT2-01/02, MDA-01, all PMG problems, QuSpin-01/02. FiPy-01/02/03 and BLT2-03 are explicitly two-arm. MDA-02 has three arms for RMSD but two for rotation. QuSpin-03 is two-arm plus a constructed reference. A universal `three_arms=True` field would therefore encode falsehood.
5. **Compound protocols need method descriptors, not forced splitting.** `scattering_model_fit`, `block_diffusivity_solve`, `superposition_gradient`, both FiPy face protocols, and BLT2-05 expose more than one differential shape. The later specs already show the minimal solution: one exact host `protocol_id`, additive method-level `signature_id` metadata, and registry lookup by protocol—not by signature (`docs/problems/adbc-fipy-05.md:58-77`; `docs/problems/adbc-blt2-05.md:67-86`).
6. **Candidate-side composition must remain attributed.** BLT2 transport assembles quadrature/model/misfit around candidate entries; FiPy vertex chains several entries; QuSpin control repeats an entry; QuSpin entropy adds partial trace and Shannon glue. These are valid candidate implementations of a host protocol, but consolidation must not relabel them as package-shipped end-to-end features.
7. **The four later problems are mechanically reachable but not runner-complete.** Their manifest `runner` is null (`benchmark/problems.json:789-920`) even though static adapters/checks exist. A target design must support threshold-free checks before it assumes paired measurement.
8. **One stale source claim is already visible.** `quspin_ad_control_entropy.py` says it is staged outside the repository and awaits integration (`adapters/candidates/quspin_ad_control_entropy.py:3-15`), while the current runners import and runtime-register it in place (`tools/run_adbc_quspin_02.py:52-88`; `tools/run_adbc_quspin_03.py:40-68`). Migration should update such comments only in the code-change lane; this inventory does not edit them.

## Minimal target structure and interface

### Minimal structure

Keep all current directories and Protocols. Add only the following bench-owned seam when implementation is authorised:

```text
adapters/
  driver_interface.py          # DriverPlanV1 / DriverResultV1 / threshold-free check records
  drivers/
    <host_topic>.py            # one algorithm owner per migrated protocol or tight method bundle
  capabilities_*.py            # unchanged role: host-facing Protocols + method metadata
  candidates/*.py              # unchanged role: candidate-specific invocation/entry composition
  registry.py                  # candidate lookup; protocol key remains authoritative
src/ad_shadows_bench/*.py       # host fixtures, host value functions, independent theory/invariants
tools/run_adbc_*.py             # compatibility CLI wrappers only after their unit migrates
benchmark/*.json                # problem authority + pointer only to frozen DriverPlanV1 descriptor
```

`adapters/drivers/` owns capability-driving algorithms exactly once: candidate resolution, arm preparation, the scientific definition of each A/B/C product, optional C/reference handling, threshold-free invariant/check computation, and normalised raw-product assembly. Generic numerical primitives remain in `src/ad_shadows_bench/fd.py` and `pairing.py`; moving those files is unnecessary churn. The existing bench CLI/measurement orchestration layer owns repetition, warm-up, pairing, and iteration over requested FD candidates; it invokes the driver for one declared arm evaluation at a time. Host fixtures and problem-specific scientific callbacks stay under `src/ad_shadows_bench/`. Candidate adapters receive neither measurement policy nor score windows.

This is not a plugin framework: drivers are ordinary imported Python modules registered by explicit protocol key; there is no dynamic module path, DSL, database, code generation, or callback supplied by configuration.

### Dependency direction

```text
benchmark authority
    -> bench-frozen DriverPlanV1 descriptor
       -> adapters driver selected by exact protocol_id + driver_version
          -> host problem module selected by frozen fixture identity
          -> adapters.registry.get(protocol_id, candidate)
             -> candidate adapter -> candidate package entries
          -> shared bench numerical primitives

custody-owned transient MeasurementRequestV1
    -> bench CLI / measurement orchestrator only
       -> validates the frozen plan identity
       -> schedules requested FD candidates, repetitions, warm-ups and pairing
       -> invokes the selected driver without score windows
       -> DriverResultV1 (raw arm products, raw check metrics, raw samples)

custody-owned score windows -> custody scorer <- DriverResultV1
```

The final scorer branch is outside the bench driver boundary. Score windows are never fields of `DriverPlanV1` or `MeasurementRequestV1`, are never passed to `CapabilityDriverV1`, and are not used to construct `DriverResultV1`. Custody applies them afterwards to named raw products/check metrics.

Forbidden reverse dependencies:

- no custody import or callable in `adapters/`, `src/`, or candidate adapters;
- no candidate-package import/name in a host problem module;
- no host fixture, gate window, repetition count, or scoring decision in a candidate adapter;
- no threshold/window, repetition, warm-up, pairing, or verdict field in `DriverPlanV1`;
- no score window, threshold, expected verdict, fixture override, or callable in `MeasurementRequestV1`;
- no signature-only registry lookup;
- no config field that names a Python module, filesystem path, lambda, expression, or arbitrary command.

Custody may send only a validated transient measurement request: the exact frozen plan identity/digest, declared method IDs, FD candidate values plus a closed selection request, repetition/warm-up counts, and pairing policy ID. It does not override the plan's fixture or arm semantics and does not provide the differentiation algorithm, solver loop, objective assembly, invariant code, candidate invocation, or any score window. Both descriptor and request are closed data: unknown and code-bearing fields fail validation.

### Versioned descriptor: bench-frozen `DriverPlanV1`

The benchmark authority may embed or point to this descriptor. It is reviewed/frozen with the problem and contains semantic identities only—no FD values, repetition/warm-up counts, pairing policy, thresholds, or score windows. The skeleton is field-level only; placeholders are types/identities, not problem-specific values.

```json
{
  "schema": "ad-shadows-bench/driver-plan/v1",
  "problem": {
    "problem_id": "<frozen problem id>",
    "spec_revision": "<immutable spec identity>",
    "spec_frozen_body_sha256": "<digest>"
  },
  "driver": {
    "protocol_id": "<exact registry protocol key>",
    "driver_version": "v1",
    "method_ids": ["<protocol-local method id>"]
  },
  "fixture": {
    "fixture_id": "<bench fixture identity>",
    "fixture_revision": "<immutable revision>",
    "fixture_digest": "<digest>"
  },
  "arm_semantics": {
    "<method id>": {
      "A": {"available": "<bool>", "role": "shadow_ad"},
      "B": {"available": "<bool>", "role": "host_fd"},
      "C": {
        "available": "<bool>",
        "role": "<host_analytic|bench_closed_form|constructed_reference|absent>"
      }
    }
  }
}
```

Plan validation rules: exact protocol exists; every `method_id` is declared by that protocol driver; method-level signatures are metadata only; arm C may be absent; `fixture_id` resolves through a closed bench-side map and its revision/digest match; arm roles come from a closed enum; unknown fields fail closed; no descriptor value is executed. Validation explicitly rejects measurement and scoring fields.

### Transient request: custody-owned `MeasurementRequestV1`

This record is supplied to a bench CLI/measurement orchestrator for a run and may be echoed by digest in a raw receipt. It is not embedded in, copied into, or pointed to by `benchmark/*.json`; therefore it does not become benchmark authority.

```json
{
  "schema": "ad-shadows-bench/measurement-request/v1",
  "request_id": "<opaque identity>",
  "driver_plan": {
    "problem_id": "<frozen problem id>",
    "driver_plan_digest": "<digest>"
  },
  "method_ids": ["<declared method id>"],
  "fd": {
    "candidate_steps": "<ordered numeric array>",
    "selection_request": {
      "policy_id": "<closed bench-defined policy id>",
      "return_all_candidates": "<bool>"
    }
  },
  "measurement": {
    "repetitions": "<integer>",
    "warmups": "<integer>",
    "pairing_policy_id": "<closed bench-defined policy id>"
  }
}
```

Request validation rules: the referenced plan digest resolves exactly; requested methods and FD-capable B arms exist in that plan; counts and candidate arrays satisfy generic resource/shape constraints; policy IDs resolve through closed bench-side maps; unknown fields fail closed. There is no fixture override, score-window/threshold field, expected result, gate ID, verdict, module path, expression, callback, or command. The orchestrator consumes this record, schedules calls, and records raw samples/FD-candidate outputs; it does not score them.

### Driver interface proposal: `CapabilityDriverV1`

```python
class CapabilityDriverV1(Protocol):
    protocol_id: str
    driver_version: Literal["v1"]
    method_signatures: Mapping[str, tuple[str, ...]]

    def validate_plan(self, plan: DriverPlanV1, host: HostProblemV1) -> None: ...
    def prepare(self, plan: DriverPlanV1, host: HostProblemV1,
                candidate: object) -> PreparedDriverV1: ...
    def evaluate(self, prepared: PreparedDriverV1, method_id: str,
                 arm: Literal["A", "B", "C"], *,
                 fd_step: float | None = None) -> ArmProductsV1: ...
    def checks(self, products: ArmProductsV1) -> CheckMetricsV1: ...
```

`HostProblemV1` is a small typed record of already-imported bench functions and fixture metadata, not a callback registry: fixture builder, host value/FD estimator, optional host analytic or bench closed form, optional invariants, and optional shared solver loop. `candidate` is the object returned by existing `registry.get`; its required methods remain the existing capability Protocol. The measurement orchestrator may pass one scalar `fd_step` from its validated request when invoking a B arm; the driver never receives the request object, repetitions, pairing policy, or score windows. `checks` computes threshold-free residuals, identities, finite-state observations, shapes and other invariant metrics only. It returns no pass/fail, gate, acceptance, or score verdict.

`DriverResultV1` records plan/request digests, protocol/method/signature metadata, exact fixture identity, candidate selection provenance, arm availability, raw arm products, raw threshold-free check metrics, optional raw FD-candidate traces, optional raw paired samples, exceptions/non-finite observations, and nonclaims. It has no score-window input and no gate verdict. A custody scorer separately maps its named raw fields to custody-owned windows.

### Compatibility bridge

1. Keep every existing `tools/run_adbc_*.py` command and argument shape.
2. During one migration unit, make only that wrapper resolve/validate its bench-frozen `DriverPlanV1`, resolve its existing candidate key, and call the new driver. Existing CLI step/repetition/warm-up/pairing arguments are translated at the CLI boundary into an in-memory `MeasurementRequestV1`; they are never written to the problem manifest or plan.
3. Keep existing registry keys as `protocol_id`; add metadata alongside them, not aliases or signature-key lookups.
4. PMG's `pmg_ad.register` remains as a compatibility forwarder while each wrapper moves to per-topic registration. Remove it only after all three PMG wrappers and historical provenance references still resolve.
5. Preserve existing non-scoring raw output fields until normalised equivalence is proven, but do not reproduce legacy gate verdicts in the bench bridge. Any window application belongs to the external custody scorer.
6. The four late check tools first become checks-only wrappers that emit raw invariant metrics. They gain paired measurement only in a separately reviewed unit accepting a transient request; no score window enters that unit.
7. Do not delete legacy algorithm code in the same change that switches a wrapper. Switch first, verify raw equivalence, then delete the now-unreachable duplicate in a separate reversible change.

## Phased migration, validation, and rollback

### Atomic migration unit

The rollback boundary is one exact `protocol_id`, except when methods share one fixture/state and must remain atomic (MDA superposition; FiPy face-map pairs; BLT2-05 direct+compound). For each unit, use this order:

1. **Characterise**: freeze a non-result structural receipt—registry exposure, selected candidate, fixture identity, method list, arm roles, value/derivative shapes, declared exceptions, raw invariant/check field names, and normalised raw-product names—from the current wrapper/check.
2. **Add dark path**: implement `DriverPlanV1` + driver while the legacy path remains authoritative; add transient request parsing only if the unit already supports measurement. No runner switch and no legacy deletion.
3. **Verify dark equivalence**: same fixture object and candidate adapter; compare candidate selection, prepared-state boundary, arm products, shapes/dtypes, raw invariant/check metrics, per-candidate FD outputs and selection record, exception/non-finite propagation, and normalised raw output keys. Do not compare elapsed seconds as a correctness oracle and do not apply score windows.
4. **Switch wrapper**: replace only the wrapper's orchestration call. Keep CLI and output compatibility formatting.
5. **Run scoped checks**: registry lazy-discovery, plan/request schema validation, import-firewall AST checks, host/candidate value parity, problem-specific threshold-free checks, and—only in an authorised measurement lane—the existing measure-only/paired mechanics. Custody scoring is a separate validation after receipt hand-off.
6. **Rollback if any mismatch**: revert the wrapper switch first; the unused V1 driver is inert. If plan resolution is wrong, revert the plan pointer second; if transient parsing is wrong, revert only the CLI request bridge. Candidate Protocol/adapter and host fixture are never changed in this step, so they do not need rollback.
7. **Deduplicate later**: after the switched wrapper is accepted, remove the unreachable legacy orchestration in a separate change. Roll back that deletion independently if downstream consumers still depend on it.

### Unit order

1. **Scaffold only**: `driver_interface.py`, separate closed plan/request validators, static driver lookup, raw-result normaliser, and import-firewall checks. No protocol migration.
2. **Simple complete-three-arm pilots**: `band_derivative`, then `scalar_coupling_spectrum`. They are static registry rows with one prepared state and no runtime registration bridge.
3. **Simple complete-three-arm runtime rows**: `coordinate_gradient`, then `periodic_electrostatic_force`. This validates per-topic runtime registration without compound methods.
4. **Constructed/theory C arms**: `elastic_moduli_jacobian`, then `interplanar_spacing_jacobian`, then `transport_chemical_potential`. This proves `role=bench_closed_form|constructed_reference` without pretending it is host-shipped.
5. **Vector-control full three-arm**: `pulse_control_gradient`, including its P-dependent method inputs but not moving scaling constants into the candidate adapter.
6. **Method-level mixed arm cardinality**: migrate `superposition_gradient` atomically, with RMSD A/B/C and rotation A/B in one result.
7. **Explicit two-arm legacy units**: `block_diffusivity_solve`, `fixed_point_derivative`, `vertex_shape_sensitivity`, then `scattering_model_fit`. Preserve FiPy's two-arm policy and BLT2-03's raw exact-identity metrics.
8. **Two-arm plus constructed reference**: `ground_state_entanglement`, retaining the distinction between timed B and Richardson reference and preserving non-finite values/exceptions.
9. **Checks-only FiPy bundle**: migrate the two FiPy face protocols together because they share one fixture/operator module and checker; emit raw invariant metrics and do not turn them into measurement problems in this unit.
10. **Checks-only BLT2 heat bundle**: migrate `heat_capacity_wrt_density_of_states` and the BLT2-05 direct+compound protocols. Treat BLT2-05's direct histogram and composed gradient as one atomic problem migration.
11. **Registry convergence**: after all wrappers use protocol-owned drivers, make static discovery policy uniform and reduce compatibility aggregators. This is last because changing discovery before callers migrate broadens the blast radius.

### Validation matrix

- **All units**: plan and transient request reject code-bearing fields; protocol/method exists; signature metadata never selects a candidate; registry factory remains lazy and non-clobbering; host modules contain no candidate import/name; candidate adapters contain no windows/repetitions/custody import; exact shapes/dtypes and declared exceptions match.
- **Boundary**: benchmark authority resolves only a frozen `DriverPlanV1`; that plan contains no FD candidates, repetitions, warm-ups, pairing or scoring fields; the transient request contains no fixture override or scoring fields; the driver receives no request/window; `DriverResultV1` contains raw products/check metrics and no verdict; custody scoring runs only after hand-off.
- **Three-arm units**: same scientific product and fixture on A/B/C; C role correctly labelled host/theory/constructed; absence is never filled with B or a candidate-internal route.
- **Two-arm units**: output explicitly says C absent; invariants/references stay raw check records, not promoted arms.
- **Compound units**: every method has its own signature metadata, arm availability and result path while lookup remains one host protocol.
- **Registration**: fresh process `available(protocol)` behaviour is asserted before candidate construction; no JAX/host/candidate eager import.
- **Compatibility**: existing CLI arguments resolve through the transient request bridge; problem manifests resolve only frozen plan descriptors; non-scoring raw fields remain available; PMG historical aggregator path remains importable until its final unit. Gate/verdict compatibility is intentionally custody-side, never bench-generated.

## Open gaps and nonclaims

### Open gaps

- **Static-discovery policy is undecided.** The snapshot has seven static and twelve runtime rows. This inventory recommends converging only after callers migrate; it does not choose whether every row becomes static or whether a versioned driver registry remains runtime-lazy.
- **Legacy signature metadata is unaccepted.** Fourteen of 19 Protocols have no explicit stored `signature_id`; the parenthesised shape classes in this report are inventory aids only. Each legacy protocol needs a separate metadata review before code or manifest fields are added.
- **Four later problems are checks-only.** FIPY-05/10 and BLT2-04/05 have adapters and mechanical checks but no full runners, no paired-measurement bridge, and manifest `runner: null`. Their specs also carry unresolved/measurement-pending fields; static agreement is not benchmark acceptance.
- **Compound-method result schemas are not frozen.** MDA-02, FiPy face maps, BLT2-05, BLT2-03 and FiPy-01 need method-level arm/signature/result paths before a common output schema can be accepted.
- **Candidate composition ownership needs explicit acceptance.** The inventory identifies the current glue, but does not decide whether any specific mathematical assembly should move from `adapters/candidates/` to a protocol driver. The safe rule is semantic: candidate-entry composition needed to implement the Protocol stays candidate-specific; scientific arm definitions and threshold-free checks shared across candidates move to the driver; generic FD-candidate iteration, repetition/warm-up and pairing stay in the bench measurement orchestrator. Scoring stays in custody.
- **QuSpin adapter header is stale.** It should be corrected in a code-authorised migration unit, with no behavioural change.
- **External mechanical checks were not executed.** The two late check tools import `*-ad` candidate implementations. This C-2 lane was forbidden to read/reference those repositories, so only registry and bench-only static checks were run.

### Nonclaims

- No migration code was written and no target interface was accepted; this is a design proposal bound to the inspected checkout.
- No candidate package, reference repository, oracle, custody configuration, MatrixHarness analysis lane, or protected result was inspected.
- No timing, scoring, gate verdict, benchmark run, or write under `results/verified/` was performed.
- No real window, FD step array, fixture value, or problem-specific numeric configuration is proposed here.
- Static syntax/import/registry checks do not establish scientific correctness, benchmark acceptance, reproducibility, performance, or release readiness.
- The 19/19 Protocol inventory is complete for the allowed bench-side code surface; it is not a claim that these protocols cover all scientific capabilities of the five hosts or candidate packages.

## Check receipts

- **PASS — fresh-process lazy registry check (rerun after boundary revision):** `tools/check_frozen4_registry_discovery.py` returned `fresh_process_public_registry_discovery_pass` for the five late protocols, with zero eager candidate/host imports, no timing, and no snapshot write.
- **PASS — static registry denominator (rerun):** fresh import exposed exactly seven rows (the two pilots plus the five late protocols) and imported neither candidate modules nor JAX.
- **PASS — bench-only AST/manifest check (rerun):** 62 allowed Python files parsed; 19 `*Capability` classes; 19 concrete `*Adapter` classes; 18 manifest rows and 18 unique problem IDs; zero host-module imports from `adapters.candidates`; zero candidate-adapter imports from `tools` or `results`.
- **PASS — plan/request/scorer boundary audit:** the two JSON skeletons parse; `DriverPlanV1` has none of FD candidates/repetitions/warm-ups/pairing/windows/thresholds/verdicts; `MeasurementRequestV1` has the requested FD/selection/repetition/warm-up/pairing fields but no fixture override or scoring fields; the proposed interface contains no superseded combined-config or threshold-bearing driver method/type.
- **SKIPPED by firewall — late external mechanical checks:** `tools/check_adbc_fipy_05_10.py` and `tools/check_adbc_blt2_04_05.py` would load candidate reference packages, so they were not run in this line.
- **PASS — restricted diff/write-set check:** no whitespace errors under a no-index `git diff --check`; worktree status contains exactly the untracked delivery `evidence/probes/2026-08-18-capability-consolidation.md` and no other modified/untracked path.
