"""Adapter: mda-ad -> SuperpositionGradientCapability. Used by ADBC-MDA-02.

ONE OF THE TWO FILES IN THIS REPO THAT KNOWS mda-ad EXISTS. The shadows are loaded by
absolute file path so the package's `entries/*/tests/targets.py` -- carrying the
CI-graded 10-point uniform-weight fixture this problem must NOT reuse (spec section
9a) -- stays unreachable from problem code.

The capability contract this implements is `adapters/capabilities_mda_superposition.py`.
File split per the integrator's 2026-08-16 convention (one topic per candidate file,
named by package so parallel agents never contend).

WHY THE ROTATION JACOBIAN IS A REVERSE-MODE PASS

`rotation_jacobian` returns d(3x3)/d(N,3). Reverse mode costs one pass per OUTPUT
element (9) and forward mode one per INPUT (3N = 72 at this problem's size), so
reverse is the cheaper direction here and `jax.jacrev` is what this adapter uses.
Recorded because it is a property of this problem's shape, not a general fact: the
same call at N = 3 would favour the other mode.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates._mda_ad_common import MdaAdBase


class MdaAdSuperpositionGradientAdapter(MdaAdBase):
    """mda-ad's `qcprot_calc_rmsd_rotational_matrix` shadow, behind
    SuperpositionGradientCapability.

    Both products come from the same shadow, and the rotation product is the one with
    no analytic arm anywhere -- spec section 4. The adapter exposes them as two calls
    so the snapshot can time and grade them separately.
    """

    capability = "superposition_gradient"

    def __init__(self, package_root: str | None = None):
        super().__init__(package_root)
        self._qcprot = self._entry("qcprot_calc_rmsd_rotational_matrix")
        self._align = self._entry("align_rotation_matrix")
        self._det = self._entry("mdamath_sarrus_det")
        self.entries_used = [
            "qcprot_calc_rmsd_rotational_matrix",
            "align_rotation_matrix (descriptive route only)",
            "mdamath_sarrus_det (descriptive route only)",
        ]

    def prepare(self, conf, weights):
        import jax.numpy as jnp
        conf_j = jnp.asarray(np.asarray(conf, dtype=np.float64))
        w_j = jnp.asarray(np.asarray(weights, dtype=np.float64))

        def rmsd(ref):
            return self._qcprot.rmsd_only(ref, conf_j, weights=w_j)

        def rotation_flat(ref):
            return self._qcprot.rotation_only_flat(ref, conf_j, weights=w_j)

        def det_route(ref):
            """det(R) via the sarrus_det entry; identically 1, so its gradient is 0."""
            return self._det.sarrus_det(rotation_flat(ref).reshape(3, 3))

        def align_rmsd(ref):
            """The sibling entry, which normalises weights by their mean."""
            return self._align.rmsd_only(ref, conf_j, weights=w_j)

        return {
            "conf": conf_j, "weights": w_j,
            "n_points": int(np.asarray(conf).shape[0]),
            "rmsd": rmsd,
            "rotation_flat": rotation_flat,
            "rmsd_gradient": self._jax.grad(rmsd),
            "rotation_jacobian": self._jax.jacrev(rotation_flat),
            "rmsd_gradient_jit": self._jax.jit(self._jax.grad(rmsd)),
            "rotation_jacobian_jit": self._jax.jit(self._jax.jacrev(rotation_flat)),
            "det_gradient": self._jax.grad(det_route),
            "det_value": det_route,
            "align_rmsd": align_rmsd,
        }

    def rmsd(self, state, ref) -> float:
        return float(state["rmsd"](self._arg(ref)))

    def rotation(self, state, ref) -> np.ndarray:
        return np.asarray(state["rotation_flat"](self._arg(ref)),
                          dtype=np.float64).reshape(3, 3)

    def rmsd_gradient(self, state, ref) -> np.ndarray:
        return np.asarray(state["rmsd_gradient"](self._arg(ref)), dtype=np.float64)

    def rotation_jacobian(self, state, ref) -> np.ndarray:
        """d(R)/d(ref), shape (3,3,N,3) in the host's axis order."""
        n = state["n_points"]
        flat = np.asarray(state["rotation_jacobian"](self._arg(ref)), dtype=np.float64)
        return flat.reshape(3, 3, n, 3)

    # -- descriptive only, NOT part of the capability -------------------------

    def rmsd_gradient_jit(self, state, ref) -> np.ndarray:
        return np.asarray(state["rmsd_gradient_jit"](self._arg(ref)), dtype=np.float64)

    def rotation_jacobian_jit(self, state, ref) -> np.ndarray:
        n = state["n_points"]
        flat = np.asarray(state["rotation_jacobian_jit"](self._arg(ref)), dtype=np.float64)
        return flat.reshape(3, 3, n, 3)

    def det_gradient_route(self, state, ref) -> dict:
        """Spec D3. d(det R)/dref through the sarrus_det entry; exactly zero."""
        arg = self._arg(ref)
        return {"det_value": float(state["det_value"](arg)),
                "det_gradient_max_abs": float(np.abs(
                    np.asarray(state["det_gradient"](arg), dtype=np.float64)).max())}

    def alt_convention_rmsd(self, state, ref) -> float:
        """Spec D4. The sibling entry's RMSD, which normalises the weights."""
        return float(state["align_rmsd"](self._arg(ref)))

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "capability_contract": "adapters/capabilities_mda_superposition.py",
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": ("jax.grad and jax.jacrev of entries/"
                      "qcprot_calc_rmsd_rotational_matrix/shadow.py with respect to ref, "
                      "conf and weights held fixed"),
            "jacobian_mode": ("reverse mode (jax.jacrev): 9 output elements against 3N "
                              "inputs makes reverse the cheaper direction AT THIS PROBLEM'S "
                              "SIZE; not a general claim"),
            "descriptive_routes": {
                "det_gradient_route": "d(det R)/dref through entries/mdamath_sarrus_det",
                "alt_convention_rmsd": "entries/align_rotation_matrix, which normalises weights",
                "*_jit": "jit-compiled variants; reported, not the arm",
            },
        }


