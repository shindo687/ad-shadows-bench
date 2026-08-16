"""Host side of the three pymatgen problems: ADBC-PMG-01, -02 and -03.

THIS IS NOT pmg-ad's CI FIXTURE, AND THAT IS THE POINT.

Charter section 1 makes AD-BENCH presuppose the CI quality gate rather than repeat
it. Each of the three configurations here is deliberately away from the one the
package's own CI grades, on axes enumerated in the problem specs'
branch_distance_from_graded_domain sections. Every number this module measures
(Ewald parameters, reciprocal-vector counts, cutoff margins, condition numbers,
reflection counts, gauge rank) goes into the snapshot so the distance is evidenced
rather than asserted.

WHY ALL THREE LIVE IN ONE MODULE

They share one host (pymatgen) and one environment, and the benchmark's write
boundary for this batch is one fixture file. They do not share state: each problem
has its own cache and its own frozen constants, and nothing here imports jax --
the candidate side is reached only through `adapters/`.

THE THEORY ARMS LIVE HERE, NOT IN THE ADAPTER

ADBC-PMG-02 and ADBC-PMG-03 have no host-shipped derivative. Their third arm is a
closed form derived and transcribed in this repository, which is exactly why it
must sit on the HOST side of the adapter boundary: an "analytic arm" that lived in
the candidate's adapter would be the candidate grading itself. Each closed form is
checked against the tuned finite-difference arm before any gate is allowed to use
it as an oracle -- see `verify_theory_arm` callers in the drivers.

UNITS. pymatgen works in angstrom / eV / elementary charge for the Ewald problem,
GPa for the elastic problem (with y_mod in PASCALS, the host's one-property unit
exception), and angstrom / degrees for the diffraction problem.
"""

from __future__ import annotations

import itertools
import math

import numpy as np

# ===========================================================================
# ADBC-PMG-01 -- Ewald energy differentiated into forces
# ===========================================================================

#: Cubic scale of the constructed cell. Taken at the rock-salt scale so the
#: undistorted limit has a Madelung reading (spec section 6, D3); NOT claimed to
#: reproduce any measured lattice constant (spec section 2).
EWALD_A0 = 5.6402
#: Frozen triclinic distortion. Off every symmetry so no accidental degeneracy
#: lets a wrong contraction agree by coincidence.
EWALD_DISTORTION = np.array([[1.00, 0.04, -0.03],
                             [0.02, 0.97, 0.05],
                             [-0.01, 0.03, 1.02]])
EWALD_SPECIES = ["Na"] * 4 + ["Cl"] * 4
EWALD_OXIDATION = {"Na": 1, "Cl": -1}
EWALD_CHARGES = np.array([1.0] * 4 + [-1.0] * 4)
#: Ideal rock-salt fractional positions: Na on the fcc sublattice, Cl on the
#: octahedral holes. The frozen displacement below breaks that symmetry.
EWALD_IDEAL_FRACTIONAL = np.array([
    [0.0, 0.0, 0.0], [0.5, 0.5, 0.0], [0.5, 0.0, 0.5], [0.0, 0.5, 0.5],
    [0.5, 0.0, 0.0], [0.0, 0.5, 0.0], [0.0, 0.0, 0.5], [0.5, 0.5, 0.5]])
EWALD_SEED = 20260816
EWALD_DISPLACEMENT = 0.02        # fractional, uniform in +-this
EWALD_ACC_FACTOR = 12.0          # host default
#: Summation window for BOTH the reciprocal set and the real-space image set.
#: Frozen at 5 because gate G0(iii) re-measures that 5 and 6 give a bit-identical
#: energy; a window chosen for speed rather than for convergence would put a
#: truncation error inside arm A that no other arm carries.
EWALD_WINDOW = 5

#: pmg-ad's CI configuration, for the distance table. Read from its test file and
#: stated here only so the snapshot can carry the comparison; nothing in this
#: module uses the package.
EWALD_GRADED_FIXTURE = {
    "source": "pmg-ad:entries/ewald_total_energy/tests/targets.py",
    "n_sites": 3,
    "species": ["Na", "Cl", "Na"],
    "net_cell_charge": 1.0,
    "matrix": [[4.10, 0.30, -0.20], [0.25, 4.35, 0.15], [-0.10, 0.20, 4.60]],
    "eta": 0.2147903753,
    "rmax": 11.342036980,
    "gmax": 4.872320760,
    "n_reciprocal_vectors": 160,
    "declared_cutoff_margin_angstrom": 0.0029940,
    "declared_cutoff_margin_in_fd_steps_at_1e_5": 299.40,
    "declared_shell_jump_eV": 6.696160e-14,
}

_EWALD_CACHE: dict = {}


