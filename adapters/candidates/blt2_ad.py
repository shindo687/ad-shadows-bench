"""Adapter: blt2-ad -> BandDerivativeCapability.

THE ONLY FILE IN THIS REPO THAT KNOWS blt2-ad EXISTS. Problem code reaches the
package through `adapters.registry`, which returns this object by capability name.

WHY THE SHADOW IS LOADED BY ABSOLUTE PATH RATHER THAN IMPORTED

`blt2-ad` is not installed and is not a package on sys.path: it is a working
directory whose entries are addressed as `entries/<slug>/shadow.py` relative to a
package root. Importing it by name would require putting that root on sys.path,
which would also expose `fixture.py` and `ci/` -- and `fixture.py` is exactly the
CI-graded configuration this problem must NOT reuse (spec section 9a). Loading the
one shadow module by file path keeps the rest of the package unreachable, so the
"benchmark accidentally re-runs the CI gate" failure cannot happen quietly.

The shadow module itself imports only numpy and jax, which is what makes this
possible; if a future candidate needs its own package root, that belongs here, in
its own adapter, and not in the problem.

WHICH ROUTE THROUGH THE PACKAGE IS TAKEN, AND WHY IT IS ONE ROUTE

blt2-ad ships two entries that could answer this capability: differentiate
`getbands_energy.band_energy` twice, or differentiate `getbands_velocity.
band_velocity` once for the second order. This adapter takes the FIRST route only
-- one scalar function, `jax.grad` and `jax.hessian` of it -- because the
capability declares one scientific product and two routes would make "the AD arm"
ambiguous. The second route is measured separately as a descriptive cross-check by
the problem (never as a gate), through `alternative_hessian` below, which is NOT
part of the capability protocol.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import numpy as np

DEFAULT_PACKAGE_ROOT = os.environ.get(
    "BLT2_AD_ROOT", "/home/pchou/Documents/LLM/blt2-ad")


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git_stamp(root: str) -> str:
    """Version stamp for the candidate. Never fabricated: if the working tree is
    dirty or not a repo, that is recorded rather than smoothed over, because a
    snapshot that names a clean commit for a dirty tree is a false provenance."""
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10)
        if head.returncode != 0:
            return "not_a_git_repo"
        dirty = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=20)
        suffix = "-dirty" if dirty.stdout.strip() else ""
        return head.stdout.strip()[:12] + suffix
    except Exception as exc:                      # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


class Blt2AdAdapter:
    """blt2-ad's `getbands_energy` shadow, behind BandDerivativeCapability."""

    name = "blt2-ad"
    capability = "band_derivative"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        self._energy_mod = _load(
            os.path.join(package_root, "entries/getbands_energy/shadow.py"),
            "_adbench_blt2ad_getbands_energy")
        self._velocity_mod = _load(
            os.path.join(package_root, "entries/getbands_velocity/shadow.py"),
            "_adbench_blt2ad_getbands_velocity")
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.entries_used = ["getbands_energy", "getbands_velocity"]
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    # -- capability ---------------------------------------------------------

    def prepare(self, equivalences, lattvec, coeffs, band_index):
        import jax.numpy as jnp
        c = self._energy_mod.prepare(equivalences, lattvec, coeffs)
        R = jnp.asarray(c["R_cart"])
        cre = jnp.asarray(c["c_re"])[band_index]
        cim = jnp.asarray(c["c_im"])[band_index]
        scalar = lambda k: self._energy_mod.band_energy(k, R, cre, cim)
        vel = lambda k: self._velocity_mod.band_velocity(k, R, cre, cim)
        state = {
            "R": R, "c_re": cre, "c_im": cim,
            "n_terms": int(c["n_terms"]), "nbands": int(c["nbands"]),
            "energy": scalar,
            "grad": self._jax.grad(scalar),
            "hess": self._jax.hessian(scalar),
            "closed_form_velocity": vel,
            "jac_of_closed_form_velocity": self._jax.jacobian(vel),
        }
        return state

    def energy(self, state, kcart) -> float:
        import jax.numpy as jnp
        return float(state["energy"](jnp.asarray(kcart, dtype=np.float64)))

    def gradient(self, state, kcart) -> np.ndarray:
        import jax.numpy as jnp
        return np.asarray(state["grad"](jnp.asarray(kcart, dtype=np.float64)),
                          dtype=np.float64)

    def hessian(self, state, kcart) -> np.ndarray:
        import jax.numpy as jnp
        return np.asarray(state["hess"](jnp.asarray(kcart, dtype=np.float64)),
                          dtype=np.float64)

    # -- descriptive only, NOT part of the capability ------------------------

    def alternative_hessian(self, state, kcart) -> np.ndarray:
        """Second order by the OTHER route the package offers: the Jacobian of the
        package's closed-form velocity. Reported as a descriptive cross-check so
        that a route disagreement would be visible; never used by a gate."""
        import jax.numpy as jnp
        return np.asarray(
            state["jac_of_closed_form_velocity"](jnp.asarray(kcart, dtype=np.float64)),
            dtype=np.float64)

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": ("jax.grad and jax.hessian of entries/getbands_energy/"
                      "shadow.py:band_energy"),
        }
