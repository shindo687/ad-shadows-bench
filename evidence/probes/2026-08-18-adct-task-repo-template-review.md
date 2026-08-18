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
