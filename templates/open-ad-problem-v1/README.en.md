# {{SOFTWARE}} Automatic-Differentiation Package Development Mission (v1)

This file is the product brief. `README.md` is the normative Chinese version; keep both versions synchronized and correct any divergence.

## Mission

Using the pinned version of {{SOFTWARE}} below, develop a correct, installable, maintainable automatic-differentiation (AD) package that is useful in real research or engineering work.

This brief fixes product goals, minimum quality boundaries, and a coverage discipline. It does not freeze an interface list, signatures, data formats, implementation language, software architecture, differentiation methods, or derivative products. The developer designs these autonomously after directly inspecting the public API, source, official documentation, tests, examples, and relevant literature of {{SOFTWARE}}.

The value of the package is measured against **the no-AD way of working on the same original software**: it should let users of the original software do things that were previously impossible or too expensive, such as obtaining full gradients with respect to many parameters, inversion, sensitivity analysis, inverse design, calibration, uncertainty quantification, or composition with optimizers and automated callers. The goal is neither to mechanically add a few derivative functions nor to show that the package is "better than" the original software, but to deliver a coherent, usable product whose coverage is justified.

The package may use any implementation route. Its main route, however, must be justified using at least one sourced representative workflow. The justification considers state size, number of continuous parameters, time steps or iteration depth, the derivative forms actually needed, and how runtime and memory use grow with scale. A vertical slice on a reduced problem may verify numerical semantics and the differentiation route, but it cannot by itself show that the route can support a real workflow at representative scale. The implementation must not avoid a target workflow's main numerical kernel or resource bottleneck merely because a simpler route is easier to build.

## What the author provides, what the developer delivers

The author provides only the pinned original software version and license, the objective constraints and non-goals in `problem.toml`, and the discovery pointers in `REFERENCES.md`.

The author does **not** provide target users, representative workflows, problem scale, public interfaces, differentiation routes, or acceptance cases. The developer derives these from the original software itself, writes them up as reviewable artifacts, and submits them to inspection. Whether the scope is sufficient is judged against the differentiation audit below, not against the developer's own choice.

## Differentiation audit

`AUDIT.md` is a table at the root of the package repository, one row per capability family, with columns: capability family | main computational kernels and where cost concentrates | parameters researchers actually vary and observables they report (with sources) | non-smooth boundaries | reusable original-software assets (domain objects, numerical kernels, extension points, existing derivative or adjoint capabilities, tests, workflows) with the reuse decision and reasons | three-way triage (included / deferred / unsuitable for differentiation) with reasons | respective origins of values and derivatives.

When the package implements the main numerical kernels instead of reusing the original software's value path, discretization or assembly, solvers, adjoint capabilities, or extension points, the relevant audit rows identify the clearly feasible original-software assets or hybrid routes that were not reused, explain why the current route was chosen, and state whether any existing numerical semantics, scale capabilities, or ecosystem compatibility cannot be preserved. The audit identifies any such loss, or states that none was found. It need not enumerate every theoretical route.

Capability families are organized by the functional structure of the {{SOFTWARE}} official documentation, public tests, and examples, at family granularity rather than a symbol-by-symbol ledger; every entry is traceable to public material, and numerical semantics are not inferred from names. The audit is judged on completeness and checkability, not length. The triage must be complete before the product scope is frozen; early in implementation the audit and the vertical slice may iterate, but the final `AUDIT.md` must be complete and consistent with the implementation, with material changes to scope or route explained in the audit.

## Working checklist

1. Read the pinned {{SOFTWARE}} public API, source, official documentation, tests, and examples; list the capability families, record for each the reusable original-software objects, code, numerical kernels, tests, and derivative assets, and identify the core route risks; actively search the relevant literature, public research code, and reproducible cases to understand real modes of use, parameters actually varied, principal observables, and computational bottlenecks.
2. Pick one workflow as a vertical slice: carry it through value, derivative, and independent verification; record state size, parameter dimension, time steps or iteration depth, the derivative forms actually needed, and how runtime and memory use grow with scale; and confirm the chosen route holds. The slice only removes route risk; it is not the final scope.
3. Complete the triage and reuse decisions; freeze the product scope.
4. Implement and verify the "included" capability families one by one.
5. Provide a public programmatic way, fitting the primary user ecosystem, for downstream workflows to obtain values and derivatives.
6. Build end-to-end workflows with their no-AD comparators.
7. Write the support table and formal documentation; wire documentation examples into continuous integration.
8. Before delivery, check clean-environment installation, reproducible dependencies, licenses and provenance, and consistency among audit, support table, documentation, tests, and implementation.

## Acceptance boundary

Every item corresponds to something later review actually checks.

### Audit and scope

- `AUDIT.md` is complete and checkable against the original software's public material; deferred and unsuitable items have specific, checkable reasons.
- A family the audit shows to be important and feasible but not included without a checkable reason, or an audit that omits an important family evident from public material, constitutes insufficient scope; covering only the easiest-to-differentiate functions while avoiding the main computational kernels does not satisfy this mission.
- Every included capability family records its reusable original-software assets and the reuse decision; not reusing a reliably reusable asset is justified. A bounded reimplementation that claims the same value semantics as the pinned {{SOFTWARE}} uses host value replay as one of its evidence classes and declares the domain of agreement; intentionally added or changed semantics are prominently marked as different, verified with independent mathematical, numerical, or cross-implementation references, and not described as equivalent to the original software; where the new semantics agree with the original software on some sub-domain or in some limit, replay is still performed there.
- For each included capability family, the public active inputs cover the key parameters actually varied in target users' workflows, not the parameters most convenient to implement; important uncovered parameters are justified in the audit and the support table.
- Where the audit identifies multi-stage pipelines that users actually compose, the package supports differentiation through them, with the boundaries of composability documented.

