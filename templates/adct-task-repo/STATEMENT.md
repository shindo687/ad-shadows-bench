# {{TASK_ID}} — public task statement

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

This public statement defines what a candidate must deliver and what may be
checked. It must not contain private configurations, reference values, grading
windows, timing data, or result material.

## 1. Objective

Build an installable external differentiation package for `{{HOST_NAME}}`
without modifying or forking the host. The package must reproduce the public
quantities and workflows frozen in `PACKAGE_SCOPE.json`, expose a documented
framework-native host-domain scientific API with runnable examples, and expose
the same functions through the thin evaluator route in `adapter_spec.py`.

Author checklist:

- [ ] State the scientific/software objective in host terms, not in terms of a
  preferred AD framework.
- [ ] State whether the task is adapted from literature and do not claim a
  paper reproduction unless that claim is separately warranted.
- [ ] Explain the allowed package boundary and prohibited host modifications.

## 2. Candidate deliverables

The candidate submits:

- an installable/importable package implementing the public adapter protocol;
- the scientific API exports, value paths, and required derivative products for
  every frozen required entry;
- `declaration.json` with measured, reproducible candidate-side claims;
- a candidate environment imprint for every numerical kernel used; and
- any additional files named by `{{SUBMISSION_MANIFEST_REFERENCE}}`.

Replace this list only with public, machine-checkable deliverables. Do not name
private grader files or internal storage locations.

## 3. Frozen public quantity registry

`PACKAGE_SCOPE.json` is authoritative for the pinned upstream boundary, exact
required-entry sequence, workflows, scientific API signatures, derivative
products, explicit gaps/exclusions, and L3 applicability. The table below is a
human-readable task statement and must agree with that machine-readable scope.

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

## 4. Scientific API and adapter boundary

The package's primary research-user surface is the framework-native,
host-domain API frozen under each scope record's `scientific_api`, including its
signature and runnable usage example. It must be useful without requiring a
research user to speak the evaluator protocol. `adapter_spec.py` is a thin
equivalent route for evaluation; it is not the sole user API and must not
replace the scientific abstraction with flattened benchmark-only calls.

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
fixes `native_path_required` to literal `true` and therefore requires
`NativeShadowPackage.framework()` and `.native()`. The same fixture freezes
`native_differentiable_inputs` as the
exact ordered target references from the scope. The public sanity checker must
drive the declared framework's differentiation transform for every listed target;
callability alone does not pass.

## 5. Public evaluation disclosure

The public package categories are `G0`, `L1`, `L2`, `L3`, and `L4`, with the
purposes and hard aggregation defined in `PACKAGE_QUALITY_CONTRACT_V0.md`.
List any task-specific candidate-visible fields only at that category
granularity:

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
    "native_extension": "{{FRAMEWORK_AND_NATIVE_EXTENSION_METADATA}}"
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
protocol members, public fixture legality, boundary types, shapes, dtypes, and
finite public outputs, exact scope/fixture/package entry identity, scientific
API exports, and whether each required framework-native path can actually be
differentiated for the public target list. Task authors instantiate the single
`_native_derivative_probe` hook with direct calls to the declared framework's
public differentiation API. The hook checks connectivity only: it must not
compare scientific values, expose grading signals, or turn sanity success into
a correctness claim. Every frozen required entry has a non-empty native target
list. The checker fails until the author installs a real probe for every target
and sets `NATIVE_DERIVATIVE_PROBE_INSTANTIATED = True`.

## 9. Final delivery

`MILESTONE_CONTRACT.md` defines one official checkpoint, `final`, and no
other official checkpoint. A final submission requires zero exit from the
public sanity check and `{{PUBLIC_VALIDATOR_COMMAND}}`. The
final-submission limit is exactly three attempts; a failure attributed under
the public task-statement/evaluator-defect rule does not consume an attempt.
The contract does not prescribe a solution method. External evaluator/custody
authority owns receipt structure and governance.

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
