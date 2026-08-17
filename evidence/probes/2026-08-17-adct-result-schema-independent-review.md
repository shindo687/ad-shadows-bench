# ADCT result snapshot schema — independent review

Date: 2026-08-17

Role: independent reviewer; author files were not modified

Reviewed commit: `2cd2ce941602a4844ff17823827a6f38ec67b8de`

Original author commit: `e53c4f78909f984b0cc665347e48ba078db8bb7f`

Intermediate repair: `240fb979d74c5ced4050dba91e1cd1e905bd6e5b`

Boundary repair: `feb7b5d7706b1d057c5efd1398b1c483a84e6ce4`

Reviewed base: `935d0d03af37cf77ed82b2f806c2cf2ba12af988`

## Scope and boundary

The governing assignment is `MatrixHarness/analysis/orchestration-queue/FOR_CODEX.md:100-109`.
It asks for a structure-only result schema, the listed provenance/result-reference fields,
exactly four custody-receipt hash references with no copied result values, and a QuSpin-pilot
empty template outside `results/verified/`.

This review read only the four author-delivered files, public
`src/ad_shadows_bench/machine.py`, keys/types (never values) of existing public verified
snapshots, repository instructions, and the stated orchestration authority. No grading,
timing, custody receipt, hidden result, window, oracle payload, or candidate package was read.
The reviewer examined `e53c4f7`, independently reported failures, regressed `240fb97`, then
fast-forwarded the isolated review branch through `feb7b5d` to exact `2cd2ce9` and reran the
narrowed adversarial suite plus the final whitespace regression. Only this review receipt is an
uncommitted worktree addition.

## Item-by-item findings at `2cd2ce9`

1. **确认 — required field coverage.** The schema requires `task_id`,
   `candidate_commit`, `submission_commit`, `scorer_repo`, `scorer_commit`, `verdict`,
   `layer_receipts`, `environment_digest`, `machine_fingerprint`, `timestamp`, and
   `authority`, plus its own `schema_version`
   (`results/schema/adct-result-snapshot.schema.json:7-20`). This matches the assignment's
   field list with candidate and scorer provenance made explicit.

2. **确认 — candidate commit is a hash field, not an identity field.** The description
   explicitly excludes person/submitter identity, the closed top-level object has no
   candidate-name slot, and the non-null branch accepts only an exact 40- or 64-lowercase-hex
   string with a true-end assertion
   (`results/schema/adct-result-snapshot.schema.json:5-6,36-41`). Independent Draft 2020-12
   validation rejects a valid-looking commit followed by a real terminal newline. The same
   result holds for submission and scorer commits.

3. **确认 — candidate/submission/scorer meanings are distinct.** The evaluated candidate
   commit, submitted envelope/harness commit, and scorer logical repository/implementation
   commit have separate descriptions
   (`results/schema/adct-result-snapshot.schema.json:36-66`). No one is reused as another.

4. **确认 — four layers are exact, ordered, closed, and hash-reference-only.** The schema
   declares an array, fixes `minItems=maxItems=4`, pins indices 1 through 4 with
   `prefixItems`, sets `items:false`, and closes each item to `layer` plus nullable
   `receipt_sha256` (`results/schema/adct-result-snapshot.schema.json:79-143`). A receipt hash
   followed by a terminal newline is rejected by both the schema and checker. Independently
   removing `layer_receipts.type` is rejected by `validate_schema_shape`
   (`tools/check_adct_result_schema.py:196-205,383-389`). No raw result, window, oracle, path,
   URL, or layer payload field exists.

5. **确认 — the empty template contains no result/provenance facts.** Every fact-bearing
   top-level field and all four receipt hashes are null; only the schema version and structural
   layer indices are non-null (`results/templates/adct-quspin-empty.json:1-30`). The checker
   independently enforces the same policy (`tools/check_adct_result_schema.py:37,129-141`).

