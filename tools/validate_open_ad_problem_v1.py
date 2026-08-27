#!/usr/bin/env python3
"""Validate a Problem Repo against the final open-ad-problem-v1 contract."""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from validate_open_ad_problem import (
    PLACEHOLDER,
    REQUIRED_FILES,
    _authority_values,
    _first_difference,
    _load_problem_toml,
    _strictly_equal,
    instantiate_template,
)


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = ROOT / "templates" / "open-ad-problem-v1"
AUTHOR_LIST_FIELDS = ("constraints", "non_goals")


def _validate_author_list(problem: dict, field: str, errors: list[str]) -> None:
    value = problem.get(field)
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        errors.append(f"problem.toml {field} must be a list of non-empty strings")
        return
    for item in value:
        if PLACEHOLDER.search(item):
            errors.append(f"problem.toml {field} has unresolved placeholder")


def validate_problem_v1(problem_root: Path) -> list[str]:
    """Return deterministic conformance errors; an empty list means PASS."""

    try:
        problem_root = problem_root.resolve()
    except (OSError, RuntimeError) as exc:
        return [f"problem root cannot be resolved: {exc}"]
    try:
        template_root = TEMPLATE_ROOT.resolve()
    except (OSError, RuntimeError) as exc:
        return [f"canonical template root cannot be resolved: {exc}"]

    if not problem_root.is_dir():
        return [f"problem root does not exist: {problem_root}"]
    if not template_root.is_dir():
        return [f"template root does not exist: {template_root}"]

    errors: list[str] = []
    try:
        present = {path.name for path in problem_root.iterdir() if path.name != ".git"}
    except OSError as exc:
        return [f"problem root is unreadable: {exc}"]

    missing = sorted(REQUIRED_FILES - present)
    extra = sorted(present - REQUIRED_FILES)
    if missing:
        errors.append(f"missing required files: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level entries: {', '.join(extra)}")

    non_files = sorted(
        name
        for name in REQUIRED_FILES
        if (problem_root / name).exists() and not (problem_root / name).is_file()
    )
    for name in non_files:
        errors.append(f"{name} must be a regular file")
    symlinks = sorted(
        name for name in REQUIRED_FILES if (problem_root / name).is_symlink()
    )
    for name in symlinks:
        errors.append(f"{name} must not be a symlink")
    if missing or non_files or symlinks:
        return errors

    problem = _load_problem_toml(problem_root / "problem.toml", errors)
    values = _authority_values(problem, errors)
    for field in AUTHOR_LIST_FIELDS:
        _validate_author_list(problem, field, errors)
    if len(values) != 5:
        return errors

    try:
        template_problem_text = (
            (template_root / "problem.toml").read_bytes().decode("utf-8")
        )
        expected_problem = tomllib.loads(
            instantiate_template(template_problem_text, values)
        )
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        return errors + [f"canonical template problem.toml is invalid: {exc}"]

    for field in AUTHOR_LIST_FIELDS:
        if isinstance(problem.get(field), list):
            expected_problem[field] = problem[field]
    if not _strictly_equal(problem, expected_problem):
        errors.append(
            "problem.toml does not semantically instantiate canonical template"
        )

    for filename in ("README.md", "README.en.md"):
        try:
            template_text = (template_root / filename).read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"canonical template {filename} is unreadable: {exc}")
            continue
        expected = instantiate_template(template_text, values)
        try:
            actual_bytes = (problem_root / filename).read_bytes()
            actual = actual_bytes.decode("utf-8")
        except OSError as exc:
            errors.append(f"{filename} is unreadable: {exc}")
            continue
        except UnicodeError as exc:
            errors.append(f"{filename} is not valid UTF-8: {exc}")
            continue
        if actual_bytes != expected.encode("utf-8"):
            errors.append(
                f"{filename} does not exactly instantiate canonical template: "
                f"{_first_difference(expected, actual)}"
            )

    for filename in sorted(REQUIRED_FILES):
        try:
            text = (problem_root / filename).read_bytes().decode("utf-8")
        except OSError as exc:
            errors.append(f"{filename} is unreadable: {exc}")
            continue
        except UnicodeError as exc:
            errors.append(f"{filename} is not valid UTF-8: {exc}")
            continue
        unresolved = sorted(set(PLACEHOLDER.findall(text)))
        if unresolved:
            errors.append(
                f"{filename} has unresolved placeholder(s): {', '.join(unresolved)}"
            )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem_root", type=Path)
    args = parser.parse_args(argv)

    errors = validate_problem_v1(args.problem_root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {args.problem_root} instantiates {TEMPLATE_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
