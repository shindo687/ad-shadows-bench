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
2. Freeze every required entry and workflow using
   `package-scope-v0.schema.json`. Required entries are task-level host-domain
   user APIs; record their scientific signatures, framework-native behavior,
   examples, thin adapter relation, derivative products/layout, domain policy,
   and L3 applicability. Freeze typed workflow bindings, terminal consumers,
   differentiation targets, and pinned-host revalidation. Obtain independent
   public-scope review, then set `scope_status` to `scope_frozen` before fixture
   construction or candidate work.
3. Freeze the domain-first quantity registry in `STATEMENT.md`: public host
   callable/behavior, differentiated variables, ordered other inputs, valid
   domain, output space, units/dtype, and every non-obvious convention.
4. Keep the repository-wide public boundary fixed to NumPy `ndarray`, NumPy
   scalar, or Python `int`, `float`, `complex`, or `bool`. Freeze the factory,
   entry naming, packing, Jacobian axes, error behavior, and each entry's
   literal `native_path_required: true` plus its exact non-empty
   `native_differentiable_inputs`. Do not widen the boundary to arbitrary
   array-like objects. Preserve the template's exact base protocol signatures
   and `ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"`; do not use that
   marker to claim runtime/core conformance.
5. Create `smoke_fixture.json` from independently chosen public legal values.
   Its ordered entry keys must equal the frozen `required_entries` sequence,
   and each ordered `native_differentiable_inputs` list must exactly equal the
   corresponding scope `native_differentiable_target_refs` list.
   Record why each value is legal, plus the independently frozen expected value
   and Jacobian shapes/dtypes. The Jacobian shape must encode the axis order
   chosen in `STATEMENT.md`; do not derive values from a grading fixture.
6. Instantiate `_native_derivative_probe` in `sanity_check.py` with the public
   differentiation API for the allowed framework(s). It must run and
   materialize a derivative for every target requested by the fixture, while
   never comparing a scientific value or emitting grading signal. Then set
   `NATIVE_DERIVATIVE_PROBE_INSTANTIATED = True`; the checker rejects every
   task while this authoring gate is not literal `True`.
7. Run `python3 verify_scope_schema.py --scope PACKAGE_SCOPE.json` with exact
   `jsonschema==4.25.1`, then run sanity. Both are structural prerequisites,
   not scientific or examiner verdicts.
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
- value/Jacobian identity and native composed-path differentiability;
- public evidence for every non-obvious convention.

Do not turn "host return value is the definition" into an excuse to omit the
callable, its settings, or executable behavior needed for independent use.
If a scientific API accepts both prepared source data and a derived prepared
value, document their relation and reject a mutually inconsistent pair before
the host call. This is an authoring/review rule: the generic checker does not
infer host-specific preparation semantics.

## 4. Native differentiability probe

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
If a core-artifact/export conformance claim is made, additionally report the
custody/owner projection source reference/digests and exact checker command/exit
status; otherwise report implementation conformance as `not_assessed`. A reviewer
should be able to reconstruct which public source structure informed each output
file without seeing any protected material.