6. **确认 — the template is outside the signed-snapshot directory and that directory is
   unchanged.** The template is at `results/templates/adct-quspin-empty.json`. The
   `results/verified` Git tree is identical at the reviewed base, original author commit,
   intermediate repair, boundary repair, final whitespace repair, and review HEAD:
   `4be0a6ab617be96ebc40564fe63a738e23daf0d8`.

7. **确认 — the reviewed no-path/no-URL/no-payload structural boundary is closed.** Task and
   scorer tokens now use `[A-Za-z0-9._-]`, while verdict tokens additionally require an initial
   letter; none permits slash, backslash, colon, whitespace, braces, or other payload syntax
   (`results/schema/adct-result-snapshot.schema.json:25-35,50-59,68-77`). Both schema and
   checker reject the ordinary slash forms and the prior bypasses:
   `scorer_repo="https:private.invalid"`, `task_id="C:private"`, and
   `verdict="data:payload"`. They also reject real terminal newlines in task, scorer, and
   verdict tokens. The schema remains a structural/data-minimization contract; it does not and
   cannot prove the real-world meaning of a syntactically valid opaque token.

8. **确认 — UTC timestamp shape and checker behavior are aligned for the required boundary.**
   Schema and checker share the explicit `Z|+00:00` shape and true-end assertion
   (`results/schema/adct-result-snapshot.schema.json:158-163`;
   `tools/check_adct_result_schema.py:43-52,74-84`). They accept the reconstructed UTC positive,
   reject `+08:00`, and reject a valid-looking timestamp followed by a terminal newline. A
   validator must enable Draft 2020-12 format assertion to obtain calendar validation from the
   schema; the delivered standard-library checker separately parses the calendar value. That
   validator-policy point is a documented follow-up, not an open structure blocker.

9. **确认 — the standard-library checker has real positive, record-negative, and schema-drift
   controls.** A fresh run reports one reconstructed populated positive, exactly 21 rejected
   record negatives, and exactly four rejected schema drifts
   (`tools/check_adct_result_schema.py:243-416`). The record controls include every requested
   terminal-newline family, URI/drive/data colon syntax, extra fields, malformed hashes, layer
   count, non-UTC time, and non-empty-template policy (`:268-361`). The drift controls cover
   candidate pattern, closed layer item, layer array type, and timestamp format (`:363-395`).
   They are reconstructed in memory and never written as a result or fixture.

10. **确认 — the document is a valid Draft 2020-12 schema.** Local
    `Draft202012Validator.check_schema` accepts it. The empty template and an independently
    reconstructed populated record both validate with `FormatChecker`. Independent
    Draft 2020-12 plus `FormatChecker` checks reject terminal newlines in candidate,
    submission, and scorer commits; receipt/environment/machine digests; task/scorer/verdict;
    authority; and timestamp. The `$schema` URI, `prefixItems`, `items:false`, and true-end
    lookaheads are accepted by the validator
    (`results/schema/adct-result-snapshot.schema.json:2,32,40,47,57,65,75,84-142,148,155,162,168`).

11. **确认 — environment and machine slots are digest references rather than raw records;
    证据不足 — reproducible production of the machine digest.** Each non-null field is an exact
    lowercase SHA-256 string with a true-end assertion
    (`results/schema/adct-result-snapshot.schema.json:144-157`). Public
    `src/ad_shadows_bench/machine.py:91-98` already produces `env_digest.sha256`, while
    `fingerprint()` returns a structured record (`:116-140`) and no reviewed public helper
    freezes canonical bytes or a digest for that whole record. The author correctly makes
    canonicalization/producer a future integration nonclaim
    (`evidence/probes/2026-08-17-adct-result-schema-design.md:94-99`). Hash-only structure meets
    this assignment; producing a reproducible non-null machine digest remains future work.

12. **确认（弱形式）— QuSpin pilot shape is filename-only and honestly bounded.** The null
    policy intentionally leaves `task_id` unset, so the JSON bytes are a generic empty ADCT
    record; `adct-quspin-empty.json` is the sole QuSpin marker. The author log explicitly says
    it is not a machine-bound task result
    (`evidence/probes/2026-08-17-adct-result-schema-design.md:98-99`). This is sufficient for a
    human-selected pilot template. Machine-readable routing will require instantiation-time
    `task_id` or a separately authorized discriminator.

