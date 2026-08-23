# Route-open v1.0 candidate task contract

The public task is authored, externally reviewed, frozen, then issued ready in
two science-preserving commits: review-authorized scope freeze first, a distinct
ready child second. At freeze, `task_ready=false`; at ready,
`candidate_may_start=true`; throughout, `official_final_may_open=false`.

The candidate implements the exact first-order entries, products, domains,
machine workflow graph, and one declared route. It does not implement a private
L2 runner. The review ledger separately closes external/discrete operations,
standalone rationale, direct L1/L2 product evidence, direct workflow
source/probe evidence, continuous-operation/interface-group closure, and author
evidence for private-L2 workflow instantiability without changing public
purpose or bindings. These ledger rows are obligations, not author acceptance;
the external maturity review binds the exact ledger digest.

The installed declaration and every shipped form bind the exact ready commit,
tree, scope digest, route-policy digest, and task-local acceptance digest. The
later independent engineering receipt, not installed candidate bytes, binds the
candidate commit/tree to the external issuance-review commit/tree.

Those expected identities are explicit external inputs. Candidate validation
derives ready authority from `ISSUANCE_RECEIPT.json`; engineering-receipt
validation consumes a separate closed expected-authority record. Neither path
copies module example constants or asks frozen task bytes to self-embed a future
commit. Before `ISSUED_TASK_READY`, the issuance validator resolves a supplied
local Git repository, checks commit-to-tree identity, sole-parent
author→freeze→ready lineage, and reloads scope, route policy, public sanity,
review ledger, adapter, acceptance, and handoff bytes from the exact trees. The
explicit author-content closure binds author scope, policy, sanity, and ledger
digests. Maturity authority is recomputed from those author bytes; normalized
authority must remain equal through freeze and ready, and ledger bytes cannot
change from author to freeze or ready.

The candidate must capture deep prepared state and all mutable call inputs before
any lock wait, dispatch, callback, `await`, or other consumption gap. Its selected
route is singular; missing dependencies and failures propagate. Every value and
derivative, including decoded bridge output, passes the task-frozen numeric type,
dtype, shape, and finiteness policy before reaching a user.

Output dtypes use the closed canonical integer, floating, and complex set in
`numeric_policy.py`; numeric type and dtype kind must agree in schema semantics
and at runtime. Snapshot mappings require string keys, and ndarray snapshots
accept only the closed bool/integer/floating/complex value dtypes. Object,
string/flexible, datetime/timedelta, void, and structured arrays fail at capture.
