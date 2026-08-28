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

## Post-Stage-A successor

The active additive
`post-stage-a-execution-contract-v2.json` authorizes exactly one complete,
untimed 20-case raw observation only after a fresh Candidate-unseen review
accepts the exact successor commit and that commit is the DSW3 benchmark
checkout.  The historical Stage A `execution_authorized: false` fields remain
correct for the Stage A assets themselves; they are not rewritten into a run
receipt.

Execution contract v1 remains historical and is superseded because its public
root embedded a then-current benchmark commit prefix. V2 uses stable root
`/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-contract-v2`; unrelated
later benchmark commits cannot change it. Exact reviewed benchmark commit/tree
and exact v2 contract bytes are instead bound separately in every raw
authorization receipt and rechecked against the clean execution checkout.

The successor adds:

- `candidate-observation-v2.schema.json` for the exact authorized artifact and
  one ordered raw observation ledger;
- `public-correctness-result-v1.schema.json` for the aggregate 20-case result;
- `tools/check_quspin_v1_public_correctness_contract.py` for exact identity,
  order, coverage, call-accounting, check-accounting and verdict-state
  validation; and
- `POST_STAGE_A_EXECUTION_DISPATCH.md` as the public-only DSW3 dispatch packet.

The 20 Candidate cases remain exactly `2 surface + 12 science + 6 error`.
The seven Stage A mutation controls are Candidate-independent calibration-only
controls: they are not rerun with the Candidate and do not enter the case
denominator, Candidate call accounting, or correctness verdict.

Raw validity means that the exact one-run observation and call ledger were
faithfully transported. A missing/extra/wrong public surface, wrong version,
science-case exception, or unexpected error-case return is therefore valid raw
evidence, not a malformed receipt. Expected-value and expected-outcome
classification occurs in aggregate public case evaluation and forces
`public_correctness_fail`. Both the raw authorization and raw installation
binding carry the exact QuSpin 1.0.1 Host commit/tree.

For multi-entry cases, case status is derived from the retained per-call ledger:
all returns are `returned`, all exceptions are `raised`, and a combination is
`mixed`. Any raised call in a science case forces aggregate failure while
preserving successful sibling calls. The module version is transported in a
typed strict-JSON envelope, including missing, non-string, nonfinite, and
unsupported-type observations; only the bound string `0.1.0` passes evaluation.

Candidate-unseen contract validation is safe in an author/reviewer checkout:

```bash
python3 tools/check_quspin_v1_public_correctness_contract.py
```

After the review/checkout gate and the one authorized run, the same checker is
invoked first with `--observation`, then with both `--observation` and
`--result`.  It validates aggregation mechanics; the independent public
evaluator remains responsible for the scientific check statuses recorded in
the result.  Q07 and Q18 are not executable from this packet.
