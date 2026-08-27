# {{SOFTWARE}} Automatic-Differentiation Package Development Task

`README.md` is the normative task description; this file is its equivalent English version. If they diverge, `README.md` governs and this translation must be corrected.

## Goal

Develop a correct, installable, efficient, and genuinely useful automatic-differentiation (AD) package for the pinned version of {{SOFTWARE}}.

Study {{SOFTWARE}}'s public API, source code, official documentation, examples, and relevant literature directly, then independently research, design, and implement the package's capabilities, interface, implementation language, architecture, and differentiation methods. This document defines the product goal and minimum quality boundary without freezing an interface list or implementation route in advance.

The goal is not merely to add a few derivative calls, but to deliver a material capability improvement over the original software. Improvement may make previously impractical tasks possible, improve scaling, reduce computational cost, integrate more naturally with optimization and automation, or enable other uses discovered by the developer. These are examples only: they do not constrain the direction, and raw runtime speed is not the only valid improvement.

## Design principles

- **Users and interface:** The package should be designed for {{SOFTWARE}}'s main users and real workflows. Its primary interface may preserve the original software's domain objects and usage patterns or adopt a representation, language, or architecture better suited to automatic differentiation. `DEVELOPMENT.md` must explain the relationship to the original software, required data conversions or code changes, and the effects of this choice on correctness, capability, efficiency, usability, and maintainability.

- **Python/JAX interoperability:** Unless `DEVELOPMENT.md` provides reviewable evidence that a JAX facade would materially harm correctness, ecosystem compatibility, performance, or maintainability, the package must also expose a JAX-compatible Python value/derivative interface so that its claimed continuous numerical capabilities compose with JAX transformations, optimizers, and automated agents; no separate facade is needed when the primary interface already satisfies this requirement. The implementation need not use pure JAX: it may use the original-software runtime, custom derivative rules, implicit differentiation, native adjoints, or another reliable route. Under the exception, the package must still provide a documented, Python-callable value and derivative interface that optimizers or automated consumers can use without relying on package internals, verified by at least one runnable example. Documentation must state supported capabilities and transformations, data conversion, error semantics, and startup, data-movement, and runtime costs.

- **Reuse and reimplementation:** First evaluate which original-software domain objects, data models, numerical implementations, tests, and workflows can be reused reliably. Reuse is not mandatory. When analysis or evidence shows that scoped reimplementation of identified continuous numerical capabilities can provide more reliable or independently verifiable AD, stronger composability, performance, usability, or maintainability, the developer may choose it. `DEVELOPMENT.md` must explain what is reused, wrapped, translated, or reimplemented; what compatibility users may rely on; and where explicit conversion or code changes are required. A reimplementation or approximation must not be presented as a direct AD extension of the original software.

## `DEVELOPMENT.md`

Before large-scale implementation, the developer must produce and maintain an independently reviewable `DEVELOPMENT.md` as the design baseline. A reader with no access to project chat or private reasoning should be able to understand and evaluate the plan from this task, `DEVELOPMENT.md`, and the public evidence it cites.

In this task, “public interface” means a user-facing entry point explicitly documented as supported; it excludes internal helpers and incidental exports that are not claimed as supported.

`DEVELOPMENT.md` must at least explain:

- **Users, problems, and opportunities:** how the original software is normally used, the target research or engineering problems, possible downstream applications, and the capability improvements expected from AD. `REFERENCES.md` is only a starting point; the developer should investigate further and need not remain within its examples.
- **Capability scope and choices:** the important numerical capabilities grouped by capability family; which are planned, deferred, or unsuitable for direct differentiation; and concrete reasons. The audit prevents important feasible capabilities from being overlooked but does not require an exhaustive per-symbol ledger or a fixed interface count.
- **Public interface and differentiation semantics:** the proposed primary calling convention and representative examples; differentiable inputs, outputs, shapes and data types, valid domains, tolerances, error boundaries; and the planned value, JVP, VJP, Jacobian, HVP, higher-order, or other derivative products. Choices should be justified by input/output scale and actual uses; implementing every product is not required.
- **Relationship to the original software and technical approach:** the reuse, bridge, translation, or reimplementation boundary; compatibility and explicit conversions; proposed language, architecture, and AD methods; material technical risks and necessary feasibility checks; and license and provenance considerations. A small prototype is only for a central risk that cannot be judged from source, official behavior, literature, algorithm analysis, or available AD primitives; it is not a default gate.
- **Primary ecosystem and Python/JAX interoperability:** how the design satisfies the primary-ecosystem and Python/JAX requirements above, including claimed transformations, a documented Python-callable value and derivative interface usable without relying on package internals, error semantics, and startup, data-movement, and runtime costs; a JAX exception requires reviewable evidence.
- **Validation and capability-improvement plan:** how every proposed public interface will be checked for values, derivatives, valid domains, data types, tolerances, and error boundaries; which results use the pinned original software and which use independent mathematical or numerical references, including the source of their independence; how integration tests cover the public surface; and how at least one real end-to-end workflow or optimizer consumer validates composition. The plan must state use-appropriate no-AD controls and capability-improvement measures in advance, while allowing material changes to be updated with reasons. Planned performance is not an established result.
- **Limitations and material decisions:** unsupported capabilities, unresolved risks, important rejected alternatives and reasons. During implementation, record only changes that materially affect capability scope, the public interface, the technical route, or validation conclusions; do not turn the document into a log of every attempt.

