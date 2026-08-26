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

## Solver

1. Work in the stable `<software>-ad-package` repository. Bind the Problem
   Brief, Host, current users/workflows, evidence, and delivery
   constraints. A legacy Task or interface ledger is discovery evidence, not a
   contract; it does not make every historical row a completion requirement.
2. Use Bohrium LKM to discover research workflows.
   Verify design claims against a primary source, official Host material, and
   a Host probe. LKM failure is nonblocking.
3. Identify domain objects, parameters, observables, boundaries, and
   consumers. Prototype workflows before design. Problem Brief seeds are
   starting points; continue discovery and may expand, combine, or replace them
   when verified alternatives better serve the mission.
4. Design a coherent, reusable API covering verified research needs. Avoid
   case-specific functions, but do not shrink capabilities to minimize API size.
   Choose any language/architecture for research value, efficiency, and
   usability. Provide a Python optimizer/research-Agent
   handoff; outside Python it is secondary translation, not the main product.
5. Select products/routes from input/output dimensions and consumer needs. Use
   JVP, VJP/gradient, Jacobian, or HVP/second-order capability when valuable and
   testable; do not require all derivative products.
   No silent finite-difference or Host fallback may be called AD.
6. Test Host values, derivatives, domains, clean install, examples, and one
   end-to-end consumer. Compare honest no-AD work; retain negative results.

Solver owns normal design/release choices. Ask the owner
only for contradictory goals, missing authority, or expansion of the mission.

## Candidate freeze

Freeze exact source, artifact bytes, environment, public tests/examples, and:

- `README.md`: installation, quickstart, optimizer example, limits, and claims;
- `DEVELOPMENT.md`: Host/API and research audit, prototypes and design
  rationale, public surface, differentiable quantities/products/domains/routes,
  test and integration mapping, Host dependence, and unsupported boundaries.

README and DEVELOPMENT are the canonical documentation pair; exact source,
artifacts, and tests remain executable truth. DEVELOPMENT may link optional
supporting design documents. Candidate-authored machine capability metadata is
optional product metadata, not a freeze gate or acceptance evidence. Do not add
a parallel Task/freeze ledger or Solver-authored acceptance. An external
benchmark Adapter may call the public API but cannot determine package design.

## Fresh Engineering Reviewer

Review the frozen Candidate read-only, without Solver reasoning or hidden
Examiner material. Rebuild and rehash it; run public API, examples, and
optimizer handoff; attack numerical truth, route/fallback honesty, provenance,
API coherence, dependencies, licenses, scope, and claims.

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
