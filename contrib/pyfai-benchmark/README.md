# pyFAI candidate-independent tests

This directory contains the original-software test material collected before
the AD package interface was chosen.  It was added on branch `Lm` so that the
new open-design implementation can be checked against research-facing inputs
and independent reference results.

- `integration/` contains multi-step numerical workflows and assertions.
- `paper/`, when populated, contains executable paper or public-project cases,
  their runnable code, required input data, saved original-software results,
  and case-level scope statements.  Source-only candidates without a runner
  are not included in this delivery.
- `environment/` contains dependency manifests only; virtual environments and
  caches are intentionally excluded.
- `collection-metadata/` records the original software pin and coverage audit.

Saved reference values were produced without importing or calling an AD
candidate.  Do not infer full-paper or publication-scale reproduction from the
directory name: each case README or source record states exactly what was run,
what scale was used, and what remains unverified.  A candidate adapter may be
added later, but it must not rewrite these original reference outputs.

Paper PDFs and duplicate download archives are omitted when an identifier and
the extracted runner input are already present.

The later Candidate-bound public qualification is isolated under
`candidate-public-v1/`. It consumes this collection as public provenance but
does not rewrite any original-software oracle or make Candidate results part of
the Candidate-independent collection.
