# {{TASK_ID}} — public milestone contract

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

## 1. Contract principle

Milestones inspect delivery states, not the candidate's process or chosen
implementation method. Each receipt is machine-readable and binds to the exact
submitted bytes. Public prose is explanatory and is not itself evidence of a
pass.

## 2. Authorized milestone sequence

Replace every row with the owner-authorized sequence. Do not inherit milestone
names, attempt counts, retry rules, or evaluation categories from another task.

| Milestone ID | Required delivery state | Public checks | Explicit non-checks | Candidate-visible receipt fields |
|-|-|-|-|-|
| `{{MILESTONE_ID}}` | `{{DELIVERY_STATE}}` | `{{PUBLIC_STRUCTURAL_OR_SCIENTIFIC_CHECK_CLASSES}}` | `{{WHAT_THIS_MILESTONE_DOES_NOT_ESTABLISH}}` | `{{PUBLIC_RECEIPT_FIELDS}}` |

Final submission policy:

- attempt limit: `{{OWNER_AUTHORIZED_ATTEMPT_POLICY}}`
- evaluator-defect handling: `{{AUTHORIZED_NONCONSUMING_FAILURE_POLICY}}`
- modification cutoff: `{{DELIVERY_FREEZE_RULE}}`
- disclosure policy: `{{PUBLIC_FAILURE_LOCALIZATION_WITHOUT_PRIVATE_VALUES}}`

## 3. Receipt skeleton

The exact schema must be separately frozen before use. This object is only an
authoring checklist and contains no result.

```json
{
  "milestone": "{{MILESTONE_ID}}",
  "bound_to": {
    "artifact": "{{PUBLIC_ARTIFACT_PATH}}",
    "sha256": "{{ARTIFACT_SHA256_AT_EVALUATION_TIME}}"
  },
  "candidate": "{{NONIDENTIFYING_CANDIDATE_REFERENCE}}",
  "environment_digest": "{{AUTHORIZED_DIGEST_FORMAT}}",
  "checks": "{{AUTHORIZED_PUBLIC_CHECK_RECORDS}}",
  "verdict": "{{AUTHORIZED_VERDICT_ENUM}}",
  "failed_ids": "{{AUTHORIZED_PUBLIC_FAILURE_IDS}}",
  "timestamp": "{{TIMESTAMP_FORMAT}}",
  "machine_fingerprint": "{{AUTHORIZED_FINGERPRINT_FORMAT}}"
}
```

## 4. Receipt discipline

- Bind receipts to exact artifact bytes with the authorized digest algorithm.
- Amend append-only: preserve the prior digest and prior verdict.
- Separate deterministic comparison fields from custody identity digests.
- State how environment and machine identities are canonicalized before any
  non-placeholder receipt is issued.
- Never place private windows, configurations, references, workflows, timing
  samples, or signed material in this public repository.

## 5. Non-claims

- A structural milestone does not establish numerical correctness.
- A finite public smoke fixture does not establish domain coverage.
- A machine-readable receipt is not scientific acceptance or public release
  unless a separate named authority explicitly says so.
