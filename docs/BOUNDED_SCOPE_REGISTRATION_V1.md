# Bounded-Scope Registration v1

Document role: normative additive release contract

Status: proposed v1. This document does not record review acceptance or
register a package.

## 1. Purpose and boundary

Bounded-Scope Registration v1 permits one release to cover a declared subset of
a pinned host package. It is additive: it does not replace, weaken, migrate, or
reinterpret route-open v0.4, route-open v1.0, full-package qualification, or the
existing web benchmark. The two bounded skills are self-contained and do not
reuse the mutable state of those strict paths.

The unit of claim is the frozen subset. A release is registerable only when
every exported AD interface in that subset is enumerated, correct, and
independently verified. Interfaces outside the subset carry no claim. A record
must state `full_host_coverage_claimed=false`.

The official register is open-ended. The currently planned 20-package public
campaign is contextual and non-normative: it sets no register quota, ordinal,
or maximum and contributes no core registration field.

The machine contract is
[`release-scope-registration-v1.schema.json`](../templates/bounded-scope-registration-v1/release-scope-registration-v1.schema.json).
[`RELEASE_SCOPE.json`](../templates/bounded-scope-registration-v1/RELEASE_SCOPE.json)
and [`PUBLIC_RECEIPTS.json`](../templates/bounded-scope-registration-v1/PUBLIC_RECEIPTS.json)
contain fictional example data, not registration evidence.

## 2. Scope selection and freeze

`scope_definition_source_identity` names a candidate-independent per-package
Lean Problem Repo with `authority_role=candidate_independent_problem_repo`. It is
never the Candidate repository or a benchmark result branch. Its commit/tree and
declared-scope digest are the public problem authority.

Every registered repository identity uses one canonical HTTPS repository URI:
lowercase scheme and host; no userinfo, query, or fragment; explicit ports
(including `:443`) are rejected; paths have no repeated slash, trailing slash,
dot segments, or percent-encoded aliases; and the repository path must end in
`.git`. Path names otherwise remain flexible and case-preserving. The validator
rejects noncanonical spellings before comparing canonical identities. It uses no
network lookup.

Scope selection does not come from a workflow pool alone. It combines a bounded
host API and scientific-semantic audit; independent value, derivative, domain,
and output-topology oracles; implementation-feasibility prototypes; scientific
value and use-case seeds; and any existing workflows that are already available.
Existing workflows are optional at this stage.

The objective is not a workflow-minimal interface set, and there is no fixed
interface count. An evidence-budgeted eligibility preflight gives every
relevant public numerical interface family an inventory and host-value first
pass, then includes all interfaces that pass: host public numerical capability;
a continuous WRT; complete value, derivative, domain, and topology semantics;
executable value behavior; an independent oracle; a feasible AD route; and a
scientific use or direct-capability seed.

The budget bounds investigation, not eligibility or scientific value. Budget
exhaustion alone records an unresolved item as `deferred` or
`feasibility_unknown`, never `out_of_scope`; only affirmative semantic or
scientific evidence supports `out_of_scope`. A later scope version may promote
deferred items. Both dispositions need concise reasons. This is no maximal
coverage proof.

Before Candidate construction, a fresh read-only scope Reviewer assesses
**scientific scope adequacy**. The Reviewer reconstructs a bounded host-wide
denominator from the pinned official source, documentation, and runtime
inventory; identifies the primary scientific capability families; challenges
high-impact continuous families left deferred; and checks that aliases and
facades do not inflate the included capability count. A high-impact deferral
needs direct evidence, a bounded feasibility prototype, or a concrete revisit
trigger. If a core feasible family is omitted, the verdict is `MUST_EXPAND`; an
incorrect semantic or evidence binding is `MUST_FIX`. `ACCEPT` requires neither
a fixed interface count nor a fixed coverage ratio and remains no maximal
coverage proof. This review adds no schema, receipt type, or new pipeline role;
it is the fresh review inside the scope-authoring loop.

Exploration and prototypes happen before scope freeze. They may screen public
interfaces, routes, workflows, and likely performance, but they are not release
artifacts and cannot establish registration.

Scope freeze binds:

- the exact host repository, commit, tree, package version, and included public
  modules or namespaces;
