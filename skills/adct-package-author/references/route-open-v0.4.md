# Route-open v0.4 authoring reference

Read this reference only when the exact scope version is
`adct-package-scope-v0.4`. It is a prospective branch beside v0.3, not a
migration. Sidecars never upgrade a legacy scope.

## Candidate contract branch

For every v0.4 task, instantiate `TASK.md` and the route-open
`MILESTONE_CONTRACT.md` from the overlay. Do not copy or silently reinterpret
the root v0.3 `STATEMENT.md` or milestone prerequisites.

The root `AUTHORING_GUIDE.md` is v0.3-oriented where it names `STATEMENT.md`,
the root adapter, native fixture fields, or root sanity. Use this reference and
the overlay for the v0.4 branch. Instantiate `CANDIDATE_README.md` as the task
root `README.md`; keep v0.4 executable mechanics in `route-open-v0.4/` so its
schema paths and the documented commands have one stable layout.

`TASK.md`, `PACKAGE_SCOPE.json`, and `ROUTE_POLICY.json` must be
cross-consistent. The human contract projects the exact ordered entries,
products, targets, workflows, public host replay, route allowances, exclusions,
and nonclaims frozen by the machine records. A prose/record difference is a
task defect; do not resolve it by choosing the more convenient requirement.

Framework-native composition is conditional on the literal per-entry
`scientific_api.framework_native` value. Do not state an unconditional
framework-native objective, native route, `framework()`/`native()` surface, or
native-path probe for a route-neutral entry.

Use the overlay `adapter_spec.py` and route-open quality contract. The root
base-adapter comments and G0 native-connectivity wording are v0.3-only.
The root legacy scope validator/schema/example may remain solely as the current
v0.4 validator's implementation-only semantic-closure dependency; never expose
them as active v0.4 candidate instructions.

## Closed records

`ROUTE_POLICY.json` is task-authored and contains ordered records keyed by
`entry + entry_spec_version`:

```json
{
  "schema_version": "adshadow-route-v1",
  "entry": "safe_entry_id",
  "entry_spec_version": "safe-entry-version-v1",
  "mode": "implementation_open",
  "allowed_routes": ["native", "bridge", "shadow"]
}
```

`mode` is `implementation_open | host_primal_required |
standalone_required`. Routes are `native | bridge | shadow`.
`host_primal_required` permits only native and/or bridge.

`ROUTE_DECLARATION.json` is candidate-authored and contains one ordered record
for every policy record:

```json
{
  "schema_version": "adshadow-route-v1",
  "entry": "safe_entry_id",
  "entry_spec_version": "safe-entry-version-v1",
  "selected_route": "shadow",
  "mechanism": "autodiff",
  "host_runtime": "none",
  "derivative_claim": "direct_program",
  "fallback": "forbidden",
  "products": ["value", "gradient", "jvp", "vjp"]
}
```

Closed declaration enums are:

- `mechanism`: `autodiff | analytic_rule | adjoint | implicit | compiler_ad`;
- `host_runtime`: `required | embedded | none`;
- `derivative_claim`: `direct_program | fixed_iterations |
  converged_solution | continuous_model`;
- `fallback`: only `forbidden`.

`shadow -> none`; `native | bridge -> required | embedded`;
`standalone_required -> embedded | none`. Embedded means exact pinned host
source is built and used through the source-only path, not a vendored prebuilt
binary. Record source, build, version, and licence evidence; L4 checks runtime
truth.

## Scope delta and binding

Each entry adds a safe `entry_spec_version`, exact ordered
`required_products`, and literal `route_policy_ref: "ROUTE_POLICY.json"`.
Remove legacy `execution_route`. Identifiers use exactly
`^[A-Za-z0-9][A-Za-z0-9._-]*$`.

Products are unique and ordered as:

```text
value
base_adapter_derivative
additional_required_derivatives[*].product
```

The policy and declaration wrapper task IDs, entry order/set, and entry
versions equal scope exactly. Declaration products equal scope products
exactly. All JSON is loaded with duplicate-key rejection at wrapper and nested
record levels and non-finite JSON constants (`NaN`, `Infinity`, `-Infinity`)
are rejected before schema or semantic validation.

`scientific_api.framework_native` is Boolean. If true,
`native_differentiable_target_refs` is nonempty and equals `wrt` in exact
order. If false, the target list is empty. A framework transform is required
only for a named task consumer; its presence does not prove a selected route.
For such an entry the task author must instantiate the route-open sanity
checker's framework derivative hook, execute the named framework's public
transform over every exact target in order, and then set its literal gate true.
If every entry is false, the gate remains false and no candidate framework or
native method is required. Neither case reads a candidate route as evidence.

## Explicit-product sanity

The route-neutral entry always provides `prepare()` and `value()`. The scope's
`base_adapter_derivative` chooses one base product. `gradient` or `jacobian`
requires the conditional dense `jacobian()` method. A product-first `jvp` or
`vjp` base requires only that named explicit-product method; place the other
needed product in `additional_required_derivatives`. Product-first sanity must
not call or require a dense Jacobian. Tangent topology equals packed `x`; JVP
topology equals value; cotangent topology equals value; VJP topology equals
packed `x`.

Sanity checks exact scope/fixture/package/declaration identity, product order,
boundary types, shapes, dtypes, finite materialization, packed topology, and
rejection behavior. It compares no scientific reference. Missing dependencies,
domain failures, solver failures, and candidate exceptions propagate; no
second callable or route is tried.

HVP and Hessian remain valid task vocabulary but are not executable in this
first adapter slice. Either product stops task preflight and candidate sanity
with exact status `second_order_adapter_pending` before candidate import or
execution.

## Truth and prohibited implementations

`direct_program` is non-iterative. `fixed_iterations` freezes count,
initialization, and update schedule. `converged_solution` freezes residual or
fixed-point/optimum semantics plus convergence and failure policy.
`continuous_model` names the continuous model and disclaims exact
differentiation of a different discrete host program.

- Finite differences and complex step are development/examiner oracles only.
- A surrogate differentiates its own model and cannot satisfy exact host
  semantics.
- Missing dependency, unsupported domain, solver, and numerical failure never
  dispatch to another route.
- No user-facing `auto` or environment-sensitive selector exists.

The candidate may explore any task-allowed approach, discard experiments, and
then deliver one canonical route per entry/version. A route change requires a
new entry specification version and renewed evidence. The task never ranks or
preselects routes.

## Forward sequence and nonclaims

Freeze scope and policy with task-local validators, obtain independent task
review, let the candidate emit one declaration and Python adapter, run public
route-open sanity, then externally feed immutable nested records to route-v1
core. The task itself does not import core or claim core conformance.

Schema validity proves only structural consistency. Public sanity is
zero-scoring and proves neither route/mechanism/runtime truth, differentiation,
scientific correctness, framework composition, performance, package
acceptance, nor absence of forbidden source techniques. Do not add a loader,
router, registry, plugin, DSL, compiler service, RPC layer, or framework
catalog for this branch.
