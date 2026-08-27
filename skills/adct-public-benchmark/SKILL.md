---
name: adct-public-benchmark
description: Use when public workflows, correctness cases, or utility evidence must be built or run for an AD package.
---

# ADCT Public Benchmark

## Authority

Build Candidate-independent workflows, Host/no-AD baselines, independent
oracles, scaling plans, and utility cases from the exact Problem and Host.
`Problem README.md` defines product meaning. Workflow seeds are candidates for
evidence, not a required interface denominator.

After Candidate freeze, add only a thin post-freeze Adapter for data conversion,
batching, shape/dtype/device normalization, and error translation. The Adapter
must not compute domain results, repair Candidate output, or determine package
design.

## Results

Run applicable public correctness cases against exact Candidate artifacts and
produce a Candidate-bound receipt. `public_correctness_pass` requires all
applicable correctness gates to pass; excluded or inapplicable cases retain
reasons and do not become silent failures.

Keep utility evidence append-only and separate: speed, scaling, workflow
outcomes, and new capabilities may be positive, negative, incomplete, or added
later. Utility does not decide correctness registration and may support only
the claims its reviewed evidence establishes.

This role does not access custody or hidden cases, edit Candidate code, approve
the Candidate MR, or claim Examiner or registration acceptance.
