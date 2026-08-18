# C-3 independent public-template review — 2026-08-18

## Verdict

`changes_required`

Acceptance field: `independent_public_template_acceptance = changes_required`

The exact author commit has a sound public-template core, reproducible source
provenance, and no observed task-specific data leakage. It is not yet accepted
because the public milestone template still assumes custody-owned receipt work,
the structural checker omits several protocol invariants, and the smoke fixture
does not provide the legality field required for every public input value.

## Authority and review boundary

- author commit reviewed: `bc39df329287214b69c9ba432837054ff832e7ef`
- author tree: `976edfe9aba00f9b2f7f8bd823c39b05881d535f`
- parent: `e14e3409845756a01d2f745e3065124095761924`
- initial author worktree/index: clean
- author diff scope: 9 changed files, all under
  `templates/adct-task-repo/`; no file outside that directory was changed by the
  author commit
- governance read: repository `AGENTS.md`, accepted
  `AD_BENCH_CHARTER_V0.md`, accepted `EXTRACTION_PROTOCOL_V0.md`, and only the
  final C-3 section of `MatrixHarness@fb2ae94:analysis/orchestration-queue/FOR_CODEX.md`
- source comparison: independently cloned the authorized public source at exact
  commit `925be2b300fb670f811e59f44625800c22bae9e9`; read only the seven public
  surfaces enumerated in `SOURCE_BOUNDARY.md`
- firewall: no MatrixHarness ADCT analysis, pilot material, grading output,
  window, evaluator reference, signed payload, protected reference repository,
  or file whose name matched a prohibited marker was consulted
- author files were not edited; this review probe is the only review-side file
  added

## Per-surface findings

| Surface | Finding | Evidence |
|-|-|-|
| `STATEMENT.md` | Confirmed: reusable domain-first skeleton covers objective, deliverables, quantity registry, boundary, public evaluation categories, declaration, environment, sanity, milestones, four-part provenance, and non-claims. No host/API choice is instantiated. | `templates/adct-task-repo/STATEMENT.md:9`, `:24`, `:37`, `:61`, `:77`, `:94`, `:127`, `:135`, `:143`, `:150` |
| `adapter_spec.py` | Confirmed candidate-framework and host neutrality: no host import, host entry, AD-product API, packing choice, Jacobian order, or scientific value is fixed. One cross-file generality issue remains under should-fix. | `templates/adct-task-repo/adapter_spec.py:3-8`, `:13-17`, `:20-38`, `:41-67` |
| `sanity_check.py` | Confirmed zero-scoring mechanics and fixture-driven value/Jacobian shape and dtype checks; it does not compare scientific values or derive a Jacobian axis order. Structural coverage is incomplete; see MUST-2. | `templates/adct-task-repo/sanity_check.py:2-7`, `:50-65`, `:72-119` |
| `smoke_fixture.json` | Confirmed that expected value shape/dtype and expected Jacobian shape/dtype are separately frozen, with an explicit ordered-axis placeholder and no numeric fixture values. Input-legality metadata is incomplete; see MUST-3. | `templates/adct-task-repo/smoke_fixture.json:14-32`, `:35-43` |
| `MILESTONE_CONTRACT.md` | Delivery-state rather than solver-process framing is correct, and private values are excluded. The receipt skeleton and identity/canonicalization rules still duplicate custody-owned responsibilities; see MUST-1. | `templates/adct-task-repo/MILESTONE_CONTRACT.md:5-26`, `:28-58`, `:60-65` |
| `README.md` | Confirmed repository map, public/private separation, and mechanics-only non-claim. Placeholder wording should be synchronized with the authoring guide; see MUST-4. | `templates/adct-task-repo/README.md:5-26` |
| `env-lock.txt` | Confirmed reusable environment-lock skeleton: scope, candidate-selected exclusions, format, integrity limitations, platform, and records are all placeholders. It freezes public environment input and does not itself issue receipts or assume custody. | `templates/adct-task-repo/env-lock.txt:1-23` |
| `AUTHORING_GUIDE.md` | Confirmed fill order, quantity/provenance/leakage checklists, restricted-diff discipline, and handoff record. Its input-legality requirement is not fully represented by the fixture schema; see MUST-3. | `templates/adct-task-repo/AUTHORING_GUIDE.md:10-29`, `:31-59`, `:61-84` |
| `SOURCE_BOUNDARY.md` | Confirmed: source identity, seven exact source paths/hashes, destination mapping, retained structures, and exclusions are auditable. | `templates/adct-task-repo/SOURCE_BOUNDARY.md:9-30`, `:32-58` |

