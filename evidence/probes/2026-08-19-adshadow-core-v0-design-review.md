# C-5 adshadow core v0 independent adversarial review

Review role: independent reviewer; not an author of the C-5 design.  
Review date: 2026-08-19  
Exact author commit reviewed: `70ea7fcdd31c1b55d0a581565e7c041e37979bd9`  
Author parent: `38737b89d2a8ff49b7650ec1441a688d5d12e3a4`  
Author tree: `a8969e6de42b82b72c4d05997ef71734c33ba156`  
Author artifact SHA-256 before this review was added:
`69fc61d9d775afcc11a6aeb51d13b8a6c7b7b5a4c920fdd6a7ab9558ffe05226`

## Package verdict

`independent_design_review/changes_required`

The exact commit passes the design-only write boundary and gets the main
architecture right: a small public candidate contract, five host-independent
module responsibilities, QuSpin plus FiPy as the first later proof pair, and a
bench-owned generated registry with two typed collections and an all-of split
gate. It does not create code, a repository, grading machinery, or a verified
result change.

It is not ready for design acceptance yet. Three field-level contradictions can
turn into an unsafe loader, a hidden-value transport channel, and an
unreproducible registry status. They are must-fix below. Separately, the requested
inventory across six prohibited source families remains intentionally incomplete:
the orchestrator firewall wins over the C-5 source list. The author's sanitized
projection request is the correct hand-off, but that dependency must remain a
blocker rather than being represented as a completed cross-repository inventory.

## Review authority, firewall, and method

- I read the repository `AGENTS.md`, the accepted AD-BENCH charter, the accepted
  extraction protocol, and `MatrixHarness/CODEX_ORCHESTRATOR_BRIEF.md` before
  reviewing the author artifact.
- The live C-5 dispatch and decision bytes independently reproduce the author's
  hashes: `FOR_CODEX.md` is modified at SHA-256
  `2227ada20a2c8ae2b76e3ee95cb597829ffd728e173cdc26d94269c2b5420624`, and
  `ADSHADOW_CORE_REGISTRY_DECISION.md` is untracked at SHA-256
  `14b1a869a7d8730c5efb88f3e0378cb5cb1da95bae882ece98759834e15db679` in a
  MatrixHarness checkout at `0a857c12eb37cff20e346d85ba97641aebfb5d60`.
  Therefore the author's no-false-commit treatment is confirmed
  (`2026-08-19-adshadow-core-v0-design.md:9-25`).
- I did not list, search, or inspect any prohibited reference repository, oracle
  repository, protected MatrixHarness lane, gold/custody material, or
  `results/verified/` payload. No external-loading candidate check, benchmark,
  timer, scorer, or grader was run.
- Allowed evidence was restricted to the author design, public ADCT template,
  public capability Protocols and registry, the public problem/capability
  manifests, and the prior C-2 design/review. Author conclusions were treated as
  hypotheses.

## Independent confirmations

### 1. Exact write set and immutable result tree — confirmed

- **Confirmed:** parent-to-author diff is exactly one added Markdown file,
  `evidence/probes/2026-08-19-adshadow-core-v0-design.md`, and `git diff --check`
  is clean.
