# Public-template source boundary and extraction ledger

Status: `public_face_extraction_complete_v3_public_corroborated`

This ledger records the public example bytes used to derive this template. It is
not a grading record and contains no result, window, score, oracle, timing, or
signed-receipt content.

## Original extraction provenance (historical)

- repository class: standalone public task repository outside MatrixHarness
- repository locator SHA-256: `24b7678791042003d6fe2fc36f082e8988fcf0d1c75c75f88428d99e687c950d`
- original extraction commit: `925be2b300fb670f811e59f44625800c22bae9e9`
- checkout policy: read-only extraction from the seven public surfaces below
- repository-specific locator: intentionally kept in the author handoff rather
  than the reusable template, so instantiated repositories do not inherit a
  different host's name
- repository instructions: no `AGENTS.md` was present in the public checkout

## Original extraction byte-bound public surfaces (historical)

| Source path | Source SHA-256 | Template destination |
|-|-|-|
| `STATEMENT.md` | `fe22285dbf8e58dc68c6acbec979389ea0d751247680536d9e8e4c299a3abedf` | `STATEMENT.md` |
| `adapter_spec.py` | `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3` | `adapter_spec.py` |
| `sanity_check.py` | `a58f62a065cc0988193a09eface359a18bc228a1d65f6d82044cf125b9acf116` | `sanity_check.py` |
| `smoke_fixture.json` | `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d` | `smoke_fixture.json` |
| `MILESTONE_CONTRACT.md` | `19b6355794fadccc18072df5a602aa28f3b5ed819f67ee1cd59494060a78c3bc` | `MILESTONE_CONTRACT.md` |
| `README.md` | `6bc80d0a51f2b5e79e0adb9fd7cf713ca4bdf6c2f5cd724a21e6ca9f5a62647e` | `README.md` |
| `env-lock.txt` | `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4` | `env-lock.txt` |

## Current observed public HEAD (time-bound)

- observed public HEAD on `2026-08-18`:
  `82b658133ba4ed6934531208d540749aac1cbe18`
- v3 coordination authority commit:
  `2355d266b7620794179d5ccddbcd127967b74bbf`
- observation boundary: only the seven public surfaces listed below were read;
  the remote may advance after this observation

| Public surface | SHA-256 at observed HEAD | Versus original extraction |
|-|-|-|
| `STATEMENT.md` | `3920cc748673dead1d09f1f7dc9b517d4b28d44441e7a980395c8b328d89380f` | changed |
| `adapter_spec.py` | `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3` | unchanged |
| `sanity_check.py` | `72ddace74e87959966e9ad1ba50268cdb00bec2c39766dadaf2b8d8752648bf7` | changed |
| `smoke_fixture.json` | `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d` | unchanged |
| `MILESTONE_CONTRACT.md` | `e332f813c89b564dd97e14a5553daa098d73beb7a2706d6a31b0e74cabbc44d6` | changed |
| `README.md` | `a0a99c0cd38a9036e6c5b1bc6fe6f3e7c9ae3f11ec764a2ef80cfcd5d7f09b19` | changed |
| `env-lock.txt` | `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4` | unchanged |

## Extraction mapping

| Public-source structure retained | Template treatment |
|-|-|
| Task statement separates deliverables, public evaluation categories, interface, declaration, environment, milestones, and non-claims | Retained as section skeletons and author checklists |
| Adapter exposes a candidate-neutral package/entry protocol with value, Jacobian, and framework-native paths | Retained without any host entry name, host API, shape, packing choice, or solver convention |
| Sanity check is explicitly a zero-scoring interface check | Current public v3 executes native derivative-link checks; the template retains a framework-neutral author-instantiated mechanical probe without comparing scientific values |
| Smoke fixture is public and distinct from graded configurations | Retained as valid JSON containing only unmistakable replacement tokens, including separately frozen value and Jacobian shapes/dtypes |
| Milestones describe delivery states rather than solver process | Current public v3 and coordination authority agree on one `final` checkpoint, public validation prerequisites, three final attempts, and the defect non-consuming rule; any receipt remains externally owned |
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
- grading configurations, grading workflow instances, references, receipts,
  results, or signed material. Public workflow contracts may still name a
  scientific purpose, entry/product bindings, target propagation, invariants,
  and host-replay boundary without importing any grading instance.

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
- The full-package scope requires a framework-native method and at least one
  native differentiability target for every required entry.

## Second-review milestone repair

- Restored author-fillable public check classes, explicit non-checks, public
  attempt/defect/freeze/disclosure policies, and milestone-specific non-claims.
- Kept receipt ownership external and added no receipt structure or governance.

## V3 public corroboration and archive boundary

The original extraction commit remains historical provenance: at that commit,
the public contract still led with the earlier two-stage policy and the public
sanity script checked native callability without executing a derivative
transform.

