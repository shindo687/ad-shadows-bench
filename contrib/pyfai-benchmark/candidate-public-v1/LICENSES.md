# Licenses and redistribution boundary

- pyFAI 2026.5.0 is MIT-licensed. It is imported at runtime; no pyFAI source or
  wheel is copied into this Candidate-bound directory.
- pyFAI-AD is MIT-licensed by its Candidate repository. The exact wheel is an
  execution input and is not committed here.
- JAX/JAXlib are Apache-2.0; NumPy and SciPy are BSD-3-Clause. They are runtime
  dependencies and are not vendored here.
- `adapter.py`, the runners, checker, schemas, prose, frozen synthetic cases,
  and numeric receipts are benchmark material authored for this repository.
  They copy no Candidate implementation and no Examiner material.
- Third-party paper/project inputs in the parent original-software collection
  retain their own source records, manifests, and embedded licenses. They are
  not inputs to the Candidate-bound correctness or utility run.
- The unused XPAD-distortion and MX-Ceria notebook/data bundles are excluded
  from this branch because their redistribution authority was not closed here;
  no license or reproduction claim is made for those omitted assets.

This file records provenance and dependency licenses; it does not broaden any
upstream redistribution grant.
