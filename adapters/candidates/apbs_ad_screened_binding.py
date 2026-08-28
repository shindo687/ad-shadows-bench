"""Pure-Python forward-mode AD surrogate for an APBS binding workflow.

This module deliberately has no import from APBS or from a private candidate
package.  It owns a small public adapter implementation using three-component
dual numbers.  The physical model is the documented Debye-Hückel screened
pair-energy surrogate; it is *not* APBS's Poisson--Boltzmann solver and carries
no package-level APBS support claim.
"""

from __future__ import absolute_import

import math

import numpy as np


CAPABILITY = "screened_binding_energy_value_and_gradient"
VERSION = "apbs-compatible-surrogate-0.1.0"
COULOMB_KJ_MOL_A = 1389.354576
KAPPA_AT_298K_WATER_A_INV = 0.329049
REFERENCE_DIELECTRIC = 78.54
REFERENCE_TEMPERATURE_K = 298.15


class Dual3(object):
    """A scalar carrying a value and three forward derivatives."""

    __slots__ = ("value", "deriv")

    def __init__(self, value, deriv=None):
        self.value = float(value)
        if deriv is None:
            self.deriv = np.zeros(3, dtype=np.float64)
        else:
            self.deriv = np.asarray(deriv, dtype=np.float64).reshape(3)

    @staticmethod
    def variable(value, axis):
        deriv = np.zeros(3, dtype=np.float64)
        deriv[axis] = 1.0
        return Dual3(value, deriv)

    def __add__(self, other):
        other = as_dual(other)
        return Dual3(self.value + other.value, self.deriv + other.deriv)

    __radd__ = __add__

    def __sub__(self, other):
        other = as_dual(other)
        return Dual3(self.value - other.value, self.deriv - other.deriv)

    def __rsub__(self, other):
        other = as_dual(other)
        return Dual3(other.value - self.value, other.deriv - self.deriv)

    def __mul__(self, other):
        other = as_dual(other)
        return Dual3(self.value * other.value,
                     self.deriv * other.value + other.deriv * self.value)

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = as_dual(other)
        inv = 1.0 / other.value
        return Dual3(self.value * inv,
                     (self.deriv * other.value - other.deriv * self.value) * inv * inv)

    def __rtruediv__(self, other):
        other = as_dual(other)
        return other / self

    def __neg__(self):
        return Dual3(-self.value, -self.deriv)


def as_dual(value):
    return value if isinstance(value, Dual3) else Dual3(value)


def dual_exp(value):
    value = as_dual(value)
    exp_value = math.exp(value.value)
    return Dual3(exp_value, exp_value * value.deriv)


def _validate_atoms(atoms, label):
    array = np.asarray(atoms, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 4 or array.shape[0] == 0:
        raise ValueError("%s must have shape (n, 4)" % label)
    if not np.all(np.isfinite(array)):
        raise ValueError("%s contains non-finite values" % label)
    return np.array(array, dtype=np.float64, copy=True)


class ApbsScreenedBindingAdapter(object):
    """Public adapter for the APBS-compatible screened binding capability."""

    name = CAPABILITY
    version = VERSION
    framework = "pure-python-dual3-forward-mode"

    def __init__(self):
        self.entries_used = [CAPABILITY]

    def prepare(self, ligand_xyzq, receptor_xyzq):
        ligand = _validate_atoms(ligand_xyzq, "ligand_xyzq")
        receptor = _validate_atoms(receptor_xyzq, "receptor_xyzq")
        distances = ligand[:, None, :3] - receptor[None, :, :3]
        distances = np.sqrt(np.sum(distances * distances, axis=2))
        if np.any(distances <= 0.0):
            raise ValueError("coincident ligand/receptor coordinates are undefined")
        pair_coeff = (ligand[:, None, 3] * receptor[None, :, 3]).reshape(-1)
        pair_distance = distances.reshape(-1)
        return {
            "pair_coeff": pair_coeff,
            "pair_distance": pair_distance,
            "ligand_count": int(ligand.shape[0]),
            "receptor_count": int(receptor.shape[0]),
        }

    def value_and_gradient(self, state, epsilon, ionic_strength, charge_scale):
        epsilon = float(epsilon)
        ionic_strength = float(ionic_strength)
        charge_scale = float(charge_scale)
        if not math.isfinite(epsilon) or epsilon <= 0.0:
            raise ValueError("epsilon must be finite and positive")
        if not math.isfinite(ionic_strength) or ionic_strength <= 0.0:
            raise ValueError("ionic_strength must be finite and positive")
        if not math.isfinite(charge_scale):
            raise ValueError("charge_scale must be finite")

        eps = Dual3.variable(epsilon, 0)
        ionic = Dual3.variable(ionic_strength, 1)
        scale = Dual3.variable(charge_scale, 2)
        # APBS's default temperature and water dielectric set the reference for
        # this disclosed surrogate.  The explicit epsilon dependence lets the
        # gradient include both Coulomb prefactor and screening sensitivity.
        # Avoid a framework-specific power operation: sqrt(I) is evaluated as a
        # smooth scalar coefficient and its derivative is propagated explicitly.
        kappa_value = (KAPPA_AT_298K_WATER_A_INV *
                       math.sqrt(ionic_strength) *
                       math.sqrt(REFERENCE_DIELECTRIC / epsilon))
        kappa_deriv = np.array([-
            0.5 * kappa_value / epsilon,
            0.5 * kappa_value / ionic_strength,
            0.0], dtype=np.float64)
        kappa = Dual3(kappa_value, kappa_deriv)
        total = Dual3(0.0)
        coeffs = state["pair_coeff"]
        distances = state["pair_distance"]
        for coeff, distance in zip(coeffs, distances):
            attenuation = dual_exp(-(kappa * float(distance)))
            total = total + (COULOMB_KJ_MOL_A * float(coeff) * scale /
                             (eps * float(distance)) * attenuation)
        if not math.isfinite(total.value) or not np.all(np.isfinite(total.deriv)):
            raise FloatingPointError("non-finite surrogate result")
        return float(total.value), np.asarray(total.deriv, dtype=np.float64)

    def describe(self):
        return {
            "name": self.name,
            "version": self.version,
            "capability": CAPABILITY,
            "framework": self.framework,
            "route": "screened pair reduction with Dual3 forward derivatives",
            "host_claim": "none; APBS-compatible surrogate only",
            "entries_used": list(self.entries_used),
        }


def register(registry_module):
    """Register the capability without importing APBS or any private package."""
    return registry_module.register(CAPABILITY, ApbsScreenedBindingAdapter)
