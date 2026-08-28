#!/usr/bin/env python3
from __future__ import annotations

import math
from pathlib import Path
import re
import resource
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parent
APBS_ROOT = ROOT.parents[1] / "environment" / "apt-root"
APBS = APBS_ROOT / "usr/bin/apbs"
LIB = APBS_ROOT / "usr/lib/x86_64-linux-gnu"
POSITIONS = (-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)


def atom_line(x: float) -> str:
    return f"ATOM      1  ION   ION     1    {x:8.3f}   0.000   0.000  1.00 2.00\n"


def first_x(pattern: str, text: str) -> float:
    match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
    if match is None:
        raise AssertionError(pattern)
    return float(match.group(1))


def run_curve() -> tuple[list[tuple[float, float, float, float]], float, float]:
    rows: list[tuple[float, float, float, float]] = []
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("complex.in", "parm.dat"):
            (work / name).write_bytes((ROOT / "input" / name).read_bytes())
        for position in POSITIONS:
            (work / "complex.pdb").write_text(atom_line(-3.0) + atom_line(position))
            completed = subprocess.run(
                [str(APBS), "complex.in"], cwd=work,
                env={"LD_LIBRARY_PATH": str(LIB), "OMP_NUM_THREADS": "8"},
                text=True, capture_output=True, check=True,
            )
            polar_energy = first_x(
                r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            apolar_energy = first_x(
                r"Global net APOL energy = ([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            polar_force = first_x(
                r"print force.*?^\s*tot 1\s+([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            apolar_force = first_x(
                r"print APOL force.*?^\s*tot\s+1\s+([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            rows.append((polar_energy, apolar_energy, polar_force, apolar_force))
    wall = time.perf_counter() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return rows, wall, max(before, after) / 1024.0


def main() -> int:
    rows, wall, peak_mib = run_curve()
    if len(rows) != len(POSITIONS) or not all(
        math.isfinite(value) for row in rows for value in row
    ):
        raise AssertionError("invalid ion-pair curve")
    at_one = rows[POSITIONS.index(1.0)]
    expected_at_one = (-1125.191605614, -13.65308087297, -81.78149719681, 11.70128043265)
    errors = [abs(value - expected) for value, expected in zip(at_one, expected_at_one)]
    if max(errors) > 1e-8:
        raise AssertionError(errors)
    lines = [
        "mobile_x_angstrom\tseparation_angstrom\tpolar_energy_kj_mol\t"
        "apolar_energy_kj_mol\tpolar_force_x_kj_mol_a\tapolar_force_x_kj_mol_a"
    ]
    lines.extend(
        f"{position:.3f}\t{position + 3:.3f}\t{row[0]:.12g}\t{row[1]:.12g}\t"
        f"{row[2]:.12g}\t{row[3]:.12g}"
        for position, row in zip(POSITIONS, rows)
    )
    (ROOT / "output/ion_pair_curve.tsv").write_text("\n".join(lines) + "\n")
    print(f"PASS: {len(rows)} positions, x=1 max_abs_error={max(errors):.3g}")
    print(f"wall_time={wall:.3f} s, peak_rss={peak_mib:.1f} MiB")
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