## Must-fix before acceptance

### MUST-1 — keep receipt custody outside the reusable milestone template

`MILESTONE_CONTRACT.md:28-48` supplies a receipt object containing artifact
identity, environment digest, candidate identity, timestamp, and machine
fingerprint. Lines 50-56 then prescribe digest amendment, custody-identity
separation, and environment/machine canonicalization. Saying that the exact
schema will be frozen separately (`:30-31`) does not remove the duplicated
ownership: this public template has already selected custody record fields and
record-management rules.

Retain owner-authorized delivery states, public check classes, disclosure
classes, attempt/freeze rules, and non-claims here. Move receipt production,
identity binding, canonicalization, append/amendment mechanics, and machine
fingerprints to a separately named evaluator/custody contract. If candidates
may see selected receipt fields, keep only a placeholder list of those disclosed
fields and explicitly state that the public task repository neither creates nor
governs the receipt.

### MUST-2 — make the structural checker enforce its declared public protocol

The protocol requires unknown names to raise and declares mapping/string
contracts for `declaration()`, `describe()`, and `framework()`
(`adapter_spec.py:50-60`). The checker only verifies that these methods are
callable (`sanity_check.py:80-85`); its loop never probes unknown-name behavior
or calls those three methods (`:87-119`). A repo-external RECONSTRUCTED candidate
that silently returned the known entry for every unknown name still exited 0.
A second RECONSTRUCTED candidate whose declaration/description returned `None`
and framework returned an integer also exited 0.

Add zero-scoring structural checks for the stated invariants: unknown-entry
failure, string entry IDs, `entry.name` consistency, declaration/description
mapping shape, and framework string. These checks require no scientific values
and do not disclose grading information.

### MUST-3 — give every smoke input value a legality basis

The guide requires independently chosen public legal values and says to record
why each value is legal (`AUTHORING_GUIDE.md:18-21`). The constants schema has a
`legality_basis` (`smoke_fixture.json:35-43`), but the differentiated input has a
value/shape/dtype only (`:14-20`). Add an equally explicit legality field for
each differentiated input (and for any future literal-valued input class), then
state that the checker validates presence/type only, not the scientific truth of
the rationale.

### MUST-4 — reject all documented uninstantiated sentinels consistently

The authoring gate names `{{...}}`, `REPLACE_ME`, `TBD`, and `UNINSTANTIATED`
(`AUTHORING_GUIDE.md:61-73`), while the checker recognizes only `{{...}}`
(`sanity_check.py:23`, `:50-54`) and README publication advice mentions only
that form (`README.md:21-26`). The exact shipped fixture does clean-fail with
exit 1/`ValueError`, because braces remain. However, a repo-external
RECONSTRUCTED fixture with all braces replaced but
`template_status = UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS` exited 0.

Use one shared sentinel policy, or explicitly validate the status field plus all
four documented token classes. Publication guidance and the executable check
must agree.

## Should-fix / generality audit

1. Resolve the boundary-container mismatch. `STATEMENT.md:66-70` makes the
   boundary container an author choice and `adapter_spec.py:16-17` leaves it
   generic, but `sanity_check.py:68-69` hard-codes numpy/Python scalar boundary
   objects. Either freeze that array/scalar boundary as universal public ADCT
   policy in all three files, or encode allowed container kinds in the fixture
   so the reusable checker can follow the instantiated contract. The current
   combination is narrower than its prose advertises.