CAPABILITY_NAME = "superposition_gradient"
CANDIDATE_NAME = "mda-ad"

#: Sampled once at import; see the sibling topic module for why a second
#: register() call must not mistake its own earlier work for a file-borne row.
from adapters import registry as _registry_at_import          # noqa: E402
_PRESENT_AT_IMPORT = CANDIDATE_NAME in _registry_at_import.available(CAPABILITY_NAME)


def register(registry_module) -> dict:
    """Register this capability row at driver startup. Returns snapshot provenance.

    Same seam and same non-clobbering rule as the sibling topic module; see its
    docstring. Registering per topic rather than both at once keeps each driver's
    snapshot naming exactly the row that driver depends on.
    """
    in_file = _PRESENT_AT_IMPORT
    if CANDIDATE_NAME not in registry_module.available(CAPABILITY_NAME):
        registry_module.register(CAPABILITY_NAME, CANDIDATE_NAME,
                                 MdaAdSuperpositionGradientAdapter)
    return {
        "registry_row_source": ("present_in_adapters/registry.py" if in_file
                                else "registered_at_runtime_via_public_api"),
        "registry_api": "adapters.registry.register (integrator-added 2026-08-16, "
                        "idempotent and non-clobbering)",
        "rows_registered": [] if in_file else ["%s/%s" % (CAPABILITY_NAME, CANDIDATE_NAME)],
        "rows_already_in_file": ["%s/%s" % (CAPABILITY_NAME, CANDIDATE_NAME)] if in_file else [],
        "layout": ("integrator convention 2026-08-16: capability Protocol in "
                   "adapters/capabilities_mda_superposition.py, candidate in "
                   "adapters/candidates/mda_ad_superposition.py, registered by the driver "
                   "at startup; adapters/registry.py and the shared modules stay read-only "
                   "for problem agents"),
    }
