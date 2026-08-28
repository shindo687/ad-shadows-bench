# Paper-derived source record

These are LKM-selected scientific workflows, not OpenPNM's bundled tests.

- `paper:812643038491836417`, DOI `10.1016/j.cageo.2020.104505`:
  coupled charged-species transport, flow, and charge conservation.
- `paper:812710520472731648`, DOI `10.1016/j.jconhyd.2019.103578`:
  pore-network dispersion and advection-diffusion models.
- `paper:812755568333684736`, DOI `10.1016/j.petrol.2019.106253`:
  validation on a one-dimensional 10-pore advective-diffusive network.
- `paper:811169541919866880`, DOI `10.1002/fuce.201500168`:
  compressed fuel-cell components using network geometry, invasion
  percolation, Stokes flow, and diffusion.
- `paper:841100936381202432`, DOI `10.1016/j.ces.2023.118577`:
  advection-diffusion-reaction in porous catalyst structures.
- `paper:814591640948703234`, DOI `10.1149/06917.0121ecst`: thermal and
  mass transport in high-resolution fuel-cell microporous layers.
- `paper:813115876298457088`, DOI `10.1016/j.cej.2017.07.139`: combined
  bulk/Knudsen reaction-diffusion in hierarchical porous particles.
- `paper:812541461558984708`, DOI `10.1149/1945-7111/ac5e46`: redox-flow
  battery electrodes coupling Hagen-Poiseuille flow, advection-diffusion,
  Butler-Volmer reaction and electrical conduction. Associated repository:
  `Van-der-Heijden-Lab/PNM-RFB-Electrode@0ebf21762963ef0a5cd84b8066a198ab54f9dd9c`.
- `paper:814508946856345601`, DOI `10.1016/j.electacta.2016.06.121`:
  Purcell-toroid throat sizing and phosphoric-acid invasion percolation.
- `paper:812808405046525953`, DOI `10.1016/j.petrol.2019.01.081`:
  pressure/temperature-dependent methane and water phases over 21.9--51.9 MPa
  and 15.6--61.8 C.
- `paper:811961078371057664`, DOI `10.1016/j.advwatres.2021.104014`:
  reactive mineral dissolution with pore merging, including a 3-D
  Gabriel-tessellated network and explicit topology/conductance bookkeeping.
- `paper:812451699359744001`, DOI `10.1016/j.jhydrol.2021.126427`:
  evaporation and salt crystallization in angular quartz sand versus round
  glass beads, with CT-derived permeability/diffusion/retention changes.
- `paper:812596822282338305`, DOI `10.1149/1945-7111/ab9d61`:
  patterned-wettability gas-diffusion layers using sinusoidal throat profiles,
  capillary invasion and relative gas diffusivity.
- `paper:1277121221477007366`, DOI `10.1016/j.ijggc.2026.104716`:
  CO2 storage and methane recovery in heterogeneous deep-shale pore networks.
  LKM currently provides paper metadata/abstract but no structured graph, so
  this case is a paper-condition binary-mixture reconstruction rather than a
  strict paper-value reproduction.

The author record states that the numerical values were generated only by
unmodified OpenPNM 3.6.4 and that no candidate was imported. The committed
snapshots are author-stored and have **NOT been independently replayed** from a
declared exact dependency environment; they are not independent verification.

The methane Henry-law lookup was checked separately and is not used as positive
ground truth: the OpenPNM 3.6.4 chemical-data path raises `ValueError` for a
malformed Unicode exponent (`1.84936E–02`) in the CH4 constant. This boundary is
recorded rather than silently treating the API as covered.

The Eastern Mediterranean paper reports 20 stochastic realizations per
pore/throat-size case. The local resource-bounded ensemble uses four public
distribution families on a smaller network; it preserves the stochastic
size-to-flow workflow but does not claim strict reproduction of the paper's
full 20-realization tables.

The direct-AD geometry matrix combines only geometry assumptions already
present in the selected papers: 2-D stick-and-ball transport, round and angular
grains, non-circular throat shape factors, thin porous layers, and conserved
surface/volume bookkeeping during dissolution. It is a sensitivity matrix over
those paper-supported idealizations, not a claim that one paper used every
OpenPNM function name.

The sparse-solver comparison is seeded by the charged-species/Nernst-Planck
paper (`paper:812643038491836417`), which solves coupled sparse systems on
roughly 10^4-pore networks and explicitly controls solver choice in its PNM/FEM
comparison. The local 2000-pore fixture compares the current Pardiso, PyAMG and
SciPy-CG APIs against SciPy direct solve. PETSc is not counted because
`petsc4py` is absent.
