# pyFAI original-implementation automated test suite

This directory contains Candidate-independent tests for the pinned pyFAI
2026.5.0 original implementation.

Coverage is reported at two distinct levels:

- 35 required AD APIs defined by the Problem repo;
- the original software's reconciled public numerical API surface.

The primary inventory reconciles 588 Sphinx/runtime public callables in the 17
relevant public modules with 15 additional callable paths from the complete
37-family Task audit. Of those 603 APIs, 251 are continuous numerical and 352
are explicitly excluded as I/O, configuration, plotting, metadata, lifecycle,
or discrete topology.

Stored collection checkpoint from the source branch:

- author-side local record: 10/10 runners passed in the original collection
  workspace, but the API/benchmark runner directories are not carried by this
  branch and that count is not freshly reproducible here;
- author-side `sichuan2` record: the earlier 8-runner subset passed; those
  result files are not carried here and are not current branch evidence;
- local/cluster full FD gradient maximum absolute difference: `6.94e-14`;
- required AD APIs: 35/35 direct;
- original public numerical APIs: 190 direct + 26 transitive-only = 216/251
  comprehensive (86.06%);
- Task representative callable seed: 68/73 (93.15%), secondary only;
- carried integration workflows: 3/3, freshly replayed on DSW3 for MR !38;
- Candidate imports/calls: 0/0 on both platforms.

Start with `TESTING_INSTRUCTIONS.md`. Expected values are produced only by the
pinned original implementation. Candidate imports and calls remain zero.