def ewald_build() -> dict:
    """Build (once) and cache the benchmark's own Ewald configuration.

    Cached rather than rebuilt because all three arms must stand on the IDENTICAL
    coordinate array, not merely on an equivalent one.
    """
    if _EWALD_CACHE:
        return _EWALD_CACHE

    matrix = EWALD_A0 * np.eye(3) @ EWALD_DISTORTION
    rng = np.random.default_rng(EWALD_SEED)
    fractional = EWALD_IDEAL_FRACTIONAL + rng.uniform(
        -EWALD_DISPLACEMENT, EWALD_DISPLACEMENT, size=EWALD_IDEAL_FRACTIONAL.shape)
    cartesian = fractional @ matrix

    _EWALD_CACHE.update({
        "matrix": matrix,
        "fractional": fractional,
        "cartesian": cartesian,
        "charges": EWALD_CHARGES,
        "config": {
            "a0_angstrom": EWALD_A0,
            "distortion": EWALD_DISTORTION.tolist(),
            "matrix": matrix.tolist(),
            "n_sites": len(EWALD_SPECIES),
            "species": EWALD_SPECIES,
            "oxidation_states": EWALD_OXIDATION,
            "net_cell_charge": float(np.sum(EWALD_CHARGES)),
            "seed": EWALD_SEED,
            "displacement_fractional_halfwidth": EWALD_DISPLACEMENT,
            "acc_factor": EWALD_ACC_FACTOR,
            "summation_window": EWALD_WINDOW,
            "structure": ("distorted rock-salt Na4Cl4; an adaptation, not any published "
                          "structure, and a0 is a constructed scale not a measured "
                          "lattice constant"),
            "units": {"r": "angstrom (Cartesian)", "E": "eV", "F": "eV/angstrom"},
        },
    })
    return _EWALD_CACHE


def ewald_structure(cartesian, charges=None, matrix=None):
    """The host object. Rebuilt per evaluation because the host API requires it.

    This is pymatgen's object-wrapped path; the package measured it to cost no
    precision, and gate G0(i) re-measures that on this configuration.
    """
    from pymatgen.core.lattice import Lattice
    from pymatgen.core.structure import Structure

    matrix = ewald_build()["matrix"] if matrix is None else np.asarray(matrix)
    fractional = np.asarray(cartesian, dtype=np.float64) @ np.linalg.inv(matrix)
    structure = Structure(Lattice(matrix), EWALD_SPECIES, fractional)
    if charges is None:
        structure.add_oxidation_state_by_element(EWALD_OXIDATION)
    else:
        structure.add_oxidation_state_by_site([float(q) for q in charges])
    return structure


def ewald_host_energy(cartesian, charges=None, matrix=None, w=None) -> float:
    """The host value function. Arm B differentiates THIS, and only this."""
    from pymatgen.core.ewald import EwaldSummation
    kwargs = {} if w is None else {"w": w}
    return float(EwaldSummation(ewald_structure(cartesian, charges, matrix),
                                acc_factor=EWALD_ACC_FACTOR, **kwargs).total_energy)


def ewald_host_forces(cartesian, charges=None, matrix=None, w=None) -> np.ndarray:
    """Arm C: pymatgen's own hand-coded analytic force, F = -dE/d(Cartesian)."""
    from pymatgen.core.ewald import EwaldSummation
    kwargs = {} if w is None else {"w": w}
    summation = EwaldSummation(ewald_structure(cartesian, charges, matrix),
                               acc_factor=EWALD_ACC_FACTOR, compute_forces=True, **kwargs)
    return np.asarray(summation.forces, dtype=np.float64)


def ewald_host_terms(cartesian) -> dict:
    """The four Ewald terms separately. Used by G0(i) to show that the
    charged-cell correction is IDENTICALLY zero here rather than assumed to be:
    the package's CI sits on the charged side where it is live, this problem sits
    on the neutral side where it is not, and both facts are measurements."""
    from pymatgen.core.ewald import EwaldSummation
    summation = EwaldSummation(ewald_structure(cartesian), acc_factor=EWALD_ACC_FACTOR)
    return {
        "reciprocal_space_energy": float(summation.reciprocal_space_energy),
        "real_space_energy": float(summation.real_space_energy),
        "point_energy": float(summation.point_energy),
        "charged_cell_energy": float(summation._charged_cell_energy),
        "eta": float(summation.eta),
    }


def ewald_host_eta(cartesian=None, w=None) -> float:
    from pymatgen.core.ewald import EwaldSummation
    f = ewald_build()
    kwargs = {} if w is None else {"w": w}
    return float(EwaldSummation(ewald_structure(f["cartesian"] if cartesian is None
                                                else cartesian),
                                acc_factor=EWALD_ACC_FACTOR, **kwargs).eta)


def ewald_lattice_translation(cartesian, site=2, direction=1) -> np.ndarray:
    """One site displaced by a whole lattice vector: the SAME periodic structure.

    Gate G4. This is the real-space counterpart of ADBC-BLT2-01's reciprocal
    lattice translation gate, and like it the identity is exact rather than
    approximate.
    """
    out = np.array(cartesian, dtype=np.float64, copy=True)
    out[site] += ewald_build()["matrix"][direction]
    return out


def ewald_madelung_reference() -> dict:
    """The ideal, undistorted rock-salt limit. Descriptive read D3 only.

    Deliberately not a gate: the Madelung constant is a mathematical lattice sum,
    so agreement measures the host's summation convergence rather than whether any
    arm differentiates correctly.
    """
    matrix = EWALD_A0 * np.eye(3)
    energy = ewald_host_energy(EWALD_IDEAL_FRACTIONAL @ matrix, matrix=matrix)
    # E = -alpha * N_pairs * CONV_FACT * q^2 / r_nn, with 4 formula units per
    # conventional cell and nearest-neighbour distance a0/2.
    conv_fact = 14.399645468668
    alpha = -energy / 4.0 * (EWALD_A0 / 2.0) / conv_fact
    return {
        "ideal_matrix": matrix.tolist(),
        "ideal_energy_eV": energy,
        "implied_madelung_constant": alpha,
        "standard_value": 1.7475645946331822,
        "abs_deviation": abs(alpha - 1.7475645946331822),
        "why_not_a_gate": ("the Madelung constant is a mathematical lattice sum; agreement "
                           "here measures the host's summation convergence, not whether any "
                           "arm differentiates correctly"),
    }


