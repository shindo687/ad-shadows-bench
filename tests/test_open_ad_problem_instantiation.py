from __future__ import annotations

from pathlib import Path

import pytest

from tools.validate_open_ad_problem import (
    instantiate_template,
    main,
    validate_problem,
)


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "open-ad-problem"


VALUES = {
    "SOFTWARE": "ExampleSolver",
    "VERSION": "1.2.3",
    "REPOSITORY": "https://example.org/example-solver.git",
    "REVISION": "0123456789abcdef0123456789abcdef01234567",
    "LICENSE": "BSD-3-Clause",
}


def write_instantiated_problem(destination: Path) -> None:
    destination.mkdir()
    for source in TEMPLATE.iterdir():
        rendered = instantiate_template(source.read_text(encoding="utf-8"), VALUES)
        if source.name == "REFERENCES.md":
            rendered = (
                rendered.replace(
                    "{{PINNED_SOURCE_URL}}",
                    "https://example.org/example-solver/tree/0123456",
                )
                .replace("{{DOCUMENTATION_URL}}", "https://example.org/docs")
                .replace("{{API_REFERENCE_URL}}", "https://example.org/docs/api")
                .replace("{{EXAMPLES_URL}}", "https://example.org/docs/examples")
            )
        (destination / source.name).write_text(rendered, encoding="utf-8")


def test_exact_instantiation_passes(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)

    assert validate_problem(problem) == []


def test_current_pipeline_rejects_legacy_problem_when_v1_is_expected(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)

    errors = validate_problem(
        problem, expected_template_id="open-ad-problem-v1"
    )

    assert errors == [
        "problem.toml template_id 'open-ad-problem' does not match expected "
        "'open-ad-problem-v1'"
    ]


@pytest.mark.parametrize("filename", ["README.md", "README.en.md"])
def test_extra_free_form_readme_text_is_rejected(tmp_path: Path, filename: str):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    readme = problem / filename
    readme.write_text(
        readme.read_text(encoding="utf-8")
        + "\n## Package-specific contract invented by the author\n\nExtra rule.\n",
        encoding="utf-8",
    )

    errors = validate_problem(problem)

    assert any(filename in error and "canonical template" in error for error in errors)


def test_crlf_readme_is_not_exact_byte_instantiation(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    readme = problem / "README.md"
    readme.write_bytes(readme.read_bytes().replace(b"\n", b"\r\n"))

    errors = validate_problem(problem)

    assert any(
        "README.md" in error and "canonical template" in error for error in errors
    )


def test_deleted_or_rewritten_shared_clause_is_rejected(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    readme = problem / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8").replace(
            "复用不是硬性要求；", "应始终重写原软件；"
        ),
        encoding="utf-8",
    )

    errors = validate_problem(problem)

    assert any(
        "README.md" in error and "canonical template" in error for error in errors
    )


