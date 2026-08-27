---
name: adct-problem-author
description: Use when a research software AD mission needs a new or revised Problem Repo.
---

# ADCT Problem Author

## Inputs

The canonical `templates/open-ad-problem-v1` directory and the exact Host repository, version, commit, and license.

## Do

- Exactly instantiate the template in the stable `<software>-ad-problem` repository: `README.md`, `README.en.md`, `problem.toml`, `REFERENCES.md`, nothing else.
- Edit only `[original_software]`, `constraints`, and `non_goals` in `problem.toml`, and the pointer lists in `REFERENCES.md`. Both READMEs change only through the five placeholders; the Author must not rewrite, shorten, reorder, or append shared README text.
- `constraints`: objective external boundaries only (license, platform, data access, security, definite compute limits). `non_goals`: explicit, narrow exclusions.
- `REFERENCES.md`: discovery links to official material, papers, public research code, and real uses, plus one line each on what they evidence. Do not author workflow specifications, run recipes, inputs/outputs, scale, or acceptance cases there.

## Preflight

Run `python tools/validate_open_ad_problem.py --expected-template-id open-ad-problem-v1 <problem-repo>`; any error is a defect. Then run a bounded Problem preflight performed by the Author on the exact commit: confirm that the Host pin resolves, the license matches the pinned source, `constraints` are objective, `non_goals` are narrow, every pointer is real and its claimed evidentiary relevance/directness is checked, and `REFERENCES.md` contains only discovery pointers rather than workflow specifications, run recipes, inputs/outputs, scale, or acceptance cases. The preflight does not assess literature completeness and does not choose users, workflows, scope, API, route, or acceptance cases. It returns `PASS`, `MUST_FIX`, or `BLOCKED_INPUT`; attach the report unedited outside the four-file Problem tree.

## Anchor

Problem README.md is the product authority; the Author changes none of its shared wording.

## Do not

- Provide users, workflows, problem scale, API, differentiation route, or acceptance cases; the Author does not design the Candidate API.
- Use `constraints` or `non_goals` to prescribe API, route, or scope.
- Declare `problem_ready`; the Orchestrator records it only when the validator and preflight `PASS` both bind the same commit/tree.

## Output

A committed four-file Problem identity (commit, tree), plus external validator and bounded Problem preflight receipts bound to it. Every revision creates a new exact Problem identity and needs fresh checks; a later template does not retroactively invalidate an accepted historical Problem, and downstream work stays bound to that identity until it explicitly rebinds. A changed mission or Host pin invalidates dependent preparation and evidence.
