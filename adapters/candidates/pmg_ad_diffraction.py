"""Adapter: pmg-ad -> `interplanar_spacing_jacobian` (ADBC-PMG-03).

The capability contract is `adapters/capabilities_pmg_diffraction.py`.

FORWARD MODE, AND IT IS A MEASUREMENT RATHER THAN A HABIT

`jax.jacfwd`, not `jax.jacobian`: the output is the reflection count and the input
is six, so reverse mode would cost the wrong one of the two. ADBC-PMG-03 exists to
measure a regime where AD's usual parameter-count argument does not apply, and
reverse mode here would add an implementation handicap on top of the real one --
after which the measurement would be of the choice, not of the regime.

`vmap` OVER THE REFLECTION LIST, USING THE CANDIDATE'S OWN FUNCTION UNCHANGED

The package's `d_hkl` takes one Miller index at a time. Vectorising it with `vmap`
leaves the candidate's function exactly as shipped instead of rewriting it into a
batched form the package does not offer -- which would make the AD arm a benchmark
artefact rather than the package under test.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates._pmg_ad_common import (DEFAULT_PACKAGE_ROOT, PmgAdBase,
                                                register_one)

CAPABILITY = "interplanar_spacing_jacobian"


class PmgAdSpacingAdapter(PmgAdBase):
    """`entries/lattice_d_hkl`, behind InterplanarSpacingJacobianCapability."""

    capability = CAPABILITY

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._mod = self._entry("lattice_d_hkl", "lattice_d_hkl")
        self.entries_used = ["lattice_d_hkl"]

    def prepare(self, reflections, free_entries):
        import jax.numpy as jnp
        hkl = jnp.asarray(np.asarray(reflections, dtype=np.float64))
        rows = jnp.asarray(np.asarray([e[0] for e in free_entries], dtype=np.int32))
        cols = jnp.asarray(np.asarray([e[1] for e in free_entries], dtype=np.int32))

        def spacings_from_matrix(matrix):
            return self._jax.vmap(lambda h: self._mod.d_hkl(matrix, h))(hkl)

        def spacings_from_free(free, template):
            matrix = template.at[rows, cols].set(free)
            return spacings_from_matrix(matrix)

        def spacings_from_flat9(flat):
            return spacings_from_matrix(flat.reshape(3, 3))

        return {
            "hkl": hkl, "rows": rows, "cols": cols,
            "free_entries": tuple(tuple(e) for e in free_entries),
            "spacings_fn": spacings_from_matrix,
            "jacobian_fn": self._jax.jacfwd(spacings_from_free, argnums=0),
            "jacobian9_fn": self._jax.jacfwd(spacings_from_flat9),
            "mode": "forward (jax.jacfwd)",
        }

    def spacings(self, state, matrix) -> np.ndarray:
        import jax.numpy as jnp
        return np.asarray(state["spacings_fn"](jnp.asarray(matrix, dtype=np.float64)),
                          dtype=np.float64)

    def jacobian(self, state, matrix) -> np.ndarray:
        import jax.numpy as jnp
        matrix = np.asarray(matrix, dtype=np.float64)
        free = jnp.asarray(np.array([matrix[p, q] for (p, q) in state["free_entries"]]))
        template = jnp.asarray(matrix)
        return np.asarray(state["jacobian_fn"](free, template), dtype=np.float64)

    def jacobian_all_entries(self, state, matrix) -> np.ndarray:
        import jax.numpy as jnp
        flat = jnp.asarray(np.asarray(matrix, dtype=np.float64).reshape(9))
        return np.asarray(state["jacobian9_fn"](flat), dtype=np.float64)

    def describe(self) -> dict:
        return {"name": self.name, "capability": self.capability, "version": self.version,
                "package_root": self.package_root, "entries_used": self.entries_used,
                "framework": self.framework,
                "route": ("jax.jacfwd of entries/lattice_d_hkl/shadow.py:d_hkl, vmapped over "
                          "the reflection list, with the free-entry scatter inside the "
                          "differentiated function"),
                "mode_note": ("forward mode because the output dimension is the reflection "
                              "count and the input dimension is six; reverse mode would cost "
                              "the wrong one of the two")}


def register(registry_module) -> dict:
    return register_one(registry_module, CAPABILITY, PmgAdSpacingAdapter)
