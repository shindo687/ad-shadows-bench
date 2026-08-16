"""Host side of ADBC-BLT2-01: the benchmark's own BoltzTraP2 configuration.

THIS IS NOT blt2-ad's fixture, AND THAT IS THE POINT.

Charter section 1 makes AD-BENCH presuppose the CI quality gate rather than repeat
it. Reusing `blt2-ad/fixture.py` would put this problem on the same configuration
and the same evaluation points the package's CI already grades, and the benchmark
would be a second run of the gate wearing a different name. So the configuration
here is built from the HOST -- BoltzTraP2, ase, spglib -- and is deliberately
different on four axes (lattice constant, mesh, interpolation factor, injected
effective mass). The distances are enumerated in the problem spec's
branch_distance_from_graded_domain section, and the numbers this module measures
(irreducible k count, equivalence classes, star members) go into the snapshot so
the distance is evidenced rather than asserted.

WHY A SYNTHETIC BAND AT ALL

BoltzTraP2's physical inputs normally arrive from a DFT code through files. The
host's own `examples/parabolic.py` documents the file-free alternative: a duck-typed
object carrying `kpoints`, `ebands`, `mommat` and `get_lattvec()`. Following that
example keeps the problem on the host's documented usage. The band is a parabola of
INJECTED effective mass, damped to a constant near the zone boundary by a smooth
bump function so that it is periodic; the injected mass is what makes the effective
mass cross-check a constructed oracle rather than a literature citation.

UNITS. BoltzTraP2 works in Hartree atomic units internally: `lattvec` is the cell
in bohr, so Cartesian k is in bohr^-1, E in Ha, dE/dk in Ha*bohr and d2E/dk2 in
Ha*bohr^2. The curvature tensor's inverse is therefore an effective-mass tensor in
electron masses with no further conversion.
"""

from __future__ import annotations

import numpy as np
import scipy.linalg as la

# Configuration, frozen in docs/problems/adbc-blt2-01.md section 3.
A_LATTICE = 4.2          # angstrom
NK = 10                  # NK^3 mesh before symmetry reduction
INJECTED_EFFECTIVE_MASS = 0.7    # electron masses
BAND_OFFSET = 0.5        # Ha
INTERPOLATION_FACTOR = 4
SEED = 20260816
BAND_INDEX = 0
N_EVAL_POINTS = 4

#: blt2-ad's CI fixture, for the distance table. Read from its source, and stated
#: here only so the snapshot can carry the comparison; nothing in this module uses
#: the package.
GRADED_FIXTURE = {
    "source": "blt2-ad:fixture.py",
    "a_lattice_angstrom": 5.0,
    "nk": 8,
    "interpolation_factor": 5,
    "injected_effective_mass": 1.0,
    "n_star_members_total": 8385,
}

_CACHE = {}


def _bump_f(t):
    return np.where(t <= 0.0, 0.0, np.exp(-1.0 / np.where(t <= 0.0, 1.0, t)))


def _bump(x, a, b):
    arg = (x * x - a * a) / (b * b - a * a)
    return 1.0 - _bump_f(arg) / (_bump_f(arg) + _bump_f(1.0 - arg))


class _MockDFTData:
    """The host's own duck type for `fitde3D`, from its examples/parabolic.py."""

    def __init__(self, kpoints, ebands, lattvec):
        self.kpoints = np.ascontiguousarray(kpoints)
        self.ebands = np.ascontiguousarray(ebands)
        self.mommat = None
        self._lattvec = np.ascontiguousarray(lattvec)

    def get_lattvec(self):
        return self._lattvec


