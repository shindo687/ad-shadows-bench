#!/usr/bin/env python3
"""Compact case entry; provides temporary legacy paths to the preserved core."""
from __future__ import annotations
import base64, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORE_SUFFIX = '.py'
SOFTWARE = 'pyfai'
EXTRA = []
PAYLOADS = {}

def main() -> int:
    (ROOT / "input").mkdir(exist_ok=True)
    (ROOT / "output").mkdir(exist_ok=True)
    links = {
        "inputs": "input", "expected": "output/reference",
        "attempts": "output/attempts", "results": "output/results",
        "fresh": "output/data", "source-evidence": "input/source-evidence",
        "tools": "core", "SOURCE_RECORD.md": "README.md", "REPRO_PLAN.md": "README.md",
        "expected.toml": "output/reference/expected.toml",
    }
    created_links = []
    created_payloads = []
    try:
        for old, new in links.items():
            old_path, target = ROOT / old, ROOT / new
            if target.exists() and not old_path.exists():
                old_path.symlink_to(os.path.relpath(target, old_path.parent), target_is_directory=target.is_dir())
                created_links.append(old_path)
        for relative, encoded in PAYLOADS.items():
            path = ROOT / relative
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(base64.b64decode(encoded))
                created_payloads.append(path)
        if CORE_SUFFIX == ".py":
            command = [sys.executable, str(ROOT / "case_runner.py"), *EXTRA, *sys.argv[1:]]
        else:
            julia = os.environ.get("JULIA_BIN") or shutil.which("julia")
            if not julia:
                fallback = Path("/home/hsh/julia-1.12.1/bin/julia")
                julia = str(fallback) if fallback.is_file() else None
            if not julia:
                raise RuntimeError("Julia not found; set JULIA_BIN")
            software_root = next(parent for parent in ROOT.parents if parent.name == SOFTWARE)
            command = [julia, "--startup-file=no", "--compiled-modules=existing",
                       f"--project={software_root / 'environment'}", str(ROOT / "case_runner.jl"), *sys.argv[1:]]
        env = os.environ.copy()
        env.update({"OMP_NUM_THREADS":"1", "OPENBLAS_NUM_THREADS":"1", "MKL_NUM_THREADS":"1", "JULIA_NUM_THREADS":"1"})
        completed = subprocess.run(command, cwd=ROOT, env=env)
        if completed.returncode:
            return completed.returncode
        native_toml = ROOT / "fresh-output.toml"
        native_json = ROOT / "fresh-output.json"
        if native_toml.is_file():
            shutil.move(str(native_toml), ROOT / "output/result.toml")
            if native_json.is_file():
                native_json.unlink()
        elif native_json.is_file():
            shutil.move(str(native_json), ROOT / "output/result.json")
        for path in ROOT.glob("fresh-arrays.*"):
            shutil.move(str(path), ROOT / "output" / path.name.replace("fresh-", ""))
        for path in (ROOT / "run-metadata.json", ROOT / "run-metadata.toml"):
            if path.exists():
                path.unlink()
        return 0
    finally:
        for path in reversed(created_payloads):
            if path.exists(): path.unlink()
        for path in reversed(created_links):
            if path.is_symlink(): path.unlink()

if __name__ == "__main__":
    raise SystemExit(main())
