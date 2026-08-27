---
name: adct-open-design-candidate-v2
description: Use when an interface-free research AD problem brief needs a Candidate package or a fresh Engineering Review.
---

# ADCT Open-Design Candidate v2

## Outcome and terms

Build an AD package. AD means automatic differentiation;
ADCT names this release workflow. The brief owns research outcomes/boundaries;
Solver owns API, architecture, route, and scope.

- **Host:** pinned original research software.
- **Problem Brief:** authority for mission, users, constraints, and claims.
- **Candidate:** AD package built by Solver.
- **Current user workflows:** languages, objects, data, and downstream use;
  context, not an implementation constraint.
- **Route:** the real derivative implementation method.
- **Candidate freeze:** the immutable API/artifact/claim identity;
  changed bytes create a new Candidate identity.
- **Adapter:** data conversion, batching, shape/dtype/device normalization, and
  error translation; never domain computation or public API.

## Development Plan MR

The Solver opens a Development Plan MR in the Candidate Repo before implementation
with `DEVELOPMENT.md`. It records verified workflows, feasibility reasoning and any probes, the
proposed public surface and routes, differentiable quantities and products,
domains, validation, integration, Host relationship and compatibility boundary,
and unsupported boundaries. It is a
reviewable plan, not an immutable API contract or a second Problem Brief.

A prototype is not a default gate. Establish feasibility from Host source,
official behavior, literature, source and algorithm analysis, and available AD
primitives. The Reviewer may request a small feasibility spike only when an
unresolved central risk cannot be judged from those materials; it may not ask
for production implementation merely to review the plan.

The Development Reviewer checks mission alignment, research evidence, API
coherence, and each material capability opportunity. Challenge an omission
when it is mission-aligned, has real research or consumer value, has a
plausible route in a bounded domain, and admits independent validation. The
Solver may implement it, show that the proposed API composes it, or give an
evidence-backed exclusion. A bare "later" or "out of scope" is not evidence.
This is a qualitative challenge, not a required product matrix, Host-interface
count, or minimum entry count.

The Reviewer returns `APPROVE` or `MUST_REVISE`. After the Development Plan MR
merges, the Development Reviewer role ends and does not reapprove ordinary
implementation changes. The Solver may update `DEVELOPMENT.md`, API, scope, or
route with rationale. The Fresh Engineering Reviewer judges the final frozen
bytes and documentation. Only a changed Problem mission or Host pin returns to
Problem authority.

## Solver

1. Work in the stable `<software>-ad-package` repository. Bind the Problem
   Brief, Host, current users/workflows, evidence, and delivery
   constraints. A legacy Task or interface ledger is discovery evidence, not a
   contract; it does not make every historical row a completion requirement.
2. Use Bohrium LKM to discover research workflows.
   Verify design claims against a primary source, official Host material, and
   a Host probe. LKM failure is nonblocking.
3. Identify domain objects, parameters, observables, boundaries, and
   consumers. Analyze workflows and use a bounded probe only when it changes a
   material feasibility decision. Problem Brief seeds are
   starting points; continue discovery and may expand, combine, or replace them
   when verified alternatives better serve the mission.
4. Design a coherent, reusable API covering verified research needs. Avoid
   case-specific functions, but do not shrink capabilities to minimize API size.
   Choose any language/architecture for research value, efficiency, and
   usability. Provide a Python optimizer/research-Agent
   handoff; outside Python it is secondary translation, not the main product.
   The default delivery direction is a JAX-compatible value/AD facade. This is
   not a pure-JAX backend mandate: a Host bridge, custom derivative rule,
   analytic rule, adjoint, implicit differentiation, native differentiable
   implementation, or another honest route may sit behind it. GPU support is
   not required.
   Use an evidence-backed exception when the default would materially harm
   correctness, research value, usability, or efficiency, and preserve a
   coherent Python research/optimizer handoff.
