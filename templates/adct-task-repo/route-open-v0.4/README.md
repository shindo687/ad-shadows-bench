# Prospective route-open v0.4 template overlay

This directory is an additive branch beside the immutable v0.3 template. An
instantiated task selects it only when `PACKAGE_SCOPE.json` has exact
`schema_version: adct-package-scope-v0.4`. Unknown versions stop; sidecar
presence never upgrades a v0.3 task.

Do not copy or treat the root `STATEMENT.md` as v0.4 authority. Its
framework-native and native-path prose belongs to the immutable v0.3 branch.
Instantiate this overlay's `TASK.md` and `MILESTONE_CONTRACT.md` instead. The
root quality contract, source-boundary structure, environment lock, smoke
fixture structure, and base adapter protocol remain reusable only where their
instantiated contents are consistent with the frozen v0.4 scope and policy.

Task authors instantiate `TASK.md`, `MILESTONE_CONTRACT.md`,
`CANDIDATE_README.md` as the task-root `README.md`, the route-open quality
contract, `PACKAGE_SCOPE.json`, `ROUTE_POLICY.json`, both adapter specs, the
three schemas, both validators, and `sanity_check_route_open.py`. Keep the
route-open mechanics in a literal `route-open-v0.4/` subtree; keep task-owned
scope, policy, fixture, and human contracts at the task root. The task publishes
no filled candidate declaration. A delivered candidate adds
`ROUTE_DECLARATION.json` and one canonical Python adapter path.

The v0.4 scope validator currently imports the root v0.3 validator to reuse its
scientific ledger/workflow closure checks. Retain that validator, its schema,
and its example only as implementation-only semantic-closure support. They are
not candidate workflow or live v0.3 authority. The v1.0 convergence pass may
remove this transitional dependency after two real forward runs.

Leave `FRAMEWORK_NATIVE_DERIVATIVE_PROBE_INSTANTIATED = False` when every
entry has `scientific_api.framework_native: false`; sanity then requires no
`framework()` or `native()` candidate surface. If any frozen entry sets that
Boolean true, the task author must replace `_framework_native_derivative_probe`
with the named framework's real public derivative transform, materialize every
exact ordered `native_differentiable_target_refs` target, and set the gate to
literal `True`. Candidate sanity fails closed when the hook or required
`framework()/native(entry)` surface is absent. This is a scientific-consumer
gate only: it does not inspect, infer, or prove `selected_route`.

Task-only preflight:

```bash
python3 verify_scope_v0_4.py --scope PACKAGE_SCOPE.json
python3 verify_route_contract.py \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --task-only
```

Candidate-phase sanity requires the declaration and has no task-only fallback:

```bash
python3 sanity_check_route_open.py candidate_package \
  --fixture smoke_fixture.json \
  --scope PACKAGE_SCOPE.json \
  --policy ROUTE_POLICY.json \
  --declaration ROUTE_DECLARATION.json
```

If any entry requires HVP or Hessian, both preflight and candidate sanity stop
with exact status `second_order_adapter_pending` before candidate import or
execution. This first overlay defines value and first-order products. A frozen
`base_adapter_derivative` of `gradient` or `jacobian` uses the conditional
`jacobian()` protocol. A product-first `jvp` or `vjp` base requires only the
named product method and does not require or call a dense Jacobian path.

## Synthetic candidate declaration shape

This mechanics-only record is not a route hint for a real host task:

```json
{
  "schema_version": "adct-route-declaration-bundle-v0.4",
  "task_id": "ADCT-SYNTHETIC-ROUTE-OPEN",
  "declarations": [
    {
      "schema_version": "adshadow-route-v1",
      "entry": "synthetic_scalar_objective",
      "entry_spec_version": "synthetic-scalar-objective-v1",
      "selected_route": "shadow",
      "mechanism": "autodiff",
      "host_runtime": "none",
      "derivative_claim": "direct_program",
      "fallback": "forbidden",
      "products": ["value", "gradient", "jvp", "vjp"]
    }
  ]
}
```

## Synthetic smoke-fixture entry shape

Real task authors replace the illustrative arrays and legality explanations
with public legal smoke inputs. They are never reference derivatives or
grading windows.

```json
{
  "required_products": ["value", "gradient", "jvp", "vjp"],
  "product_inputs": {
    "jvp": {
      "tangent": {
        "value": [0.5, -0.5],
        "shape": ["N"],
        "dtype": "float64",
        "legality_basis": "Synthetic packed tangent."
      }
    },
    "vjp": {
      "cotangent": {
        "value": 1.0,
        "shape": [],
        "dtype": "float64",
        "legality_basis": "Synthetic scalar cotangent."
      }
    }
  },
  "expected_products": {
    "value": {"shape": [], "dtype": "float64"},
    "gradient": {"shape": ["N"], "dtype": "float64"},
    "jvp": {"shape": [], "dtype": "float64"},
    "vjp": {"shape": ["N"], "dtype": "float64"}
  }
}
```

Finite differences and complex step are development or examiner oracles only.
Surrogates cannot satisfy an exact-host-semantic entry. Missing dependencies,
domain errors, solver failures, and numerical failures never switch routes.
There is no `auto` or environment-sensitive route selection. Structural
validation and public sanity do not prove route truth, derivative correctness,
framework composition, package acceptance, or core route-v1 conformance.
