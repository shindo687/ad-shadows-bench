# C-4 LCM capability matrix independent review

Date: 2026-08-19

Status: independent review complete

## Package verdict

**ACCEPT at author tip `998aef253c92fb59ef0cd510abb73b024949a704`.**

- Baseline: `78926bc5b0ad818b43d9ed1b06358ea1db86ba95`.
- Original author commit: `6f6f6eeb9a4aea20d50827d5079a5a7013892b02`.
- Reviewed follow-up: `998aef253c92fb59ef0cd510abb73b024949a704`, whose sole parent is the original author commit.
- MatrixHarness authority: `0e96512ffced830df83fc0a89ad84e40cfee32ee`.
- Open must-fix: **none**.
- Open should-fix: **none**.

The original author commit had one must-fix: `--check` compared decoded text, so universal-newline
translation could hide an LF/CRLF byte change despite the advertised byte-for-byte contract. The
follow-up changes only the generator and author build log, uses canonical UTF-8 bytes plus
`read_bytes()` / `write_bytes()`, and rejects the independent CRLF-only control
(`tools/build_capability_matrix.py:790-801`). This finding is resolved at the reviewed tip.

## Review authority and boundary

I read the applicable repository instructions, C-4 dispatch, frozen report and draft, AD-BENCH
charter, extraction protocol, repository README, author build log, and all eight author-added files.
The vendored report and draft compare byte-identically with the two MatrixHarness blobs at the
pinned authority; their SHA-256 values are also pinned in the generator
(`tools/build_capability_matrix.py:34-43`) and emitted in the matrix
(`benchmark/lcm-capability-matrix.json:1296-1307`).

No LCM/WTN query, host execution, benchmark measurement, timing run, or verified-result read was
performed. The only external documentation lookup was the applicable AGENTS-mandated Context7
check of the official `jsonschema` 4.25.1 validator API; it was not a data-source query. Exact-version
execution used the pre-existing read-only local environment, without installation or network use.

## Independent frozen-table recomputation

I used an independent one-off parser that did not import the author generator. It parsed only the
five candidate tables in the frozen report (`evidence/inputs/2026-08-19-lcm-capability-report.md`:
81-92, 131-142, 171-182, 212-225, 252-265) and compared every derived row with canonical JSON.

Compared fields per row were: `host`, `capability_id`, `capability_name`, `description`,
`evidence_level`, `evidence_kind`, `evidence_text`, `evidence_refs`, `workflow_ids`, `edge_ids`,
`cross_host_chains`, `entry_composition`, `new_entry`, `source_new_entry_text`, `priority`, and
`source_line`. Result: **54 rows, 0 field mismatches**.

| Host | Rows | Level | Workflow / relation / analogical | High / medium / low | New / no new | Linked candidates |
|---|---:|---|---:|---:|---:|---:|
| QuSpin | 10 | direct | 6 / 0 / 4 | 3 / 5 / 2 | 5 / 5 | 1 |
| FiPy | 10 | direct | 6 / 1 / 3 | 3 / 4 / 3 | 4 / 6 | 5 |
| BoltzTraP2 | 10 | inferred | 0 / 2 / 8 | 3 / 4 / 3 | 5 / 5 | 2 |
| MDAnalysis | 12 | inferred | 0 / 5 / 7 | 6 / 5 / 1 | 1 / 11 | 5 |
| pymatgen | 12 | inferred | 0 / 2 / 10 | 4 / 7 / 1 | 0 / 12 | 2 |
| **Total** | **54** | **20 direct / 34 inferred** | **12 / 10 / 32** | **19 / 25 / 10** | **15 / 39** | **15 unique** |

These independently recomputed totals agree with the generated human summary
(`benchmark/lcm-capability-matrix.md:13-22`) and machine summary
(`benchmark/lcm-capability-matrix.json:1413-1436`).

### Row fidelity verdict

- `evidence_level` is consistently the explicit C-4 **host tier**: QuSpin/FiPy direct, the other
  three inferred. `evidence_kind` remains row-local; analogical rows under a direct host are not
  silently relabelled as workflow, and relation rows under an inferred host do not promote that
  host. The distinction is explicit in the derived Markdown (`benchmark/lcm-capability-matrix.md:22`).