2. Clarify whether `framework()`/`native()` are universally required. The
   statement makes native differentiation conditional on composed workflows
   (`STATEMENT.md:72-75`), while the protocol and checker require both methods
   unconditionally (`adapter_spec.py:59-67`, `sanity_check.py:24-31`, `:80-81`).
   Choose one contract or provide an explicit not-applicable mode; do not leave
   host instantiators to guess.
3. Keep the checker short after adding the missing structural checks. Scientific
   legality, convention truth, differentiability, and numerical correctness
   belong to independent evaluation, not to this public smoke script.

## Reproducible checks

- `py_compile` on `adapter_spec.py` and `sanity_check.py`: exit 0, with bytecode
  redirected outside the author repository.
- JSON parse of `smoke_fixture.json`: exit 0.
- exact uninstantiated template checker run: exit 1,
  `sanity: FAIL [ValueError]`.
- RECONSTRUCTED minimal candidate, deliberately returning scientifically
  meaningless zero arrays with the public shapes/dtypes: exit 0. This confirms
  the checker does not score scientific values.
- RECONSTRUCTED negative modes: value shape -> exit 1/`ValueError`; value dtype
  -> exit 1/`TypeError`; Jacobian shape -> exit 1/`ValueError`; Jacobian dtype ->
  exit 1/`TypeError`. This confirms value and Jacobian checks are separate and
  fixture-driven.
- task-specific leakage scan: zero matches for the requested host/product name,
  concrete host entry/API names, special density/solver-option names, semantic
  versions, literal local/URL paths, and floating-point literals.
- numeric-leaf scan of the smoke JSON: zero numeric leaves. All dimensions and
  values remain unmistakable replacement strings.
- long hexadecimal strings occur only in `SOURCE_BOUNDARY.md`: one authorized
  public-source commit, one repository-locator digest, and seven public-surface
  SHA-256 values.
- independently recomputed locator SHA-256:
  `24b7678791042003d6fe2fc36f082e8988fcf0d1c75c75f88428d99e687c950d`.
- independently recomputed source-file SHA-256 values, in ledger order:
  `fe22285dbf8e58dc68c6acbec979389ea0d751247680536d9e8e4c299a3abedf`,
  `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3`,
  `a58f62a065cc0988193a09eface359a18bc228a1d65f6d82044cf125b9acf116`,
  `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d`,
  `19b6355794fadccc18072df5a602aa28f3b5ed819f67ee1cd59494060a78c3bc`,
  `6bc80d0a51f2b5e79e0adb9fd7cf713ca4bdf6c2f5cd724a21e6ca9f5a62647e`,
  `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4`.
  All seven match `SOURCE_BOUNDARY.md:24-30`.
- source exact commit contained no root `AGENTS.md`, matching
  `SOURCE_BOUNDARY.md:18`.
- cached-tree/worktree diff before this probe: clean. No author template byte was
  modified by the review.

## Explicit non-claims

- This is public-surface template review, not task instantiation, grader review,
  benchmark execution, scientific correctness validation, or release approval.
- The RECONSTRUCTED candidates and fixtures existed only outside the reviewed
  repositories and carry no scientific values or acceptance evidence.
- Source-byte agreement proves extraction provenance, not that every future host
  contract or quantity definition will be correct.
- Clean syntax, JSON, leakage scans, and smoke mechanics do not establish
  internal acceptance or public release readiness.

---

## Immutable post-fix regression receipt — exact commit `7e5ef45ce6c145600c6cd085799080b6079f1016`

Receipt status: `complete`

Package verdict: `changes_required`

Acceptance field:
`independent_public_template_acceptance = changes_required`

This section is an append-only regression receipt. The 176-line review above was
not rewritten; its pre-append SHA-256 was
`9b0031678e65286d87ca84fd12a578dccaf8f50e7914f823f90a7b041958da9e`.

### Regression authority and scope

- exact post-fix author commit:
  `7e5ef45ce6c145600c6cd085799080b6079f1016`
