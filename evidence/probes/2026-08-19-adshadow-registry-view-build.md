# C-7 adshadow registry view v0 build receipt

Status: `blocked_preflight_missing_frozen_inputs`
Date: 2026-08-19
Target baseline: `ad-shadows-bench@5f3a77a3a8454d705c4d9c0994dcce65cc3421fc`

## Scope

C-7 requests a deterministic, read-only bench-side registry view. The intended
delivery is a closed JSON schema, a generator with schema and byte-diff checks,
`generated/adshadow-registry.json`, and a human-readable summary. This receipt is
incremental preflight evidence; no generator or derived registry bytes are claimed
while required frozen inputs are missing.

Hard boundaries observed so far:

- no measurement, candidate, host, timer, grader, or scorer was run;
- no file under `results/verified/` was written;
- no new repository, `adct-grading`, authority surface, or `adshadow` core change;
- no hidden, gold, custody, reference-package, or `ad-oracle-core` material read;
- live external facts are not promoted into registry authority.

## Live authority

The owner supplied C-7 in
`MatrixHarness/analysis/orchestration-queue/FOR_CODEX.md`. At preflight the
MatrixHarness checkout was
`75300254b3bd341a38f10611774e378fccfb465f`, while the dispatch file was modified
working-tree content with SHA-256
`1b1cd0ac77e5f4fd5706538b39f2c534c5d803756eb5b73524896f7fe4f221b0`.

The related boundary inputs were also uncommitted working-tree bytes:

- `analysis/orchestration-queue/ADSHADOW_CORE_REGISTRY_DECISION.md`, SHA-256
  `14b1a869a7d8730c5efb88f3e0378cb5cb1da95bae882ece98759834e15db679`;
- `analysis/orchestration-queue/ADCT_L2_COLLABORATOR_HANDOFF_BRIEF.md`, SHA-256
  `d2a458d8452e101a6eacbc1e8cba72430c36e7d0038faf2978d248cfe9d6e3b5`.

These bytes authorize a preflight but cannot be represented as committed upstream
authority. A generated source ledger must bind their byte digests or later replace
them with real commit identities.

## Frozen inputs independently available

| role | locator | identity | usable fact classes |
|---|---|---|---|
| LCM candidate matrix | `benchmark/lcm-capability-matrix.json` | SHA-256 `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` | 54 candidate rows; direct/inferred; root `candidate_unaccepted`; source workflow/edge refs; `new_entry` proposal |
| benchmark target manifest | `benchmark/problems.json` | SHA-256 `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579` | 18 targets; existing protocol ID; runner/check refs; allowlisted lifecycle facts |
| verified snapshot set | Git tree `results/verified/` | tree `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`, 24 files | path/identity references only; no scientific values, timing, windows, gates or verdict promotion |
| ADCT public-source projection | `templates/adct-task-repo/SOURCE_BOUNDARY.md` | SHA-256 `089d7f6d34d1301d2d6644677d89a801f3e771e6d3d5f7efa309525cba375a0e` | time-bound public task surface at `adct-quspin@82b658133ba4ed6934531208d540749aac1cbe18`; source-face digests; no host-specific task facts |
| MatrixLab LCM/workflow projection | the frozen matrix source ledger and row `workflow_ids` / `edge_ids` | matrix-bound source epoch | opaque public provenance refs only; no live query or status upgrade |

The public task remote was independently observed still at
`82b658133ba4ed6934531208d540749aac1cbe18`. This observation corroborates the
checked-in source ledger; it is not itself a generator input.

## Required inputs not found

### 1. C-6 interface-bridge inventory

The C-7 dispatch says C-6 supplied a first public `capability_id -> protocol/adapter`
crosswalk. No C-6 or interface-bridge artifact exists in:

- the current `ad-shadows-bench` tree;
- its visible local/remote branches;
- the MatrixHarness orchestration queue or its visible branch history;
- the local file inventory searched by exact C-6/interface-bridge names.

The public matrix and benchmark protocols do not contain a frozen join key. The
accepted C-5 design explicitly states that no frozen
`protocol_id <-> capability_id` mapping exists and forbids guessing by host or name.
Creating a semantic mapping in generator code would make the registry a hand-written
fact source and violate C-7.

Minimum unblock input: exact path/repository, commit and SHA-256 for a closed C-6
projection whose rows contain at least `capability_id`, `target_id`, `protocol_id`,
public protocol source ref, public adapter source ref, match classification and
review status.

