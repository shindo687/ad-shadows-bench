# C-2 capability consolidation independent design review

Review role: C-2 independent reviewer; not an author of the inventory or design.

Review date: 2026-08-18

Exact author commit reviewed: `04078317d77e636cabd3482059ce2f870f5a48b3`

Author parent: `e14e3409845756a01d2f745e3065124095761924`

Author tree: `138dc146b854bbbf9b6d94870171134932b0c44c`

Authority read: repository `AGENTS.md`; accepted MatrixLab
`docs/contracts/AD_BENCH_CHARTER_V0.md`; accepted MatrixLab
`docs/guides/EXTRACTION_PROTOCOL_V0.md`; MatrixHarness
`fb2ae942648a6d8b196c1f005088c8b20ec76eb1`, FOR_CODEX C-2 section.

## Verdict

`independent_design_acceptance/pass`

The exact commit satisfies the C-2 design deliverable. Independent AST,
manifest, registry, caller, and arm reconstruction confirms the central
`19 Protocol / 19 concrete adapter / 18 problem` denominator and the
`7 static + 12 runtime` registration split. The proposed design retains the
existing host-facing Protocol and candidate-adapter seam, adds an ordinary
explicit driver layer rather than a plugin/DSL/code-generation system, keeps
the bench-frozen plan separate from the transient measurement request, and
keeps scoring windows and verdicts out of both driver inputs and checks. The
migration order covers all 19 protocols exactly once and supplies a reversible
switch-first/delete-later rollback sequence.

There are no must-fix findings. Three implementation-facing clarifications are
listed as should-fix; none overturns the design boundary already stated in the
author file.

## Review firewall and method

- The author diff is exactly one added file,
  `evidence/probes/2026-08-18-capability-consolidation.md`; no author code,
  manifest, configuration, or result file changed.
- I did not inspect or execute any reference-package repository, oracle,
  protected MatrixHarness lane, scorer, scoring configuration, or protected
  result. I did not run the two late mechanical checks because their execution
  loads external candidate implementations.
- No timing, scoring, grading, threshold evaluation, benchmark execution, or
  write under `results/verified/` was performed.
- The denominator was rebuilt from Python ASTs, the public registry source,
  the problem manifest's identities/runners, and actual bench callers. Author
  totals were treated as hypotheses, not inputs.
- Source review covered all 19 Protocol definitions, all 19 concrete adapter
  definitions, all 14 full runners, and both late checks. Executable firewall
  validation used the 62-file bench-only boundary; the external-loading late
  checks and the unrelated ADCT result-schema tool were not executed.

## Denominator and registration findings

### 1. Protocol, adapter, and problem denominator — confirmed

- **Confirmed: 19 Protocol classes.** Mechanical `Protocol`-base enumeration
  finds two pilot classes in `adapters/interface.py:42-118` and 17 classes in
  the 12 `adapters/capabilities_*.py` modules. Host totals are BLT2 6, FiPy 5,
  MDAnalysis 2, pymatgen 3, and QuSpin 3.
- **Confirmed: 19 concrete adapters.** Public-method-set comparison finds a
  concrete implementation for every Protocol. The implementations occupy 14
  topic files; shared bases/loaders and the PMG compatibility aggregator are
  not inflated into adapter classes.
- **Confirmed: 18 unique manifest problem IDs.** The 18 identities start at
  `benchmark/problems.json:23,67,136,195,247,293,339,390,442,492,545,601,650,719,789,823,863,896`.
  BLT2-05 explicitly carries both its primary protocol and the direct
  histogram method protocol (`benchmark/problems.json:896-904`), so 19
  protocols do not imply a nineteenth problem.
- **Confirmed: 14 full runners and four checks-only problems.** The late FiPy
  and BLT2 manifest rows have `runner: null`
  (`benchmark/problems.json:789-920`) and name mechanical checks instead. The
  author correctly does not turn static algebra checks into measured benchmark
  acceptance.

### 2. Static and runtime registration — confirmed

- **Confirmed: seven fresh-process static rows.** The two pilots and five late
  routes are the only source-populated registry entries
  (`adapters/registry.py:60-76`). Fresh import exposed seven rows and no JAX,
  host, or candidate implementation module. The dedicated five-route check
  also passed without eager imports (`tools/check_frozen4_registry_discovery.py:20-63`).
