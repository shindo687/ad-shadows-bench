# OpenPNM original-software test collection

- Original package: OpenPNM 3.6.4 (PyPI release 2026-07-21)
- Task repo: none visible; collection proceeds from the original software
- Author-reported host: CPython 3.12.8; installed size about 1.7 GiB
- Replay status: author-stored, **NOT independently replayed** from a committed
  exact dependency environment
- Candidate imports/calls: zero

The author-stored first-pass outputs report PASS for:

- Fickian diffusion
- Stokes flow
- Ohmic conduction
- Fourier conduction
- physically parameterized water permeability

The author record reports that the deterministic `6 x 5 x 4` cases finish in
about 1.8 s with peak RSS about 367 MiB, that the unit-conductance cases
reproduce the analytic six-plane profile `[1, .8, .6, .4, .2, 0]` and inlet
rate `4`, and that the physical case gives Darcy permeability
`5.504974905059402e-13 m^2`.

The committed original API inventory lists 339 public APIs, of which 269 public
algorithm/solver/integrator/model APIs form the numerical denominator and 70
discrete topology/support APIs are excluded. The author-stored coverage ledger
reports 209/269 (77.70%): 156 direct and 53 transitive. Those coverage numbers
have **NOT been independently regenerated** from an exact declared environment.
The author-stored ledger attributes its paper-derived increment to fourteen
sources spanning transient transport, drainage, invasion percolation,
reaction/electrochemistry, thermal transport, mixed and Taylor-Aris diffusion,
Purcell/sinusoidal menisci, gas/liquid properties, binary mixtures, topology
audits and stochastic/shape-sensitive geometry ensembles. It does not count
bundled tests in the increment and reports paper-derived cases for 43 of the 59
APIs classified as direct AD candidates.

Three continuous inverse/design sources are now frozen under `paper/`: an RFB
experimental fitting repository, a porous-electrode genetic-design paper with
public first/final networks and a full 1000-generation table, and a 2026
MIP/permeability network-inversion paper whose public code uses OpenPNM as the
validation oracle. These are source acquisitions only. They do not change the
author-stored 209/269 coverage count, and all remain `complete_case=false`
until an original-only replay in a declared exact environment produces passing
fresh outputs and resource metadata.