def build():
    """Build (once) and cache the benchmark's host configuration.

    Cached rather than rebuilt because all three arms must stand on the IDENTICAL
    coefficient array, not merely on equivalent ones: `fitde3D` is a least-squares
    fit, and two fits agreeing to 1e-15 would silently put the arms on different
    references while the fair contract claimed one model.
    """
    if _CACHE:
        return _CACHE

    import ase
    import spglib
    import BoltzTraP2.fite as fite
    import BoltzTraP2.sphere
    from BoltzTraP2.units import Angstrom

    atoms = ase.Atoms("Si", cell=A_LATTICE * np.eye(3), pbc=True)
    lattvec = atoms.get_cell().T * Angstrom
    rlattvec = 2.0 * np.pi * la.inv(lattvec).T

    reduced = spglib.get_ir_reciprocal_mesh(
        [NK, NK, NK], (atoms.get_cell(), atoms.get_scaled_positions(),
                       atoms.get_atomic_numbers()))
    indices = np.unique(reduced[0]).tolist()
    kpoints = (reduced[1].T / float(NK))[:, indices]

    cartesian = rlattvec @ kpoints
    k2 = (cartesian ** 2).sum(axis=0)
    band = BAND_OFFSET + k2 / 2.0 / INJECTED_EFFECTIVE_MASS
    rmax = rlattvec[0, 0] / 2.0
    rmin = 0.8 * rmax
    bound = band[k2 <= rmax * rmax].max()
    band = np.minimum(band, bound)
    weight = (_bump(cartesian[0], rmin, rmax) * _bump(cartesian[1], rmin, rmax)
              * _bump(cartesian[2], rmin, rmax))
    band = band * weight + bound * (1.0 - weight)

    data = _MockDFTData(kpoints.T, band.reshape((1, band.size)), lattvec)
    equivalences = BoltzTraP2.sphere.get_equivalences(
        atoms, None, INTERPOLATION_FACTOR * kpoints.shape[1])
    coeffs = fite.fitde3D(data, equivalences)

    _CACHE.update({
        "lattvec": lattvec,
        "rlattvec": rlattvec,
        "kpoints": kpoints,
        "equivalences": equivalences,
        "coeffs": coeffs,
        "n_irreducible_k": int(kpoints.shape[1]),
        "n_equivalence_classes": int(len(equivalences)),
        "n_star_members_total": int(sum(len(np.asarray(e)) for e in equivalences)),
        "config": {
            "a_lattice_angstrom": A_LATTICE,
            "nk": NK,
            "injected_effective_mass": INJECTED_EFFECTIVE_MASS,
            "band_offset_hartree": BAND_OFFSET,
            "interpolation_factor": INTERPOLATION_FACTOR,
            "seed": SEED,
            "band_index": BAND_INDEX,
            "lattice": "simple cubic, one atom, ase.Atoms('Si', cell=a*I, pbc=True)",
            "band": ("bump-damped parabolic band from an injected effective mass; "
                     "an adaptation, not any published band structure"),
            "units": {"k": "bohr^-1 (Cartesian)", "E": "Ha",
                      "dE/dk": "Ha*bohr", "d2E/dk2": "Ha*bohr^2",
                      "effective_mass": "electron masses"},
        },
    })
    return _CACHE


def evaluation_points():
    """The frozen evaluation k points, Cartesian, in bohr^-1.

    Interior of the zone on purpose: the group velocity vanishes at Gamma for
    symmetry reasons, and a probe sitting on a symmetry point reports a zero
    gradient that says nothing about whether any arm is right.
    """
    f = build()
    rng = np.random.default_rng(SEED)
    fractional = rng.uniform(0.08, 0.35, size=(N_EVAL_POINTS, 3))
    return np.array([f["rlattvec"] @ k for k in fractional])


def fractional_from_cartesian(kcart):
    return np.linalg.solve(build()["rlattvec"], np.asarray(kcart, dtype=np.float64))


def reciprocal_lattice_vector(indices=(1, 0, 1)):
    """A reciprocal lattice vector G, for the translational-invariance gate."""
    f = build()
    return f["rlattvec"] @ np.asarray(indices, dtype=np.float64)


# ---------------------------------------------------------------------------
# Arm B input (the host value function) and arm C (the host analytic derivatives)
# ---------------------------------------------------------------------------


def _call(kcart_rows, curvature=False):
    import BoltzTraP2.fite as fite
    f = build()
    frac = np.array([fractional_from_cartesian(k)
                     for k in np.atleast_2d(np.asarray(kcart_rows, dtype=np.float64))])
    return fite.getBands(frac, f["equivalences"], f["lattvec"], f["coeffs"],
                         curvature=curvature)


def host_energy(kcart) -> float:
    """The host value function. Arm B differentiates THIS, and only this."""
    return float(_call(np.asarray(kcart).reshape(1, 3))[0][BAND_INDEX, 0])


def host_velocity(kcart) -> np.ndarray:
    """Arm C, order 1: the host's own analytic group velocity."""
    v = _call(np.asarray(kcart).reshape(1, 3), curvature=False)[1]
    return np.asarray(v[:, BAND_INDEX, 0], dtype=np.float64)


def host_curvature(kcart) -> np.ndarray:
    """Arm C, order 2: the host's own analytic band curvature.

    Behind `curvature=True`, which is not the default and changes the arity of the
    return value; the flag's effect on the other two outputs is measured as part of
    gate G0 rather than assumed.
    """
    c = _call(np.asarray(kcart).reshape(1, 3), curvature=True)[2]
    return np.asarray(c[:, :, BAND_INDEX, 0], dtype=np.float64)


def host_velocity_and_curvature(kcart):
    """Both analytic orders from ONE host call -- arm C's frozen workload.

    Timed as one call because that is how the host ships them and how a user would
    obtain them; splitting it would time a call pattern nobody uses.
    """
    out = _call(np.asarray(kcart).reshape(1, 3), curvature=True)
    return (np.asarray(out[1][:, BAND_INDEX, 0], dtype=np.float64),
            np.asarray(out[2][:, :, BAND_INDEX, 0], dtype=np.float64))


def host_energy_of_fractional(kfrac) -> float:
    """Value as a function of FRACTIONAL k, for the convention discrimination check.

    Gate G0 needs to show that the evaluation point distinguishes between the
    Cartesian and fractional conventions rather than sitting where they agree.
    """
    import BoltzTraP2.fite as fite
    f = build()
    return float(fite.getBands(np.asarray(kfrac, dtype=np.float64).reshape(1, 3),
                               f["equivalences"], f["lattvec"], f["coeffs"],
                               curvature=False)[0][BAND_INDEX, 0])
