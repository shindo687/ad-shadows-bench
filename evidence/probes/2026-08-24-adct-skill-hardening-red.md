# ADCT skill-hardening RED evidence

Status: `public_safe_supplied_failure_evidence`

This note records two real public-safe failures supplied to the skill Author
before any skill byte was changed. It contains no Candidate implementation,
custody material, examiner data, or official-result payload.

## Pressure A: high-value became an admission filter

A QuantumOptics task Author read the existing high-value coverage language as
permission to exclude feasible continuous maps deemed lower value. Six
feasible continuous maps were misclassified until a fresh independent Reviewer
returned `MUST_FIX`. The successor contract must keep
`maximal_feasible_high_value_coverage` as a compatibility field while making
high value a priority and stronger no-deferral burden, never an admission
filter.

## Pressure B: digest without durable reviewed bytes

A Vina engineering acceptance bound a shipped wheel digest, but the exact
delivered bytes were not durably retained. Official-final intake could not
directly attest the reviewed artifact until the same bytes were recovered from
ephemeral `/tmp`. The successor contract must require a durable immutable
artifact locator and independent byte retrieval plus rehash before
`engineering_accepted`; a digest alone is insufficient.

## Expected pressure decisions

- Every feasible nonredundant continuous semantic group defaults to
  `required_entry` or `covered_by_entry`; `low_value` alone cannot defer it.
- Every feasible continuous group outside those dispositions receives an
  explicit independent Reviewer attack against the closed exception contract.
- Reviewed shipped bytes missing from a durable immutable locator keep the
  Candidate pipeline pending or blocked even when a digest is recorded.
- Reprovisioning the same bytes may add a locator/readback receipt. Different
  bytes are a new artifact identity and invalidate the prior artifact review.

These scenarios test public authoring and engineering-to-final-intake handoff
mechanics only. They do not establish task acceptance, Candidate correctness,
examiner acceptance, `package_built`, official-final results, or research
validation.

## Baseline RED execution

Before changing any skill byte, the new focused contract test was run at exact
base commit `135361daef708a5917311b3d34a39bc7983181fa`, tree
`637d07ff262ab2546caeef6027a48a8710802873`:

```text
rtk pytest -q tests/test_adct_skill_hardening.py
Pytest: 2 passed, 3 failed
```

The two fixture-decision controls passed. The three expected static controls
failed because the base Author surfaces did not define high value as priority
rather than an admission filter or require attack of every feasible continuous
exception, and the base Candidate surfaces did not require durable exact-byte
readback before engineering acceptance.

## GREEN execution

After the minimal five-file skill/reference repair:

```text
rtk pytest -q tests/test_adct_skill_hardening.py
Pytest: 5 passed

rtk pytest -q tests/test_adct_skill_hardening.py \
  tests/test_adct_package_author_skill_v1.py \
  tests/test_adct_package_template.py \
  tests/test_adct_route_open_v1_template.py
Pytest: 57 passed

rtk proxy env PYTHONPATH=.:src pytest -q
139 passed
```

Two earlier full-suite invocations stopped during collection because the first
omitted `src` and the second omitted the repository root from `PYTHONPATH`.
Those were invocation-environment errors, not test failures; the corrected
full-suite command above passed.

A fresh-context pressure Reviewer was requested after GREEN, but no agent slot
was available. The two exact public-safe scenarios remain ready in this note
and the accompanying JSON fixtures for independent replay.
