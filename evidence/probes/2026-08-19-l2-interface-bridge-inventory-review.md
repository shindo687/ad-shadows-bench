# C-6a L2 interface-bridge inventory independent review

Review role: independent reviewer; not an author of the C-6a inventory.

Review date: 2026-08-19

Exact post-fix author commit reviewed:
`33b7d1f8fa43af111d1e26191374e82418988f0e`

Author parent: `5f3a77a3a8454d705c4d9c0994dcce65cc3421fc`

Author tree: `87ccfdb2acfefb05ad00404012a1707c3f25f928`

Author artifact SHA-256:
`a0b1ab3abf367fcd6d8a9cc420190b60d4f20a8f328f483c6a035732ac9e22b3`

## Verdict

`independent_review/pass`

The exact post-fix commit satisfies the C-6a inventory task. Independent
JSON and syntax-tree reconstruction confirms the selected-entry denominator
`68`, the public surface denominator `19 Protocol/adapter routes` over `18`
targets, `30` literal selected-entry/adapter-route intersections, and all C-4
counts (`54` capabilities, `20 direct`, `34 inferred`, `15 new_entry`). No
selected inventory slug occurs as a case-sensitive whole identifier in the
corresponding C-4 `entry_composition` or equals its `new_entry`. Under the
declared exact-slug contract this makes all `54` rows
`unmatched/input_gap` and leaves `0` complete end-to-end bridges.

There are no remaining must-fix findings. The pre-review wording that called a
temporary author-side JSON serialization canonical was a must-fix because no
canonicalization contract or committed bytes existed. The amended commit
removes the hash and canonical claim and now requires independent
reconstruction from the bound inputs (`inventory.md:238-241`).

## Review firewall and write set

- Read inputs were limited to the five named MatrixHarness
  `analysis/adpkg-*-entry-inventory/inventory.json` files, the public C-4
  matrix, `benchmark/problems.json`, public Protocol/registry/adapter sources,
  and the previously reviewed public capability-consolidation receipt.
- No ADCT, custody, gold, hidden, red-team, leak-check, reference-package,
  oracle, scoring, or protected result content was inspected.
- No host or candidate package was imported. No runner, grader, benchmark,
  timing, or measurement was executed.
- The author diff adds exactly the C-6a inventory. This reviewer adds only this
  review receipt. The unrelated untracked C-7 preflight file was not read,
  modified, or included.
- `results/verified` was not read or written. Its tree is unchanged at
  `2b0d2c8ca3c44fe2d2c534038c92db535891ff7d` in both author parent and author
  commit.

## Independent reconstruction

### Bound input identities

Fresh SHA-256 checks reproduced every hash in the author inventory:

| input | SHA-256 |
|---|---|
| QuSpin inventory | `75b4992096b987182675e71b009d64823e8b0c1a2b0ffd799af4830b6c17d55a` |
| FiPy inventory | `ee267dcc5c6483ecc31b8259d9c55964c898ed5662a511c82016205deffe520f` |
| BLT2 inventory | `63c4dcf0cb887f4714146dbd930ed35049cb3fb40415aeb4081010c15c4d92d7` |
| MDAnalysis inventory | `9c730a5a0b2087bfef5b5d55ea013dc33e9882b3f59fec1fbc54dec13d712102` |
| pymatgen inventory | `b023fa689933e9c4487b1da39d47159b4650d3f63c6b87047482a30082ced011` |
| C-4 capability matrix | `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` |
| public problem manifest | `0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579` |

The source-specific selectors independently yield QuSpin `13`, FiPy `15`,
BLT2 `8`, MDAnalysis `16`, and pymatgen `16`, totaling `68`. Their ordered
slug lists match the author inventory byte for byte.

### Public routes and literal loaded entries

A fresh AST walk found `19` defining `*Capability(Protocol)` classes. A
separate class-scoped walk of concrete adapters collected only literal
`_entry(...)` calls and literal `entries/<slug>/shadow.py` locators; the PMG
elasticity loop was expanded from its literal `_ENTRY_FOR` and `_HELPER_FOR`
tables plus its explicit compliance entry. It reproduced all 19 author route
rows exactly.

