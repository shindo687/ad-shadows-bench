# pvlib original-software test instructions

## Claimed Task identity in historical collection metadata

- repo: `matrixlab/sci-ad-shadows/adct-pvlib-research-v1`
- branch: `master` (no `release/current` exists as of 2026-08-26)
- commit: `75dc7765599b6e5083c465aa47044626dc5bbb4b`
- tree: `65b046590b50ea8cf42c312eced88cb14f9b389c`
- Task ID: `ADCT-PVLIB-RESEARCH-V1`
- required AD entries: 1
- workflows: 3
- `PACKAGE_SCOPE.json` SHA-256:
  `150938c35537fc9a00f421902dfa7de828f040940f688bb8a4488084e9d74b55`
- `SCIENTIFIC_CONTRACT.json` SHA-256:
  `24f08b3a4d8b58c0142c305fcc13d784664d9ca90830012717c273a0558497c0`
- `WORKFLOW_CONTRACTS.json` SHA-256:
  `06149de4b7dbe82fc31804b2c61d36b89b833cfb9b99317609cd5aef3e123e71`

The exact Task source tree and exact source paths for the delivered fixture and
receipt are not present here. The current delivery therefore downgrades the
Task-shaped material to a collection-local public seed; see
`../integration/task-entry/fixtures/TASK_SEED_PROVENANCE.json`. The branch name
is not an update authority, and the hashes above do not bind the included seed
to exact Task-source paths.

## Original implementation

- repo: `https://github.com/pvlib/pvlib-python.git`
- version/tag: `0.15.2` / `v0.15.2`
- commit: `8cc4e838298734b46067e40f00bc24ddb653e5ec`
- tree: `ae48415f1b371e61eb7c5b48e4aea611a9899b2b`
- historical collection-workspace checkout: `upstream/` (not delivered here)

Only this original implementation may generate expected values. The Task
author observed Python 3.12.8, NumPy 2.1.2, pandas 2.2.3, SciPy 1.14.1 and
h5py 3.16.0. The first local upstream run used Python 3.12.3 with newer
NumPy/pandas/SciPy because the exact wheel download stalled; this is recorded as
a compatibility run, not silently presented as the author environment. The
delivered replay instead uses `../environment/replay-lock.json` and
hash-constrained dependencies.

## Candidate boundary

- Candidate repo: `matrixlab/sci-ad-shadows/pvlib-ad-v1-bootstrap`
- current default commit: `38f95fb2a6205350690803e68e22219ebdb19282`
- Candidate imports/calls in this collection phase: 0/0

Candidate evidence never supplies expected values. Candidate evaluation starts
only after the original test/coverage and workflow evidence are frozen.

## Historical coverage policy

- Task required entry/products/workflows: 100% executable coverage required.
- Original documented API: parse the upstream Sphinx autosummary list.
- Network/file I/O and non-callable module records are reported separately and
  excluded from the numerical-API denominator with reasons.
- Direct and transitive API coverage come only from runtime call evidence.
- Source line coverage is reported separately and never substituted for API
  coverage.

The coverage collector, upstream checkout, and Task repo used for this audit
are not delivered. The supported command from the current directory is only:

```bash
./run_all.sh
```
