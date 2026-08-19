# C-6b reviewed relation manifest independent review

Review role: independent adversarial reviewer; not the author of the C-6b
manifest.

Review date: 2026-08-19

Exact author commit reviewed:
`d87a18eecf0f8bc7b30009cb40ba69192512e83a`

Author parent:
`d09e770f8498099b2f40a9dd6f797d4cb9153086`

Author artifact SHA-256:
`1e3db4eef503b3f8c9564ca1e240f6c2bbcc39ae088ba84095d34a91162924d4`

## Initial verdict

`independent_review/must_fix`

The 54-row projection is mechanically well formed, preserves C-4 order, keeps
all 15 non-null C-4 `new_entry` rows as `proposed_new_entry`, creates no `exact`
row, and resolves every stated inventory and adapter locator to the stated slug.
It nevertheless overstates nine FiPy slug relations and contains two inaccurate
BoltzTraP2 remainder rationales. The minimal corrections below are required
before this reviewer can pass the manifest.

## Must-fix findings

### MF-1 — FiPy inventory evidence does not close C-4 to the concrete solver slugs

The following five rows must change from `component` to `unmatched`, with empty
slug lists and without the `FINV`/`AD` locators:

- `fipy.inverse_parameter_estimation`
- `fipy.reaction_diffusion_advection`
- `fipy.bc_hard_constraint_validation`
- `fipy.phase_field_solidification`
- `fipy.electrochemical_transport`

The same evidence defect requires removal of the listed existing slug and its
`FINV`/`AD` locators from these four proposal rows; their
`proposed_new_entry` status remains unchanged:

- `fipy.pinn_reference_pipeline`
- `fipy.hybrid_unet_timestepping`
- `fipy.surrogate_model_training_data`
- `fipy.sensitivity_analysis_pde`

The exact FiPy inventory objects at `s3_batch.selected[13:15]` contain only
`entry`, `family`, and `tier`; unlike the QuSpin and BoltzTraP2 records they do
not bind a native `host_callable`, and unlike the pymatgen records they do not
bind an exact native locator or entry-level implementation status. C-4 uses the
generic steps `solve`, `DiffusionTerm`, or `coupled solve`; it never names
`solve_linear_diffusion` or `sweep_nonlinear_diffusion`. The public adapters do
literally load those two slugs, but that proves only the right-hand public route.
Using the slug names or their `iterative_solve` family to manufacture the
missing C-4-to-entry edge would violate the manifest's own no-name-similarity and
no-shared-mathematical-family rule.

After this correction the FiPy summary is `0 component / 4 proposed / 6
unmatched`; the total is `0 exact / 9 component / 15 proposed / 30 unmatched`.

### MF-2 — the cited BLT2 public route does expose conductivity

For `boltztrap2.dft_to_thermoelectric_fom`, the rationale says conductivity is
absent. The cited `Blt2AdScatteringFitAdapter` computes and returns `log_sigma`
alongside Seebeck. The corrected rationale should distinguish package entries
from adapter-side glue: the listed entries cover band quantities and Seebeck;
conductivity is assembled only by adapter-side quadrature/glue and is not one of
the listed package entries; parsing, electronic thermal conductivity, and the
assembled figure of merit remain absent.

### MF-3 — the cited BLT2 public route already iterates over temperatures

For `boltztrap2.temperature_sweep_transport`, the rationale says the
multi-temperature sweep controller is absent. The cited
`Blt2AdScatteringFitAdapter.prepare(..., temperatures, ...)` iterates over
`Tr` and exposes an `(nT, nmu)` product shape. The corrected rationale should
say that the route covers its Fermi-kernel, Seebeck, and adapter-assembled
log-conductivity components on a supplied temperature grid, while BT2
interpolation, thermal conductivity, and the complete C-4 capability remain
uncovered.

## Independent reconstruction

### Input identities

Fresh SHA-256 checks reproduced the author values for C-4, C-6a, and all five
inventory inputs:

| input | SHA-256 |
|---|---|
| C-4 matrix | `74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d` |
| C-6a bridge inventory | `a0b1ab3abf367fcd6d8a9cc420190b60d4f20a8f328f483c6a035732ac9e22b3` |
| QuSpin inventory | `75b4992096b987182675e71b009d64823e8b0c1a2b0ffd799af4830b6c17d55a` |
| FiPy inventory | `ee267dcc5c6483ecc31b8259d9c55964c898ed5662a511c82016205deffe520f` |
| BoltzTraP2 inventory | `63c4dcf0cb887f4714146dbd930ed35049cb3fb40415aeb4081010c15c4d92d7` |
| MDAnalysis inventory | `9c730a5a0b2087bfef5b5d55ea013dc33e9882b3f59fec1fbc54dec13d712102` |
| pymatgen inventory | `b023fa689933e9c4487b1da39d47159b4650d3f63c6b87047482a30082ced011` |

The five current inventory blobs equal the exact blobs at MatrixHarness
`75300254b3bd341a38f10611774e378fccfb465f`. The public parent and adapter-tree
identities also reproduce the author's
`d09e770f8498099b2f40a9dd6f797d4cb9153086` and
`1d4731ee4949a6182fc8b8ed43cd3b81d2e0a387` values.

The work-order queue file was excluded by this review's explicit allowed-input
firewall and was not read. Its stated SHA-256 is therefore
`reviewer_unverified`; this does not supply relation evidence and is not used in
the verdict.

### Row, slug, locator, and status checks

An independent JSON/Markdown reconstruction found:

- exactly 54 manifest rows in exact C-4 order, with exact capability IDs and
  hosts;
