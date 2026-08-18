# {{TASK_ID}} — public task statement

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

This public statement defines what a candidate must deliver and what may be
checked. It must not contain private configurations, reference values, grading
windows, timing data, or result material.

## 1. Objective

Build an installable external differentiation package for `{{HOST_NAME}}`
without modifying or forking the host. The package must reproduce the public
quantities frozen in §3 and expose their derivatives through
`adapter_spec.py`.

Author checklist:

- [ ] State the scientific/software objective in host terms, not in terms of a
  preferred AD framework.
- [ ] State whether the task is adapted from literature and do not claim a
  paper reproduction unless that claim is separately warranted.
- [ ] Explain the allowed package boundary and prohibited host modifications.

## 2. Candidate deliverables

The candidate submits:

- an installable/importable package implementing the public adapter protocol;
- value and derivative paths for every declared required entry;
- `declaration.json` with measured, reproducible candidate-side claims;
- a candidate environment imprint for every numerical kernel used; and
- any additional files named by `{{SUBMISSION_MANIFEST_REFERENCE}}`.

Replace this list only with public, machine-checkable deliverables. Do not name
private grader files or internal storage locations.

## 3. Frozen public quantity registry

Replace the example row and repeat it once per entry. Do not leave prose such as
"same as the host" without naming the public callable or an executable public
behavior contract.

| Entry ID | Host callable/behavior | Differentiated input | Other inputs | Input domain | Output space | Units/dtype | Public convention pins |
|-|-|-|-|-|-|-|-|
| `{{ENTRY_ID}}` | `{{HOST_CALLABLE_OR_EXECUTABLE_BEHAVIOR}}` | `{{DIFFERENTIATED_INPUT}}` | `{{ORDERED_CONSTANT_NAMES}}` | `{{VALID_DOMAIN}}` | `{{OUTPUT_SPACE}}` | `{{UNITS_AND_DTYPE}}` | `{{HOST_DEFAULT_OR_EXPLICIT_SETTING}}` |

For each entry, confirm:

- [ ] entry ID and ordered constant names exactly match `adapter_spec.py` and
  `smoke_fixture.json`;
- [ ] differentiable variables and any differentiable "other inputs" are
  explicit;
- [ ] shapes, axes, packing, dtype, units, ordering, normalization, default
  behavior, solver controls, branch/singularity behavior, and invalid-domain
  behavior are either pinned or explicitly declared not applicable;
- [ ] every non-obvious host convention is supported by a public executable
  observation or authoritative documentation;
- [ ] no fixture value, hidden configuration, acceptance window, or reference
  output appears here.

## 4. Adapter boundary

The evaluator calls the candidate only through `adapter_spec.py`. The boundary
must be candidate-implementation-neutral:

- boundary objects are exactly NumPy `ndarray`, NumPy scalar, or Python `int`,
  `float`, `complex`, or `bool`; Python lists/tuples, framework arrays/tracers,
  and custom array objects are not public-boundary values;
- each entry's exact scalar/array dtype is frozen in `smoke_fixture.json` and
  the quantity registry;
- complex or structured-value packing: `{{PACKING_CONVENTION_OR_NOT_APPLICABLE}}`;
- Jacobian axis order: `{{JACOBIAN_AXIS_ORDER}}`;
- factory name: `{{FACTORY_NAME}}`.

The value and Jacobian must describe the same function. Unknown entry names
must fail explicitly; silent fallback is prohibited. Each smoke-fixture entry
freezes a boolean `native_path_required`. A false value requires only the base
`ShadowPackage`; a true value also requires `NativeShadowPackage.framework()`
and `.native()`, with every publicly designated differentiable input connected
to that path.

## 5. Public evaluation disclosure

List evaluation categories only at the granularity authorized for candidates:

