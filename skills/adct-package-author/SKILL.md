---
name: adct-package-author
description: Author or independently review a complete-but-bounded scientific-software AD shadow-package task from public upstream interfaces. Use for interface inventory, PACKAGE_SCOPE freeze, public task-template instantiation, host smoke, task_ready review, or author/reviewer prompts; not for candidate implementation or private examiner construction.
---

# ADCT Package Author

Produce one reviewable task for one installable, host-specific AD shadow package.
Treat existing single-entry tasks and implementations as reusable bootstrap
evidence, never as package-completion evidence.

## Authority and safety boundary

Before authoring, read the live project authority, repository instructions, and
the current approved public task template. Record their commits or immutable
identities. If they conflict, stop at draft status and report the conflict.

Use only public upstream source/documentation, public fixtures, and explicitly
approved public project evidence. Do not read or copy task-instance evaluation
directories, reference shadow packages, core implementation worktrees, or
private examiner fixtures, references, thresholds, mutations, verified-result
payloads, or receipt payloads. Do not infer protected facts from filenames or
historical summaries.

This skill does not authorize repository or remote creation, commits, pushes,
external publication, or messages. It does not modify core or optimizer code and
does not introduce a registry, DSL, generator, plugin system, or platform.

## 1. Freeze the upstream universe

Pin the upstream package/runtime version and immutable public source identity.
Define the included public numerical modules, documented public methods, and any
stable scientific operations composed from them. State the exclusions and the
classification unit.

Before grouping, produce an exact version-bound ledger of public qualified
symbols and methods with their public source or documentation references. For a
large regular surface, a resolved pattern is acceptable only when its expansion
is materialized or otherwise deterministically reproducible at the pin; do not
leave unresolved globs or prose such as "all similar methods". Map every ledger
item to exactly one semantic group so the raw denominator can be reconstructed.

Use semantic interface groups rather than raw symbol counts. Group aliases,
storage forms, or solver backends only when they implement the same scientific
value map with the same differentiated variables, output topology, derivative
object, and smooth-domain policy.

Inventory every group in the declared universe. Give each group exactly one
disposition:

- `required_entry`
- `covered_by_entry`
- `non_differentiable`
- `redundant_variant`
- `deferred_with_reason`
- `research_gap`

Every group needs a concrete reviewable rationale, including required and
non-differentiable groups. Enumeration, documentation extraction, and closure
tools may find symbols and verify mappings; they must not choose scientific
entries, merge semantic groups, or approve exclusions. Those decisions require
human scientific judgment and independent review.

Completeness is 100% disposition of the declared public universe, not a target
entry count and not selection of representative capability families.

## 2. Define required scientific entries

Choose entries through scientific judgment; never generate them mechanically.
An entry is a stable differentiable scientific semantic contract and a
host-domain research-user API operation. It is not required to mirror one
upstream Python callable.

Allow and document these mappings when scientifically justified:

- one host interface to several entries when `wrt`, output topology, derivative
  object, branch policy, or smooth domain differs;
- several host interfaces to one composed scientific entry;
- several algorithmic or storage variants to one semantic entry;
- zero entries for discrete construction, metadata, validation, I/O, plotting,
  enumeration, or unsupported research gaps.

For each required entry freeze:

- stable entry/protocol ID and host-interface references;
- public shadow research API name and mapping kind;
- `wrt`, ordered other inputs, and discrete prepared constants;
- when one prepared input is derived from another, or both identify the same
  scientific object, treat their consistency as part of the entry domain.
  Freeze the canonical derivation plus tie/ambiguity policy and require
  pre-host rejection of individually legal but mutually inconsistent inputs;
  a permissive host call that trusts cached indices or labels does not make a
  mismatched pair scientifically valid;
- for multiple differentiated inputs, one public adapter `x` block layout with
  the exact block order, block names, lengths or shape-derived lengths, flattening
  order, offsets, and real/complex packing needed to reconstruct each target;
- input/output semantics, shapes, axes, packing, dtype, units, and ordering;
- the base adapter derivative: a Jacobian, or a gradient for scalar output, with
  one real framework-native connectivity probe for every differentiated target,
  including differentiated prepared constants;
- JVP, VJP, HVP, or Hessian only when a named public consumer or required
  scientific workflow needs that product; do not add them as completeness
  decoration;
