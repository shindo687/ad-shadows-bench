# pyFAI-AD v1 public benchmark

This directory contains Candidate-bound public correctness and non-gating
utility evidence for the exact pyFAI-AD v1 merge tree. It layers a byte-frozen
Candidate-independent pool and thin Adapter over the original-software
collection in the parent directory.

The correctness receipt covers all 16 rows in the Candidate support table with
pinned pyFAI replay, independent NumPy/SciPy mathematics, directional finite
differences, an adjoint identity, workflow outcomes, and deterministic domain
negatives. Unsupported adjacent families remain explicit gaps.

Utility compares the same scalar integrated-profile loss and full flat-field
coefficient gradient. The AD arm uses JIT-compiled reverse mode through the
static Candidate operator. The no-AD arm uses the pinned pyFAI CSR primal and a
calibrated coordinate-wise central finite difference. Utility ran only after
correctness passed and does not affect correctness.

## Exact inputs

- Candidate merge `c9b148cde21937af389d9cacb5b9cb0d878e500c`, tree
  `dcdc77eafda1076bcf83c0ea5b33b770eca3fddf`.
- Wheel `pyfai_ad-0.1.1-py3-none-any.whl`, SHA-256
  `346bcc75590780cb7e17c1d69f790151aa53dd03d1207ac2d17c89e617e6b2da`.
- Problem `18305ae204ecec155244d5d427f30b82e6b632ca`, tree
  `971c6e1ec4bad9f01cfa1a88592a258f2261d854`.
- Host `21e00b81a8240fc1236432794d7f82d5fa005345`, tree
  `80de95ae77da660f46685035a84cf2856150e866`.

## Run

Install the exact wheel in an environment containing pyFAI 2026.5.0, JAX,
NumPy, and SciPy, then run:

```bash
python run_correctness.py \
  --wheel /path/to/pyfai_ad-0.1.1-py3-none-any.whl \
  --output results/correctness.json

python run_utility.py \
  --wheel /path/to/pyfai_ad-0.1.1-py3-none-any.whl \
  --correctness results/correctness.json \
  --output results/utility.json

python check_results.py
```

The checked-in final utility receipt also records its preserved superseded
attempts. Reproduction does not require those historical files as inputs.

## Boundaries

No Candidate source is modified. No custody path, hidden case, Examiner truth,
or private receipt is read. This result does not approve Engineering, merge the
Candidate, register it, release it, or establish universal performance.

