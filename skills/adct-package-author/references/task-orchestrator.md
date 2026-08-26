# Public Task Orchestrator role loop

Use this reference only when coordinating task authoring and independent public
review. It is a role-separation loop, not a service, registry, or replacement
for the task template.

## Roles

- **One public Task Orchestrator parent** records live authority, exact paths,
  role state, and immutable handoffs. The parent does not author task bytes,
  perform the independent review, or decide acceptance.
- **One Author worker** owns the writable public task repository/worktree. It
  inventories the host-wide universe, drafts or repairs task bytes, runs public
  checks, and commits each review subject.
- **One fresh context-minimal read-only Reviewer** receives the pinned upstream
  boundary, applicable template/reference, raw public task artifacts, and exact
  committed subject. It does not receive Author reasoning or an intended
  verdict and never edits the subject.

The parent gives the Reviewer the exact commit and tree plus the commands and
content digests needed to reconstruct the subject. Chat summaries and branch
names are navigation only.

Every Author and Reviewer prompt instantiates the repository-level
`templates/orchestrator-search-contract-v1.md`. Missing checkouts are cloned at
their exact remote/ref into the job workspace or fail closed; the parent never
asks a worker to discover them by scanning filesystem parents.

The compatibility verdict field remains
`maximal_feasible_high_value_coverage`: high value sets priority and a stronger
no-deferral burden, never an admission filter. Every feasible nonredundant
continuous semantic group defaults to `required_entry` or `covered_by_entry`,
and `low_value` alone is forbidden. The Reviewer must attack every feasible
continuous group outside those dispositions. Closure requires independently
accepted complete coverage, genuine redundancy, or concrete evidence that the
closure cost is disproportionate within a stated bounded-cost envelope plus
scientific impact accounting and an executable revisit trigger.

Before accepting an Author subject, require two complementary universe
projections when the host exposes public re-exports, inherited members, and
generated APIs. One omission projection must be independent and does not share
the Author's enumeration blind spot. Every retained ref maps to an executable
partition or independently attackable non-circular equivalence evidence, every
WRT block is consumed, and receipts distinguish refs actually called from refs
only classified. For workflows, the producer value is actually passed to the
consumer and the terminal is recomputed; matching digests alone are
insufficient. Candidate-facing normative files, including task prose, Candidate
prompt, source boundary, fixtures, product plans, and sanity, must be exact
committed bytes in the transitive manifest and agree with machine authority.

Before lifecycle freeze, the parent also dispatches three focused scientific-
authority pressures; they operate on the existing public Task evidence and do
not create another role or schema. For each direct host operation, the Reviewer
compares the pinned host value, an independent mathematical witness, and the
Task reference on the same public input and rejects a Task-generated formula as
the sole oracle. For every variable output topology, the Reviewer changes the
accepted prepared model and checks that value, JVP, VJP, and cotangent shapes
are derived from that model; fixture length is an instance only. For every
composed operation, the Reviewer holds the public inputs plus prepared
constants fixed and mutates reachable undeclared state: those declared data
must uniquely determine the output. If any mutation changes the output, or any
of the three witnesses disagrees under the public precision policy, the Task
cannot freeze and returns to ordinary Author repair. The Candidate does not
choose between conflicting authorities.

The Author also freezes route-neutral consumer outcomes: the primary research
ecosystem, at least one existing scientific workflow and its code-preservation
expectation, the agent-facing uniform Python adapter, named derivative
consumers, and startup, data-movement, time, and memory evidence. This does not
select the Candidate route. The Task states the research results and consumer
experience to preserve; the Candidate may close them through native, bridge,
shadow, or a package-level mixture in which different entries choose different
allowed routes. Each entry still ends with one truthful canonical route and no
fallback. The Reviewer attacks both surfaces as views of one scientific
implementation and rejects a Task that can pass through the uniform adapter
while its declared primary-ecosystem scientific workflow is unusable.

After an exact dispatch, the parent is autonomous after exact dispatch: it
advances the closed loop from returned evidence and immutable milestone
receipts without waiting for turn-by-turn instructions. An external
coordinator observes milestone receipts and intervenes only for an authority
conflict, a scientific-objective conflict, missing permission, or an unavailable
required public source or runtime after safe in-scope alternatives are
exhausted. A scientific-objective conflict exists
only when no admissible design can satisfy the governing task principles and
public evidence. Multiple scientifically admissible conventions are ordinary
pre-freeze Author decisions; the Author selects and evidences one, and the
fresh Reviewer attacks it. The coordinator never self-accepts a subject and
does not micromanage child turns. Ordinary test failures, scientific design
choices, repair iterations, receipt forwarding, and fresh rereview remain
within the parent's dispatched authority.

