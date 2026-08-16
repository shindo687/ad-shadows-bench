"""Adapter: pmg-ad -> `periodic_electrostatic_force` (ADBC-PMG-01).

One of only two files in this repo that know pmg-ad exists at all (the other two
topic adapters being the others). Problem code reaches the package by capability
name through `adapters.registry` and never imports it.

The capability contract is `adapters/capabilities_pmg_electrostatics.py`.

ONE ROUTE, ON PURPOSE

The package registers both `ewald_total_energy` and `ewald_forces`, and their
shadow modules are byte-identical -- so taking both would make "the AD arm"
ambiguous while adding no information. This adapter differentiates
`ewald_total_energy`, which is the route the problem is about: whether the energy,
differentiated, reproduces the force the host hand-coded separately.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates._pmg_ad_common import (DEFAULT_PACKAGE_ROOT, PmgAdBase,
                                                register_one)

CAPABILITY = "periodic_electrostatic_force"


class PmgAdEwaldAdapter(PmgAdBase):
    """`entries/ewald_total_energy`, behind PeriodicElectrostaticForceCapability."""

    capability = CAPABILITY

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._mod = self._entry("ewald_total_energy", "ewald_total_energy")
        self.entries_used = ["ewald_total_energy"]

    def prepare(self, matrix, n_sites: int, acc_factor: float = 12.0, window: int = 5):
        import jax.numpy as jnp
        matrix = np.asarray(matrix, dtype=np.float64)
        params = self._mod.ewald_parameters(matrix, int(n_sites), acc_factor=acc_factor)
        gs, g2 = self._mod.reciprocal_vectors(matrix, params["gmax"], window=window)
        shifts = self._mod.real_space_images(matrix, params["rmax"], window=window)
        state = {
            "params": params,
            "gs": jnp.asarray(gs), "g2": jnp.asarray(g2),
            "shifts": jnp.asarray(shifts),
            "n_reciprocal_vectors": int(len(gs)),
            "n_real_space_images": int(len(shifts)),
            "window": int(window),
            "acc_factor": float(acc_factor),
        }

        def energy(cartesian, charges):
            return self._mod.total_energy(cartesian, charges, state["gs"], state["g2"],
                                          state["shifts"], params)

        state["energy_fn"] = energy
        state["grad_fn"] = self._jax.grad(energy, argnums=0)
        return state

    def energy(self, state, cartesian, charges) -> float:
        import jax.numpy as jnp
        return float(state["energy_fn"](jnp.asarray(cartesian, dtype=np.float64),
                                        jnp.asarray(charges, dtype=np.float64)))

    def forces(self, state, cartesian, charges) -> np.ndarray:
        """F = -dE/d(Cartesian), the host's measured convention."""
        import jax.numpy as jnp
        gradient = state["grad_fn"](jnp.asarray(cartesian, dtype=np.float64),
                                    jnp.asarray(charges, dtype=np.float64))
        return -np.asarray(gradient, dtype=np.float64)

    def energy_gradient(self, state, cartesian, charges) -> np.ndarray:
        """dE/d(Cartesian) with NO sign applied. Used only by gate G0(ii), which has
        to compare the host's analytic force against three candidate sign and
        coordinate conventions; handing it the raw gradient keeps the convention
        choice in the problem where the gate can see it."""
        import jax.numpy as jnp
        return np.asarray(state["grad_fn"](jnp.asarray(cartesian, dtype=np.float64),
                                           jnp.asarray(charges, dtype=np.float64)),
                          dtype=np.float64)

    def parameters(self, state) -> dict:
        params = dict(state["params"])
        params.update({"n_reciprocal_vectors": state["n_reciprocal_vectors"],
                       "n_real_space_images": state["n_real_space_images"],
                       "window": state["window"], "acc_factor": state["acc_factor"]})
        return {k: (float(v) if isinstance(v, (int, float, np.floating)) and
                    not isinstance(v, bool) else v) for k, v in params.items()}

    def describe(self) -> dict:
        return {"name": self.name, "capability": self.capability, "version": self.version,
                "package_root": self.package_root, "entries_used": self.entries_used,
                "framework": self.framework,
                "route": "jax.grad of entries/ewald_total_energy/shadow.py:total_energy",
                "route_note": ("the package registers ewald_forces as a separate entry whose "
                               "shadow module is byte-identical to this one; taking both would "
                               "make 'the AD arm' ambiguous, so one route is graded")}


def register(registry_module) -> dict:
    return register_one(registry_module, CAPABILITY, PmgAdEwaldAdapter)
