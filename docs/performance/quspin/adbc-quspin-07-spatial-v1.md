# ADBC-QUSPIN-07 spatial-control construction

Status: Candidate-independent correctness construction complete; performance
measurement and Candidate evaluation have not started.

## Scientific question

The reproduced Q07 workflow evaluates a finite-temperature unequal-time
density correlation curve for a periodic 100-site SSH chain.  This extension
asks for the derivative of the complete 901-point real correlation curve, and
of a full-curve inverse objective, with respect to either 16 smooth spatial
bond controls or all 100 bond amplitudes.  The inverse problem is a downstream
scientific extension of the reproduced paper model; it is not presented as a
result from the source paper.

The zero-control limit is bound to the independently reviewed Q07 host
reproduction.  It recovers the complete complex paper-workflow curve with a
maximum absolute difference of `4.082364423672539e-16`.

## Candidate-independent correctness reference

The non-AD reference differentiates the Fermi-weighted spectral matrix
functions with first divided differences.  For the scalar inverse objective it
first accumulates one loss-sensitivity matrix over all time points, and then
contracts that matrix with every bond direction.  It therefore does not form a
901 by P curve Jacobian for the future performance comparison.  Finite
differences are used only as independent construction checks.

The bounded L=16, P=16 case checks every coordinate at five pre-registered
steps, one fixed mixed direction, and two intentionally wrong gradients.  The
formal construction additionally checks the complete registered L=100,
T=901, P=16 and P=100 gradients by five-step mixed directions.

## Formal construction result

The formal receipt is
`evidence/probes/adbc-quspin-07/spatial-formal-20260828.json`, SHA-256
`b69013f60082fca98bf7765cb5905c91d3bb05df43251bebd47d45141a3a87c4`.
Both registered scales passed.  Their best mixed-direction absolute errors
were `1.1064452576804024e-16` for P=16 and
`4.2860449466218834e-17` for P=100, below the frozen `5e-8` limit.

The construction used six numerical-library thread limits set to one, an
exclusive shared resource lock, two clear resource observations more than 15
seconds apart, and no observed swap writes between them.  Construction time is
not retained as performance evidence.

## Remaining work and nonclaims

An independent reviewer must still validate this new formal receipt.  A future
release must freeze the final Candidate interface mapping, optimization task,
measurement environment, warm-up policy, repetition policy, and strong non-AD
comparator before any paired performance measurement.

This construction does not establish acceleration, improved scaling, or a
newly tractable capability.  It does not evaluate any Candidate package.
