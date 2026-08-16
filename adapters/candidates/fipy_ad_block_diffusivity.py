"""Candidate adapter: fipy-ad -> BlockDiffusivitySolveCapability (ADBC-FIPY-01).

THE BLOCK EXPANSION LIVES INSIDE THE DIFFERENTIATED FUNCTION. The problem
differentiates with respect to N block parameters, not the per-cell field. The
expansion params -> cells is applied inside the function handed to `jax.grad`, so
the reverse pass and the finite-difference arm are differentiating in the same
coordinate. Expanding outside and post-multiplying by the (constant) block matrix
afterwards would give the same numbers, because the expansion is linear; the fair
contract's clause is about where the derivative is taken, not about whether the
arithmetic happens to agree.

BOTH MODES ARE EXPOSED SEPARATELY. `jvp` and `vjp` are on the capability because
gate G1 is the adjoint dot-product identity, and that gate is exactly the
statement that the two modes are transposes of one another. A capability offering
only the gradient of a scalar would let a sign or transpose error cancel against
itself and still pass.
"""

from __future__ import annotations

import numpy as np

from adapters.candidates.fipy_ad_base import (
    DEFAULT_PACKAGE_ROOT, _FipyAdBase)


class FipyAdBlockDiffusivityAdapter(_FipyAdBase):
    """fipy-ad's `solve_linear_diffusion`, behind BlockDiffusivitySolveCapability."""

    capability = "block_diffusivity_solve"
    entries_used = ["solve_linear_diffusion"]
    route = ("jax reverse/forward mode over "
             "entries/solve_linear_diffusion/shadow.py:solve_linear_diffusion, "
             "with the N-block expansion inside the differentiated function")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._mod = self._entry("solve_linear_diffusion")

    def prepare(self, constants: dict):
        import jax.numpy as jnp
        mod = self._mod
        args = (jnp.asarray(constants["alpha"]),
                np.asarray(constants["id1"]),
                np.asarray(constants["id2"]),
                jnp.asarray(constants["face_areas"]),
                jnp.asarray(constants["cell_distances"]),
                tuple(constants["interior_faces"]),
                tuple(constants["dirichlet_faces"]),
                tuple(constants["dirichlet_values"]),
                int(constants["n_cells"]))
        n_cells = int(constants["n_cells"])

        def solution(params, n_blocks):
            cells = jnp.repeat(params, n_cells // n_blocks)
            return mod.solve_linear_diffusion(cells, *args)

        return {"solution": solution, "n_cells": n_cells, "args": args}

    @staticmethod
    def _p(params):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(params, dtype=np.float64))

    def solution(self, state, params, n_blocks) -> np.ndarray:
        return np.asarray(state["solution"](self._p(params), int(n_blocks)),
                          dtype=np.float64)

    def _objective_fn(self, state, n_blocks, obs_index, obs_values):
        import jax.numpy as jnp
        idx = np.asarray(obs_index, dtype=np.int64)
        obs = jnp.asarray(np.asarray(obs_values, dtype=np.float64))

        def objective(params):
            resid = state["solution"](params, int(n_blocks))[idx] - obs
            return 0.5 * jnp.dot(resid, resid)

        return objective

    def objective(self, state, params, n_blocks, obs_index, obs_values) -> float:
        fn = self._objective_fn(state, n_blocks, obs_index, obs_values)
        return float(fn(self._p(params)))

    def objective_gradient(self, state, params, n_blocks, obs_index,
                           obs_values) -> np.ndarray:
        fn = self._objective_fn(state, n_blocks, obs_index, obs_values)
        return np.asarray(self._jax.grad(fn)(self._p(params)), dtype=np.float64)

    def gradient_cost_structure(self, state, params, n_blocks, obs_index,
                                obs_values) -> dict:
        """Operation count and scratch reservation of one compiled gradient.

        Read from the compiler's own analysis of the compiled program, so it is a
        property of what will actually run rather than of how long it happened to
        take on a loaded laptop. Both numbers are reported as unavailable with a
        reason if the backend does not expose them; nothing here estimates.
        """
        fn = self._objective_fn(state, n_blocks, obs_index, obs_values)
        x = self._p(params)
        out = {"n_blocks": int(n_blocks)}
        try:
            compiled = self._jax.jit(self._jax.grad(fn)).lower(x).compile()
        except Exception as exc:                      # noqa: BLE001
            return dict(out, flops=None, status="compile failed: %s" % (exc,))
        try:
            analysis = compiled.cost_analysis()
            if isinstance(analysis, (list, tuple)):
                analysis = analysis[0]
            out["flops"] = (float(analysis.get("flops"))
                            if analysis.get("flops") is not None else None)
            out["cost_analysis_status"] = "ok"
        except Exception as exc:                      # noqa: BLE001
            out["flops"], out["cost_analysis_status"] = None, "unavailable: %s" % (exc,)
        try:
            out["compiled_temp_bytes"] = int(
                compiled.memory_analysis().temp_size_in_bytes)
        except Exception as exc:                      # noqa: BLE001
            out["compiled_temp_bytes"] = None
            out["memory_analysis_status"] = "unavailable: %s" % (exc,)
        return out

    def jvp(self, state, params, n_blocks, tangent) -> np.ndarray:
        f = lambda p: state["solution"](p, int(n_blocks))
        _, out = self._jax.jvp(f, (self._p(params),), (self._p(tangent),))
        return np.asarray(out, dtype=np.float64)

    def vjp(self, state, params, n_blocks, cotangent) -> np.ndarray:
        f = lambda p: state["solution"](p, int(n_blocks))
        _, pullback = self._jax.vjp(f, self._p(params))
        return np.asarray(pullback(self._p(cotangent))[0], dtype=np.float64)

    # -- descriptive only, NOT part of the capability ------------------------

    def compiled_objective_gradient(self, state, n_blocks, obs_index, obs_values):
        """A compiled gradient closure, compiled OUTSIDE any timed region.

        Not part of the capability because `jax.jit` is framework-specific and a
        capability that named it would stop being neutral. It is measured anyway:
        the eager arm carries this candidate's Python tracing cost on every call,
        which is a constant factor and not a property of the adjoint, and the
        problem's scorable product is a scaling exponent that must be shown to
        survive removing it.
        """
        fn = self._objective_fn(state, n_blocks, obs_index, obs_values)
        return self._jax.jit(self._jax.grad(fn))


def build():
    """Factory handed to `registry.register()` by the ADBC-FIPY-01 driver.

    A module-level function rather than a lambda so that repeated
    registration is idempotent: `register()` refuses to overwrite a
    DIFFERENT factory object, and a fresh lambda each call would look
    like a different one.
    """
    return FipyAdBlockDiffusivityAdapter()
