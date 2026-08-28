# pvlib test collection

This folder contains Candidate-independent tests for the pinned original pvlib
0.15.2 implementation. Start with `TESTING_INSTRUCTIONS.md`.

Current checkpoint:

- Task repo cloned and pinned;
- upstream repo cloned at the exact source commit/tree;
- upstream official suite with available optional numerical backends:
  1405 passed, 141 skipped, 2 xfailed;
- minimal-dependency source line coverage: 85.06%;
- documented APIs: 289; excluded I/O/namespaces: 55; numerical denominator: 234;
- positive original numerical route coverage: 231/234 = 98.72%;
- API contract union after three explicit optional/abstract boundary tests:
  234/234 = 100%;
- Task entry/products/workflows: 1/1, 3/3 and 3/3;
- original-only Task workflow replay and finite-difference baseline: PASS;
- distinct original-host workflows: 6 PASS total (3 Task workflows and 3
  official-example integrations); 14 additional official candidates acquired;
- direct paper sources: 3 acquired (PVOD measured-power calibration, in-field
  I-V parameter extraction and monthly tilt optimization), 0 original paper
  replays and 0 complete paper cases;
- Candidate calls: zero.

The three boundary-only APIs are `fit_cec_sam` without NREL-PySAM, `spa_c`
without the compiled extension, and the intentionally abstract
`ModelChain.infer_losses_model`. They are not reported as successful positive
numerical routes.
