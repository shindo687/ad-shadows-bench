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
LIB = APBS_ROOT / "usr/lib/x86_64-linux-gnu"

SCALES = (
    ((97, 65, 97), -2237.0),
    ((129, 97, 129), -2172.9),
    ((161, 129, 161), -2142.0),
    ((257, 161, 257), -2121.5),
)


def main() -> int:
    template = (ROOT / "input/lys.in").read_text()
    rows: list[tuple[tuple[int, int, int], float, float, float, float]] = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "built_parse.pqr").write_bytes((ROOT / "input/built_parse.pqr").read_bytes())
        for dimensions, published in SCALES:
            dime = "dime {} {} {}".format(*dimensions)
            text = re.sub(r"(?m)^\s*dime\s+\d+\s+\d+\s+\d+\s*$", f"    {dime}", template)
            (work / "lys.in").write_text(text)
            started = time.perf_counter()
            time_file = work / "time.txt"
            completed = subprocess.run(
                ["/usr/bin/time", "-f", "%M", "-o", str(time_file), str(APBS), "lys.in"], cwd=work,
                env={"LD_LIBRARY_PATH": str(LIB), "OMP_NUM_THREADS": "8"},
                text=True, capture_output=True, check=True,
            )
            wall = time.perf_counter() - started
            match = re.search(
                r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)",
                completed.stdout,
            )
            if match is None:
                raise AssertionError((dimensions, "energy not found"))
            fresh = float(match.group(1))
            difference = abs(fresh - published)
            if difference > 0.2:
                raise AssertionError((dimensions, fresh, published, difference))
            peak_mib = float(time_file.read_text().strip()) / 1024.0
            rows.append((dimensions, fresh, published, wall, peak_mib))

    lines = [
        "grid_x\tgrid_y\tgrid_z\tnodes\tfresh_apbs_3.4.1_kj_mol\t"
        "published_apbs_kj_mol\tabs_difference_kj_mol\twall_s\tpeak_rss_mib"
    ]
    for dimensions, fresh, published, wall, peak_mib in rows:
        nodes = dimensions[0] * dimensions[1] * dimensions[2]
        lines.append(
            f"{dimensions[0]}\t{dimensions[1]}\t{dimensions[2]}\t{nodes}\t"
            f"{fresh:.12g}\t{published:.12g}\t{abs(fresh-published):.12g}\t"
            f"{wall:.6f}\t{peak_mib:.1f}"
        )
    (ROOT / "output/lysozyme_grid_convergence.tsv").write_text("\n".join(lines) + "\n")
    print(
        f"PASS: {len(rows)}/{len(SCALES)} grid points, "
        f"max_abs_error={max(abs(row[1]-row[2]) for row in rows):.6g} kJ/mol"
    )
    print(f"wall_time={sum(row[3] for row in rows):.3f} s, peak_rss={max(row[4] for row in rows):.1f} MiB")
    print("candidate_imports=0 candidate_calls=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
