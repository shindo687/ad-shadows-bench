# Rosetta AD audit — bounded score-table surrogate

## Identity and decision

- Problem: `ADBC-ROSETTA-01`, spec `docs/problems/adbc-rosetta-01.md`.
- Host workflow: Flex ddG public analysis, source acquired in this repository.
- Licensed runtime status: unavailable on the tested ECS images; no Rosetta
  executable or PyRosetta import was observed.
- Decision: implement a post-extraction, score-weight calibration AD adapter.
  It is intentionally labelled a surrogate and is not package-level Rosetta
  support.

## Host capability audit

The acquired `analyze_flex_ddG.py` reads Rosetta SQLite `structure_scores`,
forms a four-state contrast, groups by `case_name/backrub_steps` and averages
trajectories. The score table contains the only data required by the selected
continuous objective. The upstream code also applies a GAM transform for a
separate analysis; that transform is outside this first bounded surface.

Candidate-independent assets are the public PDB, mutation files, XML protocol,
and the upstream analysis source. None is imported by the candidate. The
licensed `rosetta_scripts` executable and generated SQLite files are missing,
so the audit does not invent Rosetta energies.

## Route triage and reuse

1. **Reuse upstream semantics:** preserve its four-state signs and trajectory
   averaging exactly.
2. **New AD route:** propagate dual numbers through the weighted score sum and
   calibration loss. This avoids reimplementing Rosetta terms and exposes a
   useful gradient for score-weight fitting.
3. **Rejected routes:** PyRosetta coordinate differentiation and score-term
   autodiff require the licensed runtime; a PDB-only surrogate would silently
   change the scientific product and is not included.

## Support table

| row | entry | variable | output | evidence |
|---|---|---|---|---|
| R1 | `flex_ddg_four_state` | score-term weights | per-case ddG and gradient | public adapter case + independent oracle |
| R2 | `flex_ddg_calibration_loss` | score-term weights | mean squared loss and gradient | public adapter case + FD scan |

The table is deliberately narrower than the 22-paper source collection. No
row claims Rosetta execution, coordinate derivatives, or a Rosetta version.

