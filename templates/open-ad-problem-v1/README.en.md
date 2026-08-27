# {{SOFTWARE}} Automatic-Differentiation Package Development Mission (v1)

This file is the product brief. `README.md` is the normative Chinese version; keep both versions synchronized and correct any divergence.

## Mission

Using the pinned version of {{SOFTWARE}} below, develop a correct, installable, maintainable automatic-differentiation (AD) package that is useful in real research or engineering work.

The developer should inspect the public API, source, official documentation, tests, examples, and relevant literature for {{SOFTWARE}}, then autonomously design the capability scope, public interface, implementation language, software architecture, and differentiation methods. This brief fixes product goals and minimum quality boundaries; it does not freeze an interface list, signatures, data formats, implementation route, or derivative products.

The goal is not to mechanically add a few derivative functions. It is to deliver a coherent software product with material capability improvement over the original software. Improvement may arise from new sensitivity, inference, design, calibration, control, composed workflows, better scaling, lower computational cost, or other uses discovered by the developer. These are possible directions, not limits on research or design.

## Product principles

### Primary user ecosystem

The primary calling style should fit the primary user ecosystem and real workflows of {{SOFTWARE}}. The developer may retain the original domain objects and interface conventions or, with a sound rationale, adopt representations better suited to differentiation and composition. The task requires no particular language, framework, runtime, or cross-language interface.

### Autonomous design and public API naming

The developer autonomously designs the public API. No fixed names, signatures, interface count, or parameter layout are imposed. Names should follow normal conventions in the chosen ecosystem, express domain meaning that users can understand, remain internally consistent, and clearly separate public entry points declared as supported from implementation details. Names and documentation must not imply support for original-software capabilities, object compatibility, or numerical semantics that the package does not actually provide.

When explicit value, derivative, gradient, sensitivity, adjoint, or other differentiation entry points are provided, their names should communicate their real meaning. The task does not require redundant wrappers for the same capability.

### Original-software reuse and reimplementation

The developer should evaluate whether the original domain objects, numerical implementation, tests, workflows, and derivative assets can be reused reliably. Direct calls, wrappers, bindings, translation, functionalization, native differentiation, implicit differentiation, bounded reimplementation, and other reliable approaches are all allowed. There is no prescribed technical priority; decisions should follow correctness, user value, performance, maintainability, and ecosystem compatibility.

The formal documentation must state where values and derivatives execute, whether the original software is required at runtime, which semantics match the pinned original, and which are intentionally different or valid only on a bounded domain. A reimplementation, approximation, or alternative semantics must not be presented as if the original software itself had gained the same capability.

### Scope and value

The package need not cover the entire {{SOFTWARE}} API, but its public scope should form a coherent usable product rather than serve one isolated demonstration. The developer should choose scope from target user problems and executable evidence, then clearly document supported behavior, domains, important limitations, and plausible future extensions.

## Final delivery

The final repository should contain an implementation installable in its declared environment, source, licenses and provenance, reproducible dependencies, tests with substantive assertions, and at least one realistic non-toy end-to-end workflow.

### README

The README should let a user with no project context understand the relationship to {{SOFTWARE}}, install the package, run a shortest realistic example, and find the main capabilities, limitations, and formal software documentation.

### Formal software documentation

After implementation, provide navigable formal software documentation appropriate to the chosen ecosystem. The developer chooses the documentation tooling and layout, but the content should cover:

- installation, environments, and getting started;
- a User Guide and realistic modes of use;
- an API Reference for public entry points declared as supported, inputs, outputs, and error semantics;
- mathematical meaning of values and derivatives, active inputs, domains, and accuracy boundaries;
- relationships to pinned original objects, data, runtime, and numerical semantics;
- at least one complete tutorial or research/engineering workflow;
- performance, conversion, startup, or resource costs relevant to user decisions;
- known limitations, unsupported capabilities, licenses, provenance, and implementation architecture needed by maintainers.

Documentation, public interfaces, examples, tests, and implementation must agree. A design draft or internal development record does not replace final user and developer documentation.

## Correctness and testing

All claimed public numerical capabilities, values and derivatives must be correct within their documented domains, data types, error tolerances, and failure boundaries. When semantics match, compare against the pinned {{SOFTWARE}} version. Otherwise use an independent mathematical, numerical, analytic, invariant, or cross-implementation reference and explain its independence. Expected results must not be circularly generated by the path under test.

The developer chooses the test organization. Claimed public behavior and important failure paths should be covered at suitable unit, component, integration tests, and workflow levels. The task does not require one test file per interface or a fixed test count. Imports, construction, success statuses, or calls without numerical or domain assertions do not alone establish correctness.

The actual use of automatic differentiation, analytic rules, native differentiation, adjoints, implicit differentiation, bridges, approximations, or fallbacks must be described accurately. Finite differences may be an independent check or comparison baseline, but must not be silently wrapped and claimed as automatic differentiation.

At least one reproducible non-toy end-to-end workflow must use realistic upstream input and an actual downstream calling mode to establish one concrete capability improvement. The documentation should explain why the input or problem scale and downstream use are representative, identify a baseline matched to the claim, and report a measurable outcome. Performance, scaling, or capability comparisons require a matched comparator and reproducible evidence. Negative and uncertain findings must be retained rather than rewritten as positive conclusions.

## Working checklist

- Read the pinned {{SOFTWARE}} public API, source, official documentation, tests, and representative workflows; do not infer numerical semantics from names alone.
- Identify primary users, target problems, and intended capability improvement, then select a coherent scope large enough to form a software product.
- Autonomously choose the public interface, primary ecosystem, architecture, and differentiation methods; check that public API naming is consistent, honest, and discoverable.
- Compare reuse, wrapping, binding, functionalization, and reimplementation, and confirm that values and derivatives refer to the same declared numerical semantics.
- Complete an installable implementation, realistic examples, and formal software documentation; update the documentation whenever public behavior changes.
- Validate claimed values, derivatives, domains, and failure boundaries with references independent of the path under test.
- Run unit, component, integration, and workflow tests with substantive assertions; retain failures, negative findings, and uncertainty.
- Run at least one realistic non-toy end-to-end workflow and make capability-improvement claims only when matched evidence exists.
- Before delivery, check clean-environment installation, reproducible dependencies, licenses, provenance, public interfaces, and documentation consistency.

## Final acceptance boundary

- The package installs, imports, or loads according to its ecosystem conventions in a clean declared environment and runs the documented examples.
- Public API, documentation, tests, examples, and implementation agree; naming is clear and does not overstate original-software compatibility.
- Every public numerical and derivative claim has independent, reproducible correctness evidence matched to its declared scope.
- Tests can detect substantive numerical, derivative, domain, and error-semantics defects rather than only successful invocation.
- At least one realistic end-to-end workflow supports a concrete, reproducible capability-improvement conclusion.
- Every performance or capability claim has matched evidence; unproven observations remain nonclaims.
- Licenses and provenance for the original software, dependencies, code, data, and literature are respected and recorded.

Passing this mission establishes the package only within its explicit declared scope. It does not establish coverage of all {{SOFTWARE}} functionality or universal superiority of any implementation route.

## Pinned original software

- Software: {{SOFTWARE}} {{VERSION}}
- Source: <{{REPOSITORY}}>
- Commit: `{{REVISION}}`
- License: {{LICENSE}}
