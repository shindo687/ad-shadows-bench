# ADCT route-open complete-package public quality contract v0

Status: `versioned_public_template_contract`

This file defines candidate-visible evaluation categories and hard-gate
aggregation for one complete bounded `adct-package-scope-v0.4` task. It defines
no private fixture, reference, tolerance, timing window, score weight, evaluator
implementation, receipt payload, or custody location.

## 1. Submission contract preserved

- The only official checkpoint is `final`.
- Public sanity and validators are zero-scoring prerequisites, not checkpoints
  or numerical-correctness evidence.
- The final-submission limit is exactly three attempts. A failure attributed
  under the public task-statement/evaluator-defect rule does not consume one.
- Examiner readiness does not block authoring, `task_ready`, or agent start, but
  calibration must complete before an official `final` opens.

## 2. Package-level categories

| Category | Public purpose | Package-level pass rule |
|-|-|-|
| `G0` | Installation/import, allowed file boundary, frozen scope/policy, exact required-entry sequence, route-neutral scientific API exports, adapter, exact declaration/description shape, public fixture coverage, and conditional framework-native connectivity only where the frozen scope requires it. | Zero-scoring prerequisite. Every applicable structural item passes. |
| `L1` | Direct scientific value and required derivative-product correctness for each entry, including shape, dtype, axes, units, domain rejection, and applicable invariants. | Every required entry passes independently; no cross-entry compensation. |
| `L2` | Direct entry use plus every frozen scientific workflow, scientific-API/adapter equivalence, required composition, consumer integration, and pinned-host revalidation. | Every direct-entry subgate and required workflow passes. |
| `L3` | Entry-specific scaling or feasibility policy frozen before candidate work. | `required` and `feasibility_only` entries pass their respective subgates; `not_applicable` has a pre-frozen rationale and earns no L3 claim. |
| `L4` | Route/mechanism/runtime truth, environment/provenance, supported products/domains/devices, exclusions, and scope honesty. | Every checked package and per-entry claim is supported; omitted/deferred surfaces are not presented as supported. |

The public task may disclose category names, purposes, required entry/workflow
membership, derivative products, L3 applicability, and candidate-visible output
fields. It must not disclose private cases, references, seeds, dimensions,
tolerances, windows, timing/memory thresholds, mutation inventory, or grader
routing.

## 3. Required examiner calibration category

Before official `final` opens, external custody calibrates the package suite
with an independently known-correct control, a no-op/no-AD control, and targeted
category mutants. Candidate-visible examples of discrimination classes include
a missing entry, disconnected derivative, swapped axes, wrong units, silent
domain clipping, route/runtime misdeclaration, API/adapter drift, and overstated
product capability. Concrete controls and thresholds remain private.

## 4. Hard aggregation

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

Diagnostic component scores cannot compensate for a failed hard gate.

## 5. Maturity boundary

- `task_ready`: frozen public scope, policy, task prose, and mechanics suffice
  for an agent to begin; this is not an examiner or correctness verdict.
- `package_built`: the submitted package passes the hard aggregation and is the
  task-relative package verdict. It does not by itself establish Host-20
  portfolio eligibility; any project-level count may additionally require a
  reusable family of scientific inputs, closed high-value capability coverage,
  and a non-toy public consumer contract.
- `research_validated`: separately evidenced real-scale use establishes value
  within a stated domain; desirable, but not required for `package_built`.

## 6. Ownership and nonclaims

The public task owns scope, policy, category contract, scientific API, adapter,
smoke fixture, sanity, and validators. External examiner/custody owns private
evaluation material, calibration, final verdict, and receipts. This file does
not establish that any task, candidate, or package has passed.