At the time-bound current observation recorded above, public master now leads
with the single-final v3 amendment: public validator exit zero is a submission
prerequisite, final is limited to three attempts, and task-statement/evaluator
defects do not consume an attempt. Its public sanity script now executes a
framework derivative-link check. Superseded milestone sections remain below the
leading amendment as explicit archive, so they are not the live contract.

The current public source therefore corroborates the template's v3 authority at
the coordination commit recorded above; both sources now agree on the v3
mechanics. No host-specific API, fixture value, environment version, grading
window, or result was imported from the refreshed bytes.

The v3 sanity template also carries an explicit probe-instantiation gate. It is
false by default and permits the author to set it to literal true only after a
real derivative probe covers every required entry's non-empty target list.

## Package-scope v0.3 public-template integration

The package-scope integration was authored from public template base
`c50822963c558310a698249378a939ff45755c9e`. The three canonical scope files and
the generalized public quality contract were byte-bound as follows:

| Public template surface | Integrated SHA-256 |
|-|-|
| `package-scope-v0.schema.json` | `67cc69756e40bdae246d2e420bf91aa6e42b54360be41dc7e8df26c09d6e17b2` |
| `PACKAGE_SCOPE.example.json` | `af31472196309d2d681472a0d3e4a0525171647877b3e6efe69fa2ddab8ac900` |
| `verify_scope_schema.py` | `35d88df8f9fa25bb6f070a148b7b7cd32c314167a04579da7a64eef402f27545` |
| `PACKAGE_QUALITY_CONTRACT_V0.md` | `7c16f622579d49ab7b741be4dca6e2294fc2ce1a5347e4418eb6bf85823141b1` |

The quality contract differs from its package-pilot draft only by the neutral
status `versioned_public_template_contract`; that status is not package, task,
or candidate acceptance.

The accepted bench-level authoring skill is separately versioned at
`skills/adct-package-author/SKILL.md`, SHA-256
`0695e15412e0c85583d96c38f442bf8d87d02d3e9c09ef395611da9c998877da`.
It is not copied into instantiated task repositories.

This integration adds public scope and category mechanics only. It does not
establish inventory completeness or scientific semantics for an instantiated
task, `task_ready`, candidate correctness, `package_built`, or
`research_validated`; it contains no examiner implementation or numeric
acceptance parameter.

## Prospective route-open v0.4 overlay

The additive route-open overlay was authored from public bench commit
`d99840263a4a56b0bacc02741058b3fc660e42f4`, tree
`0dd49f17a718f1bef33b8901ea2b4f5f2f6e1ddf`, under the independently accepted
plan SHA-256
`c0cd99a54627c52646636d9bf8fbd2028f76071da4c86ab3dda8b357348d0402`.
It preserves the v0.3 template as a separate exact-version branch.

| Prospective public surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `56c5ed487ecd734450a4b0023887980e801ed2bd91170dc86cc145932c8db347` |
| `skills/adct-package-author/references/route-open-v0.4.md` | `3f70cac1f5bca2a0a2c1a3000abdc9023fd344655022caba460515febce1a37a` |
| `README.md` | `f5994be2c60247e3be16f469a0f216153f99106bd5a716ed55500bcdae5b182e` |
| `AUTHORING_GUIDE.md` | `2f7e41f3bf978568b16eea6c7a5a8d2bc782c921e80958517cfceee7c5bbf4f2` |
| `route-open-v0.4/README.md` | `b0555bafaad02947d991888bf5a6aec8c6f417ed5807c48dcb553ccc1c31e199` |
| `route-open-v0.4/PACKAGE_SCOPE.v0.4.example.json` | `553696e809b2be61ce980f00d2ec3621e3a45ea66f50ce1b6a4c9bac78946350` |
| `route-open-v0.4/ROUTE_POLICY.example.json` | `7a151e1646f4e0ba32f9e1e03cede0b925f2394b462f05f393b02c6fce354d3c` |
| `route-open-v0.4/package-scope-v0.4.schema.json` | `4743054074a7ef54bf449b8a301df14f2758bfefa83ffc81c6f0fa07d210776c` |
| `route-open-v0.4/route-policy-bundle-v0.4.schema.json` | `e8d529aa3f7230fa5be0210892b22390beaf691afc45c38a5e06cb9d5a00c1a9` |
| `route-open-v0.4/route-declaration-bundle-v0.4.schema.json` | `f304462d3b6ae8c4bb12a49eb75debd8533d9a95a18eb1350022e78ebeb2babd` |
| `route-open-v0.4/route_open_adapter_spec.py` | `2a7928ba56165085493c97122ad7e17b00199672b15160e742c28ef9adddeffc` |
| `route-open-v0.4/sanity_check_route_open.py` | `db7f6dbd34a5623c2712322fd9272dc106b05bbd003e3c868a0b4abb2b0c0401` |
| `route-open-v0.4/verify_scope_v0_4.py` | `74dd08dcba91e09c135fbbfb2ba4dbd90f7dcc7d860249acb4ef66f2ad68de58` |
| `route-open-v0.4/verify_route_contract.py` | `3a07e2dc7a924e93171e1c7bcdc9af6cfdc6bf9f191aba258d491770aa5acee2` |
| `tests/test_adct_package_template.py` | `ede5b3a957e13d9ddf0d0c3d0ba7e0299cfd7b6f605e7f6e72efa715ba0614aa` |
| `tests/test_adct_route_open_template.py` | `11656aded36f83a4cd6a8a0746decad622176bc107597cec9e790baaed8ebdb7` |