- **Confirmed: twelve runtime rows.** BLT2 contributes two direct startup
  registrations (`tools/run_adbc_blt2_02.py:49-66`;
  `tools/run_adbc_blt2_03.py:45-60`); FiPy contributes three through the common
  public wrapper (`tools/run_adbc_fipy_common.py:94-103`, with callers at
  `tools/run_adbc_fipy_01.py:163-175`,
  `tools/run_adbc_fipy_02.py:86-98`, and
  `tools/run_adbc_fipy_03.py:81-93`); MDAnalysis contributes two via per-topic
  registration before lookup (`tools/run_adbc_mda_01.py:174-177`;
  `tools/run_adbc_mda_02.py:187-190`); PMG's compatibility forwarder installs
  three topic rows (`adapters/candidates/pmg_ad.py:48-63`); QuSpin contributes
  two startup rows (`tools/run_adbc_quspin_02.py:65-88`;
  `tools/run_adbc_quspin_03.py:53-68`).
- **Confirmed: registry semantics are lazy and non-clobbering.** Equal-factory
  registration is idempotent, replacement is rejected, and lookup has no
  fallback (`adapters/registry.py:79-116`). The inconsistency is row ownership,
  not absence of a public candidate seam.

### 3. Legacy signature/protocol gap — confirmed and honestly bounded

- Only five of the 19 protocols have explicit stored signature metadata: the
  two FiPy face protocols and the three BLT2 heat/histogram protocols. The four
  specs identify them at `docs/problems/adbc-fipy-05.md:8-16`,
  `docs/problems/adbc-fipy-10.md:8-15`,
  `docs/problems/adbc-blt2-04.md:8-9`, and
  `docs/problems/adbc-blt2-05.md:8-11`.
- The remaining 14 protocols have no executable `signature_id`; the current
  registry capability string is the operational protocol key. The author
  labels its parenthesised legacy shapes as inventory-only and explicitly
  leaves metadata acceptance open
  (`evidence/probes/2026-08-18-capability-consolidation.md:30-34,289-290`).
  This is a gap statement, not a retroactive schema claim.

## Per-protocol reconstruction

Every row below was checked against the definition symbol, concrete adapter
logic, actual caller/registration path, and current arm or checks-only shape.

