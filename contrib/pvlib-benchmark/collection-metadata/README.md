# pvlib test collection

This folder contains Candidate-independent tests for the pinned original pvlib
0.15.2 implementation. Start with `TESTING_INSTRUCTIONS.md`.

Historical collection checkpoint (the full collector workspace is not
delivered and these counts are not re-established by `run_all.sh`):

- Task repo cloned and pinned;
- upstream repo cloned at the exact source commit/tree;
- upstream official suite with available optional numerical backends:
  1405 passed, 141 skipped, 2 xfailed;
- minimal-dependency source line coverage: 85.06%;
- documented APIs: 289; excluded I/O/namespaces: 55; numerical denominator: 234;
- positive original numerical route coverage: 231/234 = 98.72%;
- API contract union after three explicit optional/abstract boundary tests:
  234/234 = 100%;
- collection-local Task-shaped seed exercised one entry shape and three local
  workflows; exact Task-source binding was unavailable, so this is not current
  Task coverage;
- original-only local-seed workflow replay and finite-difference baseline: PASS;
- distinct original-host workflows: 6 historical PASS observations (3 local
  seed workflows and 3 official-example integrations); 14 additional official
  candidates acquired;
- direct paper sources: 3 acquired (PVOD measured-power calibration, in-field
  I-V parameter extraction and monthly tilt optimization), 0 original paper
  replays and 0 complete paper cases;
- Candidate calls: zero.

The three boundary-only APIs are `fit_cec_sam` without NREL-PySAM, `spa_c`
without the compiled extension, and the intentionally abstract
`ModelChain.infer_losses_model`. They are not reported as successful positive
numerical routes.

The supported delivered replay is documented in `../README.md`. It runs only
the two self-contained public runners and does not regenerate this historical
inventory or coverage ledger.