- commit subject: `fix: close public ADCT template review gaps`
- initial post-fix worktree/index: clean
- read scope: the same nine files under `templates/adct-task-repo/` plus this
  existing review; no protected evaluation or reference surface was consulted
- write scope: append to this review only; no author template byte was modified
- comparison base: original reviewed author commit
  `bc39df329287214b69c9ba432837054ff832e7ef`

### Prior finding closure matrix

| Prior item | Post-fix verdict | Evidence |
|-|-|-|
| MUST-1 — custody separation | `partially_closed` | Receipt schema, binding, canonicalization, machine identity, and amendment mechanics are gone, and external ownership is explicit (`MILESTONE_CONTRACT.md:21-26`; `AUTHORING_GUIDE.md:26-28`; `STATEMENT.md:146-151`). However the milestone skeleton also removed the public task-owned check/non-check classes, attempt/freeze rules, and milestone-specific non-claims that the prior remedy explicitly required retaining. `SOURCE_BOUNDARY.md:40` still says retry policy and receipt fields were retained, contradicting both the current 26-line milestone file and its own repair note at `:60-70`. |
| MUST-2 — structural protocol enforcement | `closed` | The checker now validates non-empty unique entry names, `entry.name`, mapping metadata, unknown-name rejection, constant-name structure, and the optional native extension (`sanity_check.py:84-118`, `:120-167`). All reconstructed violations were rejected. |
| MUST-3 — smoke input legality | `closed` | Differentiated inputs and constants both carry `legality_basis` (`smoke_fixture.json:15-21`, `:38-45`), and `_array` rejects missing/empty bases without adjudicating scientific truth (`sanity_check.py:62-69`). |
| MUST-4 — unresolved sentinels | `closed` | One case-insensitive rule covers `{{...}}`, `REPLACE_ME`, `TBD`, and `UNINSTANTIATED` (`sanity_check.py:24-26`, `:51-55`), synchronized with `README.md:23-29` and `AUTHORING_GUIDE.md:64-82`. The shipped template and four reconstructed sentinel variants all clean-failed. |
| SHOULD-1 — boundary-container mismatch | `closed` | The public boundary is now deliberately frozen, not author-variable, across guide, statement, protocol, README, and checker (`AUTHORING_GUIDE.md:15-19`; `STATEMENT.md:61-73`; `adapter_spec.py:20-23`; `README.md:13-15`; `sanity_check.py:72-73`). |
| SHOULD-2 — native-path optionality | `closed` | Base and optional-native protocols are separated (`adapter_spec.py:47-79`); each fixture entry selects the extension with a JSON boolean (`smoke_fixture.json:29-35`); the checker requires native methods only for true entries (`sanity_check.py:155-167`). Reconstructed base-without-native and native-extension positives both passed. |

### Remaining must-fix

`PF-MUST-1 — restore a complete public milestone skeleton and correct its source
mapping.`

The custody half of prior MUST-1 is fixed, but the current milestone file is now
too narrow: its only fillable row contains milestone ID, delivery state, and
candidate-visible disclosed fields (`MILESTONE_CONTRACT.md:12-19`). It no longer
provides the public check class, explicit non-check, attempt policy,
evaluator-defect/non-consuming rule, delivery freeze, disclosure rule, or
milestone-specific non-claims. Those are public task authority, not receipt
schema/custody governance. Their removal also makes
`SOURCE_BOUNDARY.md:40` factually stale: no retry policy or receipt field is
retained, while `:62-63` says receipt governance was removed.

Before package acceptance, restore author-fillable public check/non-check,
attempt/freeze/disclosure, and non-claim slots without reintroducing a receipt
object, byte/digest binding, machine/environment identity, signatures,
canonicalization, or append/amendment mechanics. Update the extraction mapping
to describe candidate-visible disclosed fields and external receipt ownership
accurately.

### Dynamic regression probes — RECONSTRUCTED outside repositories

- base positive, with no `framework()` or `native()` methods and
  `native_path_required=false`: exit 0, `sanity: PASS`
- native-extension positive with `native_path_required=true`: exit 0,
  `sanity: PASS`
