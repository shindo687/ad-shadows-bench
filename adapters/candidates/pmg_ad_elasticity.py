"""Adapter: pmg-ad -> `elastic_moduli_jacobian` (ADBC-PMG-02).

The capability contract is `adapters/capabilities_pmg_elasticity.py`.

WHICH FUNCTIONS ARE REGISTERED ENTRIES AND WHICH ARE NOT

pmg-ad's README states that its API surface is the entry list and that there is no
claim outside it. Six of the eight graded moduli are registered entries and are
reached through their own entry's shadow module. `g_voigt` and `g_reuss` are NOT
entries: they are helper functions inside the `elastic_g_vrh` module. The
distinction is carried in `api_surface()` and into the frozen snapshot, so a gate
result on a helper is reported outside the package's own claim rather than as a
defect against it. A benchmark that silently promoted a helper into a claim would
be grading the package against a promise it never made.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates._pmg_ad_common import (DEFAULT_PACKAGE_ROOT, PmgAdBase,
                                                register_one)

CAPABILITY = "elastic_moduli_jacobian"

#: Graded name -> (entry slug, attribute). These are REGISTERED entries.
_ENTRY_FOR = {
    "k_voigt": ("elastic_k_voigt", "k_voigt"),
    "k_reuss": ("elastic_k_reuss", "k_reuss"),
    "k_vrh": ("elastic_k_vrh", "k_vrh"),
    "g_vrh": ("elastic_g_vrh", "g_vrh"),
    "y_mod": ("elastic_y_mod", "y_mod"),
    "universal_anisotropy": ("elastic_universal_anisotropy", "universal_anisotropy"),
}
#: Reached inside a registered entry's module, but not entries themselves.
_HELPER_FOR = {
    "g_voigt": ("elastic_g_vrh", "g_voigt"),
    "g_reuss": ("elastic_g_vrh", "g_reuss"),
}


class PmgAdElasticAdapter(PmgAdBase):
    """The elastic entry family, behind ElasticModuliJacobianCapability."""

    capability = CAPABILITY

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._modules = {}
        self._functions = {}
        self._origin = {}
        for name, (entry, attribute) in list(_ENTRY_FOR.items()) + list(_HELPER_FOR.items()):
            if entry not in self._modules:
                self._modules[entry] = self._entry(entry, entry)
            self._functions[name] = getattr(self._modules[entry], attribute)
            self._origin[name] = {
                "entry": entry, "attribute": attribute,
                "is_registered_entry": name in _ENTRY_FOR,
            }
        self._modules["elastic_compliance_tensor"] = self._entry(
            "elastic_compliance_tensor", "elastic_compliance_tensor")
        self.entries_used = sorted(self._modules)

    def prepare(self):
        return {"jacobians": {name: self._jax.jacobian(fn)
                              for name, fn in self._functions.items()}}

    def value(self, state, name: str, c_voigt) -> float:
        import jax.numpy as jnp
        return float(self._functions[name](jnp.asarray(c_voigt, dtype=np.float64)))

    def jacobian(self, state, name: str, c_voigt) -> np.ndarray:
        import jax.numpy as jnp
        return np.asarray(state["jacobians"][name](jnp.asarray(c_voigt, dtype=np.float64)),
                          dtype=np.float64)

    def compliance(self, state, c_voigt) -> np.ndarray:
        import jax.numpy as jnp
        module = self._modules["elastic_compliance_tensor"]
        return np.asarray(module.compliance_voigt(jnp.asarray(c_voigt, dtype=np.float64)),
                          dtype=np.float64)

    def api_surface(self, state=None) -> dict:
        return {
            "per_quantity": self._origin,
            "registered_entries": sorted(n for n, o in self._origin.items()
                                         if o["is_registered_entry"]),
            "helpers_not_registered_entries": sorted(n for n, o in self._origin.items()
                                                     if not o["is_registered_entry"]),
            "note": ("pmg-ad's README states 'the API surface is the entry list; there is no "
                     "claim outside it'. g_voigt and g_reuss are helper functions inside the "
                     "elastic_g_vrh entry module, not entries, so a gate result on them is "
                     "reported outside the package's own claim rather than as a defect"),
        }

    def describe(self) -> dict:
        return {"name": self.name, "capability": self.capability, "version": self.version,
                "package_root": self.package_root, "entries_used": self.entries_used,
                "framework": self.framework,
                "route": ("jax.jacobian of each entry's own shadow function, over the 36 "
                          "unconstrained Voigt entries"),
                "api_surface": self.api_surface()}


def register(registry_module) -> dict:
    return register_one(registry_module, CAPABILITY, PmgAdElasticAdapter)
