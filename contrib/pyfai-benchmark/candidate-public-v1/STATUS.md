# pyFAI-AD v1 public qualification status

Result: `public_correctness_pass`; utility: `utility_complete`.

The imported Candidate-independent integration collection was also replayed on
the pinned Host environment: 3/3 workflows pass with no Candidate import.
Stored-result contract validation passes 3/3 focused tests. The central suite
passes 631 tests with one exact QuSpin frozen-environment replay deselected
because it requires NumPy 2.3.3 while the local verifier has NumPy 2.1.2.

## Correctness

- Exact merged Candidate tree and exact pipeline wheel were exercised.
- 8/8 applicable corrected frozen cases pass.
- 16/16 support-table rows are independently covered; uncovered rows: none.
- Directional FD suite maximum absolute error: `1.1047795317464804e-10`.
- 2D coefficient transpose also passes independent SciPy replay and the
  adjoint identity.
- Five domain negatives pass with documented `ValueError` behavior: invalid
  orientation, image shape, calibrant ring, resolution model, and symmetry
  grid. The earlier null-wavelength case remains excluded because physical
  enforcement is caller-owned and its expected product was ambiguous.
- Thirteen adjacent unsupported/deferred groups remain explicit in
  `results/correctness.json`; they are not numerical failures of included
  families and are not claimed supported.

## Utility on DSW3

Six cases span 4,096--65,536 pixels, 128--512 bins, 13,583--277,583 CSR
nonzeros, and 1--16 differentiated coefficients. Each arm used two warmups and
seven stored raw repetitions in a fresh single-thread process.

- Gradient relative L2 errors: `3.48e-6` to `1.78e-5`; all 6/6 pass.
- Steady-state FD/AD wall-time ratios: `2.56x` to `22.49x`.
- First-call ratios including JAX compilation: `0.0048x` to `0.0506x`;
  these negative speedups are preserved.
- Whole-subprocess ratios: `0.698x` to `0.924x`; these negative speedups are
  also preserved.
- AD peak RSS: 333,280--415,416 KiB; no-AD FD peak RSS:
  257,044--273,972 KiB.
- FD uses `2p` Host primal evaluations per full gradient after a separately
  recorded `14p`-evaluation seven-step calibration; reverse mode records one
  differentiated evaluation.

The steady-state ratios do not erase compilation, startup, setup, memory, or
calibration cost and are not a universal speed claim.

## Preserved corrections

Two utility receipts are retained as `utility_accuracy_fail`: the first used
an absolute gradient ceiling, and the second over-weighted near-zero
components. Their raw values showed small full-gradient relative errors. The
final scale-aware full-gradient rule and all hashes are recorded without
changing cases, methods, raw timings, or Candidate bytes. A later complete
utility receipt bound to the earlier correctness replay is also preserved and
superseded after the FD/domain-negative correctness evidence was added.

## Nonclaims and input boundary

The Examiner PASS/public receipt prefix supplied by coordination was context
only and was not opened or used as a case, oracle, acceptance input, or timing
input. No custody or hidden material was accessed. This Public role makes no
registration, Editor, release, or universal backend-performance claim.
