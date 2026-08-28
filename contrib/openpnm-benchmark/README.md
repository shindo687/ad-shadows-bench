# OpenPNM candidate-independent tests

This directory contains the original-software test material collected before
the AD package interface was chosen.  It was added on branch `Lm` so that the
new open-design implementation can be checked against research-facing inputs
and independent reference results.

- `integration/` contains multi-step numerical workflows and assertions.
- `paper/`, when populated, contains executable paper or public-project cases,
  their runnable code, required input data, saved original-software results,
  and case-level scope statements.  Source-only candidates without a runner
  are not included in this delivery.
- `collection-metadata/requirements-snapshot-verifier.txt` pins the dependency
  for strict-JSON/schema verification. No exact OpenPNM replay dependency
  manifest is committed.
- `collection-metadata/` records the original software pin and coverage audit.

The author record states that the saved reference values were produced without
importing or calling an AD candidate. Do not infer full-paper,
publication-scale, or independently replayed reproduction from the directory
name: each case README or source record states exactly what was run, what scale
was used, and what remains unverified. A candidate adapter may be added later,
but it must not rewrite these original reference outputs.

The author-stored paper-derived OpenPNM workflow code and outputs are under
`integration/paper-workflows/`. The committed outputs have not been
independently replayed from a declared exact dependency environment; see
`collection-metadata/TESTING_INSTRUCTIONS.md`. The collection's source-only
paper leads had no runnable replay and are therefore not presented as paper
tests here.
