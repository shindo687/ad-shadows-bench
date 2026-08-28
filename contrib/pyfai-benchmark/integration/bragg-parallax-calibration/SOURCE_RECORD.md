# Source record: crystallographic and sensor calibration chain

- Status: host_replayed
- Evidence class: official API example replay with analytic cubic cell
- Official sources:
  - https://pyfai.readthedocs.io/en/stable/calibration.html
  - https://pyfai.readthedocs.io/en/stable/usage/tutorial/Detector/detector.html
- Scientific problem: convert a cubic cell to d-spacings and Bragg angles,
  evaluate resolution widths, and model thick-sensor parallax
- Continuous inputs: cell parameter, wavelength, profile coefficients, sensor
  thickness/absorption, incidence, and detector distance
- Outputs: volume, d-spacings, two-theta rings, FWHM, displacement/correction
- Oracles: reciprocal-metric formula, Bragg law, positivity, monotonicity
- Candidate imports/calls: 0/0

