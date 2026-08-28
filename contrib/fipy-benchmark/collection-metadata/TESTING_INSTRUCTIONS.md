# FiPy fixture instructions

Create an isolated environment and install
`contrib/fipy-benchmark/environment/requirements.txt`. From the repository
root, run:

```bash
python3 contrib/fipy-benchmark/integration/fipy-host-workflows/runtests.py \
  --output /tmp/fipy-original-host-output.json
```

The command must print `FiPy original-host integration workflows PASS: 3/3`.
The emitted JSON must report `status: PASS`, `workflow_count: 3`, and Candidate
imports and calls equal to zero.

Run the single stored-output regression check:

```bash
python3 contrib/fipy-benchmark/integration/fipy-host-workflows/verify_stored_output.py \
  --fresh /tmp/fipy-original-host-output.json
```

It compares the full JSON structure and all stable fields. Numeric fields use
`rel_tol=1e-12` and `abs_tol=1e-12` for solver roundoff.

`integration/fipy-host-workflows/fresh-output.json` is the preserved exact
output from the source run. `wall_seconds` and `max_rss_kib` identify that run
and are expected to vary on a fresh execution; they are not acceptance or
performance fields.
