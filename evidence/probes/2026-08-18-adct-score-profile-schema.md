# ADCT score-profile schema compatibility — author log

## Scope and authority

- Assigned line: C-1 score-profile schema compatibility.
- Intended base authority: `MatrixHarness@fb2ae942648a6d8b196c1f005088c8b20ec76eb1`,
  `analysis/orchestration-queue/FOR_CODEX.md`, final C-1 section.
- Working tree: `/tmp/ad-shadows-bench-c1-score-profile-20260818` only.

## Allowed changes

- `results/schema/adct-result-snapshot.schema.json`
- `tools/check_adct_result_schema.py`
- This author log

## Observations

- The v0 schema closes the top-level object and its checker previously treated
  every property as required. A compatibility extension therefore needs separate
  required and allowed-key sets.
- Existing nullable SHA-256 fields use the exact lowercase pattern with a
  true-end assertion. `score_profile_sha256` uses that same shape.
- The pre-existing empty template omits the new field. It remains valid and is
  intentionally not rewritten.

## Implementation

- Added optional nullable `score_profile_sha256` to the existing v0 schema.
  The schema version remains `adct-result-snapshot-v0`; its description states
  that this is a v0.1-compatible addition and old records without the field
  remain valid.
- The checker now distinguishes required keys from allowed optional keys. Its
  reconstructed populated positive includes a valid score-profile digest.
- Added in-memory score-profile negatives for malformed text, a terminal
  newline, an object, and an object with an extra child field. Added a schema
  drift control that removes the optional property.
- Static review identified and this author line repaired an empty-template
  omission: its fact-bearing-field check now covers every allowed field and
  uses `.get()` so legacy templates that omit an optional field remain valid.
  A non-null score-profile digest in an empty template is now a dedicated
  rejected negative control.

## Planned compatibility checks

- `python3 tools/check_adct_result_schema.py`: pass. One reconstructed
  populated positive passed; 26 record negatives and 5 schema-drift controls
  were rejected. The record negatives include the four malformed-shape
  score-profile controls and the dedicated non-empty-template score-profile
  control.
- Python standard-library JSON parse: pass for the schema and unchanged empty
  template.
- Installed `jsonschema` local audit: `Draft202012Validator.check_schema`, the
  empty template, and one reconstructed populated record passed; four
  score-profile negatives were rejected.
- `python3 tools/check_frozen4_registry_discovery.py`: pass (five public
  routes; no timing and no snapshot write).
- Restricted `git diff --check` for the three author paths: pass. The
  restricted diff for `results/verified` is empty; its current tree is
  `244155dab012b1d7c62590a6cef68cc5893f4a27`.

## Nonclaims

- This line does not run timing, produce scores, or alter verified results.
- A syntactically valid digest does not establish a score-profile producer,
  canonicalization rule, score meaning, or acceptance status. Those remain
  outside this non-custody compatibility increment.
