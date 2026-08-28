# pvlib paper-case index

Last reviewed: 2026-08-27

The pre-search inventory found zero paper cases and zero complete cases. This
collection adds three direct-paper source packages and still has zero original
paper replays. `source_acquired` is not a completion state.

## Source acquired, original replay pending

| Case | Evidence | Scientific/AD task | Immediate local tier | Status |
|---|---|---|---|---|
| [`PVOD ModelChain sensitivity`](./paper/paper-811628998097371136-pvod-modelchain-sensitivity/SOURCE_RECORD.md) | paper OCR + MIT author code + public McClear subsets; full station CSV pending | six-parameter module calibration and weather-to-AC sensitivity against measured power | acquire S7 metadata and three paper date ranges, then one-day forward | source acquired; strict replay blocked on measured subset |
| [`in-field single-diode calibration`](./paper/doi-10.1109-PVSC40753.2019.8981330-infield-sde-calibration/SOURCE_RECORD.md) | paper explicitly points to pvlib implementation + frozen 0.15.2 source; exact paper curves not released | five-parameter I–V fitting, uncertainty and degradation monitoring | auditable SAM/CEC sweep; public-field data only as disclosed derived tier | source acquired; strict data blocked |
| [`17-city monthly tilt optimization`](./paper/doi-10.1016-j.renene.2025.125163-pvlib-tilt-optimization/SOURCE_RECORD.md) | final DOI + CC BY Zenodo preprint + final/preprint metrics | differentiate monthly AC energy with respect to tilt and weather/design inputs | freeze Reykjavík and Jakarta PVGIS TMY, then full `E(tilt)` curves | source acquired; weather/code/convention gaps |

## Paper case × original API matrix

| Paper case | Original API groups reached by the published workflow | Oracle currently frozen | Fresh original | Scale | Status |
|---|---|---|---|---|---|
| PVOD | `PVSystem`, `ModelChain.run_model`, Perez transposition, SAPM temperature, CEC single diode, inverter model | dataset counts, exact configuration, qualitative paper dates | none | 10 stations, 271,968 15-min records | source acquired |
| Jones–Hansen | `ivtools.sde.fit_sandia_simple`; single-diode reconstruction | module/condition counts and reported error envelopes | none | 512×25 simulated curves; 12 field modules, 100–140 points/curve | source acquired |
| Lin et al. | PVGIS weather → solar geometry/transposition → temperature/DC/AC energy over tilt | final and preprint ML/yield metrics, versioned separately | none | 17 cities × 12 months × 71 tilts; 67,287 final OOF samples | source acquired |

## Remaining boundaries

- No row has a runner, fresh output, frozen tolerance or resource metadata, so
  none closes a strict-paper gap.
- PVOD needs the smallest licensed S7 measured subset.
- The Jones–Hansen paper's exact field and SAM-selection arrays are not public;
  alternative public I–V data must remain a disclosed derived case.
- The tilt paper needs immutable PVGIS responses, author code or an explicit
  independent reconstruction, and resolution of azimuth/sweep ambiguities.
- Current Task scope supports the six De Soto parameter-to-energy map only.
  I–V fitting and orientation/weather derivatives are future scope gaps.
