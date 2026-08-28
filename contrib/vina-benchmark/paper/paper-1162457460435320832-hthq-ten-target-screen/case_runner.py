#!/usr/bin/env python3
"""Pinned-original Vina replay of the disclosed HTHQ SYK/3EMG reconstruction."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import resource
import sys
import time
from typing import Any

import networkx as nx
import numpy as np
from rdkit import Chem
from vina import Vina


CASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = CASE_DIR / "inputs" / "reconstructed-3emg"
ATTEMPT_DIR = CASE_DIR / "attempts" / "original-replay"
EXPECTED_CURRENT = CASE_DIR / "expected" / "original-host-groundtruth.json"
PUBLISHED = CASE_DIR / "expected" / "published-values.json"
VERSION = "1.2.7"
COMMIT = "8eb40404f4f45608acb3b01427587ac049f27c1f"
TREE = "0652dd53597524a3f114d7b41d4356685bdd1203"
WHEEL_SHA256 = "cfde01eae3b2163bd8b6e421659f0fabaa47794e868fcd0d29d9ed8292504d85"
SEED = 20260827


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


ELEMENT = {"A": "C", "C": "C", "N": "N", "NA": "N", "OA": "O", "O": "O", "S": "S", "SA": "S", "F": "F", "HD": "H"}


def pdbqt_block(path: Path, first_model: bool) -> str:
    output = []
    inside = not first_model
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if first_model and line.startswith("MODEL"):
            inside = True
            continue
        if first_model and line.startswith("ENDMDL"):
            break
        if inside and line.startswith(("ATOM", "HETATM")):
            atom_type = line[77:].strip().split()[0]
            element = ELEMENT.get(atom_type, line[12:16].strip()[0])
            output.append(line[:66].ljust(76) + f"{element:>2}")
    return "\n".join(output + ["END"]) + "\n"


def without_hydrogen(molecule: Chem.Mol) -> Chem.Mol:
    editable = Chem.RWMol(molecule)
    for index in reversed(range(molecule.GetNumAtoms())):
        if molecule.GetAtomWithIdx(index).GetAtomicNum() == 1:
            editable.RemoveAtom(index)
    return editable.GetMol()


def graph(molecule: Chem.Mol) -> nx.Graph:
    result = nx.Graph()
    for atom in molecule.GetAtoms():
        result.add_node(atom.GetIdx(), element=atom.GetSymbol())
    for bond in molecule.GetBonds():
        result.add_edge(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())
    return result


def symmetry_rmsd(output_path: Path) -> tuple[float, int, int]:
    topology = without_hydrogen(Chem.MolFromPDBBlock(
        pdbqt_block(INPUT_DIR / "3emg-685-A-ligand.pdbqt", False),
        removeHs=False, sanitize=False, proximityBonding=True,
    ))
    output = without_hydrogen(Chem.MolFromPDBBlock(
        pdbqt_block(output_path, True), removeHs=False, sanitize=False, proximityBonding=True,
    ))
    reference = without_hydrogen(Chem.MolFromPDBFile(
        str(INPUT_DIR / "3emg-685-A-ligand.pdb"), removeHs=False,
        sanitize=False, proximityBonding=True,
    ))
    matcher = nx.algorithms.isomorphism.GraphMatcher(
        graph(topology), graph(reference),
        node_match=lambda left, right: left["element"] == right["element"],
    )
    output_coordinates = np.asarray(output.GetConformer().GetPositions(), dtype=float)
    reference_coordinates = np.asarray(reference.GetConformer().GetPositions(), dtype=float)
    values = []
    for mapping in matcher.isomorphisms_iter():
        delta = np.asarray([
            output_coordinates[input_index] - reference_coordinates[reference_index]
            for input_index, reference_index in mapping.items()
        ])
        values.append(float(np.sqrt(np.mean(np.sum(delta * delta, axis=1)))))
    if not values:
        raise RuntimeError("no graph isomorphism between prepared and crystal ligand")
    return min(values), topology.GetNumAtoms(), len(values)


def calculate() -> dict[str, Any]:
    engine = Vina(sf_name="vina", cpu=1, seed=SEED, no_refine=False, verbosity=0)
    engine.set_receptor(str(INPUT_DIR / "3emg-chain-A-receptor.pdbqt"))
    engine.set_ligand_from_file(str(INPUT_DIR / "3emg-685-A-ligand.pdbqt"))
    map_started = time.perf_counter()
    engine.compute_vina_maps(
        center=[17.324, 40.930, 9.178], box_size=[22.0, 30.0, 26.0],
        spacing=0.375, force_even_voxels=False,
    )
    map_wall = time.perf_counter() - map_started
    dock_started = time.perf_counter()
    engine.dock(exhaustiveness=32, n_poses=9, min_rmsd=1.0, max_evals=0)
    dock_wall = time.perf_counter() - dock_started
    energies = np.asarray(engine.energies(n_poses=9, energy_range=100.0), dtype=float)
    output_path = ATTEMPT_DIR / "3emg-685-A-out.pdbqt"
    engine.write_poses(str(output_path), n_poses=9, energy_range=100.0, overwrite=True)
    rmsd, atom_count, mappings = symmetry_rmsd(output_path)
    score = float(energies[0, 0])
    temperature_K = 310.0
    gas_constant = 0.0019872036
    pK = -score / (gas_constant * temperature_K * math.log(10.0))
    return {
        "best_score_kcal_per_mol": score,
        "vina_pK_at_310K": pK,
        "best_pose_graph_symmetry_rmsd_A": rmsd,
        "rmsd_atom_count": atom_count,
        "graph_isomorphism_count": mappings,
        "pose_count": int(energies.shape[0]),
        "energies": energies.tolist(),
        "output_sha256": sha256(output_path),
        "map_wall_seconds": map_wall,
        "dock_wall_seconds": dock_wall,
    }


def projection(calculation: dict[str, Any]) -> dict[str, Any]:
    return {key: calculation[key] for key in (
        "best_score_kcal_per_mol", "vina_pK_at_310K", "best_pose_graph_symmetry_rmsd_A",
        "rmsd_atom_count", "graph_isomorphism_count", "pose_count", "energies", "output_sha256",
    )}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(key, "1")
    ATTEMPT_DIR.mkdir(parents=True, exist_ok=True)
    if importlib.metadata.version("vina") != VERSION:
        raise RuntimeError("wrong Vina version")
    manifest = json.loads((INPUT_DIR / "RECONSTRUCTION_MANIFEST.json").read_text(encoding="utf-8"))
    started = time.perf_counter()
    cpu_started = time.process_time()
    calculation = calculate()
    total_wall = time.perf_counter() - started
    cpu_seconds = time.process_time() - cpu_started
    identity = {"software": "AutoDock Vina", "version": VERSION, "commit": COMMIT, "tree": TREE, "wheel_sha256": WHEEL_SHA256}
    protocol = {"cpu": 1, "seed": SEED, "center_A": [17.324, 40.930, 9.178], "box_size_A": [22.0, 30.0, 26.0], "spacing_A": 0.375, "exhaustiveness": 32}
    if args.generate:
        write_json(EXPECTED_CURRENT, {
            "schema_version": 1, "evidence_class": "paper_seeded_derived_case",
            "paper_id": "1162457460435320832", "doi": "10.3390/molecules30163361",
            "original": identity, "protocol": protocol,
            "reconstruction_manifest_sha256": sha256(INPUT_DIR / "RECONSTRUCTION_MANIFEST.json"),
            "scientific_projection": projection(calculation),
            "candidate_imports": 0, "candidate_calls": 0,
        })
        print(json.dumps({"status": "ORACLE_GENERATED", "calculation": calculation, "wall_seconds": total_wall}, indent=2))
        return 0

    current = json.loads(EXPECTED_CURRENT.read_text(encoding="utf-8"))
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    paper_syk = next(row for row in published["redocking"] if row["pdb"] == "3EMG")
    acceptance = published["formal_acceptance"]
    paper_differences = {
        "vina_pK": calculation["vina_pK_at_310K"] - paper_syk["vina_pK"],
        "rmsd_A": calculation["best_pose_graph_symmetry_rmsd_A"] - paper_syk["rmsd_A"],
    }
    checks = {
        "exact_current_original_projection": projection(calculation) == current["scientific_projection"],
        "near_native_pose": calculation["best_pose_graph_symmetry_rmsd_A"] <= acceptance["near_native_rmsd_A_max"],
        "paper_pK_consistent": abs(paper_differences["vina_pK"]) <= acceptance["vina_pK_abs_difference_max"],
        "all_finite": bool(np.isfinite(calculation["energies"]).all()),
        "energies_sorted": bool(np.all(np.diff(np.asarray(calculation["energies"])[:, 0]) >= -1e-12)),
    }
    passed = all(checks.values())
    document = {
        "schema_version": 1, "status": "PASS" if passed else "FAIL",
        "evidence_class": "paper_seeded_derived_case",
        "paper_id": "1162457460435320832", "doi": "10.3390/molecules30163361",
        "scientific_task": "SYK kinase 3EMG chain-A co-crystal ligand 685 redocking",
        "original": identity, "protocol": protocol,
        "input_reconstruction": manifest,
        "published": {"vina_pK": paper_syk["vina_pK"], "rmsd_A": paper_syk["rmsd_A"], "original_version": "1.2.5"},
        "fresh": calculation, "fresh_minus_published": paper_differences, "checks": checks,
        "resource": {"total_wall_seconds": total_wall, "process_cpu_seconds": cpu_seconds, "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        "candidate_imports": 0, "candidate_calls": 0,
    }
    write_json(ATTEMPT_DIR / "diagnostic-output.json", document)
    if passed:
        write_json(CASE_DIR / "fresh-output.json", document)
        write_json(CASE_DIR / "run-metadata.json", {
            "schema_version": 1, "status": "PASS", "executor": "runtests.py",
            "command": "taskset -c 0 timeout 300s .../python runtests.py",
            "host": platform.node(), "platform": platform.platform(), "python": sys.version,
            "original_version": VERSION, "original_commit": COMMIT, "original_tree": TREE,
            "cpu_allocation": 1, "wall_seconds": total_wall, "process_cpu_seconds": cpu_seconds,
            "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "fresh_output_sha256": sha256(CASE_DIR / "fresh-output.json"),
            "runner_sha256": sha256(Path(__file__)), "candidate_imports": 0, "candidate_calls": 0,
        })
    print(json.dumps({"status": document["status"], "published": document["published"], "fresh": {key: calculation[key] for key in ("best_score_kcal_per_mol", "vina_pK_at_310K", "best_pose_graph_symmetry_rmsd_A", "dock_wall_seconds")}, "checks": checks}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