Supporting design or evidence files may be linked, but `DEVELOPMENT.md` remains the entry point for the current plan. Approval does not prove the final implementation correct or make the proposed interface immutable. The final document must explain material changes and agree with the actual package, tests, and public claims.

## Working checklist

- Study {{SOFTWARE}}'s public API and the important numerical capabilities behind it, using source, public tests, official examples, regression cases, and real workflows. Do not infer semantics from names, and do not mechanically mirror every function.
- Search the original-software materials and broader literature for applications and capability-improvement opportunities. The supplied references must not limit the developer from finding better problems or designs.
- Review capabilities by family as suitable for AD, needing more evidence, or unsuitable for direct differentiation, and keep testing whether the proposed public scope is useful and coherent.
- Use input/output scale, target workflows, and downstream consumers to choose derivative products and implementation methods. No forward, reverse, higher-order, or other route is prescribed.
- Evaluate reliable reuse against scoped reimplementation, using a small prototype only for a central risk that cannot otherwise be judged.
- Implement clear, installable public interfaces, user documentation, and realistic examples consistent with `DEVELOPMENT.md`, and update the document after material design changes.
- Give every public interface unit tests appropriate to its semantics, and make the integration tests collectively cover the entire public surface. Interfaces that produce numerical or domain results require corresponding assertions; imports, object construction, success statuses, smoke calls, or calls without result assertions do not establish coverage.
- Validate every public numerical capability and claimed derivative product for correctness, valid domains, data types, tolerances, and error boundaries. Expected results must not come from the implementation path under test, and the reference path's independence in data, implementation, or derivation must be stated; a JAX facade also verifies every JAX transformation it explicitly claims.
- Run realistic end-to-end examples and collect capability-improvement or performance evidence that matches the actual claims. Unsupported observations cannot become positive conclusions, and negative or uncertain results remain visible.

## Final acceptance

- The package installs and runs from its documentation in a clean declared environment, with reproducible dependencies and installation steps.
- A user-facing README lets someone without project context understand the relationship to the original software, install the package, and run a realistic example.
- The README, `DEVELOPMENT.md`, public interface, tests, and implementation agree and clearly state supported capabilities, differentiable inputs, outputs, derivative products, valid domains, data types, tolerances, required conversions, and unsupported boundaries.
- Every public numerical capability and claimed derivative product must be correct within its declared domain, data types, and tolerances, and supported by the necessary numerical, derivative, and boundary tests. When semantics match, compare with the pinned {{SOFTWARE}} version; otherwise use an independent mathematical or numerical reference and state the source of independence. Validate derivatives with analytic relations, directional finite differences, forward/reverse inner-product identities, domain invariants, or another independent method.
- Every public interface has appropriate unit tests and is covered by at least one meaningful integration scenario with numerical or domain assertions.
- At least one reproducible, non-toy end-to-end workflow or optimizer consumer must use real upstream inputs and an actual downstream consumer and provide reproducible evidence for at least one specific material-capability-improvement claim using the use-appropriate no-AD control and measures stated in `DEVELOPMENT.md`; isolated derivative calls do not satisfy this requirement.
- The public scope must support the target user problem and the end-to-end workflow above while making evidence-based choices about related capability families that are valuable for AD and technically feasible; it must not minimize the interface merely to pass one example. No interface quota or full-API coverage is required. Any omitted family shown by official documentation, source, examples, relevant literature, or target workflows to be important and feasible requires a concrete, reviewable reason for deferral.
- The primary calling convention and Python/JAX interoperability satisfy the requirements above. Under a JAX exception, a documented, Python-callable value and derivative interface and its runnable consumer example remain required.
- Every performance or capability-improvement claim has reproducible, matching comparison evidence. Not every interface must be faster. Negative or uncertain results cannot support a positive claim, but they do not automatically fail a package that demonstrates material improvement in another way.
- The actual use of automatic differentiation, analytic rules, adjoints, implicit differentiation, bridges, or other methods is described accurately. Finite-difference baselines or silent fallbacks must not be presented as automatic differentiation.
- The licenses of the original software and all dependencies, code, and data are respected, with necessary provenance retained.

## Pinned original software

- Software: {{SOFTWARE}} {{VERSION}}
- Source: <{{REPOSITORY}}>
- Commit: `{{REVISION}}`
- License: {{LICENSE}}
