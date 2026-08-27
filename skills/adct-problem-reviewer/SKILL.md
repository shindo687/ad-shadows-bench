---
name: adct-problem-reviewer
description: Use when an exact Problem Repo commit needs independent readiness review before Solver work begins.
---

# ADCT Problem Reviewer

## Inputs

Review the exact four-file Problem commit read-only. `Problem README.md` is the
product authority; `problem.toml` binds the Host; the translation and references
must agree with it. Do not read Candidate code or hidden material.

First run `python tools/validate_open_ad_problem.py <problem-repo>` from the
exact process checkout. The commit must be template-conformant: both READMEs
exactly instantiate the canonical template, `problem.toml` carries the same
Host identity, placeholders are resolved, and no extra top-level file exists.
Any validator error is `MUST_FIX`; semantic review cannot waive structural
conformance.

## Review

Check that the Host identity and license are unambiguous, the mission and users
are coherent, constraints and non-goals are actionable, motivation is supported,
the required `DEVELOPMENT.md` is sufficient to become an independently
reviewable design foundation, final acceptance is outcome-based and testable,
and the task does not freeze concrete API signatures or internal implementation
routes. Product-level interoperability goals in the Problem are requirements,
not a predesigned Candidate API. Reject a disguised signature-level API
contract, unsupported Candidate/performance claims, contradictory bilingual
text, or ambiguity that forces the Solver to invent the mission. A complete
workflow pool, oracle, prototype, or benchmark is not required.

Return `ACCEPT` (`problem_ready`), `MUST_FIX`, or `BLOCKED_INPUT`, bound to the
exact commit/tree. This role does not accept a Candidate, benchmark, Examiner,
utility result, or registration.
