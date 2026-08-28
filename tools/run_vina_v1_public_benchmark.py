#!/usr/bin/env python3
"""Run the Candidate-bound public Vina v1 compatibility/correctness gate.

This runner checks every identifier in Sihan's 28-entry public value contract.
Unsupported products remain explicit. The four applicable explicit local-scalar
entries use the frozen Candidate-independent XS-typed flat-edge fixture built by
the exact original Host parser/source. Ordinary PDBQT is never typed by this
runner or adapter.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any
import zipfile


ROOT = Path(__file__).parents[1].resolve()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_MANIFEST = ROOT / "benchmark" / "vina-v1-public-value-adapter.json"
ADAPTER_PATH = ROOT / "adapters" / "vina_v1_public.py"
SPEC_PATH = ROOT / "docs" / "problems" / "adbc-vina-v1-public-value-adapter.md"


class ContractError(RuntimeError):
    """The pinned public input or installed Candidate differs from authority."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path) -> Any:
    def reject_constant(token: str) -> None:
        raise ValueError(f"non-finite JSON constant {token!r} in {path}")

    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def _write_json(path: Path, payload: Any) -> None:
    encoded = json.dumps(
        payload,
        allow_nan=False,
        indent=2,
        sort_keys=True,
    ) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(encoded, encoding="utf-8")
    temporary.replace(path)


def _git_identity(path: Path) -> dict[str, str]:
    def git(*arguments: str) -> str:
        completed = subprocess.run(
            ["git", "-C", str(path), *arguments],
            check=True,
            capture_output=True,
            text=True,
        )
        return completed.stdout.strip()

    return {
        "commit": git("rev-parse", "HEAD"),
        "tree": git("rev-parse", "HEAD^{tree}"),
        "status_porcelain": git("status", "--short"),
    }


def _require_identity(label: str, observed: dict[str, str], expected: dict[str, Any]) -> None:
    for field in ("commit", "tree"):
        if observed[field] != expected[field]:
            raise ContractError(
                f"{label} {field} differs: {observed[field]} != {expected[field]}"
            )
    if observed["status_porcelain"]:
        raise ContractError(f"{label} checkout is not clean")


def _verify_installed_wheel(wheel: Path, authority: dict[str, Any]) -> dict[str, Any]:
    if _sha256(wheel) != authority["artifact_sha256"]:
        raise ContractError("Candidate wheel SHA-256 differs from manifest")
    distribution = metadata.distribution(authority["package"])
    if distribution.version != authority["version"]:
        raise ContractError("installed Candidate version differs from manifest")

    import vina_ad

    package_root = Path(vina_ad.__file__).resolve().parent
    distribution_root = Path(distribution.locate_file("vina_ad")).resolve()
    if package_root != distribution_root:
        raise ContractError("imported Candidate is not the installed distribution")
    if any(root in package_root.parents for root in (Path.cwd().resolve(),)):
        # The caller should run from a neutral directory or an installed-wheel
        # venv. A source-tree import would not bind the supplied artifact.
        raise ContractError("Candidate was imported from the current source tree")
    for name in authority_calls(authority):
        if not hasattr(vina_ad, name):
            raise ContractError(f"Candidate root package does not export {name}")

    checked: list[str] = []
    with zipfile.ZipFile(wheel) as archive:
        for member in sorted(
            name for name in archive.namelist()
            if name.startswith("vina_ad/") and name.endswith(".py")
        ):
            installed = package_root / Path(member).relative_to("vina_ad")
            if not installed.is_file() or installed.read_bytes() != archive.read(member):
                raise ContractError(f"installed Candidate byte mismatch: {member}")
            checked.append(member)
    if not checked:
        raise ContractError("Candidate wheel contains no vina_ad Python modules")
    return {
        "artifact_sha256": authority["artifact_sha256"],
        "installed_package_root": str(package_root),
        "installed_python_files_byte_checked": checked,
        "version": distribution.version,
    }


def authority_calls(authority: dict[str, Any]) -> tuple[str, ...]:
    del authority
    return ("PairSystem", "score_and_grad", "score_pair_system")


