"""blt2-ad adapters for Wave-2A heat-capacity capabilities."""

from __future__ import annotations

import os

import numpy as np

from adapters.capabilities_blt2_heat_capacity import (
    DOS_HISTOGRAM_WEIGHTS_PROTOCOL,
    HEAT_CAPACITY_DOS_PROTOCOL,
    HEAT_CAPACITY_WEIGHTS_PROTOCOL,
)
from adapters.candidates.blt2_ad import DEFAULT_PACKAGE_ROOT, _git_stamp, _load


class _Blt2AdHeatCapacityBase:
    name = "blt2-ad"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def _entry(self, slug: str):
        return _load(os.path.join(self.package_root, "entries", slug, "shadow.py"),
                     "_adbench_blt2ad_wave2_%s" % slug)

    @staticmethod
    def _x(values):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(values, dtype=np.float64))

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


class Blt2AdHeatCapacityDosAdapter(_Blt2AdHeatCapacityBase):
    """``calc_cv`` behind the BLT2-04 host-specific protocol."""

    capability = HEAT_CAPACITY_DOS_PROTOCOL
    entries_used = ["calc_cv"]
    route = ("jax.grad w.r.t. DOS of entries/calc_cv/shadow.py:calc_cv at "
             "frozen epsilon, temperature, chemical potential, and dosweight")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._cv = self._entry("calc_cv")

    def prepare(self, epsilon, temperature, mu, dosweight):
        import jax.numpy as jnp
        from BoltzTraP2.units import BOLTZMANN

        eps = jnp.asarray(np.asarray(epsilon, dtype=np.float64))
        mur = jnp.asarray(np.asarray([mu], dtype=np.float64))
        kBTr = jnp.asarray(np.asarray([temperature * BOLTZMANN], dtype=np.float64))
        occupancy = float(dosweight)

        def heat_capacity(dos):
            return self._cv.calc_cv(
                dos, eps, mur, kBTr, dosweight=occupancy)[0, 0]

        return {
            "heat_capacity_fn": heat_capacity,
            "heat_capacity_gradient_fn": self._jax.grad(heat_capacity),
            "n_energy": int(np.asarray(epsilon).size),
        }

    def heat_capacity(self, state, dos) -> float:
        return float(state["heat_capacity_fn"](self._x(dos)))

    def heat_capacity_gradient(self, state, dos) -> np.ndarray:
        return np.asarray(state["heat_capacity_gradient_fn"](self._x(dos)),
                          dtype=np.float64)


class Blt2AdHeatCapacitySampleWeightsAdapter(_Blt2AdHeatCapacityBase):
    """``dos_weights -> calc_cv`` behind BLT2-05's compound protocol."""

    capability = HEAT_CAPACITY_WEIGHTS_PROTOCOL
    entries_used = ["dos_weights", "calc_cv"]
    route = ("jax.jacobian of entries/dos_weights/shadow.py and jax.grad of its "
             "composition into entries/calc_cv/shadow.py at frozen controls")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._dos = self._entry("dos_weights")
        self._cv = self._entry("calc_cv")

    def prepare(self, energy_samples, erange, n_bins, temperature, mu, dosweight):
        import jax.numpy as jnp
        from BoltzTraP2.units import BOLTZMANN

        prepared = self._dos.prepare(
            np.asarray(energy_samples, dtype=np.float64), tuple(erange), int(n_bins))
        M = jnp.asarray(prepared["M"])
        nkpt, de = int(prepared["nkpt"]), float(prepared["de"])
        edges = np.asarray(prepared["edges"], dtype=np.float64)
        epsilon = jnp.asarray(0.5 * (edges[:-1] + edges[1:]))
        mur = jnp.asarray(np.asarray([mu], dtype=np.float64))
        kBTr = jnp.asarray(np.asarray([temperature * BOLTZMANN], dtype=np.float64))
        occupancy = float(dosweight)

        def histogram(weights):
            return self._dos.dos_from_weights(weights, M, nkpt, de)

        def heat_capacity_dos(dos):
            return self._cv.calc_cv(
                dos, epsilon, mur, kBTr, dosweight=occupancy)[0, 0]

        def heat_capacity_weights(weights):
            return heat_capacity_dos(histogram(weights))

        return {
            "histogram_fn": histogram,
            "histogram_jacobian_fn": self._jax.jacobian(histogram),
            "heat_capacity_dos_fn": heat_capacity_dos,
            "heat_capacity_dos_gradient_fn": self._jax.grad(heat_capacity_dos),
            "heat_capacity_weights_fn": heat_capacity_weights,
            "heat_capacity_weights_gradient_fn": self._jax.grad(
                heat_capacity_weights),
            "n_samples": int(np.asarray(energy_samples).size),
            "n_bins": int(n_bins),
        }

    def dos_histogram(self, state, sample_weights) -> np.ndarray:
        return np.asarray(state["histogram_fn"](self._x(sample_weights)),
                          dtype=np.float64)

    def dos_histogram_jacobian(self, state, sample_weights) -> np.ndarray:
        return np.asarray(state["histogram_jacobian_fn"](
            self._x(sample_weights)), dtype=np.float64)

    def heat_capacity(self, state, sample_weights) -> float:
        return float(state["heat_capacity_weights_fn"](self._x(sample_weights)))

    def heat_capacity_gradient(self, state, sample_weights) -> np.ndarray:
        return np.asarray(state["heat_capacity_weights_gradient_fn"](
            self._x(sample_weights)), dtype=np.float64)

    def heat_capacity_wrt_dos(self, state, dos) -> np.ndarray:
        return np.asarray(state["heat_capacity_dos_gradient_fn"](self._x(dos)),
                          dtype=np.float64)


class Blt2AdDosHistogramSampleWeightsAdapter(_Blt2AdHeatCapacityBase):
    """Direct histogram route with no dependency on downstream ``calc_cv``."""

    capability = DOS_HISTOGRAM_WEIGHTS_PROTOCOL
    entries_used = ["dos_weights"]
    route = ("jax.jacobian w.r.t. sample weights of "
             "entries/dos_weights/shadow.py; no downstream entry is loaded")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._dos = self._entry("dos_weights")

    def prepare(self, energy_samples, erange, n_bins):
        import jax.numpy as jnp

        prepared = self._dos.prepare(
            np.asarray(energy_samples, dtype=np.float64), tuple(erange), int(n_bins))
        M = jnp.asarray(prepared["M"])
        nkpt, de = int(prepared["nkpt"]), float(prepared["de"])

        def histogram(weights):
            return self._dos.dos_from_weights(weights, M, nkpt, de)

        return {
            "histogram_fn": histogram,
            "histogram_jacobian_fn": self._jax.jacobian(histogram),
            "n_samples": int(np.asarray(energy_samples).size),
            "n_bins": int(n_bins),
        }

    def dos_histogram(self, state, sample_weights) -> np.ndarray:
        return np.asarray(state["histogram_fn"](self._x(sample_weights)),
                          dtype=np.float64)

    def dos_histogram_jacobian(self, state, sample_weights) -> np.ndarray:
        return np.asarray(state["histogram_jacobian_fn"](
            self._x(sample_weights)), dtype=np.float64)
