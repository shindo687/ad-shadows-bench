# {{SOFTWARE}} Automatic-Differentiation Package Development Task

`README.md` is the task description; this file is its equivalent English version. If they diverge, `README.md` governs and this translation must be corrected.

Develop a correct, installable, efficient, and genuinely useful automatic-differentiation (AD) package for the pinned version of {{SOFTWARE}}.

Study {{SOFTWARE}}'s public API, source code, official documentation, examples, and relevant literature directly, then independently research, design, and implement the package's capabilities, interface, implementation language, architecture, and differentiation methods.

The package should by default provide a clear Python/JAX differentiable interface. Inputs and outputs documented as differentiable must participate in the JAX transformations explicitly claimed by the package. This is an interoperability goal for research code, optimizers, and automated tools. It does not prescribe the internal implementation, does not require a pure-JAX backend, and does not require Host objects and numerical cores to be rewritten in JAX. The implementation may reuse or bridge the Host, use custom derivative rules, analytic rules, adjoints, implicit differentiation, a native differentiable implementation, or another accurately documented method. If JAX-transformation interoperability would materially harm correctness, research value, usability, or efficiency, the developer may make an evidence-backed exception. The exception may change the supported JAX transformations but does not waive the clear Python interface; the alternative still exposes documented values and derivatives to research code, optimizers, and automated tools.

The developer must first evaluate which Host domain objects, data models, numerical implementations, tests, and workflows can be reused reliably. Reuse is not mandatory. When analysis, a small prototype, or evidence indicates that scoped reimplementation of identified continuous numerical capabilities can provide more reliable or independently verifiable AD, stronger composability, better performance and scaling, usability, maintainability, or research capability, the developer may choose it. The development documentation must explain the package's relationship with the Host: what is reused, wrapped, translated, or reimplemented; what compatibility users may rely on; and where explicit conversion or code changes are required. A reimplementation or approximation must not be presented as a direct AD extension of the Host.

The goal is not merely to add a few derivative calls, but to deliver a material capability improvement over the original software. Improvement may take the form of making previously impractical tasks possible, improving scaling, reducing computational cost, integrating more naturally with optimization and automation, or enabling other uses discovered by the developer. These are examples only: they do not constrain the direction, and raw runtime speed is not the only valid improvement.

## Working checklist

This checklist and the acceptance criteria below define a minimum quality boundary without requiring unbounded expansion. `DEVELOPMENT.md` systematically audits {{SOFTWARE}}'s public capabilities and records which are included, deferred, or unsuitable for automatic differentiation, with supporting reasons. Completion is judged by the completeness of the investigation, the evidence behind design choices, material capability improvement, and overall coherence—not by a fixed interface count or the first passing checklist run.

- Study {{SOFTWARE}}'s public API systematically and identify the important numerical capabilities behind it. Capabilities may be grouped; do not mechanically mirror every function.
- Decide which capabilities are suitable for automatic differentiation and which involve discrete choices, data handling, presentation, or other operations that should not be differentiated directly. Record the reasoning and questions that still require prototypes.
- Choose derivative capabilities and implementation methods according to actual uses, without a prescribed forward, reverse, higher-order, or other technical route.
- Continue investigating the original software and broader literature for applications and capability improvements. `REFERENCES.md` is only a starting point; its examples may be expanded, replaced, or ignored.
- Use a small prototype only as needed for a central risk that cannot be resolved from source, official behavior, literature, algorithm analysis, or available AD primitives. A prototype is not a default gate before implementation.
- Maintain `DEVELOPMENT.md` throughout implementation. It records API research, literature and applications, attempted designs and prototypes, final choices, test plans, capability-improvement goals, known issues, and current conclusions. For omitted capabilities, explain whether they are unfinished, need further validation, or are genuinely unsuitable for automatic differentiation, with concrete reasons. It is the entry point to the development documentation and may link to supporting documents when useful.
- Use the Host's public-API tests, official examples, regression cases, and real workflows as important references for Host semantics. For behavior claimed as compatible or reused, run or justifiably adapt the relevant tests rather than inferring compatibility from names. This does not require coverage of every Host API.
- Design and implement correctness tests for every proposed public capability. New public interfaces need substantial coverage of values, derivatives, valid domains, error boundaries, and the JAX transformations the package actually claims. Every proposed public interface must be used in at least one meaningful integration scenario, with verifiable numerical or domain assertions showing correct composition with upstream inputs, other capabilities, and downstream results. `DEVELOPMENT.md` maps public interfaces to integration scenarios and their key assertions.

## Final acceptance

- The package installs and runs in its declared environment.
- Every public numerical and derivative capability is correct and has value, derivative, and necessary boundary tests. When semantics match, values are compared with the pinned {{SOFTWARE}} version; otherwise use an independent mathematical or numerical reference. Validate derivatives with analytic relations, directional finite differences, forward/reverse inner-product identities, domain invariants, or another independent method. Expected results must not be generated through the implementation path under test.
- Every public interface has appropriate unit tests and is used in at least one meaningful integration scenario. Integration tests verify composed behavior with numerical or domain assertions; imports, object construction, successful status returns, smoke calls, or calls without result assertions do not establish coverage.
- The package provides a reproducible material capability improvement over the original software, rather than only a few isolated derivative calls.
- The supported capabilities have reasonable breadth and overall coherence, without a predefined interface list, application direction, or quota.
- Acceptance fails when the API audit identifies an important feasible capability family but it has neither an implementation, a validating prototype, nor an evidence-based reason for deferral, or when the final package provides no material capability improvement over the original software.
- A user-facing README lets someone without project context install the package and run a realistic example.
- A clear and consistent Python interface is available to research code, optimizers, and automated tools; the core implementation may use any language.
- The final `DEVELOPMENT.md`, public interface, tests, and implementation are mutually consistent. `DEVELOPMENT.md` explains the design, supported capabilities, validation, remaining limitations, and the validation results for material changes that affected capability scope, interface design, or validation conclusions.
- Performance and capability improvements have reproducible evidence; negative and uncertain results remain visible.
- The actual use of automatic differentiation, analytic rules, adjoints, implicit differentiation, bridges, or other methods is described accurately. Finite-difference baselines or silent fallbacks must not be presented as automatic differentiation.
- The licenses of the original software and all reused dependencies, code, and data are respected.

## Pinned original software

- Software: {{SOFTWARE}} {{VERSION}}
- Source: <{{REPOSITORY}}>
- Commit: `{{REVISION}}`
- License: {{LICENSE}}