| Host / exact protocol | Independent finding | Current reuse classification |
|---|---|---|
| BLT2 / `band_derivative` | **Confirmed.** `BandDerivativeCapability` fixes energy/gradient/Hessian (`adapters/interface.py:42-75`); `Blt2AdAdapter` builds one scalar and its `grad`/`hessian` (`adapters/candidates/blt2_ad.py:70-124`); the runner calls the three products (`tools/run_adbc_blt2_01.py:163-205`). | **Full A/B/C reusable.** The paired mapping is explicit at `tools/run_adbc_blt2_01.py:311-322`; the alternate Hessian is descriptive, not a second capability (`adapters/candidates/blt2_ad.py:126-135`). |
| BLT2 / `transport_chemical_potential` | **Confirmed.** The Protocol declares PF and its first/second derivatives (`adapters/capabilities_blt2_transport.py:39-99`); the adapter composes the two candidate entries with declared bench quadrature and differentiates PF (`adapters/candidates/blt2_ad_transport.py:94-188`); the runner registers, prepares, and calls it (`tools/run_adbc_blt2_02.py:49-66,242-265`). | **Three products, role-sensitive.** A/B plus a constructed analytic C are paired (`tools/run_adbc_blt2_02.py:533-547`), and the runner explicitly says C is constructed rather than host-shipped (`tools/run_adbc_blt2_02.py:596-604`). |
| BLT2 / `scattering_model_fit` | **Confirmed.** The compound Protocol declares product Jacobians and misfit derivatives (`adapters/capabilities_blt2_transport.py:102-153`); the adapter owns the candidate-specific transport composition (`adapters/candidates/blt2_ad_transport.py:197-358`); the runner is the caller (`tools/run_adbc_blt2_03.py:154-223`). | **Two-arm reuse only.** Paired timing contains A/B and records host analytic absence (`tools/run_adbc_blt2_03.py:411-478`). |
| BLT2 / `blt2.heat_capacity_wrt_density_of_states` | **Confirmed.** Definition at `adapters/capabilities_blt2_heat_capacity.py:15-30`; concrete `calc_cv` gradient logic at `adapters/candidates/blt2_ad_heat_capacity.py:49-85`; static lookup and caller at `tools/check_adbc_blt2_04_05.py:58-74`. | **Checks-only / conditional.** There is no full runner (`benchmark/problems.json:863-880`); current A/host/independent algebra does not establish a paired three-arm driver. |
| BLT2 / `blt2.dos_histogram_wrt_sample_weights` | **Confirmed.** Direct map/Jacobian Protocol at `adapters/capabilities_blt2_heat_capacity.py:33-48`; histogram-only adapter at `adapters/candidates/blt2_ad_heat_capacity.py:157-193`; direct lookup and comparison at `tools/check_adbc_blt2_04_05.py:58-60,112-153`. | **Method-level verification only.** It belongs to BLT2-05's method capability list (`benchmark/problems.json:896-904`) and must not become an extra problem or standalone three-arm workflow. |
| BLT2 / `blt2.heat_capacity_wrt_dos_sample_weights` | **Confirmed.** Compound Protocol at `adapters/capabilities_blt2_heat_capacity.py:51-78`; direct histogram plus downstream composition at `adapters/candidates/blt2_ad_heat_capacity.py:88-154`; caller checks both direct and composed products (`tools/check_adbc_blt2_04_05.py:123-168`). | **Checks-only / conditional.** Direct and compound methods should migrate atomically for BLT2-05, without asserting current paired measurement. |
| FiPy / `block_diffusivity_solve` | **Confirmed.** Compound solution/objective/JVP/VJP Protocol at `adapters/capabilities_fipy_block_diffusivity.py:37-100`; matching adapter starts at `adapters/candidates/fipy_ad_block_diffusivity.py:27`; the runner registers and resolves it at `tools/run_adbc_fipy_01.py:163-175`. | **Two-arm reuse.** Paired A/B is explicit (`tools/run_adbc_fipy_01.py:267-286`), and the common policy says C is absent (`tools/run_adbc_fipy_common.py:148-168`). |
| FiPy / `fixed_point_derivative` | **Confirmed.** Definition at `adapters/capabilities_fipy_fixed_point.py:37-67`; adapter sets/restores the iteration constant and differentiates the weighted functional (`adapters/candidates/fipy_ad_fixed_point.py:29-89`); runner caller at `tools/run_adbc_fipy_02.py:86-113`. | **Two-arm reuse.** A/B are the arms; the unrolled route is explicitly an instrument, not arm C (`tools/run_adbc_fipy_02.py:219-240`). |
| FiPy / `vertex_shape_sensitivity` | **Confirmed.** Definition at `adapters/capabilities_fipy_vertex_shape.py:37-66`; candidate-entry geometry/solve/flux composition at `adapters/candidates/fipy_ad_vertex_shape.py:15-111`; runner registration/caller at `tools/run_adbc_fipy_03.py:81-103`. | **Two-arm reuse.** Only A/B are paired (`tools/run_adbc_fipy_03.py:229-248`), with the common explicit no-C policy. |
| FiPy / `fipy.minmod_face_map_and_flux_objective_wrt_cell_field` | **Confirmed.** Protocol at `adapters/capabilities_fipy_face_maps.py:25-48`; adapter implements map/Jacobian/contraction and rejects branch surfaces (`adapters/candidates/fipy_ad_face_maps.py:40-110`); checker uses all declared methods (`tools/check_adbc_fipy_05_10.py:61-152`). | **Checks-only, not a current three-arm driver.** Static discovery exists (`adapters/registry.py:62-64`), while the manifest runner is null (`benchmark/problems.json:789-807`). |
| FiPy / `fipy.arithmetic_face_map_and_linear_flux_wrt_cell_field` | **Confirmed.** Protocol at `adapters/capabilities_fipy_face_maps.py:51-82`; adapter differentiates both direct maps and the scalar composition (`adapters/candidates/fipy_ad_face_maps.py:113-183`); checker calls the direct and composed products (`tools/check_adbc_fipy_05_10.py:154-227`). | **Checks-only, not a current three-arm driver.** Static discovery exists (`adapters/registry.py:65-67`), while the manifest runner is null (`benchmark/problems.json:823-841`). |
| MDAnalysis / `coordinate_gradient` | **Confirmed.** Definition at `adapters/capabilities_mda_coordinate_gradient.py:50-69`; the adapter differentiates radius of gyration (`adapters/candidates/mda_ad_coordinate_gradient.py:28-74`); runtime registration and caller at `tools/run_adbc_mda_01.py:174-186`. | **Full A/B/C reusable.** Candidate, host FD, and closed-form products are paired at `tools/run_adbc_mda_01.py:276-284`. |
| MDAnalysis / `superposition_gradient` | **Confirmed.** One Protocol intentionally exposes RMSD and rotation methods (`adapters/capabilities_mda_superposition.py:42-72`); adapter takes `grad` and `jacrev` of the two products (`adapters/candidates/mda_ad_superposition.py:28-97`); caller at `tools/run_adbc_mda_02.py:187-201`. | **Method-level mixed cardinality.** RMSD is A/B/C, rotation A/B only (`tools/run_adbc_mda_02.py:242-264,280-297`). The design preserves this rather than assigning a protocol-wide arm count. |
| pymatgen / `periodic_electrostatic_force` | **Confirmed.** Ewald energy/force Protocol at `adapters/capabilities_pmg_electrostatics.py:47-88`; adapter differentiates one selected energy entry (`adapters/candidates/pmg_ad_electrostatics.py:28-99`); PMG runtime registration precedes use (`tools/run_adbc_pmg_01.py:166-180`). | **Full A/B/C reusable.** The same force matrix is paired across candidate, FD, and host analytic routes (`tools/run_adbc_pmg_01.py:332-341`). |
| pymatgen / `elastic_moduli_jacobian` | **Confirmed.** Named-output Protocol at `adapters/capabilities_pmg_elasticity.py:49-89`; adapter distinguishes six registered entries from two helpers (`adapters/candidates/pmg_ad_elasticity.py:24-102`); runner calls the named values/Jacobians (`tools/run_adbc_pmg_02.py:146-223`). | **Three products, role-sensitive.** A/B/theory are paired, with theory explicitly not a host arm (`tools/run_adbc_pmg_02.py:387-402`). |
| pymatgen / `interplanar_spacing_jacobian` | **Confirmed.** Protocol at `adapters/capabilities_pmg_diffraction.py:52-83`; adapter vmaps the entry and scatters free coordinates inside `jacfwd` (`adapters/candidates/pmg_ad_diffraction.py:31-92`); caller at `tools/run_adbc_pmg_03.py:167-241`. | **Three products, role-sensitive.** Both Jacobian and whole-refinement schedules retain A/B/theory labels (`tools/run_adbc_pmg_03.py:292-308,376-395`). |
| QuSpin / `scalar_coupling_spectrum` | **Confirmed.** Definition at `adapters/interface.py:78-118`; adapter keeps the affine coupling inside the differentiated eigenspectrum (`adapters/candidates/quspin_ad.py:63-115`); runner calls value and derivatives (`tools/run_adbc_quspin_01.py:155-189`). | **Full A/B/C reusable.** A/B/Hellmann-Feynman are paired (`tools/run_adbc_quspin_01.py:209-223`). |
| QuSpin / `pulse_control_gradient` | **Confirmed.** Vector-control Protocol at `adapters/capabilities_quspin_control_entropy.py:51-88`; adapter differentiates the full P-step chain (`adapters/candidates/quspin_ad_control_entropy.py:94-161`); runner installs and calls it (`tools/run_adbc_quspin_02.py:65-88,283-320`). | **Full A/B/C reusable.** A/B/exact-GRAPE are paired (`tools/run_adbc_quspin_02.py:379-390`); runtime-length P remains method input, not adapter configuration. |
| QuSpin / `ground_state_entanglement` | **Confirmed.** Entropy/derivative/normalisation Protocol at `adapters/capabilities_quspin_control_entropy.py:91-139`; adapter composes projector, partial trace, eigenspectrum, and entropy (`adapters/candidates/quspin_ad_control_entropy.py:187-308`); runner registration/caller at `tools/run_adbc_quspin_03.py:53-68,218-264`. | **Two arms plus constructed reference, not three arms.** Only A/B are timed, and Richardson is labelled `B_plus_richardson_reference` rather than arm C (`tools/run_adbc_quspin_03.py:380-409`). |

