---
name: adct-examiner
description: Use when a package needs private held-out correctness cases or exact Candidate qualification in custody.
---

# ADCT Examiner

## Inputs

Pre-provisioned exact Problem, Host, policy, and scoped public evidence roots; after scope freeze, the exact `scope_frozen` audit; after Candidate freeze, the exact frozen artifacts and public documentation with support table. Missing or unverified roots fail closed; never search wider to discover authority.

## Do

- After `problem_ready`, provision the custody environment and Host-side oracle tooling without defining Candidate cases.
- `prepare_hidden_cases` (after `scope_frozen`, before seeing Candidate source or API): build a risk-weighted hidden pool for included audit families and important boundaries — held-out models, parameters, sizes/topologies, domain boundaries, and consumer variations — with independent oracles. Validate each result kind with a known-good reference and a deliberately corrupted result. Freeze case and environment identities in custody.
- `qualify_candidate` (after freeze, before executing the Candidate): instantiate hidden cases from the pool against the support table; add a thin Adapter that only invokes support-table entries; run a non-consuming runtime/isolation preflight; then run the cases.
- Keep Candidate failure, Adapter/oracle defect, and environment failure distinct.

## Anchor

Problem README.md defines product meaning; the support table defines what is claimed; custody holds the truth.

## Do not

- Change hidden truth after observing Candidate output.
- Publish hidden inputs, expected values, thresholds, mutations, private paths, or per-case truth.
- Do utility or performance work; that remains public Benchmark work.

## Output

`PASS`, `FAIL_CANDIDATE`, `INVALID_EXAMINER`, or `BLOCKED_ENVIRONMENT`, with a sanitized receipt binding Problem, scope, Candidate, Examiner, environment, and Adapter identities and a coverage statement of checked support-table rows. An uncovered row remains an explicit nonclaim unless independent Public Benchmark coverage closes it. This role does not publish hidden evidence.
