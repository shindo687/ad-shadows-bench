# ADCT Open-Design Release v2

Status: proposed default for new research AD packages. Existing v1/v1.1
authorities remain immutable and usable for their exact releases.

This English document is normative. The Chinese companion is a synchronized
explanation; if they diverge, this document governs the pipeline contract.

## Principle

The Problem Brief defines the research mission, users, evidence, and claim
boundaries. It does not predict the package API. The Solver researches the
domain, designs the research product, chooses AD routes, and freezes the
actual interface with one Candidate artifact.

The default interoperability goal is a clear Python/JAX differentiable
interface for research code, optimizers, and automated agents. Inputs and
outputs documented as differentiable participate in the JAX transformations
the package explicitly claims. This is not a pure-JAX backend mandate and does
not require Host objects or numerical cores to be rewritten in JAX. The backend
may bridge or reuse the Host, use custom or analytic rules, adjoints, implicit
differentiation, a native differentiable implementation, or another accurately
documented route. An evidence-backed exception is allowed when this goal would
materially harm correctness, research value, usability, or efficiency. It may
change the supported JAX transformations but does not waive the clear Python
interface; the alternative still exposes documented values and derivatives to
research code, optimizers, and automated agents.

The Solver first evaluates which mature Host objects, data models, numerical
implementations, tests, and workflows can be reused reliably. Reuse is not
mandatory. Scoped reimplementation of identified continuous numerical
capabilities is appropriate when analysis, a small probe, or evidence supports
more reliable or independently verifiable AD, stronger composability, better
performance and scaling, usability, maintainability, or research capability.
The chosen boundary and any user-code changes remain explicit and testable.

## Terms

- **AD** means automatic differentiation. **ADCT** is the project name for this
  release workflow, not a package API.
- **Host** is the original pinned research software.
- **Problem Brief** is the mission and boundary authority, not an API spec.
- **Candidate** is the installable AD package built by the Solver.
- **Current user workflows** describe known languages, objects, data, and
  downstream use. They inform design but do not constrain implementation.
- **Route** is the real derivative implementation method.
- **Candidate freeze** first binds API, artifact bytes, environment, and claims;
  changed bytes create a new Candidate identity and freeze.
- **Adapter** may convert data, batch calls, normalize shape/dtype/device, and
  translate errors. It cannot compute domain results or define the public API.
- **Independent oracle** derives expected results without Candidate output.
- **Held-out** means hidden model, input, or workflow variations unavailable to
  the Solver.

## Roles

- **Problem Author** writes a short human-readable Problem Brief, pins the host,
  and supplies official, paper, workflow, and no-AD evidence. It does not issue
  entries, signatures, WRT layouts, or routes.
- **Solver** may use Bohrium LKM to discover real research workflows, then
  verifies material design claims against primary sources, official host
  material, and host probes. It owns API, architecture, route, and bounded
  release choices within the brief.
- **Development Reviewer** reviews the Candidate Repo Development Plan MR
  before implementation. It challenges capability opportunities and unsupported
  exclusions but does not own the API or route; its role ends when that MR
  merges.
- **Engineering Reviewer** independently reviews the exact frozen artifact,
  domain meaning, API coherence, installability, provenance, and claims.
- **Public Benchmark** owns reproducible research cases, independent oracles,
  host/no-AD baselines, paired utility, and scaling evidence. A thin adapter
  calls the Candidate public API without determining it.
- **Lean Examiner** owns hidden research variants and independent expectations.
  Hidden cases may be frozen before the Candidate; only the thin invocation
  adapter is added after Candidate freeze.
- **Registration Reviewer** binds the public review, correctness benchmark, and
  sanitized Examiner receipts. The independent **Editor appends** the supported
  registration record without rerunning them.

## Lean Problem Brief

The bilingual template contains only `README.md`, `README.en.md`,
`REFERENCES.md`, and `problem.toml`. It states research outcomes,
current users/workflows, continuous quantities of interest, workflow seeds,
utility direction, delivery requirements, constraints, and non-goals.

