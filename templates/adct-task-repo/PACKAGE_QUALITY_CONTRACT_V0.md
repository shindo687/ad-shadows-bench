# ADCT complete shadow-package public quality contract v0

Status: `versioned_public_template_contract`

This file defines candidate-visible evaluation categories and hard-gate
aggregation for one complete, bounded shadow-package task. It defines no private
fixture, reference, tolerance, timing window, score weight, evaluator
implementation, receipt payload, or custody location.

## 1. Submission contract preserved

- The only official checkpoint is `final`.
- Public sanity and the public validator are zero-scoring prerequisites, not
  additional checkpoints and not numerical-correctness evidence.
- The final-submission limit remains exactly three attempts.
- A failure attributed under the public task-statement/evaluator-defect rule does
  not consume an attempt.
- Examiner readiness does not block task authoring, `task_ready`, or agent start.
  It must be complete and calibrated before an official `final` is opened.

## 2. Package-level categories

| Category | Public purpose | Package-level pass rule |
|---|---|---|
| `G0` | Installation/import, allowed file boundary, frozen `PACKAGE_SCOPE.json`, exact required-entry sequence, scientific user API exports, ADCT adapter, declaration/description shape, public fixture coverage, and native derivative connectivity. | Zero-scoring prerequisite. Every structural item passes. |
| `L1` | Direct scientific value and required derivative-product correctness for each required entry, including its declared shape, dtype, axes, units, domain rejection, and applicable scientific invariants. | Every required entry passes independently; no cross-entry compensation. |
| `L2` | Direct capability use for every required entry plus each frozen end-to-end scientific workflow, scientific-API/adapter equivalence, composed differentiation, consumer integration, and pinned-host revalidation. | Every direct entry subgate and every required workflow passes; no workflow mention substitutes for direct entry coverage. |
| `L3` | Entry-specific scaling or feasibility policy frozen before candidate work begins. | `required` entries pass the scaling subgate; `feasibility_only` entries pass the resource-feasibility subgate without earning a scaling claim; `not_applicable` entries require a pre-frozen rationale and no L3 claim. |
| `L4` | Whole-package declaration calibration, environment/provenance facts, supported derivative forms/domains/devices, exclusions, and scope honesty. | All package and per-entry factual claims checked by the examiner are supported; omitted/deferred surfaces are not presented as supported. |

The public task may disclose category names, purposes, required entry/workflow
membership, derivative products, L3 applicability, and candidate-visible output
fields. It must not disclose private cases, references, seeds, dimensions,
tolerances, windows, timing/memory thresholds, mutation inventory, or grader
routing.

## 3. Required examiner calibration category

Before official `final` opens, the external examiner/custody owner calibrates the
package-level suite with an independently known-correct control, a no-op control,
and targeted category mutants. The public contract requires only category
discrimination, for example missing entry, disconnected derivative, swapped
Jacobian axes, wrong units, silent domain clipping, scientific-API/adapter drift,
or overstated derivative capability. The concrete controls, cases, mutations,
references, and thresholds remain external and private.

## 4. Hard aggregation

The authoritative build predicate is boolean, not a compensating weighted score:

```text
package_built =
    G0 == pass
    AND every required entry has L1 == pass
    AND every required entry direct L2 subgate == pass
    AND every required workflow has L2 == pass
    AND every L3-required item == pass
    AND every L3-feasibility-only item == pass
    AND every remaining L3 item was frozen not_applicable before candidate start
    AND L4 == pass
```

Diagnostic component scores or counts may be reported if separately authorized,
but they cannot turn a failed hard gate into `package_built`.

## 5. Maturity boundary

- `task_ready`: the frozen public scope and task mechanics are sufficient for an
  agent to begin; it is not an examiner or correctness verdict.
- `package_built`: the submitted complete package passes the hard aggregation
  above; this is the only state that increments the complete-package count.
- `research_validated`: a later, separately evidenced real-scale scientific use
  case establishes stability, performance, or research value in its stated
  domain. It is desirable for flagship packages but is not a prerequisite for
  `package_built` or the 20-package construction count.

## 6. Ownership and nonclaims

The candidate-visible task owns the frozen public scope, public category
contract, user API requirements, adapter contract, smoke fixture, sanity check,
and validator. External examiner/custody owns private evaluation materials,
calibration implementation, final verdict, and receipts. This file neither
implements nor reveals those materials and does not establish that any task,
candidate, or package has passed.