def test_unresolved_required_placeholder_is_rejected(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    problem_toml = problem / "problem.toml"
    problem_toml.write_text(
        problem_toml.read_text(encoding="utf-8").replace(
            VALUES["REVISION"], "{{REVISION}}"
        ),
        encoding="utf-8",
    )

    errors = validate_problem(problem)

    assert any("unresolved placeholder" in error for error in errors)


def test_extra_top_level_directory_is_rejected(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    (problem / "notes").mkdir()

    errors = validate_problem(problem)

    assert any("unexpected top-level entries: notes" in error for error in errors)


def test_required_name_must_be_a_regular_file(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    readme = problem / "README.md"
    readme.unlink()
    readme.mkdir()

    errors = validate_problem(problem)

    assert any("README.md must be a regular file" in error for error in errors)


def test_required_file_must_not_be_a_symlink(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    outside = tmp_path / "outside.md"
    outside.write_bytes((problem / "README.md").read_bytes())
    (problem / "README.md").unlink()
    (problem / "README.md").symlink_to(outside)

    errors = validate_problem(problem)

    assert any("README.md must not be a symlink" in error for error in errors)


def test_invalid_utf8_returns_deterministic_error(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    (problem / "README.md").write_bytes(b"\xff\xfe")

    errors = validate_problem(problem)

    assert any("README.md is not valid UTF-8" in error for error in errors)


def test_invalid_utf8_references_cannot_skip_placeholder_scan(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    (problem / "REFERENCES.md").write_bytes(b"\xff\xfe")

    errors = validate_problem(problem)

    assert any("REFERENCES.md is not valid UTF-8" in error for error in errors)


def test_unreadable_problem_root_returns_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    resolved = problem.resolve()
    original_iterdir = Path.iterdir

    def denied_iterdir(path: Path):
        if path == resolved:
            raise PermissionError("denied by test")
        return original_iterdir(path)

    monkeypatch.setattr(Path, "iterdir", denied_iterdir)

    errors = validate_problem(problem)

    assert any("problem root is unreadable" in error for error in errors)


def test_cli_cannot_replace_canonical_template(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    with pytest.raises(SystemExit) as raised:
        main([str(problem), "--template-root", str(problem)])

    assert raised.value.code == 2


def test_references_remain_free_form_after_placeholders_resolve(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    (problem / "REFERENCES.md").write_text(
        "# References\n\n- A package-specific open paper.\n", encoding="utf-8"
    )

    assert validate_problem(problem) == []


def test_problem_toml_boolean_cannot_be_replaced_by_integer(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    problem_toml = problem / "problem.toml"
    problem_toml.write_text(
        problem_toml.read_text(encoding="utf-8").replace(
            "installable_package = true", "installable_package = 1"
        ),
        encoding="utf-8",
    )

    errors = validate_problem(problem)

    assert "problem.toml does not semantically instantiate canonical template" in errors


def test_library_api_cannot_replace_canonical_template(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)

    with pytest.raises(TypeError):
        validate_problem(problem, problem)


def test_problem_root_resolve_failure_is_deterministic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    original_resolve = Path.resolve

    def denied_resolve(path: Path, *args, **kwargs):
        if path == problem:
            raise PermissionError("resolve denied by test")
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", denied_resolve)

    errors = validate_problem(problem)

    assert any("problem root cannot be resolved" in error for error in errors)


def test_self_referential_problem_root_symlink_is_rejected(tmp_path: Path):
    loop = tmp_path / "loop"
    loop.symlink_to("loop")

    errors = validate_problem(loop)

    assert any("problem root cannot be resolved" in error for error in errors)


def test_multiple_placeholder_errors_have_stable_filename_order(tmp_path: Path):
    problem = tmp_path / "problem"
    write_instantiated_problem(problem)
    filenames = ("README.en.md", "README.md", "REFERENCES.md", "problem.toml")
    for filename in filenames:
        path = problem / filename
        path.write_text(
            path.read_text(encoding="utf-8") + "\n# {{BROKEN_PLACEHOLDER}}\n",
            encoding="utf-8",
        )

    errors = validate_problem(problem)
    placeholder_errors = [
        error for error in errors if "has unresolved placeholder(s)" in error
    ]

    assert placeholder_errors == [
        f"{filename} has unresolved placeholder(s): {{{{BROKEN_PLACEHOLDER}}}}"
        for filename in filenames
    ]


def test_problem_author_requires_mechanical_template_conformance():
    author = (ROOT / "skills/adct-problem-author/SKILL.md").read_text(encoding="utf-8")
    author_normalized = " ".join(author.split())

    for term in (
        "canonical `templates/open-ad-problem-v1`",
        "Exactly instantiate",
        "validate_open_ad_problem.py",
        "must not rewrite",
        "any error is a defect",
        "--expected-template-id open-ad-problem-v1",
        "bounded Problem preflight",
        "preflight `PASS`",
        "outside the four-file Problem tree",
        "new exact Problem identity",
        "does not retroactively invalidate",
        "explicitly rebinds",
        "mission or Host",
    ):
        assert term in author_normalized
