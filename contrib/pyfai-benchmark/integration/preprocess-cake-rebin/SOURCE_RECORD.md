# Source record: correction, cake integration, and rebin

- Status: host_replayed
- Evidence class: official API example replay with analytic synthetic image
- Official source: https://pyfai.readthedocs.io/en/stable/api/pyFAI.html
- Scientific problem: correct raw detector values, create a 2D reciprocal-space
  cake, then rebin it to a 1D powder profile
- Continuous inputs: raw/dark/flat/solid-angle/polarization/absorption arrays
  and normalization
- Outputs: corrected image, 2D cake, rebinned and directly integrated profiles
- Oracles: independent correction quotient and rebin/direct parity
- Candidate imports/calls: 0/0