### 2. MatrixHarness receipt projection

C-7 names MatrixHarness receipts as an input but gives no safe locator or projection.
The governing non-custody brief forbids reading custody-named files and protected
ADCT lanes. The collaborator handoff independently says the custody sanitized
projection has not yet been returned. Result snapshot `authority` identifiers are
not substitute receipt records, and their presence cannot authorize opening a
protected source.

Minimum unblock input: a public/sanitized, commit- and digest-bound projection with
only record ID, public task ID, candidate/submission commit, public result reference,
authority ID and source commit. It must exclude fixture, layer payload, score/window,
machine/environment details, hidden paths and signatures. Alternatively C-7 authority
must explicitly say MatrixHarness receipt ingestion is deferred in v0.

### 3. Actual instantiated public task manifest

The checked-in ADCT template ledger proves public mechanics and the source commit,
but deliberately strips the repository-specific locator and host/task fields. The
three ADCT snapshots identify `ADCT-QUSPIN-pilot`, but snapshot presence does not
manufacture `task_repo` or `package_repo` authority.

Minimum unblock input: a public task manifest or sanitized projection that binds
`task_id`, public task repository locator, source commit, and public package-repo
locator if one is authorized. Missing package-repo identity should remain `null`, not
be inferred from a candidate name or a prohibited reference repository.

## Fail-closed design once inputs arrive

The implementation should retain the accepted C-5 two-collection model rather than
flatten unrelated facts:

1. `benchmark_targets[]`: target, host, existing protocol and adapter refs, allowlisted
   source-preserving state facts, verified path refs;
2. `capability_candidates[]`: the 54 matrix rows, evidence level, source-preserving
   `candidate_unaccepted`, boolean `new_entry`, proposed entry ID, and first-wave
   priority (`QuSpin`/`FiPy` before the other hosts);
3. `crosswalks[]`: only independently reviewed C-6 rows; no inferred join;
4. `public_tasks[]`: only commit-bound public task projections;
5. `input_gaps[]`: missing or firewall-blocked source classes.

Each state fact must retain `source_ref`, exact JSON Pointer and scalar value. The
generator must ignore gate verdicts, snapshot measurements, timings, windows and
speed fields. `--check-schema` must use the pinned Draft 2020-12 validator;
`--check` must rebuild in memory and compare canonical UTF-8 bytes. Neither command
may import a runner, candidate or grader.

## Preflight checks

- baseline `tools/check_adct_result_schema.py`: pass; no custody read or snapshot write;
- baseline `tools/check_frozen4_registry_discovery.py`: pass; no eager host/candidate import;
- capability matrix schema validation with `jsonschema==4.25.1`: pass;
- capability matrix deterministic byte check: pass;
- `results/verified/` baseline tree recorded above and unchanged.

No registry output is emitted at this stage because doing so would misrepresent the
missing C-6, receipt and task-manifest sources as a completed deterministic view.

## 2026-08-19 C-6b unblock and author implementation

Status: `author_implementation_complete/pending_independent_review`
Input baseline: `ad-shadows-bench@518036b0c6c5dec4b894170117a3e69b82aac8fc`

The owner subsequently narrowed and re-authorized C-7 against committed public
bench inputs. C-6b is now merged and pushed with an independent
`independent_review/pass` receipt. The effective reviewed relation input is author
revision `d33ac49df71e25ef7b834cf81bb3ee9664eed7d7`, manifest SHA-256
`1fbbde562bf4aaa0eec6691ef4c2e5e0a2d7d124f8e158d83f2a0a91fe6d41d4`,
review revision `d9b051eb3973f297263e3543dac503288e38c6ee`, and review SHA-256
`ba9584201d4ecf7403e42df576be166fe820b256849e76c5d213825af60f7768`.
This closes the first preflight blocker. Under the narrowed v0 scope, repository
bindings and MatrixHarness custody receipt projection remain explicit typed gaps;
they are not guessed or filled from snapshot names.

### Delivered minimal surface

| file | role |
|---|---|
| `benchmark/adshadow-registry-view.schema.json` | closed Draft 2020-12 view schema |
| `tools/build_adshadow_registry.py` | one deterministic static builder plus the two read-only CI modes |
| `generated/adshadow-registry.json` | machine-readable, non-authoritative derived view |
| `generated/adshadow-registry.md` | human-readable summary generated from the same in-memory object |
| this receipt | append-only author evidence |

