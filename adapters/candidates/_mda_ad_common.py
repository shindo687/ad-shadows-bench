"""Shared loading base for the mda-ad candidate adapters.

Private (leading underscore) and package-scoped: it is not a shared repo module and
no problem imports it. The integrator's 2026-08-16 convention splits candidate
adapters one topic per file; the two mda-ad topics still load their shadows the same
way, and duplicating that across the two files would give two places for the package
root and the version stamp to drift apart -- which would put two different candidate
versions on two snapshots taken in one session.

WHY SHADOWS ARE LOADED BY ABSOLUTE FILE PATH

Importing the package normally would put its `entries/*/tests/targets.py` on the
import path, and those carry the CI-graded fixtures both problems are required NOT
to reuse (each spec's section 9a). Loading the single shadow module by path keeps
the graded fixtures unreachable from problem code rather than merely unused.

WHY THE VERSION STAMP CARRIES A DIRTY MARKER

A snapshot naming a clean commit for a dirty working tree is false provenance, so
the marker is not optional.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import numpy as np

DEFAULT_PACKAGE_ROOT = os.environ.get(
    "MDA_AD_ROOT", "/home/pchou/Documents/LLM/mda-ad")


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git_stamp(root: str) -> str:
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10)
        if head.returncode != 0:
            return "not_a_git_repo"
        dirty = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=20)
        return head.stdout.strip()[:12] + ("-dirty" if dirty.stdout.strip() else "")
    except Exception as exc:                      # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


class MdaAdBase:
    """Package root, version stamp, JAX handle, and the by-path entry loader."""

    name = "mda-ad"

    def __init__(self, package_root: str | None = None):
        self.package_root = package_root or DEFAULT_PACKAGE_ROOT
        self.version = _git_stamp(self.package_root)
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def _entry(self, slug: str):
        return _load(os.path.join(self.package_root, "entries", slug, "shadow.py"),
                     "_adbench_mdaad_" + slug)

    @staticmethod
    def _arg(array):
        """numpy in, framework array out -- and only ever on this side of the boundary.

        The capability contract forbids a framework object from crossing it, so the
        conversion lives here rather than in problem code.
        """
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(array, dtype=np.float64))
