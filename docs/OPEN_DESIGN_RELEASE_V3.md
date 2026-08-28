# ADCT Open-Design Release v3

Status: current governance for new research AD packages. v2
(`OPEN_DESIGN_RELEASE_V2.md`) is superseded and retained only to interpret its
exact historical releases; its role skills are archived byte-for-byte under
`archive/skills/*-open-design-v2/`.

This English document is normative. The Chinese companion is synchronized; if
they diverge, fix the translation.

## What changed from v2

- The Problem is instantiated from `templates/open-ad-problem-v1`: a
  byte-shared brief whose coverage denominator is a Host-derived differentiation
  audit, not an author-supplied user story. The Author fills only the Host pin,
  objective constraints, narrow non-goals, and discovery pointers.
- The Development Plan and `DEVELOPMENT.md` are replaced by `AUDIT.md` plus a
  vertical slice; the Candidate's claims live in a support table.
- Reviews split into **self-checks** (fresh independent contexts run as a
  subagent or separate reviewer session; advisory) and **gates** (run by the
  Orchestrator; binding). The external Candidate gate is Engineering Review;
  Scope Review is a Solver self-check unless a tripwire fires.
- Problem readiness combines deterministic v1 validation with a bounded Problem
  preflight performed by the Author; it is not an independent semantic review.
  The registrar prepares deterministic registry proposals; Registration Reviewer
  and Editor remain independent final roles.
- Public workflow discovery and correctness cases may be published before
  Candidate freeze; only Examiner truth remains hidden.
- Gate repair loops are capped.

## Authority split

Problem README.md is the product authority: mission, differentiation audit,
working checklist, and acceptance boundary for one software line. `problem.toml`
binds the Host, license, objective `constraints`, and narrow `non_goals`;
`REFERENCES.md` holds discovery pointers, including papers, research code, and
real-use workflows, but never freezes workflow specifications or acceptance cases.

After freeze, the Candidate's `AUDIT.md`, support table, README, formal
documentation, source, artifacts, tests, examples, and workflows bind the
implemented surface and its claims.

Role skills own process mechanics: exact inputs, actions, anchors, forbidden
actions, and outputs. They reference the exact Problem instead of copying its
requirements. This document owns cross-role state, identity joins,
concurrency, and routing.

## Terms

- **Host:** the pinned original research software.
- **Problem:** the accepted four-file product contract.
- **Candidate:** the installable AD package built by the Solver.
- **Candidate freeze:** exact source, artifacts, environment, documentation,
  tests, examples, and claims; changed bytes create a new identity.
- **Audit (`AUDIT.md`):** the Solver's Host-derived capability-family table;
  the coverage denominator against which scope is judged.
- **Support table:** the Candidate's per-capability claims (active inputs,
  derivative semantics, domain, precision, tolerance, evidence, route); the
  index every verification lane uses.
- **Self-check:** a reviewer skill run in a fresh independent context, either a
  subagent or separate reviewer session, with exact artifact paths only;
  advisory; report attached unedited. An in-context review is not a self-check.
- **Gate:** the same reviewer skill run by the Orchestrator; binding.
- **Oracle pool:** Candidate-independent oracles for included audit families and
  important boundaries, built after `scope_frozen`, instantiated against the
  support table after Candidate freeze and before Candidate execution.
- **Adapter:** conversion and invocation glue that may only serialize data and
  call entries listed in the support table; it cannot compute domain results,
  repair output, wrap internals, or define the API.
- **Custody:** private Examiner state inaccessible to Candidate execution.
- **Tripwire:** a per-software-line escalation that turns a self-check into an
  external gate after evidence of scope gaming.

## Roles and scripts

