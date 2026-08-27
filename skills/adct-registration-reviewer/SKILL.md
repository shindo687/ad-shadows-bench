---
name: adct-registration-reviewer
description: Use when an exact AD package evidence bundle is ready for a public registration eligibility decision.
---

# ADCT Registration Reviewer

## Inputs

The exact `identity_join_pass`, Problem, merged Candidate and merge-binding receipt, support table, Engineering/Public Benchmark/Examiner receipts, defect status, claims, license/provenance, and registrar-generated registry proposal. All identities must be immutable and mutually bound.

## Do

- Verify identity joins, receipt integrity, merged artifact identity, Candidate CI, blocking Candidate defect clearance, and claim/license/provenance consistency.
- Require every registered support-table row to have passing independent correctness coverage from Public Benchmark, Examiner, or both. A failed row is rejected; an uncovered row remains an explicit nonclaim or exclusion.
- Check that proposed claims equal the independently covered passing rows and that exclusions and nonclaims are complete.

## Anchor

Problem README.md defines the product boundary; independently covered support-table rows define the maximum registrable claim set.

## Do not

- Rebuild the package, rerun hidden tests, invent missing coverage, broaden claims, or edit Candidate bytes, receipts, or the registry proposal; this role does not edit receipts.
- Treat negative or absent utility evidence as a correctness failure.

## Output

`APPROVE`, `MUST_FIX`, or `BLOCKED_INPUT`, bound to every input identity and listing registered claims, exclusions, nonclaims, open or resolved blocking Candidate defect status, and coverage per row. `APPROVE` derives `registration_review_accepted`; it does not merge the registry MR.
