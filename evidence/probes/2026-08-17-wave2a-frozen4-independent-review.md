# 2026-08-17 Wave 2A frozen-four independent adversarial review

Review role: independent reviewer, read-only against author implementation.  This
file is the only reviewer-authored change.  No author source, specification,
manifest, result snapshot, or candidate package was modified.

Overall verdict: `REQUEST_CHANGES` (`mechanical_scaffold_present_not_benchmark_complete`)

The 23 FiPy and 17 BLT2 booleans reproduced as true, but that denominator does
not cover the frozen specifications.  The current tree is useful implementation
scaffolding; it is not yet an auditable implementation of all required value,
branch, axis, affine, and three-arm routes.

## 1. Authority and boundary receipts

- Reviewed repository base claimed by the author:
  `381ac2575ce86aa21b66821a1a867fb43bb85a36`.
- Definition authority:
  `MatrixHarness@7de2376907f55182d8ae8b062b30d6d1de529532`.
- Whole-file authority hashes independently reproduced and matched the four
  materialized files byte-for-byte:

  | problem | authority/materialized SHA-256 |
  |-|-|
  | `ADBC-FIPY-05` | `195928e4afc45e4beb99f8474838d7142696f88c368fffaba948a4c731f6a73c` |
  | `ADBC-FIPY-10` | `e2a2ec2709b1c493a5a1f9166c5a53fe4d14f8d470d2c3c77c215eaf46e16339` |
  | `ADBC-BLT2-04` | `a3ea07b83f409ee38d55241d6ce439f28dd44e9b82b2fbbb7145edd53b72f22c` |
  | `ADBC-BLT2-05` | `50e5a2495af14cc9b7294a44fc5da6e64a95bf11525d06027d06726bc5a907d3` |

- Host evidence was limited to the pinned local FiPy 4.0.3 and installed
  BoltzTraP2 sources.  FiPy's minmod predicate and add-over-faces convention,
  and BoltzTraP2's `DOS`/`calc_cv` conventions agree with the host-side formulas
  used here.  This is host-mechanics evidence, not a measured acceptance window.
- No timing, tuned-FD scan, window calibration, snapshot write, publication, or
  scientific/L2 acceptance action was performed.

## 2. Blocking findings

### S1-1 — An unmeasured numeric pass/fail window is present

Both checkers define `FUNCTIONAL_MAX_ULP = 8` and fail when the cross-backend
difference exceeds it (`tools/check_adbc_fipy_05_10.py:29-49`,
`tools/check_adbc_blt2_04_05.py:32-50`).  Calling this a “smoke bound” does not
change its operational role: it is a numeric acceptance threshold that decides
whether the check passes.  The four specs and the implementation log say all
such numeric windows remain `NO_MEASURED_BASIS`.

Must fix before treating the check result as a correctness receipt: either
record residuals without a pass/fail verdict, restrict the pre-measurement gate
to exact/discrete identities, or defer the floating comparison until an
authorized measured window exists.  Do not replace 8 with another guessed
constant.

### S1-2 — The manifest calls mechanical checkers “runner”, but no benchmark runner exists

All four static rows point `runner` at one of the two `check_*` scripts
(`benchmark/problems_extra.json:267-383`).  Those scripts explicitly perform no
FD scan, no timing, no snapshot, and cannot emit a graded verdict
(`tools/check_adbc_fipy_05_10.py:1-6,135-145` and
`tools/check_adbc_blt2_04_05.py:1-6,141-150`).  Consequently the registered
runner cannot execute the effective frozen no-AD arm or the full three-arm
contract.  This is also inconsistent with the implementation log's
`implementation_complete_not_graded` status
(`evidence/probes/2026-08-17-wave2a-frozen4-implementation.md:82-102`).

Must fix without running measurements in this lane: either (a) label these paths
as `mechanical_check` and downgrade status to scaffold/mechanics complete, with
`runner` absent/pending, or (b) implement an unexecuted two-pass benchmark runner
whose measure/grade actions remain authorization-gated and whose windows remain
empty.  Do not generate a snapshot or invent a scan range as part of this fix.

### S1-3 — FIPY-05 omits required objective and two-sided branch products

The spec requires face values, scalar objective, full Jacobian, gradient, exact
branch trace, two-sided guard points, and surface value-only negative controls
(`docs/problems/adbc-fipy-05.md:97-116,139-146`).  The checker validates face
values/Jacobians/gradients at two interior arrays, then only rejection status at
the exact surfaces (`tools/check_adbc_fipy_05_10.py:66-99`).  It never calls
`flux_objective`, never compares surface values to the host, provides no
two-sided points around the same surface, and does not compare candidate branch
labels to the host branch trace.  The adapter's status payload exposes only
excluded face indices, not the active branch labels
(`adapters/candidates/fipy_ad_face_maps.py:66-72`).

