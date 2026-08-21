# {{TASK_ID}} public task repository

Template status: `UNINSTANTIATED_REPLACE_ALL_PLACEHOLDERS`

This directory is the reusable public half of an AD construction task. It must
remain independent of grader implementations, private configurations, oracle
material, result snapshots, and signed receipts.

## Repository map

- `STATEMENT.md` — public objective, deliverables, frozen quantity registry,
  declaration contract, environment policy, provenance, and non-claims.
- `PACKAGE_SCOPE.json` — instantiated, independently reviewed frozen scope;
  `PACKAGE_SCOPE.example.json` is a generic authoring example only.
- `package-scope-v0.schema.json` and `verify_scope_schema.py` — closed public
  scope schema, duplicate-key rejection, and schema/semantic closure checks.
- `PACKAGE_QUALITY_CONTRACT_V0.md` — candidate-visible G0/L1-L4 categories and
  non-compensating package-level aggregation, without examiner internals.
- `adapter_spec.py` — required base protocol plus the optional native-path
  extension. Every P0 task preserves its
  `ADSHADOW_TASK_INTERFACE_PROFILE = "adshadow-v0"` marker, base signatures,
  and NumPy/Python-scalar public boundary; host science remains task-owned.
- `sanity_check.py` — zero-scoring structural and required native-path
  differentiability check, including finite public value/Jacobian outputs; task
  authors must instantiate its single framework probe hook and set
  `NATIVE_DERIVATIVE_PROBE_INSTANTIATED = True`.
- `smoke_fixture.json` — public legal smoke inputs, unrelated to grading.
- `MILESTONE_CONTRACT.md` — the single `final` checkpoint, prerequisites,
  three-attempt policy, and candidate-visible disclosures.
- `env-lock.txt` — host/numerical-stack lock and integrity limitations.
- `AUTHORING_GUIDE.md` — instantiation and leakage-review checklist.
- `SOURCE_BOUNDARY.md` — byte-bound extraction provenance and exclusions.
- `route-open-v0.4/` — prospective additive schema, route sidecars, explicit-
  product adapter, validators, and zero-scoring sanity for exact scope version
  `adct-package-scope-v0.4`; it does not alter the legacy files above.

## Before publication

Follow `AUTHORING_GUIDE.md`. Publication is blocked if any `{{...}}`,
`REPLACE_ME`, `TBD`, or `UNINSTANTIATED` sentinel remains, including a leftover
`template_status` value after every other field was rebuilt. A clean syntax or
smoke check establishes only public mechanics; it does not establish scientific
validity, grading readiness, internal acceptance, or release approval.

The sanity command also fails until the probe authoring gate is literal `True`.
Every frozen required entry has one or more native differentiability targets,
so authors must install a real framework derivative probe before changing that
flag. These two sentences are v0.3 requirements. A v0.4 task instead follows
`route-open-v0.4/README.md`: framework composition is conditional, while exact
explicit products and both route sidecars are mandatory. HVP or Hessian stops
that first adapter slice with `second_order_adapter_pending`.

The `adshadow-v0` task-interface marker is required for every P0 task. It is a
common public seam, not a runtime core-conformance claim. A task may be created,
reach `task_ready`, and start an agent without any compatibility projection.

Only a task or candidate that claims consistency with a particular published
core artifact/export must carry an unmodified canonical
`adshadow-compatibility-projection.json` released by custody/owner and run the
bench-owned checker from the `ad-shadows-bench` root:

```bash
python3 tools/check_adshadow_task_compatibility.py \
  --projection /absolute/path/to/task/adshadow-compatibility-projection.json
```

For such a conformance claim, missing projection, non-canonical bytes, or a
failing projection check is fail-closed. Without a projection, implementation
conformance is `not_assessed` and the task/candidate must not make that claim;
this is not a task-creation, `task_ready`, or agent-start failure. The checker
is intentionally not copied into task repositories. It only validates the
published projection's structure; it does not prove a runtime core import,
candidate implementation, or numerical correctness.

## Candidate workflow

Select the branch only from the exact scope `schema_version`. Unknown versions
stop. A v0.3 scope uses the unchanged workflow below and rejects v0.4 sidecars
as an upgrade signal. A v0.4 scope uses the task-only scope/policy preflight and
candidate-phase command in `route-open-v0.4/README.md`; the task never fills a
candidate declaration or preselects a route.

1. Instantiate the declared environment and implement both the host-domain
   scientific API frozen in `PACKAGE_SCOPE.json` and the thin public adapter.
2. Run `python3 verify_scope_schema.py --scope PACKAGE_SCOPE.json` under the
   exact `jsonschema==4.25.1` environment.
3. Run `{{PUBLIC_SANITY_COMMAND}}`; it must exit zero. The checker requires the
   ordered scope/fixture/`package.entries()` sequence to match exactly, resolves
   every scientific API export, and probes every required native target.
4. Run `{{PUBLIC_VALIDATOR_COMMAND}}`; exit zero is a prerequisite for final
   submission.
5. Submit only to the single official `final` checkpoint. The limit is exactly
   three attempts; task-statement/evaluator defects follow the non-consuming
   rule in `MILESTONE_CONTRACT.md`.

Neither sanity nor validator success creates another official checkpoint or a
numerical-correctness signal.

Candidate submission and evaluation routing:
`{{AUTHORIZED_PUBLIC_SUBMISSION_AND_RECEIPT_ROUTE}}`.
