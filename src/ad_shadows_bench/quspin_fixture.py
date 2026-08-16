"""Host side of ADBC-QUSPIN-01: the benchmark's own transverse-field Ising chain.

THIS IS NOT quspin-ad's `ci/hostfix.py`, AND THAT IS THE POINT.

Charter section 1 makes AD-BENCH presuppose the CI quality gate rather than repeat
it. The package's CI grades an L=4, Ns=16 chain with deliberately non-uniform
couplings chosen to AVOID translational degeneracy. This problem sits at L=10,
Ns=1024, with uniform couplings, which puts the excitation spectrum full of exact
degeneracies -- i.e. deliberately in the direction the CI fixture steers away from.
The full axis-by-axis distance is in the problem spec's
branch_distance_from_graded_domain section; the degeneracy count this module
measures goes into the snapshot so the distance is evidenced, not asserted.

THE OPERATOR CONVENTION IS PAULI, AND IT IS RE-MEASURED HERE RATHER THAN READ

`spin_basis_1d` defaults to `pauli=1`, so sigma^z = diag(+1,-1) and not S^z =
diag(+1/2,-1/2). Reading that off the host's documentation would be exactly the
class of mistake this project keeps finding: a factor of two per coupling puts the
critical point in the wrong place while every gate still passes. `single_site_probe`
measures it on THIS basis, and gate G0(ii) grades the measurement.

WHY ALL THREE ARMS ASSEMBLE H FROM THE SAME TWO CACHED MATRICES

The fair contract's "same model" clause asks for bitwise identity, not equivalence.
The host builds M0 = sum_i sigma^z_i sigma^z_{i+1 mod L} and M1 = sum_i sigma^x_i
ONCE; every arm then forms H(h) = -J*M0 - h*M1 from those same two arrays. The
sign convention lives in the affine coupling map theta(h) = (-J, -h) rather than
being baked into the matrices, so that what crosses the adapter boundary is the
host's plain operator, and the Hamiltonian family is written the way the spec
writes it.

The host eigensolver is reached through `quspin.operators.hamiltonian([H],[])`,
which keeps H as a dense ndarray (measured: `_static` is a numpy array, wrapping
costs 4.4 ms against a 260 ms eigensolve) and dispatches to the host's own
`eigvalsh`. That satisfies both the spec's arm-B definition, which names the host
call, and its same-model clause, which requires the matrix to be the cached one.
"""

from __future__ import annotations

import numpy as np
import scipy.linalg as la

# Configuration, frozen in docs/problems/adbc-quspin-01.md section 3.
L = 10                   # sites
J = 1.0                  # exchange coupling, energy unit
H_SWEEP = (0.2, 0.5, 0.8, 1.0, 1.2, 1.5, 2.0)   # transverse field; critical at h/J = 1
BOUNDARY = "periodic"
DTYPE = np.complex128

#: quspin-ad's CI fixture, for the distance table. Stated here only so the
#: snapshot can carry the comparison; nothing in this module uses the package.
GRADED_FIXTURE = {
    "source": "quspin-ad:ci/hostfix.py",
    "L": 4,
    "ns": 16,
    "n_differentiated_parameters": 16,
    "couplings": "four channels, deliberately non-uniform to avoid translational degeneracy",
    "spectrum": "deliberately generic (non-degenerate); degeneracy probed separately "
                "by a constructed THETA_DEGENERATE point",
}

#: The affine coupling map the capability differentiates through:
#: theta(h) = OFFSETS + SLOPES*h = (-J, -h), giving H(h) = -J*M0 - h*M1.
OFFSETS = np.array([-J, 0.0], dtype=np.float64)
SLOPES = np.array([0.0, -1.0], dtype=np.float64)

_QUSPIN_CHECKS = dict(check_symm=False, check_pcon=False, check_herm=False)

_CACHE: dict = {}


def _operator(coupling_lists, basis=None):
    """One host-built dense operator from a QuSpin static list.

    `basis` is passed explicitly rather than read back out of the cache, because
    `build` itself needs this helper before the cache is populated and a helper
    that re-entered `build` would work only by accident of ordering.
    """
    from quspin.operators import hamiltonian
    if basis is None:
        basis = build()["basis"]
    return hamiltonian(coupling_lists, [], basis=basis,
                       dtype=DTYPE, **_QUSPIN_CHECKS).toarray()