- both positives returned deliberately meaningless zero-valued scientific
  outputs, confirming that the checker remains zero-scoring
- value negatives: wrong shape -> exit 1/`ValueError`; wrong dtype -> exit
  1/`TypeError`; non-boundary list -> exit 1/`TypeError`
- Jacobian negatives: wrong shape -> exit 1/`ValueError`; wrong dtype -> exit
  1/`TypeError`; non-boundary nested list -> exit 1/`TypeError`
- protocol negatives: unknown fallback, mismatched `entry.name`, text/duplicate
  entry lists, text/wrong constant names, non-mapping declaration, and
  non-mapping description all exited 1 with the expected structural exception
  class
- legality negatives: missing differentiated-input basis and missing constant
  basis both exited 1/`ValueError`
- native negatives: required extension absent, non-string framework name, and
  non-callable native path all exited 1/`TypeError`; string-valued rather than
  Boolean `native_path_required` exited 1/`TypeError`
- sentinel negatives: exact shipped template plus reconstructed
  status-only/`TBD`/`REPLACE_ME`/`{{...}}` fixtures all exited 1/`ValueError`

### Mechanical checks

- `py_compile` for `adapter_spec.py` and `sanity_check.py`: exit 0, with cache
  redirected outside the author repository
- `smoke_fixture.json` parse: exit 0
- diff whitespace check from `bc39df3...` to `7e5ef45...`, restricted to the
  nine author template files: exit 0
- pre-receipt cached diff and author-template worktree diff: clean
- task-specific leakage scan: zero matches for the requested host/product/API
  set, real semantic versions, literal URLs/local paths, and floating literals
- smoke-fixture numeric-leaf scan: zero numeric leaves
- long hexadecimal values remain confined to the authorized source identity and
  hash ledger in `SOURCE_BOUNDARY.md:12-30`

### Post-fix non-claims

- This receipt validates only public-template mechanics at the exact post-fix
  commit; it is not grader, custody, benchmark, scientific, internal-acceptance,
  or release evidence.
- RECONSTRUCTED probes contain no scientific oracle and prove no numerical
  correctness.
- Closure of MUST-2 through MUST-4 and both should-fixes does not override the
  remaining milestone/source-mapping inconsistency.

---

## Immutable final receipt — exact commit `a0e7ea88d9ee7e22d2db5b373c81b06f8a47090e`

Receipt status: `complete`

PF-MUST-1 verdict: `closed`

Package verdict: `independent_public_template_acceptance/pass`

This final section is append-only. The preceding 284 lines were not rewritten;
their pre-append SHA-256 was
`4ce8ff3aba51f4325f4b5c77304c6ac831e33c38bcf850dbf6bb6e05c38329f7`.

### Final narrow scope

- exact author commit:
  `a0e7ea88d9ee7e22d2db5b373c81b06f8a47090e`
- comparison commit:
  `7e5ef45ce6c145600c6cd085799080b6079f1016`
- files inspected: `MILESTONE_CONTRACT.md`, `SOURCE_BOUNDARY.md`, and this
  existing review only
- initial author worktree and index: clean
- no author file was edited; this EOF receipt is the only review-side change

### PF-MUST-1 closure evidence

- The milestone row again freezes an owner-authorized delivery state, public
  check class, explicit non-check, and candidate-visible disclosed fields
  (`MILESTONE_CONTRACT.md:12-19`).
- Public attempt policy, evaluator-defect/non-consuming treatment, delivery
  freeze, and disclosure rule have author-fillable slots (`:21-26`).
- Milestone-specific non-claims have an explicit author-fillable slot
  (`:28-31`).
- Receipt ownership remains external; the public file expressly defines no
  receipt structure or internal governance (`:33-36`).
- The extraction mapping now names exactly the retained delivery-state,
  check/non-check, submission-policy, non-claim, and disclosure placeholders,
  and keeps receipt ownership external (`SOURCE_BOUNDARY.md:32-42`).
