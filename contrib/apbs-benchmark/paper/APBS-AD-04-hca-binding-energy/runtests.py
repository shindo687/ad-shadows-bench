#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
APBS_ROOT = ROOT.parents[1] / "environment" / "apt-root"
APBS = APBS_ROOT / "usr/bin/apbs"
LIB = APBS_ROOT / "usr/lib/x86_64-linux-gnu"
EXPECTED = -54.05979017066


def evaluate(solvent_dielectric: float) -> float:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("acet.pqr", "hca.pqr", "complex.pqr"):
            (work / name).write_bytes((ROOT / "input" / name).read_bytes())
        text = (ROOT / "input/apbs-smol.in").read_text()
        text = text.replace("sdie 78.54", f"sdie {solvent_dielectric:.10f}")
        (work / "apbs.in").write_text(text)
        env = {"LD_LIBRARY_PATH": str(LIB)}
        run = subprocess.run([str(APBS), "apbs.in"], cwd=work, env=env,
                             text=True, capture_output=True, check=True)
        matches = re.findall(r"Global net ELEC energy = ([+-]?[0-9.]+E[+-][0-9]+)", run.stdout)
        if len(matches) != 1:
            raise RuntimeError(f"binding energy not found: {matches}")
        return float(matches[0])


def main() -> int:
    value = evaluate(78.54)
    h = 0.1
    d1 = (evaluate(78.54 + h) - evaluate(78.54 - h)) / (2 * h)
    d2 = (evaluate(78.54 + h / 2) - evaluate(78.54 - h / 2)) / h
    if abs(value - EXPECTED) > 1e-8:
        raise AssertionError((value, EXPECTED))
    relative = abs(d1 - d2) / max(abs(d2), 1e-12)
    if relative > 1e-4:
        raise AssertionError((d1, d2, relative))
    result = {
        "status": "PASS", "apbs_version": "3.4.1",
        "binding_energy_kj_mol": value,
        "d_binding_energy_d_solvent_dielectric": d2,
        "step_halving_relative_difference": relative,
        "host_solves_per_objective": 3,
        "directional_fd_objective_calls": 2,
        "candidate_imports": 0, "candidate_calls": 0
    }
    (ROOT / "output/result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
