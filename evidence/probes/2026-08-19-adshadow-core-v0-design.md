# adshadow core v0: boundary inventory and minimum API design

Status: design proposal; no implementation or migration is authorized by this document  
Date: 2026-08-19  
Target repository baseline: `ad-shadows-bench@38737b89d2a8ff49b7650ec1441a688d5d12e3a4`

## 1. Authority and scope

This design answers C-5 using the public, candidate-visible surfaces that the
orchestrator is allowed to inspect. The owner supplied the dispatch in
`MatrixHarness/analysis/orchestration-queue/FOR_CODEX.md` and the decision note in
`MatrixHarness/analysis/orchestration-queue/ADSHADOW_CORE_REGISTRY_DECISION.md`.
At the last author preflight, the MatrixHarness checkout was
`0a857c12eb37cff20e346d85ba97641aebfb5d60`, but neither authority byte sequence was
in that commit:

| authority bytes | live state | SHA-256 |
|---|---|---|
| `analysis/orchestration-queue/FOR_CODEX.md` | modified working-tree file | `2227ada20a2c8ae2b76e3ee95cb597829ffd728e173cdc26d94269c2b5420624` |
| `analysis/orchestration-queue/ADSHADOW_CORE_REGISTRY_DECISION.md` | untracked working-tree file | `14b1a869a7d8730c5efb88f3e0378cb5cb1da95bae882ece98759834e15db679` |

The requested path-plus-commit citation therefore does not yet exist. This document
binds the exact supplied bytes instead of falsely attributing them to the checkout
commit. Integration should retain those byte hashes or replace them with a real
committed authority citation.

### Hard boundary

This is inventory and design only. It does not:

- create a repository or Python package;
- add or move implementation code;
- migrate a candidate, adapter, fixture, or runner;
- read or modify `results/verified/`;
- introduce `adct-grading`, scoring, windows, attempts, receipts, or custody logic;
- make a generated registry authoritative;
- execute a candidate, host, benchmark, timer, or grader.

The governing orchestrator brief also denies this author access to
`ad-oracle-core`, the five `*-ad` reference package repositories, and protected
custody/gold material. Those sources were not listed, searched, opened, or inferred
from leaked fragments. Consequently, section 2 is a complete inventory of the
allowed public bench/template surface, **not** a complete cross-repository
implementation inventory. Section 9 specifies the minimal sanitized projection
needed from the custody side to close that gap.

## 2. Public boundary inventory

### 2.1 Confirmed common contract

The public ADCT task template already contains the smallest coherent candidate
boundary:

- `templates/adct-task-repo/adapter_spec.py:20-84` defines exact boundary values,
  an entry with `prepare/value/jacobian`, a package with stable identity, ordered
  entries, strict lookup, declaration and description, plus an optional native
  extension;
- `templates/adct-task-repo/sanity_check.py:40-53,99-213` loads an explicitly named
  factory and mechanically checks package shape, entry identity, unknown-entry
  rejection, ordered constants, boundary type, shape, dtype and native target
  coverage;
- `templates/adct-task-repo/STATEMENT.md:24-35,61-73,101-138` separates public
  quantity/declaration/environment facts from private evaluation facts;
- `templates/adct-task-repo/MILESTONE_CONTRACT.md:38-41` leaves evaluator receipts
  outside the public task repository.

The bench repeats the same underlying rules across 19 host-facing `Protocol`
classes: host-owned NumPy/Python values cross the boundary, prepared state is opaque,
the differentiation coordinate and result axes are fixed by the host quantity, and
candidate framework objects never cross. See `adapters/interface.py:9-32` and the
package capability modules under `adapters/capabilities_*.py`.

The confirmed denominator is:

| host | public bench Protocol classes | boundary feature stressed |
|---|---:|---|
| QuSpin | 3 | complex-valued internals, dynamic vector length, eigenspectrum/entropy degeneracy |
| FiPy | 5 | prepared object graphs, solver/iteration controls, branches, JVP/VJP |
| BoltzTraP2 | 6 | compound products, Hessians, histogram composition, method-level controls |
| pymatgen | 3 | host conventions, free-coordinate gauges, scientific units and force sign |
| MDAnalysis | 2 | host storage coordinate and high-rank Jacobian axis order |
| **total** | **19** | allowed bench surface only |

The previously accepted consolidation receipt
`evidence/probes/2026-08-18-capability-consolidation.md:80-88` establishes why these
19 scientific interfaces cannot be collapsed to a universal `value/jacobian`
protocol: several are compound, method-level arm cardinality varies, and scientific
composition sometimes belongs on the candidate side.

