# APBS HCA–acetazolamide binding electrostatics

Source: APBS 3.4.1 official `hca-bind/apbs-smol.in` example. This is an
original-host public-project reproduction, not a reproduction of every result
in an external paper.

- Status: `host_replayed`
- Evidence class: `public_project_reproduction`
- Executor: `runtests.py`

## Reproduced

- Three linearized Poisson–Boltzmann solves for acetazolamide, HCA, and their
  complex.
- Electrostatic binding energy `complex - ligand - protein`.
- Centered finite-difference sensitivity of the binding energy to solvent
  dielectric, with step-halving consistency.

## AD relevance

For fixed molecular topology, charges, radii, dielectric constants, ionic
strength, and coordinates are continuous. A scalar binding-energy objective can
therefore use reverse-mode or implicit differentiation; finite differences need
two complete three-solve evaluations per direction and `2P` evaluations for a
full `P`-parameter gradient.

## Result and scope

Pinned original APBS 3.4.1 gives `-54.05979017066 kJ/mol` at solvent dielectric
78.54. Candidate imports/calls are `0/0`. This case does not yet claim a
published experimental binding-energy match or Candidate performance result.

The binding-energy tolerance is `1e-8 kJ/mol`; the step-halving derivative
tolerance is `1e-4` relative. The four input files have SHA-256 manifest digest
`83c2388cc4d4a79fb86041a7f94f339159652623f86d1a23ee061c2adb640cda`.

## Input and output

- `input/apbs-smol.in` and three PQR files are the compact original inputs.
- `output/result.json` stores the binding energy, dielectric sensitivity,
  step-halving difference, original solve counts and the `0/0` Candidate
  boundary.

## 计算资源和用时

- First measured run: `20.65 s`, peak RSS `256.8 MiB`.
- Second independent fresh replay: `19.76 s`, peak RSS `256.7 MiB`; all
  numerical values were identical.

Run with:

```bash
python runtests.py
```
