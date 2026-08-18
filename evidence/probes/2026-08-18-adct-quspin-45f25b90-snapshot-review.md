# Independent review: ADCT-QUSPIN cohort-a attempt-2 snapshot

Date: 2026-08-18

Package verdict: `independent_structure_acceptance/pass`

Must-fix findings: none.

## Reviewed identities and boundary

- Exact author commit: `b8b642cbe25fdc1fddf9c12775633c2eff7356fc`
- Author parent: `a2cee046f468b184863b16664e7b0592e9d27b55`
- Added snapshot: `results/verified/2026-08-18-adct-quspin-45f25b90.json`
- Snapshot SHA-256: `c276cfc32b6ece44a6f90e88b2b2459aa33bc2b3410f7370ea814ad0561fcb77`
- Authoritative public projection:
  `MatrixHarness/analysis/orchestration-queue/COHORT_A_ATTEMPT2_SNAPSHOT_PROJECTION.md`
- Projection SHA-256:
  `74b22d66f0ffc0de9e9bc680ee115c813ab6d8022d44eb5ef3132d26120d0e9b`
- Referenced public derivation rules:
  `MatrixHarness/analysis/orchestration-queue/B2_ATTEMPT2_SNAPSHOT_PROJECTION.md`
  at MatrixHarness commit `03f4cd3d73b0648f53d6dddd4b4dc966849d1b4e`,
  SHA-256 `923749ce97aab6ced5743ea65c957fa8cd494f2778ec528cf175ada28a377c9c`.
- MatrixHarness HEAD observed during review:
  `5ceb326a139489ba0462f8006ac3d62632d4867d`.

The cohort-a projection was an untracked MatrixHarness worktree file at review
time. This review therefore binds it by exact path and SHA-256. The integration
receipt should preserve those exact projection bytes in MatrixHarness.

The author commit is a single append: one 32-line JSON file was added and no
other path changed. The result schema, schema checker, and every pre-existing
verified snapshot are unchanged from the author parent.

## Field-by-field verdict

The new snapshot's 13-field JSON object exactly matches the authoritative
projection checklist:

| Field | Snapshot value | Verdict |
|---|---|---|
| `schema_version` | `adct-result-snapshot-v0` | exact match |
| `task_id` | `ADCT-QUSPIN-pilot` | exact match |
| `candidate_commit` | `45f25b904843848f89b23826fc4dcfc70935370e` | exact match |
| `submission_commit` | `c51612a5dd61e59dbf6c8c745662956fb675b985` | exact match |
| `scorer_repo` | `MatrixHarness` | exact match |
| `scorer_commit` | `aee7d656288f43befb818c3f77248c77a52f4acb` | exact match |
| `verdict` | `pass` | exact match |
| `layer_receipts[0]` | layer 1 / `643a9eaef847355b77d56bef6e32e323aacf49a9f702e01f9b2f554b89e0b184` | exact match |
| `layer_receipts[1]` | layer 2 / `66030270961beef2eee8f8f157510a468ae7807eff3e21665f8bc99ad3f9eb51` | exact match |
| `layer_receipts[2]` | layer 3 / `af731b96d687258155f80f24523e87c8cb3bf5836d433d94f89fb1a748e4e25d` | exact match |
| `layer_receipts[3]` | layer 4 / `5132a5266ba6e39fde30d514fe65133ba8c073394385f68cf974d17ee62adad7` | exact match |
| `environment_digest` | `f65c41ab663f4149f5f5f34d8d112c318906b416ccb6451a9e001840eb5c29f3` | exact match |
| `machine_fingerprint` | `407cbd811157d9161fc8fb81752091c9817bfa159574cac2399dae82499540e2` | exact match |
| `score_profile_sha256` | `null` | exact match |
| `timestamp` | `2026-08-18T12:09:13Z` | exact match |
| `authority` | `A-0035` | exact match |

The layer indices are ordered exactly `1, 2, 3, 4`, with the projected digest
at each position. Aggregate SHA-256
`2616c019812fb9d949ca878ec73557fe1d27be02781d3c2b078b4901bf7d56ab`
does not occur in the snapshot and was not substituted for any layer digest.
`score_profile_sha256` is explicitly `null`.

## Mechanical checks

- `python3 tools/check_adct_result_schema.py`: pass, including 26 record
  negative controls and five schema-drift controls.
- Direct `tools.check_adct_result_schema.validate_record(...)`: pass.
- `jsonschema.Draft202012Validator` with `FormatChecker`: pass.
- Independent parsed-object comparison with the 13 projected fields and
  explicit `1, 2, 3, 4` layer-order assertion: pass.
- Aggregate-absence and `score_profile_sha256 is None` assertions: pass.
- `git diff --check` on the snapshot addition: pass.
- Commit-boundary check: exactly one snapshot added; schema, checker, and all
  older verified snapshots unchanged.

## Nonclaims

This review did not open the underlying official receipt or any restricted
evaluation material. It did not rerun scoring, recompute the projection's
derivation rules, validate raw layer results, or independently establish the
scientific verdict. It accepts only exact projection, schema, and append-only
structure alignment for the reviewed commit. No snapshot, schema, checker, or
prior result was modified, and no commit, merge, or push was performed.
