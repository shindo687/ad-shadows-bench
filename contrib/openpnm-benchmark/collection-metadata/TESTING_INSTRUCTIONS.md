# OpenPNM replay instructions

Run:

```bash
environment/.venv/bin/python api/build_inventory.py
environment/.venv/bin/python integration/original-workflows/runtests.py \
  --json-out integration/original-workflows/fresh-output.json
environment/.venv/bin/python api/trace_integration.py \
  --inventory API_INVENTORY.json \
  --integration integration/original-workflows/runtests.py \
  --output results/integration-api-trace.json \
  --integration-output integration/original-workflows/trace-output.json
environment/.venv/bin/python api/build_coverage_ledger.py
```

Paper expansion replay:

```bash
environment/.venv/bin/python integration/paper-workflows/runtests.py \
  --json-out integration/paper-workflows/fresh-output.json
environment/.venv/bin/python api/trace_integration.py \
  --inventory API_INVENTORY.json \
  --integration integration/paper-workflows/runtests.py \
  --output results/paper-api-trace.json \
  --integration-output integration/paper-workflows/trace-output.json
environment/.venv/bin/python api/build_coverage_ledger.py
```

All expected values come from unmodified OpenPNM 3.6.4, with analytic
conservation/profile assertions added where available. `COVERAGE_LEDGER.json`
uses original qualified APIs as its denominator and counts both direct and
runtime-observed transitive use.
The builder unions baseline and paper traces. Bundled tests are not used in the
paper-derived increment.
