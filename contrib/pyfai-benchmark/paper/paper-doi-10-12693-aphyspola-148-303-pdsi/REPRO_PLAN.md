# Original pyFAI reproduction plan: Pd-Si profile and fit

## Local correctness tier

1. Verify every file against `inputs/SOURCE_MANIFEST.json` and assert the
   pinned original pyFAI identity before importing pyFAI.
2. Read the one selected Pilatus frame, PONI and two published masks.  Treat
   mask topology and radial-bin membership as fixed.
3. Recreate the published corrections: solid angle on, polarization factor
   0.99, no dark/flat, `2th_deg`, and the published radial grid.  Investigate
   the apparent JSON/profile count difference (5000 versus 5001 points) before
   freezing any range convention.
4. Run original `integrate1d` with the published full-histogram route and a
   fixed CSR route.  Preserve complete radial/intensity arrays, sums, hashes,
   non-empty-bin counts and physical range checks.
5. Compare against the archived `.dat` curve with correlation, normalized
   RMSE and pyFAI Rwp; do not claim exact equality if the archive used a
   different 2023 pyFAI build or unstated radial-edge convention.
6. Load the archived `.dia/.xy/.lst` fit, preserve the complete observed/model
   curve, and independently recompute Rwp.  Published lattice/grain values are
   anchors, not outputs of pyFAI itself.

## Continuous sensitivity tier

After the forward replay passes, freeze one full-profile cotangent and test:

- fixed-plan JVP/VJP with respect to detector intensities and normalization;
- correction-field sensitivities for polarization and solid angle;
- Rwp gradient/HVP with respect to observed/model intensity and scale;
- a disclosed derived fit in `derived/peak-parameter-sensitivity/` for peak
  center/width -> lattice, grain-size or microstrain sensitivity.

The derived peak fit must not be relabeled as a published BGMN replay unless
the original BGMN parameter files and optimizer route are fully recovered.

## Scale and acceptance planning

- local: one 1679 x 1475 frame and 5001-point curve;
- medium: all scan positions for one composition;
- large/deferred: complete five-composition 192 MB raw archive and spatial
  fluence series.

Tolerances will be set only after original-version drift is quantified.  The
oracle must include the full curve as well as Rwp, lattice and grain anchors.
Candidate imports/calls must remain `0/0` during original replay.