# ===========================================================================
# ADBC-PMG-02 -- where the elastic gradient chain ends
# ===========================================================================

ELASTIC_SEED = 20260816
#: A layered-like base: stiff in plane, soft out of plane, one large shear. The
#: point of the choice is the ANISOTROPY axis: the package's CI tensor has
#: A^U = 0.0358, i.e. nearly isotropic, and sitting there would make this problem
#: a second run of the CI gate (spec section 3).
ELASTIC_BASE = np.array([
    [430.0, 120.0, 55.0, 0.0, 0.0, 0.0],
    [120.0, 430.0, 55.0, 0.0, 0.0, 0.0],
    [55.0, 55.0, 118.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 38.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 0.0, 38.0, 0.0],
    [0.0, 0.0, 0.0, 0.0, 0.0, 155.0]])
ELASTIC_PERTURBATION_SCALE = 3.0
#: The exactly isotropic construction, for gate G4(ii)/(iii).
ELASTIC_ISO_LAMBDA = 60.0
ELASTIC_ISO_MU = 45.0

ELASTIC_GRADED_FIXTURE = {
    "source": "pmg-ad:entries/elastic_*/tests/targets.py",
    "voigt_stiffness_GPa": [
        [311.3, 144.5, 126.1, 2.1, -1.3, 0.7],
        [144.5, 298.7, 131.2, -0.8, 1.9, -1.1],
        [126.1, 131.2, 322.4, 1.2, 0.6, 2.3],
        [2.1, -0.8, 1.2, 88.6, 1.4, -0.9],
        [-1.3, 1.9, 0.6, 1.4, 92.3, 1.7],
        [0.7, -1.1, 2.3, -0.9, 1.7, 79.8]],
    "universal_anisotropy": 0.035805,
    "cond_2": 7.292,
    "declared_fd_step": 1e-3,
    "second_configuration": "none (an unphysical -C domain control, not an isotropic point)",
}

#: The quantities this problem grades. `compliance_tensor` carries a value check
#: and a magnitude read only: its derivative is a four-index object and grading it
#: would be a different problem.
ELASTIC_SCALARS = ("k_voigt", "k_reuss", "k_vrh", "g_voigt", "g_reuss", "g_vrh",
                   "y_mod", "universal_anisotropy")

_ELASTIC_CACHE: dict = {}


def elastic_build() -> dict:
    if _ELASTIC_CACHE:
        return _ELASTIC_CACHE
    rng = np.random.default_rng(ELASTIC_SEED)
    perturbation = rng.normal(size=(6, 6)) * ELASTIC_PERTURBATION_SCALE
    c_aniso = ELASTIC_BASE + 0.5 * (perturbation + perturbation.T)

    lam, mu = ELASTIC_ISO_LAMBDA, ELASTIC_ISO_MU
    c_iso = np.zeros((6, 6))
    c_iso[:3, :3] = lam
    for i in range(3):
        c_iso[i, i] = lam + 2.0 * mu
        c_iso[i + 3, i + 3] = mu

    _ELASTIC_CACHE.update({
        "c_aniso": c_aniso,
        "c_iso": c_iso,
        "config": {
            "seed": ELASTIC_SEED,
            "base_GPa": ELASTIC_BASE.tolist(),
            "perturbation_scale_GPa": ELASTIC_PERTURBATION_SCALE,
            "voigt_stiffness_GPa": c_aniso.tolist(),
            "isotropic_lambda_mu_GPa": [lam, mu],
            "isotropic_voigt_stiffness_GPa": c_iso.tolist(),
            "differentiation_variable": ("the 36 UNCONSTRAINED Voigt entries; gate G0(ii) "
                                         "measures that the host does not symmetrise, so all "
                                         "three arms differentiate the same object"),
            "units": {"C": "GPa", "y_mod": "Pa (the host's one-property exception)",
                      "universal_anisotropy": "dimensionless",
                      "compliance": "1/GPa"},
        },
        "conditioning": {
            "min_eigenvalue_GPa": float(np.min(np.linalg.eigvalsh(c_aniso))),
            "cond_2": float(np.linalg.cond(c_aniso)),
            "det": float(np.linalg.det(c_aniso)),
            "reading": ("the achievable floor for anything driven by inv(C) is set by "
                        "conditioning rather than by the algorithm; these two numbers are "
                        "part of the basis of the G2 windows"),
        },
    })
    return _ELASTIC_CACHE


def elastic_host_scalar(name: str, c_voigt) -> float:
    from pymatgen.core.elasticity.elastic import ElasticTensor
    return float(getattr(ElasticTensor.from_voigt(np.asarray(c_voigt, dtype=np.float64)),
                         name))


def elastic_host_compliance(c_voigt) -> np.ndarray:
    from pymatgen.core.elasticity.elastic import ElasticTensor
    tensor = ElasticTensor.from_voigt(np.asarray(c_voigt, dtype=np.float64))
    return np.asarray(tensor.compliance_tensor.voigt, dtype=np.float64)


