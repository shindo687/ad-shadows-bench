# pyFAI AD-relevant paper-case plan

## Priority matrix

| Priority | Scientific task | Continuous inputs | Continuous outputs/objectives | Evidence boundary |
|---|---|---|---|---|
| P0 | Pd-Si raw frame to fitted powder profile | raw intensity, solid-angle/polarization fields, normalization, fit intensities and scale | corrected pixels, 5001-point profile, Rwp, lattice/grain/strain parameters | strict paper/data source acquired |
| P0 | Detector calibration and translated multi-geometry merge | shared geometry and per-image intensities | ring residuals, calibration loss, geometry, merged profile | existing strict paper case |
| P1 | LightForm 1D integration and 36-sector caking | regular detector geometry, raw intensity, polarization and normalization | 1D curve, 2D cake, peak positions/intensities, strain or texture loss | public-project example; strict Ti-6Al-4V production subset deferred |
| P1 | XPAD spatial correction | raw intensity under a frozen metrology map | corrected image and downstream image loss | existing strict paper case |

## Paper/public-project x original API evidence matrix

| Case | Direct original API groups in the source workflow | Planned oracle | Status |
|---|---|---|---|
| Pd-Si profile/fit | `pyFAI.load`, preprocessing corrections, `AzimuthalIntegrator.integrate1d`, `pyFAI.utils.mathutil.rwp` | full 5001-point curve, archived observed/model fit, Rwp and fit anchors | source acquired |
| LightForm caking | `pyFAI.load`, `AzimuthalIntegrator.integrate1d`, `integrate2d`; geometry is read from PONI | full 5000-point curve, 36 x 5000 cake and 72-sector product | public-project source acquired |
| CeO2 translation calibration | `GeometryTransformation`, `GoniometerRefinement`, per-image `GeometryRefinement`, `MultiGeometry.integrate1d` | ring residuals, objective, six shared parameters, 10000-bin merge | pre-existing strict case |
| XPAD distortion | `Xpad_flat`, `Distortion.correct`, fixed CSR redistribution | corrected full image, sum and shape | pre-existing strict case |

`calcfrom1d`, regular-detector geometry-coordinate derivatives and downstream
peak sensitivities are derived extensions for the LightForm example unless
their exact call is demonstrated in the frozen author notebook.  They are not
promoted to direct paper evidence by this matrix.

## Why these are AD cases

The target is not file reading, masking, or plotting.  In each row a continuous
physical quantity changes a continuous scientific observable:

- geometry parameters move pixel coordinates and therefore calibration
  residuals and integrated peak positions;
- detector intensities and correction fields change full 1D/2D profiles;
- fitted profile intensities, scale, and peak parameters change Rwp, lattice
  parameter, grain size, microstrain, elastic strain, or texture objectives.

Masks, bin membership, detector topology, and selected peak families remain
fixed during a derivative evaluation.  Their execution can be recorded as
transitive workflow evidence but they are not standalone AD cases.

## Later original-only order

1. Rebuild the Pd-Si 5001-bin profile from the one frozen HDF5 frame, PONI and
   masks; compare the full curve and the archived BGMN/Profex profile.
2. Rebuild the LightForm 5000-bin profile and 36 x 5000 cake from the one public
   TIFF and its PONI; keep it classified as a public-project replay.
3. Only after both small cases pass, decide whether to fetch the Ti-6Al-4V
   `103840.zip` (~73 MB), CeO2 calibration (~23 MB), and processed outputs, or
   queue the 11.17 GB `103845.zip` mapping scan on remote storage.
4. Candidate correctness/performance and AD timing belong to a later unified
   campaign.  This plan does not prescribe or inspect a Candidate implementation.

## Candidate-neutral scale axes

- detector pixels: cropped ROI -> one 1441 x 1440 or 1679 x 1475 frame -> image
  stack;
- radial bins: 512 -> 5000/5001 -> 10000;
- azimuthal sectors: 1 -> 36 -> 72/90;
- geometry parameters: fixed geometry -> 6 PONI variables plus wavelength and
  pixel size -> shared multi-image geometry;
- fit parameters: profile scale -> peak center/width/intensity blocks -> phase
  or texture parameters over many frames.

All source-only rows remain `complete_case=false` until a pinned original run,
full output oracle, tolerances, invariants, wall time, peak RSS, and run metadata
are reviewed together.