### 2.2 What is shared, and what is not

Shared core material is limited to:

1. exact public boundary value classes;
2. package and entry discovery contracts;
3. versioned closed-data declarations;
4. mechanical type/shape/dtype/native-connectivity validation;
5. raw, threshold-free numerical observation primitives;
6. explicit loading of an already installed candidate package.

The following stay in the bench, task, host adapter, or candidate package:

- scientific method names and signatures;
- the host quantity, differentiation coordinate, packing semantics and units;
- compound entry composition and method-specific products;
- solver/backend choice and branch/singularity policy;
- analytic identities and host-specific reference implementations;
- arm construction, timing, FD policy selection, gates and scoring.

`adshadow` is therefore a lower public candidate boundary. It does not replace the
bench capability Protocols, the existing lazy registry, or the bench-owned driver
seam proposed by C-2.

## 3. Design rules

1. **Thin dependency direction.** Public task/candidate packages may depend on the
   core. Bench adapters may consume core objects. The core must not import the bench,
   a host library, a candidate framework, a task repository, or a registry.
2. **Serialized candidate data cannot name executable behavior.** Entry specs,
   declarations, environment records, registry rows and result summaries may carry
   opaque identifiers, shapes and provenance; they may not carry Python expressions,
   import paths for callbacks, grader hooks, or host objects. The loader's locator is
   separate trusted evaluator/CLI control input, never a field read from those
   records.
3. **Closed and versioned.** Each serialized record has a literal v0 schema ID,
   rejects unknown fields and uses canonical JSON when a digest is required.
4. **Facts before verdicts.** Core numerical utilities return raw observations.
   The caller owns tolerances, scientific acceptance and scoring.
5. **Host semantics remain host-owned.** An opaque convention reference can point
   to a public task statement; the core does not interpret it.
6. **No automatic plugin system.** One explicit locator and factory are enough for
   v0. Registry discovery, entry points and fallback selection are out of scope.

## 4. Minimum five-file API

The names below describe a future package surface. They are signatures to review,
not code to add in C-5.

### 4.1 `protocol.py`

Public types:

```text
BoundaryValue = numpy.ndarray | numpy.generic |
                int | float | complex | bool

class ShadowEntryV0(Protocol):
    name: str
    constant_names: Sequence[str]
    prepare(constants: Mapping[str, BoundaryValue]) -> object
    value(state: object, x: BoundaryValue) -> BoundaryValue
    jacobian(state: object, x: BoundaryValue) -> BoundaryValue

class ShadowPackageV0(Protocol):
    name: str
    version: str
    entries() -> Sequence[str]
    entry(name: str) -> ShadowEntryV0
    declaration() -> Mapping[str, object]
    describe() -> Mapping[str, object]

class NativeShadowPackageV0(ShadowPackageV0, Protocol):
    framework() -> str
    native(name: str) -> Callable[[object, Mapping[str, object]], object]
```

The prepared state is deliberately `object`: it is candidate-private, never
serialized by the core and never inspected by a generic caller. `native()` is an
optional extension and callable presence alone is not proof of differentiability.

Prohibited on the base boundary: host scientific methods, named framework array
types or framework objects, timings, gates, fixtures, scores, registry calls,
import/discovery behavior, or protocol IDs for specific quantities. Framework-native
containers may exist only behind `NativeShadowPackageV0.native()` and never become a
base `BoundaryValue`.

### 4.2 `schema.py`

This file owns pure-data records only. v0 needs five closed record families:

| record | minimum fields | purpose |
|---|---|---|
| `EntrySpecV0` | `entry_id`, ordered `constant_names`, `x`, `constants`, `value`, `jacobian`, `native_path_required`, ordered `native_differentiable_inputs`, `public_convention_refs` | machine-checkable public quantity boundary |
| `CandidateDeclarationV0` | schema ID, package name/version, ordered entries, per-entry spec digest, declared native framework or null, non-claims | bind candidate claims without implementation details |
| `EnvironmentImprintV0` | schema ID, producer, platform, ordered dependency records, source/integrity digest fields | reproducible public environment facts |
| `NativeProbeSummaryV0` | schema ID, entry ID, framework, exact requested targets, exact observed targets, per-target literal connectivity fact, producer | evidence that the declared native differentiation transform was actually reached |
| `StructuralResultSummaryV0` | schema ID, candidate declaration digest, inspected entry IDs, boundary observations, native probe refs, validation issues, producer | transport mechanical observations without scientific judgment |

