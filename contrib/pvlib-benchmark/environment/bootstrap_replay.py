#!/usr/bin/env python3
"""Create the exact public pvlib replay environment from reviewed hashes."""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import urllib.request


HERE = Path(__file__).resolve().parent
VENV = HERE / ".venv"
LOCK = HERE / "replay-lock.json"
REQUIREMENTS = HERE / "requirements-replay.txt"


def reject_duplicate(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON token: {value}")


def require_finite(value: object, path: tuple[str, ...] = ()) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"non-finite JSON number at /{'/'.join(path)}")
    if isinstance(value, dict):
        for key, child in value.items():
            require_finite(child, path + (key,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            require_finite(child, path + (str(index),))


def load_lock() -> dict[str, object]:
    value = json.loads(
        LOCK.read_text(),
        object_pairs_hook=reject_duplicate,
        parse_constant=reject_constant,
    )
    require_finite(value)
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check_platform(lock: dict[str, object]) -> None:
    expected = lock["platform"]
    observed = {
        "implementation": platform.python_implementation(),
        "machine": platform.machine(),
        "python_major_minor": f"{sys.version_info.major}.{sys.version_info.minor}",
        "system": platform.system(),
    }
    if observed != expected:
        raise SystemExit(f"unsupported replay platform: expected={expected!r}, observed={observed!r}")


def safe_extract(archive: Path, destination: Path) -> None:
    destination_resolved = destination.resolve()
    with tarfile.open(archive, "r:gz") as handle:
        for member in handle.getmembers():
            target = (destination / member.name).resolve()
            if destination_resolved not in target.parents and target != destination_resolved:
                raise ValueError(f"archive member escapes destination: {member.name}")
        handle.extractall(destination, filter="data")


def main() -> int:
    lock = load_lock()
    check_platform(lock)
    if sha256(REQUIREMENTS) != lock["requirements_sha256"]:
        raise ValueError("requirements file hash differs from replay lock")
    source = lock["pvlib_source"]
    if not VENV.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    python = VENV / "bin" / "python"
    subprocess.run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--require-hashes",
            "-r",
            str(REQUIREMENTS),
        ],
        check=True,
    )
    downloads = VENV / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    archive = downloads / "pvlib-source.tar.gz"
    if not archive.exists() or sha256(archive) != source["archive_sha256"]:
        temporary = downloads / "pvlib-source.tar.gz.part"
        urllib.request.urlretrieve(source["archive_url"], temporary)
        if sha256(temporary) != source["archive_sha256"]:
            temporary.unlink(missing_ok=True)
            raise ValueError("downloaded pvlib source archive hash mismatch")
        os.replace(temporary, archive)
    source_parent = VENV / "src"
    source_root = source_parent / f"pvlib-python-{source['source_commit_pin']}"
    if not source_root.exists():
        source_parent.mkdir(parents=True, exist_ok=True)
        safe_extract(archive, source_parent)
    print(
        json.dumps(
            {
                "python": str(python),
                "pvlib_source": str(source_root),
                "replay_lock": str(LOCK),
                "status": "READY",
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
