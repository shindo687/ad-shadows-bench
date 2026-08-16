"""Machine fingerprint and environment digest for a frozen snapshot.

Charter section 5 requires both in every `results/verified/` snapshot. The point is
not decoration: a speed ratio is meaningless without the machine it was taken on,
and a tolerance window is meaningless without the linear-algebra stack that
produced the numbers it was measured from.

EVERYTHING HERE IS MEASURED AT RUN TIME. Nothing is read from a lock file and
reported as if it were the running environment -- a lock file states what was
intended to be installed, and the two have diverged before in this project. The
lock file IS hashed, separately and under its own key, so that a snapshot can be
matched back to the package it was taken against; but the versions reported are the
ones `importlib.metadata` sees in the live interpreter.
"""

from __future__ import annotations

import hashlib
import os
import platform
import sys
from datetime import datetime, timezone


def _version(dist: str) -> str:
    try:
        from importlib.metadata import version
        return version(dist)
    except Exception:                              # noqa: BLE001
        return "not_installed"


def machine_fingerprint() -> dict:
    """The machine, as the interpreter sees it."""
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unreported",
        "python": platform.python_version(),
        "python_executable": sys.executable,
        "cpu_count_logical": os.cpu_count(),
        "byte_order": sys.byteorder,
    }


def file_digest(path: str) -> dict:
    """sha256 of a file, or a typed absence. Never a silent empty string."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
        return {"path": path, "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data)}
    except FileNotFoundError:
        return {"path": path, "sha256": None, "bytes": None,
                "status": "file_not_found"}
    except Exception as exc:                       # noqa: BLE001
        return {"path": path, "sha256": None, "bytes": None,
                "status": "unreadable: %s" % (exc,)}


def environment_digest(distributions, lock_files=()) -> dict:
    """Live versions of the named distributions, plus digests of any lock files.

    `distributions` is the list this problem's numbers actually depend on. It is
    passed in rather than discovered, because a whole `pip freeze` would change
    digest on every unrelated package bump and stop being a useful equality test.
    """
    versions = {name: _version(name) for name in distributions}
    payload = "\n".join("%s==%s" % (k, versions[k]) for k in sorted(versions))
    digest = {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "distribution_versions": versions,
        "distribution_versions_sha256": hashlib.sha256(
            payload.encode("utf-8")).hexdigest(),
        "measurement_note": ("versions read from importlib.metadata in the live "
                             "interpreter, not transcribed from a lock file"),
    }
    if lock_files:
        digest["lock_files"] = [file_digest(p) for p in lock_files]
    return digest


def jax_backend() -> dict:
    """The AD framework's backend, which is part of what a window is declared against."""
    try:
        import jax
        return {"jax_version": jax.__version__,
                "backend": jax.default_backend(),
                "x64_enabled": bool(jax.config.read("jax_enable_x64"))}
    except Exception as exc:                       # noqa: BLE001
        return {"status": "unavailable: %s" % (exc,)}