- the exact scope-definition source repository, commit, and tree;
- an explicit subset boundary rule;
- the complete inventory and value, derivative, domain, output-topology, and
  scientific-consumption semantics of every exported AD interface in the subset;
- lightweight workflow, use-case, or direct-capability consumption seed
  references for every interface;
- evidence references for the host audit, independent oracle/domain/topology
  plan, and feasibility prototypes;
- the SHA-256 of the UTF-8 RFC 8785 JSON-canonicalized `declared_scope` object;
  and
- when one exists, the optional upstream strict Task identity.

The orchestrator materializes these fields as a schema-valid `scope_frozen`
`RELEASE_SCOPE` projection. Later successor records may append downstream
evidence, but `declared_scope`, its digest, and the scope-definition source must
remain unchanged. RELEASE_SCOPE itself is the lean frozen Task for a package
without an upstream full ADCT Task. A `scope_frozen` projection containing
Candidate or later-stage evidence is invalid. It does not require ten executable
workflows. workflow_pool_identity is forbidden at `scope_frozen` and required
only in the final registered record.

Public re-exports count. Each exported interface has a stable interface ID,
qualified public name, derivative product, and scientific purpose. Adding,
removing, or semantically changing an interface in the subset invalidates the
freeze and returns the lane to exploration. This contract requires neither an
exhaustive host universe outside the subset nor maximal host coverage.

Every interface also carries its own API/semantic evidence reference and an
independent oracle reference. Its consumption-seed references must resolve to at
least one use case or direct capability case. Workflow seeds may supplement that
evidence but cannot define interface semantics alone.

## 3. Collaborator contribution

Workflow collaborators may start before final scope using pinned host callables
and capability seeds without release interface IDs. Workflow discovery is not
blocked by Problem Repo completion. After scope freeze, the orchestrator maps
accepted workflow records to exported interface IDs before pool freeze. The
final benchmark pool binds the frozen scope through `release_tuple_sha256`.

Discovery starts with official examples and documentation, then direct papers
and author code. When that coverage is sparse and `bohrium-lkm` is available,
it is a noncanonical discovery source.
Every retained workflow still requires a direct paper or official source and a
minimal public host runtime probe. If LKM is unavailable or returns no result,
the contributor records that status and continues with direct public search;
neither scope nor Candidate work is blocked. There is no query quota, and this
contract introduces no new workflow schema or DSL.

A workflow collaborator hands the orchestrator one candidate-independent entry
containing a workflow ID, pinned scientific model, AD product, no-AD method,
scientific-equivalence gate, parameter domain, paired-run policy, and provenance.
The collaborator must not inspect Candidate source, artifacts, outputs, or
protected Examiner material. The orchestrator may accept, request a bounded
repair, or reject the entry; accepted entries freeze with the workflow pool.
Contributors do not freeze scope, accept engineering, examine correctness, or
register releases.

After scope freeze, Candidate construction and collaborator workflow authoring
run as parallel lanes. Candidate construction may start immediately from the
frozen interface semantics. Collaborators continue building independent
same-model AD/no-AD workflows. The orchestrator freezes the candidate-independent
workflow pool only after at least ten runnable workflows exist and before paired
benchmark execution.

The Problem Repo and workflow-pool source must use distinct canonical
repository identities before any Candidate timing. Moving accepted workflow
bytes into a dedicated pool repository creates a new pool identity and requires
fresh pool review; it does not authorize reusing a failed release tuple.

Workflow pool changes do not invalidate scope when exported interface semantics
remain unchanged. A workflow that reveals a needed interface or semantic change
returns the scope lane to exploration and invalidates downstream Candidate
evidence.

## 4. Roles and handoffs

| Contributor | Responsibility | Handoff |
|-|-|-|
| Release orchestrator | Audit and freeze scope; coordinate parallel Candidate and workflow lanes; freeze the later independent pool; run public CI and paired benchmarks | Exact scope-definition source, optional upstream Task, candidate/artifact, CI, pool, runner, and benchmark identities |
| Fresh Engineering Reviewer | Rebuild and independently review the exact final artifact and public evidence | Accepted or rejected engineering receipt; no Candidate edits |
| Lean Examiner | In protected CI, calibrate and verify every frozen interface using held-out cases | Private receipt plus sanitized public receipt; no hidden truth to the Candidate author |
| Editor | Verify identity and interface-set equality and decide `register` or `reject` | Decision bound to the exact evidence tuple |
| Register maintainer | Append only an Editor-accepted record | Immutable registration ID and receipt digest |