The examples are synthetic mechanics only. No real-host route, mechanism,
runtime, candidate declaration, grading value, or examiner material was used or
prefilled. Structural validation and zero-scoring sanity do not claim route-v1
core conformance, candidate correctness, package acceptance, or scientific
validation.

## 2026-08-22 workflow-contract boundary repair

The prospective overlay table above remains the historical byte record for its
named commit. A later narrow repair clarified count-neutral scope completeness,
package-level rather than per-route workflow consumers, and the public workflow
contract versus private L2 instance boundary. It changed no schema, adapter,
route enum, frozen task, candidate, examiner, or result.

| Current repaired surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `93d50e11d5e631140665767053c0ed321687d9eb2cc602dddac8dc585b46cc4c` |

Three fresh-context pressure controls under the prior skill already rejected a
fixed entry quota, private workflow values in public scope, and a fabricated
workflow-count quota. They exposed only the ambiguous per-route consumer phrase
and the missing candidate/private-runner separation repaired here. These are
authoring-discipline checks, not candidate, benchmark, examiner, or scientific
results. The bench-qualified evidence locator is
`ad-shadows-bench:evidence/probes/2026-08-22-adct-author-skill-workflow-boundary.md`,
SHA-256 `fd1da03369f9b85489036eb248a62496ee78bd719b77750e67d120f97ab05acb`.
An instantiated task repository does not contain this bench-development note.

## 2026-08-22 product-first base-derivative repair

The v0.4 overlay now permits a scalable entry to freeze `jvp` or `vjp` as its
base derivative product. This is a narrow shared-contract repair: it prevents
task-local schema forks and prevents authors from inventing dense Jacobians for
scientific products that are natively directional or adjoint. It does not
change v0.3, select an implementation route, add a second-order surface, or
modify an instantiated task.

| Current product-first surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `2863963aaa1131f9f9b2ef7d39d813529b74ef152cc4edfaf011cba4361a3998` |
| `skills/adct-package-author/references/route-open-v0.4.md` | `7a0fa7b297f530a2909651b18c151c3fed68a9f29ef8e341baa01596086695ac` |
| `route-open-v0.4/README.md` | `5f644fc55aec9ec2592af33117a8368f21dbe905b999d840c5dc4987bfb1f454` |
| `route-open-v0.4/TASK.md` | `7d1247cd335f2153661e5b65000b0a51e832efc18b404d80e05585a2a0b49fd0` |
| `route-open-v0.4/adapter_spec.py` | `c7b35088b908c0c76d2b77b7a0d4a4f1be1d99abce72a67baffa54a4b2906a81` |
| `route-open-v0.4/package-scope-v0.4.schema.json` | `bf66992ea03ffcce6c531dd6c627335de58916172c1b272c7318759666a41ebd` |
| `route-open-v0.4/sanity_check_route_open.py` | `73eb2030eeb79139b71658e96745267242d4eb99958892c783d62e7e87965f34` |
| `tests/test_adct_route_open_template.py` | `cb271d13bdd54532d5a8df2fd96a0ff953a2a088b4e17b9a528c439be9d3a1cd` |
| `evidence/probes/2026-08-22-adct-product-first-base-derivative.md` | `51719e1121b9c15d33028758a072456a92c2db943b085736f7b694d20a89f61c` |

The RED controls first failed on the old enum, unconditional protocol method,
unconditional sanity call, and missing skill guidance. The repaired controls
cover JVP- and VJP-base positives, no-dense-method execution, a raising
Jacobian spy, and missing-input/method, duplicate-base, wrong-order, and
declaration-mismatch negatives. They are task-template mechanics, not
candidate or examiner evidence.

Independent review then found a static typing mismatch for scopes that require
only one directional product. The following narrow correction supersedes the
test/evidence hashes immediately above and adds the conditional adapter-protocol
surface:

| Product-first review correction | SHA-256 |
|-|-|
| `route-open-v0.4/route_open_adapter_spec.py` | `668fa8b247e2b7555c714a149139422f6258b14059f3399c9cbab69f2537b641` |
| `tests/test_adct_route_open_template.py` | `800c8218ef50aae7ba124bd0e2f3ad8ef21b4cb854cfd11a16145ec1e471dbdc` |
| `evidence/probes/2026-08-22-adct-product-first-base-derivative.md` | `e95ba807592f303a6bb3fd65f93673794eb22944adc99eb296c33a0a21540090` |