def _validate_manifest(manifest: dict[str, Any]) -> None:
    if manifest.get("schema_version") != "adbc-vina-v1-public-adapter-manifest-v2":
        raise ContractError("unsupported adapter manifest schema_version")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != 28:
        raise ContractError("adapter manifest must contain exactly 28 entries")
    identifiers = [entry.get("entry_id") for entry in entries]
    if len(set(identifiers)) != 28 or any(not isinstance(item, str) for item in identifiers):
        raise ContractError("adapter manifest entry_id values must be 28 unique strings")
    counts: dict[str, int] = {}
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    if counts != {
        "applicable_public_fixture": 4,
        "not_applicable_product_mismatch": 6,
        "not_applicable_public_surface": 18,
    }:
        raise ContractError("adapter manifest support classification differs")


def _verify_typed_fixture(
    manifest: dict[str, Any],
    groundtruth: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    authority = manifest["authorities"]["public_xs_fixture"]
    path = ROOT / authority["relative_path"]
    if _sha256(path) != authority["sha256"]:
        raise ContractError("public XS fixture SHA-256 differs from manifest")
    fixture = _load_json(path)
    if fixture.get("schema_version") != authority["schema_version"]:
        raise ContractError("public XS fixture schema_version differs")
    required = {
        "atom_sources",
        "graph_counts",
        "host_oracle",
        "pair_sources",
        "pairs",
        "provenance",
        "torsions",
        "xs_types",
        "xyz",
    }
    missing = sorted(required - set(fixture))
    if missing:
        raise ContractError(f"public XS fixture is missing keys: {missing}")
    counts = fixture["graph_counts"]
    if counts != {
        "active_edges": 1618,
        "grid_typed_atoms": 4134,
        "movable_typed_atoms": 19,
        "typed_atoms": 4153,
    }:
        raise ContractError("public XS fixture graph counts differ")
    if not (
        len(fixture["xyz"])
        == len(fixture["xs_types"])
        == len(fixture["atom_sources"])
        == counts["typed_atoms"]
    ):
        raise ContractError("public XS fixture atom array lengths differ")
    if not (
        len(fixture["pairs"])
        == len(fixture["pair_sources"])
        == counts["active_edges"]
    ):
        raise ContractError("public XS fixture edge array lengths differ")
    if fixture["torsions"] != 0:
        raise ContractError("local explicit fixture must not apply score normalization")

    provenance = fixture["provenance"]
    for label, expected in (
        ("Host", manifest["authorities"]["host"]),
        ("collaborator", manifest["authorities"]["collaborator"]),
        ("paper fixture", manifest["authorities"]["paper_fixture"]),
    ):
        key = {
            "Host": "host",
            "collaborator": "collaborator_groundtruth",
            "paper fixture": "paper_fixture",
        }[label]
        observed = provenance[key]
        for field in ("commit", "tree"):
            if observed[field] != expected[field]:
                raise ContractError(f"fixture {label} {field} differs")

    record = groundtruth["records"][0]
    for family in ("vina", "vinardo"):
        oracle = fixture["host_oracle"][family]
        gradients = oracle["host_movable_cartesian_gradient"]
        if len(gradients) != counts["movable_typed_atoms"]:
            raise ContractError(f"fixture {family} Host gradient length differs")
        indices = [item["fixture_index"] for item in gradients]
        if len(set(indices)) != len(indices) or any(
            not isinstance(index, int) or not 0 <= index < counts["typed_atoms"]
            for index in indices
        ):
            raise ContractError(f"fixture {family} Host gradient indices differ")
        for key in ("local_explicit", "left_local_explicit"):
            expected = float(record["families_frozen"][family][key])
            observed = float(
                oracle[
                    "frozen_groundtruth_local_explicit"
                    if key == "local_explicit"
                    else "frozen_groundtruth_left_local_explicit"
                ]
            )
            if not math.isclose(observed, expected, rel_tol=0.0, abs_tol=1e-12):
                raise ContractError(f"fixture {family} {key} oracle differs")
        if not math.isclose(
            float(oracle["host_table_eval_deriv_local_explicit"]),
            float(record["families_frozen"][family]["local_explicit"]),
            rel_tol=0.0,
            abs_tol=1e-12,
        ):
            raise ContractError(f"fresh fixture {family} Host value differs")

    return fixture, {
        "relative_path": authority["relative_path"],
        "schema_version": fixture["schema_version"],
        "sha256": _sha256(path),
    }


def _verify_public_inputs(
    manifest: dict[str, Any],
    candidate_repo: Path,
    collaborator_repo: Path,
    paper_repo: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    authorities = manifest["authorities"]
    candidate_identity = _git_identity(candidate_repo)
    collaborator_identity = _git_identity(collaborator_repo)
    paper_identity = _git_identity(paper_repo)
    _require_identity("Candidate", candidate_identity, authorities["candidate"])
    _require_identity("collaborator", collaborator_identity, authorities["collaborator"])
    _require_identity("paper fixture", paper_identity, authorities["paper_fixture"])

    collaborator = authorities["collaborator"]
    groundtruth_path = collaborator_repo / collaborator["groundtruth_relative_path"]
    baseline_path = collaborator_repo / collaborator["fd_baseline_relative_path"]
    for label, path, digest in (
        ("ground truth", groundtruth_path, collaborator["groundtruth_sha256"]),
        ("FD baseline", baseline_path, collaborator["fd_baseline_sha256"]),
    ):
        if _sha256(path) != digest:
            raise ContractError(f"collaborator {label} SHA-256 differs")

    groundtruth = _load_json(groundtruth_path)
    if groundtruth["host"]["commit"] != authorities["host"]["commit"]:
        raise ContractError("ground truth Host commit differs from manifest")
    record = groundtruth["records"][0]
    fixture = groundtruth["fixture"]
    receptor = paper_repo / fixture["receptor_relative_path"]
    ligand = paper_repo / (
        "samples/1gpn/decoys/1gpn_" + record["ligand_suffix"] + ".pdbqt"
    )
    if _sha256(receptor) != fixture["receptor_sha256"]:
        raise ContractError("paper receptor SHA-256 differs from ground truth")
    if _sha256(ligand) != record["ligand_sha256"]:
        raise ContractError("paper ligand SHA-256 differs from ground truth")

    typed_fixture, fixture_identity = _verify_typed_fixture(manifest, groundtruth)
    inputs = {
        "candidate_repo": candidate_identity,
        "collaborator_repo": collaborator_identity,
        "fd_baseline_sha256": _sha256(baseline_path),
        "groundtruth_sha256": _sha256(groundtruth_path),
        "paper_fixture_repo": paper_identity,
        "paper_ligand_sha256": _sha256(ligand),
        "paper_receptor_sha256": _sha256(receptor),
        "public_xs_fixture": fixture_identity,
    }
    return groundtruth, inputs, typed_fixture


def _run_entries(
    manifest: dict[str, Any],
    groundtruth: dict[str, Any],
    typed_fixture: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from adapters import vina_v1_public

    tolerance = manifest["correctness"]
    record = groundtruth["records"][0]
    results: list[dict[str, Any]] = []
    for entry in manifest["entries"]:
        result = {
            "entry_id": entry["entry_id"],
            "reason_code": entry["reason_code"],
            "status": entry["status"],
        }
        if entry["status"] != "applicable_public_fixture":
            results.append(result)
            continue

        observed, coordinate_gradient = (
            vina_v1_public.score_and_coordinate_gradient(
                typed_fixture, entry["family"]
            )
        )
        expected = float(
            record["families_frozen"][entry["family"]][entry["host_value_key"]]
        )
        absolute_error = abs(observed - expected)
        value_passed = math.isclose(
            observed,
            expected,
            rel_tol=float(tolerance["applicable_rtol"]),
            abs_tol=float(tolerance["applicable_atol"]),
        )
        host_gradient_rows = typed_fixture["host_oracle"][entry["family"]][
            "host_movable_cartesian_gradient"
        ]
        gradient_indices = [
            item["fixture_index"] for item in host_gradient_rows
        ]
        host_gradient = [item["gradient"] for item in host_gradient_rows]
        selected_gradient = coordinate_gradient[gradient_indices]
        gradient_delta = selected_gradient - host_gradient
        gradient_max_abs_error = float(abs(gradient_delta).max())
        gradient_rms_error = float((gradient_delta**2).mean() ** 0.5)
        gradient_passed = bool(
            all(
                math.isclose(
                    float(observed_component),
                    float(expected_component),
                    rel_tol=float(tolerance["applicable_gradient_rtol"]),
                    abs_tol=float(tolerance["applicable_gradient_atol"]),
                )
                for observed_row, expected_row in zip(
                    selected_gradient, host_gradient, strict=True
                )
                for observed_component, expected_component in zip(
                    observed_row, expected_row, strict=True
                )
            )
        )
        passed = value_passed and gradient_passed
        fixture_authority = manifest["authorities"]["public_xs_fixture"]
        host_exact_direct = float(
            typed_fixture["host_oracle"][entry["family"]][
                "host_exact_direct_pair_value"
            ]
        )
        result.update({
            "absolute_error": absolute_error,
            "candidate_minus_host_exact_direct_pair_value": (
                observed - host_exact_direct
            ),
            "candidate_value": observed,
            "fixture_path": fixture_authority["relative_path"],
            "fixture_sha256": fixture_authority["sha256"],
            "gradient_checked_coordinate_count": len(gradient_indices) * 3,
            "gradient_max_abs_error": gradient_max_abs_error,
            "gradient_pass": gradient_passed,
            "gradient_rms_error": gradient_rms_error,
            "host_value": expected,
            "host_exact_direct_pair_value": host_exact_direct,
            "reason_code": "value_and_gradient_within_frozen_windows" if passed else (
                "value_and_gradient_outside_frozen_windows"
                if not value_passed and not gradient_passed
                else "value_outside_frozen_window"
                if not value_passed
                else "gradient_outside_frozen_window"
            ),
            "status": "pass" if passed else "fail",
            "value_pass": value_passed,
        })
        results.append(result)

    counts: dict[str, int] = {}
    for result in results:
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    checked = counts.get("pass", 0) + counts.get("fail", 0)
    value_passed = sum(result.get("value_pass") is True for result in results)
    gradient_passed = sum(
        result.get("gradient_pass") is True for result in results
    )
    correctness_pass = checked == 4 and counts.get("fail", 0) == 0
    summary = {
        "applicable": 4,
        "counts_by_status": counts,
        "gradient_checked": checked,
        "gradient_passed": gradient_passed,
        "public_correctness_pass": correctness_pass,
        "status": "public_correctness_pass" if correctness_pass else "public_correctness_fail",
        "total_contract_entries": len(results),
        "value_checked": checked,
        "value_passed": value_passed,
    }
    return results, summary


def _utility_result(manifest: dict[str, Any], correctness_pass: bool, requested: bool) -> dict[str, Any]:
    families = []
    for item in manifest["utility_families"]:
        families.append({
            "family_id": item["family_id"],
            "status": item["initial_status"],
        })
    if not requested:
        execution = "not_requested"
    elif not correctness_pass:
        execution = "not_run_correctness_prerequisite_failed"
    else:
        # Correctness alone does not provide the paired same-product Host
        # central-FD timing arm required by the frozen utility spec.
        execution = "not_run_same_product_host_fd_dispatch_not_ready"
    return {
        "execution": execution,
        "families": families,
        "formal_timing_published": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-artifact", required=True, type=Path)
    parser.add_argument("--candidate-repo", required=True, type=Path)
    parser.add_argument("--collaborator-repo", required=True, type=Path)
    parser.add_argument("--paper-repo", required=True, type=Path)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--utility-smoke", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    manifest = _load_json(args.manifest)
    _validate_manifest(manifest)
    groundtruth, public_inputs, typed_fixture = _verify_public_inputs(
        manifest,
        args.candidate_repo.resolve(),
        args.collaborator_repo.resolve(),
        args.paper_repo.resolve(),
    )
    artifact = _verify_installed_wheel(
        args.candidate_artifact.resolve(),
        manifest["authorities"]["candidate"],
    )
    entries, correctness = _run_entries(
        manifest,
        groundtruth,
        typed_fixture,
    )

    payload = {
        "artifact": artifact,
        "correctness": correctness,
        "entries": entries,
        "environment": {
            "hostname": platform.node(),
            "jax": metadata.version("jax"),
            "jaxlib": metadata.version("jaxlib"),
            "numpy": metadata.version("numpy"),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "scipy": metadata.version("scipy"),
            "thread_environment": {
                key: os.environ.get(key)
                for key in manifest["formal_dispatch"]["thread_environment"]
            },
        },
        "implementation_inputs": {
            "adapter_sha256": _sha256(ADAPTER_PATH),
            "runner_sha256": _sha256(Path(__file__).resolve()),
            "spec_sha256": _sha256(SPEC_PATH),
        },
        "manifest_sha256": _sha256(args.manifest),
        "nonclaims": manifest["nonclaims"],
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "problem_id": manifest["problem_id"],
        "public_inputs": public_inputs,
        "schema_version": "adbc-vina-v1-public-adapter-result-v2",
        "utility": _utility_result(
            manifest,
            correctness["public_correctness_pass"],
            args.utility_smoke,
        ),
    }
    _write_json(args.output, payload)
    print(json.dumps(payload["correctness"], allow_nan=False, sort_keys=True))
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
