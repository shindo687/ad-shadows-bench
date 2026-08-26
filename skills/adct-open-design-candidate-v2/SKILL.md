---
name: adct-open-design-candidate-v2
description: Use when an interface-free research AD problem brief needs a Candidate package or a fresh Engineering Review.
---

# ADCT Open-Design Candidate v2

## Outcome and terms

Build a useful installable AD package. AD means automatic differentiation;
ADCT names this release workflow. The brief owns research outcomes/boundaries;
Solver owns API, architecture, route, and scope.

- **Host:** pinned original research software.
- **Problem Brief:** authority for mission, users, constraints, and claims.
- **Candidate:** installable AD package built by Solver.
- **Primary ecosystem:** Host users' normal language, objects, and workflows.
- **Route:** the real derivative implementation method.
- **Candidate freeze:** the immutable API/artifact/claim identity;
  changed bytes create a new Candidate identity.
- **Adapter:** data conversion, batching, shape/dtype/device normalization, and
  error translation; never domain computation or public API.

## Solver

1. Bind the exact Problem Brief, Host, primary ecosystem, evidence, and delivery
   constraints. A legacy Task or interface ledger is discovery evidence, not a
   contract; it does not make every historical row a completion requirement.
2. Use Bohrium LKM to discover research and optimizer workflows.
   Verify design claims against a primary source, official Host material, and
   one Host probe. LKM failure does not block local work.
3. Identify recurring domain objects, continuous parameters, observables,
   nonsmooth boundaries, and consumers. Prototype representative workflows
   before settling the public design. Problem Brief seeds are starting points;
   continue discovery and may expand, combine, or replace them with verified
   workflows that better serve the mission.
4. Design the smallest coherent primary-ecosystem API that solves the brief and
   generalizes beyond one example. Provide a Python optimizer/research-Agent
   handoff. Outside Python it is secondary translation, not the main product.
   Do not force the API into a cross-package function list.
5. Choose routes by measured research and engineering fit. No silent
   finite-difference or Host fallback may be called AD.
6. Test Host values, derivatives, domains, clean install, examples, and one
   end-to-end consumer. Compare honest no-AD work; retain negative results.

Normal design/release choices belong to Solver. Ask the owner
only for contradictory goals, missing authority, or expansion of the mission.

## Candidate freeze

Freeze exact source, artifact bytes, environment, public tests/examples, and:

- `README.md`: installation, quickstart, optimizer example, limits, and claims;
- `DESIGN.md`: verified research evidence and abstraction rationale;
- `capabilities.json`: actual AD surface, differentiable quantities, products,
  domains, routes, Host dependence, and unsupported boundaries.

These are the standard decision records beside ordinary package files. Do not
add a parallel Task/freeze ledger or Solver-authored acceptance. An external
benchmark Adapter may call the public API but cannot determine package design.

## Fresh Engineering Reviewer

Review the frozen Candidate read-only, without Solver reasoning or hidden
Examiner material. Rebuild and rehash it; run the public API, examples, and
optimizer handoff; attack numerical truth, route/fallback honesty, provenance,
API coherence, dependencies, licenses, scope, and claims.

Return `ACCEPT`, `MUST_FIX`, `RESTART`, or
`INSUFFICIENT_RESEARCH_SCOPE`. The last means correct fragments do not form
the brief's meaningful research capability; it does not impose an entry quota.
Engineering acceptance does not imply benchmark, Examiner, utility,
registration, or full-Host acceptance.
