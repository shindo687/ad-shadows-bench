# FiPy original-host integration fixtures

This contribution contains three standalone workflows executed with FiPy
4.0.3: linear inverse diffusion, a nonlinear Picard fixed point, and a
two-dimensional shape/flux calculation.

The runner imports and calls only the original FiPy package. Candidate access
is recorded as `0` imports and `0` calls in both the runner output and
`collection-metadata/INTEGRATION_MANIFEST.json`.

This is an integration-only contribution. It makes no Candidate-evaluation,
paper-reproduction, scientific-result, coverage, or performance claim.

Run and verification instructions are in
`collection-metadata/TESTING_INSTRUCTIONS.md`. The source-to-sanitized path
disposition is recorded in `collection-metadata/SOURCE_TO_SANITIZED.json`.