def build():
    """Build (once) and cache the benchmark's host configuration.

    Cached because the fair contract's same-model clause is about bitwise identity:
    two separately built copies of M0 would agree to the last bit here, but relying
    on that would make the clause an assumption instead of a construction.
    """
    if _CACHE:
        return _CACHE

    from quspin.basis import spin_basis_1d
    basis = spin_basis_1d(L)

    zz = [[1.0, i, (i + 1) % L] for i in range(L)]  # L bonds: periodic
    x = [[1.0, i] for i in range(L)]
    m0 = _operator([["zz", zz]], basis)
    m1 = _operator([["x", x]], basis)

    _CACHE.update({
        "basis": basis,
        "ns": int(basis.Ns),
        "operators": np.stack([m0, m1]),           # (n_ops, Ns, Ns), arm-A input
        "m_zz": m0,
        "m_x": m1,
        "n_bonds": len(zz),
        "config": {
            "L": L,
            "ns": int(basis.Ns),
            "J": J,
            "h_sweep": list(H_SWEEP),
            "boundary": BOUNDARY,
            "hamiltonian": "H(h) = -J*sum_i sz_i sz_{i+1 mod L} - h*sum_i sx_i",
            "operator_convention": "Pauli (spin_basis_1d default pauli=1), verified by gate G0(ii)",
            "matrix_dtype": str(np.dtype(DTYPE)),
            "differentiation_variable": "scalar h",
            "units": {"energy": "units of J (J == 1)", "h": "units of J",
                      "dE0/dh": "units of J, equals -<sum_i sx_i>"},
            "model_note": ("a finite-size instance of a textbook model; an adaptation, "
                           "not a reproduction of any published calculation"),
        },
    })
    return _CACHE


def hamiltonian_matrix(h: float) -> np.ndarray:
    """H(h) assembled from the cached operators. Every arm stands on this."""
    f = build()
    theta = OFFSETS + SLOPES * float(h)
    return theta[0] * f["m_zz"] + theta[1] * f["m_x"]


# ---------------------------------------------------------------------------
# Arm B input (the host value function) and arm C (Hellmann-Feynman)
# ---------------------------------------------------------------------------


def host_ground_energy(h: float) -> float:
    """The host value function. Arm B differentiates THIS, and only this.

    Routed through the host's own `hamiltonian(...).eigvalsh()` rather than through
    scipy directly, because the spec names the host call; the matrix handed to it is
    the cached assembly, so the same-model clause holds at the same time.
    """
    from quspin.operators import hamiltonian
    hq = hamiltonian([hamiltonian_matrix(h)], [], dtype=DTYPE, **_QUSPIN_CHECKS)
    return float(hq.eigvalsh()[0])


def host_spectrum(h: float) -> np.ndarray:
    """The full host spectrum. Used by the value pre-gate and the degeneracy count."""
    from quspin.operators import hamiltonian
    hq = hamiltonian([hamiltonian_matrix(h)], [], dtype=DTYPE, **_QUSPIN_CHECKS)
    return np.asarray(hq.eigvalsh(), dtype=np.float64)


def host_hellmann_feynman(h: float) -> dict:
    """Arm C: dE0/dh = <0| dH/dh |0> = -<0| sum_i sx_i |0>.

    Both the ground state and the operator come from the HOST. The spec's section 4
    records a deliberate departure from the candidate draft here: letting the package
    under test supply this expectation value would put arm A and arm C on the same
    JAX eigendecomposition and collapse the gate into a package-versus-itself check.
    """
    f = build()
    w, v = la.eigh(hamiltonian_matrix(h))
    ground = v[:, 0]
    value = -float(np.real(np.conj(ground) @ (f["m_x"] @ ground)))
    return {"d_ground_energy": value, "e0": float(w[0]),
            "gap": float(w[1] - w[0]), "spectrum": w}


def host_gap(h: float) -> float:
    """E1 - E0, the premise gate G2 grades. Reported at every swept h."""
    w = host_spectrum(h)
    return float(w[1] - w[0])


# ---------------------------------------------------------------------------
# Measured properties the gates need windows from
# ---------------------------------------------------------------------------