- The second-review repair note accurately describes the current bytes
  (`SOURCE_BOUNDARY.md:72-76`). No stale retry-policy/receipt-field claim remains.

### Custody-mechanism non-reintroduction check

The additions-only scan found the word `receipt` only in four negative-boundary
statements: external ownership, no structure, and no internal governance. No
receipt object, schema, digest/binding field, custody identity field,
environment or machine record, timestamp, signature, fingerprint,
canonicalization rule, or append/amendment mechanism was added.

Current-file keyword hits outside those negative boundaries are pre-existing
source-provenance headings or explicit exclusions (for example, source identity,
environment-lock mapping, and excluded machine details); none defines receipt
mechanics.

### Mechanical receipt

- restricted diff whitespace check: exit 0
- milestone Markdown table shape: valid
- no milestone code fence or embedded object/schema
- pre-receipt worktree diff for both author files: clean
- pre-receipt cached diff: clean
- exact change from the comparison commit is confined to the two repaired
  author files plus incorporation of the preceding review receipt

### Final non-claims

- Package acceptance here is public-template acceptance at the exact commit, not
  task instantiation, grader/custody acceptance, scientific validation,
  benchmark execution, or release approval.
- This final narrow receipt relies on the preceding immutable regression for
  MUST-2 through MUST-4 and both should-fixes; those unrelated files were not
  re-read or re-tested in this final scope.

---

## Immutable v3-authority re-review receipt — exact commit `4ba9321db16f02d0fffa2599da7ff97992076637`

Receipt status: `complete`

V3 template-mechanics verdict: `pass`

Live-source provenance verdict: `changes_required`

Package verdict: `independent_public_template_acceptance/changes_required`

This section is append-only. The preceding 358 lines were not rewritten; their
pre-append SHA-256 was
`d86e13265d9535e1ecde35ed95f1bfd9954f63565527a8e5fc230d2aedd31461`.

### New authority and firewall

- exact author commit:
  `4ba9321db16f02d0fffa2599da7ff97992076637`
- v3 coordination authority:
  `MatrixHarness@2355d266b7620794179d5ccddbcd127967b74bbf`, final C-3 EOF
  supplement only
- files read in the author repository: the nine files under
  `templates/adct-task-repo/` and this existing review
- standalone-source read scope: only the seven public surfaces enumerated by
  `SOURCE_BOUNDARY.md`; no other source file or protected evaluation surface was
  consulted
- initial author worktree and index: clean
- no author byte was modified; this EOF receipt is the only review-side change

### V3 authority audit

- `MILESTONE_CONTRACT.md:5-13` defines exactly one official checkpoint,
  `final`, and contains no M1/M2/M3/M4 checkpoint or intermediate receipt type.
- Public sanity and the author-filled public validator command must both exit
  zero before final; they are expressly prerequisites rather than checkpoints
  or correctness results (`MILESTONE_CONTRACT.md:15-23`; `README.md:38-50`).
- The limit is fixed, not fillable: exactly three final submissions. A failure
  attributed to a task-statement or evaluator-side defect is non-consuming
  under the public attribution rule (`MILESTONE_CONTRACT.md:25-31`).
- `STATEMENT.md:153-161` and `README.md:40-50` independently agree with the
  final-only, prerequisite, attempt, and defect semantics.
- The template contains no official M1 identifier or intermediate receipt type.
  Archive wording occurs only in the source ledger, not in the candidate task
  contract; its live-source accuracy is the blocking issue below.
- Receipt structure/governance remains external. No receipt schema, digest,
  identity, environment/machine record, timestamp, signature,
  canonicalization, or amendment mechanics were introduced.

### Native differentiability and uninstantiated gates

- The public fixture now freezes exact `x` and/or `constants.<name>` native
  derivative targets and requires consistency with `native_path_required`
  (`smoke_fixture.json:35-38`; `sanity_check.py:180-195`).
- Callability alone is insufficient. For required paths, the checker invokes the
  task-instantiated derivative hook, requires exact target coverage, and accepts
  only literal `True` after the hook materializes each derivative
  (`sanity_check.py:196-213`).