Reusable leaf records are deliberately few:

```text
ValueSpecV0:
  shape: tuple[int | opaque_dimension_token, ...]
  dtype: canonical NumPy dtype string
  axis_names: tuple[str, ...]
  packing_id: opaque public convention ID | null

ValidationIssueV0:
  check_id: opaque stable token
  location: JSON Pointer
  actual_structure: StructuralDescriptorV0 | null
  message_code: opaque stable token

StructuralDescriptorV0:             # closed; raw values are impossible
  type_name: string | null
  shape: tuple[int, ...] | null
  dtype: canonical NumPy dtype string | null
  identifiers: tuple[string, ...] | null
  native_targets: tuple[string, ...] | null
```

`packing_id`, solver references and invalid-domain references are opaque links to a
public task specification. v0 must not invent a universal complex-packing enum or
encode a host backend in the core.

`ValidationIssueV0` can report only the closed structural descriptor above: it has no
field for an observed scalar, array element, scientific output, declaration payload
or arbitrary JSON object. `StructuralResultSummaryV0` contains no score, pass/fail
verdict, benchmark arm, window, fixture value, timing, attempt, receipt, signature,
custody locator or verified-snapshot governance. It is not the
`adct-result-snapshot-v0` schema and does not replace it.

### 4.3 `validation.py`

Minimum pure operations:

```text
validate_entry_spec(data) -> EntrySpecV0
validate_candidate_declaration(data) -> CandidateDeclarationV0
validate_environment_imprint(data) -> EnvironmentImprintV0
validate_package_surface(package, declaration) -> tuple[ValidationIssueV0, ...]
validate_boundary_value(value, spec) -> tuple[ValidationIssueV0, ...]
validate_native_probe(summary, entry_spec) -> tuple[ValidationIssueV0, ...]
require_finite(value, location) -> tuple[ValidationIssueV0, ...]
```

They check closed schema, ordered/unique identifiers, strict lookup, exact boundary
class, shape, dtype, axis count, declared constants and exact native target coverage.
They do not import a candidate, choose a tolerance, compare scientific truth, or
emit a benchmark verdict.

`require_finite` is explicit, never automatic. QuSpin's public entropy Protocol
documents a frozen degeneracy where a derivative can legitimately be non-finite
(`adapters/capabilities_quspin_control_entropy.py:120-127`). A global finite rule
would silently change the scientific contract.

### 4.4 `oracle.py`

The filename follows the owner decision, but “oracle” here means public numerical
observation primitives, not an authority or scorer. v0 should expose at most:

```text
sample_central_difference(value_fn, x, direction, steps) -> FdTraceV0
absolute_residual(observed, reference) -> array
relative_residual(observed, reference, scale) -> array
adjoint_dot_residual(jvp, vjp, tangent, cotangent) -> scalar observation
```

`FdTraceV0` contains the explicit steps, sampled values and finite/non-finite masks.
No routine chooses an “optimal” step, scans a private fixture, owns a tolerance,
applies a grading window, or returns pass/fail. A caller may pass an in-process
callable it already trusts; no serialized record may name or construct that
callable.

Host identities, analytic derivatives, C1/C2/C3/H4 gates and branch-specific truth
stay outside. The allowed sources name C1/C2/C3/H4 but do not freeze their semantics,
so v0 must not guess an enum or API for them.

### 4.5 `loader.py`

Minimum input:

```text
CandidateLocatorV0:
  module_name: validated dotted import name
  factory_name: validated single public attribute name
  expected_package_name: string | null
  expected_package_version: string | null

load_candidate(locator) -> ShadowPackageV0
```

`CandidateLocatorV0` is trusted evaluator/CLI runtime input. It is never populated
from a candidate declaration, task manifest, registry row or result record. The
loader imports exactly the named, already installed module, resolves exactly one
factory, invokes it once, checks expected identity when supplied, and delegates
surface validation to `validation.py`. Import and factory invocation execute
untrusted candidate code; the caller must place that call inside its separately
provided isolation boundary. The core neither creates nor claims a sandbox. It fails
closed; there is no default or fallback candidate.

It does not install dependencies, mutate `sys.path`, load an arbitrary filesystem
path, evaluate an expression, discover entry points, choose a candidate from the
bench registry, create a sandbox, switch environments, or execute a host/fixture.
The current template CLI may retain its directory-loading compatibility route; it
does not automatically become core v0 policy.

## 5. QuSpin + FiPy first migration design

This is an order for later contract tests, not authorization to migrate code.