The 18 target/protocol pairs in the author table equal the 18 exact
`problem_id`/`capability` pairs in `benchmark/problems.json`. The remaining
route, `blt2.dos_histogram_wrt_sample_weights`, is correctly retained as the
method-level subprotocol of ADBC-BLT2-05 and not promoted to a nineteenth
target.

The selected-inventory/literal-loaded intersection is:

| host | exact literal coverage |
|---|---:|
| BoltzTraP2 | 7 / 8 |
| FiPy | 9 / 15 |
| MDAnalysis | 0 / 16 |
| pymatgen | 9 / 16 |
| QuSpin | 5 / 13 |
| **total** | **30 / 68** |

The count is intentionally about literal package entry slugs, not primary
graded methods. Descriptive entries loaded by the MDAnalysis adapters remain
visible in the route table, while the coverage intersection stays zero because
the public slugs are prefixed (`atomgroup_*`, `qcprot_*`, `align_*`,
`mdamath_*`). This is internally consistent and does not erase those routes.

### C-4 crosswalk and join strictness

The 54 Markdown crosswalk rows preserve the matrix order and copy
`capability_id`, `evidence_level`, `entry_composition`, and all non-null
`new_entry` values exactly. Fresh counts are `20 direct`, `34 inferred`, and
`15 new_entry`.

A case-sensitive identifier-boundary scan over each row's selected host-entry
slugs found zero hits in `entry_composition` plus `new_entry`. Thus condition 2
of the declared join already fails for all 54 rows; none can reach a complete
target/protocol/adapter bridge without an unreviewed alias or decomposition
edge.

The rule is conservative but not incorrectly restrictive for its stated
claim. In particular:

- QuSpin `eigh`/`evolve` are not silently rewritten to package entry slugs.
- FiPy `solve` is not expanded to one of two selected solver entries.
- pymatgen `ElasticTensor` is not expanded to several selected methods.
- MDAnalysis case differences and prefix/suffix similarities are not treated
  as frozen aliases.
- A C-4 `new_entry` proposal is not relabeled as an existing selected entry.

Therefore `0/54` means “no exact bridge under this published rule”; it does not
claim that a later reviewed `component` or alias projection must also be empty.
The author states that limitation and names the minimal follow-up relation
statuses, so the result is suitable as a non-authoritative input-gap receipt.

## Adversarial findings

- **PASS — no loose join:** no normalization, wildcard, class expansion,
  semantic similarity, or adapter-loaded-only shortcut creates a match.
- **PASS — no hidden alias:** MDAnalysis public slugs are reported but are not
  equated to bare inventory names. The document does not claim those names are
  unrelated; it only declines to freeze the relation here.
- **PASS — adapter attribution:** entries loaded only for descriptive routes
  remain labeled as loaded, not primary/graded/accepted.
- **PASS — proposal handling:** all 15 `new_entry` strings are visible and none
  is promoted into the selected inventory.
- **PASS — nonclaims:** the receipt makes no acceptance, authority, scientific
  sufficiency, benchmark, grader, measurement, or verified-result claim.
- **PASS — post-fix serialization wording:** temporary helper bytes and
  serialization are explicitly non-delivered and non-frozen.

## Fresh checks

```text
sha256sum of the seven bound JSON inputs: all author hashes reproduced
source-specific jq selection: 13 + 15 + 8 + 16 + 16 = 68
bench-only AST enumeration: 19 Protocol classes; 19 concrete adapter routes
manifest/table comparison: 18 target/protocol pairs, exact set equality
class-scoped AST loaded-entry intersection: 7 + 9 + 0 + 9 + 5 = 30
C-4 JSON/table comparison: 54 rows copied exactly; 20 direct; 34 inferred;
  15 new_entry; zero exact selected-slug hits
git diff --check 5f3a77a..33b7d1f -- inventory receipt: PASS
git diff --name-only 5f3a77a..33b7d1f: only the inventory receipt
git rev-parse 5f3a77a:results/verified 33b7d1f:results/verified:
  both 2b0d2c8ca3c44fe2d2c534038c92db535891ff7d
```

## Nonclaims

- This accepts a deterministic static inventory at the exact reviewed commit,
  not a schema, registry authority, core API, adapter migration, result, or
  scientific benchmark verdict.
- It does not validate a semantic `component` edge or authorize C-7 to invent
  one.
- It does not make the temporary author helper or its serialization part of
  the deliverable.
