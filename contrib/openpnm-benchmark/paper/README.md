# OpenPNM paper and public-project source index

This directory contains AD-relevant source acquisitions for continuous
scientific maps involving OpenPNM.  Discovery and source acquisition are kept
separate from original-software execution.  No case below has been replayed in
this campaign, so every case remains `complete_case=false`.

| Case | Continuous scientific map | OpenPNM role | Evidence | Status |
|---|---|---|---|---|
| `paper-812541461558984708-rfb-electrode-fitting` | throat/conduit and transport parameters -> pressure drop, mass-transfer coefficient, polarization curve | direct Stokes, advection-diffusion, charge and reaction solves in the public fitting code | open paper plus public-project repository; exact paper/repository alignment is not yet proven | `source_acquired` |
| `paper-990795347192184834-ga-electrode-design` | fixed-topology pore diameters -> pumping/electrical power and fitness | direct OpenPNM 2.6 multiphysics forward model inside the genetic algorithm | strict open paper plus public code, networks, figures and full 1000-generation table | `source_acquired` |
| `doi-10.1039-d5dd00455a-differentiable-network-inversion` | pore diameters and throat aspect ratio -> MIP curve and anisotropic permeability | OpenPNM is the published validation oracle for the differentiable JAX solvers | strict open paper and Zenodo code; an OpenPNM-only inverse replay would be paper-seeded rather than strict | `source_acquired` |

The GA case is scoped to its continuous fixed-topology pore-diameter mutation.
Selection, crossover, pore merging/splitting, file I/O and plotting are not AD
targets.  The 2026 inverse case is similarly scoped to continuous geometry and
transport; the paper's discrete invasion order is only an oracle component.

See each `SOURCE_RECORD.md`, `REPRO_PLAN.md`, `manifest.json`, and
`published-values.json` for provenance, exact gaps, and future replay tiers.

