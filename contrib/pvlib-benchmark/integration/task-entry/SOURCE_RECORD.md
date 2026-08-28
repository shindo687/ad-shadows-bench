# pvlib Task entry and workflow ground truth

- Evidence class: Task workflow seed plus synthetic degradation-state variant.
- Task: `ADCT-PVLIB-RESEARCH-V1`, commit `75dc776…`.
- Original software: pvlib `0.15.2@8cc4e838…`.
- Required entry: `desoto_mpp_pvwatts_ac_energy`.
- Products: value, full finite-difference gradient and directional JVP.
- Workflows: energy-yield sensitivity, directional sensitivity and degradation
  state energy impact.
- Candidate imports/calls: zero.

The test reads the public Tucson operating fixture, recomputes the complete
De Soto → Newton MPP → PVWatts inverter → weighted AC-energy chain with the
pinned original package, checks MPP stationarity and open-domain invariants,
and constructs original-only five-point derivative ladders. The degradation
case perturbs four physical module parameters while preserving the same frozen
weather/operating input.

The timing record is a no-AD central-finite-difference workload baseline. It is
not an achieved AD speedup.

The first compatibility run used the exact pvlib source with newer
NumPy/pandas/SciPy because the observed-version wheel download stalled. Its
fresh energy differs from the Task-author receipt by `1.9963e-8 Wh` on a
`6982.87 Wh` result (relative `2.86e-12`). The explicit value tolerance is
therefore `5e-8 Wh`; this dependency-level drift is scientifically negligible
and is not reused as a derivative tolerance.
