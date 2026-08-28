# QuSpin v1 post-Stage-A public correctness dispatch

Status: Candidate-unseen authoring packet. No Candidate artifact was opened,
installed, imported or executed while this packet was authored. Execution is
effective only after a fresh Candidate-unseen source review returns `ACCEPT`
for the exact successor commit and that exact commit is checked out cleanly on
DSW3.

## Exact authorities

- V2 successor base: full remote
  `https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/ad-shadows-bench.git`,
  `master@d861d9993a07aac4ca6714c3b5d3ee3e7066f53c`, tree
  `2574cd3a7fe73e2f0ac5f42a55709a30fd1b230e`.
- Problem: full remote
  `https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-problem-v1.git`,
  `main@7e6401a954adaaf760b21d38c23478d8af20d0a0`, tree
  `1f4efe4e83715dc627e0ee2542ac583de79d7e2c`.
- Candidate metadata only: full remote
  `https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package-v1.git`,
  `main@cca965beeb2c8a3d34f6a8ef89cee767070c585f`, tree
  `91ffd96cd636832f0aa8744924a0b1fa9e88ed5d`.
- Candidate artifact: `quspin_ad-0.1.0-py3-none-any.whl`, SHA-256
  `41d30363883792d912eef6fe6cfd30d3734ee690cc400c75d65443d990d192af`,
  pipeline `1043`, job `1436`.
- Host: QuSpin `1.0.1@f0a5bf4adeb84a12855760059ee20078d2aa0d63`,
  tree `ff0516a4ef8a97222c470569bc83a80d9a8f3cfb`.

The execution checkout identity is the exact reviewed successor commit/tree,
not merely the base above or a branch name. The aggregate checker binds that
identity to the clean DSW3 benchmark checkout.

## DSW3 public-only layout

The one job root is:

`/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-contract-v2`

This root is a stable contract-version identity. It must never be derived from
the current benchmark `master` tip or rewritten when unrelated commits land.
The exact reviewed benchmark commit/tree and v2 contract SHA-256 are separate
authorization fields.

Its only declared subdirectories and allowed search roots are:

- `.../problem`
- `.../bench`
- `.../artifact`
- `.../site-packages`
- `.../output`
- `.../receipts`

The exact public-benchmark skill is
`/mnt/data/pchou3/ADCT_public/quspin-v1-unit-cca965be-contract-v2/bench/skills/adct-public-benchmark/SKILL.md`
(`skills/adct-public-benchmark/SKILL.md` in the benchmark checkout).

Do not recursively search `/`, `/home`, `/tmp`, undeclared `/mnt/data` paths,
other worktrees or custody roots. Do not clone or open Candidate source. If a
declared path or exact identity is missing, stop fail-closed; do not locate a
substitute elsewhere.

## Authorized sequence

1. Record the fresh Candidate-unseen `ACCEPT` review and verify the clean exact
   reviewed benchmark commit/tree, exact Problem identity and exact artifact
   SHA-256.
2. Install only the verified wheel payload into the declared `site-packages`
   root and bind wheel bytes, distribution metadata and top-level module origin
   through the Stage A transport adapter.
3. Perform exactly one raw observation sequence in the 20-case order frozen in
   `post-stage-a-execution-contract-v2.json`: two surface, twelve science and
   six error cases. Retain every Candidate call in the case-to-call ledger.
   Preserve mismatched surface/version values, science exceptions, and
   unexpected error-case returns as genuine raw observations. Do not stop or
   repair them before aggregate evaluation. Preserve each call outcome in
   multi-entry cases; derive case status as `returned`, `raised`, or `mixed`
   from that ledger. Transport `__version__` through the typed strict-JSON
   observation envelope. Timing and retry are forbidden.
4. Validate the raw receipt against `candidate-observation-v2.schema.json` and
   `tools/check_quspin_v1_public_correctness_contract.py`.
5. Independently evaluate the prepared public checks, write the aggregate
   receipt governed by `public-correctness-result-v1.schema.json`, run the
   checker against both raw and aggregate receipts, then route a fresh
   independent result review.

The aggregate state is `public_correctness_pass` only when all 20 ordered cases,
all declared checks, all 25 public items and all call accounting are complete
and every check passes. A complete evaluated failure is
`public_correctness_fail`; any unevaluated or uncovered check is
`public_correctness_incomplete`. Structurally invalid receipts are rejected and
do not acquire a result state.

The raw authorization and installation receipts must both bind Host QuSpin
`1.0.1`, commit `f0a5bf4adeb84a12855760059ee20078d2aa0d63`, tree
`ff0516a4ef8a97222c470569bc83a80d9a8f3cfb`. A mismatch is an invalid receipt;
it is not a Candidate correctness failure.

## Controls and closed routes

The seven Stage A mutation controls are Candidate-independent calibration-only
controls. They contribute `0` Candidate cases, `0` Candidate calls and no
Candidate verdict weight, and they are not rerun in the authorized sequence.

This packet authorizes no Q07 run. Q07 requires a complete
`public_correctness_pass` and a later separate authorization. Q18 remains a
separate release-interface-mapping owner decision and is excluded. Public
execution reads no custody material or private receipt; the completed private
Examiner PASS neither supplies public inputs nor authorizes this run.
