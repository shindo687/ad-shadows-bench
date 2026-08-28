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
CONCENTRATIONS = (
    0.025, 0.050, 0.075, 0.100, 0.125, 0.150, 0.175, 0.200, 0.225,
    0.250, 0.275, 0.300, 0.325, 0.400, 0.500, 0.600, 0.700, 0.800,
)
ARCHIVED_APBS_3 = (
    86.74116429351, 96.06836713867, 101.1537214883, 104.6142116108,
    107.2226817611, 109.3084123761, 111.0412443877, 112.5199716537,
    113.8070465620, 114.9444369078, 115.9616972338, 116.8804254687,
    117.7168854907, 119.8456038802, 122.0607673699, 123.8080564885,
    125.2364090877, 126.4340604647,
)


def run_curve() -> tuple[list[float], float, float]:
    template = (ROOT / "input/template.in").read_text()
    template = "\n".join(
        line for line in template.splitlines()
        if not line.lstrip().startswith(("write qdens", "write ndens"))
    ) + "\n"
    values: list[float] = []
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("model_outNB.pqr", "model_outNpep.pqr", "model_outBoxB19.pqr"):
            (work / name).write_bytes((ROOT / "input" / name).read_bytes())
        for concentration in CONCENTRATIONS:
            (work / "apbs.in").write_text(template.replace("IONSTR", f"{concentration:.3f}"))
            completed = subprocess.run(
                [str(APBS), "apbs.in"],
                cwd=work,
                env={"LD_LIBRARY_PATH": str(LIB), "OMP_NUM_THREADS": "8"},
                text=True,
                capture_output=True,
                check=True,
            )
            matches = re.findall(
                r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            if len(matches) != 1:
                raise AssertionError((concentration, matches))
            values.append(float(matches[0]))
    wall = time.perf_counter() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return values, wall, max(before, after) / 1024.0


def linear_slope(xs: tuple[float, ...], ys: list[float]) -> float:
    logs = [math.log(value) for value in xs]
    xmean = sum(logs) / len(logs)
    ymean = sum(ys) / len(ys)
    return sum((x - xmean) * (y - ymean) for x, y in zip(logs, ys)) / sum(
        (x - xmean) ** 2 for x in logs
    )


def main() -> int:
    values, wall, peak_mib = run_curve()
    if len(values) != len(CONCENTRATIONS) or not all(map(math.isfinite, values)):
        raise AssertionError("invalid salt-binding curve")
    differences = [
        abs(value - archived)
        for value, archived in zip(values, ARCHIVED_APBS_3)
    ]
    if max(differences) > 1e-8:
        raise AssertionError(max(differences))
    if any(right <= left for left, right in zip(values, values[1:])):
        raise AssertionError("binding energy must increase over the archived salt range")
    slope = linear_slope(CONCENTRATIONS, values)
    lines = ["kcl_molar\tfresh_apbs_3.4.1_kj_mol\tarchived_apbs_3.0_kj_mol"]
    lines.extend(
        f"{salt:.3f}\t{value:.12g}\t{archived:.12g}"
        for salt, value, archived in zip(CONCENTRATIONS, values, ARCHIVED_APBS_3)
    )
    (ROOT / "output/salt_binding_curve.tsv").write_text("\n".join(lines) + "\n")
    print(f"PASS: 18/18 energies, max_abs_error={max(differences):.3g} kJ/mol")
    print(f"d_binding_energy_d_ln_kcl={slope:.9g} kJ/mol")
    print(f"wall_time={wall:.3f} s, peak_rss={peak_mib:.1f} MiB")
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

