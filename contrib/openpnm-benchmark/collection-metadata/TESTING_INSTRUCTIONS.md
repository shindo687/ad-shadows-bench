# OpenPNM verification and replay status

## Shipped snapshot verification

From `contrib/openpnm-benchmark`, create the small pinned verifier environment
and run the focused suite:

```bash
python3.12 -m venv /tmp/openpnm-snapshot-verifier-v1
/tmp/openpnm-snapshot-verifier-v1/bin/python -m pip install \
  --requirement collection-metadata/requirements-snapshot-verifier.txt
cd integration/paper-workflows
/tmp/openpnm-snapshot-verifier-v1/bin/python -m unittest -v \
  test_snapshot_codec.py
```

This suite verifies that every committed collection JSON file uses standard
JSON and unique object keys. It also validates the three committed
paper-workflow snapshots against `snapshot-schema.json`, and separately tests
the codec's positive-infinity tag and duplicate-key rejection.

The production `read_snapshot` function is intentionally only a codec reader;
it does not claim schema validation for arbitrary caller-supplied files.

## OpenPNM numerical replay: not independently established

The collection records CPython 3.12.8 and OpenPNM 3.6.4, but it does not commit
the exact transitive dependency manifest or the `api/` trace/build helpers
referenced by an earlier draft. Consequently there is no declared runnable
OpenPNM numerical replay command in this revision.

The committed `expected.json`, `fresh-output.json`, `trace-output.json`, API
inventory, and coverage ledger are **author-stored and NOT independently
replayed or regenerated from a declared exact environment**. Do not regenerate
or replace expected values from an opportunistic current environment.

An upgrade to independently replayed evidence requires a successor revision
that commits a complete exact dependency lock (or immutable public image
digest), all invoked trace/build helpers, the replay command, and the resulting
independent run record. OpenPNM 3.6.4 alone is not treated as a complete
environment pin.
