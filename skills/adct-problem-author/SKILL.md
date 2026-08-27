---
name: adct-problem-author
description: Use when a research software AD mission needs a new or revised self-contained Problem Repo.
---

# ADCT Problem Author

## Role

Author the product contract, not its implementation. Work in the stable
`<software>-ad-problem` repository and keep exactly:

- `README.md`: normative human-readable product requirements;
- `README.en.md`: synchronized non-normative translation;
- `problem.toml`: exact Host identity, license, and minimal delivery flags;
- `REFERENCES.md`: official sources, primary literature, and workflow seeds.

The README owns mission, users, desired capability improvement, design
principles, the required contents and purpose of `DEVELOPMENT.md`, minimum
delivery, acceptance boundaries, and non-goals. Make the brief self-contained
for an autonomous Solver and every later reviewer. Sources and workflow seeds
are discovery evidence, not implementation cases or acceptance.

Pin the Host repository/version/commit and license. Describe outcomes in domain
language. The Author does not design the Candidate API, derivative layout,
implementation language, route, package architecture, or hidden tests.

Return a committed four-file identity ready for fresh Problem Review. Mark
`problem_ready` only after that independent review accepts the exact commit.
Do not claim Candidate, Benchmark, Examiner, or registration acceptance.
