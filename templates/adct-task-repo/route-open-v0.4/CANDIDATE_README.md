# {{TASK_ID}} public route-open task

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

Start with `TASK.md`. It is the candidate-facing human projection of the exact
machine contracts in `PACKAGE_SCOPE.json` and `ROUTE_POLICY.json`. If those
three disagree, stop and report a task defect; do not choose a convenient
interpretation.

## Repository map

- `TASK.md` — scientific objective, quantities, products, boundaries,
  deliverables, exclusions, and nonclaims.
- `PACKAGE_SCOPE.json` — frozen ordered scientific scope and workflow authority.
- `ROUTE_POLICY.json` — task-authored allowed routes per entry/version.
- `ROUTE_DECLARATION.json` — candidate-authored actual route records; absent
  before candidate delivery.
- `smoke_fixture.json` — public legal interface point, never a grading oracle.
- `PACKAGE_QUALITY_CONTRACT_V0.md` and `MILESTONE_CONTRACT.md` — public quality
  categories and final-attempt governance.
- `SOURCE_BOUNDARY.md` and `env-lock.txt` — source provenance and replay
  environment.
- `route-open-v0.4/adapter_spec.py` and
  `route-open-v0.4/route_open_adapter_spec.py` — the public base and explicit
  first-order product protocols.
- `route-open-v0.4/` schemas, validators, and sanity — version-selected public
  mechanics. HVP/Hessian stop with `second_order_adapter_pending` in this slice.

The task may retain root `verify_scope_schema.py`,
`package-scope-v0.schema.json`, and `PACKAGE_SCOPE.example.json` solely as
implementation-only semantic-closure support imported by the v0.4 scope
validator. They are not active task authority, candidate workflow, or a signal
that this task uses v0.3. Root `STATEMENT.md`, root `MILESTONE_CONTRACT.md`,
root `AUTHORING_GUIDE.md`, root `adapter_spec.py`, and root `sanity_check.py`
are not part of the v0.4 candidate surface.

## Candidate workflow

Task-only preflight from the repository root:

```bash
python3 route-open-v0.4/verify_scope_v0_4.py \
  --scope PACKAGE_SCOPE.json
python3 route-open-v0.4/verify_route_contract.py \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --task-only
```

After implementing `{{CANDIDATE_MODULE}}` and writing the exact canonical
`ROUTE_DECLARATION.json`:

```bash
python3 route-open-v0.4/sanity_check_route_open.py {{CANDIDATE_MODULE}} \
  --fixture smoke_fixture.json \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --declaration ROUTE_DECLARATION.json
```

Run `{{PUBLIC_VALIDATOR_COMMAND}}`, then submit only to the single official
`final` checkpoint. Public validation and sanity are zero-scoring prerequisites,
not scientific-correctness or acceptance results.
