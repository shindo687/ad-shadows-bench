#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parent
APBS_ROOT = ROOT.parents[1] / "environment" / "apt-root"
APBS = APBS_ROOT / "usr/bin/apbs"
COULOMB = APBS_ROOT / "usr/lib/apbs/tools/bin/coulomb"
LIB = APBS_ROOT / "usr/lib/x86_64-linux-gnu"
SYSTEMS = ("complex", "receptor", "ligand")

SCALES = (
    ((129, 129, 97), (-3627.13, -2221.80, -1282.96), 117.11),
    ((161, 161, 129), (-3586.77, -2168.72, -1274.30), 95.73),
    ((193, 193, 161), (-3556.67, -2137.25, -1256.14), 76.20),
    ((257, 257, 193), (-3526.00, -2116.98, -1250.72), 81.18),
)


def run_coulomb(work: Path, system: str) -> float:
    completed = subprocess.run(
        [str(COULOMB), f"{system}.pqr"], cwd=work,
        env={"LD_LIBRARY_PATH": str(LIB)}, text=True,
        capture_output=True, check=True,
    )
    match = re.search(r"Total energy = ([+-]?[0-9.]+e[+-][0-9]+)", completed.stdout)
    if match is None:
        raise AssertionError((system, "coulomb energy not found"))
    return float(match.group(1))


def run_solvation(work: Path, template: str, system: str, dimensions: tuple[int, int, int]) -> tuple[float, float, float]:
    text = re.sub(r"(?m)^\s*mol pqr\s+\S+\s*$", f"    mol pqr {system}.pqr", template, count=1)
    text = re.sub(
        r"(?m)^\s*dime\s+\d+\s+\d+\s+\d+\s*$",
        "    dime {} {} {}".format(*dimensions),
        text,
    )
    (work / "solv.in").write_text(text)
    time_file = work / "time.txt"
    started = time.perf_counter()
    completed = subprocess.run(
        ["/usr/bin/time", "-f", "%M", "-o", str(time_file), str(APBS), "solv.in"],
        cwd=work, env={"LD_LIBRARY_PATH": str(LIB), "OMP_NUM_THREADS": "8"},
        text=True, capture_output=True, check=True,
    )
    wall = time.perf_counter() - started
    match = re.search(
        r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)",
        completed.stdout,
    )
    if match is None:
        raise AssertionError((system, dimensions, "solvation energy not found"))
    return float(match.group(1)), wall, float(time_file.read_text().strip()) / 1024.0


def main() -> int:
    template = (ROOT / "input/solv_manual.in").read_text()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for system in SYSTEMS:
            (work / f"{system}.pqr").write_bytes((ROOT / "input" / f"{system}.pqr").read_bytes())
        coulomb = {system: run_coulomb(work, system) for system in SYSTEMS}
        coulomb_binding = (coulomb["complex"] - coulomb["receptor"] - coulomb["ligand"]) / 4.0

        for dimensions, published_solvation, published_binding in SCALES:
            fresh = {}
            walls = []
            peaks = []
            for system in SYSTEMS:
                value, wall, peak = run_solvation(work, template, system, dimensions)
                fresh[system] = value
                walls.append(wall)
                peaks.append(peak)
            component_values = tuple(fresh[system] for system in SYSTEMS)
            component_errors = [
                abs(value - published)
                for value, published in zip(component_values, published_solvation)
            ]
            binding = fresh["complex"] - fresh["receptor"] - fresh["ligand"] + coulomb_binding
            binding_error = abs(binding - published_binding)
            if max(component_errors) > 0.2 or binding_error > 0.5:
                raise AssertionError((dimensions, component_values, binding, component_errors, binding_error))
            rows.append((dimensions, component_values, published_solvation, coulomb_binding,
                         binding, published_binding, sum(walls), max(peaks)))

    header = (
        "grid_x\tgrid_y\tgrid_z\tnodes\tfresh_complex_solv_kj_mol\t"
        "fresh_receptor_solv_kj_mol\tfresh_ligand_solv_kj_mol\t"
        "published_complex_solv_kj_mol\tpublished_receptor_solv_kj_mol\t"
        "published_ligand_solv_kj_mol\tcoulomb_binding_kj_mol\t"
        "fresh_binding_kj_mol\tpublished_binding_kj_mol\tabs_binding_difference_kj_mol\t"
        "wall_s\tpeak_rss_mib"
    )
    lines = [header]
    for dimensions, fresh, published, coulomb_binding, binding, published_binding, wall, peak in rows:
        nodes = dimensions[0] * dimensions[1] * dimensions[2]
        lines.append(
            f"{dimensions[0]}\t{dimensions[1]}\t{dimensions[2]}\t{nodes}\t"
            f"{fresh[0]:.12g}\t{fresh[1]:.12g}\t{fresh[2]:.12g}\t"
            f"{published[0]:.12g}\t{published[1]:.12g}\t{published[2]:.12g}\t"
            f"{coulomb_binding:.12g}\t{binding:.12g}\t{published_binding:.12g}\t"
            f"{abs(binding-published_binding):.12g}\t{wall:.6f}\t{peak:.1f}"
        )
    (ROOT / "output/trypsin_bpti_convergence.tsv").write_text("\n".join(lines) + "\n")
    print(
        f"PASS: {len(rows)}/{len(SCALES)} grids, "
        f"max_binding_error={max(abs(row[4]-row[5]) for row in rows):.6g} kJ/mol"
    )
    print(f"wall_time={sum(row[6] for row in rows):.3f} s, peak_rss={max(row[7] for row in rows):.1f} MiB")
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