- primary framework-native route and public host value cross-check route;
- valid domain, singular/degenerate/branch behavior, nonsmoothness policy, and
  invalid-input behavior;
- pre-frozen L3 state and its unique scientific scaling axis when applicable.

The research API should use host-domain terminology and framework-native values.
It need not be a whole-host drop-in replacement. The common `adshadow-v0`
adapter is a thin NumPy/Python-boundary route into that API, not a second
scientific implementation.

### Freeze how AD reaches the scientific operation

Use the existing `execution_route` record to make one explicit strategy decision
for every required entry:

- `traceable_reimplementation`: the shadow owns a framework-native primal and
  the pinned host is an independent value-replay authority;
- `custom_rule`: the pinned host API owns the primal and the companion attaches
  a framework rule, such as a ChainRulesCore `frule` or `rrule`;
- `implicit_adjoint`: the pinned host solve owns the converged primal while the
  companion differentiates the frozen residual/fixed-point system rather than
  unrolling implementation iterations;
- `hybrid`: named host-owned and shadow-owned stages are composed across an
  explicitly frozen conversion boundary.

For the selected strategy record the primal owner and call path, derivative
owner, installed host/companion dependencies, research-user invocation, parity
claim, and why the other strategies are not the v0 route. A package may use
different strategies for different entries. Do not default every host to a
JAX-style reimplementation, and do not call a replacement API a rule for the
original host API.

Match validation to the route. Reimplementations need host value replay plus
framework-native derivative checks. Custom rules must be exercised through the
actual host-facing call under the target AD system. Implicit adjoints need a
residual/adjoint identity, convergence-domain and failure policy, and an
explicit statement that discrete stopping decisions are not differentiated.
Hybrids need checks across every conversion boundary and evidence that the
reported derivative is not detached. Every route also needs at least one frozen
research consumer that calls the declared research API; optimizer termination
alone is not derivative or scientific validation.

If the host language cannot use the currently approved evaluator adapter,
complete the scope and route pilot but stop before `task_ready` with
`adapter_bridge_pending`. Do not replace a native rule-based design with a
different-language reimplementation merely to fit the existing adapter, and do
not invent a general cross-language platform in this skill.

## 3. Build and review `PACKAGE_SCOPE.json`

Create one machine-readable scope containing at least:

- schema/status, package ID, upstream identity, and public evidence boundary;
- included/excluded surfaces and semantic grouping/completeness/stop rules;
- the exact public symbol/method ledger and its total mapping into the full
  semantic-group disposition ledger;
- an ordered exact required-entry set and complete entry records;
- required typed L2 workflow records as described below;
- explicit deferrals, exclusions, and research gaps;
- disposition and coverage summaries, quality-gate policy, and nonclaims.

Mechanically check JSON parsing, duplicate IDs, exact equality between the
ordered required ID list and entry records, disposition-reference closure,
workflow-reference closure, allowed dispositions, and L3 state/axis rules. Ship
either the approved closed JSON Schema for the scope or a small strict validator
that rejects unknown fields, invalid enums, missing required fields, duplicate
IDs, and broken symbol/group/entry/workflow references. Do not create a schema
language, registry, or general validator framework.

An independent reviewer must compare the declared universe with the pinned
upstream source and documentation, challenge grouping and deferrals, and return
`ACCEPT` or `MUST_FIX`. Mechanical validity cannot prove inventory completeness.
Only an accepted scope may become `scope_frozen`.

### Required workflow record

Keep workflows as ordinary typed JSON records, not an execution DSL. Each
required workflow freezes:

- workflow ID and scientific purpose;
- shared scientific inputs and prepared constants used across its entries;
- selected outputs from each entry, with entry bindings and any necessary
  conversion or packing convention;
- the differentiated target propagated through the composition;
- the public research consumer; and
- pinned-host recomputation of the final scientific result.

Validate both directions: every workflow binding resolves to a required entry
and one of its declared outputs/inputs, and every entry/workflow relationship
claimed by an entry record resolves back to that workflow. A workflow mention
never substitutes for the direct L2 derivative subgate of an entry.

## 4. Instantiate the existing public task template

Reuse the approved public package-task template in place; do not duplicate it
inside this skill. Preserve its exact `adshadow-v0` base protocol, candidate-
neutral boundary, one official `final`, exactly three attempts, and the public
task/evaluator-defect non-consuming rule.