def elastic_symmetrisation_probe() -> dict:
    """Gate G0(ii): does the host symmetrise a Voigt matrix on the way in?

    The package's own CI test file asserts that it does. Measured here on this
    problem's configuration, it does NOT: an asymmetric entry survives the round
    trip element-for-element, and a derived property computed from the asymmetric
    matrix equals the one computed from a raw asymmetric inverse. That settles the
    differentiation variable for all three arms -- and the contradiction with the
    package's comment is reported rather than smoothed over.
    """
    from pymatgen.core.elasticity.elastic import ElasticTensor
    c = np.array(elastic_build()["c_aniso"], copy=True)
    c[0, 3] += 10.0                                   # break the symmetry
    voigt = np.asarray(ElasticTensor.from_voigt(c).voigt, dtype=np.float64)
    return {
        "input_upper": float(c[0, 3]), "input_lower": float(c[3, 0]),
        "round_trip_upper": float(voigt[0, 3]), "round_trip_lower": float(voigt[3, 0]),
        "asymmetry_preserved_exactly": bool(voigt[0, 3] == c[0, 3]
                                            and voigt[3, 0] == c[3, 0]),
        "k_reuss_from_asymmetric_host": elastic_host_scalar("k_reuss", c),
        "k_reuss_from_raw_inverse": float(1.0 / np.sum(np.linalg.inv(c)[:3, :3])),
        "k_reuss_from_symmetrised": elastic_host_scalar("k_reuss", 0.5 * (c + c.T)),
        "candidate_ci_comment": (
            "pmg-ad:entries/elastic_k_vrh/tests/targets.py states 'an asymmetric C is not a "
            "valid stiffness tensor and pymatgen's from_voigt would symmetrise it silently'. "
            "Measured on pymatgen 2026.5.4 / pymatgen-core 2026.8.13 that is not what "
            "happens. Reported as a pipeline finding; no file in the candidate package is "
            "touched by this benchmark."),
    }


# -- arm C: the theory closed forms -----------------------------------------
#
# Derived here from the matrix-inverse derivative identity dS = -S dC S, and
# checked against the tuned finite-difference arm before any gate may use them.
# The host ships none of these, which is the whole point of the problem.


def _g_voigt_weight() -> np.ndarray:
    """The constant matrix W with g_voigt = sum(W * C) / 15."""
    w = np.zeros((6, 6))
    for i in range(3):
        w[i, i] += 2.0
    for i in range(3):
        for j in range(i, 3):
            w[i, j] -= 1.0
    for i in range(3, 6):
        w[i, i] += 3.0
    return w / 15.0


def _g_reuss_weight() -> np.ndarray:
    """The constant matrix W with g_reuss = 15 / sum(W * S)."""
    w = np.zeros((6, 6))
    for i in range(3):
        w[i, i] += 8.0
    for i in range(3):
        for j in range(i, 3):
            w[i, j] -= 4.0
    for i in range(3, 6):
        w[i, i] += 3.0
    return w


def elastic_theory_jacobians(c_voigt) -> dict:
    """Closed-form d(property)/dC for every graded scalar. Arm C.

    k_voigt and g_voigt are exactly linear in C, so their Jacobians are CONSTANT
    matrices with no derivation risk at all -- that is what makes them gate G1's
    oracle. Everything else goes through dS_ab/dC_ij = -S_ai S_jb.
    """
    c = np.asarray(c_voigt, dtype=np.float64)
    s = np.linalg.inv(c)

    j_k_voigt = np.zeros((6, 6))
    j_k_voigt[:3, :3] = 1.0 / 9.0
    j_g_voigt = _g_voigt_weight()

    # k_reuss = 1 / T, T = sum(S[:3,:3]);  dT/dC_ij = -(sum_a<3 S_ai)(sum_b<3 S_jb)
    total = float(np.sum(s[:3, :3]))
    k_reuss = 1.0 / total
    left = s[:3, :].sum(axis=0)             # (sum_{a<3} S_ai)_i
    right = s[:, :3].sum(axis=1)            # (sum_{b<3} S_jb)_j
    j_k_reuss = k_reuss ** 2 * np.outer(left, right)

    # g_reuss = 15 / D, D = sum(W * S);  dD/dC = -(S^T W S^T)
    weight = _g_reuss_weight()
    denominator = float(np.sum(weight * s))
    g_reuss = 15.0 / denominator
    j_g_reuss = 15.0 / denominator ** 2 * (s.T @ weight @ s.T)

    j_k_vrh = 0.5 * (j_k_voigt + j_k_reuss)
    j_g_vrh = 0.5 * (j_g_voigt + j_g_reuss)

    k_voigt = float(np.mean(c[:3, :3]))
    g_voigt = float(np.sum(_g_voigt_weight() * c))
    k_vrh = 0.5 * (k_voigt + k_reuss)
    g_vrh = 0.5 * (g_voigt + g_reuss)

    # y_mod = 9e9 * k g / (3k + g)  ->  9e9 * (g^2 dk + 3 k^2 dg) / (3k + g)^2
    denom = 3.0 * k_vrh + g_vrh
    j_y_mod = 9.0e9 * (g_vrh ** 2 * j_k_vrh + 3.0 * k_vrh ** 2 * j_g_vrh) / denom ** 2

    # A^U = 5 g_V/g_R + k_V/k_R - 6
    j_anis = (5.0 * (j_g_voigt / g_reuss - g_voigt * j_g_reuss / g_reuss ** 2)
              + (j_k_voigt / k_reuss - k_voigt * j_k_reuss / k_reuss ** 2))

    return {"k_voigt": j_k_voigt, "g_voigt": j_g_voigt,
            "k_reuss": j_k_reuss, "g_reuss": j_g_reuss,
            "k_vrh": j_k_vrh, "g_vrh": j_g_vrh,
            "y_mod": j_y_mod, "universal_anisotropy": j_anis}