A shared public contract defect is a route, not an owner stop. The parent
preserves the exact failed task and receipt, dispatches a separate shared-
contract Author and fresh Reviewer, then science-preserving-rebinds and resumes
the affected task. It asks for external intervention only if that repair exposes
a true authority conflict, needs missing permission, or would change the
governing scientific objective.

Use this stop policy; ordinary evidence production stays inside the loop:

| condition ID | parent action |
|---|---|
| `pre_freeze_admissible_science_choice` | `CONTINUE_AUTHOR_REVIEW` |
| `reviewer_must_fix` | `CONTINUE_AUTHOR_REVIEW` |
| `science_preserving_mechanics_rebind` | `CONTINUE_AUTHOR_REVIEW` |
| `authority_conflict` | `BLOCK` |
| `scientific_objective_conflict` | `BLOCK` |
| `accepted_or_issued_lifecycle_semantic_revision` | `BLOCK` |
| `missing_permission` | `BLOCK` |
| `shared_public_contract_defect` | `ROUTE_SHARED_CONTRACT_REPAIR` |
| `required_public_source_or_runtime_unavailable` | `BLOCK` |

## Closed loop

1. The parent fixes one task-authoring authority and dispatches the Author.
2. The Author commits a complete review subject and returns its exact commit and
   tree, changed paths, checks, evidence gaps, and nonclaims.
3. The parent freezes that subject read-only and dispatches a fresh Reviewer
   with minimum raw context.
4. The Reviewer returns one committed `ACCEPT` or `MUST_FIX` bound to the exact
   subject. `ACCEPT` must explicitly close universe adequacy, maximal feasible
   high-value coverage under the compatibility interpretation above, and
   internal disposition closure.
5. On `MUST_FIX`, the parent returns only the closed findings to the Author. A
   narrow Author repair preserves accepted science and unrelated bytes, commits
   a successor, and receives a fresh rereview. A Reviewer finding is not a
   terminal condition. Stop only when the evidence proves no admissible design
   satisfies the governing scientific objectives, when an independently
   accepted or issued lifecycle authority would need scientific-semantic
   revision, when permission is missing, or when a required public source or
   runtime remains unavailable after safe in-scope alternatives are exhausted.
   A shared public contract defect routes through the separate repair and fresh-
   review lane above, then returns to this loop; it is not by itself terminal.
   Read-only review subject immutability is not a terminal condition: an
   ordinary `MUST_FIX` creates a new Author successor and fresh Reviewer
   subject. A science-preserving mechanics rebind is also nonterminal when the
   protected science bytes and normalized authority remain unchanged and it
   receives the required fresh preservation review.
6. The loop ends only at an independent `ACCEPT` of the exact successor or one
   of those explicit blocked states. The parent never grants ACCEPT, downgrades
   `MUST_FIX`, or treats green Author checks as review.

For v1.0, the parent also binds the current accepted mechanics and its review
before freeze. A science subject accepted on older mechanics receives a
science-preserving mechanics rebind plus a fresh preservation review. When
protected science bytes and normalized authority are unchanged, this does not
repeat the accepted scientific review; it is a lifecycle/mechanics migration,
not a new science-authoring round.

The parent also pressure-tests lifecycle portability before issuance. It
requires a phase-aware lifecycle projection over author-draft, freeze, and
ready, a byte-identical and Git-clean materializer replay, and an issuer-owned
external lifecycle authority outside every Task subject tree. The final check
must run from a fresh remote clone where superseded objects are absent as well
as from a repository where those objects resolve. Once issued, `release/current`
may be the default browsing ref only when it points to the exact ready commit.

The same reviewer identity may rereview, but each rereview starts fresh from
the new exact subject and reruns affected evidence. The prior writable Author
worktree is never the Reviewer subject.

## Boundary after task acceptance

The Candidate lane remains separate and starts only from exact accepted/issued
task authority under the Candidate Orchestrator. Candidate engineering review
cannot retroactively approve task scope. Custody remains separate: this public
loop never reads hidden cases, examiner controls, tolerances, mutations,
credentials, or official-attempt state, and it never opens official final.

Candidate start authority is the conjunction of existing canonical carriers:

- the ready scope and Examiner handoff carry `candidate_may_start=true`,
  `task_ready=true`, and `official_final_may_open=false`;
- the issuance receipt carries `verdict=ISSUED_TASK_READY`, binds that exact
  ready identity after independent validation, and carries
  `official_final_may_open=false`.

Do not require `candidate_may_start` in the issuance receipt. The closed receipt
schema intentionally does not duplicate the readiness field. Candidate-facing
prose must name the conjunction above, and a Reviewer must reject any prompt
whose required fields cannot be represented by the schemas it cites.
