# Public-template source boundary and extraction ledger

Status: `public_face_extraction_complete_with_v3_authority_overlay`

This ledger records the public example bytes used to derive this template. It is
not a grading record and contains no result, window, score, oracle, timing, or
signed-receipt content.

## Source identity

- repository class: standalone public task repository outside MatrixHarness
- repository locator SHA-256: `24b7678791042003d6fe2fc36f082e8988fcf0d1c75c75f88428d99e687c950d`
- source commit: `925be2b300fb670f811e59f44625800c22bae9e9`
- last read-only public-master refresh: `2026-08-18`; commit and all seven
  public-surface hashes remained unchanged
- v3 coordination authority commit:
  `2355d266b7620794179d5ccddbcd127967b74bbf`
- checkout policy: read-only extraction from the seven public surfaces below
- repository-specific locator: intentionally kept in the author handoff rather
  than the reusable template, so instantiated repositories do not inherit a
  different host's name
- repository instructions: no `AGENTS.md` was present in the public checkout

## Byte-bound public surfaces

| Source path | Source SHA-256 | Template destination |
|-|-|-|
| `STATEMENT.md` | `fe22285dbf8e58dc68c6acbec979389ea0d751247680536d9e8e4c299a3abedf` | `STATEMENT.md` |
| `adapter_spec.py` | `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3` | `adapter_spec.py` |
| `sanity_check.py` | `a58f62a065cc0988193a09eface359a18bc228a1d65f6d82044cf125b9acf116` | `sanity_check.py` |
| `smoke_fixture.json` | `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d` | `smoke_fixture.json` |
| `MILESTONE_CONTRACT.md` | `19b6355794fadccc18072df5a602aa28f3b5ed819f67ee1cd59494060a78c3bc` | `MILESTONE_CONTRACT.md` |
| `README.md` | `6bc80d0a51f2b5e79e0adb9fd7cf713ca4bdf6c2f5cd724a21e6ca9f5a62647e` | `README.md` |
| `env-lock.txt` | `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4` | `env-lock.txt` |

## Extraction mapping

| Public-source structure retained | Template treatment |
|-|-|
| Task statement separates deliverables, public evaluation categories, interface, declaration, environment, milestones, and non-claims | Retained as section skeletons and author checklists |
| Adapter exposes a candidate-neutral package/entry protocol with value, Jacobian, and framework-native paths | Retained without any host entry name, host API, shape, packing choice, or solver convention |
| Sanity check is explicitly a zero-scoring interface check | Retained as a structural checker that never compares scientific values; v3 adds an author-instantiated mechanical probe for required native differentiability targets |
| Smoke fixture is public and distinct from graded configurations | Retained as valid JSON containing only unmistakable replacement tokens, including separately frozen value and Jacobian shapes/dtypes |
| Milestones describe delivery states rather than solver process | v3 freezes one `final` checkpoint, validator/sanity prerequisites, three final attempts, the defect non-consuming rule, and candidate-visible final disclosures; any receipt remains externally owned |
| README routes authors and solvers through the public files | Retained as a generic repository map |
| Environment lock states its format, scope, and known integrity gaps | Retained with placeholder lock metadata and package lines |

## Deliberately not extracted

- host or product names;
- host API names, entry counts, quantity definitions, or special default
  conventions;
- fixture dimensions, values, seeds, tolerances, steps, windows, budgets, or
  retry counts;
- submission commits, candidate facts, environment versions, package paths, or
  machine details;
- grading configurations, workflows, references, receipts, results, or signed
  material.

The template therefore records reusable public mechanics only. It does not
claim that any future task definition, fixture, environment, or scoring policy
has been scientifically accepted.

## Post-review public-template repairs

- Receipt object shape and governance were removed from the milestone template;
  the external evaluator/custody contract owns them.
- The sanity checker now validates entry-name identity, unknown-entry rejection,
  mapping metadata, non-empty fixture legality bases, and all unresolved
  authoring sentinel classes without testing scientific truth.
- The public boundary is consistently NumPy arrays/scalars plus Python
  `int`/`float`/`complex`/`bool`.
- Framework-native methods are an optional protocol extension, selected per
  entry by the public `native_path_required` boolean.

## Second-review milestone repair

- Restored author-fillable public check classes, explicit non-checks, public
  attempt/defect/freeze/disclosure policies, and milestone-specific non-claims.
- Kept receipt ownership external and added no receipt structure or governance.

## V3 authority refresh and archive boundary

The refreshed standalone public master still contains the earlier two-stage
contract and its retained historical milestone sections. Its public sanity
script checks native callability but does not execute a derivative transform.
Those bytes and their hashes remain provenance for the original extraction,
but they are pre-v3 archive evidence rather than the live v3 contract.

The coordination authority at the commit recorded above supersedes those two
mechanics for this template: one `final` checkpoint and no other official
checkpoint; public sanity and validator must exit zero before final; exactly
three final attempts with task-statement/evaluator defects not consuming an
attempt; and a public sanity hook that actually executes the declared
framework's derivative path. No host-specific API, fixture value, environment
version, grading window, or result was imported by this overlay.

The v3 sanity template also carries an explicit probe-instantiation gate. It is
false by default for every task, including tasks with no native targets; only a
real derivative probe or an explicit not-applicable implementation permits the
author to set it to literal true.