A legacy Task, API inventory, or workflow pool may inform discovery but creates
no interface denominator. Ordinary interface and route choices do not require
owner approval. Escalate only contradictory goals, missing authority, or a real
expansion of the research mission.

## Repository identities

Use stable, unversioned repository names:

- `<software>-ad-problem` for the four-file Problem Brief;
- `<software>-ad-package` for the Solver-owned AD package.

Do not put workflow generations or provisional labels such as `-v1`, `-v2`,
`-bootstrap`, or `-research-vN` in new repository names. Pipeline/schema
versions belong in committed metadata and receipts. Package versioning and the
installed/imported package name remain Solver-owned and follow the package's
normal release conventions.

## Development and Candidate merge requests

Before implementation, the Solver opens a Development Plan MR in the Candidate
Repo with `DEVELOPMENT.md`. It records verified workflows, feasibility analysis
and any probes, proposed
surface and routes, differentiable quantities/products/domains, validation,
integration, the Host relationship and compatibility boundary, the
reuse/reimplementation rationale, and unsupported boundaries. The Development
Reviewer returns `APPROVE` or `MUST_REVISE`.

A prototype is not a default review gate. Feasibility may be supported by Host
source and official behavior, literature, source and algorithm analysis, and
available AD primitives. The Reviewer may request a small feasibility spike
only for an unresolved central risk that cannot be judged from those materials;
it may not require production implementation merely to approve the plan.

For a material omitted capability, the Reviewer asks whether it is
mission-aligned, has research or consumer value, has a plausible bounded route,
and admits independent validation. The Solver may implement it, show that the
proposed API composes it, or document an evidence-backed exclusion. A bare
"later" or "out of scope" is not evidence. This is qualitative review, not a
fixed interface quota, Host-API denominator, or requirement for every
derivative product.

The Reviewer asks for rationale when the plan either discards reliable Host
assets or retains a Host path that materially weakens the Solver decision
criteria above. It must not prescribe reuse or pure JAX.

After the plan merges, the Development Reviewer role ends and it does not
reapprove ordinary implementation changes. The plan is not an immutable API
contract: the Solver may update `DEVELOPMENT.md`, API, route, and bounded scope
with rationale. The Fresh Engineering Reviewer judges the final frozen bytes
and documentation. Only a changed Problem mission or Host pin returns to
Problem authority.

## Candidate freeze

Before freeze, interfaces and route prototypes are provisional. Candidate
freeze binds exact source, installable artifact, environment, public tests and
examples, plus:

- `README.md` for users;
- `DEVELOPMENT.md` for Host/API and research audit, feasibility reasoning and
  any probes, design reasoning, the actual claimed AD surface, domains, products, routes, Host
  dependence, test/integration mapping, and limitations.

README and DEVELOPMENT are the canonical documentation pair; exact source,
artifacts, and tests remain executable truth. DEVELOPMENT may link optional
supporting design documents. Candidate-authored machine capability metadata is
optional and is not acceptance evidence or a freeze gate.

The frozen identity is the head of the Candidate Implementation MR. Candidate
CI, resolved blocking discussions, and Fresh Engineering Review govern its
merge. Public Benchmark and Lean Examiner are not Candidate MR approvers;
pending, failed, or invalid qualification does not by itself prevent merge of
an Engineering-accepted Candidate. Candidate merge means
`engineering_accepted`, not `registered`.

Every released AD claim must be correct. The release need not cover every Host
API. Correct fragments without meaningful research utility may be rejected as
insufficient scope; the Engineering Reviewer owns that qualitative judgment.
Performance regressions remain visible and cannot support a positive claim.

The Candidate documents which Host objects, numerical kernels, data, and
workflows are reused or wrapped, which semantics are reimplemented, and what
compatibility and user-code changes it claims. Behavior claimed as compatible
or reused is tested against relevant parts of the Host's public-API tests,
official examples, regressions, and workflows. New public interfaces receive
value, derivative, domain/error, claimed JAX-transformation, and integration
coverage. This test strategy does not require coverage of every Host API.

