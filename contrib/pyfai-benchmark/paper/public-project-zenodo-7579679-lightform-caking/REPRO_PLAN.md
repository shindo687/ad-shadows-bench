# Original pyFAI reproduction plan: LightForm caking

## P0 public-project example

1. Verify the commit and every selected artifact against
   `inputs/SOURCE_MANIFEST.json`; assert the campaign's pinned original pyFAI.
2. Load `pixium_03150.tif`, the published mask and the geometry embedded in the
   author outputs/current PONI.  Record the small difference between the 2020
   and 2022 PONI files rather than silently choosing whichever agrees best.
3. Rebuild the 5000-bin 1D integration and 36 x 5000 2D cake using `full_csr`,
   solid-angle correction, polarization 0.99 and the documented azimuth order.
4. Compare complete arrays to `integrated.dat`, `integrated.edf` and
   `example_caked_spectrum.txt`; use hashes plus correlation/normalized RMSE
   because accumulation order and pyFAI version may differ.
5. Check intensity conservation over non-masked pixels, monotonic radial axes,
   azimuth coverage and finite non-empty bins.  Preserve wall time, peak RSS,
   exact commands and Candidate imports/calls `0/0`.

## P1 scientific sensitivities

Once the forward example passes, freeze:

- geometry JVP/VJP for distance, PONI, rotations, wavelength and pixel pitch;
- fixed-plan 1D/2D integration JVP/VJP for image and normalization;
- a profile-to-detector reconstruction loss;
- a disclosed downstream peak-position fit whose objective measures elastic
  strain, and/or a peak-intensity fit related to texture.

The downstream fit belongs under `derived/` unless the exact paper package and
its continuous-peak-fit/MTEX inputs are replayed.

## P2 strict Ti-6Al-4V paper subset

Start with `103840.zip` (~73 MB raw), `103852-calibration.zip` (~23 MB), the
small analysis configs and matching processed `103840.zip` (~3 MB).  Confirm
that a raw image, CeO2 PONI/mask and caked output share the same orientation and
processing metadata.  Only then create a strict-paper child case.

The 11.17 GB `103845.zip`/387-frame mapping is a remote scale case.  Do not fetch
or run it locally by default.  Record image count, detector shape, expected
storage, wall time and memory after a representative one-frame replay.

## Acceptance boundary

Project curves are the direct oracle for P0.  Paper anchors such as six sample
orientations, 90 azimuthal sections, approximate MAUD Rwp and beta texture
statistics must not be asserted against the example TIFF.  All rows remain
`complete_case=false` until original-only execution and reviewed tolerances are
available.
