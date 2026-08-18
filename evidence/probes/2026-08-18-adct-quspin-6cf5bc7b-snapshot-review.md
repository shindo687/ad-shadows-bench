# Independent review: ADCT-QUSPIN cohort-b2 verified snapshot

Date: 2026-08-18

Package verdict: `independent_structure_acceptance/pass`

## Reviewed identities and scope

- Exact author commit: `23fbc09d8dcf4d50e1f7863acd218f6327dcb14f`
- Author parent: `a991721a2d5293d881075b3aa5163f412cda6ba2`
- Added snapshot: `results/verified/2026-08-18-adct-quspin-6cf5bc7b.json`
- Snapshot SHA-256: `3f53a3246150dc999b5759918ab2e0241e24744380fe8b1f0b34075d3f5514ce`
- Public projection: `MatrixHarness/analysis/orchestration-queue/B2_ATTEMPT2_SNAPSHOT_PROJECTION.md`
- Projection SHA-256: `923749ce97aab6ced5743ea65c957fa8cd494f2778ec528cf175ada28a377c9c`
- MatrixHarness worktree base observed during review: `160ddb722e10e84de1d6e088e44187cf354a2f5a`

At review time the projection was an untracked MatrixHarness worktree file, so its
content digest above, rather than a Git blob or commit, is the exact authority
identity used by this review. The integration receipt should preserve that exact
projection byte sequence in MatrixHarness.

The author commit is a single append: one 32-line JSON file was added and no
other path changed. In particular,
`results/schema/adct-result-snapshot.schema.json`,
`tools/check_adct_result_schema.py`, and the earlier
`results/verified/2026-08-18-adct-quspin-a9680f44.json` are unchanged from the
author parent.

## Field-by-field comparison

The snapshot JSON object is exactly equal to the JSON projection embedded in
the pinned public projection document. The authoritative checklist was also
checked field by field:

| Field | Reviewed snapshot value | Verdict |
|---|---|---|
| `schema_version` | `adct-result-snapshot-v0` | exact match |
| `task_id` | `ADCT-QUSPIN-pilot` | exact match |
| `candidate_commit` | `6cf5bc7bce8e3220c105311a610671efdf3cac0a` | exact match |
| `submission_commit` | `24234dd8872846a0e80b737482215d2cc0006c27` | exact match |
| `scorer_repo` | `MatrixHarness` | exact match |
| `scorer_commit` | `aee7d656288f43befb818c3f77248c77a52f4acb` | exact match |
| `verdict` | `pass` | exact match |
| `layer_receipts[0]` | layer 1 / `eae0ee2481a17cbdcbd329c9edb4b982598e04327ca4c177c870c9c6f5a70e0d` | exact match |
| `layer_receipts[1]` | layer 2 / `66030270961beef2eee8f8f157510a468ae7807eff3e21665f8bc99ad3f9eb51` | exact match |
| `layer_receipts[2]` | layer 3 / `af731b96d687258155f80f24523e87c8cb3bf5836d433d94f89fb1a748e4e25d` | exact match |
| `layer_receipts[3]` | layer 4 / `4d8087de54f2c91f98cc736e5c7a9c7980c9014a24d66bbdd9fc91418bdc2cb5` | exact match |
| `environment_digest` | `f65c41ab663f4149f5f5f34d8d112c318906b416ccb6451a9e001840eb5c29f3` | exact match |
| `machine_fingerprint` | `407cbd811157d9161fc8fb81752091c9817bfa159574cac2399dae82499540e2` | exact match |
| `score_profile_sha256` | `null` | exact match |
| `timestamp` | `2026-08-18T10:11:13Z` | exact match |
| `authority` | `A-0034` | exact match |

The aggregate scored-receipt SHA-256
`987a77551c4ef9e470c3bcb3edd93d09ac1714421affe9d13c14a2ad0df4db66`
does not occur anywhere in the snapshot. It was not substituted for a layer
receipt and was not placed in `score_profile_sha256`; the latter is explicitly
`null`, as directed by the public projection.

## Mechanical checks

- `python3 tools/check_adct_result_schema.py`: pass; schema shape, empty
  template, populated positive control, 26 record negative controls, and five
  schema-drift controls all passed.
- Direct `tools.check_adct_result_schema.validate_record(...)` on the new
  snapshot: pass.
- `jsonschema.Draft202012Validator` with `FormatChecker` on the new snapshot:
  pass.
- Parsed-object equality against the projection's fenced JSON object: pass
  (`13` top-level fields).
- Explicit aggregate-absence and `score_profile_sha256 is None` assertions:
  pass.
- `git diff --check` on the author commit's snapshot addition: pass.
- Commit-boundary check: exactly one added snapshot; schema, checker, and the
  existing verified snapshot are unchanged.

## Review boundary and nonclaims

This review used only the public projection, public schema/checker, the prior
public snapshot, the new snapshot, and the orchestration reply authorizing the
projection. It did not open the underlying official receipt, raw layer results,
scoring inputs, score windows, or other restricted evaluation material. It did
not recompute the projection's derivation rules, rerun grading, or independently
establish the scientific verdict. The verdict here accepts exact projection,
schema, and append-only structure alignment for the reviewed commit; it is not
a new grading or scientific-release claim.

No snapshot, schema, checker, or prior verified result was modified by this
review. No commit, merge, or push was performed.
