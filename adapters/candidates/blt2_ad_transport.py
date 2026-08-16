"""Adapters: blt2-ad -> the two transport capabilities of ADBC-BLT2-02 and -03.

Implements the Protocols in `adapters/capabilities_blt2_transport.py`. Registration
does NOT happen here: the drivers call `registry.register()` at startup, which puts
these rows in the one lookup `registry.available()` reads while leaving
`registry.py` unedited. Nothing runs at import time and the class objects are the
factories, because constructing an adapter imports jax and loads the candidate's
shadow modules -- a driver for a different host must not be made to pay for that
just by importing this package.

WHAT IS THE CANDIDATE'S AND WHAT IS OURS

Both capabilities COMPOSE several of the package's entries, and one segment of the
differentiated path is not the package's at all: the Fermi-integral quadrature,
the uniform-grid rectangle sum `(...).sum() * de`, is written here to mirror the
host's own `fermiintegrals`. blt2-ad ships shadows of individual host functions,
not of the assembled chain, so assembling them is the caller's job -- which is
exactly the job a user of this package would be doing. `describe()` reports the
split under `ad_path_composition`, and both problem specs state in their section
9(a) that a passing gate therefore vouches for "the package's entries plus a
trivial quadrature", not for "the package ships a complete transport chain".

The shadows are loaded by absolute file path rather than imported by name, for the
reason `blt2_ad.py` already gives: putting the package root on sys.path would also
expose `fixture.py`, the CI-graded configuration these problems must not reuse.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys

import numpy as np

from adapters.capabilities_blt2_transport import (          # noqa: F401
    ScatteringModelFitCapability, TransportChemicalPotentialCapability)

DEFAULT_PACKAGE_ROOT = os.environ.get(
    "BLT2_AD_ROOT", "/home/pchou/Documents/LLM/blt2-ad")


# ---------------------------------------------------------------------------
# Shared loading machinery
# ---------------------------------------------------------------------------


def _load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git_stamp(root: str) -> str:
    """Version stamp for the candidate. Never fabricated: a snapshot that names a
    clean commit for a dirty tree is false provenance, so the marker is not
    optional."""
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


class _Blt2AdBase:
    name = "blt2-ad"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        self.package_root = package_root
        self.version = _git_stamp(package_root)
        import jax
        jax.config.update("jax_enable_x64", True)
        self._jax = jax
        self.framework = "jax %s (%s)" % (jax.__version__, jax.default_backend())

    def _entry(self, slug: str):
        return _load(os.path.join(self.package_root, "entries/%s/shadow.py" % slug),
                     "_adbench_blt2ad_%s" % slug)


# ---------------------------------------------------------------------------
# ADBC-BLT2-02
# ---------------------------------------------------------------------------


class Blt2AdTransportAdapter(_Blt2AdBase):
    """blt2-ad's `fd_dfdde` + `onsager_seebeck`, behind TransportChemicalPotential."""

    capability = "transport_chemical_potential"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._fd = self._entry("fd_dfdde")
        self._onsager = self._entry("onsager_seebeck")
        self.entries_used = ["fd_dfdde", "onsager_seebeck"]

    def prepare(self, epsilon, dos, sigma, temperature, vuc, dosweight):
        import jax.numpy as jnp
        from BoltzTraP2.units import BOLTZMANN, Meter, Second, Siemens

        del dos                                  # enters N only, not S or sigma
        eps = jnp.asarray(np.asarray(epsilon, dtype=np.float64))
        sig = jnp.asarray(np.asarray(sigma, dtype=np.float64))
        de = float(epsilon[1] - epsilon[0])
        T = float(temperature)
        kBT = BOLTZMANN * T
        Tr = jnp.asarray(np.array([T], dtype=np.float64))
        sigma_unit = Siemens / (Meter * Second)

        def moments(mu):
            # The host's own `fermiintegrals`, written out: int0 = -dosweight *
            # dFDde, L0 is its transport-DOS moment and L1 its first moment, both
            # by uniform-grid rectangle sum. This quadrature is OURS, not the
            # package's -- see the module docstring.
            int0 = -float(dosweight) * self._fd.dfdde(eps, mu, kBT)
            weighted = int0[None, None, :] * sig
            L0 = jnp.sum(weighted, axis=2) * de
            L1 = -jnp.sum(weighted * (eps - mu)[None, None, :], axis=2) * de
            return L0, L1

        def seebeck_xx(mu):
            L0, L1 = moments(mu)
            S = self._onsager.seebeck(L0[None, None], L1[None, None], Tr, float(vuc))
            return S[0, 0, 0, 0]

        def conductivity_xx(mu):
            L0, _ = moments(mu)
            return L0[0, 0] / sigma_unit / float(vuc)

        def power_factor(mu):
            L0, L1 = moments(mu)
            S = self._onsager.seebeck(L0[None, None], L1[None, None], Tr, float(vuc))
            return S[0, 0, 0, 0] ** 2 * L0[0, 0] / sigma_unit / float(vuc)

        jit = self._jax.jit
        state = {
            "seebeck": jit(seebeck_xx),
            "conductivity": jit(conductivity_xx),
            "power_factor": jit(power_factor),
            "d_power_factor": jit(self._jax.grad(power_factor)),
            "d2_power_factor": jit(self._jax.grad(self._jax.grad(power_factor))),
            "de": de, "T": T, "npts": int(np.asarray(epsilon).size),
        }
        return state

    def seebeck(self, state, mu) -> float:
        return float(state["seebeck"](float(mu)))

    def conductivity(self, state, mu) -> float:
        return float(state["conductivity"](float(mu)))

    def power_factor(self, state, mu) -> float:
        return float(state["power_factor"](float(mu)))

    def d_power_factor(self, state, mu) -> float:
        return float(state["d_power_factor"](float(mu)))

    def d2_power_factor(self, state, mu) -> float:
        return float(state["d2_power_factor"](float(mu)))

    def describe(self) -> dict:
        return {
            "name": self.name, "capability": self.capability,
            "version": self.version, "package_root": self.package_root,
            "entries_used": self.entries_used, "framework": self.framework,
            "route": ("jax.grad (and grad of grad) of a power factor assembled from "
                      "entries/fd_dfdde/shadow.py:dfdde and "
                      "entries/onsager_seebeck/shadow.py:seebeck"),
            "jit": True,
            "ad_path_composition": {
                "from_candidate_package": ["fd_dfdde.dfdde",
                                           "onsager_seebeck.seebeck"],
                "from_this_repository": [
                    "uniform-grid rectangle-sum quadrature of the Fermi integrals, "
                    "mirroring BoltzTraP2.bandlib.fermiintegrals",
                    "the power-factor assembly S_xx^2 * sigma_xx"],
                "reading": ("a passing gate vouches for the package's two entries "
                            "plus a trivial quadrature, NOT for the package "
                            "shipping an assembled transport chain"),
            },
        }


