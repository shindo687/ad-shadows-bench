"""Adapter: quspin-ad -> ScalarCouplingSpectrumCapability.

THE ONLY FILE IN THIS REPO THAT KNOWS quspin-ad EXISTS. Same loading argument as
the blt2-ad adapter: the shadow is loaded by absolute file path so that the
package's `ci/hostfix.py` -- which is the CI-graded L=4 configuration this problem
must NOT reuse (spec section 9a) -- stays unreachable from problem code.

THE CHAIN RULE LIVES HERE, INSIDE THE DIFFERENTIATED FUNCTION

The capability differentiates w.r.t. the scalar h, not w.r.t. the coupling vector
theta. The affine map theta_k(h) = offsets[k] + slopes[k]*h is applied inside the
function handed to `jax.grad`, so the AD arm and the finite-difference arm are
differentiating in the same coordinate. Converting outside instead -- taking
dE/dtheta and multiplying by the slope afterwards -- would give the same number
here because the map is affine, but it would put the conversion in a different
place for each arm, and the fair contract's "same parameter coordinate" clause is
about where the derivative is taken, not about whether the arithmetic happens to
agree.

WHY THE SUM-OF-SPECTRUM DERIVATIVE IS A SEPARATE CALL

`d_spectrum_sum` differentiates sum(spectrum), not spectrum[0]. Gate G3 needs it
because the trace identity is what reaches the exactly degenerate levels; taking
it as a separate call rather than as a Jacobian of the whole spectrum keeps the
reverse-mode pass scalar-valued, which is the mode this package's entry was graded
in.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import numpy as np

DEFAULT_PACKAGE_ROOT = os.environ.get(
    "QUSPIN_AD_ROOT", "/home/pchou/Documents/LLM/quspin-ad")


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


class QuspinAdAdapter:
    """quspin-ad's `eigvalsh_spectrum` shadow, behind ScalarCouplingSpectrumCapability."""

    name = "quspin-ad"
    capability = "scalar_coupling_spectrum"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        self._mod = _load(
            os.path.join(package_root, "entries/eigvalsh_spectrum/shadow.py"),
            "_adbench_quspinad_eigvalsh_spectrum")
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.entries_used = ["eigvalsh_spectrum"]
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def prepare(self, operators):
        import jax.numpy as jnp
        ops = jnp.asarray(np.asarray(operators))

        def spectrum(offsets, slopes, h):
            theta = offsets + slopes * h
            return self._mod.eigvalsh_spectrum(theta, ops)

        e0 = lambda o, s, h: spectrum(o, s, h)[0]
        esum = lambda o, s, h: jnp.sum(spectrum(o, s, h))
        return {
            "ops": ops,
            "ns": int(np.asarray(operators).shape[-1]),
            "n_ops": int(np.asarray(operators).shape[0]),
            "spectrum": spectrum,
            "e0": e0,
            "d_e0": self._jax.grad(e0, argnums=2),
            "d_esum": self._jax.grad(esum, argnums=2),
        }

    @staticmethod
    def _args(offsets, slopes, h):
        import jax.numpy as jnp
        return (jnp.asarray(np.asarray(offsets, dtype=np.float64)),
                jnp.asarray(np.asarray(slopes, dtype=np.float64)),
                jnp.asarray(float(h)))

    def ground_energy(self, state, offsets, slopes, h) -> float:
        return float(state["e0"](*self._args(offsets, slopes, h)))

    def d_ground_energy(self, state, offsets, slopes, h) -> float:
        return float(state["d_e0"](*self._args(offsets, slopes, h)))

    def d_spectrum_sum(self, state, offsets, slopes, h) -> float:
        return float(state["d_esum"](*self._args(offsets, slopes, h)))

    # -- descriptive only, NOT part of the capability ------------------------

    def spectrum(self, state, offsets, slopes, h) -> np.ndarray:
        """Full spectrum from the candidate. Used only for the value pre-gate and
        for counting degeneracies in the snapshot, never inside a timed region."""
        return np.asarray(state["spectrum"](*self._args(offsets, slopes, h)),
                          dtype=np.float64)

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": ("jax.grad w.r.t. the scalar h of "
                      "entries/eigvalsh_spectrum/shadow.py:eigvalsh_spectrum, "
                      "with the affine h -> theta map inside the differentiated "
                      "function"),
        }
