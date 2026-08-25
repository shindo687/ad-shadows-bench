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
contains fictional example data, not registration evidence.

## 2. Candidate-independent workflow pool and scope freeze

The release orchestrator starts from a candidate-independent collaborator
workflow and benchmark pool: scientific workflows, same-model no-AD arms,
fairness rules, and expected scientific products are authored without access to
the Candidate implementation or its observed outputs. When fewer than ten
eligible workflows exist, a separate workflow author expands the pool before
scope freeze.

Exploration and prototypes happen before scope freeze. They may screen public
interfaces, routes, workflows, and likely performance, but they are not release
artifacts and cannot establish registration. The pool may inform scope choice;
it must not be retrofitted to a Candidate result.

Scope freeze binds:

- the exact host repository, commit, tree, package version, and included public
  modules or namespaces;
- the exact scope-definition source repository, commit, and tree;
- the exact candidate-independent workflow-pool repository, commit, and tree;
- an explicit subset boundary rule;
- the complete inventory of exported AD interfaces in the subset;
- the SHA-256 of the UTF-8 RFC 8785 JSON-canonicalized `declared_scope` object;
  and
- when one exists, the optional upstream strict Task identity.

The orchestrator materializes these fields as a schema-valid `scope_frozen`
`RELEASE_SCOPE` projection. Later successor records may append downstream
evidence, but `declared_scope`, its digest, and the scope-definition source must
remain unchanged. RELEASE_SCOPE itself is the lean frozen Task for a package
without an upstream full ADCT Task. A `scope_frozen` projection containing
Candidate or later-stage evidence is invalid.

Public re-exports count. Each exported interface has a stable interface ID,
qualified public name, derivative product, and scientific purpose. Adding,
removing, or semantically changing an interface in the subset invalidates the
freeze and returns the lane to exploration. This contract requires neither an
exhaustive host universe outside the subset nor maximal host coverage.

## 3. Collaborator contribution

A workflow collaborator hands the orchestrator one candidate-independent entry
containing a workflow ID, pinned scientific model, AD product, no-AD method,
scientific-equivalence gate, parameter domain, paired-run policy, and provenance.
The collaborator must not inspect Candidate source, artifacts, outputs, or
protected Examiner material. The orchestrator may accept, request a bounded
repair, or reject the entry; accepted entries freeze with the workflow pool.
Contributors do not freeze scope, accept engineering, examine correctness, or
register releases.

## 4. Roles and handoffs

| Contributor | Responsibility | Handoff |
|-|-|-|
| Release orchestrator | Curate the independent pool; explore/prototype; freeze scope; build and optimize one final Candidate artifact; run public CI and paired benchmarks | Exact scope-definition source, optional upstream Task, candidate/artifact, CI, pool, runner, and benchmark identities |
| Fresh Engineering Reviewer | Rebuild and independently review the exact final artifact and public evidence | Accepted or rejected engineering receipt; no Candidate edits |
| Lean Examiner | In protected CI, calibrate and verify every frozen interface using held-out cases | Private receipt plus sanitized public receipt; no hidden truth to the Candidate author |
| Editor | Verify identity and interface-set equality and decide `register` or `reject` | Decision bound to the exact evidence tuple |
| Register maintainer | Append only an Editor-accepted record | Immutable registration ID and receipt digest |

The Candidate author must not access protected tests, held-out cases, expected
values, thresholds, calibration controls, mutants, private receipts, or
controller logs. The protected runner compares results outside the Candidate
process.

## 5. Fail-closed lifecycle

Only these forward transitions are valid:

| From | Required event | To |
|-|-|-|
| `exploring` | Independent workflow pool and interface inventory are sufficient; exact scope-definition source freezes | `scope_frozen` |
| `scope_frozen` | One final Candidate artifact freezes | `candidate_artifact_frozen` |
| `candidate_artifact_frozen` | Public CI passes the exact artifact | `public_ci_passed` |
| `public_ci_passed` | Dedicated runner passes every paired workflow gate | `benchmark_passed` |
| `benchmark_passed` | Fresh Engineering Reviewer accepts exact source, artifact, CI, and benchmark evidence | `engineering_review_passed` |
| `engineering_review_passed` | Protected-CI Lean Examiner passes calibration and every interface | `protected_examiner_passed` |
| `protected_examiner_passed` | Editor verifies all identities and bounded nonclaims | `editor_accepted` |
| `editor_accepted` | Register maintainer appends the accepted record | `registered` |

No step may be skipped or inferred from a later step. Missing evidence, a
non-pass verdict, identity mismatch, interface-set mismatch, or unreadable exact
artifact leaves the release unregistered.

A Candidate change creates a new candidate/artifact identity and requires fresh
public CI, paired benchmark, Engineering Review, protected examination, and
Editor decision. A scope-definition source, optional upstream Task, or frozen
pool change returns to `exploring`.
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
- at least one real scientific workflow consuming the interface.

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
aggregation. It includes either the positive paired samples or a raw-sample
receipt SHA-256. When a digest is used, the Editor retrieves and rehashes that
receipt. The medians and speedup are recomputable from the bound samples; the
declared repetition count must equal the sample count.

For every workflow, strict `speedup = no_ad_time / ad_time > 1`. A median across
workflows above one cannot rescue an individual workflow at or below one. The
receipt binds exact scope-definition source, optional upstream Task, candidate
artifact, pool, runner commit/tree, environment, and machine. This gate applies
only to this bounded public campaign; it does not alter existing AD-BENCH or
web-benchmark scoring.

## 9. Registration record and nonclaims

The final `RELEASE_SCOPE.json` binds exact scope-definition source, optional
upstream Task, Candidate artifact, public CI, collaborator pool, benchmark,
Engineering Review, Examiner, and Editor/register identities. The Editor
recomputes identity equality, interface-set equality, workflow-ID uniqueness,
medians, and speedup ratios rather than trusting prose.

Registration means only that the declared subset of that exact release
satisfied this contract. It makes no full-host, maximal-coverage, other-version,
other-platform, research-generality, or speed-extrapolation claim.

Bounded registration needs no official-attempt ledger, multi-seal custody
protocol, exhaustive host universe, maximal-coverage proof, or Docker
attestation chain. A Docker digest or environment lock may be recorded for
reproducibility; neither substitutes for exact artifact identity, independent
protected correctness, or paired benchmark evidence. Editor/register is a
state transition and script responsibility, not a third skill in this slice.
