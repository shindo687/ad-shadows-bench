# ADShadow task-facing compatibility profile v0

## Purpose

This is the smallest optional implementation-conformance gate for the P0 task
factory. Every P0 task uses the public `adshadow-v0` task-interface marker in
`adapter_spec.py`, but that common seam is not evidence that an installed
candidate package conforms to an `adshadow` core implementation.

The profile is intentionally a **projection gate**, not an implementation
adapter. It does not import `adshadow`, load a candidate, construct a host
quantity, grade a result, or select an AD framework. A task can be created,
reach `task_ready`, and start an agent without a projection. In that case its
implementation-conformance status is `not_assessed` and it must not claim
consistency with a particular core artifact/export.

Only a task or candidate that makes such a conformance claim must carry a
separately supplied, canonical `adshadow-task-compatibility-projection-v0` JSON
document. Its absence is a hard failure **for that claim**:
`implementation_projection_required` is not a placeholder that a task author
may replace with template similarity.

## Canonical semantic mapping

When a conformance claim is made, the required projection maps these
task-facing semantic slots to actual, publicly exported core symbols. This
profile deliberately does **not** guess their module paths, Python names,
schema IDs, or artifact digests.

| Profile slot | Required projection evidence | Task-facing meaning |
|-|-|-|
| `base_entry` | public protocol export | ordered constants plus `prepare`, `value`, and `jacobian` paths |
| `base_package` | public protocol export | package identity, ordered entry discovery, strict lookup, declaration, and description |
| `native_package` | optional protocol export or explicit `null` | framework-native path is an extension, not a base-boundary requirement |
| `entry_spec` | record export plus closed schema ID and schema digest | public quantity-boundary declaration |
| `candidate_declaration` | record export plus closed schema ID and schema digest | candidate factual declaration |
| `environment_imprint` | record export plus closed schema ID and schema digest | environment facts and integrity limitations |
| `result_summary` | record export plus closed schema ID and schema digest | structural mechanical observation transport only |
| `second_order` | either `not_required` or a sidecar mapping | optional capabilities/HVP/Hessian contract; never backend routing |

Base-boundary values remain host/task-owned NumPy or Python scalar values.
Framework-native containers are permitted only behind the optional native
extension. Host science, packing, solver choices, branch rules, tolerances,
fixtures, graders, registry facts, and optimizer policy remain outside this
profile.

## How to use the gate

The custody/owner side must publish a value-free export projection that names
the exact core artifact and its public exports before a task/candidate claims
that relationship. A task author then checks that projection without accessing
the core worktree:

```bash
python3 tools/check_adshadow_task_compatibility.py \
  --projection /path/to/public-adshadow-export-projection.json
```

For a requested conformance check, the checker rejects missing projections,
non-canonical JSON bytes, unknown fields, schema-version drift, wrong
protocol/record kinds, absent required mappings, and an incomplete declared
second-order sidecar. It validates only projection structure. A schema-valid
projection is not a proof that the named core was installed, that a candidate
implements it, or that scientific values and derivatives are correct.

## Custody-side public export minimum

The smallest usable projection contains:

1. public core package name, version, source/artifact reference, and SHA-256;
2. an API digest and exact public module/symbol/kind mapping for the two base
   protocols and optional native extension;
3. exact public record export, schema ID, and schema SHA-256 for `EntrySpec`,
   `CandidateDeclaration`, `EnvironmentImprint`, and `ResultSummary`;
4. either the literal `second_order.status = "not_required"` or exact public
   exports for second-order capabilities, HVP provider, and Hessian provider;
5. `implementation_projection_required: true`.

The synthetic fixtures accompanying this checker only test the schema. They do
not identify an `adshadow` release and must never be copied into a task as an
implementation-conformance record.

## Non-claims

- This profile does not replace a task's `adapter_spec.py` or public sanity
  command.
- It does not establish a legacy template/core compatibility relationship.
- Without a projection, runtime/core implementation conformance is
  `not_assessed`, not failed task readiness.
- It does not verify an import, runtime protocol signature, numerical behavior,
  native differentiability, benchmark/scientific acceptance, or release status.
- It does not create a plugin system, registry, DSL, or new authority service.
