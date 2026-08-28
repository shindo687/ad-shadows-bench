# pyFAI paper and public-project source index

This directory collects original-software evidence for continuous diffraction
workflows.  Source acquisition and original replay are separate states: no case
added by the 2026-08-27 collection pass is complete merely because the paper,
code, detector image, geometry, and published curves are present.

| Case | Evidence | Continuous scientific chain | Local source subset | Status |
|---|---|---|---:|---|
| `paper-doi-10-12693-aphyspola-148-303-pdsi` | strict paper + CC BY 4.0 data DOI | Pilatus pixels and correction fields -> pyFAI 1D profile -> Rwp/lattice and grain-size fit | about 26 MB plus paper | `source_acquired`; `complete_case=false` |
| `public-project-zenodo-7579679-lightform-caking` | public project linked to a peer-reviewed Ti-6Al-4V paper | detector geometry and pixels -> 1D integration/2D cake -> peak-intensity or strain/texture fit | about 6.9 MB | `source_acquired`; `complete_case=false` |
| `paper-817353561980534785-mx-ceria-translation-goniometer` | strict pyFAI calibration paper | seven CeO2 images -> shared translation geometry -> merged profile | pre-existing | not changed by this collection pass |
| `paper-814645240198594562-xpad-distortion` | strict pyFAI paper/example image | XPAD metrology and pixels -> corrected image | pre-existing | not changed by this collection pass |

The LightForm row is deliberately not labeled a strict reproduction.  The
frozen example is complete for the public project's documented caking example,
but it is not one of the paper's six production orientations or 387 mapping
frames.  The full paper-linked raw archive includes an 11.17 GB scan and is
recorded as a deferred scale source rather than downloaded implicitly.

Candidate source was not read.  Candidate imports/calls are outside this source
collection and remain `0/0` by construction.