Must fix: add exact/discrete, non-window checks for candidate/host objective
values, surface values, active labels, and paired points on both sides of each
frozen tie/sign surface.  Numeric side-distance acceptance remains deferred.

### S1-4 — FIPY-10 does not exercise the composed value or affine invariants

The spec requires the composed objective value in G0 and Jacobian invariance,
superposition, and affine-residual checks in G4
(`docs/problems/adbc-fipy-10.md:103-111,132-139`).  The checker never calls
`linear_flux_objective` and evaluates every map/Jacobian at only one input
(`tools/check_adbc_fipy_05_10.py:101-127`).  A candidate that returns the right
Jacobian only at the frozen point, or a wrong composed value with the right
gradient, can pass all 23 booleans.

Must fix: exercise host/candidate composed values and at least two deterministic
evaluation points, checking constant Jacobians and exact affine/superposition
structure without creating a measured tolerance.

### S1-5 — BLT2-04's advertised axis gate is vacuous for the symmetric fixture

The spec demands sparse DOS probes that identify the corresponding energy-axis
weight (`docs/problems/adbc-blt2-04.md:98-102`).  The fixture uses a symmetric
energy grid, `mu = 0`, and a symmetric DOS
(`src/ad_shadows_bench/blt2_heat_capacity_problems.py:17-21`), so the analytic
gradient is palindromic.  The checker only compares that full palindromic vector
and its shape (`tools/check_adbc_blt2_04_05.py:60-76`).  Reversing the energy/DOS
axis therefore passes the purported axis check.

Must fix: add deterministic asymmetric controls and/or sparse basis probes whose
expected components are non-degenerate.  Keep any floating residual descriptive
until a window is authorized.

## 3. Major coverage and integration findings

### S2-1 — Registry discovery works only after bespoke manual injection

`register_frozen4.py` owns all five new protocol registrations
(`adapters/register_frozen4.py:6-36`), and only the two check scripts call those
functions.  A fresh process importing the repository's public
`adapters.registry` reports all five new protocols as unavailable, while the two
legacy protocols are populated directly (`adapters/registry.py:20-34`).  Thus
the green `registered` receipt proves registration after test-local injection,
not repository-level discovery by capability.

Must fix: provide one documented, lazy, deterministic discovery path used by all
consumers (or add lazy factories at the registry seam) and independently test a
fresh-process lookup.  Preserve the rule that importing the registry must not
eagerly import JAX or unrelated hosts.

### S2-2 — BLT2-05 linearity is asserted at one weight vector only

G4 requires addition, homogeneity, and directional identities for admissible
weight perturbations (`docs/problems/adbc-blt2-05.md:110-116`).  The checker
uses one `w` and checks one value/Jacobian/gradient chain
(`tools/check_adbc_blt2_04_05.py:78-129`).  This does not reject a fixture-
specialized or state-dependent candidate.  Add multiple deterministic weight
vectors and explicit additivity/homogeneity checks; no FD scan is required for
this mechanical repair.

### S2-3 — The BLT2-05 direct protocol is not an independent contract

The direct protocol ID exists, but no direct-only `Protocol` is declared
(`adapters/capabilities_blt2_heat_capacity.py:10-60`).  Its adapter subclasses
the compound adapter, eagerly loads both `dos_weights` and `calc_cv`, and requires
temperature, chemical potential, and occupancy even for direct histogram lookup
(`adapters/candidates/blt2_ad_heat_capacity.py:88-161`).  The direct route can
therefore fail because an unrelated downstream entry is absent, contrary to the
point of a separately discoverable direct L2 subgate.

Must fix: define a direct histogram capability/adapter with only the histogram
controls and entry.  The compound adapter may compose that object, but the
direct registry route must remain independently constructible and testable.

### S2-4 — Proposed fixture identity is not yet definition-frozen

The source adds exact mesh arrays, dtypes, energy grids, temperatures, sample
counts, weights, and bin rules, while the materialized specs still say those
fixture identities/dtypes must be appended before acceptance
(`docs/problems/adbc-blt2-04.md:39-46`,
`docs/problems/adbc-blt2-05.md:52-58`; analogous pending fields remain in the
FiPy specs).  The implementation log correctly records this as open
(`evidence/probes/2026-08-17-wave2a-frozen4-implementation.md:91-98`), but its
final “implementation complete” label is too strong.

