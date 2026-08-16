"""Candidate adapter: fipy-ad -> FixedPointDerivativeCapability (ADBC-FIPY-02).

THE ITERATION COUNT IS SET, AND THAT IS RECORDED LOUDLY. The problem sweeps the
fixed-point iteration count K, which the candidate exposes as a module-level
constant (`NEWTON_STEPS`) rather than an argument. This adapter sets it around
each call and restores it afterwards. That is a real intervention and it is
declared here rather than buried: the package SHIPS K = 12 and its own docstring
records that the loop runs under `stop_gradient`, so "its length affects the
VALUE's accuracy and nothing else". The sweep is therefore inside the semantics
the package declares for itself, and the shipped default is marked on every curve
the problem reports so a reader can see which point is the product and which
points are the sweep.

THE UNROLLED ROUTE IS BUILT HERE AND IS NOT A CANDIDATE PRODUCT. See
`unrolled_weighted_gradient`: it is the positive control that calibrates the
memory measurement, and it is labelled an instrument everywhere it appears.
"""

from __future__ import annotations

import time

import numpy as np

from adapters.candidates.fipy_ad_base import (
    DEFAULT_PACKAGE_ROOT, _FipyAdBase)


class FipyAdFixedPointAdapter(_FipyAdBase):
    """fipy-ad's `sweep_nonlinear_diffusion`, behind FixedPointDerivativeCapability."""

    capability = "fixed_point_derivative"
    entries_used = ["sweep_nonlinear_diffusion"]
    route = ("jax reverse mode over "
             "entries/sweep_nonlinear_diffusion/shadow.py:sweep_nonlinear_diffusion, "
             "whose fixed-point loop runs under stop_gradient and is differentiated "
             "by one implicit Newton correction; the iteration count is set through "
             "the module's NEWTON_STEPS constant")

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._mod = self._entry("sweep_nonlinear_diffusion")
        self.shipped_iterations = int(self._mod.NEWTON_STEPS)

    def prepare(self, constants: dict):
        import jax.numpy as jnp
        args = (jnp.asarray(constants["alpha"]),
                np.asarray(constants["id1"]),
                np.asarray(constants["id2"]),
                jnp.asarray(constants["face_areas"]),
                jnp.asarray(constants["cell_distances"]),
                tuple(constants["interior_faces"]),
                tuple(constants["dirichlet_faces"]),
                tuple(constants["dirichlet_values"]),
                int(constants["n_cells"]))
        return {"args": args, "n_cells": int(constants["n_cells"])}

    @staticmethod
    def _t(x):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(x, dtype=np.float64))

    def _solution_fn(self, state, n_iterations):
        mod, args = self._mod, state["args"]
        k = int(n_iterations)

        def solution(theta):
            previous = mod.NEWTON_STEPS
            mod.NEWTON_STEPS = k
            try:
                return mod.sweep_nonlinear_diffusion(theta, *args)
            finally:
                mod.NEWTON_STEPS = previous

        return solution

    def _functional_fn(self, state, weights, n_iterations):
        import jax.numpy as jnp
        solution = self._solution_fn(state, n_iterations)
        w = self._t(weights)
        return lambda theta: jnp.dot(w, solution(theta))

    def solution(self, state, theta, n_iterations) -> np.ndarray:
        return np.asarray(self._solution_fn(state, n_iterations)(self._t(theta)),
                          dtype=np.float64)

    def weighted_gradient(self, state, theta, weights, n_iterations) -> np.ndarray:
        fn = self._functional_fn(state, weights, n_iterations)
        return np.asarray(self._jax.grad(fn)(self._t(theta)), dtype=np.float64)

    def gradient_memory_bytes(self, state, theta, weights, n_iterations) -> dict:
        """Two structural memory counts. Neither is a wall-clock measurement.

        `reverse_tape_bytes` is the one the scorable claim is about: it is the
        total size of the residuals the framework keeps alive between the
        forward pass and the backward pass. It is read from the pullback closure
        itself -- jax returns the vjp as a pytree whose leaves ARE those
        residuals -- so it is a count of the actual saved buffers rather than an
        estimate from the graph.

        `compiled_temp_bytes` is the compiler's scratch reservation for the whole
        compiled gradient. It is reported alongside and is NOT the same quantity:
        it also contains the forward iteration's own working set, which every
        implementation pays whether it differentiates or not. Reading it as the
        tape would understate the difference between the two strategies; the
        problem spec keeps them apart for that reason.
        """
        import jax.tree_util as jtu
        fn = self._functional_fn(state, weights, n_iterations)
        x = self._t(theta)
        _, pullback = self._jax.vjp(fn, x)
        tape = sum(int(np.asarray(leaf).nbytes) for leaf in jtu.tree_leaves(pullback))
        compile_seconds = None
        try:
            start = time.perf_counter()
            compiled = self._jax.jit(self._jax.grad(fn)).lower(x).compile()
            compile_seconds = time.perf_counter() - start
            analysis = compiled.memory_analysis()
            temp = int(analysis.temp_size_in_bytes)
            temp_status = "ok"
        except Exception as exc:                      # noqa: BLE001
            temp, temp_status = None, "unavailable: %s" % (exc,)
        return {
            "n_iterations": int(n_iterations),
            "reverse_tape_bytes": tape,
            "reverse_tape_leaves": len(jtu.tree_leaves(pullback)),
            "compiled_temp_bytes": temp,
            "compiled_temp_status": temp_status,
            "compile_seconds": compile_seconds,
        }

    # -- descriptive only, NOT part of the capability ------------------------

    def residual_norm(self, state, theta, n_iterations) -> float:
        """||R(phi*, theta)|| at the candidate's own fixed point.

        Used to establish WHERE the fixed point is converged, which is the
        precondition the K-independence gate is stated over. Explicitly not a
        graded quantity: a converged solver drives a residual to zero and
        grading one rewards nothing.
        """
        mod, args = self._mod, state["args"]
        previous = mod.NEWTON_STEPS
        mod.NEWTON_STEPS = int(n_iterations)
        try:
            return float(mod.converged_residual_norm(self._t(theta), *args))
        finally:
            mod.NEWTON_STEPS = previous

    def unrolled_weighted_gradient(self, state, theta, weights, n_iterations,
                                   analyze_compile=True):
        """POSITIVE CONTROL, built here and NOT a candidate product.

        The naive alternative the memory claim is a claim against: run the same
        Newton iteration WITHOUT `stop_gradient` and differentiate through every
        step. It is assembled in this repo from the candidate's own `residual`
        function so that the two strategies share a discretisation exactly and
        the only difference measured is the differentiation strategy.

        Its purpose is to calibrate the detector. A memory measurement that
        reported O(1) for the implicit route proves nothing unless the same
        measurement reports O(K) for the route that genuinely stores O(K); this
        supplies that second reading. It is labelled as an instrument everywhere
        it appears and is never one of the problem's arms.
        """
        import jax.numpy as jnp
        import jax.tree_util as jtu
        jax = self._jax
        mod, args = self._mod, state["args"]
        n_cells, k = state["n_cells"], int(n_iterations)
        w = self._t(weights)

        def functional(th):
            phi = jnp.full(n_cells, 0.5)
            for _ in range(k):
                jacobian = jax.jacobian(mod.residual, argnums=0)(phi, th, *args)
                phi = phi - jnp.linalg.solve(jacobian, mod.residual(phi, th, *args))
            return jnp.dot(w, phi)

        x = self._t(theta)
        gradient = np.asarray(jax.grad(functional)(x), dtype=np.float64)
        _, pullback = jax.vjp(functional, x)
        tape = sum(int(np.asarray(leaf).nbytes) for leaf in jtu.tree_leaves(pullback))
        temp, compile_seconds, status = None, None, "not_requested"
        if analyze_compile:
            try:
                start = time.perf_counter()
                compiled = jax.jit(jax.grad(functional)).lower(x).compile()
                compile_seconds = time.perf_counter() - start
                temp = int(compiled.memory_analysis().temp_size_in_bytes)
                status = "ok"
            except Exception as exc:                  # noqa: BLE001
                status = "unavailable: %s" % (exc,)
        else:
            status = ("skipped above the frozen K cap: compiling the unrolled graph at "
                      "this depth is the feasibility wall this problem measured, and "
                      "this is a descriptive quantity, not the scored one")
        return {
            "n_iterations": k,
            "gradient": gradient,
            "reverse_tape_bytes": tape,
            "reverse_tape_leaves": len(jtu.tree_leaves(pullback)),
            "compiled_temp_bytes": temp,
            "compile_seconds": compile_seconds,
            "compiled_temp_status": status,
        }


def build():
    """Factory handed to `registry.register()` by the ADBC-FIPY-02 driver.

    A module-level function rather than a lambda so that repeated
    registration is idempotent: `register()` refuses to overwrite a
    DIFFERENT factory object, and a fresh lambda each call would look
    like a different one.
    """
    return FipyAdFixedPointAdapter()