## Target design findings

### Existing seam and structural minimality — confirmed

- The current Protocol boundary already fixes host-owned inputs/outputs and
  keeps preparation outside derivative calls (`adapters/interface.py:9-32`).
  Candidate creation remains lazy (`adapters/registry.py:9-13,102-116`).
- The proposal keeps `capabilities_*.py`, `candidates/*.py`, the registry, host
  fixtures, and CLI paths in their existing roles, and adds only a driver
  interface plus explicit driver modules
  (`evidence/probes/2026-08-18-capability-consolidation.md:91-112`).
- Driver selection is by an exact protocol key and ordinary imported modules.
  No dynamic module path, plugin discovery, DSL, database, generated code,
  expression, lambda, or command is proposed
  (`evidence/probes/2026-08-18-capability-consolidation.md:112,137-147`).
  This is proportionate consolidation, not an alternate framework.

### Plan/request/scorer boundary — confirmed

- `DriverPlanV1` contains problem/spec, driver protocol/version/method IDs,
  fixture identity, and method-level arm semantics only. Measurement and score
  fields are explicitly rejected
  (`evidence/probes/2026-08-18-capability-consolidation.md:149-184`).
- `MeasurementRequestV1` references an exact plan digest and carries only
  requested methods, FD candidate/selection instructions, repetitions,
  warm-ups, and a closed pairing-policy ID. Fixture overrides, score windows,
  thresholds, expected results, verdicts, callbacks, and commands are rejected
  (`evidence/probes/2026-08-18-capability-consolidation.md:186-214`).
