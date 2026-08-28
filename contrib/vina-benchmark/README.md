# AutoDock Vina historical evidence snapshot

This directory is a **non-runnable historical evidence snapshot** sanitized
from source commit `8e94556d371234a479acd6ba7513f3cd6685fed3`.
It preserves selected public inputs, stored outputs, provenance/license
pointers, and source claim files. It does not deliver a complete executable
paper case, a replay-ready environment, or all source-commit runners/assets.

Current delivery boundary:

- runnable cases: **none**;
- original-Host replay during sanitation: `NOT_RUN`;
- Candidate imports/calls/runs during sanitation: `0/0/0`;
- stored `PARTIAL` and historical result records are preserved as source
  evidence, not revalidated or promoted;
- retained Python files are historical source artifacts and must not be treated
  as runnable entry points.

Absent source runners:

- `paper/paper-1162457460435320832-hthq-ten-target-screen/runtests.py`
- `paper/paper-864979936962674891-vina-gpu2-ripk-screen/runtests.py`
- `paper/paper-885126591464604320-ac2-vina-pdbbind/runtests.py`

The retained Webina `runtests.py` is also non-runnable in this snapshot because
its required `inputs/webina-paper-assets-3fd87d2c.tar.gz` was removed. The
retained Vina-GPU `case_runner.py` is not an entry point and its required
`input/vina-gpu2-paper-assets-342dd8a8.tar.gz` and wrapper are absent. Other
missing runtime inputs and tools are enumerated in
`collection-metadata/SANITIZED_MANIFEST.json`.

Run only the repository-hygiene verifier:

```bash
python contrib/vina-benchmark/tests/test_sanitized_collection.py
```

That command validates the fail-closed snapshot boundary. It does not execute
AutoDock Vina or a Candidate.