5. Select products/routes from input/output dimensions and consumer needs. Use
   JVP, VJP/gradient, Jacobian, or HVP/second-order capability when valuable and
   testable; do not require all derivative products.
   No silent finite-difference or Host fallback may be called AD.
6. Document the Host relationship: what is reused, wrapped, reimplemented,
   or translated; the compatibility boundary; and the resulting user-code
   changes. Use the Host's public-API tests, official examples, regression
   cases, and workflows to validate behavior claimed as compatible or reused.
   This does not require all Host APIs.
7. Test Host values, derivatives, domains, clean install, examples, and one
   end-to-end consumer. Give new public interfaces substantial value,
   derivative, domain/error, claimed JAX transformations, and integration
   coverage. Compare honest no-AD work; retain negative results.

Solver owns normal design/release choices. Ask the owner
only for contradictory goals, missing authority, or expansion of the mission.

## Candidate freeze

Freeze exact source, artifact bytes, environment, public tests/examples, and:

- `README.md`: installation, quickstart, optimizer example, limits, and claims;
- `DEVELOPMENT.md`: Host/API and research audit, feasibility reasoning and any
  probes, design rationale, public surface, differentiable quantities/products/domains/routes,
  test and integration mapping, Host dependence, reuse/reimplementation and
  compatibility boundary, and unsupported boundaries.

README and DEVELOPMENT are the canonical documentation pair; exact source,
artifacts, and tests remain executable truth. DEVELOPMENT may link optional
supporting design documents. Candidate-authored machine capability metadata is
optional product metadata, not a freeze gate or acceptance evidence. Do not add
a parallel Task/freeze ledger or Solver-authored acceptance. An external
benchmark Adapter may call the public API but cannot determine package design.

The frozen Candidate is the head of the Candidate Implementation MR. Candidate
CI, resolved blocking discussions, and Fresh Engineering Review govern its
merge. Public Benchmark and Lean Examiner bind this identity for later
qualification; they are not Candidate MR approvers. Registration roles do not
act in this repository.

## Fresh Engineering Reviewer

Review the frozen Candidate read-only, without Solver reasoning or hidden
Examiner material. Rebuild and rehash it; run public API, examples, and
optimizer handoff; attack numerical truth, route/fallback honesty, provenance,
API coherence, Host reuse/reimplementation claims, claimed JAX transformations,
dependencies, licenses, scope, and claims.

Independently reconstruct a Candidate-bound `SURFACE_INVENTORY.json` covering
public interfaces, capability families, active inputs/products, domains,
routes/Host dependence, unsupported boundaries, and frozen evidence locations.
It is navigation and discrepancy evidence, not Candidate API authority,
an oracle, or an Engineering verdict. Compare any optional Candidate-authored
machine metadata against it rather than trusting that metadata.

Return `ACCEPT`, `MUST_FIX`, `RESTART`, or
`INSUFFICIENT_RESEARCH_SCOPE`. The last means correct fragments do not form
the brief's meaningful research capability; it does not impose an entry quota.
Engineering acceptance does not imply benchmark, Examiner, utility,
registration, or full-Host acceptance.

## Existing Candidates

An existing Candidate that predates this flow gets no retrospective Development Plan MR.
Before registration, a fresh Engineering Reviewer adds a
lightweight `Capability Coverage Judgment` based on the actual surface and
Host/workflow evidence; it does not rerun the complete Engineering Review.
Record omissions as `coverage::blocking`, `coverage::showcase`, or
`coverage::enhancement`. Only `coverage::blocking` requires a successor
Candidate Implementation MR before registration.

Also classify the product direction as `retain`, `repairable`, or
`restart_recommended`. Use `repairable` when bounded modules, interfaces,
documentation, or tests can close the mismatch without replacing the product's
foundation. Use `restart_recommended` only when the foundational abstraction,
Host relationship, research semantics, or user model conflicts with the
current delivery direction and a clean design is safer than cumulative repair.
Always preserve prior evidence and immutable identities. A restart begins from
the current Problem Brief and a new Solver-authored Development Plan; it does
not rewrite the rejected Candidate's history.
