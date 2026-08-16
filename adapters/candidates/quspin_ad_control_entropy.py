"""Adapter: quspin-ad -> PulseControlGradient + GroundStateEntanglement capabilities.

INTENDED REPOSITORY PATH: `adapters/candidates/quspin_ad_control_entropy.py`

This file is NOT in the write set bench-quspin-duo was given (`adapters/` is
read-only for that agent while several agents work in parallel), so it is staged
outside the repository and its source digest is recorded in both frozen snapshots.
Dropping it at the path above, plus two rows in `adapters/registry.py`

    _REGISTRY["pulse_control_gradient"] = {"quspin-ad": _quspin_ad_control}
    _REGISTRY["ground_state_entanglement"] = {"quspin-ad": _quspin_ad_entanglement}

is the whole integration step; the drivers already resolve a candidate by
capability name and fall back to an explicit `--candidate-adapter path:Class`
only because the registry rows are not in place yet.

THE ONLY FILE IN THIS SET THAT KNOWS quspin-ad EXISTS. Same loading argument as
the existing quspin_ad adapter: shadows are loaded by absolute file path so that
the package's `ci/hostfix.py` -- the CI-graded configuration neither problem may
reuse -- stays unreachable from problem code.

WHICH CAPABILITY REACHES WHICH ENTRY, AND WHAT IS GLUE

  ADBC-QUSPIN-02   entries/evolve_schrodinger/shadow.py:evolve_schrodinger
                   composed P times, differentiated w.r.t. the CONTROL VECTOR.
                   The entry's own CI differentiates it w.r.t. the initial state
                   and holds `h_matrix` constant, so the second argument is the
                   axis this problem adds. Nothing but the composition is glue.

  ADBC-QUSPIN-03   entries/groundstate_projector/shadow.py:groundstate_projector
                   for the h-dependence, then a partial trace and the truncated
                   Shannon sum.

THE PARTIAL TRACE AND THE SHANNON SUM ARE GLUE, AND THAT IS DECLARED RATHER THAN
HIDDEN. The package has no entry that takes a projector and returns an entropy:
`ent_entropy` and `partial_trace_rdm` both take a STATE VECTOR, and there is no
entry that returns a differentiable ground-state vector -- deliberately, because
the vector is gauge-dependent and the projector is the package's well-defined
answer. So a composition through package entries alone is not available, and the
adapter carries two pieces:

  * the partial trace, taken as a fixed linear contraction in the index order the
    package's `partial_trace_rdm` entry declares (its `descending_permutation` is
    imported rather than reimplemented, so the convention has one definition);
  * the truncated Shannon sum, written in the masked form the package's
    `ent_entropy` entry declares, with the entry's own EPS imported.

`d_entropy_vector_route` is the counterweight: it calls the `ent_entropy` entry
LITERALLY, on a ground vector obtained by an eigendecomposition in the adapter.
Between the two routes every delicate step is covered by a package entry at least
once, and the routes agree only if both the glue and the entries are right. The
problem grades the projector route and reports the vector route as D3.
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
    except Exception as exc:                          # noqa: BLE001
        return "version_unavailable: %s" % (exc,)


# ===========================================================================
# ADBC-QUSPIN-02
# ===========================================================================


class QuspinAdPulseControlAdapter:
    """quspin-ad's `evolve_schrodinger` shadow, behind PulseControlGradientCapability.

    CAPABILITY CONTRACT (host arrays in, numpy out; no framework object crosses):

        prepare(drift, control, init_state, target_state) -> opaque state
        infidelity(state, u, dt) -> float
        gradient(state, u, dt)   -> float64 array of shape (len(u),)

    The differentiation variable is the CONTROL VECTOR u and the slice map
    H_p = drift + u_p*control is applied INSIDE the differentiated function, so
    the AD arm and the finite-difference arm differentiate in one coordinate. The
    fair contract's same-parameter-coordinate clause is about where the derivative
    is taken, not about whether the arithmetic would happen to agree.
    """

    name = "quspin-ad"
    capability = "pulse_control_gradient"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        self._mod = _load(
            os.path.join(package_root, "entries/evolve_schrodinger/shadow.py"),
            "_adbench_quspinad_evolve_schrodinger")
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.entries_used = ["evolve_schrodinger"]
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def prepare(self, drift, control, init_state, target_state):
        """Host-built constant matrices and endpoint states -> candidate-side state.

        Run once, outside every timed region. The P-dependence is NOT baked in
        here: `gradient` is called with whatever length u it is given, so the
        scaling sweep does not get a different setup per P.
        """
        import jax.numpy as jnp

        h0 = jnp.asarray(np.asarray(drift))
        hc = jnp.asarray(np.asarray(control))
        target = jnp.asarray(np.asarray(target_state))
        init_packed = jnp.asarray(np.stack([np.real(init_state), np.imag(init_state)]))

        def infidelity(u, dt):
            x = init_packed
            for p in range(u.shape[0]):
                x = self._mod.evolve_schrodinger(x, h0 + u[p] * hc, dt)
            psi = x[0] + 1j * x[1]
            return 1.0 - jnp.abs(jnp.vdot(target, psi)) ** 2

        return {
            "ns": int(np.asarray(drift).shape[-1]),
            "infidelity": infidelity,
            "gradient": self._jax.grad(infidelity, argnums=0),
        }

    @staticmethod
    def _args(u, dt):
        import jax.numpy as jnp
        return jnp.asarray(np.asarray(u, dtype=np.float64)), float(dt)

    def infidelity(self, state, u, dt) -> float:
        return float(state["infidelity"](*self._args(u, dt)))

    def gradient(self, state, u, dt) -> np.ndarray:
        return np.asarray(state["gradient"](*self._args(u, dt)), dtype=np.float64)

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "route": ("jax.grad w.r.t. the control vector u of P chained calls to "
                      "entries/evolve_schrodinger/shadow.py:evolve_schrodinger, with "
                      "the slice map H_p = H0 + u_p*Hc applied inside the "
                      "differentiated function"),
            "graded_domain_note": ("the entry's own CI differentiates this function "
                                   "w.r.t. its FIRST argument (the state) and holds "
                                   "h_matrix constant; this problem differentiates "
                                   "through the second argument"),
        }


# ===========================================================================
# ADBC-QUSPIN-03
# ===========================================================================


class QuspinAdEntanglementAdapter:
    """quspin-ad's projector and entropy shadows, behind GroundStateEntanglementCapability.

    CAPABILITY CONTRACT (host arrays in, numpy out):

        prepare(operators, dA, dB, truncation_eps) -> opaque state
        entropy(state, offsets, slopes, h)        -> float
        d_entropy(state, offsets, slopes, h)      -> float
        d_schmidt_sum(state, offsets, slopes, h)  -> float

    `theta_of_h` is given as (offset, slope) per operator, exactly as in the
    existing ScalarCouplingSpectrum capability: theta_k(h) = a_k + b_k*h, so the
    chain rule lives inside the differentiated function and no framework object
    crosses the boundary.

    `d_schmidt_sum` is separate because it is what gate G2 needs: sum_i p_i == 1
    identically, so its derivative is exactly zero, and that reaches every Schmidt
    mode INCLUDING the twenty-odd that sit below the truncation threshold and
    contribute nothing to the entropy. A candidate whose rule breaks on those is
    invisible to `d_entropy` alone.
    """

    name = "quspin-ad"
    capability = "ground_state_entanglement"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        self._projector = _load(
            os.path.join(package_root, "entries/groundstate_projector/shadow.py"),
            "_adbench_quspinad_groundstate_projector")
        self._entropy = _load(
            os.path.join(package_root, "entries/ent_entropy/shadow.py"),
            "_adbench_quspinad_ent_entropy")
        self._ptrace = _load(
            os.path.join(package_root, "entries/partial_trace_rdm/shadow.py"),
            "_adbench_quspinad_partial_trace_rdm")
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.entries_used = ["groundstate_projector", "ent_entropy", "partial_trace_rdm"]
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())
        #: The package's own mask threshold, imported rather than restated.
        self.truncation_eps = float(self._entropy.EPS)

    def prepare(self, operators, dA, dB, truncation_eps=None):
        import jax.numpy as jnp

        ops = jnp.asarray(np.asarray(operators))
        ns = int(np.asarray(operators).shape[-1])
        eps = self.truncation_eps if truncation_eps is None else float(truncation_eps)

        # The full-space and subsystem permutations come from the package's own
        # `partial_trace_rdm` entry, so the index convention has ONE definition.
        perm_full = jnp.asarray(self._ptrace.descending_permutation(ns))
        perm_a = np.asarray(self._ptrace.descending_permutation(int(dA)))

        def rdm(offsets, slopes, h):
            theta = offsets + slopes * h
            packed = self._projector.groundstate_projector(theta, ops)
            projector = (packed[0] + 1j * packed[1])[perm_full][:, perm_full]
            return jnp.einsum("abcb->ac", projector.reshape(dA, dB, dA, dB))

        def schmidt(offsets, slopes, h):
            return jnp.linalg.eigvalsh(rdm(offsets, slopes, h))

        def entropy(offsets, slopes, h):
            p = schmidt(offsets, slopes, h)
            # The mask is applied to the ARGUMENT of the log, not to its result --
            # the package's ent_entropy entry measured that masking after the log
            # gives the right value and an entirely NaN gradient.
            safe = jnp.where(p > eps, p, 1.0)
            return -jnp.sum(jnp.where(p > eps, p * jnp.log(safe), 0.0))

        def entropy_bad_mask(offsets, slopes, h):
            """The declared hazard, for the D4 reproduction. NOT the capability."""
            p = schmidt(offsets, slopes, h)
            return -jnp.sum(jnp.where(p > eps, p * jnp.log(p), 0.0))

        def entropy_vector_route(offsets, slopes, h):
            """D3: the `ent_entropy` entry called literally, on an eigh ground vector."""
            theta = offsets + slopes * h
            hamiltonian = jnp.tensordot(theta, ops, axes=(0, 0))
            _, vectors = jnp.linalg.eigh(hamiltonian)
            ground = vectors[:, 0]
            packed = jnp.stack([jnp.real(ground), jnp.imag(ground)], axis=0)
            # n_sites_A = 1 gives the UNDIVIDED entropy; the entry's default divides
            # by the subsystem site count (QuSpin's density=True), and this problem's
            # product is the undivided one. The permutation is the package's own.
            return self._entropy.ent_entropy(
                packed, np.asarray(self._ptrace.descending_permutation(ns)),
                int(dA), int(dB), 1.0)

        return {
            "ns": ns, "dA": int(dA), "dB": int(dB), "eps": eps,
            "perm_a": perm_a,
            "rdm": rdm,
            "schmidt": schmidt,
            "entropy": entropy,
            "d_entropy": self._jax.grad(entropy, argnums=2),
            "d_schmidt_sum": self._jax.grad(
                lambda o, s, h: jnp.sum(schmidt(o, s, h)), argnums=2),
            "d_entropy_bad_mask": self._jax.grad(entropy_bad_mask, argnums=2),
            "entropy_vector_route": entropy_vector_route,
            "d_entropy_vector_route": self._jax.grad(entropy_vector_route, argnums=2),
        }

    @staticmethod
    def _args(offsets, slopes, h):
        import jax.numpy as jnp
        return (jnp.asarray(np.asarray(offsets, dtype=np.float64)),
                jnp.asarray(np.asarray(slopes, dtype=np.float64)),
                jnp.asarray(float(h)))

    def entropy(self, state, offsets, slopes, h) -> float:
        return float(state["entropy"](*self._args(offsets, slopes, h)))

    def d_entropy(self, state, offsets, slopes, h) -> float:
        return float(state["d_entropy"](*self._args(offsets, slopes, h)))

    def d_schmidt_sum(self, state, offsets, slopes, h) -> float:
        return float(state["d_schmidt_sum"](*self._args(offsets, slopes, h)))

    # -- descriptive only, NOT part of the capability ------------------------

    def reduced_density_matrix(self, state, offsets, slopes, h) -> np.ndarray:
        """rho_A in the HOST's basis order, for the index-convention gate G0(ii).

        The final permutation back to host order is applied here and nowhere else:
        the entropy cannot see it (a permutation similarity leaves the spectrum
        alone), which is exactly why the gate compares matrices.
        """
        rho = np.asarray(state["rdm"](*self._args(offsets, slopes, h)))
        p = state["perm_a"]
        return rho[p][:, p]

    def schmidt_spectrum(self, state, offsets, slopes, h) -> np.ndarray:
        return np.asarray(state["schmidt"](*self._args(offsets, slopes, h)),
                          dtype=np.float64)

    def d_entropy_vector_route(self, state, offsets, slopes, h) -> float:
        return float(state["d_entropy_vector_route"](*self._args(offsets, slopes, h)))

    def entropy_vector_route(self, state, offsets, slopes, h) -> float:
        return float(state["entropy_vector_route"](*self._args(offsets, slopes, h)))

    def d_entropy_bad_mask(self, state, offsets, slopes, h) -> float:
        """D4: reproduce the package's declared mask-placement hazard on THIS problem."""
        return float(state["d_entropy_bad_mask"](*self._args(offsets, slopes, h)))

    def describe(self) -> dict:
        return {
            "name": self.name,
            "capability": self.capability,
            "version": self.version,
            "package_root": self.package_root,
            "entries_used": self.entries_used,
            "framework": self.framework,
            "truncation_eps_from_package": self.truncation_eps,
            "route": ("jax.grad w.r.t. the scalar h of "
                      "entries/groundstate_projector/shadow.py:groundstate_projector, "
                      "followed by a partial trace in the index order declared by "
                      "entries/partial_trace_rdm, and the truncated Shannon sum in the "
                      "masked form declared by entries/ent_entropy"),
            "adapter_side_glue": ("the partial trace and the Shannon sum; the package has "
                                  "no entry mapping a projector to an entropy, and no "
                                  "entry returning a differentiable ground vector. The "
                                  "vector route (D3) calls ent_entropy literally as the "
                                  "counterweight"),
        }