#: Euler homogeneity degree of each graded scalar in C. Gate G3 needs no oracle at
#: all: it grades the GRADIENT against an identity the function satisfies by
#: construction.
ELASTIC_HOMOGENEITY_DEGREE = {
    "k_voigt": 1, "k_reuss": 1, "k_vrh": 1,
    "g_voigt": 1, "g_reuss": 1, "g_vrh": 1,
    "y_mod": 1, "universal_anisotropy": 0,
}


# -- D2: where the chain actually ends ---------------------------------------


def elastic_upstream_api_facts() -> dict:
    """Limb (a) of D2: what the host does and does not expose, by inspection."""
    import inspect
    from pymatgen.core.elasticity.elastic import ElasticTensor
    constructors = {}
    for name in ("from_diff_fit", "from_independent_strains", "from_pseudoinverse"):
        constructors[name] = str(inspect.signature(getattr(ElasticTensor, name)))
    derivative_methods = [m for m in dir(ElasticTensor)
                          if not m.startswith("_")
                          and any(t in m.lower() for t in ("grad", "jac", "deriv"))]
    return {
        "upstream_constructors": constructors,
        "methods_exposing_a_derivative_of_C": derivative_methods,
        "reading": ("every upstream constructor is a fit over a FINITE set of applied "
                    "strains -- a polynomial differentiation or a least squares -- and none "
                    "of them is a differentiable map. The host exposes no derivative of C "
                    "with respect to anything, so the AD chain cannot be continued past C "
                    "by any route the host offers"),
    }


def elastic_upstream_strain_scan(steps=(5e-2, 2e-2, 1e-2, 5e-3, 2e-3, 1e-3, 5e-4,
                                        2e-4, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8)) -> dict:
    """Limb (b) of D2: the same honest-step-scan instrument, one level upstream.

    A material that is EXACTLY linear in the infinitesimal strain measure is fitted
    by the host, which works in GREEN-LAGRANGE strain. The mismatch between the two
    measures is second order in the applied strain, so it plays exactly the role a
    truncation error plays in a finite-difference scan -- and no constant is
    invented anywhere: the discrepancy is a property of the two strain measures,
    not of a made-up third-order elastic tensor.

    The scan is reported with the same `minimum_is_interior` discipline as every
    other scan in this repository, because an upstream optimum sitting on the edge
    of the probed grid is a weaker statement than one bracketing a valley.
    """
    from pymatgen.core.elasticity.elastic import ElasticTensor
    from pymatgen.core.elasticity.strain import Strain

    c0 = elastic_build()["c_aniso"]

    def true_stress(deformation):
        gradient = np.asarray(deformation) - np.eye(3)
        infinitesimal = 0.5 * (gradient + gradient.T)
        voigt = np.array([infinitesimal[0, 0], infinitesimal[1, 1], infinitesimal[2, 2],
                          2 * infinitesimal[1, 2], 2 * infinitesimal[0, 2],
                          2 * infinitesimal[0, 1]])
        s = c0 @ voigt
        return np.array([[s[0], s[5], s[4]], [s[5], s[1], s[3]], [s[4], s[3], s[2]]])

    rows = []
    for magnitude in steps:
        strains, stresses = [], []
        for component in range(6):
            for sign in (-1, 1):
                voigt = np.zeros(6)
                voigt[component] = sign * magnitude
                strain = Strain.from_voigt(voigt)
                strains.append(strain)
                stresses.append(true_stress(strain.get_deformation_matrix()))
        try:
            fitted = np.asarray(ElasticTensor.from_independent_strains(
                strains, stresses, eq_stress=np.zeros((3, 3))).voigt, dtype=np.float64)
            error = float(np.max(np.abs(fitted - c0)))
            rows.append({"strain_magnitude": float(magnitude),
                         "max_abs_error_GPa": error,
                         "max_rel_error": error / float(np.max(np.abs(c0))),
                         "status": "ok"})
        except Exception as exc:                      # noqa: BLE001
            rows.append({"strain_magnitude": float(magnitude), "max_abs_error_GPa": None,
                         "max_rel_error": None, "status": "failed: %s" % (exc,)})

    ok = [r for r in rows if r["status"] == "ok"]
    best = min(ok, key=lambda r: r["max_rel_error"]) if ok else None
    conventional = next((r for r in ok if abs(r["strain_magnitude"] - 1e-2) < 1e-12), None)
    return {
        "rows": rows,
        "best": best,
        "minimum_is_interior": bool(best is not None and ok
                                    and best["strain_magnitude"] != ok[0]["strain_magnitude"]
                                    and best["strain_magnitude"] != ok[-1]["strain_magnitude"]),
        "at_one_percent_strain": conventional,
        "truncation_source": ("the material is exactly linear in the INFINITESIMAL strain "
                              "measure and the host fits in GREEN-LAGRANGE strain; the "
                              "mismatch is second order in the applied strain. No third-order "
                              "elastic constant is invented anywhere in this scan"),
        "non_claim": ("this measures a scaling law and an order of magnitude for the "
                      "standard workflow, NOT the error of any real material's C"),
    }