### Interfaces and honesty

- The primary calling style fits the primary user ecosystem of {{SOFTWARE}}; the developer may retain the original domain objects and conventions or, with sound rationale, adopt representations better suited to differentiation and composition; no particular language, framework, or runtime is required.
- At least one documented public programmatic way exists, fitting the primary user ecosystem and not depending on package internals, for actual downstream workflows to obtain the values and derivatives they need; the type of caller, language, and interface form are not prescribed.
- Naming follows the conventions of the chosen ecosystem, is consistent within the package, and separates public entry points from internals; names and documentation do not imply unimplemented original-software capabilities, object compatibility, or numerical semantics; a reimplementation or approximation is not presented as if the original software itself had gained the capability.

### Workflows

- Discovered by the developer: at least one realistic, non-toy end-to-end workflow; each is traceable to an original-software official example, public test, or published work, and the representativeness of its scale is argued by the developer with sources. Representativeness separately considers state size, continuous-parameter dimension, time or iteration depth, and required derivative products; one dimension cannot stand in for the others. Workflows must not be selected only from original-software examples; the developer actively investigates public literature and research code, prioritizing workflows that represent real modes of use, important computational kernels, or new AD-enabled capabilities.
- The workflows together cover representative computational kernels and derivative capabilities sufficient to support the main product claims; workflows that exercise only isolated single functions do not support the scope claim; public capabilities not covered by a workflow are still supported by corresponding integration evidence.
- Uses realistic upstream input and an actual downstream calling mode rather than calling derivative functions only inside tests; where the audit identifies multi-stage pipelines, at least one workflow differentiates through one.
- Every capability-improvement claim has a matched no-AD comparator, namely what practitioners in this domain actually do without AD (for example finite differences tuned by a step-size scan, gradient-free optimization, or the original software's own analytic or adjoint derivatives), with the choice and reasons stated; negative or uncertain findings are retained, not rewritten as positive conclusions.

### Correctness

- Every public numerical or derivative claim has at least one independent correctness basis (directional finite differences with a step-size scan; domain invariants or exact identities; value replay against the pinned {{SOFTWARE}}; independent analytic or cross-implementation references; adjoint or dot-product identities), with the source of independence stated; a check that only establishes internal consistency (such as a dot-product identity) cannot be the sole basis; expected results are not circularly generated by the path under test.
- For any capability where a single class of evidence does not cover the main failure modes, complementary evidence is added; such cases may include custom differentiation rules, adjoint or implicit solves, reimplementation, non-smooth boundaries, and ill-conditioned problems. Whether multiple classes are needed is decided by the actual failure modes and independence, not preset by the name of the differentiation technique; when a single class is used, its sufficiency is stated in the support table.
- Data types and precision are declared in the support table; tolerances are derived from floating-point precision, problem conditioning, or discretization error with the reasoning stated, not tuned to just pass.
- Finite differences may serve as an independent check or comparator but are not silently wrapped and claimed as automatic differentiation; the actual differentiation route is described accurately.
- Tests cover claimed public behavior, important failure paths, and behavior at non-smooth boundaries; imports, construction, success statuses, or calls without numerical or domain assertions do not constitute correctness evidence.

### Delivery

- Installs in a clean declared environment, loads according to ecosystem conventions, and runs the documented examples; includes source, licenses and provenance, and reproducible dependencies.
- A user-facing README: a user with no project context can understand the relationship to {{SOFTWARE}}, install the package, run a shortest realistic example, and find the main capabilities, limitations, and formal documentation.
- Navigable formal documentation covering installation, a User Guide, an API Reference (public entry points, inputs, outputs, error semantics), relationships to original-software objects/data/runtime/numerical semantics, workflow tutorials, known limitations, and the **support table** (for each actually delivered public capability: active inputs, derivative products and semantics, domain, data types and precision, error tolerance, evidence, actual differentiation route, and call, conversion, startup, or resource costs when relevant to user decisions). Quickstart and lightweight examples execute in full in continuous integration; large workflows provide a reproducible runner and run a reasonably scaled-down check through the same code path in continuous integration; full-scale results are produced and recorded by the runner and are not required to run in documentation CI; the documentation states whether each result comes from the scaled-down check or a full run.
- The support table, audit, public interfaces, tests, examples, and implementation agree; capabilities in the support table are subject to independent checking, and capabilities not listed are judged against the audit for scope gaps.
- Every performance or capability claim has matched evidence and unproven observations remain nonclaims; licenses and provenance for the original software, dependencies, code, data, and literature are respected and recorded.

Passing this mission establishes the package only within its explicit declared scope. It does not establish coverage of all {{SOFTWARE}} functionality or universal superiority of any implementation route.

## Constraints and non-goals for this software line

`constraints` in `problem.toml` records only the objective external boundaries of this software line (license, available platforms, data access, security, definite compute limits) and must not prescribe an API, differentiation route, or capability scope. `non_goals` may list explicit, narrow, currently excluded capabilities reviewed as part of the Problem; it must not use broad phrasing such as "all complex features" or "non-core interfaces", nor be used to skip auditing adjacent capability families. A non-goal means "not required now", not "infeasible"; "unaudited" must not be written as "infeasible".

## Pinned original software

- Software: {{SOFTWARE}} {{VERSION}}
- Source: <{{REPOSITORY}}>
- Commit: `{{REVISION}}`
- License: {{LICENSE}}