Must fix: keep these as proposed deterministic fixtures and route their exact
identity through the owner/reviewer append process before any grading claim.
No performance-derived value is needed to review a constructed fixture.

## 4. Per-problem verdicts

| problem | verdict | confirmed | blocking gap |
|-|-|-|-|
| `ADBC-FIPY-05` | `NEEDS_FIX` | host predicate model, branch-interior Jacobian and transpose identity, exact surface rejection | scalar objective/value checks, active trace, and two-sided guards absent |
| `ADBC-FIPY-10` | `NEEDS_FIX` | host/candidate direct values and full Jacobians agree at one point | composed value and multi-point affine invariants absent; floating checks use unmeasured ULP bound |
| `ADBC-BLT2-04` | `NEEDS_FIX` | host/candidate value and gradient agree for the constructed point | axis gate is non-discriminating; no complete benchmark runner; unmeasured ULP bound |
| `ADBC-BLT2-05` | `NEEDS_FIX` | histogram incidence, edge membership, composed value/gradient and chain agree at one point | no perturbation linearity suite; direct route is downstream-coupled; no complete benchmark runner; unmeasured ULP bound |

## 5. Confirmed positives

- Four specifications are byte-identical to the pinned authority, including EOF
  effective amendments.
- Host modules do not import or name a candidate package; concrete candidate
  dependencies stay under `adapters/candidates/`.
- The manifest has exactly four new rows; all derive as `graded: false`, with no
  snapshot, gate-verdict, acceptance, or speed result fields.
- Protocol IDs are host-specific and the two BLT2-05 method IDs are separately
  represented in static metadata.
- Local pinned host source agrees with the branch, incidence, normalization, and
  integration conventions used by the proposed host operators.
- Both non-timing check scripts reproduced their reported 23/23 and 17/17 true
  booleans and explicitly reported `timing_performed=false` and
  `snapshot_written=false`.

## 6. Nonclaims

- This review does not overturn the four frozen definition authorities; it
  rejects only the claim that the present implementation/check surface is
  complete.
- Green mechanical booleans are not AD-BENCH grading, L2 acceptance, scientific
  acceptance, provenance closure, performance evidence, or release evidence.
- No conclusion is made about tuned-FD valleys, timing, memory, acceptance
  windows, or behavior outside the constructed fixtures.
- No public-release or cross-hardware/scale claim is authorized.

## 7. Command receipts

- Four explicit `git show 7de2376:<allowed-spec-path> | sha256sum` calls: all
  hashes matched the materialized files.
- FiPy non-timing checker under `fipy-ad-env`: 23/23 booleans true.
- BLT2 non-timing checker under `MatrixHarness/envs/blt2`: 17/17 booleans true.
- Fresh-process registry query before `register_frozen4`: all five new protocol
  availability lists were empty.
- Manifest parse: four rows found; every `graded` value false; no result fields.
- Restricted `git diff --check` is required after this receipt is appended.

## 8. 2026-08-17 post-fix independent regression receipt（effective）

Reviewer verdict after author remediation:

`APPROVE_MECHANICAL_SCAFFOLD_ONLY`

This verdict supersedes the §4 per-problem `NEEDS_FIX` verdicts only for the
non-timing mechanical scaffold.  It does not approve a benchmark runner,
fixture/dtype authority, a measured window, a frozen snapshot, AD-BENCH grading,
L2/scientific acceptance, provenance closure, performance, or release.

The author did not modify the reviewer-owned receipt before this append: its
pre-append SHA-256 was
`7ed3286bfa41e87bf83a7ea3733ed25fff8d1246176bb17e7b1a968a111497b1`.

### 8.1 Must-fix closure