def elastic_sensitivity_transfer(jacobian_fn, epsilons=(1e-2, 1e-3, 1e-4, 1e-5)) -> dict:
    """Limb (c) of D2: how a relative error on C propagates to values and Jacobians.

    `jacobian_fn(name, C) -> (6,6)` is supplied by the driver so that the transfer
    is measured through the SAME arm the gates grade, rather than through a second
    implementation that might respond differently.
    """
    c0 = elastic_build()["c_aniso"]
    rng = np.random.default_rng(ELASTIC_SEED + 1)
    direction = rng.normal(size=(6, 6))
    direction = 0.5 * (direction + direction.T)
    direction /= np.max(np.abs(direction))
    scale = float(np.max(np.abs(c0)))

    out = {"perturbation_direction": direction.tolist(), "rows": []}
    for eps in epsilons:
        perturbed = c0 + eps * scale * direction
        row = {"relative_perturbation": float(eps), "per_quantity": {}}
        for name in ELASTIC_SCALARS:
            v0 = elastic_host_scalar(name, c0)
            v1 = elastic_host_scalar(name, perturbed)
            j0 = np.asarray(jacobian_fn(name, c0), dtype=np.float64)
            j1 = np.asarray(jacobian_fn(name, perturbed), dtype=np.float64)
            row["per_quantity"][name] = {
                "value_relative_change": abs(v1 - v0) / abs(v0) if v0 != 0.0 else None,
                "jacobian_relative_change": float(np.max(np.abs(j1 - j0))
                                                  / np.max(np.abs(j0))),
            }
        out["rows"].append(row)
    out["reading"] = ("read this table together with the upstream scan: the relative error "
                      "the upstream fit leaves on C, pushed through this transfer, is the "
                      "precision the downstream gradient actually carries. Compare it with "
                      "the G2 agreement between AD and the closed form, which is at machine "
                      "precision, and the gap is where the chain ends")
    return out


# ===========================================================================
# ADBC-PMG-03 -- cell-parameter refinement against diffraction peak positions
# ===========================================================================

#: Triclinic on purpose: not a single 90 degree angle. An orthogonal cell cannot
#: distinguish inv(M) inv(M)^T from inv(M)^T inv(M), so a symmetric test cell
#: would make gate G0(ii) vacuous (spec section 3).
DHKL_PARAMETERS = (5.11, 8.93, 6.47, 82.3, 104.5, 97.1)
#: The six free entries of the matrix pymatgen's `from_parameters` returns. The
#: other three are identically zero; gate G0(iii) measures that a Jacobian over
#: all nine is rank deficient by exactly three (the rotation gauge), which is why
#: this restriction is a well-posedness requirement and not a convenience.
DHKL_FREE_ENTRIES = ((0, 0), (0, 2), (1, 0), (1, 1), (1, 2), (2, 2))
DHKL_INDEX_RANGE = 4
DHKL_MAX_TWO_THETA = 70.0
#: Frozen start for the refinement: multiplicative on the lengths, additive on the
#: angles, so both kinds of parameter are actually displaced.
DHKL_START_LENGTH_FACTORS = (1.008, 0.994, 1.011)
DHKL_START_ANGLE_OFFSETS = (0.9, -1.2, 0.7)
DHKL_STOP_TOLERANCE = 1e-12
DHKL_MAX_ITERATIONS = 30
#: Hexagonal cell for gate G3(ii). Only its METRIC is used, and family membership
#: is decided by measuring the metric rather than by transcribing a symmetry table.
DHKL_HEXAGONAL_PARAMETERS = (4.7, 4.7, 12.9, 90.0, 90.0, 120.0)
#: D4's declared noise amplitude. A CONSTRUCTED parameter, not any instrument's
#: measured resolution (spec section 10).
DHKL_NOISE_SIGMA_DEGREES = 0.01
DHKL_NOISE_SEED = 20260816

DHKL_GRADED_FIXTURE = {
    "source": "pmg-ad:entries/lattice_d_hkl/tests/targets.py",
    "matrix": [[4.10, 0.30, -0.20], [0.25, 4.35, 0.15], [-0.10, 0.20, 4.60]],
    "miller_index_for_gradient": [1, 1, 0],
    "differentiation_variable": "all 9 entries of the cell matrix",
    "n_reflections": 1,
    "declared_fd_step": 1e-5,
    "iterative": False,
}

_DHKL_CACHE: dict = {}