No service, plugin, DSL, new repository, core API, execution registry, or new
authority object was added. The builder statically parses public adapter metadata;
it never imports an adapter, host, candidate, runner, grader, or scorer.

### Deterministic projection

- 54 C-4 capability rows remain in exact source order, with QuSpin and FiPy as the
  first 20 rows;
- C-6b relation counts remain exactly `exact=0`, `component=9`,
  `proposed_new_entry=15`, `unmatched=30`;
- 18 public benchmark targets and all 19 public Protocol/adapter routes are exposed;
  `blt2.dos_histogram_wrt_sample_weights` is retained as the one public route without
  a top-level benchmark target rather than being silently dropped;
- 16 capability rows carry one or more C-6b-reviewed public component matches; this
  includes proposal rows that cite existing component routes and is not exact or
  complete capability coverage;
- all 24 tracked verified snapshots are represented exactly as `{path, sha256}`
  references: 21 attach to public ADBC targets and 3 attach to the public task ID
  `ADCT-QUSPIN-pilot`;
- `task_repo`, `package_repo`, and the ADCT task host remain `null` where the
  authorized inputs do not freeze them;
- the two typed gaps are `repository_bindings/input_gap` and
  `matrixharness_receipt_projection/deferred_by_scope`.

The source ledger binds the C-4 matrix, C-6b manifest and review, problem manifest,
the complete public adapter metadata index, and the complete verified-snapshot
identity index. Their derived index SHA-256 values are
`1dccf411f2ea77acef6327211aaa5c8b656ed6b1322f54da707ff1d77623d391`
for adapters and
`2d8129661ce6fd7bbeabc15d1cb29bc6dc3671472e1dfb5ed41be80a165d125c`
for verified snapshots.

### Author checks

Using the existing pinned `jsonschema==4.25.1` environment:

1. `python tools/build_adshadow_registry.py --check-schema` — PASS. It validates
   the Draft 2020-12 meta-schema and tracked instance, rejects relation promotion,
   row deletion, load-bearing schema drift, snapshot payload injection, forbidden
   gate pointers, invented repository bindings, and a trailing-newline path;
2. `python tools/build_adshadow_registry.py --check` — PASS. It rebuilds both
   generated files in memory and compares `Path.read_bytes()`, so newline-byte drift
   is observable;
3. `python tools/build_capability_matrix.py --check-schema` and `--check` — PASS;
4. `python tools/check_adct_result_schema.py` — PASS without grading or writes;
5. `python -m py_compile tools/build_adshadow_registry.py` — PASS;
6. recursive field scans found no copied gate, verdict, candidate, environment,
   machine, timing, window, raw, oracle, or speed field in the generated view;
7. `results/verified/` remains the unchanged Git tree
   `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`.

### Nonclaims

- This is a deterministic bench-side view, not a registry authority, acceptance
  decision, scientific result, or replacement for the lazy execution registry.
- Public adapter matches preserve reviewed component relations only. They do not
  prove complete capability ownership and never upgrade a C-6b status to `exact`.
- Snapshot presence is not reinterpreted as a measurement verdict or custody
  receipt, and snapshot payload values are not copied.
- No live LCM/WTN query, benchmark, measurement, timing, candidate execution,
  grader, or scorer was run.
- The historical preflight section above remains an immutable record of the earlier
  authority state; this section records the later, explicit C-6b-based unblock.

## Author repair after first independent review

The first independent review found one must-fix: the ledger pinned revision
`518036b0c6c5dec4b894170117a3e69b82aac8fc` for `benchmark/problems.json`, the
public adapter index, and the verified snapshot index, but the generator originally
recomputed their digests without rejecting drift. A changed input could therefore
have been regenerated as a new digest paired with the old revision.

The repair is deliberately narrow:

- freeze the problem-manifest SHA-256, adapter-index SHA-256, and snapshot-index
  SHA-256 already recorded by the accepted author view;
- make the same `_require_digest` guard load-bearing in normal generation and in
  three synthetic byte/index drift controls;
- report all three rejected controls in `--check-schema` output;
- clarify the ordering declaration to match the actual collections: C-4 order for
  capabilities, problem-manifest order for targets, and lexical order for public
  protocols/tasks.

No field, relation, count, source file, or hard boundary changed. Post-repair schema
and byte checks pass, with all three input-drift controls rejected. Final acceptance
remains pending the same independent reviewer's narrow post-fix regression.