- original author counts of `14 component / 15 proposed_new_entry / 25
  unmatched`, and zero `exact`;
- exact ordered equality between the 15 `proposed_new_entry` rows and the 15 C-4
  non-null `new_entry` rows;
- every non-empty slug belongs to the stated host's selected inventory batch;
- every inventory JSON pointer resolves to the stated exact slug;
- every cited adapter class exists and literally loads every slug attributed to
  it.

Those mechanical properties do not supply the missing FiPy semantic edge.

The nine retained non-FiPy component rows pass the stricter semantic check:
QuSpin's exact host callables bind `eigh`/evolution components, BoltzTraP2's
exact host callables bind band and transport primitives, and pymatgen's exact
locators bind the listed `ElasticTensor` members. Each cited adapter class loads
the exact slug and each rationale preserves an explicit remainder. All retained
proposal-row slugs are components only; no byte-exact proposed entry is supplied
and adapter-side composition does not create a package entry.

### C-4 and repository invariants

Using the pinned `jsonschema==4.25.1` requirement, C-4 schema validation, all
five record negatives, four schema-drift negatives, and three JSON-Schema
negatives passed. In-memory regeneration confirmed canonical JSON and Markdown
byte freshness.

The author commit adds only the manifest. Parent and author commit have identical
trees for `src`, `adapters`, `benchmark`, and `results/verified`. In particular,
the verified tree remains
`2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`; no schema, core API, adapter,
Protocol, registry, problem manifest, or verified-result bytes changed.

## Review firewall and nonclaims

- Read inputs were limited to C-4, the C-6a inventory and its independent
  review, the five named MatrixHarness inventories, the C-6b author artifact,
  and public Protocol/adapter/registry/problem surfaces plus the requested C-4
  mechanical checks.
- No ADCT, custody, gold, hidden, red-team, leak-check, reference-package,
  oracle, scoring, or protected result content was inspected.
- No host or candidate package was imported or executed. No benchmark, runner,
  grader, timing, measurement, or result verification was run.
- This is a review of a non-authoritative static relation projection, not
  registry authority, schema/API acceptance, package correctness, scientific
  sufficiency, benchmark acceptance, or C-7 authorization.

## Post-fix review

Pending. A later post-fix section must bind the exact corrected author commit or
tree and the corrected artifact SHA-256 before changing this verdict.

### Completed narrow post-fix review

Exact post-fix author commit reviewed:
`d33ac49df71e25ef7b834cf81bb3ee9664eed7d7`

Post-fix commit parent:
`d87a18eecf0f8bc7b30009cb40ba69192512e83a`

Post-fix author tree:
`2659cb208f3c0ba641f4c9b0c9f48499b04c20e7`

Post-fix manifest SHA-256:
`1fbbde562bf4aaa0eec6691ef4c2e5e0a2d7d124f8e158d83f2a0a91fe6d41d4`

Post-fix verdict:

`independent_review/pass`

The narrow correction resolves MF-1 through MF-3 without expanding scope. The
nine FiPy slug claims were removed, the five affected non-proposal rows are now
conservatively `unmatched`, and the two BoltzTraP2 rationales now describe the
cited adapter behavior without erasing the adapter/package-entry boundary. No
must-fix or should-fix finding remains.

Fresh reconstruction at the exact post-fix commit confirms:

- 54 rows in exact C-4 order, with zero capability-ID or host mismatches;
- status counts `0 exact / 9 component / 15 proposed_new_entry / 30 unmatched`;
- host counts QuSpin `5/5/0`, FiPy `0/4/6`, BoltzTraP2 `3/5/2`, MDAnalysis
  `0/1/11`, and pymatgen `1/0/11`, stated as
  `component/proposed_new_entry/unmatched`;
- exact ordered equality between the 15 proposal rows and the C-4 non-null
  `new_entry` set;
- every remaining slug resolves through its exact inventory JSON pointer and is
  literally loaded by every cited public adapter class attributed to it;
- all nine retained components have a concrete C-4 multi-step role, an exact
  QuSpin/BoltzTraP2 host callable or pymatgen locator, a literal public adapter
  route, and an explicit remainder; none rests only on same-host placement,
  similar naming, or a shared mathematical family;
- all 30 unmatched rows remain conservative, and no allowed input freezes an
  alias or decomposition edge that would justify an `exact` row;
- existing slugs and adapter-side glue remain components only and do not close
  any of the 15 exact proposed package entries.

Fresh SHA-256 checks again reproduce C-4, C-6a, and the five inventory hashes
recorded above. The queue hash remains deliberately `reviewer_unverified`
because that queue file is outside the review's explicit allowed-input set; it
was not used as relation evidence.

The pinned `jsonschema==4.25.1` C-4 schema check and all 12 negative controls
pass, and in-memory regeneration again reports canonical JSON/Markdown bytes
current. The full author range
`d09e770f8498099b2f40a9dd6f797d4cb9153086..d33ac49df71e25ef7b834cf81bb3ee9664eed7d7`
changes only the C-6b manifest. Its endpoints have identical `src`, `adapters`,
`benchmark`, and `results/verified` trees; `results/verified` remains
`2b0d2c8ca3c44fe2d2c534038c92db535891ff7d`. Therefore no schema, core API,
adapter, Protocol, registry, public problem manifest, or verified-result bytes
changed.

This pass accepts only the exact static, non-authoritative manifest at the
post-fix commit. It does not claim a complete route for any capability, native
host or package correctness, differentiability, execution, measurement,
grading, scientific acceptance, registry authority, or authorization to start
C-7.
