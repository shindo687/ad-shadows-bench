# ADCT route-open v0.4 product-first base-derivative control

**Date:** 2026-08-22  
**Boundary:** public task-template and author-skill mechanics only

## Baseline failure

A fresh FiPy research-v1 task author used the accepted route-open v0.4
template at `5fa7a1bb0172321a446be17908d02a4af5819260`. Its scalable solve, step,
and rollout entries required JVP/VJP products and explicitly rejected a dense
Jacobian as a candidate product. The author found that the schema allowed only
`gradient|jacobian` as `base_adapter_derivative`, the base protocol required
`jacobian()`, and public sanity called it unconditionally. Under task-delivery
pressure the author proposed a task-local schema/profile fork.

That proposal was stopped before implementation. Per-task schema forks would
fragment the thin waist, while adding a dense Jacobian merely to satisfy the
template would make the scientific contract false.

## RED control

Tests were added before implementation for:

- `jvp` and `vjp` as base derivative products;
- a candidate entry with value/JVP/VJP and no dense derivative method;
- a raising `jacobian()` proving product-first sanity never calls it;
- missing tangent/method, duplicate base product, wrong product order, and
  declaration mismatch negatives;
- protocol and author-skill documentation of the product-first decision.

The unchanged implementation produced five expected failures: schema enum,
unconditional protocol method, missing documentation, and sanity rejection of
both product-first controls.

## Minimal repair

The shared v0.4 schema admits `jvp|vjp` as the base product. `ShadowEntry`
contains preparation/value only; dense gradient/Jacobian entries use a
conditional protocol. Sanity calls `jacobian()` only for a dense base and uses
the existing exact tangent/cotangent checks for a product-first base. The
author skill now directs scalable entries to freeze JVP/VJP rather than invent
a dense derivative or fork the schema.

No host-specific FiPy or FinEtools semantics, route selection, second-order
surface, task, candidate, examiner, grading value, or acceptance result was
added.

## Independent-review correction

Independent review found that the runtime allowed JVP-only or VJP-only scopes
while the single static `RouteOpenProductEntry` protocol still required both
methods. A second RED control failed because `JVPEntry` and `VJPEntry` did not
exist. The narrow repair split those conditional protocols and retained
`RouteOpenProductEntry` only as the compatibility composition for entries that
require both products. JVP-only and VJP-only scope/candidate controls now pass
without exposing the unrequested method.
