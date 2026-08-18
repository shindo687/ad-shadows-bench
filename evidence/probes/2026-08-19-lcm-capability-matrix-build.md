# LCM capability matrix build log

Date: 2026-08-19

Status: author implementation complete; independent review pending

## Frozen authority

- MatrixHarness report:
  `analysis/lcm-integration-mining-20260819/REPORT.md`
- MatrixHarness design draft:
  `analysis/orchestration-queue/LCM_CAPABILITY_MATRIX_DRAFT.md`
- Dispatch authority: `analysis/orchestration-queue/FOR_CODEX.md`, task C-4.
- Target baseline: `ad-shadows-bench@78926bc5b0ad818b43d9ed1b06358ea1db86ba95`.

## Scope and nonclaims

- Build deterministic canonical JSON and Markdown from frozen, vendored input bytes.
- Preserve report hashes and the `candidate_unaccepted` source status.
- Keep direct and inferred evidence separate, including weighted summaries.
- Do not query LCM/WTN, rerun measurements, score a benchmark, or change verified results.
- Use only Python's standard library; do not introduce a generator framework or online dependency.

## Incremental decisions

- Repository-local CI configuration is absent at the baseline. C-4 will expose exactly two
  offline check modes (schema validation and derived-file diff) without inventing a new CI
  platform configuration.
- MatrixHarness authority bytes were committed as
  `0e96512ffced830df83fc0a89ad84e40cfee32ee`. A live authority append later added
  `REGISTRY_SCHEMA_DRAFT.md`; it was frozen in follow-up MatrixHarness commit
  `999e70241c48a17fe11e40b9299d47cf1c7c1000`. The vendored snapshots are byte-identical:
  report SHA-256 `bf92554341fde30a644534a3123b7bd45535c7fb7105f97533984d283c478f5f`;
  matrix draft SHA-256 `33a3b6373daaf674913f0bac8d62035635a859560a935826aba1cd08fb1fe303`;
  registry draft SHA-256 `351d1bd2c95fe68b532e77c889a2b7cd56f6a7684d4a342548c2b15743765f5c`.
- `evidence_level` is the C-4 host tier: QuSpin/FiPy are direct (20 rows); BoltzTraP2,
  MDAnalysis, and pymatgen are inferred (34 rows). `evidence_kind` remains row-local:
  12 workflow, 10 relation, and 32 analogical rows.
- The 54 source rows contain 19 high, 25 medium, and 10 low priorities; 15 rows request a
  new entry. Twelve exact directed chains cover 14 cross-software edges and 15 candidates.
- The frozen prose's `31/54` analogical total and FiPy `5` direct-candidate summary do not
  match the candidate tables (32 analogical rows; six FiPy workflow-prefixed rows plus one
  relation row). Generated artifacts disclose these discrepancies and do not silently repair
  the source.
- Coverage is exact-ID based. Raw denominator is 54; weighted denominator is
  `20 × 1.0 + 34 × 0.5 = 37`. Matrix presence alone does not mark a capability covered.
- Cluster coverage is omitted because the frozen input has no candidate-to-cluster mapping and
  contains inconsistent cluster counts.
- The registry draft repeats the same ten minimum row fields and classifies the registry as a
  generated consumer view. Its prose mentions recording consumers but defines no consumer field or
  value universe, so C-4 does not invent one; consumer attribution remains a future schema decision.

## Delivered mechanics

- `tools/build_capability_matrix.py` strictly parses the five known candidate tables, fails
  closed on source-hash, row-count, evidence, priority, new-entry, chain, and summary drift,
  and emits deterministic JSON/Markdown without a current timestamp.
- `benchmark/lcm-capability-matrix.schema.json` is a closed Draft 2020-12 contract.
- `--check-schema` uses `jsonschema.Draft202012Validator` for real meta-schema and instance
  validation, then runs five semantic, four schema-drift, and three JSON-Schema negative
  controls. The isolated CI dependency is pinned in
  `tools/requirements-capability-matrix.txt`; Context7 `/python-jsonschema/jsonschema/v4.25.1`
  confirmed the `check_schema` then reusable-validator pattern.
- `--check` rebuilds both derived artifacts in memory and requires exact bytes. Existing
  result-schema and fresh-process registry baselines remain available as non-C-4 regressions.
- Reviewer preflight found that the first implementation compared `Path.read_text()` values,
  which could normalize CRLF to LF. The check/write paths now encode canonical UTF-8 once and
  use `read_bytes()` / `write_bytes()`; a CRLF-only mutation is an explicit rejected control.

## Check receipt

- `python3 -B tools/build_capability_matrix.py --check-schema`: pass; 54 rows, 20 direct,
  34 inferred; five semantic, four schema-drift, and three actual JSON-Schema negatives rejected.
- `python3 -B tools/build_capability_matrix.py --check`: pass; canonical JSON and Markdown
  are byte-current.
- Independent Draft 2020-12 meta-schema and record validation: pass. Terminal-newline ID,
  unknown coverage ID, stale derived file, and source-hash mismatch controls: rejected.
- A fresh temporary environment installed the pinned `jsonschema==4.25.1`; both
  `--check-schema` and `--check` passed under that exact version.
- Markdown table widths and `git diff --check`: pass.
- Existing `tools/check_adct_result_schema.py` and
  `tools/check_frozen4_registry_discovery.py`: pass.
- A first synthetic stale-file probe pointed `MARKDOWN_PATH` outside the repository and hit a
  path-reporting `ValueError` before the intended assertion. The probe was rerun in a temporary
  directory under the repository and rejected the stale bytes as intended; normal CLI paths
  were unaffected.
