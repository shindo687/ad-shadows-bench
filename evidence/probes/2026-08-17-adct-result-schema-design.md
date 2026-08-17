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

## Post-review author repair

The independent reviewer found two author-contract inconsistencies before
writing a final receipt:

1. The schema accepted any RFC 3339 offset while the checker and author log
   required UTC. The schema now carries an explicit UTC pattern, and the checker
   applies the same shape before standard-library calendar parsing.
2. `task_id`, `scorer_repo`, and `verdict` were arbitrary non-empty strings, so
   they could carry a URL, private path, whitespace, or raw JSON despite the
   closed-object policy. They are now bounded opaque tokens; no verdict enum was
   invented.

Three reconstructed negative controls were added for a private task path, a
scorer URL, and a raw verdict payload. Machine and environment fields remain
SHA-256 references only. Their canonicalization and producers are deliberately
not defined by this non-custody schema and remain a future custody integration
contract. The QuSpin template is shape-only by filename; `task_id` remains null,
so the file is not a machine-bound task result.

The reviewer also showed that the first checker proved only its hard-coded
record rules, not the load-bearing JSON Schema nodes. The checker now asserts
the schema's exact commit/digest/token/timestamp patterns, closed layer objects,
ordered layer constants, and receipt digest definitions. Three in-memory schema
drift controls remove a candidate pattern, open a layer object, and remove the
timestamp format; all must be rejected. A populated reconstructed record is
also checked in memory and is never written as a result or fixture.

## Post-review boundary repair, round 2

The reviewer then exercised the schema with a Draft 2020-12 validator and
found that dollar-sign regex endings can match immediately before a terminal
newline. The schema and checker now share an explicit true-end assertion for
every commit, digest, token, authority, and timestamp pattern. The opaque token
alphabet also excludes the colon, closing URI schemes and Windows drive-relative
path syntax without inventing a verdict vocabulary.

The record suite now includes terminal-newline cases for every pattern family,
plus reconstructed URI, drive-relative path, and data-payload cases. The schema
drift suite also removes the array type from the four-layer collection. These
controls directly cover the three reviewer findings; they do not add a scorer,
custody producer, or result field.
