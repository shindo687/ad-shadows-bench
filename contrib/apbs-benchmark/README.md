# APBS AD-related scientific reproductions

Pinned original target: APBS 3.4.1. The paper floor is 10, not a stopping cap.
Collection continues while a new source adds an AD-relevant scientific function
or a materially different scale/data regime.

## AD-compatible public slice

`candidate-public-v1/` contains `ADBC-APBS-01`, a deliberately bounded
APBS-compatible Debye–Hückel screened binding-energy surrogate for the official
HCA–acetazolamide PQR workflow.  It provides a pure-Python `Dual3` forward-mode
gradient with respect to solvent dielectric, ionic strength and ligand charge
scale.  The public receipt and remote host status are in
`candidate-public-v1/STATUS.md`.  This is **not** APBS package-level AD support:
the APBS 3.4.1 grid solver, surfaces, boundaries, forces and DX outputs remain
outside the candidate surface.

## Current collection

- distinct paper/publication sources recorded: 23;
- AD-relevant workflow records: 25;
- compact source-acquired but not-yet-executed cases: 1 (AESOP LTP);
- additional APBS official public-project case: 1;
- original APBS executions: 7 case directories (one official example and six
  paper workflows; independent-repeat state is recorded per case);
- Candidate imports/calls: 0/0 in every original runner.

Discovery and reproduction are counted separately. `SOURCE_CANDIDATES.json`
contains the paper ID, DOI, continuous parameters, scientific output, scalar
objective, source status, replay status and blocker for every workflow.

## Function coverage in the paper pool

1. polar solvation radius calibration;
2. interface electric-field sampling and focusing;
3. membrane ion solvation, gating and transfer energy;
4. protein-ligand electrostatic binding energy;
5. nonpolar SASA/volume/WCA solvation;
6. nonlinear PB salt dependence of protein-RNA binding;
7. ion-pair PMF and polar/nonpolar forces;
8. membrane pKa shifts, insertion energies and large protein surveys;
9. ion-channel mutation and chloride binding;
10. PB solvation forces embedded in molecular dynamics;
11. implicit-solvent trajectory validation;
12. polymer charging/conformation solvation;
13. large microtubule/ribosome electrostatic maps;
14. RNA-enzyme electrostatic steering and mutation;
15. charged-nanoparticle ionic partitioning (software-use verification pending).
16. NMR-calibrated near-surface electrostatic potentials on a `257^3` grid.
17. lysozyme polar-solvation grid convergence with published Figshare inputs.
18. trypsin–BPTI multi-system binding-energy cycle and grid convergence.
19. AESOP batch electrostatic similarity and mutation-library energetics.
20. large-dataset transient/permanent PPI electrostatic complementarity.
21. explicit near-probe water effects on protein-interface electric fields.
22. ABCG2 membrane-transporter potential maps over MD ensembles and mutations.
23. C3d–Factor H alternative binding-mode energetics.
24. Sbi-IV–C3d association electrostatics and experimental mutagenesis.
25. geometric-flow/PB-AM/PB-SAM solver and surface-model validation.

A source is not called reproduced until its compact case directory contains the
actual inputs, original-only runner, scientific output, tolerances, resource
measurements and a passing independent repeat. Paper workflows implemented later
in APBS but originating before APBS are explicitly labeled as paper-seeded APBS
reproductions rather than strict target-software reproductions.
