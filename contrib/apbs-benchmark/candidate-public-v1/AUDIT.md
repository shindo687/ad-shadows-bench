# APBS AD Candidate audit — ADBC-APBS-01

Status: `scope_frozen_candidate_compatible_surrogate`  
Audit commit: recorded in the release handoff after implementation; this file
is not an APBS package acceptance record.

## Host and route

- Host target: APBS 3.4.1 (Ubuntu package `3.4.1-5.1ubuntu2`), with the
  official HCA–acetazolamide workflow under
  `paper/APBS-AD-04-hca-binding-energy/`.
- The pinned APBS executable is not present in the repository checkout or on
  the ECS benchmark images used for this task.  Existing host runners remain
  original-only and report Candidate imports/calls `0/0`.
- No public APBS Python/AD extension was located in the declared repository
  roots.  The only executable, honest route is therefore a disclosed
  APBS-compatible surrogate over the existing PQR data.

## Active search and reuse decision

The APBS collection README and `SOURCE_CANDIDATES.json` were reviewed for
continuous scientific products.  The official HCA case exposes a scalar
binding-energy objective and continuous dielectric, ionic-strength and charge
parameters.  No reusable APBS assembly, adjoint, force, or Python extension is
available in this checkout.  The candidate consequently reuses the Host PQR
inputs and workflow semantics but does **not** reimplement or claim the APBS
Poisson–Boltzmann grid solve.

The selected model is the explicit Debye–Hückel pair-energy surrogate in
`docs/problems/adbc-apbs-01.md`.  This loses APBS molecular-surface and grid
semantics and cannot establish package-level APBS support; those are recorded
nonclaims rather than hidden implementation gaps.

## Included public surface

One method is frozen:

`screened_binding_energy_value_and_gradient(state, epsilon, ionic_strength,
charge_scale) -> (float, float[3])`

The implementation is `adapters/candidates/apbs_ad_screened_binding.py`, and
the candidate-neutral protocol is
`adapters/capabilities_apbs_binding.py`.  The differentiation coordinate is
exactly `(epsilon, ionic_strength, charge_scale)` in that order.

## Risks and boundaries

- The surrogate has no APBS grid, dielectric boundary, nonlinear PB, surface,
  force, DX, or APBSmem behavior.
- `epsilon > 0`, `ionic_strength > 0`, finite charge scale, and noncoincident
  atom coordinates are required; the runner checks fail-closed behavior.
- Performance claims are intentionally absent.  Remote correctness runs use
  Python 3.6.8 and NumPy 1.19.5 and are reported as reproducibility evidence,
  not a general APBS benchmark.

## Scope decision

The scope is frozen only for this one surrogate capability.  Any future APBS
runtime or public AD package must create a successor audit and invalidate this
identity before adding package-level rows.

