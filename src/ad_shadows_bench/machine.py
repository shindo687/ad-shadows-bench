"""Machine fingerprint and environment digest for frozen snapshots.

CHARTER 5 requires both in every `results/verified/` snapshot. The point is not
decoration: a speed ratio is only descriptive if the reader can tell which
machine it came from, and a correctness window is only reproducible if the exact
package set is recoverable.

The digest is a sha256 over the interpreter's full installed distribution list,
sorted. That is stronger than naming a handful of packages by version, because a
transitive pin that moves silently -- a different LAPACK-bearing numpy wheel, say
-- changes the digest even though every named version stays put.

Nothing here is allowed to fail softly into a plausible-looking value: if a fact
cannot be read it is recorded as unavailable with the reason, because a snapshot
that reports a wrong CPU model is worse than one that reports none.

TWO DIGESTS, NOT ONE, AND THEY ANSWER DIFFERENT QUESTIONS. `env_digest` hashes
the WHOLE installed distribution list, so a transitive pin that moves silently --
a different LAPACK-bearing numpy wheel, say -- changes it. `versions` names the
handful of distributions a given problem's numbers actually depend on, which is
the part a human reads and the part that stays stable across unrelated bumps.
An earlier draft of this repo split those two across two modules with two
contradictory rationales for which one was correct; they are both correct, for
different questions, and they live together here.
"""

from __future__ import annotations

import hashlib
import importlib.metadata as md
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone


def _cpu_model() -> str:
    """The CPU marketing name. `platform.processor()` returns "x86_64" on Linux,
    which does not identify a machine, so /proc/cpuinfo is read instead."""
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError as exc:
        return "unavailable: %s" % (exc,)
    return "unavailable: no model name line in /proc/cpuinfo"


def _blas_info() -> dict:
    """Which BLAS/LAPACK numpy is bound to.

    Load-bearing for both problems: ADBC-QUSPIN-01's arm C and arm B both go
    through LAPACK's Hermitian eigensolver, and its identity is part of what the
    measured eigenvalue-resolution threshold in gate G2 is a property of.
    """
    try:
        import numpy as np
        cfg = np.show_config(mode="dicts")
        out = {}
        for name, dep in (cfg.get("Build Dependencies") or {}).items():
            if name.lower() in ("blas", "lapack"):
                out[name] = {k: dep.get(k) for k in ("name", "version", "pc file directory")}
        return out or {"note": "numpy reported no BLAS/LAPACK build dependencies"}
    except Exception as exc:                       # noqa: BLE001
        return {"unavailable": str(exc)}


def _thread_env() -> dict:
    """Thread-count environment. Recorded rather than pinned: a timing number
    taken under an unrecorded thread count is not reproducible, and pinning it
    here would silently change what the host does relative to normal use."""
    keys = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS", "XLA_FLAGS", "JAX_PLATFORMS")
    return {k: os.environ.get(k) for k in keys}


def distributions() -> list[str]:
    """Every installed distribution as "name==version", sorted, deduplicated."""
    seen = set()
    for dist in md.distributions():
        name = dist.metadata["Name"]
        if not name:
            continue
        seen.add("%s==%s" % (name, dist.version))
    return sorted(seen)


def env_digest() -> dict:
    dists = distributions()
    blob = "\n".join(dists).encode("utf-8")
    return {
        "sha256": hashlib.sha256(blob).hexdigest(),
        "n_distributions": len(dists),
        "distributions": dists,
    }


def _git_stamp(root: str) -> str:
    """HEAD of a working tree, with a dirty marker. A snapshot that names a clean
    commit for a dirty tree is false provenance, so the marker is not optional."""
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=15)
        if head.returncode != 0:
            return "not_a_git_repo"
        dirty = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=30)
        return head.stdout.strip()[:12] + ("-dirty" if dirty.stdout.strip() else "")
    except Exception as exc:                       # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


def fingerprint(bench_root: str | None = None) -> dict:
    """The full machine + environment block that goes into a frozen snapshot."""
    uname = platform.uname()
    block = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "machine": {
            "cpu_model": _cpu_model(),
            "arch": uname.machine,
            "cpu_count_logical": os.cpu_count(),
            "system": uname.system,
            "kernel": uname.release,
            "node_sha256_12": hashlib.sha256(uname.node.encode()).hexdigest()[:12],
        },
        "interpreter": {
            "python": platform.python_version(),
            "executable": sys.executable,
            "implementation": platform.python_implementation(),
        },
        "blas_lapack": _blas_info(),
        "thread_env": _thread_env(),
        "env_digest": env_digest(),
    }
    if bench_root:
        block["bench_repo_commit"] = _git_stamp(bench_root)
    return block


def jax_backend() -> dict:
    """The AD framework's backend. Part of what a correctness window is declared
    against: an x64-disabled JAX would silently make every arm-A number float32."""
    try:
        import jax
        return {"jax_version": jax.__version__,
                "backend": jax.default_backend(),
                "x64_enabled": bool(jax.config.read("jax_enable_x64"))}
    except Exception as exc:                       # noqa: BLE001
        return {"status": "unavailable: %s" % (exc,)}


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


def versions(names: list[str]) -> dict:
    """Named distribution versions, for the human-readable part of a snapshot.
    The digest above is the machine-authoritative part; this is the label."""
    out = {}
    for name in names:
        try:
            out[name] = md.version(name)
        except md.PackageNotFoundError:
            out[name] = "not_installed"
    return out


_SANITISE = re.compile(r"[^0-9a-zA-Z._-]")


def slug(text: str) -> str:
    return _SANITISE.sub("-", text).strip("-").lower()