def dhkl_build() -> dict:
    if _DHKL_CACHE:
        return _DHKL_CACHE
    from pymatgen.core.lattice import Lattice
    from pymatgen.analysis.diffraction.xrd import WAVELENGTHS

    wavelength = float(WAVELENGTHS["CuKa1"])          # read from the host, not transcribed
    lattice = Lattice.from_parameters(*DHKL_PARAMETERS)
    matrix = np.array(lattice.matrix, dtype=np.float64, copy=True)

    reflections = []
    limit = math.sin(math.radians(DHKL_MAX_TWO_THETA / 2.0))
    span = range(-DHKL_INDEX_RANGE, DHKL_INDEX_RANGE + 1)
    for hkl in itertools.product(span, repeat=3):
        if hkl == (0, 0, 0):
            continue
        if hkl < tuple(-x for x in hkl):              # one representative per Friedel pair
            continue
        spacing = float(lattice.d_hkl(list(hkl)))
        if wavelength / (2.0 * spacing) <= limit:
            reflections.append(hkl)
    reflections.sort()

    zero_entries = tuple((p, q) for p in range(3) for q in range(3)
                         if (p, q) not in DHKL_FREE_ENTRIES)
    _DHKL_CACHE.update({
        "wavelength": wavelength,
        "matrix": matrix,
        "reflections": reflections,
        "zero_entries": zero_entries,
        "config": {
            "cell_parameters": list(DHKL_PARAMETERS),
            "matrix": matrix.tolist(),
            "free_entries": [list(e) for e in DHKL_FREE_ENTRIES],
            "zero_entries": [list(e) for e in zero_entries],
            "wavelength_angstrom": wavelength,
            "wavelength_source": "pymatgen.analysis.diffraction.xrd.WAVELENGTHS['CuKa1']",
            "index_range": DHKL_INDEX_RANGE,
            "max_two_theta_degrees": DHKL_MAX_TWO_THETA,
            "n_reflections": len(reflections),
            "friedel_reduced": True,
            "start_length_factors": list(DHKL_START_LENGTH_FACTORS),
            "start_angle_offsets_degrees": list(DHKL_START_ANGLE_OFFSETS),
            "stop_tolerance": DHKL_STOP_TOLERANCE,
            "max_iterations": DHKL_MAX_ITERATIONS,
            "hexagonal_cell_parameters": list(DHKL_HEXAGONAL_PARAMETERS),
            "units": {"d": "angstrom", "two_theta": "degrees", "cell": "angstrom/degrees"},
        },
    })
    return _DHKL_CACHE


def dhkl_host_spacings(matrix, reflections=None) -> np.ndarray:
    """The host value function. Arm B differentiates THIS, and only this."""
    from pymatgen.core.lattice import Lattice
    reflections = dhkl_build()["reflections"] if reflections is None else reflections
    lattice = Lattice(np.asarray(matrix, dtype=np.float64))
    return np.array([float(lattice.d_hkl(list(hkl))) for hkl in reflections],
                    dtype=np.float64)


def dhkl_two_theta(spacings, wavelength=None) -> np.ndarray:
    wavelength = dhkl_build()["wavelength"] if wavelength is None else wavelength
    return 2.0 * np.degrees(np.arcsin(wavelength / (2.0 * np.asarray(spacings))))


def dhkl_bragg_factor(spacings, wavelength=None) -> np.ndarray:
    """d(2theta)/d(d), in degrees per angstrom.

    Applied IDENTICALLY to all three arms by the driver, outside every arm, so it
    cannot favour one of them (spec section 3). Kept here rather than in the
    adapter for the same reason the theory arms are kept here.
    """
    wavelength = dhkl_build()["wavelength"] if wavelength is None else wavelength
    d = np.asarray(spacings, dtype=np.float64)
    s = wavelength / (2.0 * d)
    return -np.degrees(2.0) * (wavelength / (2.0 * d ** 2)) / np.sqrt(1.0 - s ** 2)


def dhkl_theory_jacobian(matrix, reflections=None, entries=DHKL_FREE_ENTRIES) -> np.ndarray:
    """Arm C: the closed form refinement engines hard-code.

        d = (h^T M^-1^T M^-1 h)^(-1/2) = 1 / ||M^-1 h||
        dd/dM_pq = d^3 * (M^-T M^-1 h)_p * (M^-1 h)_q

    Derived here from dM^-1 = -M^-1 dM M^-1 and verified against the tuned
    finite-difference arm before any gate uses it (spec section 4).
    """
    matrix = np.asarray(matrix, dtype=np.float64)
    reflections = dhkl_build()["reflections"] if reflections is None else reflections
    inverse = np.linalg.inv(matrix)
    jacobian = np.zeros((len(reflections), len(entries)), dtype=np.float64)
    for row, hkl in enumerate(reflections):
        h = np.asarray(hkl, dtype=np.float64)
        u = inverse @ h
        d = 1.0 / math.sqrt(float(u @ u))
        full = d ** 3 * np.outer(inverse.T @ u, u)
        jacobian[row] = [full[p, q] for (p, q) in entries]
    return jacobian


def dhkl_perturbed_start() -> np.ndarray:
    """The frozen refinement start, shared by all three arms."""
    from pymatgen.core.lattice import Lattice
    a, b, c, alpha, beta, gamma = DHKL_PARAMETERS
    start = (a * DHKL_START_LENGTH_FACTORS[0], b * DHKL_START_LENGTH_FACTORS[1],
             c * DHKL_START_LENGTH_FACTORS[2],
             alpha + DHKL_START_ANGLE_OFFSETS[0], beta + DHKL_START_ANGLE_OFFSETS[1],
             gamma + DHKL_START_ANGLE_OFFSETS[2])
    return np.array(Lattice.from_parameters(*start).matrix, dtype=np.float64, copy=True)


def dhkl_cell_parameters(matrix) -> tuple:
    from pymatgen.core.lattice import Lattice
    return tuple(float(x) for x in Lattice(np.asarray(matrix)).parameters)


