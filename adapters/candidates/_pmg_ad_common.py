"""Shared plumbing for the three pmg-ad topic adapters.

Split out under the integrator's 2026-08-16 convention, which gives each new
capability its own `adapters/capabilities_<pkg>_<topic>.py` and
`adapters/candidates/<pkg>_ad_<topic>.py`. Three topic files would otherwise carry
three identical copies of the loader and the version stamp, and a copy that drifted
would put a different provenance on one of three snapshots taken in the same batch.

WHY THE SHADOWS ARE LOADED BY ABSOLUTE PATH RATHER THAN IMPORTED

`pmg-ad` is not installed and is not a package on sys.path: it is a working
directory whose entries are addressed as `entries/<slug>/shadow.py` relative to a
package root. Importing it by name would require putting that root on sys.path,
which would also expose `ci/` and every entry's `tests/targets.py` -- and those
test files carry exactly the CI-graded configurations these problems must NOT
reuse (each spec's section 9a). Loading one shadow module per entry by file path
keeps the rest of the package unreachable, so the "benchmark accidentally re-runs
the CI gate" failure cannot happen quietly.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

DEFAULT_PACKAGE_ROOT = os.environ.get("PMG_AD_ROOT", "/home/pchou/Documents/LLM/pmg-ad")


def load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def git_stamp(root: str) -> str:
    """Version stamp for the candidate. Never fabricated: a dirty tree or a
    non-repo is recorded as such, because a snapshot naming a clean commit for a
    dirty tree is false provenance."""
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10)
        if head.returncode != 0:
            return "not_a_git_repo"
        dirty = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=20)
        return head.stdout.strip()[:12] + ("-dirty" if dirty.stdout.strip() else "")
    except Exception as exc:                          # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


class PmgAdBase:
    """Common construction for every pmg-ad adapter: one version stamp, one jax
    configuration, one entry loader.

    `jax_enable_x64` is set here rather than left to the candidate's own modules.
    They do set it, but they set it at import time, and an adapter constructed
    after some other module had already committed the backend would silently make
    every arm-A number float32 -- which the package's own README calls out as a
    failure that "looks like tolerances are mysteriously loose".
    """

    name = "pmg-ad"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = git_stamp(package_root)
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def _entry(self, entry: str, alias: str):
        return load_module(os.path.join(self.package_root, "entries", entry, "shadow.py"),
                           "_adbench_pmgad_%s" % alias)


def register_one(registry_module, capability: str, factory) -> dict:
    """Install one capability through the registry's PUBLIC seam.

    `adapters.registry.register` is idempotent for an identical factory and
    REFUSES to overwrite a different one. Passing the class object keeps that
    idempotence real: the same object is handed over on every call in a process,
    so a driver may register freely at startup without racing another agent's
    adapter. An earlier revision of this batch wrote into `registry._REGISTRY`
    directly -- exactly the silent-overwrite behaviour the public function was
    added to refuse.
    """
    registry_module.register(capability, "pmg-ad", factory)
    return {
        "mechanism": "adapters.registry.register (public runtime seam, added in d9bf461)",
        "capability": capability,
        "candidate": "pmg-ad",
    }
