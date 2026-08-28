# ADBC-APBS-01 workflow slice

The slice uses the official HCA–acetazolamide PQR pair:

- ligand: 18 atoms (`acet.pqr`);
- receptor: 2,482 atoms (`hca.pqr`);
- pair reduction: 44,676 ligand–receptor distances;
- parameters: three (`epsilon`, ionic strength, ligand charge scale);
- output: scalar screened binding energy and a full 3-component gradient.

The candidate uses a three-component `Dual3` forward number.  Each pair adds
one smooth screened Coulomb contribution, so time and temporary storage scale
linearly with pair count and parameter dimension.  There is no iterative solve
in the surrogate.  The no-AD arm is an independent NumPy primal and tuned
central finite difference; its implementation never calls the candidate.

Remote public cases cover low salt, default salt and high salt, seven FD step
sizes for each parameter, zero charge-scale structure, rigid translation
invariance, invalid parameters, and coincident-coordinate rejection.

The original APBS three-solve binding result (`-54.05979017066 kJ/mol` at
`sdie=78.54`) is preserved as Host evidence only.  The surrogate value is not
expected to match it and no such claim is made.

