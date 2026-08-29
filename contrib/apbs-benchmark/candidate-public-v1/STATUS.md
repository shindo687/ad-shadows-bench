# APBS-compatible surrogate status

Status: `public_correctness_pass_surrogate_only`  
Problem: `ADBC-APBS-01`  
The remote runner and all four receipts are bound to candidate source commit
`524d7c8`, tree `0893173327cb9ed5ae462d05e4433ad4c037e019`.  Historical
delivery commit `9801012` added the receipts and this status record; it is not
the current branch tip.  The current branch carries the same candidate source
blobs plus the append-only receipt/status history.

## Remote execution

The public runner was copied to and executed on each reachable ECS target with
Python `3.6.8` and NumPy `1.19.5`:

| host | result | hostname in receipt |
|-|-|-|
| ecs2 | PASS | `iZ0jlgfvqa6iubcycpvb9hZ` |
| ecs3 | SSH connection closed by server | — |
| ecs4 | SSH connection closed by server | — |
| ecs5 | SSH connection closed by server | — |
| ecs6 | SSH connection closed by server | — |
| ecs7 | SSH connection closed by server | — |
| ecs8 | PASS | `iZ0jlgfvqa6iubcycpvb9bZ` |
| ecs9 | PASS | `iZ0jlgfvqa6iubcycpvb9aZ` |
| ecs10 | PASS | `iZ0jlgfvqa6iubcycpvb99Z` |

All four receipts agree:

- 18 ligand atoms × 2,482 receptor atoms = 44,676 pair terms;
- three parameter points and seven FD steps per parameter passed;
- maximum Candidate-vs-independent-gradient error: `7.39e-13`;
- maximum selected FD absolute error across cases: `7.86e-8`;
- rigid-translation error: `7.11e-15`;
- invalid-parameter controls: `3/3`; coincident-coordinate control: pass;
- Candidate calls from oracle/FD arms: `0`.

Receipts are append-only artifacts:

- `results/verified/2026-08-29-adbc-apbs-01-ecs2.json`
- `results/verified/2026-08-29-adbc-apbs-01-ecs8.json`
- `results/verified/2026-08-29-adbc-apbs-01-ecs9.json`
- `results/verified/2026-08-29-adbc-apbs-01-ecs10.json`

## Interpretation and nonclaims

The result establishes correctness of the pure-Python `Dual3` implementation
against an independent closed-form derivative for the disclosed Debye–Hückel
surrogate.  It does not establish APBS package support, APBS PB-grid derivative
correctness, speedup, scaling, or registration eligibility.  The APBS binary
was not invoked by this receipt because it is absent from the remote benchmark
images and is not vendored in the repository.  The existing original APBS
runner remains the source of Host-only values.
