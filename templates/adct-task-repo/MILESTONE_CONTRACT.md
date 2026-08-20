# {{TASK_ID}} — public final-delivery contract

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

## 1. Single official checkpoint

This task has exactly one official checkpoint: `final`. No other official
checkpoint is defined. The contract inspects the final delivery state, not the
candidate's process or chosen implementation method.

| Checkpoint | Required delivery state | Public check class | Explicit non-check | Candidate-visible disclosed fields |
|-|-|-|-|-|
| `final` | `{{FINAL_DELIVERY_STATE}}` | `{{FINAL_PUBLIC_CHECK_CLASSES}}` | `{{FINAL_EXPLICIT_NON_CHECKS}}` | `{{FINAL_PUBLIC_DISCLOSED_FIELDS}}` |

## 2. Submission prerequisites

- `sanity_check.py` must exit zero. For every entry whose public fixture sets
  `native_path_required` to true, that check includes execution of the
  task-instantiated native differentiability probe.
- `python3 verify_scope_schema.py --scope PACKAGE_SCOPE.json` must exit zero
  under exact `jsonschema==4.25.1`, and the scope must be frozen.
- `{{PUBLIC_VALIDATOR_COMMAND}}` must exit zero before a final submission is
  accepted for evaluation.
- Neither successful prerequisite is another official checkpoint or a
  correctness result.

## 3. Final-attempt policy

- The final-submission limit is exactly **3 attempts**.
- A failure attributed to a task-statement or evaluator-side defect does not
  consume an attempt, under `{{PUBLIC_DEFECT_ATTRIBUTION_RULE}}`.
- Delivery freeze: `{{FINAL_DELIVERY_FREEZE_RULE}}`.
- Candidate-visible disclosure rule: `{{FINAL_DISCLOSURE_RULE}}`.

## 4. Final-specific non-claims

Reaching the final delivery state does not establish:
`{{FINAL_SPECIFIC_NONCLAIMS}}`.

The public `G0`, `L1`, `L2`, `L3`, and `L4` categories and non-compensating
`package_built` aggregation are defined in `PACKAGE_QUALITY_CONTRACT_V0.md`.
Examiner implementation is not required for authoring, `task_ready`, or agent
start. Independent examiner calibration is required before official `final`
opens, and all applicable hard gates must pass before `package_built`.

## 5. External evaluator/custody ownership

Any final receipt is owned by the external evaluator/custody contract. This
public file defines no receipt structure or internal governance.