When current Host users do not work primarily in Python, evaluate which native
access is mission-relevant and document the decision; current usage informs but
does not dictate it. The Python/JAX optimizer and research-Agent handoff is an
interoperability surface, not a requirement to replace a Host-native
implementation or API.

## Evaluation and state

After Candidate freeze, Engineering Review, Public Benchmark execution, and
Lean Examiner qualification may run in parallel:

```text
problem_ready -> development_plan_mr -> design_approved
design_approved -> candidate_frozen (Candidate Implementation MR head)
candidate_frozen -> engineering_accepted | must_fix | restart
candidate_frozen -> insufficient_research_scope
candidate_frozen -> public_correctness_pass | public_correctness_fail
candidate_frozen -> examiner_pass | candidate_fail | examiner_invalid
engineering_accepted + public_correctness_pass + examiner_pass
  -> identity_join_pass
identity_join_pass + candidate_defect_clearance_pass
  + claims_license_provenance_pass
  -> registration_review -> registered | rejected
```

Public utility evidence is append-only and may finish before or after
registration. Registration claims bounded correctness only; positive speedup,
scaling, or new-capability claims require their own reviewed benchmark evidence.

The fresh Engineering Reviewer independently reconstructs a Candidate-bound
`SURFACE_INVENTORY.json` from frozen bytes and records discrepancies. It covers
public interfaces, capability families, differentiable inputs/products,
domains, routes/Host dependence, unsupported boundaries, and evidence
locations. It is navigation evidence, not Candidate API authority, an oracle,
or a verdict. Examiner and Public Benchmark may consume it when available; if
their work starts earlier, they reconstruct the needed surface independently
and compare inventories before the final join.

Candidate changes require fresh Engineering Review and Candidate-bound
benchmark/Examiner runs. They do not invalidate Candidate-independent workflow
or hidden-case definitions. Problem mission or host-pin changes create a new
Problem authority.

## Registration boundary and defect clearance

After the three receipts join on the same Candidate, the orchestrator opens a
Registry Repo Registration MR. Registration Reviewer and Editor act only in the Registry Repo; neither is a Candidate MR approver. Registration also requires
`candidate_defect_clearance_pass`: there are no open blocking Candidate defects
for the exact identity, and each closed blocking issue has independently
verifiable resolution evidence. Solver closure alone is not verification. A
fixed issue registers only its verified successor; a duplicate remains blocked
while its canonical issue is blocking. `claims_license_provenance_pass` binds
the bounded claims, nonclaims, license, and provenance.

## Existing Candidate migration

An existing Candidate that predates Development Review receives a lightweight
pre-registration `Capability Coverage Judgment` from a fresh Engineering
Reviewer and no retrospective Development Plan MR. The judgment inspects the
actual surface and Host/workflow evidence, then records material omissions as
blocking, showcase-priority, or enhancement issues. Only a blocking gap needs a
successor Candidate; this follow-up does not fabricate plan chronology or rerun
the complete Engineering Review.

The same review classifies foundational product direction as `retain`,
`repairable`, or `restart_recommended`. Local interfaces, modules,
documentation, tests, or numerical defects normally remain repairable. Restart
is reserved for a foundational abstraction, Host relationship, research
semantics, or user model that conflicts with the current delivery contract and
would otherwise require an opaque rewrite. Preserve all prior Candidate and
review identities. A restart begins from the current Problem Brief and a new
Solver-authored Development Plan; Candidate-independent workflow and benchmark
assets remain reusable.

## Evidence boundary

LKM is discovery, not an oracle. Papers motivate workflows but compact
adaptations must be labeled honestly. Correctness comes from host parity,
analytic or independently computed relations, derivative checks, invariants,
and held-out variations. Neither public tests nor hidden tests may be copied
into implementation logic.
