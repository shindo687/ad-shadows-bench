"""Shared loading machinery for the fipy-ad candidate adapters.

Split out of a single `fipy_ad.py` on 2026-08-16 when the integrator added
`registry.register()` and set the convention that a capability's Protocol lives
in `adapters/capabilities_fipy_<topic>.py` and its candidate implementation in
`adapters/candidates/fipy_ad_<topic>.py`, named per package so two packages
answering the same capability cannot collide.

THE FILES THAT KNOW fipy-ad EXISTS ARE THESE AND ONLY THESE. Same loading
argument as the blt2-ad and quspin-ad adapters: each shadow is loaded by absolute
file path, so the package's `ci/hostfix.py` -- which carries the CI-graded 8-cell
T2 configuration and the 4-vertex geometry configuration that all three problems
must NOT reuse (each spec's section 9a) -- stays unreachable from problem code.
Nothing under `ci/` is importable through any of these adapters.

This module holds only what all three share: where the package root is, how a
shadow is loaded, how the version stamp is taken, and the `describe()` block that
goes into a frozen snapshot. It is deliberately free of any capability semantics;
each topic file argues its own.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import time

import numpy as np

DEFAULT_PACKAGE_ROOT = os.environ.get(
    "FIPY_AD_ROOT", "/home/pchou/Documents/LLM/fipy-ad")


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git_stamp(root: str) -> str:
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=15)
        if head.returncode != 0:
            return "not_a_git_repo"
        dirty = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=30)
        return head.stdout.strip()[:12] + ("-dirty" if dirty.stdout.strip() else "")
    except Exception as exc:                          # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


class _FipyAdBase:
    name = "fipy-ad"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def _entry(self, slug: str):
        return _load(os.path.join(self.package_root, "entries", slug, "shadow.py"),
                     "_adbench_fipyad_%s" % slug)

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": self.route,
        }


