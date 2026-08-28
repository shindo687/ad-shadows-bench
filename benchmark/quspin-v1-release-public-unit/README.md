# QuSpin v1 release public-unit assets

This directory contains the Candidate-unseen Stage A public-unit contract for
the exact QuSpin AD 0.1.0 release bound in `public-surface-v1.json`.

The assets were authored from the exact Problem and the Candidate's public
README/API/support documentation only.  Candidate source, tests, examples,
evidence, wheel contents, and every pre-existing QuSpin v0.1.2 public-unit
adapter, denominator, and result were excluded from the authoring inputs.

Stage A publishes:

- an exact public-surface denominator: 24 `quspin_ad.__all__` names plus
  `quspin_ad.__version__`, for 25 checked public items;
- declarative, Candidate-independent public cases and negative controls;
- schemas for the case bundle, later raw Candidate observations, and the
  Candidate-independent calibration receipt;
- a thin exact-wheel adapter that imports only top-level `quspin_ad` and does
  not own scientific references, tolerances, verdicts, repairs, or timing; and
- mechanical tests that build a harmless synthetic wheel/install/module fixture,
  never the Candidate.

`execution_authorized` is deliberately `false`.  No file in this Stage A
change is a Candidate result, a Public Benchmark verdict, an Examiner result,
or registration evidence.  A fresh Candidate-unseen source review is required
before any exact-wheel execution route may be authorized.
