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

MOLECULES = (
    "2-methylbutane", "butane", "cyclohexane", "cyclopentane", "ethane",
    "hexane", "isobutane", "methane", "neopentane", "pentane", "propane",
)
EXPECTED = (
    14.39739455792, 12.08346456826, 13.54016672221, 9.363673200142,
    9.422717598546, 16.40068943201, 13.23144287435, 7.894367190329,
    14.49633815052, 14.47900211546, 11.92358496286,
)
EXPECTED_PENTANE_FORCES = (
    (-2.636482428887e1, 5.135519220554e0, -6.564423829596e0),
    (3.097213837506e0, 1.161081944237e1, 2.555119122305e0),
    (-4.025936380871e0, -6.505703482253e0, -1.874077778021e0),
    (8.448200008639e0, 7.367587702513e0, 3.204636842605e0),
    (-2.522335069736e1, -1.013123516078e1, 1.302764673108e1),
    (-1.886286321353e1, 2.494198793329e1, -1.015037745224e0),
    (-1.499052228673e1, -4.077225405226e0, -2.597651823754e1),
    (9.445152358310e0, 2.225294814872e1, -1.129074941384e1),
    (1.199681111791e0, 1.706218418927e1, 2.006850951010e1),
    (-1.242823522279e1, -1.605578222075e1, 9.711849351294e0),
    (-5.095731812802e0, -1.154003594012e1, -1.824153457801e1),
    (1.082660276075e1, 1.028036955707e1, 2.156945517572e1),
    (1.923622690616e1, 1.540207973058e1, -9.944976994570e0),
    (1.494164930452e1, -2.248381234655e1, -3.315123868782e-1),
    (6.727858357591e0, -1.868459002500e1, -2.220531709639e1),
    (-3.483316653409e0, -2.499834807872e1, 1.637814796259e1),
    (2.938505283498e1, -7.864120595467e0, 6.444015869066e0),
)


def run_original() -> tuple[list[float], float, float]:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for source in (ROOT / "input").iterdir():
            if source.is_file():
                (work / source.name).write_bytes(source.read_bytes())
        before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        started = time.perf_counter()
        completed = subprocess.run(
            [str(APBS), "alkanes.in"],
            cwd=work,
            env={"LD_LIBRARY_PATH": str(LIB)},
            text=True,
            capture_output=True,
            check=True,
        )
        wall = time.perf_counter() - started
        after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    values = [
        float(value)
        for value in re.findall(
            r"Global net APOL energy = ([+-]?[0-9.]+E[+-][0-9]+)",
            completed.stdout,
        )
    ]
    return values, wall, max(before, after) / 1024.0


def run_pentane_forces() -> tuple[list[tuple[float, float, float]], float, float]:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("apbs-forces.in", "pentane.pdb", "parm.dat"):
            (work / name).write_bytes((ROOT / "input" / name).read_bytes())
        before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        started = time.perf_counter()
        completed = subprocess.run(
            [str(APBS), "apbs-forces.in"], cwd=work,
            env={"LD_LIBRARY_PATH": str(LIB)}, text=True,
            capture_output=True, check=True,
        )
        wall = time.perf_counter() - started
        after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rows = [
        (float(x), float(y), float(z))
        for _, x, y, z in re.findall(
            r"^\s*tot\s+(\d+)\s+([+-]?[0-9.]+E[+-][0-9]+)\s+"
            r"([+-]?[0-9.]+E[+-][0-9]+)\s+([+-]?[0-9.]+E[+-][0-9]+)",
            completed.stdout,
            re.MULTILINE,
        )
    ]
    return rows, wall, max(before, after) / 1024.0


def main() -> int:
    values, wall, peak_mib = run_original()
    forces, force_wall, force_peak_mib = run_pentane_forces()
    if len(values) != len(MOLECULES):
        raise AssertionError(f"expected 11 energies, got {len(values)}")
    if not all(math.isfinite(value) for value in values):
        raise AssertionError("non-finite APBS output")
    differences = [abs(value - expected) for value, expected in zip(values, EXPECTED)]
    if max(differences) > 1e-10:
        raise AssertionError(max(differences))
    if len(forces) != len(EXPECTED_PENTANE_FORCES):
        raise AssertionError(f"expected 17 pentane forces, got {len(forces)}")
    force_differences = [
        abs(value - expected)
        for row, archived in zip(forces, EXPECTED_PENTANE_FORCES)
        for value, expected in zip(row, archived)
    ]
    if max(force_differences) > 2e-2:
        raise AssertionError(max(force_differences))
    lines = ["molecule\tfresh_apbs_3.4.1_kj_mol\tarchived_apbs_3.0_kj_mol"]
    lines.extend(
        f"{name}\t{value:.12g}\t{expected:.12g}"
        for name, value, expected in zip(MOLECULES, values, EXPECTED)
    )
    (ROOT / "output/alkane_energies.tsv").write_text("\n".join(lines) + "\n")
    force_lines = [
        "atom\tfresh_fx\tfresh_fy\tfresh_fz\tarchived_fx\tarchived_fy\tarchived_fz"
    ]
    force_lines.extend(
        f"{index}\t{fresh[0]:.12g}\t{fresh[1]:.12g}\t{fresh[2]:.12g}\t"
        f"{archived[0]:.12g}\t{archived[1]:.12g}\t{archived[2]:.12g}"
        for index, (fresh, archived) in enumerate(zip(forces, EXPECTED_PENTANE_FORCES))
    )
    (ROOT / "output/pentane_forces.tsv").write_text("\n".join(force_lines) + "\n")
    print(
        f"PASS: 11/11 energies and 17/17 force vectors, "
        f"max_abs_errors={max(differences):.3g} kJ/mol, "
        f"{max(force_differences):.3g} kJ/(mol A)"
    )
    print(
        f"wall_time={wall + force_wall:.3f} s, "
        f"peak_rss={max(peak_mib, force_peak_mib):.1f} MiB"
    )
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
