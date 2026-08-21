# ADCT public task-template authoring guide

## 1. Scope

Instantiate only the candidate-visible repository. Grader code, references,
windows, measurement traces, workflow instances, results, signed receipts, and
custody material belong elsewhere and must not be consulted or copied into this
tree.

## 2. Fill order

1. At the pinned upstream commit/runtime, inventory every public numerical
   symbol in `PACKAGE_SCOPE.json`. Each symbol in the exact
   `included_public_symbol_ledger` must occur in exactly one semantic interface
   group with one of the six dispositions `required_entry`,
   `covered_by_entry`, `non_differentiable`, `redundant_variant`,
   `deferred_with_reason`, or `research_gap`; exclusions are disjoint and carry
   rationales. Coverage is judged by this complete disposition ledger, not by
   selecting a few representative APIs or mirroring upstream APIs one-for-one.
2. Select only from the exact scope version: use
   `package-scope-v0.schema.json` for `adct-package-scope-v0.3`, or the
   prospective `route-open-v0.4/package-scope-v0.4.schema.json` for
   `adct-package-scope-v0.4`. Unknown versions stop. Freeze every required entry
   and workflow using the selected schema. Required entries are task-level host-domain
   user APIs; record their scientific signatures, framework-native behavior,
   examples, thin adapter relation, derivative products/layout, domain policy,
   and L3 applicability. Freeze typed workflow bindings, terminal consumers,
   differentiation targets, and pinned-host revalidation. Obtain independent
   public-scope review, then set `scope_status` to `scope_frozen` before fixture
   construction or candidate work.
3. Freeze the domain-first quantity registry in `STATEMENT.md`: public host
   callable/behavior, differentiated variables, ordered other inputs, valid
   domain, output space, units/dtype, and every non-obvious convention.
4. For v0.3, keep the repository-wide public boundary fixed to NumPy `ndarray`, NumPy
   scalar, or Python `int`, `float`, `complex`, or `bool`. Freeze the factory,
   entry naming, packing, Jacobian axes, error behavior, and each entry's
   literal `native_path_required: true` plus its exact non-empty
   `native_differentiable_inputs`. Do not widen the boundary to arbitrary
   array-like objects. Preserve the template's exact base protocol signatures
   and `ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"`; do not use that
   marker to claim runtime/core conformance.
   For v0.4, preserve the same boundary and base marker, but freeze exact
   ordered `required_products` and `ROUTE_POLICY.json`; omit the legacy native
   fixture fields. Require a framework probe only when
   `scientific_api.framework_native` is true. Never put a candidate-selected
   route, mechanism, runtime, or filled declaration in the task.
5. Create `smoke_fixture.json` from independently chosen public legal values.
   Its ordered entry keys must equal the frozen `required_entries` sequence,
   and each ordered `native_differentiable_inputs` list must exactly equal the
   corresponding scope `native_differentiable_target_refs` list.
   Record why each value is legal, plus the independently frozen expected value
   and Jacobian shapes/dtypes. The Jacobian shape must encode the axis order
   chosen in `STATEMENT.md`; do not derive values from a grading fixture.
   The native-field equality in this step is v0.3-only. A v0.4 fixture instead
   copies each exact product list and supplies legal packed tangent/cotangent
   inputs plus expected shapes/dtypes for required JVP/VJP products.
6. Instantiate `_native_derivative_probe` in `sanity_check.py` with the public
   differentiation API for the allowed framework(s). It must run and
   materialize a derivative for every target requested by the fixture, while
   never comparing a scientific value or emitting grading signal. Then set
   `NATIVE_DERIVATIVE_PROBE_INSTANTIATED = True`; the checker rejects every
   task while this authoring gate is not literal `True`.
   For v0.4, leave
   `FRAMEWORK_NATIVE_DERIVATIVE_PROBE_INSTANTIATED = False` and require neither
   `framework()` nor `native()` when every entry's framework-native composition
   is false. If any entry freezes it true, instantiate the route-open checker's
   `_framework_native_derivative_probe` against the named real framework, cover
   each entry's exact ordered `native_differentiable_target_refs`, and only then
   set its gate to literal `True`. This conditional consumer surface is never
   evidence for, or inferred from, the candidate's selected route.
7. For v0.3, run `python3 verify_scope_schema.py --scope PACKAGE_SCOPE.json` with exact
   `jsonschema==4.25.1`, then run sanity. Both are structural prerequisites,
   not scientific or examiner verdicts.
   For v0.4, run `verify_scope_v0_4.py`, then
   `verify_route_contract.py --task-only` with the scope and policy. Stop with
   exact status `second_order_adapter_pending` if any entry requires HVP or
   Hessian; do not import or fabricate a candidate declaration.
