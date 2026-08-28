# Pd-Si thin-film raw diffraction to fitted powder profile

- Status: `source_acquired_existing_replay_not_reviewed_for_promotion`
- Evidence class: `strict_paper_reproduction`
- `complete_case=false`
- Candidate imports/calls: `0/0`

## Publication and public data

- O. Liubchenko et al., *Ultrafast Pulsed Laser Annealing of
  Pd100-xSix Thin Films*, Acta Physica Polonica A 148(4), 303-312
  (2025).
- Paper DOI: `10.12693/APhysPolA.148.303`.
- Open article page:
  <https://appol.ifpan.edu.pl/index.php/appa/article/view/148_303>.
- Data DOI: `10.5281/zenodo.20798555`, CC BY 4.0.
- Data record: <https://zenodo.org/records/20798555>.

The Zenodo README explicitly names pyFAI (2023-series) for geometry
calibration and azimuthal integration and supplies the pyFAI PONI, integration
JSON, detector masks, raw Pilatus frames, 1D patterns, and downstream
BGMN/Profex fit products.  This is stronger than a paper that merely cites
pyFAI.

## Frozen minimal complete source subset

The publication archive is 208 MB in total.  The local subset keeps one
as-grown 20 nm pure-Pd frame (`DKF409`, scan 0), the exact geometry and masks,
the corresponding published and background-subtracted 1D profiles, and its
fit outputs.  It avoids retaining the full 192 MB raw archive while preserving
one end-to-end setup.

| Artifact | Scientific role | Size |
|---|---|---:|
| one PilatusCdTe2M HDF5 frame | continuous 2D intensity input | 2,458,229 B |
| `CeO2_PyFAI_calibration.poni` | distance, PONI, rotations, wavelength | 379 B |
| global and run-specific EDF masks | fixed support inside the workflow | 2 x 2,477,549 B |
| `Integration_JSON.json` | 5000-bin/full-histogram/polarization setup | 1,080 B |
| as-grown and background-subtracted `.dat` | published 5001-point curves | 223,835 B |
| `.dia`, `.lst`, `.xy` | BGMN/Profex observed/model curve and fit report | 210,626 B |

The three smaller Zenodo ZIP files are also retained so the calibration,
published profiles and fit outputs can be re-extracted and independently
checked.  Exact URLs, sizes, MD5 identities reported by Zenodo, local SHA-256
hashes, and internal-member hashes are in `inputs/SOURCE_MANIFEST.json`.

## Scientific task and continuous chain

The selected raw image is mapped through the published pyFAI geometry and
pixel corrections to a 1D two-theta profile.  That profile is then compared to
the archived BGMN/Profex observed/model curve whose fit reports Rwp, lattice
parameter and grain size.  The recognizable task is therefore

`detector intensity/corrections -> azimuthal integration -> fitted peak/profile parameters`,

not HDF5 I/O or mask handling.

Candidate-neutral continuous inputs include raw counts, solid-angle and
polarization fields, monitor normalization, profile intensities/model scale,
and later peak center/width blocks.  Useful scalar objectives include full
curve least squares or Rwp; useful outputs include the complete integrated
curve, lattice parameter, grain size and microstrain.

Likely original public API groups are `pyFAI.load`,
`AzimuthalIntegrator.integrate1d`, preprocessing corrections, and
`pyFAI.utils.mathutil.rwp`.  The corresponding task-facing evaluation families
are preprocessing JVP/VJP, fixed-plan 1D integration JVP/VJP, and profile metric
gradient/HVP.  This is a plan-level mapping, not a claim that AD was run.

## Published anchors and boundary

The paper/data report a Pilatus CdTe 2M detector, 0.168746 Angstrom wavelength,
about 0.28286 m distance, polarization factor 0.99 and solid-angle correction.
For this as-grown Pd fit, the archived report gives Rwp 6.78%, lattice parameter
0.389169 nm and grain size 15.34 nm.  Full anchors and units are frozen in
`expected/published-values.json`.

No scientific replay was launched during this collection task.  Existing
runner/fresh files, if present from another workflow, were not used to promote
this source record.  Completion requires a reviewed pinned-original run with
full curves, tolerances, invariants and resource metadata.