- `workflow_ids` preserves order and is extracted only from each candidate's Evidence cell; IDs
  from workflow summaries or relation prose are not silently merged. The extraction and validation
  paths are at `tools/build_capability_matrix.py:224-250` and `tools/build_capability_matrix.py:618-626`.
- `new_entry` is a normalized nullable helper identifier, while `source_new_entry_text` preserves
  the source statement (including qualified `No (...)` text); all 54 pairs matched the frozen rows.
- Priority values and entry-composition text matched all 54 rows after removal of Markdown-only
  backticks/bold markers.
- Source inconsistencies are disclosed rather than repaired: 32 table rows are explicitly
  analogical although report prose says 31/54; FiPy has six workflow-prefixed table rows although
  the draft says five direct candidates; BoltzTraP2 has two relation-backed table rows although its
  prose calls all candidates analogical. These are stated at
  `benchmark/lcm-capability-matrix.md:107-113`.

## Cross-host chain recomputation

I reconstructed directions from the frozen per-host cross-software relation sections and mapped
only exact edge IDs occurring in candidate Evidence cells. The result is **12 chains, 14 unique
edges, and 15 unique linked candidates**. Repeated candidates across chains remain repeated only in
the chain membership view, not in the unique linked-candidate denominator.

| Chain | Edge IDs | Candidate IDs |
|---|---|---|
| `vasp_to_quspin` | `edge:002300` | `quspin.dft_to_dynamical_sf` |
| `fipy_to_jax` | `edge:003184` | `fipy.pinn_reference_pipeline`, `fipy.inverse_parameter_estimation` |
| `fipy_to_pinn_jax` | `edge:003185` | `fipy.pinn_reference_pipeline` |
| `fipy_to_lmfit` | `edge:128178` | `fipy.inverse_parameter_estimation` |
| `unet_to_fipy` | `edge:121615` | `fipy.hybrid_unet_timestepping` |
| `fipy_to_tensorflow` | `edge:063907` | `fipy.surrogate_model_training_data` |
| `pyamg_to_fipy` | `edge:026341` | `fipy.multigrid_convergence_study` |
| `vasp_to_boltztrap2` | `edge:002928`, `edge:003369` | `boltztrap2.dft_to_thermoelectric_fom`, `boltztrap2.effective_mass_tensor` |
| `gromacs_to_mdanalysis` | `edge:001564`, `edge:001565` | `mdanalysis.trajectory_to_rdf`, `mdanalysis.ion_distribution_analysis`, `mdanalysis.gmx_to_mdanalysis_pipeline` |
| `amber_to_mdanalysis` | `edge:001562` | `mdanalysis.membrane_analysis_suite`, `mdanalysis.amber_to_mdanalysis_pipeline` |
| `pymatgen_to_vasp` | `edge:001677` | `pymatgen.structure_to_vasp_input` |
| `pymatgen_to_quantum_espresso` | `edge:001676` | `pymatgen.structure_to_qe_input` |

The machine artifact carries the same mapping at
`benchmark/lcm-capability-matrix.json:1163-1278`; the generator's closed edge-to-chain mapping is at
`tools/build_capability_matrix.py:55-75`.

## Coverage denominator and nonclaims

The weighted denominator recomputes exactly as `20 × 1.0 + 34 × 0.5 = 37`. Its naming and scope are
acceptable because:

- the unit is explicitly `capability_id`, not workflow cluster;
- 37 is named `weighted_denominator` / `weighted_candidate_mass`, not observed cluster coverage;
- coverage requires an external exact-ID covered set, and matrix presence never means covered;
- raw and weighted formulas are explicit; unknown IDs fail closed;
- cluster coverage is omitted because the report lacks a candidate-to-cluster mapping.

