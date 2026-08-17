# ADCT result snapshot schema — author log

Date: 2026-08-17  
Status: `authoring_non_custody_structure_only`

## Authority and base

- Task authority: `MatrixHarness@c341ea4`,
  `analysis/orchestration-queue/FOR_CODEX.md` EOF task added by `b0081bc`.
- Target base: `ad-shadows-bench@935d0d0`.
- Scope: define a result-record structure and a QuSpin-shaped empty template under
  `results/`; do not populate a grading result.

## Boundary receipt

- No `MatrixHarness/analysis/adct-*`, hidden, red-team, custody, gold, oracle, or
  reference-package material is read or copied.
- The four layers are opaque receipt-hash slots. Their scientific meanings and
  results remain custody-owned.
- The empty template stays outside `results/verified/`; this lane does not write
  a signed snapshot.
- Candidate provenance is commit-hash-only and contains no person or submitter
  identity.

## Minimal design decisions

1. A static JSON Schema is the contract; this is not a database migration or a
   scorer implementation.
2. The contract distinguishes the evaluated candidate commit, the submission
   envelope commit, and the scorer repository/commit.
3. `layer_receipts` has exactly four ordered slots. Each carries only its layer
   index and a nullable SHA-256 receipt reference.
4. Result-dependent fields are nullable so the required empty template can be
   represented. No verdict vocabulary is invented in this authoring lane.
5. Unknown fields are rejected, preventing raw result values, windows, oracle
   payloads, identity, paths, or URLs from being added silently.
6. The checker uses only the Python standard library. It checks the contract
   shape, the empty-template policy, and in-memory negative controls; it does
   not grade a candidate.

## Planned mechanical checks

- JSON syntax and exact top-level keys.
- Exactly four ordered layer slots.
- Git commit, SHA-256, authority-record, and UTC timestamp formats when values
  are present.
- Empty template has null result/provenance facts.
- Reject extra identity/raw-result fields, malformed hashes, wrong layer count,
  and a non-empty template.
- Confirm `results/verified/` is unchanged.

## Nonclaims

This author log does not claim that QuSpin has been scored, that a verdict or
window exists, that a custody receipt was inspected, or that a result snapshot
has been signed, accepted, or released.

## Author mechanical receipt

Files delivered:

- `results/schema/adct-result-snapshot.schema.json`
- `results/templates/adct-quspin-empty.json`
- `tools/check_adct_result_schema.py`

Checks on the author bytes:

- Standard-library checker: schema shape and empty-template policy pass.
- Six reconstructed negative controls are rejected: extra candidate identity,
  raw oracle payload, wrong layer count, malformed candidate commit, malformed
  receipt digest, and a non-empty template.
- The installed Draft 2020-12 validator accepts the schema and empty template;
  that package is an additional local audit only and is not a runtime dependency
  of the delivered checker.
- Both JSON files parse with the Python standard library.
- Restricted `git diff --check` passes.
- `results/verified/` has no new or modified path.

Author verdict: `ready_for_independent_structure_and_boundary_review`.