- The request is explicitly transient and is neither embedded in nor pointed
  to by `benchmark/*.json`; it therefore does not write benchmark authority
  (`evidence/probes/2026-08-18-capability-consolidation.md:186-188`).
- The driver receives one optional FD step for a B-arm evaluation, not the
  request, repetition policy, pairing policy, or windows. `checks` is specified
  as threshold-free and `DriverResultV1` has raw products/metrics with no gate
  verdict (`evidence/probes/2026-08-18-capability-consolidation.md:216-235`).
- Method-level C roles retain the closed distinctions
  `host_analytic`, `bench_closed_form`, `constructed_reference`, and `absent`
  (`evidence/probes/2026-08-18-capability-consolidation.md:171-180`). This is
  consistent with the actual mixed MDA-02 and QuSpin-03 cases and does not
  homogenise every reference into a third arm.

### Migration coverage and rollback — confirmed

- Independent enumeration of the unit list finds 14 exact named legacy
  protocols plus the two FiPy face protocols and three BLT2 heat/histogram
  protocols: 19 total, with no duplicate assignment
  (`evidence/probes/2026-08-18-capability-consolidation.md:261-273`).
- The sequence characterises the old path, adds a dark path, compares raw
  structural/products/check fields without windows, switches only the wrapper,
  and deletes legacy logic later in a separate change
  (`evidence/probes/2026-08-18-capability-consolidation.md:249-259`).
  Reverting the wrapper first leaves the dark driver inert; plan pointer,
  transient parser, and later deletion each have distinct rollback boundaries.
- Mixed-method and checks-only bundles are intentionally handled as bundles;
  the plan preserves method-level signatures/results and does not invent
  measurement for the four late problems
  (`evidence/probes/2026-08-18-capability-consolidation.md:268-283`).

## Must-fix

None.

## Should-fix before or during implementation

1. **Make check ownership and required context explicit.** The proposed
   `checks(self, products)` signature has no explicit prepared fixture,
   `method_id`, or cross-arm product map
   (`evidence/probes/2026-08-18-capability-consolidation.md:218-233`). Existing
   compound and mixed-method checks sometimes consume several products or arm
   outputs, for example MDA-02's separate RMSD/rotation schedules
   (`tools/run_adbc_mda_02.py:242-264`) and FiPy-10's direct-map plus composed
   identities (`tools/check_adbc_fipy_05_10.py:171-227`). Before code lands,
   either widen the signature to a closed typed check context or state that
   `checks` is intra-arm only and assign cross-arm raw deltas to one named
   bench-owned component. This prevents check logic from being duplicated in
   wrappers while retaining the no-threshold/no-verdict rule.
