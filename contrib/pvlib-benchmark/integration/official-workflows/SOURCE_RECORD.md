# pvlib official-example integration workflows

- Original: pvlib `0.15.2@8cc4e838…` only.
- Evidence class: official example replay.
- Candidate imports/calls: zero.

Executed workflows:

1. `PVLIB-WF-04`: identical PVWatts ModelChain inputs with SAPM versus Faiman
   temperature models; complete cell-temperature and AC-power arrays are
   checked for finiteness, nonnegativity and a nonzero model-dependent delta.
2. `PVLIB-WF-05`: De Soto operating parameters followed by Lambert-W
   single-diode IV curves; checks monotone current and the MPP identity.
3. `PVLIB-WF-08`: Golden, Colorado summer/winter clear-sky GHI-to-POA
   transposition; checks nonnegative irradiance and larger winter tilt gain.

The first successful original run freezes `expected.json`; every subsequent
run must match complete machine outputs. These are official-example regressions,
not strict paper reproductions and not AD performance results.

Fresh replay status: 3/3 PASS. `expected.json` and `fresh-output.json` are
byte-identical with SHA-256
`03de0b8b3b76c5ecafbfb0ef9e51d0850809191ca600362499306d6581db5106`.
