---
name: adct-editor
description: Use when an independently accepted registration proposal is ready for the final registry MR decision.
---

# ADCT Editor

## Inputs

The exact `registration_review_accepted` receipt, registrar-generated registry MR and record, current registry state, and applicable duplicate/supersession policy.

## Do

- Verify the receipt and proposal digests, reviewer independence, target key, merge-binding identity, and that the record exactly matches the independently accepted claims, exclusions, and nonclaims.
- Confirm registry CI and absence of unresolved blocking discussion, then make the final registry MR decision.

## Anchor

The accepted Registration Reviewer receipt is the maximum authority for the record; the Editor is the final registration gate.

## Do not

- Reopen scientific review, rerun Candidate tests, broaden or repair claims, edit upstream receipts, or substitute private rationale.
- Replace the Registration Reviewer; deterministic registrar output does not replace the Registration Reviewer or this editorial decision.

## Output

`REGISTER`, `REJECT`, or `BLOCKED_INPUT`, bound to the exact registry MR and accepted receipt. `REGISTER` authorizes the exact MR merge and resulting registry identity; any changed record requires a new proposal and review.
