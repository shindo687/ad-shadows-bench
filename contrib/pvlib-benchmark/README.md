# pvlib Candidate-independent public replays

This directory contains original-pvlib material collected before an AD package
interface was selected. Candidate imports and calls are zero.

- `integration/official-workflows/` contains three bounded transformations of
  exact pvlib official examples, with upstream path/blob/URL bindings,
  transformation notes, and BSD-3-Clause attribution.
- `integration/task-entry/` contains a Task-shaped collection-local public
  seed. Exact Task source paths were unavailable in the delivered boundary, so
  this is explicitly not claimed as an authoritative Task-source mirror or as
  Task coverage.
- `environment/` contains a reviewed CPython 3.12/Linux x86_64 replay lock,
  hash-constrained dependencies, and the pinned pvlib source-archive hash.
- `collection-metadata/` preserves the earlier collection and coverage audit;
  those historical records require the larger, undelivered collection
  workspace and are not advertised as runnable from this directory.
- `paper/` records paper leads; there is no executable paper replay.

## Run the delivered public replays

From this directory, run:

```bash
./run_all.sh
```

The default bootstrap requires CPython 3.12 on Linux x86_64 and network access
for hash-verified public artifacts. It creates the ignored
`environment/.venv/`, verifies every dependency version, the pvlib source
archive binding, and selected pvlib module hashes, then runs both self-contained
replays. Fresh output goes to `environment/.venv/results/`; tracked
`expected.json` and historical `fresh-output.json` files are never overwritten.

To use a pre-provisioned exact environment, set `PYTHON_BIN`; the runners still
reject wrong platform, dependency versions, pvlib version, module hashes,
duplicate JSON keys, and non-finite JSON numbers.

The official frozen-output protocol compares JSON structure, strings, integers,
and booleans exactly. Only explicitly reviewed case float fields receive a
maximum 2-ULP allowance on the pinned fresh-freeze stack. This is neither a
derivative tolerance nor a Candidate acceptance tolerance.

These public replays do not establish paper reproduction, AD correctness,
Candidate performance, package acceptance, or coverage of pvlib as a whole.