`JVPEntry` and `VJPEntry` are now separate conditional protocols;
`RouteOpenProductEntry` is only their compatibility composition. JVP-only and
VJP-only tasks therefore expose no unrequested method.

## 2026-08-22 strict JSON non-finite repair

The shared loaders now reject `NaN`, `Infinity`, and `-Infinity` through
`parse_constant` before schema or semantic validation. Duplicate-key behavior,
schemas, routes, products, v0.3/v0.4 version selection, and second-order pending
behavior are otherwise unchanged.

| Current strict-JSON surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `ca582880efdfacbaec1049cbcb80117fa6ef76019e393651c99409d0fe84aa8e` |
| `skills/adct-package-author/references/route-open-v0.4.md` | `faa86a2009b1dbe01a533993d0d8c8e580585dbed2bc0a8e527dddbf7432c818` |
| `verify_scope_schema.py` | `6c6d72dd2de43556277e7fd5a50261595971986eb8e719f0766c1f5550a44a3e` |
| `route-open-v0.4/verify_scope_v0_4.py` | `86bc9ee58ccf2624f90e9904c8a3c51d79862be746490eee6957729b804dc2d7` |
| `route-open-v0.4/verify_route_contract.py` | `8c70d8d2f599dca2a6159dd9053a78e767fbf5dbc7402a165978f4457a691a17` |
| `tests/test_adct_route_open_template.py` | `3552cc862f0cb3f285b13b38a8138712152c7aa1d889fbe369cc000d95cc4a77` |
| `evidence/probes/2026-08-22-adct-strict-json-nonfinite.md` | `950d5ed2187992c51ffc143788c699c3c9b60b5f7af5bc0bfb4f7dd5cb39c94b` |

The RED control was supplied by a real public formal-task review and then
generalized across all shared loaders. It is template mechanics evidence, not
candidate or examiner acceptance.

## 2026-08-23 v1 routing and Task Orchestrator skill update

The existing package-author skill now routes the exact v1 scope version, starts
scope adequacy from the host-wide public numerical capability universe, and
requires independent closure of universe adequacy, maximal feasible high-value
coverage, and internal dispositions. One focused reference records the
role-separated public parent→Author→Reviewer repair loop. This adds no service,
second skill, candidate authority, custody workflow, API quota, or v0.4 change.

| Current skill behavior surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `7faf2154f326f927add7ae22ac47330acd6b5ab8b3ca776b1823b4e3aad7a0a0` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `ef014c6b5c12571e0f443e0b5aeee711bd2a2f2976a44a0e00df4d9e5c91879f` |
| `skills/adct-package-author/references/task-orchestrator.md` | `5815e22c75ac4eda7073496cdd6256e78ff14b39408c313939951ab9cd5df78a` |
| `tests/fixtures/adct-package-author/selected-module-weak-deferral.json` | `be4727a32ad1bfddc07c80686cd3b22f5c3793bce35638de4dd277bba7e5742c` |
| `tests/fixtures/adct-package-author/host-wide-high-value-with-discrete-exclusions.json` | `ef48a4e0b2c754444600c2013798fc9c578eeba90f95311b6dbc6aab03e539ea` |
| `tests/test_adct_package_author_skill_v1.py` | `864cde1322e7d39faad0636c4be277cdc4150ef151d19b8c685745262ab6f251` |

The RED baseline produced five failures and one positive fixture pass: v1
routing, role separation, universe/maximal-feasible closure, and exact issuance
wording were absent, while legitimate discrete exclusions were already
distinguishable from weak high-value deferral. These fixtures test public skill
judgment only; they are not task, candidate, or examiner acceptance evidence.

## 2026-08-23 entry-workflow convergence and public seed successor

The existing v1.0 review ledger now closes one ordered evidence row per scope
workflow. Noncanonical Bohrium-LKM discovery and fallback remain separate from
mandatory direct paper/official evidence and a content-addressed public host
probe. Continuous operations bind exact interface groups and entries; truthful
standalone rationales close entries outside all workflows. The external
maturity authority, freeze and ready Git closure, issuance receipt, and thin
handoff bind the exact review-ledger bytes. The handoff projects only stable
public seed IDs and exact scope/evidence references.

