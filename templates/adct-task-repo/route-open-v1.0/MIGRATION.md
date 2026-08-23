# Route-open version dispatch and migration

- v0.4 task, candidate, and receipt bytes remain governed by their exact v0.4
  validators. There is **no automatic v0.4** upgrade or projection.
- v1.0 is adopted only by a new task or a separately reviewed,
  science-preserving successor with new freeze, ready, and issuance identities.
- `version_dispatch.py` dispatches by exact declared schema version and rejects
  unknown versions. It never rewrites an instance.
- Existing accepted v0.4 subjects are neither modified nor invalidated.

There is no registry, no service, no router, no plugin system, no generator
platform, and no second-order migration.