| Category | Public purpose | Candidate-visible disclosed fields |
|-|-|-|
| `{{EVALUATION_CATEGORY}}` | `{{WHAT_IS_CHECKED_WITHOUT_PRIVATE_CONFIGURATION}}` | `{{PUBLIC_DISCLOSED_FIELDS}}` |

Rules:

- candidate-declared tolerances, steps, and factual assertions must come from
  candidate measurements and match checks the candidate actually runs;
- correctness and descriptive performance claims must remain distinct;
- private configurations, windows, references, and workflow instances are not
  disclosed through this repository;
- passing `sanity_check.py` is never evidence of numerical correctness.

## 6. Candidate declaration

Freeze the actual schema separately if one is authorized. At minimum, require
the following categories without supplying measured numbers:

```json
{
  "package": {
    "name": "{{CANDIDATE_PACKAGE_NAME}}",
    "version": "{{CANDIDATE_PACKAGE_VERSION}}",
    "native_extension": "{{FRAMEWORK_METADATA_IF_REQUIRED_OR_NOT_APPLICABLE}}"
  },
  "environment": "{{CANDIDATE_ENVIRONMENT_IMPRINT}}",
  "boundary_convention": "{{DECLARED_PACKING_AND_DERIVATIVE_CONVENTION}}",
  "entries_detail": {
    "{{ENTRY_ID}}": {
      "host_callable": "{{PUBLIC_HOST_CALLABLE}}",
      "measured_at": "{{REPRODUCIBLE_CANDIDATE_CONFIGURATION}}",
      "value_check": "{{MEASURED_CANDIDATE_CHECK_RECORD}}",
      "gradient_checks": "{{SEPARATELY_MEASURED_CHECK_RECORDS}}",
      "declared_facts": "{{MACHINE_REPRODUCIBLE_FACT_RECORDS}}"
    }
  },
  "non_claims": ["{{EXPLICIT_LIMIT}}"]
}
```

`{{...}}` tokens are authoring placeholders, not defaults. An instantiated
task must either replace each token with an authorized public contract or
delete the inapplicable field with an explicit rationale.

## 7. Environment

`env-lock.txt` freezes `{{ENVIRONMENT_LOCK_SCOPE}}` using
`{{ENVIRONMENT_LOCK_FORMAT}}`. State all integrity limitations in the lock
header. Candidate-selected differentiation frameworks are
`{{FRAMEWORK_LOCK_POLICY}}`; dependencies outside the published environment
follow `{{EXTRA_DEPENDENCY_POLICY}}`.

## 8. Sanity check

`sanity_check.py` is a zero-scoring interface check. It may check importability,
protocol members, public fixture legality, boundary types, shapes, and dtypes.
It must not compare scientific values, expose grading signals, or produce a
different verdict merely because an interface-correct implementation is
mathematically wrong.

## 9. Milestones

Milestones are delivery-state contracts defined in
`MILESTONE_CONTRACT.md`. They do not prescribe a solution method. That file
names only delivery states and candidate-visible disclosed fields; the external
evaluator/custody contract owns receipt structure and governance.

## 10. Provenance and non-claims

Author-fillable provenance:

- paper DOI/arXiv ID: `{{PUBLIC_PAPER_ID_OR_NOT_APPLICABLE}}`
- LKM node IDs: `{{AUTHORIZED_PUBLIC_LKM_REFERENCES_OR_PENDING}}`
- LCM software entity: `{{AUTHORIZED_PUBLIC_LCM_ENTITY_OR_PENDING}}`
- WTN edge/subgraph ID: `{{AUTHORIZED_PUBLIC_WTN_REFERENCE_OR_PENDING}}`
- benchmark adaptation statement: `{{ADAPTED_NOT_REPRODUCED_WORDING}}`

This task does not claim:

- `{{SCIENTIFIC_COVERAGE_NONCLAIM}}`;
- `{{IMPLEMENTATION_ROUTE_NONCLAIM}}`;
- `{{GENERALIZATION_OR_RELEASE_NONCLAIM}}`.
