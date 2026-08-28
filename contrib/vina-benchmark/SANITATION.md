# Repository sanitation record

This record is limited to repository hygiene. It does not evaluate or restate
the scientific content of the retained source files.

- base: `246594e6fa9b31f1cba5048468d1a2d7f4c4b9ec`
- source: `8e94556d371234a479acd6ba7513f3cd6685fed3`
- scope: `contrib/vina-benchmark` only
- source paths: 183
- proposal paths: 69
- Candidate imports/calls/runs during sanitation: `0/0/0`
- original-Host replay during sanitation: `NOT_RUN`
- delivery classification: `NON_RUNNABLE_HISTORICAL_EVIDENCE_SNAPSHOT`
- runnable cases in the sanitized tree: `0`

Removed classes: ELF executables, embedded PDF/archive files, caches/build
outputs, duplicate extracted inputs, files with no retained redistribution
license pointer, and legacy text that required Candidate-vendored source.
Fixed-column molecular files keep their source padding through
`.gitattributes`; ordinary-text whitespace is clean.

Four source `runtests.py` entries were invoked as black boxes from the exact
source commit. All exited `1` before calculation: two reported missing `rdkit`
and two reported missing `vina`. No dependency was installed and no Candidate
code was present or run. The source's stored `PARTIAL` marker is preserved
bytewise; it is not promoted to a pass. See
`collection-metadata/SANITIZED_MANIFEST.json` for exact commands and boundaries.

Verification command:

```bash
python contrib/vina-benchmark/tests/test_sanitized_collection.py
```

The 11 checks are repository-hygiene checks, not scientific replay tests.
They also assert that the three removed source runners and all declared missing
runtime assets remain absent, and that no retained Python file is advertised as
a runnable case.
