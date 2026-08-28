# Frozen Public Correctness Pool

This pool was generated before any Candidate checkout or byte inspection. It is bound to the exact Problem and Host identities in `pool_manifest.json`.

Cases cover geometry/calibration, reciprocal-space conversion, solid-angle and polarization corrections, dark/flat/mask preprocessing, 1D and 2D integration, selected-band `I(chi)`, composed geometry-to-intensity integration, and invalid input boundaries.

Expected values are either independent NumPy closed forms or pinned-Host replay products; each case records provenance and tolerances in `cases.json`. Host replay is paired with an independent identity wherever the numerical semantics admit one.

The pool contains no Candidate-derived values, APIs, or discovery pointers. `cases.json` SHA-256: `4e8bda7d7fa1b6d81af6f411ae0ade9fb5b6842f26d38b6f4d528e7ee9a077b6`.
