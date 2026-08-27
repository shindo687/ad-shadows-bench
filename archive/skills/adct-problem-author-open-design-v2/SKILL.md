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

Start from the canonical `templates/open-ad-problem` directory and exactly
instantiate it. In `README.md` and `README.en.md`, replace only the declared
software/Host placeholders. Preserve the shared wording, headings, module
order, and acceptance clauses byte-for-byte; the Author must not rewrite,
shorten, reorder, remove, or append package-specific normative README text.
Put software-specific documentation, literature, applications, and discovery
context in `REFERENCES.md`. If a genuinely reusable product requirement is
missing, revise and review the central template first instead of creating a
one-package contract variant.

The README owns mission, users, desired capability improvement, design
principles, the required contents and purpose of `DEVELOPMENT.md`, minimum
delivery, acceptance boundaries, and non-goals. Make the brief self-contained
for an autonomous Solver and every later reviewer. Sources and workflow seeds
are discovery evidence, not implementation cases or acceptance.

Pin the Host repository/version/commit and license. Describe outcomes in domain
language. The Author does not design the Candidate API, derivative layout,
implementation language, route, package architecture, or hidden tests.

Before requesting review, run
`python tools/validate_open_ad_problem.py <problem-repo>`. A nonconforming
README, unresolved placeholder, extra top-level file, or divergent
`problem.toml` is not ready for review.

Every revision creates a new exact Problem identity and requires fresh Problem
Review. A later central template does not retroactively invalidate an already
accepted historical Problem. Existing downstream work remains bound to that
exact accepted identity until it explicitly rebinds to a reviewed successor.
If the mission or Host changes, invalidate and rebuild the dependent design,
Examiner preparation, or Candidate evidence as applicable. A structural-only
template migration preserves unaffected historical lanes; never relabel their
old evidence as evidence for the successor.

Return a committed four-file identity ready for fresh Problem Review. Mark
`problem_ready` only after that independent review accepts the exact commit.
Do not claim Candidate, Benchmark, Examiner, or registration acceptance.
