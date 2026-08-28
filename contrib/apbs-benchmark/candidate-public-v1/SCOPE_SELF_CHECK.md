# APBS scope self-check (advisory)

Reviewer role: fresh-path static review of the exact files listed below.  This
is an advisory Solver artifact; it does not approve an implementation MR or
grant registration.

## Checked files

- `docs/problems/adbc-apbs-01.md`
- `adapters/capabilities_apbs_binding.py`
- `adapters/candidates/apbs_ad_screened_binding.py`
- `tools/run_adbc_apbs_01.py`
- `SLICE.md`

## Findings

- `PASS`: the product contract identifies the APBS 3.4.1 Host, PQR workflow,
  parameter coordinate, output shape and the surrogate nonclaim.
- `PASS`: adapter boundary carries only NumPy arrays/scalars and does not import
  APBS internals or a private AD package.
- `PASS`: the selected slice includes value, derivative and independent FD
  verification, with scale and route risks recorded.
- `PASS`: oracle and FD are independent of Candidate execution; remote receipt
  records zero candidate calls in those arms.
- `PASS`: boundary controls and missing-runtime status are explicit; APBS
  package-level support is not inferred.

Disposition: `ADVISORY_PASS_WITH_SURROGATE_NONCLAIMS`.