2. **Spell the five bundled exact protocol IDs into the unit table.** The 19-way
   coverage is unambiguous after joining the inventory, but unit rows 9-10 use
   family prose rather than every exact key
   (`evidence/probes/2026-08-18-capability-consolidation.md:271-273`). An explicit
   unit-to-`protocol_id` list would make duplicate/omission checks mechanical
   and would show that BLT2-04 can roll back separately from BLT2-05's required
   direct+compound pair.
3. **Clarify transient request origin in the compatibility bridge.** The request
   is correctly excluded from benchmark authority, but the bridge also says an
   existing bench CLI may synthesise an in-memory `MeasurementRequestV1` from
   its arguments (`evidence/probes/2026-08-18-capability-consolidation.md:239-245`).
   Record an origin enum or wording distinction between a custody-supplied
   request and a local bench-created transient request. Both must remain
   non-authoritative and window-free; the clarification is about provenance,
   not expanding the schema.

## Open gaps accepted by this review

- Static-discovery convergence remains an explicit post-migration decision;
  this review does not choose static versus runtime-lazy policy.
- Fourteen legacy protocols still need accepted method-level signature
  metadata before such fields become code or manifest authority.
- FIPY-05/10 and BLT2-04/05 remain checks-only and measurement-pending.
- Compound result schemas and precise candidate-composition ownership remain
  design follow-ups.
- The stale QuSpin adapter header remains a code-lane cleanup, not a reason to
  edit it in this design-only commit.
- No external candidate mechanical check was run under this firewall, so this
  review accepts design and inventory structure only, not scientific behavior.

These gaps are already disclosed by the author at
`evidence/probes/2026-08-18-capability-consolidation.md:285-295`; none is hidden
behind the acceptance verdict.

## Fresh review receipts

- **PASS — exact identity:** HEAD and reviewed commit were both
  `04078317d77e636cabd3482059ce2f870f5a48b3` before the review file was added.
- **PASS — fresh public registry:** the five-route discovery tool returned
  `fresh_process_public_registry_discovery_pass`; an independent fresh import
  exposed exactly seven static rows and zero eager candidate/host imports.
- **PASS — bench-only AST/import firewall:** 62 scoped Python sources parsed;
  19 Protocols, 19 concrete adapters, and no host/Protocol-to-candidate or
  candidate-to-tool/result reverse import were found. A separate structural
  enumeration found actual callers for all 19 adapter method surfaces.
- **PASS — manifest denominator:** 18 rows and 18 unique problem IDs; four
  `runner: null` rows; BLT2-05 accounts for the direct nineteenth protocol as a
  method capability rather than a new problem.
- **PASS — signature gap:** five protocols have explicit stored signatures and
  14 do not; no executable `signature_id`/`protocol_id` field was found in the
  current adapter/tool/source surface.
- **PASS — plan/request schema boundary:** both JSON skeletons parse;
  `DriverPlanV1` has no measurement/scoring field, and
  `MeasurementRequestV1` has the declared measurement fields but no fixture
  override, window, threshold, score, or verdict field.
- **PASS — migration coverage:** 14 explicitly named protocols plus five
  unambiguous bundle members cover all 19 exactly once.
- **PASS — restricted author diff:** parent-to-author diff contains only the
  author evidence file and passes `git diff --check`.
- **SKIPPED by firewall:** no external-loading mechanical check, timing,
  benchmark run, scorer, protected configuration, or protected result read.

## Nonclaims

- This is independent acceptance of a static inventory and target design at
  one exact commit, not acceptance of migration code.
- It is not benchmark/scientific acceptance of any problem, candidate package,
  derivative, performance result, score, or release.
- Fresh registry, AST, manifest, JSON, import, and diff checks prove structural
  properties only. They do not prove runtime equivalence or scientific
  correctness.
- No target interface is accepted as public API by this review; the three
  should-fix clarifications should be resolved in the authorised code lane.
