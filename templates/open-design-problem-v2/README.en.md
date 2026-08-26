# Research AD Problem Brief: replace title

AD means automatic differentiation. This file is a non-normative synchronized translation of `README.md`. If the files diverge, README.md governs and this translation must be repaired. The brief
defines research outcomes and boundaries, not Candidate function names,
interface counts, differentiable-parameter packing, or implementation routes.

## Research mission

Explain what the host software enables and which inference, sensitivity,
inverse-design, optimization, uncertainty, or new research capability AD should
make possible.

## Current users and workflows

- Primary users:
- Current languages, objects, data, and workflows:
- Host objects or workflows worth preserving:
- Agent/optimizer consumption:

This context helps the Solver assess usability, migration, copying, and startup
cost. It does not constrain implementation language, core architecture, or main
API; Julia, Python, C++, Rust, or mixed designs remain open.

## Research quantities and outcomes

Describe the continuous parameters researchers change, observables they need,
downstream decisions, and nonsmooth boundaries. These are outcome goals, not a
predefined API.

## Workflow seeds

List a small number of paper, official-example, or real-research seeds. For each,
record provenance, host execution, inputs/outputs, why AD helps, and whether it
is a reproduction or compact adaptation. Seeds guide discovery. They are not required cases or an interface denominator. The Solver must continue discovery and
may expand, combine, or replace seeds after source verification, explaining the
decision in `DESIGN.md`.

## Capability and efficiency direction

State what should improve over no AD: complete gradients, host evaluations,
optimizer outcomes, parameter scaling, memory, reachable size, or a previously
infeasible capability. Benchmarking determines observed results.

## Minimum delivery

- Installable research package;
- coherent API suited to research use;
- thin Python optimizer/agent handoff;
- value and AD correctness for every claimed public capability;
- human README, end-to-end research example, and honest limitations.

## Constraints

Record license, platform, dependency, data, compute, and safety boundaries.

## Non-goals

State what this release need not solve. Do not convert unreviewed surfaces or a
legacy interface inventory into an implicit completion contract.
