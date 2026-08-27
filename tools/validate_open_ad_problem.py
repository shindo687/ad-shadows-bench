#!/usr/bin/env python3
"""Validate that a Problem Repo exactly instantiates its canonical open AD template.

The template is selected by ``template_id`` in the Problem's ``problem.toml``:

* missing ``template_id``  -> ``templates/open-ad-problem`` (legacy)
* ``open-ad-problem-v1``   -> ``templates/open-ad-problem-v1`` (current)

Both READMEs must be byte-exact instantiations of the template with only the
five authority placeholders replaced. ``REFERENCES.md`` is free-form but must
resolve every placeholder. ``problem.toml`` must match the template exactly,
except that the v1 template additionally lets the Author fill the top-level
``constraints`` and ``non_goals`` string lists.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import tomllib
from pathlib import Path
from typing import Mapping


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = ROOT / "templates"
LEGACY_TEMPLATE_ID = "open-ad-problem"
TEMPLATE_IDS = {
    LEGACY_TEMPLATE_ID: TEMPLATE_ROOT / "open-ad-problem",
    "open-ad-problem-v1": TEMPLATE_ROOT / "open-ad-problem-v1",
}
DEFAULT_TEMPLATE = TEMPLATE_IDS[LEGACY_TEMPLATE_ID]
AUTHOR_LIST_FIELDS = {"open-ad-problem-v1": ("constraints", "non_goals")}
REQUIRED_FILES = {"README.md", "README.en.md", "REFERENCES.md", "problem.toml"}
PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")


def instantiate_template(text: str, values: Mapping[str, str]) -> str:
    """Replace the five authority placeholders used by normative files."""

    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    return text


def _first_difference(expected: str, actual: str) -> str:
    diff = difflib.unified_diff(
        expected.splitlines(),
        actual.splitlines(),
        fromfile="canonical-template",
        tofile="problem-repo",
        lineterm="",
        n=1,
    )
    lines = list(diff)
    return " | ".join(lines[:8]) if lines else "byte content differs"


def _load_problem_toml(path: Path, errors: list[str]) -> dict:
    try:
        return tomllib.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        errors.append(f"problem.toml is unreadable or invalid: {exc}")
        return {}


def _template_for(problem: dict, errors: list[str]) -> tuple[str, Path | None]:
    template_id = problem.get("template_id", LEGACY_TEMPLATE_ID)
    if not isinstance(template_id, str) or template_id not in TEMPLATE_IDS:
        errors.append(f"problem.toml template_id is not a canonical template: {template_id!r}")
        return str(template_id), None
    return template_id, TEMPLATE_IDS[template_id]


def _authority_values(problem: dict, errors: list[str]) -> dict[str, str]:
    original = problem.get("original_software")
    if not isinstance(original, dict):
        errors.append("problem.toml lacks [original_software]")
        return {}

    mapping = {
        "SOFTWARE": "name",
        "VERSION": "version",
        "REPOSITORY": "repository",
        "REVISION": "revision",
        "LICENSE": "license",
    }
    values: dict[str, str] = {}
    for placeholder, field in mapping.items():
        value = original.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"problem.toml original_software.{field} must be non-empty")
            continue
        if PLACEHOLDER.search(value):
            errors.append(
                f"problem.toml original_software.{field} has unresolved placeholder"
            )
        values[placeholder] = value
    return values


def _strictly_equal(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _strictly_equal(actual[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _strictly_equal(actual_item, expected_item)
            for actual_item, expected_item in zip(actual, expected, strict=True)
        )
    return actual == expected


def _check_author_lists(problem: dict, template_id: str, errors: list[str]) -> dict:
    """Validate Author-filled string lists and return problem with them reset."""

    checked = dict(problem)
    for field in AUTHOR_LIST_FIELDS.get(template_id, ()):
        value = problem.get(field)
        if not isinstance(value, list) or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            errors.append(f"problem.toml {field} must be a list of non-empty strings")
            continue
        if any(PLACEHOLDER.search(item) for item in value):
            errors.append(f"problem.toml {field} has unresolved placeholder")
        checked[field] = []
    return checked


def validate_problem(
    problem_root: Path, *, expected_template_id: str | None = None
) -> list[str]:
    """Return deterministic conformance errors; an empty list means PASS."""

    try:
        problem_root = problem_root.resolve()
    except (OSError, RuntimeError) as exc:
        return [f"problem root cannot be resolved: {exc}"]
    errors: list[str] = []

    if not problem_root.is_dir():
        return [f"problem root does not exist: {problem_root}"]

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
    template_id, template_root = _template_for(problem, errors)
    if template_root is None:
        return errors
    if expected_template_id is not None and template_id != expected_template_id:
        return errors + [
            f"problem.toml template_id {template_id!r} does not match expected "
            f"{expected_template_id!r}"
        ]
    try:
        template_root = template_root.resolve()
    except (OSError, RuntimeError) as exc:
        return errors + [f"canonical template root cannot be resolved: {exc}"]
    if not template_root.is_dir():
        return errors + [f"template root does not exist: {template_root}"]

    values = _authority_values(problem, errors)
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
    checked_problem = _check_author_lists(problem, template_id, errors)
    if not _strictly_equal(checked_problem, expected_problem):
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
        expected_bytes = expected.encode("utf-8")
        try:
            actual_bytes = (problem_root / filename).read_bytes()
            actual = actual_bytes.decode("utf-8")
        except OSError as exc:
            errors.append(f"{filename} is unreadable: {exc}")
            continue
        except UnicodeError as exc:
            errors.append(f"{filename} is not valid UTF-8: {exc}")
            continue
        if actual_bytes != expected_bytes:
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
    parser.add_argument(
        "--expected-template-id",
        choices=sorted(TEMPLATE_IDS),
        help="require this template identity instead of accepting any canonical one",
    )
    parser.add_argument("problem_root", type=Path)
    args = parser.parse_args(argv)

    errors = validate_problem(
        args.problem_root, expected_template_id=args.expected_template_id
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    problem = _load_problem_toml(args.problem_root / "problem.toml", [])
    template_id, template_root = _template_for(problem, [])
    print(f"PASS: {args.problem_root} exactly instantiates {template_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