| Current convergence/issuance surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `de13c130f3bc99efe749da2f66a42f7ecfbc929984bbd907be0c93a625bff2e0` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `a1e72e4e400ddbfccce92044b71d7f669f65c14e49c8d32a305ab57a4c45d1cf` |
| `skills/adct-package-author/references/task-orchestrator.md` | `ebc49be9b6adff44fcf8048527ca348c67e22748813cd1ac6251e094f116a4c9` |
| `route-open-v1.0/review-ledger-v1.0.schema.json` | `018c6897ac8b232a814a4fd612716efc427082f6d5db7404b51c6b5ed40ab418` |
| `route-open-v1.0/verify_review_ledger_v1.py` | `2461a5fd36d1b23de2c356af4690300393a5c037920ea31aea182f52517f3820` |
| `route-open-v1.0/REVIEW_LEDGER.example.json` | `11e8d0f172a0dab4e289fc3e0b143a31457ab05f310f42b93f7674ce089f276a` |
| `route-open-v1.0/public-examiner-handoff-v1.0.schema.json` | `e2062579168305f9681053683da1372f0dad8c5cfcbba71a04b2395c1b7874ec` |
| `route-open-v1.0/examiner_handoff.py` | `c2228ec6505eeae448d720907fb58e34a7e4735cb725ab42e0854849518f92a9` |
| `route-open-v1.0/EXAMINER_HANDOFF.json` | `9ae21ac4f156abd2014a1d57e1a9c3796db4cf98f70a1eb13782f29e2945c4df` |
| `route-open-v1.0/issuance-receipt-v1.0.schema.json` | `797685cec91ee81fbe9b435f0e9cef2180dc837e470c8802cb296c41fbc390e3` |
| `route-open-v1.0/verify_issuance_v1.py` | `0612a1662d8f5b22529bb43a00483586ed2a64f4fc9386e8e77d3e48180cc45b` |
| `route-open-v1.0/ISSUANCE_RECEIPT.example.json` | `f1721dd087413861a1023b3ef566f0d668c6b32ead89ab6c77e7d6454647b41e` |
| `route-open-v1.0/MATURITY_REVIEW.example.json` | `5a48b1ea261e03edbf4eae505750c5155ccddaef029a1fd168955f381a988a5b` |
| `route-open-v1.0/README.md` | `7b970b60aba8ed3854cfef64e836544ad6133ecc90d349159679bba2fb2a01d3` |
| `route-open-v1.0/TASK.md` | `ec9d523ba7312fe1da23b21e95c08a4b8d66119fd693499e896d85d918deaa74` |
| `route-open-v1.0/MIGRATION.md` | `0707669272605afb949f6db97427480d218a8af1e125dde8741660ffe41ce414` |
| `route-open-v1.0/INDEPENDENT_ENGINEERING_REVIEW.md` | `9bc067019bd14d406d29cb0da4ad780b44f84acaeb091af6e3ab4c735ee182d7` |
| `tests/test_adct_package_author_skill_v1.py` | `3123d90794c2fc8eee3deace08f695060c63557dd4d7be3e5b2adae13465038e` |
| `tests/test_adct_route_open_v1_template.py` | `52f6e3271c2704997aacd9ceb5a0e2cf6054636c37146c61e8c214c9c25d7f4e` |

The RED controls rejected LKM-only authority, missing host probes, unbound
continuous operations, missing workflow/standalone evidence, false standalone
dispositions, handoff seed/digest mutation, maturity authority that did not
bind the ledger, and freeze-to-ready ledger mutation. These are public task
contract mechanics. They do not establish task, candidate, examiner,
`package_built`, official-final, or scientific acceptance, and add no new
skill, service, registry, DSL, or workflow file type.

## 2026-08-23 reviewed-author and shared-interface repair

The independent review of commit `9a8fb69dfdaab5e32b369ed0a448862ff16848f9`
found two executable closure defects. The narrow successor adds explicit
author-content digests, recomputes maturity authority from exact author-commit
scope/policy/sanity/ledger bytes, validates those author files, and requires
author→freeze ledger identity plus normalized author→freeze→ready equality. It
also permits a continuous-operation row to name a nonempty ordered subset of a
shared interface group's entries while requiring membership in both group and
workflow and exact workflow-entry union closure.

| Current independent-review repair surface | SHA-256 |
|-|-|
| `skills/adct-package-author/references/route-open-v1.0.md` | `5e7befb04a99937fd00c171fbdd32767bba38c72863e762d916a67b8e2b720c4` |
| `route-open-v1.0/ISSUANCE_RECEIPT.example.json` | `7efd9439f71b0a1eca6bc8b779a0598bdb4add6ae783907f35bcc8b5d7029cfd` |
| `route-open-v1.0/issuance-receipt-v1.0.schema.json` | `76ad2f838c7ef2488b4bfebd60d7d70a4ac6c9fe2dfeef9d410c6ac981fa07a8` |
| `route-open-v1.0/verify_issuance_v1.py` | `ad2c8062cb74f59e35ab1f3f05b0337a80b9a7670cc1a9727b61b88ce46d0b62` |
| `route-open-v1.0/verify_review_ledger_v1.py` | `2547c45937cc8e9ea7c807916a474ea593ecdd35d1ed18a9ad5a8f81e3eb8e80` |
| `route-open-v1.0/README.md` | `0b78a20a2906adbb2fa01650167d496a970dd6ea25d7fcabcc3250c2958406b2` |
| `route-open-v1.0/TASK.md` | `bd8d3f0622fd119d01e385200d883a72cafff92058dfe89954070b51408da515` |
| `route-open-v1.0/MIGRATION.md` | `543b42a5347036e16a14c892c258c3a82a678b88c4c793464e9ef5ea7e6e84cc` |
| `route-open-v1.0/INDEPENDENT_ENGINEERING_REVIEW.md` | `d128abbb2e1861d70d498e39fb6172383f7aedc5ce7b9a4d91ca9789a612fb7a` |
| `tests/test_adct_route_open_v1_template.py` | `bffa1a26311f140813a12d7ddd9c69b670e2feb9800edae21a4c304478b50d16` |

