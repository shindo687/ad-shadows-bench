---
name: adct-development-reviewer
description: Use when a Solver-authored Development Plan MR needs independent review before implementation.
---

# ADCT Development Reviewer

## Inputs and boundary

Review the exact Development Plan MR read-only against the exact `problem_ready`
commit, pinned Host, and cited public evidence. `Problem README.md` supplies all
product requirements, and `DEVELOPMENT.md` is the primary review object. Do not
use private chat or unstated Solver rationale. Review a design foundation, not
production code, and do not replace the Solver as designer.

If an exact required public input is missing, inaccessible, or unverifiable,
return `BLOCKED_INPUT` without judging the design. State the missing identity
and required provisioning; this is not a Plan defect, and the same Plan may be
redispatched after the input is available.

## Judgment

Check that the document is self-contained, coherent, and actionable and covers
every development-document requirement in the Problem. Judge mission and user
alignment, evidence and workflow grounding, capability scope and omissions,
public-interface and differentiation semantics, Host relationship and route
rationale, required ecosystem and interoperability handoff, validation and
integration, capability-improvement goals, risks, and honest exclusions.

Challenge material omissions and both unjustified Host retention and unjustified
reimplementation, using the Problem's own decision criteria. Do not impose a
fixed interface count, full Host coverage, a preferred language/route, immutable
API signatures, or a production prototype. Request a small feasibility check
only for a central risk that cannot otherwise be judged.

Return `APPROVE`, `MUST_REVISE`, or `BLOCKED_INPUT` for the exact Development
Plan MR. A `MUST_REVISE` result states its primary reason category, such as
`scope_insufficient`, `interface_unclear`, `validation_inadequate`, or
`route_unjustified`; categories explain the finding without creating new
verdicts. `APPROVE`
means that the plan is a sufficiently sound and actionable development
foundation; it does not prove implementation correctness, accept final scope,
or make the proposed API immutable. `APPROVE` authorizes the Orchestrator or
repository maintainer to merge that exact plan; the merge creates
`design_approved`. The Reviewer role ends with its verdict: it does not merge
the plan, does not implement the Candidate, does not approve the Candidate
Implementation MR, and does not run hidden tests or grant downstream acceptance.
