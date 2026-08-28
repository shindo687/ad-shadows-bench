#!/usr/bin/env python3
"""Pinned-original Vina replay of the Vina-GPU 2.0 public 2bm2 ligand tier."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import resource
import sys
import time
from typing import Any

import numpy as np
from vina import Vina


CASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = CASE_DIR / "inputs" / "paper-assets" / "Vina-GPU+"
INPUT_DIR = PROJECT_DIR / "input_file_example"
LIGAND_DIR = PROJECT_DIR / "test"
ATTEMPT_DIR = CASE_DIR / "attempts" / "original-replay"
EXPECTED_PATH = CASE_DIR / "expected" / "original-host-groundtruth.json"

VERSION = "1.2.7"
COMMIT = "8eb40404f4f45608acb3b01427587ac049f27c1f"
TREE = "0652dd53597524a3f114d7b41d4356685bdd1203"
WHEEL_SHA256 = "cfde01eae3b2163bd8b6e421659f0fabaa47794e868fcd0d29d9ed8292504d85"
ARCHIVE_SHA256 = "775adfa782e1a415084a3f6dda9b7b46a6c84973ae239105179108756510b5a3"
SEED = 20260827

LIGANDS = [
    ("reference_2bm2", INPUT_DIR / "2bm2_ligand.pdbqt"),
    ("drugbank5_low_torsion", LIGAND_DIR / "drugbank5.pdbqt"),
    ("drugbank1_medium_torsion", LIGAND_DIR / "drugbank1.pdbqt"),
    ("drugbank17_high_torsion", LIGAND_DIR / "drugbank17.pdbqt"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def torsion_count(path: Path) -> int:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("TORSDOF"):
            return int(line.split()[1])
    raise RuntimeError(f"TORSDOF absent: {path}")


def calculate() -> dict[str, Any]:
    engine = Vina(sf_name="vina", cpu=1, seed=SEED, no_refine=False, verbosity=0)
    engine.set_receptor(str(INPUT_DIR / "2bm2_protein.pdbqt"))
    map_started = time.perf_counter()
    engine.compute_vina_maps(
        center=[40.415, 110.986, 82.673],
        box_size=[30.0, 30.0, 30.0],
        spacing=0.375,
        force_even_voxels=False,
    )
    map_wall = time.perf_counter() - map_started
    results = []
    for label, ligand_path in LIGANDS:
        engine.set_ligand_from_file(str(ligand_path))
        started = time.perf_counter()
        engine.dock(exhaustiveness=8, n_poses=9, min_rmsd=1.0, max_evals=0)
        dock_wall = time.perf_counter() - started
        energies = np.asarray(engine.energies(n_poses=9, energy_range=100.0), dtype=float)
        output_path = ATTEMPT_DIR / f"{label}-out.pdbqt"
        engine.write_poses(str(output_path), n_poses=9, energy_range=100.0, overwrite=True)
        results.append({
            "label": label,
            "input_file": ligand_path.name,
            "input_sha256": sha256(ligand_path),
            "torsion_count": torsion_count(ligand_path),
            "best_score_kcal_per_mol": float(energies[0, 0]),
            "pose_count": int(energies.shape[0]),
            "energies": energies.tolist(),
            "dock_wall_seconds": dock_wall,
            "output_sha256": sha256(output_path),
        })
    return {"map_wall_seconds": map_wall, "ligands": results}


def scientific_projection(calculation: dict[str, Any]) -> dict[str, Any]:
    return {
        "ligands": [
            {
                key: row[key]
                for key in (
                    "label", "input_file", "input_sha256", "torsion_count",
                    "best_score_kcal_per_mol", "pose_count", "energies", "output_sha256",
                )
            }
            for row in calculation["ligands"]
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(key, "1")
    ATTEMPT_DIR.mkdir(parents=True, exist_ok=True)
    if importlib.metadata.version("vina") != VERSION:
        raise RuntimeError("wrong Vina version")
    if sha256(CASE_DIR / "inputs" / "vina-gpu2-paper-assets-342dd8a8.tar.gz") != ARCHIVE_SHA256:
        raise RuntimeError("archive hash mismatch")

    started = time.perf_counter()
    cpu_started = time.process_time()
    calculation = calculate()
    total_wall = time.perf_counter() - started
    cpu_seconds = time.process_time() - cpu_started
    projected = scientific_projection(calculation)

    identity = {
        "software": "AutoDock Vina", "version": VERSION, "commit": COMMIT,
        "tree": TREE, "wheel_sha256": WHEEL_SHA256,
    }
    protocol = {
        "receptor": "2bm2_protein.pdbqt", "center_A": [40.415, 110.986, 82.673],
        "box_size_A": [30.0, 30.0, 30.0], "spacing_A": 0.375,
        "cpu": 1, "seed": SEED, "exhaustiveness": 8,
    }
    if args.generate:
        expected = {
            "schema_version": 1,
            "evidence_class": "public_project_reproduction",
            "source_paper_id": "864979936962674891",
            "source_doi": "10.1021/acs.jcim.2c01504",
            "original": identity,
            "protocol": protocol,
            "scientific_projection": projected,
            "candidate_imports": 0,
            "candidate_calls": 0,
        }
        write_json(EXPECTED_PATH, expected)
        print(json.dumps({"status": "ORACLE_GENERATED", "scores": [
            [row["label"], row["best_score_kcal_per_mol"], row["dock_wall_seconds"]]
            for row in calculation["ligands"]
        ], "wall_seconds": total_wall}, indent=2))
        return 0

    expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    exact = projected == expected["scientific_projection"]
    checks = {
        "exact_original_projection": exact,
        "four_ligands": len(calculation["ligands"]) == 4,
        "all_finite": all(np.isfinite(row["energies"]).all() for row in calculation["ligands"]),
        "energies_sorted": all(
            np.all(np.diff(np.asarray(row["energies"])[:, 0]) >= -1e-12)
            for row in calculation["ligands"]
        ),
    }
    passed = all(checks.values())
    document = {
        "schema_version": 1,
        "status": "PASS" if passed else "FAIL",
        "evidence_class": "public_project_reproduction",
        "paper_id": "864979936962674891",
        "doi": "10.1021/acs.jcim.2c01504",
        "scientific_task": "2bm2 receptor docking of a four-ligand torsional-complexity ladder",
        "original": identity,
        "protocol": protocol,
        "checks": checks,
        "calculation": calculation,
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
            "schema_version": 1, "status": "PASS", "executor": "runtests.py",
            "command": "taskset -c 0 timeout 600s .../python runtests.py",
            "host": platform.node(), "platform": platform.platform(), "python": sys.version,
            "original_version": VERSION, "original_commit": COMMIT, "original_tree": TREE,
            "cpu_allocation": 1, "wall_seconds": total_wall,
            "process_cpu_seconds": cpu_seconds,
            "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "fresh_output_sha256": sha256(CASE_DIR / "fresh-output.json"),
            "runner_sha256": sha256(Path(__file__)),
            "candidate_imports": 0, "candidate_calls": 0,
        }
        write_json(CASE_DIR / "run-metadata.json", metadata)
    print(json.dumps({"status": document["status"], "scores": [
        [row["label"], row["torsion_count"], row["best_score_kcal_per_mol"], row["dock_wall_seconds"]]
        for row in calculation["ligands"]
    ], "wall_seconds": total_wall}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
