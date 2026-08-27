# {{SOFTWARE}} references and discovery pointers

This file is non-normative. Its pointers feed the differentiation audit required by `README.md`; they do not fix package scope, public API, implementation route, problem scale, workflows, or acceptance cases, and they do not form the coverage denominator. That denominator is the audit the developer derives from the original software itself.

## Pinned original software

- Source repository: <{{REPOSITORY}}>
- Version: {{VERSION}}
- Commit: `{{REVISION}}`
- License: {{LICENSE}}

## Official documentation and examples

Direct links to the pinned software's documentation, API reference, test suite, tutorials, and examples. The developer systematically surveys the whole at the level needed to build the capability-family inventory (documentation structure, the organization of examples and tests) and reads in depth the parts relevant to included families, adjacent families, and the main numerical kernels; this list is an entry point and does not replace direct investigation.

-

## Primary literature and real uses

Populate this section with direct links to primary papers, public research code, and reproducible studies relevant to how the original software is actually used or to important downstream problems it could support.

Each pointer is a link plus one line saying **what it evidences**: a capability family, a parameter researchers actually vary, an observable they report, an existing derivative or adjoint asset, or a downstream use type. Do not describe how to run it, its inputs and outputs, or its scale; deriving those is the developer's job.

Any number of pointers is fine. However few there are, a pointer is only a discovery lead and never a basis for scope; the developer must actively continue researching beyond this list.

-

## Evidence discipline

- A pointer is a discovery seed until its relevance has been checked directly against the pinned version.
- Claims that a paper or workflow uses {{SOFTWARE}} require direct evidence.
- Output produced by the implementation under test is not independent evidence for its own expected values.
- Pointers do not require the developer to reproduce every listed use and do not limit exploration beyond this list.