### Phase 0: close the evidence gap

Obtain the sanitized source projection in section 9. Reconcile symbol ownership and
duplication without copying protected implementation or values.

### Phase 1: freeze public data contracts

Instantiate only `EntrySpecV0`, candidate declaration, environment imprint and
native-probe records for one QuSpin and one FiPy public task. Keep existing package
and bench interfaces authoritative. No adapter is moved.

### Phase 2: compatibility shims, if separately authorized

Demonstrate that a task-local wrapper can present the reviewed `ShadowPackageV0`
surface while all existing host-facing capability methods, scientific products and
bench gates remain byte-for-byte owned by their current repositories. Core objects
must not appear in timed regions unless a later measurement contract says so.

### Why these two hosts come first

QuSpin and FiPy jointly expose the four ways a too-thick core is most likely to fail:

| pressure | QuSpin | FiPy | required core response |
|---|---|---|---|
| complex/structured data | complex operators/states and explicit public packing | mostly real arrays | describe shape/dtype/opaque packing; do not standardize scientific encoding |
| native differentiation | dynamic pulse vector and eigen/entropy routes | native solver/object routes may differ | require an actual target-specific probe; callable presence is insufficient |
| host object graph | operator stacks become prepared state | mesh/topology/operators/solver state | keep prepared state opaque and unserialized |
| backend/branch policy | degeneracy and legitimate non-finiteness | solver controls, iteration count, non-smooth faces | carry public references only; task/host owns meaning |

Examples are visible in `adapters/interface.py:97-118`,
`adapters/capabilities_quspin_control_entropy.py:23-38,71-139`,
`adapters/capabilities_fipy_block_diffusivity.py:56-99`,
`adapters/capabilities_fipy_fixed_point.py:40-66`, and
`adapters/capabilities_fipy_face_maps.py:21-48`.

This pair is a boundary stress test, not proof of coverage for BoltzTraP2, pymatgen,
MDAnalysis, all future capabilities, or the forbidden repositories.

## 6. Explicit host-owned exclusions

| concern | owner after core v0 |
|---|---|
| QuSpin entropy normalization/truncation, complex packing, degeneracy semantics | task statement + QuSpin adapter/package |
| FiPy mesh topology, solver/backend, iteration convergence and branch surfaces | FiPy task + adapter/package |
| BoltzTraP2 DOS normalization, integration window and compound heat-capacity chain | BLT2 task + adapter/package |
| pymatgen Ewald parameters, force sign/coordinate, stiffness and cell gauges | PMG task + adapter/package |
| MDAnalysis float32 evaluation coordinate, centering/weight and rotation convention | MDA task + adapter/package |
| benchmark arm construction, tuned FD, reference arm, timing and gates | bench runner/scorer |
| final attempts, freeze, receipts, signatures and custody | external evaluator/custody owner |

## 7. Registry remains a bench-side generated view

The core must not import, generate or mutate the registry. v0 registry work, if later
authorized, stays in `ad-shadows-bench` and consumes only frozen public inputs or
approved non-sensitive projections.

### 7.1 Inputs

Confirmed public inputs for a first generator are:

- `benchmark/problems.json` for benchmark targets and their current public status;
- `benchmark/lcm-capability-matrix.json` for candidate capability rows, preserving
  `candidate_unaccepted` and its direct/inferred evidence level;
- instantiated public ADCT task manifests/declarations when an exact authority and
  digest exist.

Protected snapshots or custody records are not direct generator inputs. A public
manifest may carry an opaque, approved reference to them; the view must not copy
their payload. Source presence never promotes status or establishes coverage.

### 7.2 Minimal read-only shape

Do not flatten benchmark targets and LCM candidates into one record: no frozen
`protocol_id <-> capability_id` mapping exists. One generated JSON may contain:

```text
schema_version
generated_by
generated_from[] {kind, locator, revision, sha256}

benchmark_targets[] {
  host, target_id, protocol_id, state_facts[], spec_ref,
  task_repo?, package_repo?, verified_projection_refs[]
}

capability_candidates[] {
  host, capability_id, evidence_level, state_facts[], benchmark_refs[]
}

StateFactV0 {
  source_ref, source_pointer, value       # string | boolean | null only
}
```

Every optional reference is absent unless an explicit authority supplies it.
`benchmark_refs` is empty rather than guessed by host/name similarity. There is no
synthetic or bare `status`. Each `state_facts` item copies one allowlisted scalar and
retains the exact source plus JSON Pointer.

The v0 input-field allowlist is intentionally narrow:

| input | allowed state pointers |
|---|---|
| `benchmark/problems.json` problem row | `/role`, `/graded`, `/runner_status`, `/fixture_status`, `/dtype_status`, `/mechanical_check_status` when the field exists |
| `benchmark/lcm-capability-matrix.json` | root `#/status`, attached to every candidate row with that same source pointer |

The generator ignores all other co-located fields for registry state, including
`all_gates_pass`, `gate_verdicts`, snapshot fields and speed fields. It never infers,
combines or promotes state. An allowlist change requires a registry schema/version
change and review. No `consumer` field is invented until a consumer contract exists.

The operational runtime registry in `adapters/registry.py:20-116` remains separate:
it lazily constructs a named candidate for a concrete protocol and refuses fallback
or clobber. A catalogue view must not become that execution seam.

### 7.3 Why it is not a separate repository

All four conditions must hold before splitting:

1. an independent writer/curator exists;
2. independent consumers use a stable public API;
3. record lifecycle and release cadence differ from bench artifacts;
4. the split demonstrably reduces coupling rather than creating stale copies.

Until then the view is deterministic, read-only, regenerated in the bench repo and
discardable. It is never the source of truth.

Future split triggers are observable versions of those conditions: a second writer,
two non-bench consumers, a separately governed schema release, and measured release
friction that a separate lifecycle actually removes. Repository naming, packaging,
PyPI publication and ownership remain undecided.

## 8. Validation plan for a later implementation

These are acceptance criteria, not tests run by C-5:

1. schema meta-validation plus positive and semantic negative fixtures;
2. strict boundary negatives for framework arrays, custom arrays, wrong dtype/shape,
   unknown entries, reordered constants and incomplete native targets;
3. a QuSpin fake proving callable-only native exposure fails and the requested
   differentiation targets are actually reached;
4. a FiPy fake proving an opaque prepared object can hold a host graph without being
   serialized or inspected;
5. loader negatives for fallback, path traversal, expression evaluation, entry-point
   discovery and unexpected identity;
6. FD/oracle primitives tested only for raw byte/data output, with no tolerance or
   verdict;
7. dependency tests proving the core imports no host, candidate framework, bench,
   registry, scorer or custody module;
8. existing public task sanity and bench registry tests remain consumers, not
   rewritten implementations.

## 9. Custody-side sanitized projection needed

The prohibited-source inventory can be closed without exposing code or values. For
each of `ad-oracle-core/ad_oracle_core/*` and the five package public API roots, the
custody owner should provide one canonical JSON projection containing only:

```text
source_repo_role
source_commit
source_tree_or_manifest_sha256
public_file_locator
public_symbol_name
symbol_kind                 # protocol, schema, validator, loader, numerical primitive
host_independent_role       # one short controlled description
public_input_type_names[]
public_output_type_names[]
candidate_core_module       # protocol/schema/validation/oracle/loader/null
duplication_relation        # same/overlap/host-specific/out-of-scope
notes                       # no code, values, fixture, window or custody locator
```

Required properties:

- exact commit and projection digest;
- public symbol names only, no bodies or executable snippets;
- no hidden fixture, analytic truth, grading window, result, receipt or path that
  reveals protected custody layout;
- explicit `none` rows when a repository has no symbol in a module category;
- independent producer identity so the design reviewer can distinguish projection
  facts from this author's inference.

Until that projection exists, no one should claim that the five proposed modules
deduplicate the forbidden implementations, that migration is mechanically safe, or
that this inventory covers all six requested source families.

## 10. Decision and non-claims

Recommended v0 decision:

- proceed with the five-file **design boundary** only;
- keep the generic ADCT package/entry protocol as the core public surface;
- keep all 19 scientific bench Protocols in place;
- make schema records closed, raw and non-scoring;
- treat `oracle.py` as threshold-free observation utilities only;
- use one explicit installed-module loader, not a plugin framework;
- stage QuSpin + FiPy contract fixtures first after the custody projection and a
  separate implementation authorization;
- keep the registry as a deterministic bench-side view with two typed collections;
- do not create a registry repository now.

Non-claims:

- this document is not an accepted API, implementation plan authorization or package
  release decision;
- it does not establish compatibility with forbidden repositories;
- it does not prove five-host scientific coverage or AD utility;
- it does not define scoring, benchmark result, public release or custody policy;
- it does not accept any LCM candidate row or map it to a benchmark protocol;
- it does not authorize code migration, a new repository, `adct-grading`, or any
  change under `results/verified/`.
