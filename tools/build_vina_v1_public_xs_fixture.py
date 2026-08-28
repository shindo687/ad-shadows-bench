#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the public Vina v1 XS-typed flat-edge fixture from exact Host inputs.

The builder never imports or executes ``vina_ad``.  It compiles a small public
probe against the pinned original AutoDock Vina source, then lets Vina's own
PDBQT parser, XS typer, topology exclusions, conformation machinery, non-cache
edge rule, table evaluator, and derivative implementation produce the graph
and Host oracle.
"""

from __future__ import annotations

import argparse
import ctypes.util
import hashlib
import json
import math
from pathlib import Path
import subprocess
from typing import Any


ROOT = Path(__file__).parents[1].resolve()
CPP_PROBE = ROOT / "tools" / "vina_v1_public_xs_fixture_host.cpp"

HOST_COMMIT = "8eb40404f4f45608acb3b01427587ac049f27c1f"
HOST_TREE = "0652dd53597524a3f114d7b41d4356685bdd1203"
COLLABORATOR_COMMIT = "9faaf41f6bf036d1e9c5c11345f72ac76b0b9e27"
COLLABORATOR_TREE = "64ec5fb8103ed9854fb2f6380ebd8720c641a7d6"
PAPER_COMMIT = "dc8531fe0b5a9b4032e22a7304f18caa16653e67"
PAPER_TREE = "822dfcd4283d4dc8471d9629cf588cf8f8c2f6db"
GROUNDTRUTH_RELATIVE = Path(
    "ci/value-parity/vina-case-v2/host-groundtruth-v2.json"
)
GROUNDTRUTH_SHA256 = (
    "84b5e8cddc6070713b876eb24a47ad5878cf6fd4caf63c361b7376cab1bc4a0c"
)
EXPECTED_TYPED_ATOMS = 4153
EXPECTED_TYPED_MOVABLE_ATOMS = 19
EXPECTED_TYPED_GRID_ATOMS = 4134
EXPECTED_ACTIVE_EDGES = 1618

HOST_SOURCE_FILES = (
    "LICENSE",
    "src/lib/atom_constants.h",
    "src/lib/model.cpp",
    "src/lib/model.h",
    "src/lib/non_cache.cpp",
    "src/lib/non_cache.h",
    "src/lib/parse_pdbqt.cpp",
    "src/lib/parse_pdbqt.h",
    "src/lib/potentials.h",
    "src/lib/precalculate.h",
    "src/lib/vina.cpp",
    "src/lib/vina.h",
)


class FixtureError(RuntimeError):
    """An exact public input or independently generated Host value drifted."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _strict_load(path: Path) -> Any:
    def reject(token: str) -> None:
        raise ValueError(f"non-finite JSON constant {token!r} in {path}")

    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject)


def _strict_write(path: Path, payload: Any) -> None:
    encoded = json.dumps(
        payload, allow_nan=False, indent=2, sort_keys=True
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
        "status_porcelain": git("status", "--short"),
        "tree": git("rev-parse", "HEAD^{tree}"),
    }


def _require_identity(
    label: str,
    path: Path,
    expected_commit: str,
    expected_tree: str,
) -> dict[str, str]:
    observed = _git_identity(path)
    if observed["commit"] != expected_commit or observed["tree"] != expected_tree:
        raise FixtureError(f"{label} Git identity differs from the frozen authority")
    if observed["status_porcelain"]:
        raise FixtureError(f"{label} checkout must be clean")
    return observed


def _atom_record_count(path: Path) -> int:
    return sum(
        line.startswith(("ATOM  ", "HETATM"))
        for line in path.read_text(encoding="utf-8").splitlines()
    )


def _boost_link_argument(name: str) -> str:
    library = ctypes.util.find_library(name)
    if library is None:
        raise FixtureError(f"system linker cannot resolve {name}")
    return f"-Wl,-l:{library}"