The RED controls reproduced the accepted future-ledger counterexample and the
unrepresentable shared-interface scope before repair. They now reject
author→freeze ledger mutation even when every later digest is rebound, plus
extra, unknown, unbound, and wrong-order operation entries, while accepting two
single-entry workflows over one two-entry interface group. These are public
contract mechanics only and make no task, candidate, examiner, official-final,
`package_built`, or scientific acceptance claim.

## 2026-08-24 feasible-coverage and durable-artifact skill repair

Two supplied public-safe failures drove this narrow successor. One Author used
high value as an admission filter and deferred six feasible continuous maps
until independent review returned `MUST_FIX`. Separately, a reviewed artifact
digest lacked a durable exact-byte locator, so a later intake could not directly
attest the reviewed bytes. The successor keeps the existing machine field and
state names while closing those interpretation and artifact-handoff gaps. It
changes no schema, route enum, frozen task, Candidate implementation, examiner,
or result.

| Current skill-hardening surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `f12d89f106ea1ff195d600c6d7da65479371e2d0c58127e19219467cb74e6a60` |
| `skills/adct-package-author/references/task-orchestrator.md` | `d110a0bb098ade31c14d4210d371249291d6865d78c109284657073abe2afeaa` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `fa7c986c97cf434274bfdd2c79af165bf77463b468245f4902996410155be069` |
| `skills/adct-candidate-pipeline/SKILL.md` | `fe345ddb2cd6e6e270fafb5975ff1d992ae221505566b0be499227bb8528a631` |
| `skills/adct-candidate-pipeline/references/contracts.md` | `3050b0c98f56e087f4fc66abd9f0cf46c8ced6dd623e4e60a0012c10ec2dbbc0` |
| `tests/test_adct_skill_hardening.py` | `acdca5dc3550fb456c7ac2c7cd5f9bb0127ee052c2047b41c675bc73c53fd260` |
| `tests/test_adct_route_open_v1_template.py` | `e732442e2bffad09c51feb461962ca9239c96d23fddc5faed6b0b3df16191f55` |
| `tests/fixtures/adct-package-author/feasible-continuous-low-value-deferrals.json` | `cfabe36415812c529e7c89de1119ba373559f9ce29faebb785fb588ac7a8d8d8` |
| `tests/fixtures/adct-candidate-pipeline/ephemeral-digest-only-artifact.json` | `7bdbb621df554e884d81dc6f2937d3942233478cbc52fbe8cf57631c208da82b` |

The pressure fixtures and static controls test public skill judgment and exact
artifact retention mechanics only. They establish no task acceptance,
Candidate correctness, examiner acceptance, official-final outcome,
`package_built`, or research validation.

## 2026-08-24 polarity-sensitive test successor

Fresh independent review of the preceding skill-hardening subject confirmed
its prose but showed that token-presence tests survived a resealed inverse
mutation. This narrow successor preserves the five guidance surfaces and adds
decision-derived fixture branches plus polarity-sensitive inverse checks.

| Current polarity-test surface | SHA-256 |
|-|-|
| `tests/test_adct_package_author_skill_v1.py` | `ef096317891b8a64bf03a71e1cace67da2d9213bbbffe6b8cf083fb4c40e4158` |
| `tests/test_adct_skill_hardening.py` | `6bcd5088b2a7ab4bc48b6f8199fa68aeb9760876210b7d5c7519b890189fff20` |
| `tests/fixtures/adct-package-author/feasible-continuous-accepted-exceptions.json` | `33516dd70afc569a23f3612b1c52541cf132be2028d6edcfa1cfed5b410d000d` |
| `tests/fixtures/adct-candidate-pipeline/artifact-identity-scenarios.json` | `c60524c0fc83527fe5099703b6df52d6884378ffd9317153250ca3af983eaf0a` |

The tests now derive `MUST_FIX` for six low-value-only deferrals, exercise
complete-coverage, genuine-redundancy, and disproportionate-cost exceptions,
and distinguish digest-only, `/tmp`-only, changed-digest, missing-receipt, and
durable same-byte readback outcomes. They add no schema, runtime decision
engine, route, Candidate implementation, examiner, or result.

