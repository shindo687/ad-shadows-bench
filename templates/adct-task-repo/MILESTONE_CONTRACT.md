# {{TASK_ID}} — public milestone contract

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

## 1. Contract principle

Milestones inspect delivery states, not the candidate's process or chosen
implementation method. This file defines only candidate-visible delivery-state
expectations and disclosures. Public prose is explanatory and is not itself
evidence of a pass.

## 2. Authorized milestone sequence

Replace every row with the owner-authorized sequence. Do not inherit milestone
names, check classes, or disclosures from another task.

| Milestone ID | Required delivery state | Public check class | Explicit non-check | Candidate-visible disclosed fields |
|-|-|-|-|-|
| `{{MILESTONE_ID}}` | `{{DELIVERY_STATE}}` | `{{PUBLIC_CHECK_CLASS}}` | `{{EXPLICIT_NON_CHECK}}` | `{{PUBLIC_DISCLOSED_FIELDS}}` |

## 3. Public submission policy

- attempt policy: `{{PUBLIC_ATTEMPT_POLICY}}`
- evaluator-defect/non-consuming rule: `{{EVALUATOR_DEFECT_NON_CONSUMING_RULE}}`
- delivery freeze: `{{DELIVERY_FREEZE_RULE}}`
- disclosure rule: `{{CANDIDATE_VISIBLE_DISCLOSURE_RULE}}`

## 4. Milestone-specific non-claims

For `{{MILESTONE_ID}}`, the delivered state does not establish:
`{{MILESTONE_SPECIFIC_NONCLAIMS}}`.

## 5. External evaluator/custody ownership

Any receipt is owned by the external evaluator/custody contract. This public
file defines no receipt structure or internal governance.
