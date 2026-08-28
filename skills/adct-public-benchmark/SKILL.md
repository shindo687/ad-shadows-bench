---
name: adct-public-benchmark
description: Use when public oracles, correctness cases, or utility evidence must be built or run for an AD package.
---

# ADCT Public Benchmark

## Inputs

The exact `problem_ready` commit and pinned Host checkout; after scope freeze, the exact `scope_frozen` audit and slice evidence; after Candidate freeze, the exact frozen artifacts and support table.

## Do

- After `problem_ready`, collect Candidate-independent public workflows, Host/no-AD baselines, and evidence. Source pointers and checked workflow definitions may be published after `problem_ready`; they do not establish Candidate correctness.
- After `scope_frozen`, build and publish independent correctness cases for included audit families and their important boundaries. Record gaps instead of expanding to every Host family.
- After `candidate_frozen`, before running the Candidate, instantiate cases against the support table; mark unsupported or uncovered rows explicitly.
- Add a thin post-freeze Adapter that only serializes data and invokes entries listed in the support table, including across languages.
- Run cases against the exact artifacts; publish Candidate-bound results.
- Keep utility evidence (speed, scaling, workflow outcomes, new capabilities) append-only and separate.
- Put code, data, and artifact commit, tree, and digest identities in receipt and authorization fields. Use a stable job- and contract-version-scoped execution root. Unrelated later repository commits do not invalidate that root.

## Anchor

Problem README.md defines product meaning; the support table defines what is claimed.

## Do not

- Present pre-freeze workflows, cases, or oracles as Candidate results or acceptance.
- Let the Adapter compute domain results, repair output, wrap internals, or define the API.
- Access custody, edit Candidate code, approve the Candidate MR, or claim Examiner or registration acceptance; this role does not access custody.
- Do not derive the execution root from a moving branch tip or repository commit. Treat any pre-start identity mismatch as non-consuming and fail closed before Candidate execution.

## Output

A Candidate-bound receipt: `public_correctness_pass` only if all applicable cases pass, with a coverage statement listing support-table rows checked and not checked. An uncovered row remains an explicit nonclaim unless independent Examiner coverage closes it; utility results are separate, append-only, and never decide correctness.
