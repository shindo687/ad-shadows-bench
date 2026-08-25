# Vina v2 orchestrator pressure replay — 2026-08-25

This is a public, read-only migration replay against exact remote refs. It does
not revise or invalidate the already issued Vina v2 Task, rerun Engineering
Review, inspect private Examiner material, or claim calibration readiness.

## Exact remote observations

- Task `adct-vina-research-v2`: `master` and tag
  `task-ready-v2-20260824` both resolve to
  `fa1e473f86dd0d17f6cdb5c40feaebdcef186bc4`, tree
  `3503e0171ef0663b9118371c2ddedfadb02547c7`; issuance ref
  `issuance/b07-20260824` resolves to `b8f43d7…`.
- The Task has no `release/current` ref and its issued tree predates the
  issuer-owned external lifecycle-authority contract. Existing issuance remains
  historical authority; the new lifecycle contract applies before reissue or a
  default-ref upgrade, not retroactively.
- Candidate `vina-ad-v2-bootstrap`: `main=02afb263…`, tree `8ed04ab6…`;
  Engineering Review `f326fd31…` exists. `ROUTE_DECLARATION.json` and
  `CANDIDATE_DELIVERY.json` are present, but no wheel, sdist, immutable artifact
  branch, or fresh remote artifact-readback receipt exists.
- MatrixHarness contains legacy Vina v0 Examiner design documents, but no Vina
  v2 public-safe Builder skeleton bound to `fa1e473…`. This replay does not infer
  anything about private custody state from those documents.

## Contract result

- Preserve the exact issued Task and historical Engineering Review.
- Before reissue/default-ref migration, close the v1.1 lifecycle portability
  contract against the same protected science.
- Candidate pipeline remains `artifact_provisioning_pending` under the new
  durable-byte gate; an additive locator/readback receipt can close it without
  changing Candidate identity.
- Examiner remains `public_skeleton_pending` and `calibration_ready=false` on
  public evidence.

Therefore Vina v2 is not yet a scale-ready end-to-end replay under the new
shared contracts, while its existing Task and Candidate evidence remain intact.