The Candidate author must not access protected tests, held-out cases, expected
values, thresholds, calibration controls, mutants, private receipts, or
controller logs. The protected runner compares results outside the Candidate
process.

## 5. Fail-closed lifecycle

The Candidate and workflow branches are parallel lanes. Only these forward
transitions are valid:

| From | Required event | To |
|-|-|-|
| `exploring` | Interface semantics, selection evidence, and lightweight consumption seeds are complete; exact scope-definition source freezes | `scope_frozen` |
| `scope_frozen` | One final Candidate artifact freezes | `candidate_artifact_frozen` |
| `scope_frozen` | Independent collaborators continue authoring runnable paired workflows | `workflow_authoring` |
| `candidate_artifact_frozen` | Public CI passes the exact artifact | `public_ci_passed` |
| `workflow_authoring` | At least ten runnable workflows freeze under one exact pool identity | `workflow_pool_frozen` |
| `public_ci_passed` + `workflow_pool_frozen` | Dedicated runner passes every paired workflow gate | `benchmark_passed` |
| `benchmark_passed` | Fresh Engineering Reviewer accepts exact source, artifact, CI, and benchmark evidence | `engineering_review_passed` |
| `engineering_review_passed` | Protected-CI Lean Examiner passes calibration and every interface | `protected_examiner_passed` |
| `protected_examiner_passed` | Editor verifies all identities and bounded nonclaims | `editor_accepted` |
| `editor_accepted` | Register maintainer appends the accepted record | `registered` |

No step may be skipped or inferred from a later step. Missing evidence, a
non-pass verdict, identity mismatch, interface-set mismatch, or unreadable exact
artifact leaves the release unregistered.

A Candidate change creates a new candidate/artifact identity and requires fresh
public CI, paired benchmark, Engineering Review, protected examination, and
Editor decision. A scope-definition source, optional upstream Task, or exported
interface semantic change returns to `exploring`. A workflow-only pool change
restarts the workflow/benchmark lane without invalidating scope or a semantically
unchanged Candidate.
An Examiner defect requires a new Examiner identity and calibration; a benchmark
defect requires a new benchmark identity. Failed or partial evidence is never
repaired in place or converted to pass by changing expected results.

## 6. Public CI and fresh Engineering Review

After scope freeze, the orchestrator builds and optimizes one final Candidate
artifact. Public CI tests install, import, declared surface, public correctness,
and packaging on those exact bytes. Self-tests and public CI are diagnostic,
not independent acceptance.

After public CI and the paired benchmark close, a fresh Engineering Reviewer
receives the frozen scope-definition source, optional upstream Task, Candidate
source, exact artifact, public-CI receipt, workflow pool, and benchmark receipt,
but not Candidate reasoning. The Reviewer independently rebuilds shipped forms,
rehashes the durable artifact, checks scope fidelity and benchmark fairness, and
emits a closed receipt. The orchestrator cannot grant engineering acceptance.

## 7. Protected Lean Examiner

The Lean Examiner consumes only the exact engineering-accepted tuple. For every
exported AD interface, its protected inventory must equal the frozen inventory
and include held-out cases for:

- value correctness;
- the declared derivative product;
- output topology: type, dtype, shape, structure, and finiteness;
- valid and invalid domain behavior;
- the built artifact and public import/call path; and
- at least one scientific consumption case: a full workflow or direct capability
  case consuming the interface.

Every check must pass. Representative sampling cannot stand in for an exported
interface. Correctness stays in the Examiner; timing cannot compensate for a
correctness failure.

Before the real Candidate runs, the same protected Examiner identity completes
Candidate-free calibration: one correct control is accepted, one NOP/no-AD
control is rejected, and exactly three targeted mutants are each rejected. The
mutants target risks in the frozen subset; they are not an exhaustive mutation
campaign. The Examiner emits a private receipt and a sanitized public receipt.

## 8. Current public campaign benchmark

