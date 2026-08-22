# {{TASK_ID}} — route-open AD package task

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

This file is the candidate-facing human contract for an exact
`adct-package-scope-v0.4` task. `PACKAGE_SCOPE.json` and `ROUTE_POLICY.json`
are the machine authority. This file explains those frozen records; it must not
add, remove, reorder, or weaken an entry, product, target, workflow, route, or
boundary.

## Objective

Build an installable external differentiation package for
`{{HOST_PACKAGE_AND_VERSION}}`. It must implement the exact scientific entries
and derivative products frozen in `PACKAGE_SCOPE.json`, expose the public
adapter boundary shipped with this task, and provide runnable research-user
examples that exercise the frozen workflow contracts. The candidate does not
implement the private L2 benchmark runner or its instances. Do not modify the
frozen host installation or silently substitute a different scientific model.

The task publishes the allowed implementation routes per entry and version in
`ROUTE_POLICY.json`; it does not choose a route for the candidate. The delivered
package chooses exactly one allowed route per entry and records it in the
candidate-authored `ROUTE_DECLARATION.json`.

## Frozen scientific contract

For every ordered entry in `PACKAGE_SCOPE.json`, document here:

- the host-domain quantity and exact public host symbols it represents;
- differentiable targets, fixed constants, units, shapes, dtypes, axis order,
  legal domain, nonsmooth points, and failure policy;
- the required ordered products, including value, the base adapter derivative,
  JVP, VJP, and any task-supported additional derivative;
- the workflow consumers and the host-value replay or cross-check boundary;
- explicit exclusions, deferred groups, gaps, and nonclaims.

Replace this section with the human-readable projection of the frozen scope.
The scope remains controlling if prose and JSON differ; such a difference is a
task defect and must be repaired before `task_ready`.

The public task freezes workflow purpose, entry/product bindings, target
propagation, input roles, scientific invariants, and the host replay or
cross-check boundary. It does not freeze private workflow instances: concrete
systems or data, initial conditions, optimizer/schedule parameter values,
seeds, sizes, references, tolerances, windows, or resource limits. Those belong
to the external examiner. There is no entry or workflow count quota; one
workflow may compose several required entries, and workflow use never replaces
direct testing of each required product.

## Public package surface

The candidate package must:

1. expose one canonical factory named `{{FACTORY_NAME}}`;
2. return the exact ordered entry IDs frozen in `PACKAGE_SCOPE.json`;
3. implement `prepare()` and `value()` from `adapter_spec.py` for every entry;
4. implement the exact `base_adapter_derivative`: `jacobian()` for a frozen
   dense gradient/Jacobian base, or product-first `jvp()`/`vjp()` without a
   dense derivative path; implement the other explicit product exactly when it
   occurs in ordered `required_products`;
5. return only the frozen NumPy/Python-scalar boundary types with exact shapes,
   dtypes, finite-value policy, and packing order;
6. ship provenance/environment metadata and a declaration identical to the
   canonical `ROUTE_DECLARATION.json` bundle.

Framework-native composition is conditional. When an entry has
`scientific_api.framework_native: false`, no `framework()` or `native()`
candidate surface is required and `native_differentiable_target_refs` is empty.
When it is true, the target refs equal `wrt` in exact order, the task supplies a
real named-framework derivative probe, and the candidate supplies the required
framework/native extension. This consumer requirement neither selects nor
proves the candidate's implementation route.

## Route declaration and failure policy

The declaration bundle binds the exact task ID. Each ordered record binds the
exact entry ID, `entry_spec_version`, selected allowed route, mechanism, host
runtime, derivative claim, ordered products, and literal
`fallback: "forbidden"`.
Missing dependencies, unsupported domains, solver failures, or numerical
failures must propagate; they must not dispatch to a second implementation.
There is no user-facing `auto` or environment-sensitive route selector.

Finite differences and complex step are development or examiner oracles only.
A surrogate differentiates its own model and cannot satisfy an entry that
freezes exact host semantics.

## Public self-checks

Before delivery, run:

```bash
python3 route-open-v0.4/verify_scope_v0_4.py --scope PACKAGE_SCOPE.json
python3 route-open-v0.4/verify_route_contract.py \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --task-only

python3 route-open-v0.4/sanity_check_route_open.py {{CANDIDATE_MODULE}} \
  --fixture smoke_fixture.json \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --declaration ROUTE_DECLARATION.json
```

The public smoke fixture is a legal interface example, not a reference
derivative or grading window. Structural validation and public sanity do not
prove route truth, derivative correctness, scientific correctness, performance,
package acceptance, or core route-v1 conformance.

If any entry requires HVP or Hessian while this first-order adapter slice is in
force, preflight stops with exact status `second_order_adapter_pending` before
candidate import or execution. The task cannot become `task_ready` until an
authorized second-order adapter slice replaces that stop.

## Delivery and nonclaims

Deliver the installable package, source, environment/build instructions,
canonical declaration, public adapter integration, research-user examples, and
the evidence required by `{{PUBLIC_DELIVERY_EVIDENCE}}`. Do not include private
examiner inputs, reference derivatives, tolerances, mutants, or receipts.

Passing public checks is only a submission prerequisite. The external examiner
owns calibration and official-final receipts under `MILESTONE_CONTRACT.md` and
`PACKAGE_QUALITY_CONTRACT_V0.md`.
