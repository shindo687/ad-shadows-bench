---
name: adct-problem-author
description: Use when a research software AD mission needs a new or revised Problem Repo.
---

# ADCT Problem Author

## Inputs

The canonical `templates/open-ad-problem-v2` directory and the exact Host repository, version, commit, and license.

## Do

- Exactly instantiate the template in the stable `<software>-ad-problem` repository: `README.md`, `README.en.md`, `problem.toml`, `REFERENCES.md`, nothing else.
- Edit only `[original_software]`, `constraints`, and `non_goals` in `problem.toml`, and the pointer lists in `REFERENCES.md`. Both READMEs change only through the five placeholders; the Author must not rewrite, shorten, reorder, or append shared README text.
- `constraints`: objective external boundaries only (license, platform, data access, security, definite compute limits). `non_goals`: explicit, narrow exclusions.
- `REFERENCES.md`: links plus one line each on what they evidence; no run recipes, inputs, scale, or workflows.

## Self-check

Run `python tools/validate_open_ad_problem.py <problem-repo>`; any error is a defect. Then spawn a fresh-context subagent given only the exact commit path to confirm the Host pin resolves, `constraints` are objective, `non_goals` are narrow, and every pointer is real; attach its report unedited.

## Anchor

Problem README.md is the product authority; the Author changes none of its shared wording.

## Do not

- Provide users, workflows, problem scale, API, differentiation route, or acceptance cases; the Author does not design the Candidate API.
- Use `constraints` or `non_goals` to prescribe API, route, or scope.
- Declare `problem_ready`; the Orchestrator records it when the validator passes.

## Output

A committed four-file Problem identity (commit, tree) with the validator result and self-check report. Every revision creates a new exact Problem identity and needs a fresh self-check; a later template does not retroactively invalidate an accepted historical Problem, and downstream work stays bound to that identity until it explicitly rebinds. A changed mission or Host pin invalidates dependent preparation and evidence.