| Role | Active skill | Authority boundary |
|---|---|---|
| Problem Author | `adct-problem-author` | instantiates the Problem and preflights author-editable fields |
| Solver | `adct-solver` | audits, slices, freezes scope, implements, freezes the Candidate |
| Scope Reviewer | `adct-scope-reviewer` | Solver self-check by default; external gate only under the tripwire |
| Engineering Reviewer | `adct-engineering-reviewer` | optional Solver self-check; external gate and Candidate MR approver |
| Public Benchmark | `adct-public-benchmark` | publishable Candidate-independent workflows and scoped public correctness/utility evidence |
| Examiner | `adct-examiner` | hidden oracle pool and custody qualification |
| Orchestrator | `adct-release-orchestrator` | dispatches identities and routes states |
| Registration Reviewer | `adct-registration-reviewer` | independently checks identity join, coverage, defects, and public claim eligibility |
| Editor | `adct-editor` | makes the final exact registry MR decision |

| Script | Replaces | Function |
|---|---|---|
| `tools/validate_open_ad_problem.py` | deterministic Problem mechanics | exact v1 template conformance; bounded Author preflight remains a separate receipt |
| registrar (`tools/registrar.py`, not yet implemented) | deterministic registration mechanics | joins exact receipts and generates a registry proposal; grants no review verdict |

Until the registrar script lands, construction and qualification may reach
`identity_join_pass`, but registration stops there. The Orchestrator does not
improvise a proposal or replace Registration Reviewer or Editor.

## State flow

```text
Problem Author commit + expected-v1 validator pass + bounded Problem preflight PASS -> problem_ready

problem_ready -> Solver audit + slice + scope self-check -> scope_frozen
problem_ready -> Public workflow discovery (publishable)
problem_ready -> Examiner custody/tooling provision

scope_frozen -> implementation_mr_open -> optional engineering self-check -> candidate_frozen
scope_frozen -> Public Benchmark oracle pool
scope_frozen -> Examiner prepare_hidden_cases

candidate_frozen -> Engineering gate | Public Benchmark | Examiner qualify_candidate
Engineering gate -> engineering_accepted | must_fix | restart | insufficient_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged (+ merge-binding receipt)

engineering_accepted + public_correctness_pass + examiner_pass
+ independent coverage for every registered row -> identity_join_pass
identity_join_pass -> registrar proposal -> Registration Review
-> registration_review_accepted -> Editor -> registered | rejected
```

Rules:

- `scope_frozen` is declared by the Solver after a clean `adct-scope-reviewer`
  self-check, with the report committed. Under the tripwire, an external gate
  `APPROVE` on that commit is required before implementation.
- A scope self-check may run as a subagent or separate reviewer session. An
  engineering self-check is recommended, but its absence does not block an
  available binding Engineering gate. Reviewers receive exact artifacts, never
  the reviewee's prompt or summary.
- Public workflow discovery may be published after `problem_ready`; scoped public
  cases and oracles may be published after `scope_frozen`. Examiner inputs and
  truth remain private. After Candidate freeze, both lanes instantiate cases
  against the support table before execution.
- Each lane's receipt carries a coverage statement of support-table families
  checked and not checked. Every registered support-table row requires passing
  independent correctness coverage from Public Benchmark, Examiner, or both;
  failed rows are rejected and uncovered rows remain explicit nonclaims or
  exclusions.
- Gate `MUST_FIX` / `MUST_REVISE` loops are capped at three rounds per gate;
  beyond that the Orchestrator routes to `RESTART` or a human decision.
  Self-check rounds are the reviewee's own budget.
- **Tripwire:** once an Engineering gate on a software line returns canonical
  `INSUFFICIENT_SCOPE`, later `scope_frozen` commits on that line require an
  external Scope gate. At receipt intake, normalize the legacy alias
  `INSUFFICIENT_RESEARCH_SCOPE` to `INSUFFICIENT_SCOPE`; both arm the same
  tripwire, and new role outputs use only the canonical spelling.
- A pre-freeze scope-to-delivery reconciliation that changes the audit, route,
  included delivery, or real-workflow commitment creates a successor `scope_frozen`
  identity. Refresh affected public/hidden pools; when the tripwire is armed,
  the external Scope gate must approve that identity before affected
  implementation resumes.