- **Confirmed:** the Git tree identity of `results/verified/` is
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d` in both the author parent and author
  commit. This proves no result file changed without opening a result payload.
- **Confirmed:** the artifact repeatedly marks migration, execution, scoring,
  attempts, receipts, registry authority, and result writes out of scope
  (`2026-08-19-adshadow-core-v0-design.md:27-45,470-479`).

### 2. Public Protocol denominator and host distribution — confirmed

Independent AST enumeration finds two direct `Protocol` subclasses in
`adapters/interface.py:42-118` and 17 in the twelve
`adapters/capabilities_*.py` modules. The exact host distribution is BLT2 6,
FiPy 5, MDAnalysis 2, pymatgen 3, and QuSpin 3, for 19 total. The author table at
`2026-08-19-adshadow-core-v0-design.md:67-88` is correct for the allowed bench
surface.

The public source also confirms why the scientific Protocols must not be replaced
by one universal method: FiPy block diffusivity combines a solution, scalar
objective gradient, cost structure, JVP, and VJP
(`adapters/capabilities_fipy_block_diffusivity.py:37-100`); QuSpin entropy
separates entropy, its derivative, and a trace-normalisation derivative
(`adapters/capabilities_quspin_control_entropy.py:91-139`); BLT2-05 exposes
direct and composed differential products
(`adapters/capabilities_blt2_heat_capacity.py:33-78`). The author correctly keeps
all 19 host protocols in place and positions the core below them.

### 3. Five-file responsibility split — confirmed, subject to must-fixes

- **`protocol.py`: confirmed minimal intent.** It mirrors the public template's
  entry/package/native-extension seam (`templates/adct-task-repo/adapter_spec.py:20-84`)
  and excludes host methods, scoring, fixtures, and registry lookup
  (`2026-08-19-adshadow-core-v0-design.md:136-170`).
- **`schema.py`: confirmed required families.** Entry, declaration, environment,
  native-probe, and structural-result records match the five categories in the
  owner decision and explicitly exclude benchmark verdict/governance fields
  (`2026-08-19-adshadow-core-v0-design.md:172-207`). The unrestricted issue
  payload is not safe yet; see must-fix 2.
- **`validation.py`: confirmed mechanical-only intent.** Closed schema,
  identifiers, strict lookup, exact boundary type/shape/dtype, constants, and
  exact native targets match the public sanity checks
  (`templates/adct-task-repo/sanity_check.py:109-213`). Explicit rather than
  automatic finiteness correctly preserves the documented QuSpin non-finite
  degeneracy (`adapters/capabilities_quspin_control_entropy.py:120-127`).
- **`oracle.py`: confirmed bounded intent.** The name is explicitly deprived of
  authority; proposed functions return raw residuals/FD traces and own no step
  selection, tolerance, window, reference truth, or verdict
  (`2026-08-19-adshadow-core-v0-design.md:233-253`). This is proportionate and
  does not absorb the C-2 bench driver/scorer boundary.
- **`loader.py`: confirmed minimal mechanism, but not a complete trust boundary.**
  One exact installed module and factory, no path loading, plugin discovery,
  fallback, installation, environment switching, or sandbox creation is smaller
  than a plugin framework (`2026-08-19-adshadow-core-v0-design.md:255-278`). The
  remaining execution-authority contradiction is must-fix 1.

### 4. QuSpin plus FiPy first proof pair — confirmed and properly bounded

The pair exercises distinct public pressures without requiring a host-specific
field in the core: QuSpin fixes dynamic pulse-vector length and non-finite
degeneracy semantics (`adapters/capabilities_quspin_control_entropy.py:23-34,71-88,120-139`),
while FiPy fixes prepared mesh/operator state, solver/iteration inputs, branch
status, and JVP/VJP products (`adapters/capabilities_fipy_block_diffusivity.py:40-100`;
`adapters/capabilities_fipy_fixed_point.py:37-67`;
`adapters/capabilities_fipy_face_maps.py:21-82`). The public task template
separately freezes complex packing, axis order, and exact native differentiation
targets (`templates/adct-task-repo/STATEMENT.md:47-82`).

The author correctly calls this a later contract-test order rather than migration
authorization and explicitly refuses a five-host or forbidden-repository coverage
claim (`2026-08-19-adshadow-core-v0-design.md:280-320`). QuSpin/FiPy sufficiency
is therefore confirmed only as a first boundary stress pair, not as proof of
complete implementation compatibility.

### 5. Registry placement and split rule — confirmed, subject to must-fix

The design keeps the catalogue view out of the core and separate from the runtime
candidate registry (`2026-08-19-adshadow-core-v0-design.md:334-381`). Keeping
benchmark targets and LCM capability candidates as two collections is necessary:
the C-2 review confirms that 14 of 19 bench Protocols lack accepted stored
signature metadata (`2026-08-18-capability-consolidation-review.md:103-116`),
while the LCM matrix expressly says appearance does not establish benchmark
coverage (`benchmark/lcm-capability-matrix.md:23-30`).

The split gate is correctly all-of: independent writer, independent consumers,
different lifecycle, and demonstrated coupling reduction
(`2026-08-19-adshadow-core-v0-design.md:383-398`). No separate registry
repository is justified now. The record-level status provenance is incomplete;
see must-fix 3.

## Must-fix before design acceptance

1. **Close the loader execution-authority contradiction.** Design rule 2 says
   data may not name executable behavior
   (`2026-08-19-adshadow-core-v0-design.md:119-121`), but
   `CandidateLocatorV0` consists of a module and factory name and
   `load_candidate()` imports and invokes them
   (`2026-08-19-adshadow-core-v0-design.md:255-276`). Validation and post-call
   identity checks do not make arbitrary candidate code safe. State that the
   locator is trusted evaluator/CLI input, never candidate declaration or
   registry data; loading executes untrusted package code only inside
   caller-provided isolation; the core neither establishes nor claims a sandbox.
   Alternatively accept an already imported module/factory object. Without one
   of these boundaries, a generated view or candidate-controlled declaration can
   become an execution channel.

2. **Remove the hidden/raw-value channel from validation issues.** The proposed
   `ValidationIssueV0.observed` accepts any JSON scalar/object
   (`2026-08-19-adshadow-core-v0-design.md:193-198`), while the same section says
   structural summaries contain no fixture value
   (`2026-08-19-adshadow-core-v0-design.md:204-207`). Restrict observations to a
   closed structural descriptor such as type, shape, dtype, identifier set, and
   native-target set, or remove the field. Arbitrary JSON can serialize fixture
   values, scientific outputs, candidate declarations, or later protected data;
   prose prohibition is not a schema boundary.

3. **Make registry status source-preserving and field-allowlisted.** The proposed
   record shapes contain a bare `status`, yet the prose says it is copied with its
   source locator (`2026-08-19-adshadow-core-v0-design.md:354-377`); no such
   per-record locator appears in the shape. Moreover `benchmark/problems.json`
   has several distinct facts (`role`, `graded`, `all_gates_pass`, and for later
   rows `runner_status`) rather than one canonical `status`
   (`benchmark/problems.json:23-66,789-920`). Define a typed source-preserving
   status record, for example `{source_ref, source_field, value}`, and freeze an
   input-field allowlist. The generator must not infer one status, promote it, or
   accidentally copy snapshot-derived verdicts merely because they coexist in
   the public problem manifest.

## Should-fix before implementation

1. **Separate native-container wording from the NumPy/Python boundary.** The
   native extension intentionally accepts framework-native values
   (`templates/adct-task-repo/adapter_spec.py:66-84`), while the base entry
   boundary does not (`templates/adct-task-repo/adapter_spec.py:20-44`). The
   blanket “framework array types” prohibition at
   `2026-08-19-adshadow-core-v0-design.md:168-170` can be read as outlawing the
   native extension defined eight lines earlier. Say that named framework types
   and framework objects are prohibited on the base boundary, while opaque
   native containers are allowed only behind `NativeShadowPackageV0.native()`.

2. **Avoid an unnecessary return-type break in the first contract.** The public
   template requires `Sequence[str]` for `entries()` and `constant_names`
   (`templates/adct-task-repo/adapter_spec.py:26-57`), while the proposal narrows
   both to tuples (`2026-08-19-adshadow-core-v0-design.md:144-155`). Stable order
   and uniqueness can be validated without rejecting existing list-backed
   implementations. Keep `Sequence[str]` at the Protocol surface and normalize
   to tuples inside validation unless the custody projection demonstrates that
   tuple-only is an intentional compatibility break.

## Custody projection blocker

The C-5 dispatch requests inspection of one oracle source family and five package
source families, but the governing orchestrator brief forbids this reviewer and
author from even listing or searching them. The author correctly limits its
inventory claim (`2026-08-19-adshadow-core-v0-design.md:39-45`) and proposes a
value-free, code-free projection with exact source identity and per-symbol
duplication classification (`2026-08-19-adshadow-core-v0-design.md:420-453`).

That projection is still absent. Therefore:

- **confirmed:** public bench/template boundary inventory;
- **not confirmed:** duplication against the prohibited source implementations;
- **not confirmed:** mechanical compatibility of the five-file design with those
  implementations;
- **blocked:** complete six-source-family C-5 inventory and any migration-safety
  claim.

This blocker does not authorize reading the sources. It requires the custody-side
sanitized projection or an explicit owner revision of the task boundary.

## Fresh review receipts and nonclaims

- **PASS — exact identity:** pre-review HEAD was the exact author commit
  `70ea7fcdd31c1b55d0a581565e7c041e37979bd9`; author tree and artifact digest are
  recorded above.
- **PASS — mechanical denominator:** independent AST scan found exactly 19
  Protocol classes with the stated host distribution.
- **PASS — hard write boundary:** author diff is one design file; no code,
  manifest, repository, package, or verified result tree changed.
- **PASS — no over-engineered registry/service:** the design keeps a deterministic
  discardable bench view and requires all four split conditions.
- **CHANGES REQUIRED — API safety:** loader trust, issue payload closure, and
  registry status provenance require author repair and independent re-review.
- **BLOCKED BY FIREWALL — cross-repository completeness:** prohibited source
  implementations were not inspected and no compatibility conclusion is made.

This review is not API acceptance, implementation authorization, migration
approval, benchmark/scientific acceptance, candidate acceptance, result
verification, scoring approval, or release approval. It does not authorize a new
repository, `adct-grading`, or any write under `results/verified/`.

## 2026-08-19 narrow post-fix re-review

Review scope: only the five findings above and the hard write boundary.  
Exact post-fix commit reviewed: `aec24146c08862792b008a36b57b3e2f0bc31db4`  
Post-fix parent: `70ea7fcdd31c1b55d0a581565e7c041e37979bd9`  
Post-fix tree: `3d522039d98a1f871a965ac0e88ecd470b876c46`  
Post-fix author artifact SHA-256:
`6d455c83af60cad2ce90480e92c3b1337d328834556ebe0b111c8750b62c1993`  
Review-file prefix SHA-256 before this append:
`5b8a979e29f4b4f7fc71eb5b42d0355aa225824db642e06cc9a60f03bec80077`

### Narrow verdict

- **Allowed-surface package verdict:** `independent_design_review/pass`.
- **Cross-repository inventory verdict:** `BLOCKED BY FIREWALL` pending the
  separately produced custody-side sanitized projection.

The first verdict supersedes this review's earlier `changes_required` only for the
public bench/template design at the exact post-fix commit. The second verdict is not
an author defect and is not a reason to weaken or bypass the clean-room boundary.
The full six-source-family implementation inventory remains incomplete by design.

### Must-fix closure

1. **MF1 loader trust and isolation — confirmed closed.** Serialized candidate
   records and registry rows are forbidden from naming executable behavior; the
   locator is now explicitly separate trusted evaluator/CLI control input
   (`2026-08-19-adshadow-core-v0-design.md:119-124`). The loader section further
   states that declarations, task manifests, registry rows, and result records
   cannot populate the locator; import/factory invocation executes untrusted code
   only inside caller-provided isolation; the core neither creates nor claims a
   sandbox (`2026-08-19-adshadow-core-v0-design.md:269-296`). This closes the
   execution-authority ambiguity without adding a plugin or sandbox subsystem.

2. **MF2 closed structural issue payload — confirmed closed.** The arbitrary
   `observed` JSON field is gone. `ValidationIssueV0.actual_structure` can contain
   only a closed `StructuralDescriptorV0` whose fields are type name, integer shape,
   dtype, identifier tuple, and native-target tuple
   (`2026-08-19-adshadow-core-v0-design.md:189-210`). The prose explicitly excludes
   scalar observations, array elements, scientific output, declaration payloads,
   arbitrary JSON, fixture values, and scoring/governance fields
   (`2026-08-19-adshadow-core-v0-design.md:212-221`). No raw-value transport channel
   remains in the proposed issue record.

3. **MF3 source-preserving registry state — confirmed closed.** The bare synthetic
   `status` is replaced by `state_facts[]`; each `StateFactV0` contains
   `source_ref`, `source_pointer`, and a value restricted to string, boolean, or null
   (`2026-08-19-adshadow-core-v0-design.md:372-399`). The allowlist names the exact
   permitted source fields, and the design explicitly ignores `all_gates_pass`,
   `gate_verdicts`, all snapshot fields, and speed fields; it forbids inference,
   combination, or promotion and makes allowlist expansion a reviewed schema change
   (`2026-08-19-adshadow-core-v0-design.md:401-411`). This is enough for v0 design;
   an implementation schema should materialize each row-relative pointer as an exact
   source-document JSON Pointer.

### Should-fix closure

1. **Sequence compatibility — confirmed closed.** `constant_names` and `entries()`
   now retain the template-compatible `Sequence[str]` surface
   (`2026-08-19-adshadow-core-v0-design.md:147-160`) rather than imposing a
   tuple-only compatibility break.
2. **Native-container wording — confirmed closed.** The prohibition now applies to
   the base NumPy/Python boundary, while framework-native containers are allowed only
   behind `NativeShadowPackageV0.native()` and cannot become a base `BoundaryValue`
   (`2026-08-19-adshadow-core-v0-design.md:162-175`).

### Hard-boundary recheck

- **PASS:** parent-to-post-fix diff modifies only
  `evidence/probes/2026-08-19-adshadow-core-v0-design.md`; it adds no code,
  migration, repository, package, grader, manifest, or result file.
- **PASS:** `git diff --check` is clean.
- **PASS:** `results/verified/` has the identical tree
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d` in both the post-fix parent and
  post-fix commit; no result payload was opened.
- **PASS:** the five-file API remains a design proposal, the registry remains a
  discardable bench-side generated view, and all four split conditions remain
  mandatory.
- **SKIPPED BY FIREWALL:** no prohibited source family, custody material, candidate
  implementation, benchmark, timer, scorer, grader, or verified-result payload was
  inspected or executed.

This narrow pass accepts only the repaired public design boundary at exact commit
`aec24146c08862792b008a36b57b3e2f0bc31db4`. It is not implementation or migration
authorization, not scientific/candidate/result acceptance, and not evidence that
the five modules deduplicate or interoperate with the six prohibited source
families.
