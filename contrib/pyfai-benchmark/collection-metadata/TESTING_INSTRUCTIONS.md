# pyFAI test instructions

## Frozen repositories

Problem repository:

- repo: `matrixlab/sci-ad-shadows/adct-pyfai-research-v2`
- branch: `author/phase-a-successor-f6f8ba3`
- commit: `f1c1cf37cd80f769e0dcd72f5dae9e5e16b5362b`
- tree: `2929937155b82f06113b2a0ac670d6bc98ea2bb5`
- `release/current`: absent at collection time
- task-ready tag: absent at collection time
- `RELEASE_SCOPE.json` SHA-256:
  `6ffa2f14015db29705658d4bd328ea6fc4ab8a3daf924fcda771dfd142d1a120`
- `authority/DECLARED_SCOPE.json` SHA-256:
  `19f0510882775490e3cb94892f4e26064247a01e27803086ed324552406a5d4f`
- required AD APIs: 35

Original implementation:

- repo: `https://github.com/silx-kit/pyFAI.git`
- version/tag: `2026.5.0` / `v2026.05`
- commit: `21e00b81a8240fc1236432794d7f82d5fa005345`
- tree: `80de95ae77da660f46685035a84cf2856150e866`
- wheel SHA-256:
  `db3b7674b5a81c6260c94b6eb732fa52d11600d6f78d5fd209cc1dc813a687ce`

AD implementation status:

- a current GitLab project exists and its default-branch commit was recorded
  during discovery;
- source was not checked out or inspected, as required by the Problem repo
  boundary;
- Candidate imports/calls: 0/0.

Branch names are discovery pointers only. A Task or upstream change requires an
explicit commit/tree/hash update and complete fresh replay.

## Environment

- Python 3.13.12
- pyFAI 2026.5.0
- NumPy 2.5.2
- SciPy 1.18.1
- the complete observed dependency list is frozen under `environment/`.

The local environment is `.venv`; it is a working artifact and not committed
scientific evidence.

## Carried run order

```bash
python integration/runtests.py
```

The original collection workspace also ran API-wide and profile-reconstruction
runners, but their source and `sichuan2` results are absent from this branch.
The recorded inventory/counts remain provenance metadata, not a runnable claim
of this MR. Candidate-bound commands are in `candidate-public-v1/README.md`.
