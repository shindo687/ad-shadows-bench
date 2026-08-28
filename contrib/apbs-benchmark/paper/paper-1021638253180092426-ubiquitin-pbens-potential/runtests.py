#!/usr/bin/env python3
from __future__ import annotations

import hashlib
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

EXPECTED_ENERGY = 73528.04402222
EXPECTED_DX_SHA256 = "ae6a6d6bd5d331c5eb2abf84d24408c6143f2b52cd89eeef955666d759f85a73"
EXPECTED_COUNT = 16974593
EXPECTED_STATS = (-626.4584, 568.4045, 0.0283028944648, 3.61477609398)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_dx(path: Path) -> tuple[int, float, float, float, float]:
    count = 0
    minimum = math.inf
    maximum = -math.inf
    total = 0.0
    squares = 0.0
    in_data = False
    with path.open() as handle:
        for line in handle:
            if "data follows" in line:
                in_data = True
                continue
            if in_data and line.startswith("attribute"):
                break
            if not in_data:
                continue
            for token in line.split():
                value = float(token)
                count += 1
                minimum = min(minimum, value)
                maximum = max(maximum, value)
                total += value
                squares += value * value
    return count, minimum, maximum, total / count, math.sqrt(squares / count)


def main() -> int:
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("1ubq.pqr", "1ubq_ic24mM_forPhiENS_2.0.in"):
            (work / name).write_bytes((ROOT / "input" / name).read_bytes())
        completed = subprocess.run(
            [str(APBS), "1ubq_ic24mM_forPhiENS_2.0.in"], cwd=work,
            env={"LD_LIBRARY_PATH": str(LIB), "OMP_NUM_THREADS": "8"},
            text=True, capture_output=True, check=True,
        )
        match = re.search(
            r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)",
            completed.stdout,
        )
        if match is None:
            raise AssertionError("APBS total energy not found")
        energy = float(match.group(1))
        dx = work / "1ubq_ic24mM_pot2.0-PE0.dx"
        digest = sha256(dx)
        stats = inspect_dx(dx)
    wall = time.perf_counter() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss

    if abs(energy - EXPECTED_ENERGY) > 1e-8:
        raise AssertionError((energy, EXPECTED_ENERGY))
    if digest != EXPECTED_DX_SHA256:
        raise AssertionError((digest, EXPECTED_DX_SHA256))
    if stats[0] != EXPECTED_COUNT:
        raise AssertionError((stats[0], EXPECTED_COUNT))
    stat_errors = [abs(value - expected) for value, expected in zip(stats[1:], EXPECTED_STATS)]
    if max(stat_errors) > 1e-9:
        raise AssertionError(stat_errors)

    header = (
        "apbs_version\tenergy_kj_mol\tgrid_x\tgrid_y\tgrid_z\tspacing_a\t"
        "origin_x_a\torigin_y_a\torigin_z_a\tnode_count\tpotential_min_kt_e\t"
        "potential_max_kt_e\tpotential_mean_kt_e\tpotential_rms_kt_e\tdx_sha256"
    )
    row = (
        f"3.4.1\t{energy:.12g}\t257\t257\t257\t0.5\t-33.218\t-34.918\t"
        f"-46.0575\t{stats[0]}\t{stats[1]:.12g}\t{stats[2]:.12g}\t"
        f"{stats[3]:.12g}\t{stats[4]:.12g}\t{digest}"
    )
    (ROOT / "output/ubiquitin_potential_summary.tsv").write_text(header + "\n" + row + "\n")
    print(f"PASS: {stats[0]} grid points, DX sha256={digest}")
    print(f"energy={energy:.12g} kJ/mol, wall_time={wall:.3f} s")
    print(f"peak_rss={max(before, after) / 1024.0:.1f} MiB")
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

