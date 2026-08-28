# pvlib official-example integration workflows

These are bounded, assertion-bearing transformations of three pvlib examples
at source commit `8cc4e838298734b46067e40f00bc24ddb653e5ec` and tree
`ae48415f1b371e61eb7c5b48e4aea611a9899b2b`. They are official-example
regressions, not byte-for-byte example copies, strict paper reproductions,
derivative references, or AD/Candidate performance results.

## Upstream bindings and transformations

### PVLIB-WF-04 — ModelChain temperature variants

- Upstream path: `docs/examples/system-models/plot_modelchain_model_variations.py`
- Git blob: `f6663119430facce9704f9d076a8ba0c30951f60`
- File SHA-256: `f4e7fb0a9167b16003a89b17021b1ca5813ca5bb28950527ee362df6b0cf33fc`
- Source URL: <https://github.com/pvlib/pvlib-python/blob/8cc4e838298734b46067e40f00bc24ddb653e5ec/docs/examples/system-models/plot_modelchain_model_variations.py>
- Transformation: retains the Tucson hourly clear-sky inputs, PVWatts
  system parameters, and SAPM/Faiman ModelChain branches; removes plotting;
  returns aggregate AC energy and maximum branch deltas; adds finite,
  nonnegative, and nonzero-model-effect assertions.

### PVLIB-WF-05 — single-diode IV curves

- Upstream path: `docs/examples/iv-modeling/plot_singlediode.py`
- Git blob: `69c0079a20e620e81f9919dc37a82d6e1e2bd1fd`
- File SHA-256: `ed8345c8d1773779b5f79cce50a0f8f9e9be16f3845f8b8fb8ee1ea9b3b34ec4`
- Source URL: <https://github.com/pvlib/pvlib-python/blob/8cc4e838298734b46067e40f00bc24ddb653e5ec/docs/examples/iv-modeling/plot_singlediode.py>
- Transformation: retains the six operating conditions, De Soto parameters,
  Lambert-W `singlediode` solve, and 100-point `i_from_v` curves; removes
  plotting and descriptive-only module fields; returns `i_sc`, `v_oc`, and
  `p_mp`; adds current-sign, monotonicity, and MPP identity assertions.

### PVLIB-WF-08 — GHI-to-POA transposition

- Upstream path: `docs/examples/irradiance-transposition/plot_ghi_transposition.py`
- Git blob: `5eeb27ca362ebb384d9c9c70a78af7ff770287ac`
- File SHA-256: `41533dbf824466e8b1e57f867ba909b5e524e1fac042834b35777561f525529f`
- Source URL: <https://github.com/pvlib/pvlib-python/blob/8cc4e838298734b46067e40f00bc24ddb653e5ec/docs/examples/irradiance-transposition/plot_ghi_transposition.py>
- Transformation: retains the Golden, Colorado location, 10-minute summer
  and winter days, 25-degree south-facing surface, clear-sky generation, and
  `get_total_irradiance` transposition; removes plotting; returns GHI/POA sums
  and ratios; adds nonnegative-irradiance and winter-gain assertions.

## Replay and comparison scope

The public replay lock pins the pvlib source archive and module hashes plus the
exact CPython 3.12/Linux x86_64 dependency artifacts. JSON strings, integers,
booleans, keys, shapes, and list lengths compare exactly. Each explicitly
listed floating case field compares as finite binary64 with a maximum distance
of 2 ULP. No unlisted float is accepted. This observed fresh-freeze allowance
is not a derivative tolerance and is never a Candidate acceptance tolerance.

Candidate imports/calls are zero. Fresh replay status for the historical
observation was 3/3 PASS. The tracked `expected.json` and
`fresh-output.json` are preserved observations; normal replay output is written
under the ignored environment directory and does not overwrite either file.

## License and attribution

The transformed workflows retain attribution to the pvlib python contributors,
PVLIB python Development Team, and Sandia National Laboratories under the
upstream BSD 3-Clause License. The complete retained notice and disclaimer are
in [`UPSTREAM_LICENSE.md`](UPSTREAM_LICENSE.md).