Performance runs on a dedicated paired runner, separate from the protected
correctness Examiner. The current campaign plans to study 20 packages, but that
number is descriptive metadata, not a registration limit. For admission to the
current public campaign, each bounded release supplies at least ten distinct
scientific workflows. Every workflow compares AD and no-AD arms with the same
pinned host model, physical
coordinates, scientific product, initial state, stopping rule, and machine.
Scientific equivalence is gated independently. Each workflow binds a minimal
measurement policy with at least seven warmed paired repetitions and median
aggregation. Registered evidence contains inline ordered paired samples; digest-
only raw timing evidence is insufficient. Every pair is normatively
`[ad_seconds, no_ad_seconds]`, matching the machine `pair_order` value
`["ad_seconds", "no_ad_seconds"]`. All values are positive and finite. The
medians and speedup are recomputable from the inline samples; the declared
repetition count must equal the sample count.

For every workflow, strict `speedup = no_ad_time / ad_time > 1`. A median across
workflows above one cannot rescue an individual workflow at or below one. The
receipt binds exact scope-definition source, optional upstream Task, candidate
artifact, pool, runner commit/tree, environment, and machine. This gate applies
only to this bounded public campaign; it does not alter existing AD-BENCH or
web-benchmark scoring.

## 9. Strict semantic verification and tuple binding

JSON Schema validation is necessary but not sufficient. Editor/register runs
[`tools/verify_bounded_scope_registration_v1.py`](../tools/verify_bounded_scope_registration_v1.py)
on the exact record and a materialized public receipt manifest. The tool always
loads the repository canonical schema; callers cannot supply a permissive schema
override. It strictly parses the record, manifest, and canonical schema, rejects
duplicate JSON keys and non-finite constants, and then checks the semantic
cross-field invariants.

The validator recomputes the declared-scope digest; rejects duplicate interface,
consumption-seed, workflow, Examiner-interface, and mutant IDs; requires exact
declared/Examiner interface-set equality; checks per-interface independent
semantic evidence and a non-workflow-only scientific consumption case;
recomputes sample counts, medians, and speedups. Private and sanitized Examiner
receipt digests must differ.

Two canonical tuples bind downstream evidence:

- `candidate_tuple_sha256` is the SHA-256 of the canonical object containing
  `scope_definition_source_identity`, optional `upstream_task_identity`, and
  `candidate_identity` (including the exact artifact);
- `release_tuple_sha256` is the SHA-256 of the canonical object containing
  `candidate_tuple_sha256` and `workflow_pool_identity`.

Public CI binds `candidate_tuple_sha256`. Benchmark, Engineering Review,
Examiner, and Editor receipts each bind `release_tuple_sha256`. Tuple fields are
forbidden at `scope_frozen`; they become mandatory in a registered record. Any
mismatch fails closed.

Registered validation rehashes five materialized public receipts: public CI,
benchmark, Engineering Review, sanitized Examiner, and Editor/register. Each
digest is over the envelope's canonical JSON bytes. Each envelope must match
its recorded digest, exact tuple binding, and required
pass/accept/register conclusion. The sanitized receipt binds its private digest
and the exact Examiner authority. The private Examiner receipt remains
digest-only and is not placed in the public manifest. This materialization does
not create multi-seal custody.

## 10. Registration record and nonclaims

The final `RELEASE_SCOPE.json` binds exact scope-definition source, optional
upstream Task, Candidate artifact, public CI, collaborator pool, benchmark,
Engineering Review, Examiner, and Editor/register identities. The Editor
recomputes identity equality, interface-set equality, workflow-ID uniqueness,
medians, speedup ratios, canonical tuples, and every downstream binding rather
than trusting prose. A schema-only pass cannot authorize registration.

Registration means only that the declared subset of that exact release
satisfied this contract. It makes no full-host, maximal-coverage, other-version,
other-platform, research-generality, or speed-extrapolation claim.

Bounded registration needs no official-attempt ledger, multi-seal custody
protocol, exhaustive host universe, maximal-coverage proof, or Docker
attestation chain. A Docker digest or environment lock may be recorded for
reproducibility; neither substitutes for exact artifact identity, independent
protected correctness, or paired benchmark evidence. Editor/register is a
state transition and script responsibility, not a third skill in this slice.