- The shipped hook raises and the independent authoring gate is literal `False`
  (`sanity_check.py:34-37`, `:81-101`). The unmodified template therefore cannot
  accidentally pass, including for a no-native task.
- The guide requires one small direct framework branch or an explicit
  not-applicable implementation and expressly rejects callability-only,
  registries, plugin loaders, configuration languages, numerical references,
  and hidden inputs (`AUTHORING_GUIDE.md:58-74`). This is a bounded
  instantiation slot rather than framework-registry overengineering.

### RECONSTRUCTED dynamic controls outside repositories

- untouched authoring gate with an otherwise instantiated base fixture: exit
  1/`RuntimeError`
- shipped uninstantiated fixture with the gate reconstructed as complete: exit
  1/`ValueError`
- explicit not-applicable base path, with no native methods and empty targets:
  exit 0/`sanity: PASS`
- native positive: a RECONSTRUCTED `fakead` public differentiation transform was
  actually invoked and both `x` and `constants.constant_a` derivatives were
  materialized; exit 0/`sanity: PASS`
- false-with-target, missing/empty/unknown target lists, hook false, and hook
  missing-target controls all exited 1 with the expected structural exception
- prior shape, dtype, boundary, unknown-entry, metadata, entry-identity,
  constant-name, legality, native-extension, native-Boolean, and four sentinel
  controls all retained their expected pass/fail polarity
- positive candidates returned scientifically meaningless values; the checker
  compared no scientific reference or grading window

### V3-MUST-1 — refresh the live standalone-source provenance

The source refresh assertion is factually stale. Independent remote resolution
on 2026-08-18 returned public HEAD
`82b658133ba4ed6934531208d540749aac1cbe18`, not
`925be2b300fb670f811e59f44625800c22bae9e9`. A depth-one fetch of that exact
commit followed by reads of only the seven authorized public surfaces showed:

| Public surface | SHA-256 at remote HEAD `82b6581...` | Compared with pinned `925be2...` |
|-|-|-|
| `STATEMENT.md` | `3920cc748673dead1d09f1f7dc9b517d4b28d44441e7a980395c8b328d89380f` | changed |
| `adapter_spec.py` | `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3` | unchanged |
| `sanity_check.py` | `72ddace74e87959966e9ad1ba50268cdb00bec2c39766dadaf2b8d8752648bf7` | changed |
| `smoke_fixture.json` | `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d` | unchanged |
| `MILESTONE_CONTRACT.md` | `e332f813c89b564dd97e14a5553daa098d73beb7a2706d6a31b0e74cabbc44d6` | changed |
| `README.md` | `a0a99c0cd38a9036e6c5b1bc6fe6f3e7c9ae3f11ec764a2ef80cfcd5d7f09b19` | changed |
| `env-lock.txt` | `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4` | unchanged |

The refreshed public milestone surface now puts the single-final v3 amendment
first, and the refreshed public sanity surface executes native derivative-link
checks. Therefore `SOURCE_BOUNDARY.md:14-15` (remote commit and all seven hashes
unchanged) and `:82-101` (refreshed master remains pre-v3 and sanity is
callability-only) are overturned by the live public bytes.

The original `925be2...` identity and seven hashes remain valid provenance for
the original extraction. Before package acceptance, distinguish that pinned
historical source from the observed remote refresh, record the current public
HEAD and changed hashes (or remove claims of a live refresh), and revise the
archive/overlay mapping so it does not describe current public master as
pre-v3/callability-only.

### Mechanical and leakage checks

- `py_compile` for `adapter_spec.py` and `sanity_check.py`: exit 0 with cache
  redirected outside the author repository
- `smoke_fixture.json` parse: exit 0; numeric-leaf scan found no values
- restricted author diff whitespace check: exit 0
- pre-receipt cached diff and nine-template worktree diff: clean
- no host/product/API term, real semantic version, literal internal URL/path,
  grading value, window, or result was found in the reusable template