def dhkl_refine(jacobian_fn, observed_two_theta, start=None,
                entries=DHKL_FREE_ENTRIES, tol=DHKL_STOP_TOLERANCE,
                max_iterations=DHKL_MAX_ITERATIONS) -> dict:
    """Gauss-Newton refinement of the six free cell entries against peak positions.

    `jacobian_fn(matrix) -> (n_refl, 6)` is the ONLY thing that differs between the
    three arms: the start, the stopping rule, the iteration cap and the normal-
    equation solver are shared (spec section 5). That makes the fair contract's
    "same initial value / stopping condition / iteration cap" clause carry real
    content here, unlike in the other two problems of this batch where it is
    vacuously satisfied.
    """
    # `Lattice.matrix` comes back read-only from the host, so the working copy is
    # explicit on both paths rather than only on the caller-supplied one.
    matrix = np.array(dhkl_perturbed_start() if start is None else start,
                      dtype=np.float64, copy=True)
    observed = np.asarray(observed_two_theta, dtype=np.float64)
    history = []
    converged = False
    for _ in range(max_iterations):
        spacings = dhkl_host_spacings(matrix)
        residual = dhkl_two_theta(spacings) - observed
        jacobian = dhkl_bragg_factor(spacings)[:, None] * np.asarray(jacobian_fn(matrix))
        delta, *_ = np.linalg.lstsq(jacobian, -residual, rcond=None)
        for index, (p, q) in enumerate(entries):
            matrix[p, q] += delta[index]
        history.append({
            "residual_rms_degrees": float(np.sqrt(np.mean(residual ** 2))),
            "residual_max_degrees": float(np.max(np.abs(residual))),
            "max_step": float(np.max(np.abs(delta))),
            "abs_det": float(abs(np.linalg.det(matrix))),
        })
        if np.max(np.abs(delta)) < tol:
            converged = True
            break

    final_spacings = dhkl_host_spacings(matrix)
    final_residual = dhkl_two_theta(final_spacings) - observed
    return {
        "matrix": matrix,
        "cell_parameters": dhkl_cell_parameters(matrix),
        "iterations": len(history),
        "converged": converged,
        "history": history,
        "final_residual_rms_degrees": float(np.sqrt(np.mean(final_residual ** 2))),
        "min_abs_det_on_path": min(step["abs_det"] for step in history),
        "solver": "numpy.linalg.lstsq on the Gauss-Newton normal equations",
    }


def dhkl_gauge_rank(jacobian_fn_9) -> dict:
    """Gate G0(iii): the rotation gauge, measured rather than asserted.

    d_hkl depends on the cell only through its metric, so it is exactly invariant
    under a rigid rotation. A Jacobian over all nine matrix entries therefore has
    three null directions and a nine-parameter refinement is rank deficient. The
    six free entries of the host's `from_parameters` matrix remove precisely that
    gauge, which is why they are the differentiation variable.
    """
    matrix = dhkl_build()["matrix"]
    full = np.asarray(jacobian_fn_9(matrix), dtype=np.float64)
    six = np.asarray(dhkl_theory_jacobian(matrix), dtype=np.float64)
    sv_full = np.linalg.svd(full, compute_uv=False)
    sv_six = np.linalg.svd(six, compute_uv=False)
    return {
        "singular_values_9_entries": sv_full.tolist(),
        "singular_values_6_free_entries": sv_six.tolist(),
        "rank_drop_ratio": float(sv_full[5] / sv_full[6]) if sv_full[6] > 0 else float("inf"),
        "smallest_singular_value_6": float(sv_six[-1]),
        "n_expected_null_directions": 3,
        "reading": ("three null singular values are the rigid-rotation gauge; the six free "
                    "entries of the host's from_parameters matrix remove exactly that gauge, "
                    "so the refinement in them is well posed"),
    }


def dhkl_hexagonal_families() -> dict:
    """Gate G3(ii) input: {hkl} families that a hexagonal METRIC makes equivalent.

    Membership is decided by measuring the metric, not by transcribing a symmetry
    table: for a hexagonal cell d depends on (h^2 + hk + k^2)/a^2 + l^2/c^2, so the
    families are the index sets sharing h^2 + hk + k^2 at fixed l. That fact is
    checkable from the metric alone, which is the only kind of symmetry claim this
    problem is willing to grade on.
    """
    from pymatgen.core.lattice import Lattice
    lattice = Lattice.from_parameters(*DHKL_HEXAGONAL_PARAMETERS)
    matrix = np.array(lattice.matrix, dtype=np.float64, copy=True)
    families = {}
    span = range(-2, 3)
    for h, k in itertools.product(span, repeat=2):
        if (h, k) == (0, 0):
            continue
        families.setdefault(h * h + h * k + k * k, []).append((h, k))
    chosen = {}
    for invariant, members in sorted(families.items()):
        if len(members) >= 4:
            chosen[invariant] = [(h, k, 1) for (h, k) in sorted(members)]
    return {"matrix": matrix, "families": chosen,
            "criterion": "hexagonal metric: d depends on (h^2 + hk + k^2)/a^2 + l^2/c^2"}


def dhkl_orthogonal_control_matrix() -> np.ndarray:
    """An orthogonal cell, for showing that gate G0(ii)'s discrimination collapses
    on it. Without this the triclinic choice would look like decoration."""
    from pymatgen.core.lattice import Lattice
    return np.array(Lattice.from_parameters(5.11, 8.93, 6.47, 90.0, 90.0, 90.0).matrix,
                    dtype=np.float64, copy=True)
