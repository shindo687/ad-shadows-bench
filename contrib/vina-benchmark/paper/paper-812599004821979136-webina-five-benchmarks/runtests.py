#!/usr/bin/env python3
"""Pinned-original Vina replay of the five Webina paper benchmarks."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import resource
import sys
import time
from typing import Any

import networkx as nx
import numpy as np
from rdkit import Chem
from vina import Vina


CASE_DIR = Path(__file__).resolve().parent
BENCH_DIR = CASE_DIR / "inputs" / "paper-assets" / "docking_files" / "benchmarks"
CRYSTAL_DIR = CASE_DIR / "inputs" / "crystal-structures"
EXPECTED_PATH = CASE_DIR / "expected" / "published-values.json"
ATTEMPT_DIR = CASE_DIR / "attempts" / "original-replay"

PINNED_VERSION = "1.2.7"
PINNED_COMMIT = "8eb40404f4f45608acb3b01427587ac049f27c1f"
PINNED_TREE = "0652dd53597524a3f114d7b41d4356685bdd1203"
PINNED_WHEEL_SHA256 = "cfde01eae3b2163bd8b6e421659f0fabaa47794e868fcd0d29d9ed8292504d85"

SYSTEMS = {
    "1HWL": {
        "receptor": "1HWL_receptor_HMG-CoA-reductase.pdbqt",
        "ligand": "1HWL_ligand_rosuvastatin.pdbqt",
        "params": "1HWL_docking_params.txt",
        "resname": "FBI",
    },
    "2P16": {
        "receptor": "2P16_receptor_factor-Xa.pdbqt",
        "ligand": "2P16_ligand_apixaban.pdbqt",
        "params": "2P16_docking_params.txt",
        "resname": "GG2",
    },
    "3LN1": {
        "receptor": "3LN1_receptor_COX-2.pdbqt",
        "ligand": "3LN1_liganbd_celecoxib.pdbqt",
        "params": "3LN1_docking_params.txt",
        "resname": "CEL",
    },
    "4LL3": {
        "receptor": "4LL3_receptor_HIV-protease.pdbqt",
        "ligand": "4LL3_ligand_darunavir.pdbqt",
        "params": "4LL3_docking_params.txt",
        "resname": "017",
    },
    "4TZ4": {
        "receptor": "4TZ4_receptor_cereblon.pdbqt",
        "ligand": "4TZ4_ligand_S-Lenalidomide.pdbqt",
        "params": "4TZ4_docking_params.txt",
        "resname": "LVY",
    },
}

ARCHIVE_SHA256 = "a5cb9f033a1cb3f912d10e491f85e012300bc6d749ab6dcab1a296327cf1b45f"
CRYSTAL_SHA256 = {
    "1HWL": "dbf8d06e48681293965fa9306eb2e01abec8c6567138c7c57a80bc8b7ba9d6cf",
    "2P16": "00ee06bbd8635d732edc7a5acd3ba255d8489976a8a382fd51cf295cdb229905",
    "3LN1": "0276c4466dd9b4d0a23439c7432f789ec8e4d983d7cc7a50cfaaf1c35fa05262",
    "4LL3": "caa7b9657178921ecf4eaf2979d18c254d872b7ad11b98fdc4233ce689766416",
    "4TZ4": "449e19826ad726070a1ac50fe660dfbc3aac2194f1997e7e5fdd9f689ce54020",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def parse_params(path: Path) -> dict[str, float]:
    result: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        result[key.strip()] = float(value.strip())
    return result


PDBQT_ELEMENT = {
    "A": "C", "C": "C", "N": "N", "NA": "N", "OA": "O", "O": "O",
    "S": "S", "SA": "S", "P": "P", "F": "F", "Cl": "Cl", "Br": "Br", "HD": "H",
}


def pdbqt_as_pdb_block(path: Path, first_model: bool) -> str:
    lines: list[str] = []
    inside = not first_model
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if first_model and line.startswith("MODEL"):
            inside = True
            continue
        if first_model and line.startswith("ENDMDL"):
            break
        if inside and line.startswith(("ATOM", "HETATM")):
            atom_type = line[77:].strip().split()[0]
            element = PDBQT_ELEMENT.get(atom_type, line[12:16].strip()[0])
            lines.append(line[:66].ljust(76) + f"{element:>2}")
    return "\n".join(lines + ["END"]) + "\n"


def remove_hydrogens(molecule: Chem.Mol) -> Chem.Mol:
    editable = Chem.RWMol(molecule)
    for index in reversed(range(molecule.GetNumAtoms())):
        if molecule.GetAtomWithIdx(index).GetAtomicNum() == 1:
            editable.RemoveAtom(index)
    return editable.GetMol()


def molecule_graph(molecule: Chem.Mol) -> nx.Graph:
    graph = nx.Graph()
    for atom in molecule.GetAtoms():
        graph.add_node(atom.GetIdx(), element=atom.GetSymbol())
    for bond in molecule.GetBonds():
        graph.add_edge(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())
    return graph


def crystal_residue_molecules(path: Path, resname: str) -> list[dict[str, Any]]:
    whole = Chem.MolFromPDBFile(str(path), removeHs=False, sanitize=False, proximityBonding=True)
    if whole is None:
        raise RuntimeError(f"RDKit could not parse crystal PDB: {path}")
    keys = sorted({
        (info.GetChainId(), str(info.GetResidueNumber()))
        for atom in whole.GetAtoms()
        if (info := atom.GetPDBResidueInfo()) is not None
        and info.GetResidueName().strip() == resname
    })
    result = []
    for chain, resid in keys:
        editable = Chem.RWMol(whole)
        for index in reversed(range(whole.GetNumAtoms())):
            atom = whole.GetAtomWithIdx(index)
            info = atom.GetPDBResidueInfo()
            keep = (
                info is not None
                and info.GetResidueName().strip() == resname
                and info.GetChainId() == chain
                and str(info.GetResidueNumber()) == resid
                and atom.GetAtomicNum() != 1
            )
            if not keep:
                editable.RemoveAtom(index)
        result.append({"chain": chain, "resid": resid, "molecule": editable.GetMol()})
    return result


def graph_symmetry_rmsd(
    input_ligand_path: Path, output_path: Path, crystal_path: Path, resname: str
) -> list[dict[str, Any]]:
    topology = Chem.MolFromPDBBlock(
        pdbqt_as_pdb_block(input_ligand_path, first_model=False),
        removeHs=False, sanitize=False, proximityBonding=True,
    )
    output = Chem.MolFromPDBBlock(
        pdbqt_as_pdb_block(output_path, first_model=True),
        removeHs=False, sanitize=False, proximityBonding=True,
    )
    if topology is None or output is None:
        raise RuntimeError("RDKit failed to parse ligand PDBQT")
    topology = remove_hydrogens(topology)
    output = remove_hydrogens(output)
    if topology.GetNumAtoms() != output.GetNumAtoms():
        raise RuntimeError("input/output atom count mismatch")
    output_coordinates = np.asarray(output.GetConformer().GetPositions(), dtype=float)
    comparisons = []
    for residue in crystal_residue_molecules(crystal_path, resname):
        reference = residue["molecule"]
        matcher = nx.algorithms.isomorphism.GraphMatcher(
            molecule_graph(topology), molecule_graph(reference),
            node_match=lambda left, right: left["element"] == right["element"],
        )
        values = []
        reference_coordinates = np.asarray(reference.GetConformer().GetPositions(), dtype=float)
        for mapping in matcher.isomorphisms_iter():
            delta = np.asarray([
                output_coordinates[input_index] - reference_coordinates[reference_index]
                for input_index, reference_index in mapping.items()
            ])
            values.append(float(np.sqrt(np.mean(np.sum(delta * delta, axis=1)))))
        if not values:
            raise RuntimeError(f"no element-labelled graph isomorphism for {crystal_path.name} {resname}")
        comparisons.append({
            "chain": residue["chain"],
            "resid": residue["resid"],
            "rmsd_A": min(values),
            "atom_count": topology.GetNumAtoms(),
            "isomorphism_count": len(values),
        })
    return comparisons


def run_system(pdb_id: str, spec: dict[str, str], published: dict[str, Any]) -> dict[str, Any]:
    params = parse_params(BENCH_DIR / spec["params"])
    center = [params[f"center_{axis}"] for axis in "xyz"]
    size = [params[f"size_{axis}"] for axis in "xyz"]
    engine = Vina(
        sf_name="vina",
        cpu=1,
        seed=int(params["seed"]),
        no_refine=False,
        verbosity=0,
    )
    engine.set_receptor(str(BENCH_DIR / spec["receptor"]))
    engine.set_ligand_from_file(str(BENCH_DIR / spec["ligand"]))
    map_started = time.perf_counter()
    engine.compute_vina_maps(center=center, box_size=size, spacing=0.375, force_even_voxels=False)
    map_wall = time.perf_counter() - map_started
    dock_started = time.perf_counter()
    engine.dock(exhaustiveness=int(params["exhaustiveness"]), n_poses=9, min_rmsd=1.0, max_evals=0)
    dock_wall = time.perf_counter() - dock_started
    energies = np.asarray(engine.energies(n_poses=9, energy_range=100.0), dtype=float)
    output_path = ATTEMPT_DIR / f"{pdb_id}-out.pdbqt"
    engine.write_poses(str(output_path), n_poses=9, energy_range=100.0, overwrite=True)

    comparisons = graph_symmetry_rmsd(
        BENCH_DIR / spec["ligand"], output_path,
        CRYSTAL_DIR / f"{pdb_id}.pdb", spec["resname"],
    )
    best = min(comparisons, key=lambda row: row["rmsd_A"])
    result = {
        "pdb": pdb_id,
        "ligand": published["ligand"],
        "protocol": {
            "center_A": center,
            "box_size_A": size,
            "spacing_A": 0.375,
            "cpu": 1,
            "exhaustiveness": int(params["exhaustiveness"]),
            "seed": int(params["seed"]),
        },
        "published": published,
        "fresh": {
            "best_score_kcal_per_mol": float(energies[0, 0]),
            "best_pose_named_atom_rmsd_A": best["rmsd_A"],
            "best_reference_chain": best["chain"],
            "best_reference_resid": best["resid"],
            "rmsd_atom_count": best["atom_count"],
            "pose_count": int(energies.shape[0]),
            "energies": energies.tolist(),
        },
        "fresh_minus_published": {
            "score_kcal_per_mol": float(energies[0, 0]) - float(published["score_kcal_per_mol"]),
            "rmsd_A": best["rmsd_A"] - float(published["rmsd_A"]),
        },
        "resource": {"map_wall_seconds": map_wall, "dock_wall_seconds": dock_wall},
        "output_sha256": sha256(output_path),
        "reference_comparisons": comparisons,
    }
    return result


def main() -> int:
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(key, "1")
    ATTEMPT_DIR.mkdir(parents=True, exist_ok=True)
    if importlib.metadata.version("vina") != PINNED_VERSION:
        raise RuntimeError("wrong original Vina version")
    if sha256(CASE_DIR / "inputs" / "webina-paper-assets-3fd87d2c.tar.gz") != ARCHIVE_SHA256:
        raise RuntimeError("paper asset archive hash mismatch")
    for pdb_id, expected_hash in CRYSTAL_SHA256.items():
        if sha256(CRYSTAL_DIR / f"{pdb_id}.pdb") != expected_hash:
            raise RuntimeError(f"crystal hash mismatch: {pdb_id}")

    expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    published_by_id = {row["pdb"]: row for row in expected["systems"]}
    started = time.perf_counter()
    cpu_started = time.process_time()
    results = []
    for pdb_id in ("3LN1", "4TZ4", "2P16", "1HWL", "4LL3"):
        results.append(run_system(pdb_id, SYSTEMS[pdb_id], published_by_id[pdb_id]))

    acceptance = expected["formal_acceptance"]
    for result in results:
        result["checks"] = {
            "finite": math.isfinite(result["fresh"]["best_score_kcal_per_mol"])
            and math.isfinite(result["fresh"]["best_pose_named_atom_rmsd_A"]),
            "score_consistent": abs(result["fresh_minus_published"]["score_kcal_per_mol"])
            <= acceptance["score_abs_difference_kcal_per_mol_max"],
            "rmsd_consistent": abs(result["fresh_minus_published"]["rmsd_A"])
            <= acceptance["rmsd_abs_difference_A_max"],
            "pose_count": result["fresh"]["pose_count"] >= acceptance["minimum_pose_count"],
            "energies_sorted": bool(
                np.all(np.diff(np.asarray(result["fresh"]["energies"])[:, 0]) >= -1e-12)
            ),
        }
    passed = all(all(result["checks"].values()) for result in results)
    total_wall = time.perf_counter() - started
    cpu_seconds = time.process_time() - cpu_started
    document = {
        "schema_version": 1,
        "status": "PASS" if passed else "FAIL",
        "paper_id": "812599004821979136",
        "doi": "10.1093/bioinformatics/btaa579",
        "evidence_class": "strict_paper_reproduction",
        "scientific_task": "five clinical-drug protein-ligand redocking benchmarks",
        "original": {
            "software": "AutoDock Vina",
            "version": PINNED_VERSION,
            "commit": PINNED_COMMIT,
            "tree": PINNED_TREE,
            "wheel_sha256": PINNED_WHEEL_SHA256,
        },
        "rmsd_method": "element-labelled molecular-graph isomorphism heavy-atom RMSD without coordinate alignment in the fixed receptor frame; all crystal copies and automorphisms tested",
        "systems": results,
        "resource": {
            "total_wall_seconds": total_wall,
            "process_cpu_seconds": cpu_seconds,
            "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
        "candidate_imports": 0,
        "candidate_calls": 0,
    }
    write_json(ATTEMPT_DIR / "diagnostic-output.json", document)
    if passed:
        write_json(CASE_DIR / "fresh-output.json", document)
        metadata = {
            "schema_version": 1,
            "status": "PASS",
            "executor": "runtests.py",
            "command": "taskset -c 0 timeout 300s software-tests/vina/environment/deeprmsd-venv/bin/python runtests.py",
            "host": platform.node(),
            "platform": platform.platform(),
            "python": sys.version,
            "original_version": PINNED_VERSION,
            "original_commit": PINNED_COMMIT,
            "original_tree": PINNED_TREE,
            "cpu_allocation": 1,
            "wall_seconds": total_wall,
            "process_cpu_seconds": cpu_seconds,
            "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "fresh_output_sha256": sha256(CASE_DIR / "fresh-output.json"),
            "runner_sha256": sha256(Path(__file__)),
            "candidate_imports": 0,
            "candidate_calls": 0,
        }
        write_json(CASE_DIR / "run-metadata.json", metadata)
    print(json.dumps({
        "status": document["status"],
        "systems": [
            {
                "pdb": row["pdb"],
                "published_score": row["published"]["score_kcal_per_mol"],
                "fresh_score": row["fresh"]["best_score_kcal_per_mol"],
                "published_rmsd": row["published"]["rmsd_A"],
                "fresh_rmsd": row["fresh"]["best_pose_named_atom_rmsd_A"],
                "dock_wall_seconds": row["resource"]["dock_wall_seconds"],
                "checks": row["checks"],
            }
            for row in results
        ],
        "total_wall_seconds": total_wall,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