## 2026-08-24 review-ledger normalization repair

A real pretty-printed QuantumOptics review ledger exposed a shared issuance
defect: Git-content closure correctly recorded raw blob digests, but normalized
scientific authority incorrectly consumed that formatting-sensitive digest.
The narrow repair canonicalizes the already parsed ledger only for normalized
authority computation. Raw author/freeze/ready content digests and exact ledger
byte-equality checks remain unchanged.

| Current ledger-normalization surface | SHA-256 |
|-|-|
| `route-open-v1.0/verify_issuance_v1.py` | `6b866b982aa33ab8eaec5895a74c14dced4d0c476e6d7a832a2c63eb0bacc6c2` |
| `tests/test_adct_route_open_v1_template.py` | `655f6ad4905cdaa92ea816fc0b0e71865d01f78e688e3e919217baaf41a34b07` |

The RED regression reproduced two authority mismatches while all raw content
bindings were correct; the repaired regression passes for formatting-distinct
but document-identical ledgers and retains the existing raw-byte mutation
negatives. This is public task mechanics only and does not issue a task or
accept any Candidate, Examiner, official final, attempt, package, or result.

## 2026-08-24 cross-host Task factory discipline successor

The RED pressure review correctly stopped a deliberately narrow universe and
fake workflow coidentity, but exposed two explicit guidance gaps and one partial
gap: no complementary projection was required for re-export/inherited/generated
APIs; retained refs and WRT consumption were not required to map to executable
partitions; and Candidate-facing normative prose was not explicitly part of the
transitive manifest. The narrow successor closes those judgment surfaces and
requires old-mechanics science subjects to receive a preserving rebind/review
before freeze. It changes no schema, route enum, validator, adapter, frozen
task, Candidate, Examiner, custody artifact, or result.

| Current Task-factory discipline surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `0bee4656b96120f35625938d30d26a94b8c7fd472fa5b53d7fd7576cb63da827` |
| `skills/adct-package-author/references/task-orchestrator.md` | `a214c82db8ee302f0acbea95b544fe3641b0d872d5657b284cf99691f196d29a` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `e3b08825ea528a81b0a25df72ef6e22138633def114f41ee89cedce9a318e4c6` |
| `tests/test_adct_skill_hardening.py` | `4b85550a1748c01843986e0df4caecc57e8c5ace0386f55664d6b99447efb7b5` |

Fresh independent review found that the initial token-presence regressions
accepted positive guidance plus an operative inverse. The successor now rejects
positive-plus-inverse mutations for digest sufficiency, representative-ref
overclaim, old-mechanics freeze, and out-of-manifest Candidate obligations.
These are public Task Author/Reviewer discipline checks. They do not establish
any host task acceptance, Candidate correctness, Examiner calibration,
official-final outcome, `package_built`, or research validation.

## 2026-08-24 Task v1.1 pressure author subject

Four real cross-host failures define this unaccepted Author subject: Vina's
repository/task-local path split, QuSpin's impossible duplicated readiness
field, FiPy's mandatory nonsmooth fixture, and a route-open QuantumOptics Task
whose Python-only consumer objective admitted an all-NumPy shadow while leaving
the primary Julia research ecosystem unspecified. The narrow delta routes
shared contract defects to repair, composes Candidate start from existing
readiness and issuance carriers, requires mandatory fixtures to witness the
frozen differentiability domain, and freezes route-neutral consumer outcomes
while preserving the uniform Python adapter.

| Task v1.1 pressure surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `41a341776cf2230c0dd23ff9c387a0e04f3cfce998846db3ecbf4fd7800b762f` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `5f7378e976e54eb86433377c39c98fceb31df7c575d3595cbd15da7bf94a964a` |
| `skills/adct-package-author/references/task-orchestrator.md` | `e2846e729ebb7aad98c62d544af544019de77ccd4ba0e15f0730c66baebc0d45` |
| `tests/test_adct_package_author_skill_v1.py` | `f453df527236174e05d09c9d3a8e56edadae0ec72b0457a59ca0868cc88b2aa3` |

The six RED controls failed on the accepted baseline before the minimum
guidance repair and then passed. Consumer outcomes bind the primary ecosystem,
existing workflow, and uniform agent-facing adapter; comparative metrics focus
on AD-enabled scientific capability and time-to-solution, with startup and data
movement retained only as secondary engineering diagnostics. They do not select
a Candidate mechanism. This author subject is not
independently reviewed or accepted. It changes no task schema, route, issued
Task, Candidate, Examiner, attempt, register record, or scientific scope.

## 2026-08-25 scientific-authority freeze hotfix