- Successor Scope Review is delta-aware: its inputs include the predecessor and
  successor `scope_frozen` identities and exact diff. The reviewer scans the
  whole successor audit, rechecks changed rows and affected adjacent families,
  and reuses an unchanged row only when its content and evidence identities are
  unchanged. Unclear or product-spine-wide impact upgrades to a full review.
  The receipt records `reviewed_changed`, `checked_adjacent`,
  `reused_unchanged`, and `not_checked`; no new delta schema is required.
- A Scope review checks the sourced workflow against state size, parameter
  dimension, time or iteration depth, required derivative product, and how time
  and memory costs grow with scale. A scaled-down slice or one representative
  dimension does not establish the others. If the Candidate reimplements a main
  numerical kernel, its audit records clearly feasible Host assets or hybrid
  routes not reused and any loss of semantics, scale capability, or ecosystem
  compatibility, or states that no such loss was identified. This adds no artifact, schema, role, framework
  mandate, or preferred route.
- After merge, verify that the reviewed tree and artifact digests are unchanged
  and emit a merge-binding receipt; a merge that changes executable bytes
  creates a new Candidate identity.
- Utility evidence is append-only and may finish before or after registration.
  Negative or absent utility does not block bounded correctness registration and
  cannot support a positive utility claim.

## Identity join and defect clearance

All joined receipts bind the same Problem, scope, Candidate source/tree, artifact
bytes, and applicable environment/Adapter identities. Registration additionally
requires no open blocking Candidate defect and independently verifiable
resolution evidence for every closed blocker. Every registered support-table row
also needs passing independent correctness coverage; uncovered rows remain
nonclaims or exclusions. Solver closure alone is not verification. Only the
verified successor can register a repaired defect. The registration record
carries the Problem commit, Candidate commit and artifact
digests, environment digest, supported claims, exclusions and nonclaims, each
lane's coverage statement and receipt digest, and license/provenance.

## Failure routing

- Problem mission or Host defect -> Problem Author and a new Problem identity.
- Candidate/API/artifact defect -> Solver successor and fresh affected
  Candidate-bound evidence.
- Public case/Adapter/oracle defect -> Public Benchmark; preserve Candidate and
  unrelated receipts.
- Hidden case/Adapter/oracle/runner defect -> Examiner; preserve Candidate and
  public evidence.
- Environment failure -> blocked lane, not a Candidate correctness verdict.
- Unsupported claim -> narrow and rebind the claim when executable identities
  are unchanged.

Never restart unaffected lanes. Oracle pools and hidden case definitions
survive Candidate repair. A changed Problem mission or Host pin invalidates
dependent preparation.

Missing or unverifiable required public inputs route to `BLOCKED_INPUT` without
a verdict. An authorized Engineering review environment that cannot run a
required runtime or artifact routes to `BLOCKED_REVIEW_ENVIRONMENT`; it does not
derive `engineering_accepted`, and the same frozen Candidate may be redispatched
after provisioning. A required fresh scope check may use a subagent or separate
reviewer session; only the absence of any fresh independent context routes it to
`BLOCKED_INPUT`. The bounded Problem preflight is performed by the Author and
does not require independent context. An unavailable engineering self-check does not
block an otherwise available binding Engineering gate, and an in-context review
must not be substituted.
`INSUFFICIENT_SCOPE` means the implemented scope is narrower than the frozen
audit, or the audit itself is insufficient against the Host, without
justification; it routes to Solver scope revision and arms the tripwire. Older
receipts may spell this `INSUFFICIENT_RESEARCH_SCOPE`; intake normalizes that
alias without changing the verdict meaning or reviewed identity.

## Existing Candidates

An existing Candidate receives no fabricated retrospective audit. Before
registration, Engineering Review records a lightweight capability and
product-direction judgment from actual bytes and the latest exact Problem.
Local defects use a successor; a clean restart is reserved for a foundational
product mismatch that would otherwise require an opaque rewrite. Preserve all
historical identities and Candidate-independent evidence.

## Archived skills

All superseded role and pipeline skills live under `archive/skills/`. They are
not active dispatch targets and remain available only to interpret exact
historical authorities. Never fall back to an archived skill because a current
input is missing.
