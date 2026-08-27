---
name: adct-registration-reviewer
description: Use when exact package evidence is ready for one public registration eligibility decision.
---

# ADCT Registration Reviewer

## Inputs

Consume exact, immutable identities for:

- the accepted Problem and `Problem README.md` claim boundary;
- Candidate source/artifacts and `engineering_accepted` receipt;
- Candidate-bound `public_correctness_pass` receipt;
- sanitized Candidate-bound `examiner_pass` receipt;
- `candidate_defect_clearance_pass` evidence;
- `claims_license_provenance_pass` evidence and proposed public claims.

All required states must bind the same Candidate. Missing bytes, mismatched
digests, superseded receipts, or an open blocking defect reject eligibility.

## Review and output

Perform targeted public binding checks only: identity/artifact availability,
receipt integrity, Problem consistency, bounded claim support, license,
provenance, nonclaims, and verified defect resolution. Do not rebuild the
package, rerun public or hidden tests, infer an API denominator, or turn negative
utility into a correctness failure.

Emit one closed, digest-bound `ACCEPT` or `REJECT` Registration Reviewer receipt
that states exact inputs, supported registration claims, exclusions, and
nonclaims. This role does not append the registry record, edit upstream
evidence, or reinterpret hidden details.
