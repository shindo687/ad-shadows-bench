# ADCT Open-Design Release

Status: superseded by `OPEN_DESIGN_RELEASE_V3.md` on 2026-08-28. Retained only
to interpret releases bound to this exact document and the
`archive/skills/*-open-design-v2/` role skills. Historical v1, v1.1, and v2
skill authorities remain valid only for their exact releases under
`archive/skills/`.

This English document is normative. The Chinese companion is synchronized; if
they diverge, fix the translation.

## Authority split

Problem README.md is the product authority. It defines mission, users, product
principles, delivery requirements, acceptance boundaries, and non-goals for one
software line. `problem.toml` binds the Host and license; `REFERENCES.md` holds
discovery evidence and workflow seeds.

The Candidate's README, DEVELOPMENT, source, artifacts, tests, and examples bind
the actual implemented surface after freeze. A Development Plan is reviewable
intent, not an immutable API contract or acceptance evidence.

The role skills own process mechanics: required input identities, allowed and
forbidden actions, outputs, verdicts, nonclaims, and invalidation. They reference
the exact Problem instead of copying its product requirements. This document
owns only cross-role state, identity joins, concurrency, and routing.

## Terms

- **Host:** the pinned original research software.
- **Problem:** the accepted four-file product contract.
- **Candidate:** the installable AD package built by the Solver.
- **Candidate freeze:** exact source, artifact, environment, documentation,
  tests, examples, and claims; changed bytes create a new identity.
- **Adapter:** conversion and invocation glue only; it cannot compute domain
  results, repair output, or define the Candidate API.
- **Independent oracle:** expected truth derived without Candidate output.
- **Custody:** private Examiner state inaccessible to Candidate execution.

## Current role skills

| Role | Active skill | Authority boundary |
|---|---|---|
| Problem Author | `adct-problem-author` | authors the Problem product contract |
| Problem Reviewer | `adct-problem-reviewer` | accepts or returns the exact Problem |
| Solver | `adct-solver` | proposes and implements the Candidate |
| Development Reviewer | `adct-development-reviewer` | reviews the plan before implementation |
| Engineering Reviewer | `adct-engineering-reviewer` | reviews exact frozen public bytes |
| Public Benchmark | `adct-public-benchmark` | owns public correctness and utility evidence |
| Examiner | `adct-examiner` | owns hidden cases and custody qualification |
| Registration Reviewer | `adct-registration-reviewer` | binds eligibility and public claims |
| Editor | `adct-editor` | appends the exact authorized registry record |
| Orchestrator | `adct-release-orchestrator` | dispatches identities and routes states |

Each role runs independently at the point it acts. A role may read the public
outputs required by its skill; it never inherits another role's private
reasoning or authority.

## Repositories

Use stable repositories:

- `<software>-ad-problem` for the Problem;
- `<software>-ad-package` for one package product.

Do not encode workflow generations or provisional states such as `-v1`, `-v2`,
`-bootstrap`, or `-research-vN` in new canonical names. A materially different
coexisting product may use a descriptive product qualifier, not a pipeline
version. Package semantic versions and installed/imported names remain
Solver-owned.

## State flow

```text
Problem Author -> Problem Reviewer -> problem_ready
problem_ready -> Development Plan MR -> Development Reviewer APPROVE
exact approved plan MR merged -> design_approved
design_approved -> implementation_mr_open -> candidate_frozen

candidate_frozen -> Engineering Review
candidate_frozen -> Public Benchmark
candidate_frozen -> Examiner qualification

candidate_frozen -> engineering_accepted | must_fix | restart
candidate_frozen -> insufficient_research_scope
engineering_accepted + candidate_ci_pass -> implementation_mr_merged

engineering_accepted + public_correctness_pass + examiner_pass
  -> identity_join_pass

identity_join_pass + candidate_defect_clearance_pass
  + claims_license_provenance_pass
  -> Registration Review -> Editor -> registered | rejected
```

Candidate-independent public workflows and Examiner preparation may start after
`problem_ready`. Engineering Review, Candidate-bound Public Benchmark, and
Examiner qualification run independently after freeze. Candidate merge is
governed by Engineering Review and public Candidate CI; the Fresh Engineering
Reviewer is the Candidate MR approver. Benchmark and Examiner qualification
govern registration, not Candidate MR approval.

Development Reviewer `APPROVE` is a closed review verdict, not itself
`design_approved`; the Orchestrator or repository maintainer merges the exact
reviewed Plan MR, and that merge creates `design_approved`. The Development
Reviewer does not perform the merge and has no later Candidate authority.

After merge, verify that the reviewed Candidate tree and artifact digests are
unchanged and emit a lightweight merge-binding receipt. A merge that changes
executable bytes creates a new Candidate identity and requires fresh review.

Utility evidence is append-only and may finish before or after registration.
Negative or absent utility does not block bounded correctness registration and
cannot support a positive utility claim.

## Identity join and defect clearance

All joined receipts bind the same Problem, Candidate source/tree, artifact
bytes, and applicable environment/Adapter identities. Registration additionally
requires no open blocking Candidate defect and independently verifiable
resolution evidence for every closed blocker. Solver closure alone is not
verification. Only the verified successor can register a repaired defect.

## Failure routing

- Problem mission or Host defect -> Problem Author and a new Problem identity.
- Candidate/API/artifact defect -> Solver successor and fresh affected
  Candidate-bound evidence.
- Public case/Adapter/oracle defect -> Public Benchmark maintainer; preserve
  Candidate and unrelated receipts.
- Hidden case/Adapter/oracle/runner defect -> Examiner; preserve Candidate and
  public evidence.
- Environment failure -> blocked lane, not a Candidate correctness verdict.
- Unsupported claim -> narrow and rebind the claim when executable identities
  are unchanged.

Never restart unaffected lanes. Candidate-independent workflows and hidden case
definitions survive Candidate repair. A changed Problem mission or Host pin
invalidates dependent preparation.

Missing or unverifiable required public inputs route to `BLOCKED_INPUT` without
a design or Candidate verdict. An authorized Engineering review environment
that cannot run a required runtime or artifact routes to
`BLOCKED_REVIEW_ENVIRONMENT`; it does not derive `engineering_accepted`, and the
same frozen Candidate may be redispatched after provisioning. Plan-stage scope
gaps are `MUST_REVISE` findings such as `scope_insufficient`; an implemented
product that is demonstrably too narrow may receive
`INSUFFICIENT_RESEARCH_SCOPE`. Neither label substitutes for missing review
evidence.

## Existing Candidates

An existing Candidate receives no fabricated retrospective Development Plan.
Before registration, Engineering Review records a lightweight capability and
product-direction judgment from actual bytes and Problem evidence. Local defects
use a successor; a clean restart is reserved for a foundational product mismatch
that would otherwise require an opaque rewrite. Preserve all historical
identities and Candidate-independent evidence.

## Archived skills

All superseded role and pipeline skills live under `archive/skills/`. They are
not active dispatch targets and remain available only to interpret exact
historical authorities. Never fall back to an archived skill because a current
input is missing.
