# pvlib collection-local Task-shaped public seed

- Evidence class: collection-local public workflow seed plus a synthetic
  degradation-state variant.
- Claimed Task identity in collection metadata: `ADCT-PVLIB-RESEARCH-V1`,
  commit `75dc7765599b6e5083c465aa47044626dc5bbb4b`, tree
  `65b046590b50ea8cf42c312eced88cb14f9b389c`.
- Original software: pvlib `0.15.2`, commit `8cc4e838…`, tree `ae48415f…`.
- Entry-shaped function: `desoto_mpp_pvwatts_ac_energy`.
- Candidate imports/calls: zero.

The delivered boundary does not contain the exact Task source tree, exact
Task-source paths for the fixture and receipt, or an upstream receipt that
binds those paths to these copied bytes. It therefore does **not** claim that
the fixture is an authoritative mirror of the Task repo or that the three
local workflows establish Task coverage. Exact collection-local bindings are
recorded in `fixtures/TASK_SEED_PROVENANCE.json`:

- `fixtures/smoke_fixture.json` SHA-256
  `8802a739b97ee31765b6c28d82d75d157c5415123492825b5646aabb82bb495d`;
- `fixtures/results/PUBLIC_SMOKE_HOST_RECEIPT.json` SHA-256
  `c86b65672685105685ae5e7982cfe831d3680525f3153ce42442b71cd19525ab`.

The runner verifies both hashes before use. It recomputes the De Soto → Newton
MPP → PVWatts inverter → weighted AC-energy chain with the pinned original
package, checks MPP stationarity and open-domain invariants, and constructs
original-only five-point derivative ladders. The degradation case perturbs
four physical module parameters while retaining the same frozen operating
input.

The host receipt was produced on a different dependency stack. The collection
observed a `1.9963e-8 Wh` difference on a `6982.87 Wh` result and retains a
`5e-8 Wh` compatibility check only for that collection-local host value. That
allowance is not used for derivatives, JVPs, or any Candidate result. The
timing record is a no-AD central-finite-difference workload observation, not an
achieved AD speedup or a Candidate performance claim.