def _compile_probe(host_repo: Path, build_dir: Path) -> Path:
    source_root = host_repo / "src" / "lib"
    source_names = (
        "ad4cache.cpp",
        "cache.cpp",
        "conf_independent.cpp",
        "coords.cpp",
        "grid.cpp",
        "model.cpp",
        "non_cache.cpp",
        "parse_pdbqt.cpp",
        "quaternion.cpp",
        "random.cpp",
        "szv_grid.cpp",
        "utils.cpp",
        "vina.cpp",
    )
    build_dir.mkdir(parents=True, exist_ok=True)
    executable = build_dir / "vina_v1_public_xs_fixture_host"
    command = [
        "g++",
        "-w",
        "-O2",
        "-DNDEBUG",
        "-std=c++11",
        '-DVERSION="8eb4040"',
        "-fvisibility=hidden",
        "-ffunction-sections",
        "-fdata-sections",
        f"-I{source_root}",
        str(CPP_PROBE),
        *(str(source_root / name) for name in source_names),
        _boost_link_argument("boost_filesystem"),
        _boost_link_argument("boost_serialization"),
        "-pthread",
        "-Wl,--gc-sections",
        "-o",
        str(executable),
    ]
    subprocess.run(command, check=True)
    return executable


def _run_probe(
    executable: Path,
    family: str,
    receptor: Path,
    ligand: Path,
    fixture: dict[str, Any],
    record: dict[str, Any],
) -> dict[str, Any]:
    center = fixture["map_center"]
    size = fixture["map_size"]
    conf = record["conf_a"]
    command = [
        str(executable),
        family,
        str(receptor),
        str(ligand),
        *(str(value) for value in center),
        *(str(value) for value in size),
        str(fixture["map_spacing"]),
        *(str(value) for value in conf["position"]),
        *(str(value) for value in conf["rotation_vector"]),
        str(conf["torsion"]),
        str(_atom_record_count(ligand)),
        str(_atom_record_count(receptor)),
    ]
    completed = subprocess.run(
        command, check=True, capture_output=True, text=True
    )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise FixtureError("Host probe did not return strict JSON") from error
    if payload.get("family") != family:
        raise FixtureError("Host probe family differs from request")
    return payload


