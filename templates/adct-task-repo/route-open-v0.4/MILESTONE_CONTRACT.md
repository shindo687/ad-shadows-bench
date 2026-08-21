# {{TASK_ID}} — route-open public final-delivery contract

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

## 1. Single official checkpoint

This task has exactly one official checkpoint: `final`. No other official
checkpoint is defined. The contract inspects the final delivery state, not the
candidate's process or selected implementation route.

| Checkpoint | Required delivery state | Public check class | Explicit non-check | Candidate-visible disclosed fields |
|-|-|-|-|-|
| `final` | `{{FINAL_DELIVERY_STATE}}` | `{{FINAL_PUBLIC_CHECK_CLASSES}}` | `{{FINAL_EXPLICIT_NON_CHECKS}}` | `{{FINAL_PUBLIC_DISCLOSED_FIELDS}}` |

## 2. Submission prerequisites

- `python3 route-open-v0.4/verify_scope_v0_4.py --scope PACKAGE_SCOPE.json`
  must exit zero under exact `jsonschema==4.25.1`, and the scope must be frozen.
- `python3 route-open-v0.4/verify_route_contract.py --scope PACKAGE_SCOPE.json
  --policy ROUTE_POLICY.json --task-only` must exit zero.
- `route-open-v0.4/sanity_check_route_open.py` must exit zero against the delivered candidate,
  public smoke fixture, frozen scope and policy, and candidate-authored
  `ROUTE_DECLARATION.json`. If a frozen consumer requires framework-native
  composition, this includes the task-instantiated real framework probe.
- `{{PUBLIC_VALIDATOR_COMMAND}}` must exit zero before a final submission is
  accepted for evaluation.
- Successful prerequisites are not official checkpoints or correctness results.

## 3. Final-attempt policy

- The final-submission limit is exactly **3 attempts**.
- A failure attributed to a task-statement or evaluator-side defect does not
  consume an attempt, under `{{PUBLIC_DEFECT_ATTRIBUTION_RULE}}`.
- Delivery freeze: `{{FINAL_DELIVERY_FREEZE_RULE}}`.
- Candidate-visible disclosure rule: `{{FINAL_DISCLOSURE_RULE}}`.

## 4. Final-specific nonclaims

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