The contract is machine-readable at `benchmark/lcm-capability-matrix.json:1151-1161`, explained for
humans at `benchmark/lcm-capability-matrix.md:24-29`, and backed by zero/full/mixed weighting controls
at `tools/build_capability_matrix.py:637-655`. Status stays `candidate_unaccepted`; the artifact
explicitly disclaims benchmark verdicts, API revalidation, execution, measurement, scoring, and
cluster coverage (`benchmark/lcm-capability-matrix.json:1281-1285`). No scientific or release claim
is implied by denominator 37.

## Schema, deterministic diff, and negative controls

- `tools/requirements-capability-matrix.txt:1` pins exactly `jsonschema==4.25.1`.
- The schema declares Draft 2020-12, closes the top-level and capability objects, and fixes the
  load-bearing counts/enums (`benchmark/lcm-capability-matrix.schema.json:1-18,92-143,238-280`).
- Under the read-only 4.25.1 interpreter, `Draft202012Validator.check_schema` and full instance
  validation passed. The implementation performs the real meta-schema check before constructing a
  reusable validator (`tools/build_capability_matrix.py:665-676`).
- `--check-schema` passed with 4.25.1 and rejected all declared controls: five semantic-record,
  four schema-drift, and two actual JSON-Schema negatives
  (`tools/build_capability_matrix.py:687-780`).
- Independent controls rejected: terminal-newline capability ID under both schema and semantic
  validation; unknown coverage ID; invalid meta-schema; stale derived content; frozen-source hash
  mismatch; and CRLF-only derived-byte drift.
- `--check` passed on the tracked artifacts and now compares canonical UTF-8 bytes directly
  (`tools/build_capability_matrix.py:790-801`).
- `git diff --check` passed from baseline to reviewed tip.

## Change scope and proportionality

From baseline to reviewed author tip, the author package still consists of exactly eight added
files: schema, canonical JSON, canonical Markdown, two frozen input snapshots, generator, pinned
requirements, and build log. The follow-up modifies only the generator and build log. There is no
change under `results/verified/`.

Static import/call inspection found only Python standard-library modules plus `jsonschema`; there is
no subprocess or network-client import and no online/measurement execution path. The generator reads
only its two fixed frozen snapshots, schema, and derived outputs (`tools/build_capability_matrix.py:34-43`).

The implementation is strict but not materially over-engineered for C-4: it adds no CI platform,
framework, registry migration, host adapter, or measurement runner; it exposes exactly the requested
schema and derived-byte checks. The closed schema and negative controls are proportional to the
explicit requirements for evidence-tier separation, replayability, and fail-closed drift detection.

## Verification receipt

```text
rtk /tmp/ad-shadows-c4-jsonschema-venv/bin/python -c '<version>'
  -> 4.25.1
rtk /tmp/ad-shadows-c4-jsonschema-venv/bin/python -B tools/build_capability_matrix.py --check-schema
  -> schema_valid; 54 rows; 20 direct; 34 inferred; all 5 + 4 + 2 negatives rejected
rtk /tmp/ad-shadows-c4-jsonschema-venv/bin/python -B tools/build_capability_matrix.py --check
  -> derived_files_current for canonical JSON and Markdown
independent frozen-table parser
  -> 54 rows; 0 field mismatches; all requested totals and chain mappings reproduced
independent CRLF-only temporary-copy control
  -> rejected as benchmark/lcm-capability-matrix.md stale
rtk git diff --check 78926bc5... 998aef253...
  -> pass
```

No commit, merge, push, benchmark measurement, LCM/WTN read, or author-file edit was performed by
this reviewer.

## Post-authority review — registry draft input

This section supersedes the authority and exact-tip verdict above after the live C-4 dispatch added
a third frozen input. Historical findings and the 54-row audit remain unchanged.

**ACCEPT at exact follow-up tip `754817b38250de52a6c6572ddcbcb80cfcecfa9f`.**

- Parent: `34c4934382c134fb2c902fb4fea0f3779bdee23a`.
- Live MatrixHarness authority: `999e70241c48a17fe11e40b9299d47cf1c7c1000`.
- Open must-fix: **none**.
- Open should-fix: **none**.

### Live dispatch and third-source identity

