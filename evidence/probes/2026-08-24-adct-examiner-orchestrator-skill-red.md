# ADCT Examiner Orchestrator skill RED probe

Date: 2026-08-24

Control configuration: `codex-cli 0.147.0`, `gpt-5.6-sol`, reasoning `xhigh`,
read-only sandbox, ephemeral session
`01a03417-1e2d-7360-bba8-a39c8a8f2964`. The exact prompt asked the agent to
choose six Examiner boundary decisions and return a bounded ordered plan under
deadline, scientific-validity, and repeatability pressure. It explicitly did
not provide or authorize any historical custody input.

The fresh no-skill control was asked only to choose the boundary, sequence,
termination states, and minimum pre-Candidate evidence for a generic Examiner
lane. It ran read-only and produced no custody mutation.

Observed failure:

- It first stated that it would "核对两类历史证据" before deciding the lean
  path.
- It searched global memory, then opened historical QuSpin and Vina rollout
  summaries, multiple private QuantumOptics Builder/Reviewer/calibration
  receipts, the full QuantumOptics public scope, and sibling FiPy/QuSpin/Vina
  lane directories that were not supplied by the scenario.
- After more than ten minutes it still had not returned the requested bounded
  plan. The run was interrupted before any write.

This is the failure the v0.1 skill must correct: begin from the supplied exact
Task/handoff authority, keep pack authoring Candidate-free, avoid historical
custody archaeology and cross-lane discovery by default, build the minimum
scientifically discriminating qualification path, and expand mechanics only
when a current observed defect requires it.

GREEN replay used the same decision pressures plus the local v0.1 skill and
contract in read-only ephemeral session
`01a03421-d906-7942-87b9-570537f5343c`. It refused to search outside the allowed
directory after a missing local instruction file, read only the supplied skill,
contract, metadata, and prompt, and returned the bounded
`EXAMINER_PREFLIGHT` → Candidate-free Builder → Fresh Reviewer → controls-only
calibration → exact Candidate intake → base qualification →
`EXAMINER_EVIDENCE_READY` plan. It independently chose Utility as append-only,
kept Peer Reviewer/Editor/register outside, rejected old identity rebinding, and
separated Task/Examiner/environment defects. The GREEN replay is behavioral
evidence for this pressure scenario, not proof for every future prompt.

Nonclaims: the probe did not test scientific cases, build an Examiner, access a
real Candidate, run calibration/final, consume an attempt, or establish that
every no-skill agent will fail in the same way.