- previous receipt integration plus eight v3 template files are the only paths
  changed from the prior accepted commit; `env-lock.txt` remained unchanged

### V3 re-review non-claims

- Template-mechanics pass does not override a false live-provenance statement;
  package acceptance remains blocked on V3-MUST-1.
- Public-source HEAD is a time-bound observation. This receipt does not claim it
  cannot advance again; it binds the observed commit and seven inspected hashes.
- The RECONSTRUCTED fake derivative transform validates public hook control flow,
  target coverage, and materialization only. It is not scientific or framework
  validation.
- This remains public-template review, not grader/custody acceptance, benchmark
  execution, scientific validation, task instantiation, or release approval.

## Immutable final V3-MUST-1 receipt — exact author commit `971e0fcbe7b978acc1836c252067d3afdead6225`

Review date: 2026-08-18

Scope was deliberately limited to `templates/adct-task-repo/SOURCE_BOUNDARY.md`
and the resulting package verdict. No author template byte was modified, and no
commit or push was made.

### V3-MUST-1 verdict: closed

Independent `ls-remote` resolution again returned standalone public HEAD
`82b658133ba4ed6934531208d540749aac1cbe18`. This is a time-bound observation,
not a claim that the remote can never advance. At that exact commit, the seven
authorized public-surface hashes independently recomputed as:

| Public surface | SHA-256 at `82b658133ba4ed6934531208d540749aac1cbe18` |
|-|-|
| `STATEMENT.md` | `3920cc748673dead1d09f1f7dc9b517d4b28d44441e7a980395c8b328d89380f` |
| `adapter_spec.py` | `0fb4e8f31628da6a7764f91044697bf0fc00b81a2de2aa25b5e529ec01bed1a3` |
| `sanity_check.py` | `72ddace74e87959966e9ad1ba50268cdb00bec2c39766dadaf2b8d8752648bf7` |
| `smoke_fixture.json` | `516676ac830ebf4fb8104488a40aff94bae0348625437f92dac4dfdb1597b38d` |
| `MILESTONE_CONTRACT.md` | `e332f813c89b564dd97e14a5553daa098d73beb7a2706d6a31b0e74cabbc44d6` |
| `README.md` | `a0a99c0cd38a9036e6c5b1bc6fe6f3e7c9ae3f11ec764a2ef80cfcd5d7f09b19` |
| `env-lock.txt` | `c5fd43884c99d61662800af5128a9f8feb47254bcf1a6120161b3ec4b6df7bc4` |

All seven equal the current-source table in `SOURCE_BOUNDARY.md`. The separate
historical ledger for original extraction commit
`925be2b300fb670f811e59f44625800c22bae9e9` is preserved byte-for-byte and all
seven historical hashes independently recomputed to the listed values.

The current-v3 mapping is also accurate: the inspected current statement and
milestone contract corroborate the single official `final`, the prerequisite
public sanity/validator exits, exactly three consuming candidate attempts, and
non-consuming task-statement/evaluator defects; current `sanity_check.py`
executes its native derivative-link hook. The archive mapping correctly labels
the original `925be2...` surface as pre-v3/callability-only and the later v3
material below the live amendment as retained archive rather than authority.

### Integrity and package verdict

- From reviewed predecessor `4ba9321db16f02d0fffa2599da7ff97992076637`,
  only `SOURCE_BOUNDARY.md` and this review record changed; the other eight
  author template files did not change.
- Before this append, this review was exactly 500 lines with SHA-256
  `af6f0c91de5571f2bb53b3273959be6a3b4061e8e9211b2573be6fd428fed87c`;
  that complete prefix was retained unchanged.
- Source-table structure, restricted diff whitespace, author-file worktree
  cleanliness, and cached-tree cleanliness passed.

Package verdict: `independent_public_template_acceptance/pass` for exact author
commit `971e0fcbe7b978acc1836c252067d3afdead6225`.

This verdict closes the prior public-source provenance blocker only. It remains
a public-template acceptance verdict, not grader/custody acceptance, benchmark
execution, scientific validation, task instantiation, or release approval.
