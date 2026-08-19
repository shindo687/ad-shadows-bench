# C-7 adshadow registry view v0 independent review

Review role: independent adversarial reviewer; not the C-7 author.

Review date: 2026-08-19

Exact author commit reviewed:
`41a989bd7f36c69251fcd840f7821bdd1ce3bdb3`

Exact author tree:
`b70ea3d12f9ec0b2018df656f25a9192e40c42f9`

Author parent and requested baseline:
`518036b0c6c5dec4b894170117a3e69b82aac8fc`

## Initial verdict

`independent_review/must_fix`

The registry content at the exact author commit is conservative and mechanically
consistent with the permitted public inputs. One load-bearing fail-closed defect
remains in the generator's source ledger: three inputs can drift while retaining
the old baseline revision. This must be fixed before pass.

## Must-fix finding

### MF-1 — three baseline source-ledger revisions are not bound to their bytes

`tools/build_adshadow_registry.py:45-50` freezes one baseline revision but only
three reviewed digests. `_assert_reviewed_inputs()` at lines 130-150 checks the
C-4 matrix and the two C-6b artifacts. The problem manifest, adapter metadata
index, and verified-snapshot index are then recomputed at lines 173-190 while
their `revision` remains the fixed baseline
`518036b0c6c5dec4b894170117a3e69b82aac8fc`.

An independent in-memory drift probe replaced only those three digest functions.
`build_registry()` accepted all three altered values and emitted:

- `problem_manifest`: revision `518036b...`, SHA-256 `aaaa...aaaa`;
- `public_adapter_metadata`: revision `518036b...`, index SHA-256 `bbbb...bbbb`;
- `verified_snapshot_index`: revision `518036b...`, index SHA-256 `cccc...cccc`.

No author file was changed by this probe. The behavior proves that a dirty or
later public input can be paired with a stale revision and written into both
derived artifacts by the default mode. The current tracked hashes happen to be
correct at the exact author commit, but the generator does not preserve that
truth after input drift.

Minimal required correction: freeze the exact `benchmark/problems.json` SHA-256,
the exact public-adapter file-index SHA-256, and the exact verified-snapshot
file-index SHA-256, and reject any mismatch in `_assert_reviewed_inputs()` before
generation. Add a negative control that actually changes at least one of these
load-bearing values and demonstrates fail-closed rejection. No new service,
framework, DSL, registry authority, or CI subsystem is needed.

## Independent reconstruction that passed

### Repository and source identities

- `HEAD` is the exact author commit above; `HEAD^{tree}` is the exact author tree
  above; the sole parent and local `master` are the requested baseline.
- The author range adds only the schema, generator, JSON view, Markdown view,
  and append-only build receipt. It changes no `src`, adapter, public problem,
  or `results/verified` byte.
- Exact historical blob checks reproduce: C-4 at the baseline
  `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d`,
  problems at the baseline
  `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579`,
  C-6b manifest at `d33ac49d...`
  `1fbbde562bf4aaa0eec6691ef4c2e5e0a2d7d124f8e158d83f2a0a91fe6d41d4`,
  and C-6b review at `d9b051eb...`
  `ba9584201d4ecf7403e42df576be166fe820b256849e76c5d213825af60f7768`.
- The actual adapter index is
  `1dccf411f2ea77acef6327211aaa5c8b656ed6b1322f54da707ff1d77623d391`;
  the actual snapshot index is
  `2d8129661ce6fd7bbeabc15d1cb29bc6dc3671472e1dfb5ed41be80a165d125c`.
  The current bytes equal the baseline bytes. MF-1 concerns later drift, not an
  incorrect digest in the tracked view.

### C-4, C-6b, target, and route projection

- Independently parsed C-4, the C-6b Markdown table, the generated JSON, public
  problem metadata, and adapter ASTs without importing an adapter or host.
- All 54 rows have exact ordered equality for capability ID and host across C-4,
  C-6b, and the registry. The first 20 rows are exactly ten QuSpin followed by
  ten FiPy rows.
- Relation counts are exactly `0 exact / 9 component / 15 proposed_new_entry /
  30 unmatched`. The 15 proposal rows equal the 15 non-null C-4 `new_entry`
  rows in order. No exact or unmatched row carries a public match.
- There are exactly 18 public benchmark targets and 19 distinct static
  Protocol/adapter routes. All route tuples resolve exactly through the public
  problem manifest; `blt2.dos_histogram_wrt_sample_weights` is the sole route
  without a top-level target.
- Exactly 16 capability rows have one or more C-6b-reviewed public component
  matches: nine `component` rows and seven `proposed_new_entry` rows with
  explicitly partial existing components. Every adapter/protocol/target/host
  tuple resolves exactly. No status is upgraded and no complete-coverage claim
  appears.

