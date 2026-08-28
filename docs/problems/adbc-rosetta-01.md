# ADBC-ROSETTA-01 — Flex ddG score-weight objective gradient

**Status:** `bounded_surrogate_v0` (2026-08-29). This is a new, bounded AD
surface around a public Rosetta workflow. It is not a claim that the licensed
Rosetta runtime has been installed or differentiated.

## Scientific question

The public Flex ddG analysis computes a four-state binding free-energy change
from Rosetta score-term tables. Can an AD implementation provide the gradient
of a calibration loss with respect to score-term weights while preserving the
paper workflow's state signs and trajectory averaging?

The feature consumes already exported, **unweighted** Rosetta score-term
energies. It does not parse PDB files, run `rosetta_scripts`, reimplement a
Rosetta score term, or choose mutations. This keeps the boundary executable on
machines without the licensed runtime and makes the missing runtime explicit.

## Source and workflow binding

| field | value |
|---|---|
| host | Rosetta Flex ddG analysis (`paper-813060401456480256-flex-ddg-1jtg`) |
| source | `contrib/rosetta-benchmark/paper/paper-813060401456480256-flex-ddg-1jtg/code/analyze_flex_ddG.py` |
| source URL | `https://github.com/Kortemme-Lab/flex_ddG_analysis` |
| paper | Barlow et al., DOI `10.1021/acs.jpcb.7b11367` |
| companion classification | `helpful`: score-weight sensitivity is useful for calibration, but is not required to run Rosetta's discrete mutation protocol |
| frozen no-AD comparator | NumPy weighted four-state contrast plus central finite differences over score weights |
| branch distance from graded domain | The candidate starts after Rosetta SQLite extraction: it requires an unweighted term table, whereas the licensed executable produces that table. It therefore cannot establish Rosetta package-level support or reproduce a published numerical ddG without a licensed run. |

The four states are ordered `[bound_wt, unbound_wt, bound_mut,
unbound_mut]`. The contrast is exactly the one in the upstream `calc_ddg`
implementation:

```
ddG = mean(bound_mut - unbound_mut - bound_wt + unbound_wt)
```

The implemented objective is the mean `0.5 * (ddG - experimental_ddG)^2` over
cases. The AD variable is the vector of score-term weights; term energies,
state identity, trajectories, and experimental targets are constants.

## Scope and non-goals

Included: one or more cases with a dense `(case, trajectory, state, term)`
energy tensor; exact four-state contrast; trajectory mean; value and gradient
of the least-squares calibration objective; finite, real-valued float inputs.

Not included: Rosetta/PyRosetta imports, licensed databases, score-term
reimplementation, coordinate/torsion derivatives, mutation selection,
Backrub sampling, minimization, SQLite parsing, or claims about any Rosetta
release. Those require a licensed runtime and an additional Problem Repo.

## Acceptance checks

1. Shape and finite-input validation rejects malformed state tables.
2. Candidate value and score-weight gradient agree with an independent NumPy
   oracle and a central finite-difference scan on a public case.
3. State-sign and trajectory-mean mutation controls are detected.
4. The public Adapter only serializes a frozen case and invokes the declared
   candidate entry; it contains no expected-value arithmetic.