13. **确认 — no material over-design or remaining critical omission in the assigned
    structure.** A closed static JSON contract, one empty template, and one standard-library
    mechanical checker are proportionate. The repeated four `prefixItems` make ordering
    auditable. No database, ORM, scorer, raw-result envelope, producer, or runtime dependency
    was added.

14. **确认 — the historical author-receipt whitespace defect is closed.** The reviewer found
    that the original Markdown date line made the restricted `git diff --check` claim
    inaccurate through `feb7b5d`. Commit `2cd2ce9` changes only that line, removes its trailing
    whitespace, and leaves schema/checker/template bytes unchanged. A fresh restricted
    `git diff --check 935d0d0 2cd2ce9 -- <the four author paths>` returns zero, so the current
    author receipt is accurate (`evidence/probes/2026-08-17-adct-result-schema-design.md:3,76`).

## Must-fix status

**确认 — no must-fix remains open at exact commit `2cd2ce9`.**

The three blockers from the `240fb97` regression are closed:

1. true terminal newlines are rejected consistently by schema and checker across every
   requested lexical family;
2. `https:`, `C:`, and `data:` colon syntax is rejected;
3. removing `layer_receipts.type` is rejected by the checker drift audit.

## Should-fix / future integration

1. State in the consumer profile that Draft 2020-12 `date-time` format assertion must be
   enabled when the JSON Schema, rather than the standard-library checker, performs calendar
   validation.
2. Freeze canonical serialization and domain separation for `machine_fingerprint` and identify
   the exact environment-record producer before a non-null snapshot is issued.
3. Preserve the filename-only QuSpin limitation; require `task_id` at instantiation time if
   machine-readable routing is needed.
4. Before a signed snapshot is issued, add a completeness policy for non-null/custody-authored
   records; the current schema deliberately permits the all-null template and partial drafts.

## Mechanical rerun receipt

- Exact reviewed HEAD: `2cd2ce941602a4844ff17823827a6f38ec67b8de`.
- `python3 tools/check_adct_result_schema.py`: pass; one populated positive, 21 record
  negatives, and four schema-drift controls report success.
- `Draft202012Validator.check_schema`: pass.
- Empty template and independently reconstructed populated record with `FormatChecker`: pass.
- Real terminal-newline regression: commit, receipt, task, scorer, verdict, authority, and
  timestamp all rejected by the Draft 2020-12 validator with `FormatChecker` and by the checker.
  Submission/scorer commits and environment/machine digests were additionally checked and
  rejected with terminal newlines.
- Colon regression: `https:private.invalid`, `C:private`, and `data:payload` all rejected by
  schema and checker.
- Schema-drift regression: deleting `layer_receipts.type` is rejected.
- Restricted `git diff --check` from base through exact HEAD: pass.
- `results/verified`: identical tree object at base, all four author commits, and review HEAD;
  restricted diff is empty.
- Author paths have zero worktree diff from exact `2cd2ce9`; only this review receipt is
  untracked.
- No timed check, score, window derivation, snapshot write, commit, or push was performed.

## Final verdict

`independent_structure_acceptance/pass`

The field inventory, candidate non-identity semantics, candidate/submission/scorer separation,
four-layer hash-reference tuple, null template, digest-reference design, disclosure boundary,
UTC shape, standard-library controls, explicit nonclaims, restricted diff cleanliness, and
Draft 2020-12 meta-schema validity are independently confirmed at exact commit `2cd2ce9`. This
is acceptance of the assigned
non-custody structure only.

## Nonclaims

This is a non-timed structural and boundary audit of exact commit `2cd2ce9`. It does not claim
that any ADCT task or QuSpin candidate was executed or scored; that a verdict, window, oracle
fact, layer receipt, environment, or machine record exists; that any snapshot is signed,
scientifically accepted, or released; or that the author commits are integrated into a release
branch. It does not inspect or validate custody-owned material. No author file was changed.