# ---------------------------------------------------------------------------
# ADBC-BLT2-03
# ---------------------------------------------------------------------------


class Blt2AdScatteringFitAdapter(_Blt2AdBase):
    """blt2-ad's four transport entries, behind ScatteringModelFit."""

    capability = "scattering_model_fit"

    def __init__(self, package_root: str = DEFAULT_PACKAGE_ROOT):
        super().__init__(package_root)
        self._lambda_to_tau = self._entry("lambda_to_tau")
        self._dos_weights = self._entry("dos_weights")
        self._fd = self._entry("fd_dfdde")
        self._onsager = self._entry("onsager_seebeck")
        self.entries_used = ["lambda_to_tau", "dos_weights", "fd_dfdde",
                             "onsager_seebeck"]

    def prepare(self, eband, vvband, erange, npts, mur, temperatures, vuc,
                dosweight, e_ref, delta_reg, e_scale):
        import jax.numpy as jnp
        from BoltzTraP2.units import BOLTZMANN, Meter, Second, Siemens

        eband = np.asarray(eband, dtype=np.float64)
        vvband = np.asarray(vvband, dtype=np.float64)
        if eband.shape[0] != 1:
            raise ValueError(
                "this capability is declared for a single band; the bin incidence "
                "matrix's column order is only trivially well defined there, and "
                "silently accepting more bands would put the weights and the "
                "energies in different orders. Got %d bands." % eband.shape[0])

        # The bin incidence matrix is a CONSTANT of the configuration: it depends
        # only on the band energies, which no parameter touches. That is precisely
        # what makes a histogram-based transport DOS differentiable at all, and it
        # is the package's own dos_weights entry that says so.
        prepared = self._dos_weights.prepare(eband.T, erange, int(npts))
        M = jnp.asarray(prepared["M"])
        nkpt = int(prepared["nkpt"])
        de = float(prepared["de"])
        edges = np.linspace(float(erange[0]), float(erange[1]), int(npts) + 1)
        centres = jnp.asarray(0.5 * (edges[:-1] + edges[1:]))

        VV = jnp.asarray(vvband)
        energies = jnp.asarray(eband[0])
        mur = np.asarray(mur, dtype=np.float64)
        Tr = np.asarray(temperatures, dtype=np.float64)
        Tr_j = jnp.asarray(Tr)
        sigma_unit = Siemens / (Meter * Second)
        base = (energies - float(e_ref) + float(delta_reg)) / float(e_scale)

        def transport_dos(tau):
            rows = []
            for i in range(3):
                cols = []
                for j in range(3):
                    cols.append(self._dos_weights.dos_from_weights(
                        VV[0, i, j, :] * tau, M, nkpt, de))
                rows.append(jnp.stack(cols))
            return jnp.stack(rows)                        # (3, 3, npts)

        def onsager(vvdos):
            L0_rows, L1_rows = [], []
            for T in Tr:
                kBT = BOLTZMANN * float(T)
                L0_mu, L1_mu = [], []
                for mu in mur:
                    int0 = -float(dosweight) * self._fd.dfdde(centres, float(mu), kBT)
                    weighted = int0[None, None, :] * vvdos
                    L0_mu.append(jnp.sum(weighted, axis=2) * de)
                    L1_mu.append(-jnp.sum(weighted * (centres - float(mu))[None, None, :],
                                          axis=2) * de)
                L0_rows.append(jnp.stack(L0_mu))
                L1_rows.append(jnp.stack(L1_mu))
            L0 = jnp.stack(L0_rows)
            L1 = jnp.stack(L1_rows)
            S = self._onsager.seebeck(L0, L1, Tr_j, float(vuc))
            return S[:, :, 0, 0], jnp.log(L0[:, :, 0, 0] / sigma_unit / float(vuc))

        def products(theta):
            lambdas = jnp.exp(theta[1]) * base ** theta[0]
            tau = self._lambda_to_tau.lambda_to_tau(VV, lambdas[None, :])[0]
            return onsager(transport_dos(tau))

        def crta_products(log_tau0):
            tau = jnp.exp(log_tau0) * jnp.ones_like(energies)
            return onsager(transport_dos(tau))

        def misfit(theta, seebeck_data, log_sigma_data, s_scale):
            S, log_sigma = products(theta)
            rS = (S - seebeck_data) / s_scale
            rL = log_sigma - log_sigma_data
            return 0.5 * (jnp.sum(rS * rS) + jnp.sum(rL * rL))

        def stacked(theta):
            S, log_sigma = products(theta)
            return jnp.stack([S, log_sigma])

        jit = self._jax.jit
        return {
            "products": jit(products),
            "crta_products": jit(crta_products),
            "jacobian": jit(self._jax.jacobian(stacked)),
            "misfit": jit(misfit),
            "misfit_gradient": jit(self._jax.grad(misfit)),
            "misfit_hessian": jit(self._jax.hessian(misfit)),
            "shape": (int(Tr.size), int(mur.size)),
            "n_bins": int(npts), "nkpt": nkpt, "de": de,
        }

    def products(self, state, theta):
        import jax.numpy as jnp
        S, log_sigma = state["products"](jnp.asarray(theta, dtype=np.float64))
        return (np.asarray(S, dtype=np.float64), np.asarray(log_sigma, dtype=np.float64))

    def d_products(self, state, theta):
        import jax.numpy as jnp
        jac = np.asarray(state["jacobian"](jnp.asarray(theta, dtype=np.float64)),
                         dtype=np.float64)
        return (jac[0], jac[1])                  # (nT, nmu, 2) each

    def misfit(self, state, theta, seebeck_data, log_sigma_data, s_scale) -> float:
        import jax.numpy as jnp
        return float(state["misfit"](jnp.asarray(theta, dtype=np.float64),
                                     jnp.asarray(seebeck_data), jnp.asarray(log_sigma_data),
                                     float(s_scale)))

    def misfit_gradient(self, state, theta, seebeck_data, log_sigma_data, s_scale):
        import jax.numpy as jnp
        return np.asarray(state["misfit_gradient"](
            jnp.asarray(theta, dtype=np.float64), jnp.asarray(seebeck_data),
            jnp.asarray(log_sigma_data), float(s_scale)), dtype=np.float64)

    def misfit_hessian(self, state, theta, seebeck_data, log_sigma_data, s_scale):
        import jax.numpy as jnp
        return np.asarray(state["misfit_hessian"](
            jnp.asarray(theta, dtype=np.float64), jnp.asarray(seebeck_data),
            jnp.asarray(log_sigma_data), float(s_scale)), dtype=np.float64)

    def crta_products(self, state, log_tau0):
        S, log_sigma = state["crta_products"](float(log_tau0))
        return (np.asarray(S, dtype=np.float64), np.asarray(log_sigma, dtype=np.float64))

    def describe(self) -> dict:
        return {
            "name": self.name, "capability": self.capability,
            "version": self.version, "package_root": self.package_root,
            "entries_used": self.entries_used, "framework": self.framework,
            "route": ("jax.grad / jacobian / hessian of a misfit assembled from "
                      "lambda_to_tau -> dos_weights -> fd_dfdde (quadrature kernel) "
                      "-> onsager_seebeck"),
            "jit": True,
            "ad_path_composition": {
                "from_candidate_package": [
                    "lambda_to_tau.lambda_to_tau", "dos_weights.prepare",
                    "dos_weights.dos_from_weights", "fd_dfdde.dfdde",
                    "onsager_seebeck.seebeck"],
                "from_this_repository": [
                    "the mean-free-path model lambda(theta)",
                    "uniform-grid rectangle-sum quadrature of the Fermi integrals, "
                    "mirroring BoltzTraP2.bandlib.fermiintegrals",
                    "the misfit assembly"],
                "reading": ("a passing gate vouches for the package's four entries "
                            "plus a trivial quadrature and the problem's own model, "
                            "NOT for the package shipping an assembled transport "
                            "chain or a scattering model"),
            },
        }


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
#
# Deliberately NOT performed here. `registry.register()` is called by each problem's
# driver at startup, so the registration is visible in the driver that depends on it
# rather than as an import side effect, and importing this module stays free of
# consequences. The class objects below are the factories: `register()` is idempotent
# for an identical factory and refuses to overwrite a different one, and passing the
# class rather than a fresh lambda is what makes a second call by a second driver in
# one process a no-op instead of a ValueError.

CAPABILITIES = {
    "transport_chemical_potential": Blt2AdTransportAdapter,
    "scattering_model_fit": Blt2AdScatteringFitAdapter,
}
