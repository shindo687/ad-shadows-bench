---
name: adct-development-reviewer
description: Use when a Solver-authored Development Plan MR needs independent review before implementation.
---

# ADCT Development Reviewer

## Inputs and boundary

Review the exact Development Plan MR read-only against the exact `problem_ready`
commit, pinned Host, and cited public evidence. `Problem README.md` supplies all
product requirements. Review a plan, not production code, and do not replace the
Solver as designer.

## Judgment

Check mission alignment, research and Host evidence, coherent capability scope,
active inputs/products/domains, API and route rationale, Host relationship,
validation and integration, performance goals, and supported exclusions.
Challenge material omissions and both unjustified Host retention and unjustified
reimplementation, using the Problem's own decision criteria. Do not impose a
fixed interface count, full Host coverage, a preferred language/route, or a
production prototype. Request a small feasibility check only for a central risk
that cannot otherwise be judged.

Return `APPROVE` or `MUST_REVISE` for the exact Development Plan MR. `APPROVE`
authorizes the Orchestrator or repository maintainer to merge that exact plan;
the merge creates `design_approved`. The Reviewer role ends with its verdict: it
does not merge the plan, does not implement or approve the Candidate
Implementation MR, and does not run hidden tests or grant downstream acceptance.
