# Rosetta AD slice evidence

The selected slice is the first continuous operation after a Flex ddG run:

`Rosetta SQLite score terms -> four-state ddG -> trajectory mean -> calibration loss -> d(loss)/d(score weights)`

- States: 4 (`bound_wt`, `unbound_wt`, `bound_mut`, `unbound_mut`).
- Trajectory axis: `T`, selected by the upstream analysis; the implementation
  averages it and does not sample or optimize it.
- Parameter dimension: `K` score-term weights.
- Outputs: one ddG per case and one scalar mean squared calibration loss, plus
  their gradients in `R^K`.
- Growth: work and memory are `O(C*T*4*K)` for `C` cases; no iterative solver
  or structure minimization is hidden in the adapter.
- Independent check: a NumPy formula and a central finite-difference scan are
  kept outside the candidate package and run by the public benchmark runner.

This is a surrogate because the required Rosetta-generated term table is not
available in the current environment. A later licensed-runtime campaign can
feed its exported unweighted terms into the same surface without changing the
mathematics; until then, no package-level claim is valid.