Add only package-level material demonstrated necessary by the frozen scope:

- the frozen `PACKAGE_SCOPE.json`;
- the framework-native research API and short scientific usage example;
- one fixture and public host smoke path for every required entry;
- package sanity requiring exact ordered equality among scope required entries,
  fixture entries, and `package.entries()`;
- the base adapter Jacobian or scalar-output gradient plus real native
  derivative connectivity for every declared differentiated target;
- positive consistency checks and at least one mismatched-but-individually-legal
  case that must be rejected before the host call for every derived or
  co-identifying prepared-input route;
- category-only package quality disclosure.

Public sanity is zero-scoring. It may check installation/import, exact entries,
API/adapter structure, shapes, dtypes, finite outputs, rejection paths, and
native derivative connectivity. It must not compare hidden references or expose
grading signals.

## 5. State public quality categories only

Describe, but do not implement, the external examiner:

- `G0`: installability, delivery boundary, exact entry set, research API, thin
  adapter, declarations, fixtures, and public sanity;
- `L1`: value and required derivative correctness for every required entry;
- `L2`: a direct derivative subgate for every entry plus frozen end-to-end
  science/consumer workflows and host recomputation;
- `L3`: only pre-frozen `required`, `feasibility_only`, or `not_applicable`
  obligations; never relabel after candidate failure. Freeze exactly one
  scientific scaling axis for `required` or `feasibility_only`, and no axis for
  `not_applicable`;
- `L4`: whole-package declarations, domains, units, routes, exclusions, and
  unsupported/deferred claims.

`package_built` is a non-compensating hard-gate verdict: every required G0/L1/L2
and applicable L3 obligation plus L4 must pass. Do not include examiner code,
fixtures, references, tolerances, windows, seeds, dimensions, timing targets,
mutation payloads, receipt payloads, or custody locators in the task or skill.
The public scope may name the L3 state and unique axis. Concrete size ladder,
resource cap, measurement protocol, and pass semantics are preregistered by the
external examiner and are not disclosed by this public skill.
Examiner implementation does not block `task_ready` or agent start, but its
independent calibration blocks official `final` and `package_built`.

## 6. Establish `task_ready`

Require all of the following before issuing an author prompt to a candidate:

1. installable pinned host/runtime environment and executable installation path;
2. independently accepted scope and explicit exclusions;
3. every required upstream quantity runs on a small, legal public smoke fixture;
4. public package sanity covers the exact required-entry set, value/Jacobian
   or scalar-gradient shape/dtype/finite behavior, and every native derivative
   target;
5. placeholder, syntax/JSON, leakage, and lock-consistency checks pass; review
   the diff only for the files explicitly created or modified by this authoring
   task, without scanning unrelated worktree content.

Report `task_ready` separately from candidate correctness, `package_built`, and
`research_validated`. Missing registry/journal completion, complete provenance,
core projection, or finished examiner implementation is not by itself a
`task_ready` blocker.

## 7. Produce separated task-author, candidate, and reviewer prompts

The task-author prompt must name allowed public inputs, exact write paths,
immutable authority, deliverables, checks, nonclaims, and forbidden sources. It
may ask the author to make scientific entry decisions, but those decisions stay
draft until independent scope review.

The candidate implementation prompt starts only from the frozen task. It must
require exact implementation of the frozen ordered entry set and workflow
bindings. The candidate may choose implementation techniques but must not add,
drop, merge, split, rename, reprioritize, or otherwise reselect scientific
entries or change a frozen implementation strategy. A discovered task defect is
reported through the task/evaluator-defect route; it is not repaired by silently
changing scope or moving the primal between host and shadow.

The reviewer prompt must provide the raw public scope/task artifacts and pinned
upstream boundary, not the author's intended verdict. Ask the reviewer to test
symbol-ledger completeness, semantic grouping, disposition rationale, entry
semantics, API/adapter relationship, bidirectional workflow bindings,
cross-reference closure, smoke coverage, leakage, and maturity claims. The
author cannot approve their own scope or task.

## Handoff

Report exact output paths and hashes, upstream/template identities, disposition
and required-entry counts, unresolved scientific questions, verification
commands/results, independent-review status, and explicit nonclaims. Preserve
draft status when any interface group is unclassified, a scientific choice
remains owner-dependent, cross-references fail, required host smoke is missing,
or independent review has not accepted the scope.