### Verified snapshots and gaps

- Exactly 24 files exist under `results/verified`; the generated view contains
  exactly 24 refs, 24 unique paths, and exact path/SHA-256 equality to disk.
  Twenty-one attach to public benchmark targets and three attach to the one
  public task record. Every ref object has exactly `{path, sha256}`.
- Recursive generated-key inspection found no copied snapshot gate, verdict,
  raw, window, timing, oracle, environment, machine, or candidate payload field.
- `task_repo` and `package_repo` are null for every target/task. The public task
  host is null. Missing repository bindings and the out-of-scope receipt
  projection remain typed gaps; snapshots are not presented as receipts.
- `results/verified` remains exact tree
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d` at the baseline and author commit.

### Schema, derived bytes, and side effects

- Context7 documentation for `python-jsonschema/jsonschema` v4.25.1 confirms
  `Draft202012Validator.check_schema()` checks against the draft meta-schema,
  and validator `iter_errors()`/`validate()` performs instance validation.
- The default Python environment had jsonschema 4.23.0, and the C-7 pinned-version
  guard correctly rejected it. A one-use `/tmp` dependency directory with exact
  `jsonschema==4.25.1` then passed `--check-schema`, including all three semantic,
  five schema-drift, and four JSON-Schema negative controls.
- An independent Draft 2020-12 validation passed. Five additional load-bearing
  instance negatives were rejected: extra snapshot payload, non-null task repo,
  extra top-level field, missing candidate relation status, and newline-bearing
  snapshot path. All 12 object schemas are closed with
  `additionalProperties: false`.
- `--check` passed. Real temporary-file probes showed both CRLF substitution and
  an arbitrary appended byte are rejected as stale through `read_bytes()`.
- Generated Markdown independently reproduces all 18 target rows, 19 route rows,
  and 54 capability rows in JSON order. The tracked generator also regenerates
  both canonical files byte-for-byte.
- With `Path.write_bytes` and `Path.mkdir` trapped, both read-only modes passed
  without attempting a write. Redirecting default mode to a temporary directory
  created exactly `generated/adshadow-registry.json` and
  `generated/adshadow-registry.md`.
- Static import/effect scans and a runtime import audit found no adapter, host,
  candidate, runner, grader, or scorer import/execution route. The author range
  changes no core API and no verified result.

## Mechanical command record

The review used these exact command families in the isolated worktree; inline
Python probes were read-only with temporary files confined to `/tmp`:

```sh
rtk git status --short --branch
rtk git rev-parse HEAD
rtk git rev-parse HEAD^{tree}
rtk git rev-parse master
rtk git show -s --format=%P HEAD
rtk git diff --name-status 518036b0c6c5dec4b894170117a3e69b82aac8fc 41a989bd7f36c69251fcd840f7821bdd1ce3bdb3
rtk git rev-parse 41a989bd7f36c69251fcd840f7821bdd1ce3bdb3:results/verified
rtk git rev-parse 518036b0c6c5dec4b894170117a3e69b82aac8fc:results/verified
rtk git diff --name-only 518036b0c6c5dec4b894170117a3e69b82aac8fc 41a989bd7f36c69251fcd840f7821bdd1ce3bdb3 -- results/verified adapters src benchmark/problems.json
rtk git show <revision>:<public-input> | rtk sha256sum
rtk python3 tools/build_adshadow_registry.py --check-schema
rtk python3 tools/build_adshadow_registry.py --check
rtk env PYTHONPATH=/tmp/c7-jsonschema-4.25.1 python3 tools/build_adshadow_registry.py --check-schema
rtk python3 tools/build_capability_matrix.py --check-schema
rtk python3 tools/build_capability_matrix.py --check
rtk rg -n '^(from|import) ' tools/build_adshadow_registry.py
rtk rg -n 'write|unlink|rename|replace|mkdir|subprocess|import_module|__import__|exec\(|eval\(|runpy|Popen|system\(' tools/build_adshadow_registry.py
```

The corrected independent reconstruction reported: 54 capability rows, 20
first-wave rows, 18 targets, 19 routes, one unbound route, 16 matched capability
rows, 24 unique snapshot refs (21 target + 3 task), and Markdown row counts
18/19/54. An initial inline parser invocation failed only because the reviewer
escaped Markdown backticks incorrectly; the corrected independent parser passed
all assertions and is the result reported above.

## Firewall and nonclaims

- Read inputs were limited to the repository's public C-4 matrix, C-6b manifest
  and review, public problem/adapter metadata, `results/verified`, author diff,
  and the explicitly required MatrixLab Charter/Extraction Protocol.
- No MatrixHarness protected analysis, custody, gold, hidden, red-team,
  leak-check, reference `*-ad` repository, or `ad-oracle-core` material was read.
- No online hidden/custody query, MatrixLab API query, benchmark, measurement,
  runner, grader, scorer, timing, candidate, or host execution was performed.
- This review does not establish registry authority, package correctness,
  differentiability, complete capability coverage, benchmark acceptance,
  scientific acceptance, task/package repository ownership, or custody receipt
  availability.
- No author file, core API, adapter, public problem, or verified result was
  modified. The reviewer added only this receipt and did not commit or push.

## Completed narrow post-fix review

Exact post-fix author commit reviewed:
`508d7b4e269e16f939ee00c06927af453b3d8af3`

Exact post-fix author tree:
`0d042ba92a5f13643f6cd873e5d892a3f91d83bf`

Post-fix parent:
`41a989bd7f36c69251fcd840f7821bdd1ce3bdb3`

Post-fix verdict:

`independent_review/pass`

MF-1 is resolved with no remaining must-fix or should-fix finding. The repair
adds the exact problem-manifest SHA-256, public-adapter index SHA-256, and
verified-snapshot index SHA-256 to the normal generation preflight. Normal
generation and the three negative controls now use the same `_require_digest`
guard.

### Independent fail-closed confirmation

The clean `_assert_reviewed_inputs()` path passes at the exact post-fix commit.
Three separate production-path probes then invoked `build_registry()` while
altering one source identity at a time:

- problems digest `aaaa...aaaa` was rejected as
  `benchmark/problems.json digest drift`;
- adapter index digest `bbbb...bbbb` was rejected as
  `public adapter metadata digest drift`;
- snapshot index digest `cccc...cccc` was rejected as
  `verified snapshot digest drift`.

All three failures occur before `_generated_sources()` can emit a source ledger,
so the old revision can no longer be paired with a new problem, adapter-index,
or snapshot-index hash. The tracked values remain the exact baseline values:

- problems:
  `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579`;
- adapters:
  `1dccf411f2ea77acef6327211aaa5c8b656ed6b1322f54da707ff1d77623d391`;
- snapshots:
  `2d8129661ce6fd7bbeabc15d1cb29bc6dc3671472e1dfb5ed41be80a165d125c`.

With exact `jsonschema==4.25.1`, `--check-schema` passed and explicitly reported
all three rejected controls: `problem_manifest_byte_drift`,
`adapter_metadata_index_drift`, and `verified_snapshot_index_drift`. The prior
three semantic, five schema-drift, and four JSON-Schema controls also remain
rejected. `--check` and both C-4 checks pass. CRLF substitution and an arbitrary
extra byte remain rejected by the byte-level check.

### Regression and boundary confirmation

An independent comparison with the first author view found exact semantic
equality after removing only `ordering_policy`. The clarified policy matches the
actual collections: capability rows follow C-4 order, targets follow problem
manifest order, protocol records are lexical by `adapter_ref`, and task records
are lexical by `task_id`.

All substantive counts and mappings remain unchanged:

- 54 capability rows, with the first 20 exactly QuSpin then FiPy;
- `0 exact / 9 component / 15 proposed_new_entry / 30 unmatched`;
- 18 targets, 19 public Protocol/adapter routes, one unbound route, and 16
  capability rows with reviewed partial public matches;
- 24 unique verified refs, every one exactly `{path, sha256}`.

The post-fix and baseline trees are still identical for `src`, `adapters`, and
`results/verified`; the verified tree remains
`2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`. The post-fix author range changes
only the generator, schema ordering const, generated JSON ordering value, and an
append to the author build receipt. It changes no core API, adapter, public
problem, verified snapshot, result payload, relation, or authority surface.

With `Path.write_bytes` and `Path.mkdir` trapped, both read-only modes still pass
without attempting a write. A runtime import audit again observed no adapter,
host, candidate, runner, grader, or scorer import. No execution, measurement,
grading, timing, or online query was performed.

The pre-append review file SHA-256 was exactly
`1bd4fb39c8cbeb76a143d476549573900590e8139be61fa6e8211b2649f78ee2`,
confirming that the initial review prefix was unchanged before this narrow
post-fix section was appended. This pass inherits and preserves every firewall
and nonclaim in the initial review. It accepts only the exact deterministic,
non-authoritative registry view at the post-fix commit; it does not establish
registry authority, complete capability coverage, execution correctness,
benchmark/scientific acceptance, repository ownership, or custody receipts.