Two real pre-freeze failures exposed one shared scientific-authority gap: a
Task could freeze a generated value formula without an independent host/math
cross-check, or promote one smoke fixture's observed shape to a general
topology contract. The same gap allowed a composed operation to depend on
undeclared state. This narrow Author subject adds three evidence gates to the
existing Task records and Reviewer loop; it adds no schema, DSL, role, service,
Task instance, Candidate, or Examiner surface.

| Scientific-authority hotfix surface | SHA-256 |
|-|-|
| `skills/adct-package-author/SKILL.md` | `d3fabdbb289dd94c6de673364f16538eab612134f54adfe12fbc497720b6f684` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `6fa38f521e73a939657f1b92cb6e9d0c1ae9330fa87a4708fb84c2dbe94c082e` |
| `skills/adct-package-author/references/task-orchestrator.md` | `baad7c9e0d4a9f9b093c5551e9698d1a5e31531e1fe0e4085bb6675ae1193475` |
| `tests/test_adct_skill_hardening.py` | `3be3b92013803d9927e951f40f1e3f37592f395e0a269b902b3d4528d8647672` |

The RED contract test failed against the prior skill. The GREEN pressure cases
reject a Task-generated sole oracle or missing independent mathematical
witness, fixture-fixed topology in place of prepared-derived topology, and a
composed output changed by undeclared state; one fully closed subject remains
eligible for freeze. These tests establish shared Author/Reviewer discipline
only. They do not repair or accept any issued Task, Candidate, Examiner,
official final, package, or scientific result.

## 2026-08-26 discovery-source and search-root successor

A live orchestration failure showed agents following stale external-contract
pointers and widening filesystem searches to locate them. This narrow successor
removes MatrixLab/LCM from the active Package Author discovery path, retains
Bohrium LKM only as noncanonical discovery, and makes direct public search the
recorded fallback. Repository instructions now admit only exact dispatched
roots and an explicitly created `optional_ephemeral_root`; a missing path must
fail closed rather than trigger searches of broad filesystem parents.

| Current bounded-search surface | SHA-256 |
|-|-|
| `AGENTS.md` | `c138b9a3b370346a6030a7f6209090ba2c41e67103cfa540ca6508e38f624cb0` |
| `skills/adct-package-author/SKILL.md` | `85fe5daf6df99e22395345b2233d53bfa0d274bb8e485cf597a6bd63173af911` |
| `skills/adct-package-author/references/route-open-v1.0.md` | `35310ff69c3bedb1086a0eefa5ed4cb436b3423edf2476896a969c8990c35e41` |
| `tests/test_adct_package_author_skill_v1.py` | `3a4dc6332d004b8af0bd8891089f38af85760c687df0b4aff09afa9b004c6b38` |
| `tests/test_bounded_scope_registration_v1.py` | `64f7b8bc3feaf40908cc2825b7490613d40f80504d295a0e3f2ed7ddc5186660` |

This changes no Task instance, Candidate, Examiner, benchmark result, official
final, registration, or scientific acceptance. The dedicated MatrixLab client
skill may remain installed for unrelated work; it is not an ADCT dependency.

## 2026-08-26 orchestrator dispatch search contract

The preceding successor fixed repository-local instructions but did not provide
one reusable dispatch block for empty job workspaces. This narrow follow-up
adds that prompt contract and requires the active Task, bounded-release, and
lean-examiner orchestrators to instantiate exact roots. Temporary roots are
absent by default and cannot be guessed; missing inputs fail closed. Searches
stay inside declared roots, use bounded traversal and time, and never discover
authority from sibling run logs.

| Current dispatch-search surface | SHA-256 |
|-|-|
| `AGENTS.md` | `3def5e7e20c1761e351839f47a31b8abc1cd383ccbf7c4955f88fd17c27cc471` |
| `templates/orchestrator-search-contract-v1.md` | `d2ebd5722136f23d676d38e1f96faacbb32bb5b3b07a2120b7463b147d4e0e80` |
| `skills/adct-bounded-release-orchestrator/SKILL.md` | `afc42784edd462595d867754134597ecd6473f1c148464918c7e8d18e2a545f0` |
| `skills/adct-lean-release-examiner/SKILL.md` | `6976f3dc632a2223a1309cc7ae09244e9ea8bc08a7c306defa31d438793ba9ea` |
| `skills/adct-package-author/SKILL.md` | `8187e2122ae54d9f98961ea6ed0a67730a6827f0526e3ec542bd751515cc6283` |
| `skills/adct-package-author/references/task-orchestrator.md` | `8a28a7311ab3681a92b41e45c7ac5dbfd29a85a17d146631739a23a86e2208fb` |
| `tests/test_orchestrator_search_contract.py` | `077c2206c891bb7650ca56cac85f13467923aac75f3ca88a7200bb5b22980961` |

The strict historical route-open schema, frozen Task instances, Candidate,
Examiner, workflow evidence, timing, and registration state are unchanged.
This is prompt discipline plus regression coverage, not a sandbox or service.