8. Write one `final` checkpoint in `MILESTONE_CONTRACT.md`; do not introduce
   another official checkpoint. Keep the fixed three-attempt limit,
   task-statement/evaluator-defect non-consuming rule, validator exit-zero
   prerequisite, final freeze, disclosures, and nonclaims. Receipt structure
   and governance remain externally owned.
9. Generate `env-lock.txt` from the intended public environment. State its
   format, scope, platform, exclusions, and every integrity limitation.
10. Update `README.md`, provenance fields, and all non-claims last so they match
   the actual frozen public bytes.

## 3. Quantity checklist

For every entry, confirm all of the following or mark it explicitly not
applicable:

- stable entry ID and public host callable/behavior;
- differentiated input and every other input, with stable order and names;
- legal domain, shapes, axes, dtypes, units, and ordering;
- structured/complex packing and Jacobian axis convention;
- normalization, defaults, option consumption, solver behavior, branch choices,
  singular/degenerate regions, and invalid-input behavior;
- value/Jacobian identity; native composed-path differentiability is mandatory
  for v0.3 and conditional on `framework_native` for v0.4, while every v0.4
  explicit `required_products` item is mandatory;
- public evidence for every non-obvious convention.

Do not turn "host return value is the definition" into an excuse to omit the
callable, its settings, or executable behavior needed for independent use.
If a scientific API accepts both prepared source data and a derived prepared
value, document their relation and reject a mutually inconsistent pair before
the host call. This is an authoring/review rule: the generic checker does not
infer host-specific preparation semantics.

## 4. Native differentiability probe

This section is a literal v0.3 requirement. For v0.4 it applies only when the
scope sets `scientific_api.framework_native` true for a named consumer. A
route-neutral v0.4 entry uses explicit value/Jacobian/JVP/VJP products and does
not need `framework()` or `native()` merely to pass sanity.

The template's `_native_derivative_probe` is deliberately a failing
instantiation slot. Replace it with a small direct branch over the task's
allowed framework names. For each exact scope target reference, the hook must
map that reference to the adapter's `x` block or named constant and then:

- construct framework-native inputs from the public smoke fixture;
- invoke that framework's public differentiation transform on `native_fn`;
- materialize the requested derivative without disconnecting the target; and
- return a mapping whose exact target keys all have literal value `True`.

Do not accept `callable(native_fn)` as proof of differentiability. Every frozen
required entry has at least one native target and therefore requires a real
probe. Do not add a plugin loader, registry, configuration language, numerical
reference, or hidden input.

## 5. Provenance checklist

The domain-first specification should carry the authorized public form of:

- paper DOI/arXiv ID and adaptation wording;
- LKM question/claim/reasoning node IDs;
- LCM software entity identity;
- WTN edge/subgraph ID when a software pair or chain is instantiated.

If an identifier is not available or is not public, say `pending` or
`not_publicly_released` under the applicable authority. Never fabricate a value
and never copy a private mapping into the public task.

## 6. Placeholder and leakage gate

Before handoff, reviewers should run equivalent checks for:

- unresolved `{{...}}`, `REPLACE_ME`, `TBD`, and `UNINSTANTIATED` sentinels;
  reject even a template rebuilt with only an unresolved `template_status`;
- example-host/product names and API names;
- numeric tolerances, step sizes, acceptance windows, timing or memory budgets;
- grading-fixture values, seeds, dimensions, workflow parameters, or reference
  outputs;
- candidate/submission commits, environment details, machine identities,
  internal paths/URLs, receipt payloads, or signatures;
- claims that smoke success, syntax success, or a finite sample establishes
  scientific correctness or release acceptance.

Perform a restricted diff review scoped to the new task repository. Preserve
unrelated worktree changes and do not write result or verified-output paths.
The shipped sanity checker enforces the same four unresolved-sentinel classes;
documentation review must not use a weaker rule.

## 7. Required handoff record

Report the instantiated file list, source authority, public-source commit and
byte hashes, profile-marker confirmation, placeholder scan, syntax/JSON checks,
leakage scan, restricted diff check, known blockers, and explicit non-claims.
Also record the exact schema branch used. For v0.4, report the ordered
scope/policy entry-version-product binding and confirm that task preflight did
not return `second_order_adapter_pending`.
If a core-artifact/export conformance claim is made, additionally report the
custody/owner projection source reference/digests and exact checker command/exit
status; otherwise report implementation conformance as `not_assessed`. A reviewer
should be able to reconstruct which public source structure informed each output
file without seeing any protected material.
