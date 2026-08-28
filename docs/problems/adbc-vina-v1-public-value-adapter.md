# ADBC-VINA-V1-PUBLIC-VALUE-ADAPTER — public 28-entry compatibility gate

**Status:** `candidate_bound_compatibility_measured_correctness_blocked`
**Candidate isolation:** the case may import only the installed `vina_ad` root
package and must not import `vina_ad.core`, `vina_ad.maps`, or any other
implementation module. The adapter does not type PDBQT, choose interaction
edges, sample maps, reconstruct Host score components, or repair output.
**`branch_distance_from_graded_domain`:**
`blocked_before_graded_domain_missing_candidate_neutral_xs_typed_edge_fixture`
**`companion_classification`:** `helpful` — this compatibility gate preserves a
useful public value/efficiency corpus, but it is not itself a registration case.

## Scientific question and four-part provenance

Can the Engineering-accepted `vina-ad` v1 Candidate be invoked truthfully by
the candidate-neutral 28-entry AutoDock Vina research-v2 value corpus, and if
so which exact values can be compared with original AutoDock Vina 1.2.7?

The provenance tuple is:

- Candidate repository `vina-ad-package-v1`, commit
  `d50369f76db5060ba874ed7c0d3e3d991ecd6402`, tree
  `cf426a20736db596d7ce91f41000c62067016525`, package `vina-ad==0.1.2`;
- candidate-neutral collaborator repository `adct-vina-research-v2`, branch
  `ci/value-parity-v2`, commit
  `9faaf41f6bf036d1e9c5c11345f72ac76b0b9e27`, tree
  `64ec5fb8103ed9854fb2f6380ebd8720c641a7d6`; its efficiency suite began at
  `2f38365b9265cb66aeecc34084f5400c3278f37e`;
- original Host AutoDock Vina tag `v1.2.7`, commit
  `8eb40404f4f45608acb3b01427587ac049f27c1f`, tree
  `0652dd53597524a3f114d7b41d4356685bdd1203`;
- public DeepRMSD fixture repository commit
  `dc8531fe0b5a9b4032e22a7304f18caa16653e67`, tree
  `822dfcd4283d4dc8471d9629cf588cf8f8c2f6db`, DOI
  `10.1093/bib/bbac520`.

The DeepRMSD checkout has no observed top-level license in the frozen source
ledger. Its files are therefore external inputs and are not vendored here.
AutoDock Vina source used by the independent Host probe is Apache-2.0. The
Candidate is Apache-2.0. Numerical records retain source identities and hashes.

## Frozen 28-entry contract and compatibility rule

The collaborator contract contains:

- 24 Cartesian entries: Vina/Vinardo × current-score/local-scalar ×
  cache/explicit/loaded × absolute/left;
- two loaded-map active-cell entries;
- two explicit weight/unbound calibration entries.

Candidate applicability is decided only from its exact README, `AUDIT.md`,
`docs/support.md`, exported root-package names, and artifact behavior. An entry
is runnable only when the Candidate exposes the same value product and the
candidate-neutral fixture supplies every discrete input required by that
public call. Scientific values may not be synthesized in the adapter.

The frozen mapping is:

- cache, loaded-map, and active-cell entries are unsupported because v1 defers
  map generation/interpolation and does not export a public map API;
- explicit current-score entries are incompatible because the corpus requires
  an eight-component Host product while v1 exposes a scalar and optional six
  direct-pair features;
- explicit weight/unbound entries are incompatible because the corpus uses
  seven/eight parameters and an eight-component Host product while v1 exposes
  six pair weights plus separate torsional normalization and no unbound term;
- the four Vina/Vinardo × explicit local-scalar × absolute/left identifiers are
  scientifically related to the public flat-edge scalar call, but the existing
  fixture supplies ordinary PDBQT, not the explicit XS types and interaction
  edges v1 requires. The adapter must not infer those discrete inputs.

Thus the initial run must cover all 28 identifiers but cannot issue
`public_correctness_pass`: 24 are `not_applicable_public_surface` and four are
`applicable_blocked_missing_public_fixture`. A future independent Host exporter
may close the four-entry input gap; Candidate code and this frozen result must
not be rewritten to pretend the gap was absent.

## Candidate call and correctness authority

When an independently produced typed flat-edge fixture is supplied, the thin
adapter constructs `vina_ad.PairSystem` and calls
`vina_ad.score_pair_system`. It may use `vina_ad.score_and_grad` around that
public call for derivative utility. It serializes concrete arrays and scalars
only. Original AutoDock Vina remains the value authority; Candidate output is
never ground truth.

Correctness requires every applicable identifier to be value-checked against
the frozen Host record within a predeclared tolerance derived from the Host
table approximation and independent reruns. No timing or utility result may be
produced until the correctness receipt says `public_correctness_pass=true`.

## Frozen no-AD comparator and four utility families

The no-AD comparator is central finite difference using original AutoDock Vina
for the same value product. It is not finite difference of the Candidate.
Sihan's four utility families are preserved as:

1. local pose gradient;
2. explicit scoring-weight gradient;
3. loaded-map active-cell VJP feasibility;
4. 150-step value/gradient workflow throughput.

The initial compatibility result blocks all four: families 1 and 4 lack the
typed pose/torsion fixture and an accepted same-product correctness run; family
2 also differs in parameter/product semantics; family 3 is outside the public
v1 map surface. A utility dispatch must fail closed at its correctness gate.

## Formal timing/scaling dispatch

The formal dispatch targets quiet DSW3 only. It records two quiet resource
observations at least 15 seconds apart, rejects unrelated processes at or above
4 GiB RSS and swap-write activity, pins numerical thread variables to one,
performs warmup separately, retains at least five raw paired samples per arm and
scale, and records value/gradient accuracy, peak RSS, machine identity, exact
environment, artifact hash, and input hashes. It must run the Candidate AD arm
and original-Host central-FD arm on the same scientific product and scale.

Local execution on a loaded host is feasibility only. It must not be written as
formal timing, acceleration, scaling, or memory evidence.

## Nonclaims

This case does not approve or accept the Candidate, access Examiner/custody
material, register or release a package, validate docking accuracy, or claim
support for maps, cache scoring, AD4, stochastic docking, topology inference,
or the entire 28-entry predecessor surface. An MR or green CI is not acceptance.