| original finding | post-fix verdict | independent evidence |
|-|-|-|
| S1-1 unmeasured ULP pass gate | `CLOSED` | both checkers removed ULP/tolerance gates; floating differences are raw diagnostics with `pass_fail_role=none_NO_MEASURED_BASIS`; only exact/discrete/structural booleans decide the mechanical run |
| S1-2 checker mislabeled as runner | `CLOSED_FOR_SCAFFOLD` | all four manifest rows have `runner: null`, an explicit pending status, and a separate `mechanical_check` marked `non_timing_non_grading`; checker payloads also return `benchmark_runner: null` |
| S1-3 FIPY-05 product/branch gaps | `CLOSED` | scalar objective and face contraction are checked at both interior fixtures; candidate/host active labels match; tie/sign surfaces check values, objectives, exact rejection, and dtype-derived lower/upper guards selecting different branches (`tools/check_adbc_fipy_05_10.py:61-152`) |
| S1-4 FIPY-10 composed/multi-point gaps | `CLOSED` | two deterministic dyadic, exact-non-collinear cell/face points are asserted; both points call direct values/Jacobians and composed objective; their sum checks map/assembly superposition, candidate/host objective additivity, Jacobian invariance, and affine residual (`tools/check_adbc_fipy_05_10.py:154-242`) |
| S1-5 BLT2-04 vacuous axis gate | `CLOSED` | proposed grid/control is asymmetric; oracle components are unique/non-palindromic; sparse basis probes plus peak/full ordering checks reject an energy-axis reversal (`src/ad_shadows_bench/blt2_heat_capacity_problems.py:17-31`, `tools/check_adbc_blt2_04_05.py:53-91`) |
| S2-1 test-local registry injection | `CLOSED` | five lazy factories are reachable from a fresh import of public `adapters.registry`; the discovery negative control finds no eager JAX, FiPy, BoltzTraP2, or candidate implementation module |
| S2-2 BLT2-05 one-vector linearity | `CLOSED` | base/reversed/doubled/zero weights, two independent sparse vectors, point-invariant gradients, additivity and homogeneity are exercised (`tools/check_adbc_blt2_04_05.py:94-239`) |
| S2-3 downstream-coupled direct histogram | `CLOSED` | a separate direct `Protocol` and adapter prepare only histogram controls, list only `dos_weights`, have no `_cv`, and remain independently constructible |
| S2-4 fixture/dtype overclaim | `CLOSED_FOR_SCAFFOLD` | source, checker payloads, manifest and implementation log consistently say `proposed_requires_owner_review` / `proposed_float64_requires_owner_review`; no definition-frozen or grading claim remains |

### 8.2 Independent execution receipts at reviewed bytes

- Four materialized spec SHA-256 values remain identical to the §1 pinned
  authority values.
- FiPy checker: `66/66` exact/discrete checks true; 12 floating diagnostics,
  none a pass gate; `timing_performed=false`, `snapshot_written=false`,
  `benchmark_runner=null`.
- BLT2 checker: `44/44` exact/discrete checks true; 25 floating diagnostics,
  none a pass gate; `timing_performed=false`, `snapshot_written=false`,
  `benchmark_runner=null`.
- Fresh-process public registry: all five protocol/candidate routes discovered;
  eager candidate/host/JAX import list empty.
- `benchmark/problems.json` parsed successfully and equals a fresh in-memory
  `build()` result after ignoring only `generated_at_utc`.  The four target rows
  all have `graded:false`, `runner:null`, owner-pending fixture/dtype status, and
  no snapshot, gate, candidate-graded, speed, machine, or environment-result
  fields.
- `results/verified/` had no modified or untracked path before or after the
  regression; its tracked object list was unchanged.
- Restricted whitespace checks on the reviewed modified/new surface and this
  post-fix receipt completed without a finding.

### 8.3 Effective per-problem verdicts

| problem | effective verdict | remaining boundary |
|-|-|-|
| `ADBC-FIPY-05` | `PASS_MECHANICAL_SCAFFOLD_ONLY` | fixture/dtype owner review; measured branch/FD windows and formal runner absent |
| `ADBC-FIPY-10` | `PASS_MECHANICAL_SCAFFOLD_ONLY` | fixture/dtype owner review; tuned-FD/window/timing/snapshot runner absent |
| `ADBC-BLT2-04` | `PASS_MECHANICAL_SCAFFOLD_ONLY` | asymmetric fixture/dtype owner review; tuned-FD/window/timing/snapshot runner absent |
| `ADBC-BLT2-05` | `PASS_MECHANICAL_SCAFFOLD_ONLY` | fixture/dtype owner review; tuned-FD/window/timing/snapshot runner absent |

### 8.4 Integration decision and remaining blockers

The integrator may commit this author surface plus the independent receipt as a
**mechanical scaffold**.  The following are expected downstream blockers, not
failures of this narrowed scaffold:

1. Owner/reviewer authority must append-freeze the exact proposed fixtures and
   float64 identities before grading.
2. Formal benchmark runners remain absent and must not be inferred from the
   mechanical checker paths.
3. Tuned-FD scan ranges, measured numeric windows, timing protocol and snapshot
   wiring require separate authorization and evidence.
4. No result under `results/verified/` may be created from this receipt.

Accordingly, acceptable integration wording is
`mechanical_scaffold_complete_not_graded_owner_review_pending`.  Wording such as
`benchmark implementation complete`, `graded`, `L2 accepted`, `scientifically
accepted`, or `release ready` is not supported.