def _require_finite(payload: Any) -> None:
    if isinstance(payload, float) and not math.isfinite(payload):
        raise FixtureError("fixture contains a non-finite float")
    if isinstance(payload, dict):
        for value in payload.values():
            _require_finite(value)
    elif isinstance(payload, list):
        for value in payload:
            _require_finite(value)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host-repo", required=True, type=Path)
    parser.add_argument("--collaborator-repo", required=True, type=Path)
    parser.add_argument("--paper-repo", required=True, type=Path)
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    host_repo = args.host_repo.resolve()
    collaborator_repo = args.collaborator_repo.resolve()
    paper_repo = args.paper_repo.resolve()
    host_identity = _require_identity(
        "Host", host_repo, HOST_COMMIT, HOST_TREE
    )
    collaborator_identity = _require_identity(
        "collaborator",
        collaborator_repo,
        COLLABORATOR_COMMIT,
        COLLABORATOR_TREE,
    )
    paper_identity = _require_identity(
        "paper fixture", paper_repo, PAPER_COMMIT, PAPER_TREE
    )

    groundtruth_path = collaborator_repo / GROUNDTRUTH_RELATIVE
    if _sha256(groundtruth_path) != GROUNDTRUTH_SHA256:
        raise FixtureError("collaborator Host groundtruth SHA-256 differs")
    groundtruth = _strict_load(groundtruth_path)
    if groundtruth["host"]["commit"] != HOST_COMMIT:
        raise FixtureError("groundtruth Host commit differs")
    if len(groundtruth["records"]) != 4:
        raise FixtureError("frozen collaborator groundtruth must contain four records")

    source_fixture = groundtruth["fixture"]
    record = groundtruth["records"][0]
    receptor = paper_repo / source_fixture["receptor_relative_path"]
    ligand = paper_repo / (
        "samples/1gpn/decoys/1gpn_" + record["ligand_suffix"] + ".pdbqt"
    )
    if _sha256(receptor) != source_fixture["receptor_sha256"]:
        raise FixtureError("receptor SHA-256 differs from groundtruth")
    if _sha256(ligand) != record["ligand_sha256"]:
        raise FixtureError("ligand SHA-256 differs from groundtruth")

    executable = _compile_probe(host_repo, args.build_dir.resolve())
    observed = {
        family: _run_probe(
            executable, family, receptor, ligand, source_fixture, record
        )
        for family in ("vina", "vinardo")
    }
    if observed["vina"]["graph"] != observed["vinardo"]["graph"]:
        raise FixtureError("Host Vina and Vinardo produced different typed graphs")

    graph = observed["vina"]["graph"]
    atoms = graph["atoms"]
    pairs = graph["pairs"]
    counts = {
        "active_edges": len(pairs),
        "grid_typed_atoms": sum(atom["bank"] == "grid" for atom in atoms),
        "movable_typed_atoms": sum(
            atom["bank"] == "movable" for atom in atoms
        ),
        "typed_atoms": len(atoms),
    }
    expected_counts = {
        "active_edges": EXPECTED_ACTIVE_EDGES,
        "grid_typed_atoms": EXPECTED_TYPED_GRID_ATOMS,
        "movable_typed_atoms": EXPECTED_TYPED_MOVABLE_ATOMS,
        "typed_atoms": EXPECTED_TYPED_ATOMS,
    }
    if counts != expected_counts:
        raise FixtureError(f"Host typed graph counts drifted: {counts}")
    if {pair["kind"] for pair in pairs} != {"movable_grid"}:
        raise FixtureError("record 0 unexpectedly contains non-grid active edges")

    oracle: dict[str, Any] = {}
    for family in ("vina", "vinardo"):
        family_values = record["families_frozen"][family]
        host_value = float(observed[family]["host_value"])
        absolute = float(family_values["local_explicit"])
        left = float(family_values["left_local_explicit"])
        if not math.isclose(host_value, absolute, rel_tol=0.0, abs_tol=1e-12):
            raise FixtureError(f"fresh {family} Host oracle differs from groundtruth")
        if not math.isclose(host_value, left, rel_tol=0.0, abs_tol=1e-12):
            raise FixtureError(f"fresh {family} left Host oracle differs")
        direct = float(observed[family]["host_exact_direct_pair_value"])
        oracle[family] = {
            "frozen_groundtruth_left_local_explicit": left,
            "frozen_groundtruth_local_explicit": absolute,
            "host_exact_direct_pair_value": direct,
            "host_movable_cartesian_gradient": observed[family][
                "host_movable_gradient"
            ],
            "host_table_eval_deriv_local_explicit": host_value,
            "host_table_minus_exact_value": host_value - direct,
        }

    fixture_payload = {
        "atom_sources": [
            {"bank": atom["bank"], "host_index": atom["host_index"]}
            for atom in atoms
        ],
        "graph_counts": counts,
        "host_oracle": oracle,
        "pair_sources": [
            {
                "host_a": pair["host_a"],
                "host_b": pair["host_b"],
                "kind": pair["kind"],
            }
            for pair in pairs
        ],
        "pairs": [[pair["a"], pair["b"]] for pair in pairs],
        "provenance": {
            "builder": {
                "cpp_probe_relative_path": str(CPP_PROBE.relative_to(ROOT)),
                "cpp_probe_sha256": _sha256(CPP_PROBE),
                "python_builder_relative_path": str(
                    Path(__file__).resolve().relative_to(ROOT)
                ),
                "python_builder_sha256": _sha256(Path(__file__).resolve()),
            },
            "collaborator_groundtruth": {
                **collaborator_identity,
                "relative_path": str(GROUNDTRUTH_RELATIVE),
                "sha256": _sha256(groundtruth_path),
            },
            "conformation": record["conf_a"],
            "host": {
                **host_identity,
                "license": "Apache-2.0",
                "license_sha256": _sha256(host_repo / "LICENSE"),
                "source_sha256": {
                    name: _sha256(host_repo / name) for name in HOST_SOURCE_FILES
                },
            },
            "paper_fixture": {
                **paper_identity,
                "license": "NO_TOP_LEVEL_LICENSE_OBSERVED",
                "ligand_relative_path": str(ligand.relative_to(paper_repo)),
                "ligand_sha256": _sha256(ligand),
                "receptor_relative_path": str(receptor.relative_to(paper_repo)),
                "receptor_sha256": _sha256(receptor),
            },
        },
        "schema_version": "vina-v1-public-xs-flat-edge-v1",
        "torsions": 0,
        "torsions_semantics": (
            "zero because Host model::eval_deriv local_explicit is the raw "
            "pair energy before conf_independent torsional normalization"
        ),
        "xs_types": [atom["xs"] for atom in atoms],
        "xyz": [atom["xyz"] for atom in atoms],
    }
    _require_finite(fixture_payload)
    _strict_write(args.output.resolve(), fixture_payload)
    print(
        json.dumps(
            {
                "counts": counts,
                "fixture_sha256": _sha256(args.output.resolve()),
                "host_values": {
                    family: oracle[family]["host_table_eval_deriv_local_explicit"]
                    for family in oracle
                },
            },
            allow_nan=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