def single_site_probe() -> dict:
    """Gate G0(ii): the operator convention, measured on THIS basis.

    Pauli would give diag(+1,-1) for sigma^z and offdiag(1,1) for sigma^x; the
    S = sigma/2 convention would halve both. The distinction is invisible in any
    downstream gate and moves the critical point, so it is measured, not read.
    """
    sz = _operator([["z", [[1.0, 0]]]])
    sx = _operator([["x", [[1.0, 0]]]])
    return {
        "sz_site0_diagonal_unique_values": sorted(
            set(np.round(np.real(sz.diagonal()), 12).tolist())),
        "sz_site0_max_offdiagonal_abs": float(
            np.abs(sz - np.diag(sz.diagonal())).max()),
        "sx_site0_unique_nonzero_abs": sorted(
            set(np.round(np.abs(sx[np.abs(sx) > 0]), 12).tolist())),
        "sx_site0_max_diagonal_abs": float(np.abs(sx.diagonal()).max()),
        "expected_under_pauli": {"sz_diagonal": [-1.0, 1.0], "sx_nonzero_abs": [1.0]},
        "expected_under_spin_half": {"sz_diagonal": [-0.5, 0.5], "sx_nonzero_abs": [0.5]},
    }


def hermiticity_probe(h: float) -> dict:
    """Gate G0(iii): Hermiticity residual and the measured imaginary part.

    Im H == 0 here is a FACT ABOUT THIS CONFIGURATION, not a defect: the spec's
    distance table lists it as the axis on which this problem differs from the CI
    fixture, where hy != 0 makes H genuinely complex. Measured so the claim is one.
    """
    m = hamiltonian_matrix(h)
    return {
        "h": float(h),
        "hermiticity_residual_max_abs": float(np.abs(m - m.conj().T).max()),
        "imaginary_part_max_abs": float(np.abs(m.imag).max()),
        "matrix_norm_max_abs": float(np.abs(m).max()),
    }


def eigenvalue_resolution(h: float, cluster_tolerance: float = 1e-8) -> dict:
    """The measured floor gate G2's threshold is taken from.

    Two independent measurements, because the theoretical eps*||H|| bound is not a
    measurement of this machine:

    ROUTE DISAGREEMENT -- the same matrix through the host's `eigvalsh` (values
    only) and through LAPACK's `eigh` (values and vectors). These are different
    LAPACK paths, so where they disagree is where an eigenvalue is not pinned.

    DEGENERATE-CLUSTER SPREAD -- the periodic chain's translational symmetry makes
    large parts of the excitation spectrum EXACTLY degenerate. Levels that are equal
    in exact arithmetic come back split by precisely the numerical resolution, so
    the widest such cluster is a direct read of it. This is the sharper of the two
    and it exists only because the problem chose the degenerate side.
    """
    m = hamiltonian_matrix(h)
    w_values_only = host_spectrum(h)
    w_with_vectors = la.eigh(m)[0]
    route_gap = float(np.max(np.abs(w_values_only - w_with_vectors)))

    spreads, sizes = [], []
    start = 0
    for i in range(1, w_values_only.size + 1):
        if i == w_values_only.size or (w_values_only[i] - w_values_only[i - 1]) > cluster_tolerance:
            if i - start > 1:
                spreads.append(float(w_values_only[i - 1] - w_values_only[start]))
                sizes.append(i - start)
            start = i

    return {
        "h": float(h),
        "route_disagreement_max_abs": route_gap,
        "route_disagreement_meaning": "host eigvalsh (values only) vs LAPACK eigh (values+vectors)",
        "degenerate_cluster_tolerance": cluster_tolerance,
        "n_degenerate_clusters": len(spreads),
        "n_levels_in_clusters": int(sum(sizes)),
        "max_cluster_spread": max(spreads) if spreads else 0.0,
        "largest_cluster_size": max(sizes) if sizes else 0,
        "eps_times_spectral_scale": float(
            np.finfo(np.float64).eps * np.abs(w_values_only).max()),
        "measured_resolution_floor": max(route_gap, max(spreads) if spreads else 0.0),
    }


def free_fermion_ground_energy(h: float) -> float:
    """D2's closed form, Neveu-Schwarz sector. DESCRIPTIVE, and validated first.

    Jordan-Wigner maps the even-parity sector to free fermions with antiperiodic
    boundary conditions, momenta k = pi*(2n+1)/L, and E0 = -sum_k eps_k with
    eps_k = 2*sqrt(J^2 + h^2 - 2*J*h*cos k) in the Pauli convention.

    Per the spec's D2 clause this is compared against the host value FIRST and is
    only recorded as usable if that comparison is numerically clean; the caller
    records "not achieved" and stops using it otherwise. Nothing here is transcribed
    into a gate.
    """
    n = np.arange(L // 2)
    k = np.pi * (2 * n + 1) / L
    eps = 2.0 * np.sqrt(J * J + h * h - 2.0 * J * h * np.cos(k))
    return float(-eps.sum())
