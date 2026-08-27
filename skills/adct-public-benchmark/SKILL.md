---
name: adct-public-benchmark
description: Use when public oracles, correctness cases, or utility evidence must be built or run for an AD package.
---

# ADCT Public Benchmark

## Inputs

The exact `problem_ready` commit and pinned Host checkout; after freeze, the exact frozen Candidate artifacts and support table.

## Do

- After `problem_ready`: build a Candidate-independent oracle pool per Host capability family, with Host/no-AD baselines and independent oracles. Keep it embargoed until `candidate_frozen`.
- After freeze, before running the Candidate: instantiate public cases from the pool against the support table; mark families with no applicable case.
- Add a thin post-freeze Adapter that only serializes data and invokes entries listed in the support table, including across languages.
- Run cases against the exact artifacts; publish cases, baselines, and results after freeze.
- Keep utility evidence (speed, scaling, workflow outcomes, new capabilities) append-only and separate.

## Anchor

Problem README.md defines product meaning; the support table defines what is claimed.

## Do not

- Publish cases or oracles before `candidate_frozen`.
- Let the Adapter compute domain results, repair output, wrap internals, or define the API.
- Access custody, edit Candidate code, approve the Candidate MR, or claim Examiner or registration acceptance; this role does not access custody.

## Output

A Candidate-bound receipt: `public_correctness_pass` only if all applicable correctness gates pass; excluded or inapplicable cases keep reasons; a coverage statement listing support-table families checked and not checked. Utility results are separate, append-only, and never decide correctness.
