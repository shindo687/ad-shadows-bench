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
- Reviews split into **self-checks** (fresh-context subagents run by the
  reviewee inside its own session; advisory) and **gates** (run by the
  Orchestrator; binding). The external judgment gate is Engineering Review;
  Scope Review is a Solver self-check unless a tripwire fires.
- Problem Reviewer, Registration Reviewer, and Editor are replaced by scripts.
- Public oracles are embargoed until Candidate freeze.
- Gate repair loops are capped.

## Authority split

Problem README.md is the product authority: mission, differentiation audit,
working checklist, and acceptance boundary for one software line. `problem.toml`
binds the Host, license, objective `constraints`, and narrow `non_goals`;
`REFERENCES.md` holds discovery pointers only and never workflows.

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
- **Self-check:** a fresh-context subagent running a reviewer skill, spawned by
  the reviewee with exact artifact paths only; advisory; report attached
  unedited. An in-context review is not a self-check.
- **Gate:** the same reviewer skill run by the Orchestrator; binding.
- **Oracle pool:** Candidate-independent oracles per Host capability family,
  built after `problem_ready`, instantiated against the support table after
  freeze and before any Candidate execution.
- **Adapter:** conversion and invocation glue that may only serialize data and
  call entries listed in the support table; it cannot compute domain results,
  repair output, wrap internals, or define the API.
- **Custody:** private Examiner state inaccessible to Candidate execution.
- **Tripwire:** a per-software-line escalation that turns a self-check into an
  external gate after evidence of scope gaming.

## Roles and scripts

| Role | Active skill | Authority boundary |
|---|---|---|
| Problem Author | `adct-problem-author` | instantiates the Problem; self-checks author-editable fields |
| Solver | `adct-solver` | audits, slices, freezes scope, implements, freezes the Candidate |
| Scope Reviewer | `adct-scope-reviewer` | Solver self-check by default; external gate only under the tripwire |
| Engineering Reviewer | `adct-engineering-reviewer` | Solver self-check before freeze; external gate and Candidate MR approver |
| Public Benchmark | `adct-public-benchmark` | Candidate-independent public oracles, embargoed until freeze; utility |
| Examiner | `adct-examiner` | hidden oracle pool and custody qualification |
| Orchestrator | `adct-release-orchestrator` | dispatches identities and routes states |

| Script | Replaces | Function |
|---|---|---|
| `tools/validate_open_ad_problem.py` | Problem Reviewer | template conformance; `problem_ready` on pass |
| registrar (`tools/registrar.py`, pending) | Registration Reviewer, Editor | joins receipts, clears defects, assembles the registration record, opens the registry MR |

Until the registrar script lands, the Orchestrator performs its checks manually
against the "Identity join" section below and records the result as a receipt.

## State flow

```text
Problem Author commit + validator pass -> problem_ready

problem_ready -> Solver audit + slice + scope self-check -> scope_frozen
problem_ready -> Public Benchmark oracle pool (embargoed)
problem_ready -> Examiner prepare_hidden_cases

scope_frozen -> implementation_mr_open -> engineering self-check -> candidate_frozen

candidate_frozen -> Engineering gate | Public Benchmark | Examiner qualify_candidate
Engineering gate -> engineering_accepted | must_fix | restart | insufficient_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged (+ merge-binding receipt)

engineering_accepted + public_correctness_pass + examiner_pass -> identity_join_pass
identity_join_pass + defect clearance + claims/license/provenance -> registry MR -> registered | rejected
```

Rules:

- `scope_frozen` is declared by the Solver after a clean `adct-scope-reviewer`
  self-check, with the report committed. Under the tripwire, an external gate
  `APPROVE` on that commit is required before implementation.
- A gate dispatch requires the attached self-check report; a submission without
  one is returned without dispatching a reviewer. Gate reviewers receive exact
  artifacts, never the reviewee's prompt or summary. The harness records
  self-check transcripts.
- Public Benchmark cases, baselines, and oracles are not published before
  `candidate_frozen`. After freeze, both Benchmark and Examiner instantiate
  cases against the support table before executing the Candidate.
- Each lane's receipt carries a coverage statement of support-table families
  checked and not checked. Registration claims are the support table minus rows
  with any failing evidence; coverage statements are recorded, not gating.
- Gate `MUST_FIX` / `MUST_REVISE` loops are capped at three rounds per gate;
  beyond that the Orchestrator routes to `RESTART` or a human decision.
  Self-check rounds are the reviewee's own budget.
- **Tripwire:** once an Engineering gate on a software line returns
  `INSUFFICIENT_SCOPE`, later `scope_frozen` commits on that line require an
  external Scope gate.
- After merge, verify that the reviewed tree and artifact digests are unchanged
  and emit a merge-binding receipt; a merge that changes executable bytes
  creates a new Candidate identity.
- Utility evidence is append-only and may finish before or after registration.
  Negative or absent utility does not block bounded correctness registration and
  cannot support a positive utility claim.

## Identity join and defect clearance

All joined receipts bind the same Problem, Candidate source/tree, artifact
bytes, and applicable environment/Adapter identities. Registration additionally
requires no open blocking Candidate defect and independently verifiable
resolution evidence for every closed blocker. Solver closure alone is not
verification. Only the verified successor can register a repaired defect. The
registration record carries the Problem commit, Candidate commit and artifact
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
after provisioning. A missing subagent capability during a required self-check
also routes to `BLOCKED_INPUT`; an in-context review must not be substituted.
`INSUFFICIENT_SCOPE` means the implemented scope is narrower than the frozen
audit, or the audit itself is insufficient against the Host, without
justification; it routes to Solver scope revision and arms the tripwire.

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
