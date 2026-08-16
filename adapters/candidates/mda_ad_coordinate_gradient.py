"""Adapter: mda-ad -> CoordinateGradientCapability. Used by ADBC-MDA-01.

ONE OF THE TWO FILES IN THIS REPO THAT KNOWS mda-ad EXISTS. Same loading argument as
the blt2-ad and quspin-ad adapters: the shadow is loaded by absolute file path so
that the package's `entries/*/tests/targets.py` -- which carries the CI-graded
12-atom fixture this problem must NOT reuse (spec section 9a) -- stays unreachable
from problem code.

The capability contract this implements is `adapters/capabilities_mda_coordinate_gradient.py`.
File split per the integrator's 2026-08-16 convention (one topic per candidate file,
named by package so parallel agents never contend); the two mda-ad topics previously
shared one `mda_ad.py`.

WHY THE GRADIENT IS A SINGLE REVERSE PASS

The output is one scalar and the input is 3N coordinates, so reverse mode costs one
pass against forward mode's 3N. That is the shape this entry's CI graded it in and
the shape the problem's parameter-count sweep (spec D6) walks along.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates._mda_ad_common import MdaAdBase


class MdaAdCoordinateGradientAdapter(MdaAdBase):
    """mda-ad's `atomgroup_radius_of_gyration` shadow, behind CoordinateGradientCapability.

    The differentiation variable is the full (N,3) coordinate array and the answer
    comes back in the host's own axis order. Both are fixed by the capability rather
    than left to the candidate, because they are part of the scientific product the
    fair contract makes all three arms share.
    """

    capability = "coordinate_gradient"

    def __init__(self, package_root: str | None = None):
        super().__init__(package_root)
        self._rg = self._entry("atomgroup_radius_of_gyration")
        self._moi = self._entry("atomgroup_moment_of_inertia")
        self.entries_used = ["atomgroup_radius_of_gyration",
                             "atomgroup_moment_of_inertia (descriptive route only)"]

    def prepare(self, masses):
        """Host-built masses -> an opaque candidate-side state. Outside every timed region."""
        import jax.numpy as jnp
        m = jnp.asarray(np.asarray(masses, dtype=np.float64))

        def value(coords):
            return self._rg.radius_of_gyration(coords, m)

        def trace_route(coords):
            """Rg via the inertia tensor: Rg^2 = tr(I)/(2M), an exact identity."""
            tensor = self._moi.moment_of_inertia(coords, m)
            return jnp.sqrt(jnp.trace(tensor) / (2.0 * jnp.sum(m)))

        return {
            "masses": m,
            "n_atoms": int(np.asarray(masses).size),
            "value": value,
            "gradient": self._jax.grad(value),
            "value_jit": self._jax.jit(value),
            "gradient_jit": self._jax.jit(self._jax.grad(value)),
            "trace_route_value": trace_route,
            "trace_route_gradient": self._jax.grad(trace_route),
        }

    def value(self, state, coords) -> float:
        return float(state["value"](self._arg(coords)))

    def gradient(self, state, coords) -> np.ndarray:
        return np.asarray(state["gradient"](self._arg(coords)), dtype=np.float64)

    # -- descriptive only, NOT part of the capability -------------------------

    def gradient_jit(self, state, coords) -> np.ndarray:
        """The jit-compiled route. Descriptive: the two pilot problems time their arm A
        eagerly, and this problem keeps that comparable rather than quietly switching
        to a faster route for one arm."""
        return np.asarray(state["gradient_jit"](self._arg(coords)), dtype=np.float64)

    def moment_of_inertia_route(self, state, coords) -> dict:
        """Spec D4. Rg and its gradient reached through the inertia-tensor entry.

        Not a gate: both routes run through the same package and the same AD engine,
        so agreement is a routing check and not an independent oracle.
        """
        arg = self._arg(coords)
        return {"value": float(state["trace_route_value"](arg)),
                "gradient": np.asarray(state["trace_route_gradient"](arg), dtype=np.float64)}

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "capability_contract": "adapters/capabilities_mda_coordinate_gradient.py",
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": ("jax.grad of entries/atomgroup_radius_of_gyration/shadow.py:"
                      "radius_of_gyration with respect to the full (N,3) coordinate array"),
            "descriptive_routes": {
                "moment_of_inertia_route": "Rg = sqrt(tr(I)/(2M)) through "
                                           "entries/atomgroup_moment_of_inertia",
                "gradient_jit": "jax.jit of the same gradient; reported, not the arm",
            },
        }


CAPABILITY_NAME = "coordinate_gradient"
CANDIDATE_NAME = "mda-ad"

#: Whether adapters/registry.py itself already carries this row, sampled once at
#: import so a second register() call cannot mistake its own earlier work for a
#: row that was in the file all along.
from adapters import registry as _registry_at_import          # noqa: E402
_PRESENT_AT_IMPORT = CANDIDATE_NAME in _registry_at_import.available(CAPABILITY_NAME)


def register(registry_module) -> dict:
    """Register this capability row at driver startup. Returns snapshot provenance.

    `registry.register` is the public seam the integrator added on 2026-08-16 so a
    problem agent can contribute a capability from its own package-scoped file
    without editing the shared registry module. It is idempotent and REFUSES to
    overwrite a different factory rather than silently replacing one, because a
    replaced adapter would put the wrong provenance on a frozen snapshot.

    The neutrality property is unaffected: problem code still asks for a CAPABILITY
    by name and never imports or names a candidate package.
    """
    # "Already present" must distinguish "the row is in adapters/registry.py" from
    # "this same process registered it a moment ago". Only the first is a fact about
    # the repo, and it is the one that goes into a frozen snapshot -- so the baseline
    # is taken once, at import, before any driver has had a chance to register.
    in_file = _PRESENT_AT_IMPORT
    if CANDIDATE_NAME not in registry_module.available(CAPABILITY_NAME):
        registry_module.register(CAPABILITY_NAME, CANDIDATE_NAME,
                                 MdaAdCoordinateGradientAdapter)
    return {
        "registry_row_source": ("present_in_adapters/registry.py" if in_file
                                else "registered_at_runtime_via_public_api"),
        "registry_api": "adapters.registry.register (integrator-added 2026-08-16, "
                        "idempotent and non-clobbering)",
        "rows_registered": [] if in_file else ["%s/%s" % (CAPABILITY_NAME, CANDIDATE_NAME)],
        "rows_already_in_file": ["%s/%s" % (CAPABILITY_NAME, CANDIDATE_NAME)] if in_file else [],
        "layout": ("integrator convention 2026-08-16: capability Protocol in "
                   "adapters/capabilities_mda_coordinate_gradient.py, candidate in "
                   "adapters/candidates/mda_ad_coordinate_gradient.py, registered by the "
                   "driver at startup; adapters/registry.py and the shared modules stay "
                   "read-only for problem agents"),
    }
