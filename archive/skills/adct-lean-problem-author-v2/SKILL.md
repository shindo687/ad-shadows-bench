---
name: adct-lean-problem-author-v2
description: Use when a new research AD package needs an interface-neutral Problem Brief or a fresh Problem Review.
---

# ADCT Lean Problem Author v2

## Outcome

Produce a short research task that an autonomous Solver can understand and
start. The Problem Brief freezes mission and boundaries, not the Candidate API.
AD means automatic differentiation; Host means the pinned original research
software.

## Author

1. Work in the stable `<software>-ad-problem` repository. Instantiate
   `templates/open-ad-problem` without adding governance
   files. Its four files are `README.md`, `README.en.md`, `problem.toml`, and
   `REFERENCES.md`. README.md is normative; English is its synchronized
   non-normative translation.
2. In `problem.toml`, record only problem identity, exact Host source/version and
   license, and minimal delivery flags.
3. In the brief, explain current users and workflows, research mission, why AD matters,
   continuous quantities and observables of interest, representative workflow
   seeds, utility direction, constraints, minimum delivery, and non-goals.
   Describe outcomes in domain language; do not design names, signatures,
   parameter packing, derivative call layout, routes, implementation language,
   or package architecture. Existing usage is design context, not a constraint.
   State the project-wide interoperability goal without designing the package:
   a clear Python/JAX differentiable interface, no pure-JAX-backend mandate,
   and an evidence-backed exception to JAX-transformation interoperability that
   preserves a clear Python consumer interface. Host reuse is not mandatory:
   require the Candidate to evaluate
   reliable reuse opportunities and document the chosen Host relationship
   without preselecting an integration route.
4. In `REFERENCES.md`, cite official Host material and primary papers. Bohrium LKM may
   discover additional questions and workflows, but material claims require a
   primary source or official Host support. Record Host replay, independent
   checks, and no-AD/scaling ideas when available. Evidence is navigation and provenance, not acceptance.
5. Label adaptations honestly. Workflow seeds are starting points, not required cases.
   The Solver must continue discovery and may expand, combine, or replace
   seeds when verified research better serves the mission. An incomplete workflow
   pool, missing LKM, or
   unfinished benchmark does not block a coherent brief; it narrows evidence
   and future claims.

Set `problem_ready` only when the Host identity is unambiguous, the bilingual
mission is coherent, constraints are actionable, evidence supports the stated
motivation, and a Solver can begin discovery and prototyping without inventing
the task. Do not wait for Candidate interfaces, exhaustive Host audit, complete
oracles, performance numbers, or hidden Examiner material.

Normal brief narrowing belongs to the Author. Ask the owner only for conflicting
goals, missing Host authority, licensing uncertainty that blocks use, or a real
mission expansion.

## Fresh Problem Reviewer

Review the exact four-file commit read-only. Check bilingual precedence, Host
identity, coherent mission, current-user context, explicit hard boundaries,
traceable motivation, and interface neutrality. Label existing Host-only evidence.
Reject contradictions, missing Host authority, unsupported motivation, a
disguised API contract, unverified Candidate/performance/Benchmark/acceptance
claims, or ambiguity so severe that the Solver must invent the research mission.
Problem Review does not require a complete workflow pool, Host replay, oracle,
performance result, hidden case, or Candidate API.

Return `ACCEPT` (`problem_ready`), `MUST_FIX`, or `BLOCKED_INPUT`. Problem Review
does not accept a Candidate, benchmark, Examiner, utility result, or registration.
