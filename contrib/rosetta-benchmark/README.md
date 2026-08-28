# Rosetta AD-related scientific reproductions

This collection targets continuous Rosetta calculations, not discrete residue
selection by itself. The paper floor is 10 and is not a stopping cap.

## Current collection

- distinct papers recorded: 22;
- AD-relevant workflow records: 22;
- compact source packages acquired: 3 (Flex ddG 1JTG, Kellogg ddG 107L,
  and 1A22 H18A alanine scanning);
- public repositories/data confirmed for Flex ddG, monomer/interface ddG,
  membrane-energy benchmarks, FARFAR2, docking, cryo-EM and CASF-2016;
- original Rosetta/PyRosetta executions: 0;
- Candidate imports/calls: 0/0 during discovery.

The current gap is the licensed original runtime, not paper discovery. The
latest verified release is `2026.34+release.de92a3c0de`. The full Rosetta conda
artifact required by `rosetta_scripts`, docking and RNA applications is about
1.80 GB decimal; the PyRosetta Python 3.12 artifact is about 1.44 GB. Both
official mirrors are accessible but too slow on the current network, so no
installation or result is claimed.

## Function coverage in the paper pool

1. all-atom score evaluation and score-weight training;
2. FastRelax/backrub/Cartesian coordinate minimization;
3. monomer stability and protein-interface ddG;
4. protein-protein, membrane-protein, peptide and ligand docking;
5. cryo-EM density-guided refinement;
6. FARFAR2 RNA folding and full-atom refinement;
7. membrane insertion, tilt, mutation and decoy benchmarks;
8. protein pKa fitting;
9. long iterative structure refinement;
10. energy-function comparison and experimental calibration.
11. SAXS-constrained docking and sparse-experiment conformational change.
12. high-throughput stability/binding ddG scans.

`SOURCE_CANDIDATES.json` keeps discovery, source acquisition and reproduction
as separate fields. None of these papers will be called reproduced until a
licensed original runner passes twice with compact inputs, scientific outputs,
tolerances and resource measurements.
