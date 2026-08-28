# pyFAI API coverage

These counts are stored source-collection metadata. The runner directories
that produced the API-wide counts are not included in this branch, so MR !38
does not independently reproduce or promote them as current qualification
evidence. The Candidate-bound result uses its own bounded support-row ledger.

## Primary metric: original public numerical APIs

- reconciled public callable surface: 603
- continuous numerical API denominator: 251
- excluded I/O/configuration/plotting/metadata/discrete APIs: 352
- direct: 190/251
- transitive-only: 26/251
- comprehensive union: 216/251 (86.06%)
- uncovered: 35

The denominator reconciles every Sphinx/runtime public callable in the 17
relevant numerical modules with the complete 37-family Task audit. Public
access paths are canonicalized; unrelated import aliases do not multiply the
same API implementation.

## Required AD APIs

- direct: 35/35
- transitive-only: 0/35
- comprehensive union: 35/35 (100.00%)
- uncovered: none

Required-API coverage is a separate secondary gate and does not replace the
primary original-software metric.

## Task representative callable seed

- denominator: 73
- previous comprehensive coverage: 68/73 (93.15%)
- machine ledger: `TASK_REPRESENTATIVE_API_COVERAGE.json`

## Uncovered original numerical APIs

- `pyFAI.average.ImageReductionFilter.add_image`
- `pyFAI.average.ImageReductionFilter.get_result`
- `pyFAI.average.remove_saturated_pixel`
- `pyFAI.containers.SeparateResult.amorphous`
- `pyFAI.containers.SeparateResult.bragg`
- `pyFAI.containers.SeparateResult.polarization_factor`
- `pyFAI.containers.SeparateResult.sigma`
- `pyFAI.containers.SparseFrame.background_avg`
- `pyFAI.containers.SparseFrame.background_std`
- `pyFAI.containers.SparseFrame.noise`
- `pyFAI.containers.SparseFrame.radius`
- `pyFAI.detectors.Cirpad.calc_cartesian_positions`
- `pyFAI.detectors.Xpad_flat.calc_pixels_edges`
- `pyFAI.distortion.Quad.calc_area_vectorial`
- `pyFAI.geometryRefinement.GeometryRefinement.chi2`
- `pyFAI.geometryRefinement.GeometryRefinement.chi2_wavelength`
- `pyFAI.geometryRefinement.GeometryRefinement.confidence`
- `pyFAI.geometryRefinement.GeometryRefinement.refine1`
- `pyFAI.geometryRefinement.GeometryRefinement.refine2_wavelength`
- `pyFAI.geometryRefinement.GeometryRefinement.residu1_wavelength`
- `pyFAI.geometryRefinement.GeometryRefinement.residu2_wavelength`
- `pyFAI.geometryRefinement.GeometryRefinement.residu2_wavelength_weighted`
- `pyFAI.geometryRefinement.GeometryRefinement.residu2_weighted`
- `pyFAI.goniometer.GoniometerRefinement.calc_param3`
- `pyFAI.goniometer.GoniometerRefinement.chi2`
- `pyFAI.goniometer.GoniometerRefinement.refine2`
- `pyFAI.goniometer.GoniometerRefinement.refine3`
- `pyFAI.goniometer.GoniometerRefinement.residu2`
- `pyFAI.goniometer.GoniometerRefinement.residu3`
- `pyFAI.goniometer.GoniometerRefinement.wavelength`
- `pyFAI.goniometer.SingleGeometry.wavelength`
- `pyFAI.multi_geometry.MultiGeometryFiber.integrate2d_fiber`
- `pyFAI.multi_geometry.MultiGeometryFiber.integrate_fiber`
- `pyFAI.opencl.azim_csr`
- `pyFAI.opencl.preproc`

The uncovered set includes fixed-version defects, unavailable OpenCL routes,
optional/unmaterialized result fields, unclosed goniometer multi-image cases,
and deprecated numerical aliases not reached by a passing case. Exact names
remain machine-readable rather than being removed from the denominator.