The live C-4 dispatch now names three inputs: the report, matrix draft, and
`REGISTRY_SCHEMA_DRAFT.md` (MatrixHarness `FOR_CODEX.md:269-284` at `999e70241...`). The registry
draft was read in full. Its vendored copy is byte-identical to the MatrixHarness blob and has
SHA-256 `351d1bd2c95fe68b532e77c889a2b7cd56f6a7684d4a342548c2b15743765f5c`.

The generator binds the third path, hash, and new authority at
`tools/build_capability_matrix.py:34-45`; `_assert_source_hashes` checks all three frozen inputs at
`tools/build_capability_matrix.py:120-136`. An independent wrong-registry-bytes control was rejected
as a frozen-source hash mismatch. The canonical JSON records the same path/hash/authority at
`benchmark/lcm-capability-matrix.json:1296-1312`, and the generated Markdown exposes them at
`benchmark/lcm-capability-matrix.md:5-10`.

### Schema closure and derived-byte check

`sources` remains a closed object and now requires and defines `registry_draft`
(`benchmark/lcm-capability-matrix.schema.json:29-41`). The generator emits the third source at
`tools/build_capability_matrix.py:378-395`, validates its pinned hash at
`tools/build_capability_matrix.py:611-618`, and includes an actual JSON-Schema negative that deletes
the source (`tools/build_capability_matrix.py:776-784`). Independent Draft 2020-12 validation under
`jsonschema==4.25.1` also rejected the deletion with validator `required` at path `sources`.

Both exact-version commands pass at this tip:

```text
rtk /tmp/ad-shadows-c4-jsonschema-venv/bin/python -B tools/build_capability_matrix.py --check-schema
  -> schema_valid; 54 rows; 20 direct; 34 inferred; all 5 + 4 + 3 negatives rejected
rtk /tmp/ad-shadows-c4-jsonschema-venv/bin/python -B tools/build_capability_matrix.py --check
  -> derived_files_current for canonical JSON and Markdown
```

Thus the new authority/source metadata is present in both derived artifacts and protected by both
source-hash and schema-required controls; canonical UTF-8 byte comparison remains active.

### Consumer-field non-invention

The registry draft's purpose sentence mentions recording “由谁消费”, but its normative “最小字段”
section defines exactly the same ten fields already required by C-4: `host`, `capability_id`,
`capability_name`, `evidence_level`, `evidence_kind`, `workflow_ids`, `cross_host_chains`,
`entry_composition`, `new_entry`, and `priority` (vendored draft lines 9-20). It defines neither a
consumer field name nor a type, cardinality, identifier namespace, or value universe; it also says
the draft defines what the consumer side sees, not implementation details (lines 30-34).

An independent extraction confirmed all ten minimum fields are present in each matrix record and no
record/schema key contains `consumer`. Not inventing a consumer field is therefore the correct
minimal interpretation: adding one now would fabricate a contract that the authority has not
specified. Consumer attribution remains a future schema decision, not a C-4 omission.

### Payload and repository invariants

- The canonical subtrees `capabilities`, `summary`, `cross_host_chains`, `coverage_model`,
  `source_epoch`, and `non_claims` have the identical normalized SHA-256 before and after the
  follow-up: `ad2b71d12eac2af2f3779a76b3c7f370df13894d9e197ac88620079ce2053fa5`.
  Therefore all prior 54-row, host/evidence/priority/new-entry, coverage, and chain verdicts remain
  bound without reinterpreting the frozen candidate tables.
- The follow-up changes exactly six paths: adds the registry draft snapshot and updates only the
  schema, canonical JSON, canonical Markdown, generator, and author build log.
- `results/verified/` has the identical tree ID on parent and tip:
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`; no verified result changed.
- `tools/check_adct_result_schema.py` and `tools/check_frozen4_registry_discovery.py` pass without
  writing a snapshot, grading, timing, or eager host/candidate imports.
- `git diff --check 34c4934382... 754817b382...` passes.

No author file was changed by this post-authority reviewer; only this append-only review section was
added. No commit, merge, push, measurement, or LCM/WTN read was performed.
