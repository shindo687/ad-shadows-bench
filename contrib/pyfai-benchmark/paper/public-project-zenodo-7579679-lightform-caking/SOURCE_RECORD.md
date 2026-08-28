# LightForm pyFAI integration/caking for Ti-6Al-4V diffraction analysis

- Status: `source_acquired_public_project_replay_pending`
- Evidence class: `public_project_reproduction`
- `complete_case=false`
- Candidate imports/calls: `0/0`

## Project, paper anchor and data chain

- Public software DOI: `10.5281/zenodo.7579679`, version `v1.0.0`.
- Repository/tag: `LightForm-group/pyFAI-integration-caking`, commit
  `1270cb2ea52609a7a0e2069e8a8ab581f356d04c`.
- Project licence: MIT in the frozen repository.  Zenodo labels the deposited
  licence as `other-open`; the local `LICENSE` is the operative code text.
- Paper anchor: C. S. Daniel et al., *Application of a new method for accurate
  determination of alpha and beta texture in Ti-6Al-4V from synchrotron
  diffraction intensities*, Materials Characterization 199, 112769 (2023),
  DOI `10.1016/j.matchar.2023.112769`, CC BY 4.0.
- Paper-linked raw/results dataset: `10.5281/zenodo.7311323`, CC BY 4.0.

The CC BY article full text was inspected at the publisher/ResearchGate landing
pages, but neither endpoint exposed a stable direct PDF URL to the collector.
The DOI/Crossref record and paper-linked Zenodo metadata are frozen locally;
the missing local PDF is an explicit provenance gap, not silently replaced by
a search-engine copy.

The Zenodo project description explicitly says that the notebooks use pyFAI
and FabIO for calibration, azimuthal integration and caking.  Its README states
that integration supports bulk phase fractions and that caking supports elastic
lattice strain from azimuth-dependent peak shifts and texture from intensity
variation.  The paper describes the same research pipeline: CeO2 calibration,
full diffraction-ring intensity extraction, 21 alpha and 4 beta ring families,
and 90 azimuthal sections before texture fitting.

## Frozen executable public-project example

The selected example is a 1441 x 1440 Pixium TIFF with two PONI files, a fixed
mask, an author notebook/helper module, a 5000-point 1D curve, a 36 x 5000 2D
cake and a published 72-sector text product.  The subset is about 6.9 MB and is
complete for the documented example workflow.

The PONI fixes 296 micrometre pixels, 1.1938977458 m distance, wavelength
0.1393 Angstrom, beam center/rotations and polarization factor 0.99.  The
notebook explicitly calls pyFAI `integrate1d` and `integrate2d` using
`full_csr`; this is direct software-use evidence, not a citation-only match.
Exact hashes are in `inputs/SOURCE_MANIFEST.json`.

## Scientific task and AD relevance

The continuous chain is

`detector geometry + pixel intensities -> 1D profile / 2D cake -> peak intensity or position fit -> texture or elastic-strain objective`.

Continuous parameters suitable for a later neutral evaluation include PONI
geometry, wavelength, pixel pitch, intensity/normalization and peak
center/width/intensity blocks.  Outputs include the full 1D curve, full cake,
azimuth-dependent peak centers and texture/strain losses.  Fixed masks and bin
topology are workflow support, not standalone AD objectives.

Likely original public API groups are detector/geometry coordinate fields,
`AzimuthalIntegrator.integrate1d`, `integrate2d`, `calcfrom1d`, result rebinning
and renormalization.  This source record does not claim that derivatives or a
Candidate were executed.

## Strict-paper gap and practical scale boundary

The frozen TIFF is an example distributed with the software project; it is not
identified as one of the paper's six averaged sample orientations or 387
stage-scan frames.  Therefore the peer-reviewed article is a publication
anchor for the scientific workflow, not proof that this exact example image
produces the article's final texture values.

The linked production dataset exposes a ~23 MB CeO2 calibration archive, five
~72-73 MB sample archives, a 365 MB archive, processed curve archives, and an
11.17 GB spatial scan.  These identities are frozen in the local Zenodo
metadata, but bulk images were not downloaded implicitly.  A strict paper case
requires selecting matching raw/calibration/processed members and preserving
their exact orientation identity first.
