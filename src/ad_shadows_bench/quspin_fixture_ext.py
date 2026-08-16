"""Host side of ADBC-QUSPIN-02 and ADBC-QUSPIN-03.

THIS IS NOT `quspin_fixture.py`, AND IT IS NOT quspin-ad's `ci/hostfix.py`.

`quspin_fixture.py` is ADBC-QUSPIN-01's configuration and is frozen: a periodic
L=10 chain differentiated with respect to one scalar. The two problems here need
two different host configurations, and both of them are deliberately away from
that one as well as from the package's CI fixture. The axis-by-axis distances are
in each problem spec's branch_distance_from_graded_domain section; what this
module does is MEASURE the quantities those sections assert, so the distance is
evidenced rather than claimed.

Both problems share this module because they share the host (QuSpin, same version
stamp, same operator conventions) while sharing nothing else: QUSPIN-02 is an open
chain with a diagonal drift driven by a control field and differentiated with
respect to P control amplitudes; QUSPIN-03 is an open transverse-field Ising chain
differentiated with respect to one scalar field. They are kept in one file so that
the convention probes -- the Pauli-versus-spin-half check in particular -- are
written once and measured on each problem's own basis.

WHAT LIVES HERE AND WHAT DOES NOT

Everything the HOST owns: operator matrices, host value functions, the benchmark's
own analytic arm (QUSPIN-02's exact GRAPE gradient), the independent reference
(QUSPIN-03's Richardson extrapolation), and the probes each gate takes its window
from. Nothing here imports a candidate AD package, and nothing here imports jax.
"""

from __future__ import annotations

import numpy as np
import scipy.linalg as sla

# ===========================================================================
# Shared host plumbing
# ===========================================================================

_QUSPIN_CHECKS = dict(check_symm=False, check_pcon=False, check_herm=False)


def _operator(coupling_lists, basis, dtype):
    from quspin.operators import hamiltonian
    return hamiltonian(coupling_lists, [], basis=basis, dtype=dtype,
                       **_QUSPIN_CHECKS).toarray()


def single_site_probe(basis, dtype) -> dict:
    """The operator convention, measured on the basis handed in.

    Pauli gives diag(+1,-1) for sigma^z and offdiag(1,1) for sigma^x; the
    S = sigma/2 convention halves both. The distinction is invisible in every
    downstream gate and moves the critical point, so both problems measure it on
    their OWN basis rather than inheriting ADBC-QUSPIN-01's measurement.
    """
    sz = _operator([["z", [[1.0, 0]]]], basis, dtype)
    sx = _operator([["x", [[1.0, 0]]]], basis, dtype)
    return {
        "sz_site0_diagonal_unique_values": sorted(
            set(np.round(np.real(sz.diagonal()), 12).tolist())),
        "sx_site0_unique_nonzero_abs": sorted(
            set(np.round(np.abs(sx[np.abs(sx) > 0]), 12).tolist())),
        "expected_under_pauli": {"sz_diagonal": [-1.0, 1.0], "sx_nonzero_abs": [1.0]},
        "expected_under_spin_half": {"sz_diagonal": [-0.5, 0.5], "sx_nonzero_abs": [0.5]},
    }


def spectrum_degeneracy(matrix, tolerance: float = 1e-12) -> dict:
    """Exact and near degeneracy of a Hermitian matrix's spectrum.

    `n_bitwise_equal_adjacent_pairs` is the one that matters for a reverse-mode
    eigendecomposition rule: 1/(lambda_i - lambda_j) is an infinity only when the
    two values come back BITWISE equal, and whether they do is a property of the
    LAPACK path and of whether the matrix entries are exactly representable --
    not something that can be inferred from the physics.
    """
    w = np.asarray(sla.eigvalsh(matrix), dtype=np.float64)
    gaps = np.diff(w)
    return {
        "n_levels": int(w.size),
        "min_adjacent_gap": float(gaps.min()) if gaps.size else float("nan"),
        "n_bitwise_equal_adjacent_pairs": int((gaps == 0.0).sum()),
        "n_adjacent_pairs_below_tolerance": int((gaps < tolerance).sum()),
        "degeneracy_tolerance": tolerance,
        "spectral_extremes": [float(w[0]), float(w[-1])],
    }


def richardson_derivative(fun, x0, base=1e-2, levels=6, ratio=2.0) -> dict:
    """Central differences on a geometric step ladder, Richardson-extrapolated.

    ADBC-QUSPIN-03 has NO analytic arm, so its gate needs a reference it can build
    on the spot. The central difference's error is an even function of the step, so
    a Neville table on the squared step kills two orders per level. The reference is
    assembled ENTIRELY from host value evaluations -- nothing from the candidate
    enters -- and the disagreement between the last two diagonal entries is its own
    convergence band, which the gate is required to sit outside of.

    Measured on this problem (probe, not a window): the band comes out at 4e-16 to
    5e-15 where the best single-step central difference manages only 7e-9 to 3e-7.
    """
    steps = [base / ratio ** k for k in range(levels)]
    table = [[(fun(x0 + s) - fun(x0 - s)) / (2.0 * s) for s in steps]]
    for m in range(1, levels):
        prev = table[-1]
        factor = ratio ** (2 * m)
        table.append([(factor * prev[k + 1] - prev[k]) / (factor - 1.0)
                      for k in range(len(prev) - 1)])
    diagonal = [row[-1] for row in table]
    return {
        "value": float(diagonal[-1]),
        "convergence_band": float(abs(diagonal[-1] - diagonal[-2])),
        "diagonal": [float(v) for v in diagonal],
        "plain_central_differences": [float(v) for v in table[0]],
        "steps": [float(s) for s in steps],
        "meaning": ("Richardson extrapolation of host-only central differences; the "
                    "band is the last two diagonal entries' disagreement and is the "
                    "reference's own convergence estimate, not an external check"),
    }


# ===========================================================================
# ADBC-QUSPIN-02 -- pulse shaping, one gradient component per time slice
# ===========================================================================

Q2_L = 5                 # sites; Ns = 32
Q2_J = 1.0               # Ising coupling, energy unit
Q2_G = 0.35              # longitudinal field in the drift
Q2_T = 6.0               # total evolution time, units of 1/J
Q2_P = 32                # time slices at the graded point
Q2_P_SWEEP = (4, 8, 16, 32, 64, 128, 256)
Q2_SCALING_SIZES = (5, 6)
Q2_DTYPE = np.complex128
Q2_KRYLOV_TOL = 1e-15    # pinned; see spec section 4

#: quspin-ad's CI fixture for `evolve_schrodinger`, for the distance table.
#: Stated so the snapshot can carry the comparison; nothing here uses the package.
Q2_GRADED_FIXTURE = {
    "source": "quspin-ad:entries/evolve_schrodinger",
    "L": 4,
    "ns": 16,
    "differentiated_wrt": "the INITIAL STATE (psi), per the entry's own docstring",
    "composition_depth": 1,
    "spectrum": "generic (non-degenerate)",
}

_Q2_CACHE: dict = {}


def q2_build(L: int = Q2_L) -> dict:
    """Build (once, per L) and cache ADBC-QUSPIN-02's host configuration.

    Cached because the fair contract's same-model clause is about bitwise identity:
    two separately built copies of the drift would agree to the last bit, but
    relying on that would make the clause an assumption instead of a construction.
    """
    if L in _Q2_CACHE:
        return _Q2_CACHE[L]

    from quspin.basis import spin_basis_1d
    basis = spin_basis_1d(L)
    ns = int(basis.Ns)

    zz = [[1.0, i, i + 1] for i in range(L - 1)]          # open chain
    z = [[1.0, i] for i in range(L)]
    x = [[1.0, i] for i in range(L)]
    m_zz = _operator([["zz", zz]], basis, Q2_DTYPE)
    m_z = _operator([["z", z]], basis, Q2_DTYPE)
    m_x = _operator([["x", x]], basis, Q2_DTYPE)

    h0 = -Q2_J * m_zz - Q2_G * m_z
    hc = m_x

    # Basis labels are MEASURED, not inferred from the descending-order convention:
    # gate G0(iv) grades the measurement, because an off-by-one here would silently
    # make the transfer problem a different one while every other gate still passed.
    states = np.asarray(basis.states)
    init_index = int(np.argmax(states))                   # all spins up  -> integer Ns-1
    target_index = int(np.argmin(states))                 # all spins down -> integer 0
    init = np.zeros(ns, dtype=Q2_DTYPE); init[init_index] = 1.0
    target = np.zeros(ns, dtype=Q2_DTYPE); target[target_index] = 1.0

    entry = {
        "basis": basis, "ns": ns, "L": L,
        "h0": h0, "hc": hc, "m_zz": m_zz, "m_z": m_z, "m_x": m_x,
        "init": init, "target": target,
        "basis_labels": {"init_index": init_index,
                         "init_integer": int(states[init_index]),
                         "target_index": target_index,
                         "target_integer": int(states[target_index]),
                         "expected_init_integer": ns - 1,
                         "expected_target_integer": 0},
        "drift_max_offdiagonal_abs": float(np.abs(h0 - np.diag(h0.diagonal())).max()),
        "drift_distinct_diagonal_values": len(
            set(np.round(np.real(h0.diagonal()), 10).tolist())),
        "config": {
            "L": L, "ns": ns, "J": Q2_J, "g": Q2_G, "T": Q2_T,
            "boundary": "open",
            "hamiltonian": ("H_p = H0 + u_p*Hc, H0 = -J*sum_i sz_i sz_{i+1} - g*sum_i sz_i, "
                            "Hc = sum_i sx_i; U_p = expm(-i*dt*H_p), dt = T/P"),
            "objective": "Phi(u) = 1 - |<target| U_P ... U_1 |init>|^2   (INFIDELITY)",
            "operator_convention": "Pauli (spin_basis_1d default pauli=1), verified by gate G0(ii)",
            "matrix_dtype": str(np.dtype(Q2_DTYPE)),
            "differentiation_variable": "the control vector u, P components",
            "units": {"energy": "units of J (J == 1)", "time": "units of 1/J"},
            "model_note": ("a finite-size instance of a GRAPE-class pulse-shaping task; "
                           "an adaptation, not a reproduction of any published calculation"),
        },
    }
    _Q2_CACHE[L] = entry
    return entry


def q2_hamiltonian(f: dict, u_p: float) -> np.ndarray:
    """H_p = H0 + u_p*Hc, assembled from the cached operators. Every arm stands on this."""
    return f["h0"] + float(u_p) * f["hc"]


# -- frozen control points (spec section 4.1) -------------------------------


def q2_control_pi(P: int) -> np.ndarray:
    """`u_pi`: the constant pi-pulse. No optimiser, defined for every P."""
    return np.full(P, np.pi / (2.0 * Q2_T), dtype=np.float64)


def q2_control_modulated(P: int) -> np.ndarray:
    """`u_mod`: a deterministic modulated pi-pulse. THE SCALING SWEEP USES THIS.

    Defined for every P by a closed form, so the scaling curve is not measuring an
    optimiser's path length in disguise.
    """
    p = np.arange(P, dtype=np.float64)
    return (np.pi / (2.0 * Q2_T)) * (1.0 + np.sin(2.0 * np.pi * (p + 0.5) / P))


def q2_control_grape(f: dict, P: int, iterations: int = 10,
                     fd_step: float = 1e-5) -> dict:
    """`u_grape`: L-BFGS-B from `u_pi`, driven by ARM B's finite differences.

    THE ARM THAT DRIVES THIS IS NOT ONE OF THE TWO BEING COMPARED, deliberately.
    Gate G1 compares arm A against arm C; generating the point with arm C would
    give a reader a reason to suspect circularity even though the gate evaluates
    all arms at one identical frozen vector. Arm B is independent of both.

    `fd_step` is a RULE FOR CHOOSING A POINT IN PARAMETER SPACE, not a measurement:
    no gate depends on where this lands, so the charter's ban on unmeasured
    constants entering a claim is not engaged. Spec section 4.1 says so explicitly.
    """
    from scipy.optimize import minimize
    dt = Q2_T / P
    x0 = q2_control_pi(P)

    def value(u):
        return q2_infidelity_host(f, u, dt)

    def jac(u):
        out = np.zeros(u.size)
        for i in range(u.size):
            up, um = u.copy(), u.copy()
            up[i] += fd_step
            um[i] -= fd_step
            out[i] = (value(up) - value(um)) / (2.0 * fd_step)
        return out

    res = minimize(value, x0, jac=jac, method="L-BFGS-B",
                   options={"maxiter": iterations, "ftol": 0.0, "gtol": 0.0})
    return {"u": np.asarray(res.x, dtype=np.float64),
            "generated_by": ("L-BFGS-B from u_pi, jac = arm-B central differences at "
                             "step %g, exactly %d iterations" % (fd_step, iterations)),
            "iterations_requested": iterations,
            "fd_step_used_for_generation": fd_step,
            "infidelity_at_point": float(value(res.x))}


def q2_control_degenerate(u_grape: np.ndarray) -> np.ndarray:
    """`u_deg`: `u_grape` with the middle slice set EXACTLY to zero.

    At u_p = 0 the slice Hamiltonian is H0, which is diagonal, so its spectrum
    carries exact degeneracies and arm C's spectral formula meets its 0/0 confluent
    branch. Gate G2 grades that branch; arm A never diagonalises and is expected
    not to notice, which is the asymmetry the problem is built to record.
    """
    u = np.asarray(u_grape, dtype=np.float64).copy()
    u[len(u) // 2] = 0.0
    return u


def q2_frozen_controls(f: dict, P: int = Q2_P) -> dict:
    """All four graded control points, with their provenance."""
    grape = q2_control_grape(f, P)
    return {
        "u_pi": {"u": q2_control_pi(P), "generated_by": "constant pi-pulse, closed form"},
        "u_mod": {"u": q2_control_modulated(P),
                  "generated_by": "modulated pi-pulse, closed form; also the scaling control"},
        "u_grape": grape,
        "u_deg": {"u": q2_control_degenerate(grape["u"]),
                  "generated_by": "u_grape with slice floor(P/2) set exactly to 0.0"},
    }


# -- host value functions (arm B input) -------------------------------------


def q2_propagators(f: dict, u, dt: float):
    """Forward states and per-slice propagators by dense matrix exponential.

    Used by arm C and by the trajectory-norm probe. NOT the arm-B value function:
    that one goes through the host's own Krylov propagator, per spec section 4.
    """
    psis = [f["init"]]
    ops = []
    for u_p in np.asarray(u, dtype=np.float64):
        U = sla.expm(-1j * dt * q2_hamiltonian(f, u_p))
        ops.append(U)
        psis.append(U @ psis[-1])
    return psis, ops


def q2_infidelity_host(f: dict, u, dt: float, tol: float = Q2_KRYLOV_TOL) -> float:
    """THE HOST VALUE FUNCTION. Arm B differentiates this, and only this.

    Routed through `quspin.tools.evolution.ExpmMultiplyParallel` rather than through
    the ODE integrator, because the package has measured the two host propagators'
    noise floors three decades apart (2.86e-16 against 1.23e-13) and the candidate
    draft's own risk entry says the tolerance must not differ across arms. Pinning
    the tolerance on the sharper of the two takes the solver tolerance OUT of the
    fair contract rather than trying to match it across arms.

    The compiled kernel lives in `parallel_sparse_tools`, not in the `quspin`
    distribution, which is why the snapshot stamps all three distributions.
    """
    import scipy.sparse as sp
    from quspin.tools.evolution import ExpmMultiplyParallel

    psi = np.ascontiguousarray(f["init"].copy())
    for u_p in np.asarray(u, dtype=np.float64):
        operator = ExpmMultiplyParallel(sp.csr_matrix(q2_hamiltonian(f, u_p)),
                                        a=-1j * dt, dtype=Q2_DTYPE)
        # `dot` writes into its argument; a fresh contiguous copy per slice is what
        # keeps a finite-difference sweep from differencing an already-overwritten
        # vector. The package records the same hazard on this host callable.
        operator.dot(psi, overwrite_v=True, tol=tol)
    return 1.0 - float(np.abs(np.vdot(f["target"], psi)) ** 2)


def q2_infidelity_host_ode(f: dict, u, dt: float,
                           atol: float = 1e-13, rtol: float = 1e-13) -> float:
    """The host's OTHER propagator, for the descriptive cross-check D3 only.

    Never an arm: its tolerance is a real control, and admitting it would put a
    solver tolerance inside the fair contract. Value-level comparison only.
    """
    from quspin.operators import hamiltonian
    psi = f["init"].copy()
    for u_p in np.asarray(u, dtype=np.float64):
        hq = hamiltonian([q2_hamiltonian(f, u_p)], [], dtype=Q2_DTYPE, **_QUSPIN_CHECKS)
        psi = hq.evolve(psi, 0.0, dt, atol=atol, rtol=rtol)
    return 1.0 - float(np.abs(np.vdot(f["target"], psi)) ** 2)


def q2_infidelity_dense(f: dict, u, dt: float) -> float:
    """Dense-expm infidelity. Arm C's own value, and the D3 third point of comparison."""
    psis, _ = q2_propagators(f, u, dt)
    return 1.0 - float(np.abs(np.vdot(f["target"], psis[-1])) ** 2)


# -- arm C: the hand-derived GRAPE gradient, with the EXACT dU/du -----------


def q2_dexpm_du(h_p: np.ndarray, h_c: np.ndarray, dt: float,
                form: str = "half_angle",
                confluence_tolerance: float = 1e-10) -> np.ndarray:
    """EXACT d/du of expm(-i*dt*(H0 + u*Hc)), evaluated at H_p = H0 + u*Hc.

    In the eigenbasis of H_p,

        [V^dag (dU/du) V]_mn = -i (V^dag Hc V)_mn * phi(w_m, w_n)

    and phi can be written two algebraically identical ways:

      `divided_difference`   phi = (e^{-i a dt} - e^{-i b dt}) / (-i (a - b))
                             with the removable singularity phi(a,a) = dt e^{-i a dt}
                             patched in by hand at |a - b| < tolerance;

      `half_angle`           with s = (a+b)/2 and d = (a-b)/2,
                             phi = dt * e^{-i s dt} * sinc(d*dt),   sinc(x) = sin(x)/x
                             which is the SAME function with no cancellation and no
                             branch: sinc is analytic at 0.

    THE DIFFERENCE BETWEEN THE TWO IS MEASURED, NOT ASSUMED, AND IT IS LARGE.
    Control point `u_grape` has a smallest slice-spectrum gap of 6.5e-10 (measured);
    there the divided difference subtracts two nearly equal complex exponentials and
    loses about six digits, which showed up as a 1.4e-10 RELATIVE disagreement with
    arm A. The half-angle form removes it. The default is therefore `half_angle`, and
    `divided_difference` is kept because reproducing its loss is a descriptive record
    (D5): it is what a careful hand implementation of the published formula looks
    like, and its accuracy near degeneracy is part of what AD is being compared to.

    THE CONFLUENT POINT IS A GRADED POINT, NOT AN EDGE CASE. Control point `u_deg`
    puts one slice at u = 0, where H_p is the diagonal drift and its spectrum is
    exactly degenerate (measured: 18 bitwise-equal adjacent pairs at L=5, P=32). The
    divided-difference form needs an explicit patch there; the half-angle form needs
    nothing. Arm A needs neither, because the dense matrix exponential goes through
    Pade and scaling-and-squaring and never forms an eigendecomposition at all --
    that asymmetry is what gate G2 records.
    """
    w, V = np.linalg.eigh(h_p)
    a = V.conj().T @ h_c @ V

    if form == "half_angle":
        s = 0.5 * (w[:, None] + w[None, :])
        d = 0.5 * (w[:, None] - w[None, :])
        # np.sinc is sin(pi x)/(pi x), so the argument is divided by pi to get
        # sin(x)/x. It is analytic at 0, which is the whole point of this form.
        phi = dt * np.exp(-1j * s * dt) * np.sinc(d * dt / np.pi)
    elif form == "divided_difference":
        e = np.exp(-1j * w * dt)
        dw = w[:, None] - w[None, :]
        with np.errstate(invalid="ignore", divide="ignore"):
            phi = (e[:, None] - e[None, :]) / (-1j * dw)
        confluent = np.abs(dw) < confluence_tolerance
        phi = np.where(confluent, (dt * e)[:, None] * np.ones_like(phi), phi)
    else:
        raise ValueError("unknown form %r; expected 'half_angle' or 'divided_difference'"
                         % (form,))

    return V @ (-1j * a * phi) @ V.conj().T


def q2_grad_exact(f: dict, u, dt: float, form: str = "half_angle") -> np.ndarray:
    """ARM C. The hand-derived GRAPE gradient, exact rather than first order.

    Forward states psi_p, backward co-states chi_p, and one operator sandwich per
    slice -- the structure Khaneja 2005 derives -- with the exact matrix-exponential
    derivative substituted for the paper's small-dt approximation. Cost is O(P) in
    propagators, the same order as arm A, which is the point of gate G3: the
    hand-derived gradient is not asymptotically worse than AD, it is merely
    something a person had to derive, and then had to get numerically right.
    """
    u = np.asarray(u, dtype=np.float64)
    P = u.size
    psis, ops = q2_propagators(f, u, dt)
    c = np.vdot(f["target"], psis[-1])

    chis = [None] * (P + 1)
    chis[P] = f["target"]
    for p in range(P - 1, -1, -1):
        chis[p] = ops[p].conj().T @ chis[p + 1]

    out = np.zeros(P, dtype=np.float64)
    for p in range(P):
        d_u = q2_dexpm_du(q2_hamiltonian(f, u[p]), f["hc"], dt, form=form)
        out[p] = -2.0 * np.real(np.conj(c) * np.vdot(chis[p + 1], d_u @ psis[p]))
    return out


def q2_grad_grape_first_order(f: dict, u, dt: float) -> np.ndarray:
    """D2. The TEXTBOOK first-order GRAPE gradient: dU_p/du_p ~ -i*dt*Hc*U_p.

    Descriptive, never an arm. This is the formula as it is usually written down,
    and measuring how far it is from the exact one is this problem's quantitative
    answer to "what does AD replace": not an exact derivation, an approximate one.
    """
    u = np.asarray(u, dtype=np.float64)
    P = u.size
    psis, ops = q2_propagators(f, u, dt)
    c = np.vdot(f["target"], psis[-1])

    chis = [None] * (P + 1)
    chis[P] = f["target"]
    for p in range(P - 1, -1, -1):
        chis[p] = ops[p].conj().T @ chis[p + 1]

    out = np.zeros(P, dtype=np.float64)
    for p in range(P):
        amplitude = np.vdot(chis[p + 1], (-1j * dt) * (f["hc"] @ psis[p + 1]))
        out[p] = -2.0 * np.real(np.conj(c) * amplitude)
    return out


# -- QUSPIN-02 probes the gates take their windows from ---------------------


def q2_trajectory_probe(f: dict, u, dt: float) -> dict:
    """Gate G0(iii): norm conservation along the whole trajectory, and Phi in [0,1]."""
    psis, _ = q2_propagators(f, u, dt)
    norms = [float(np.linalg.norm(p)) for p in psis]
    phi = 1.0 - float(np.abs(np.vdot(f["target"], psis[-1])) ** 2)
    return {
        "n_states": len(norms),
        "max_norm_deviation_from_one": float(max(abs(n - 1.0) for n in norms)),
        "infidelity": phi,
        "infidelity_in_unit_interval": bool(0.0 <= phi <= 1.0),
        "fidelity": 1.0 - phi,
        "final_participation_ratio": float(
            1.0 / np.sum(np.abs(psis[-1]) ** 4)),
    }


def q2_propagators_eigen(f: dict, u, dt: float):
    """The SAME propagator chain by a different route: V exp(-i dt w) V^dag.

    Mathematically identical to `q2_propagators`, numerically independent of it --
    Pade with scaling-and-squaring on one side, an eigendecomposition on the other.
    Both are host-side (scipy/numpy); no candidate and no AD framework is involved.
    """
    psis = [f["init"]]
    ops = []
    for u_p in np.asarray(u, dtype=np.float64):
        w, V = np.linalg.eigh(q2_hamiltonian(f, u_p))
        U = (V * np.exp(-1j * dt * w)) @ V.conj().T
        ops.append(U)
        psis.append(U @ psis[-1])
    return psis, ops


def q2_chain_conditioning(f: dict, u, dt: float) -> dict:
    """How well-conditioned is the P-slice chain? THE G1 WINDOW COMES FROM HERE.

    Two arms that implement the same mathematics with different numerics cannot
    agree better than the chain lets them, and this measures that limit WITHOUT
    reference to either arm: the same trajectory is propagated by dense Pade and by
    an eigendecomposition, both host-side, and the divergence is tracked along it.

    Measured at the graded point (probe): a single slice's two propagators differ by
    4.6e-16, but by slice 31 the states differ by 6.9e-12 -- the chain amplifies a
    last-bit difference by about four orders of magnitude. The gradient disagreement
    between two independent implementations is the same order, so a G1 window set
    tighter than this would be grading floating-point weather rather than the
    derivative rule. Reporting the amplification next to the window is what keeps
    that from being an excuse.
    """
    psis_a, ops_a = q2_propagators(f, u, dt)
    psis_b, ops_b = q2_propagators_eigen(f, u, dt)
    per_slice_operator = [float(np.abs(a - b).max()) for a, b in zip(ops_a, ops_b)]
    along_trajectory = [float(np.abs(a - b).max()) for a, b in zip(psis_a, psis_b)]
    grad_a = q2_grad_exact(f, u, dt)
    grad_b = _q2_grad_exact_on(f, u, dt, psis_b, ops_b)
    scale = float(np.abs(grad_a).max())
    return {
        "max_single_slice_operator_difference": float(max(per_slice_operator)),
        "final_state_difference": along_trajectory[-1],
        "max_state_difference_along_trajectory": float(max(along_trajectory)),
        "amplification_factor": (along_trajectory[-1] / max(per_slice_operator)
                                 if max(per_slice_operator) > 0 else float("nan")),
        "state_difference_along_trajectory": along_trajectory,
        "analytic_gradient_difference_between_routes": float(np.abs(grad_a - grad_b).max()),
        "analytic_gradient_relative_difference": (
            float(np.abs(grad_a - grad_b).max() / scale) if scale > 0 else float("nan")),
        "meaning": ("the implementation-independence floor of this problem, measured with "
                    "two host-side propagator routes and no candidate involved; the G1 "
                    "window is declared against it"),
    }


def _q2_grad_exact_on(f: dict, u, dt: float, psis, ops) -> np.ndarray:
    """Arm C's sandwich evaluated on a trajectory supplied by the caller."""
    u = np.asarray(u, dtype=np.float64)
    P = u.size
    c = np.vdot(f["target"], psis[-1])
    chis = [None] * (P + 1)
    chis[P] = f["target"]
    for p in range(P - 1, -1, -1):
        chis[p] = ops[p].conj().T @ chis[p + 1]
    out = np.zeros(P, dtype=np.float64)
    for p in range(P):
        d_u = q2_dexpm_du(q2_hamiltonian(f, u[p]), f["hc"], dt)
        out[p] = -2.0 * np.real(np.conj(c) * np.vdot(chis[p + 1], d_u @ psis[p]))
    return out


def q2_slice_degeneracy(f: dict, u, dt: float) -> dict:
    """Per-slice spectral degeneracy: how close arm C's divided difference comes to 0/0."""
    rows = []
    for p, u_p in enumerate(np.asarray(u, dtype=np.float64)):
        rows.append(dict(spectrum_degeneracy(q2_hamiltonian(f, u_p)),
                         slice_index=p, u_p=float(u_p)))
    return {
        "per_slice": rows,
        "min_gap_over_slices": min(r["min_adjacent_gap"] for r in rows),
        "max_bitwise_equal_pairs": max(r["n_bitwise_equal_adjacent_pairs"] for r in rows),
        "n_slices_with_exact_degeneracy": sum(
            1 for r in rows if r["n_bitwise_equal_adjacent_pairs"] > 0),
    }


# ===========================================================================
# ADBC-QUSPIN-03 -- entanglement entropy derivative, no closed form
# ===========================================================================

Q3_L = 10                # graded chain length; Ns = 1024
Q3_J = 1.0
Q3_DTYPE = np.float64    # the TFIM here is real symmetric; see spec section 3
Q3_H_SWEEP = (0.5, 0.7, 0.9, 1.0, 1.1, 1.3, 1.6, 2.0)     # h = 1.0 is deliberate
Q3_TREND_SIZES = (6, 8, 10, 12)
Q3_EPS = 1e-12           # the candidate entry's mask threshold; spec section 3.2
Q3_EPS_LADDER = (1e-16, 1e-14, 1e-12, 1e-10, 1e-8, 1e-6)

#: quspin-ad's declared safe point for the `ent_entropy` entry, for the distance
#: table: the entry's own scored state has this smallest Schmidt eigenvalue.
Q3_GRADED_FIXTURE = {
    "source": "quspin-ad:entries/ent_entropy + entries/groundstate_projector",
    "L": 4,
    "ns": 16,
    "boundary": "periodic",
    "min_schmidt_eigenvalue_at_scored_point": 0.0285,
    "mask_threshold": Q3_EPS,
    "entry_claim": ("twenty-six orders of magnitude above the mask threshold, so the "
                    "mask does not fire there and the gradient is the true one"),
    "composition": "the two entries are graded SEPARATELY, never composed",
}

_Q3_CACHE: dict = {}


def q3_build(L: int = Q3_L) -> dict:
    """Build (once, per L) and cache ADBC-QUSPIN-03's host configuration."""
    if L in _Q3_CACHE:
        return _Q3_CACHE[L]

    from quspin.basis import spin_basis_1d
    basis = spin_basis_1d(L)
    ns = int(basis.Ns)

    zz = [[1.0, i, i + 1] for i in range(L - 1)]          # open chain: ONE cut
    x = [[1.0, i] for i in range(L)]
    m_zz = _operator([["zz", zz]], basis, Q3_DTYPE)
    m_x = _operator([["x", x]], basis, Q3_DTYPE)

    l_a = L // 2
    entry = {
        "basis": basis, "ns": ns, "L": L, "LA": l_a,
        "dA": 2 ** l_a, "dB": 2 ** (L - l_a),
        "m_zz": m_zz, "m_x": m_x,
        "operators": np.stack([m_zz, m_x]),               # (n_ops, Ns, Ns), arm-A input
        "n_bonds": len(zz),
        "config": {
            "L": L, "ns": ns, "J": Q3_J, "LA": l_a, "dA": 2 ** l_a,
            "boundary": "open",
            "hamiltonian": "H(h) = -J*sum_i sz_i sz_{i+1} - h*sum_i sx_i",
            "subsystem": "left half, sites 0..LA-1",
            "quantity": "S_A(h) = -sum_i p_i ln p_i, truncated at eps",
            "normalisation": "NOT divided by the site count (QuSpin density=False)",
            "logarithm": "natural",
            "truncation_eps": Q3_EPS,
            "operator_convention": "Pauli (spin_basis_1d default pauli=1), verified by gate G0(iv)",
            "matrix_dtype": str(np.dtype(Q3_DTYPE)),
            "differentiation_variable": "scalar h",
            "units": {"energy": "units of J (J == 1)", "dS/dh": "1/J"},
            "model_note": ("a finite-size instance of a textbook model; an adaptation, "
                           "not a reproduction of any published calculation"),
        },
    }
    _Q3_CACHE[L] = entry
    return entry


#: The affine coupling map the capability differentiates through:
#: theta(h) = OFFSETS + SLOPES*h = (-J, -h), giving H(h) = -J*M0 - h*M1.
Q3_OFFSETS = np.array([-Q3_J, 0.0], dtype=np.float64)
Q3_SLOPES = np.array([0.0, -1.0], dtype=np.float64)


def q3_hamiltonian(f: dict, h: float) -> np.ndarray:
    """H(h) assembled from the cached operators. Every arm stands on this."""
    theta = Q3_OFFSETS + Q3_SLOPES * float(h)
    return theta[0] * f["m_zz"] + theta[1] * f["m_x"]


def q3_host_ground_state(f: dict, h: float):
    w, v = sla.eigh(q3_hamiltonian(f, h))
    return np.asarray(w, dtype=np.float64), np.asarray(v[:, 0])


def q3_host_rdm(f: dict, h: float) -> np.ndarray:
    """rho_A from the HOST: QuSpin's own `partial_trace` of the host ground state."""
    _, psi = q3_host_ground_state(f, h)
    return np.asarray(f["basis"].partial_trace(psi, sub_sys_A=range(f["LA"])))


def q3_host_entropy_truncated(f: dict, h: float, eps: float = Q3_EPS) -> float:
    """THE HOST VALUE FUNCTION for arm B and for the Richardson reference.

    Applies the SAME truncation the candidate entry applies, because spec section
    3.2 makes the threshold part of the product definition rather than an
    implementation detail: the Schmidt spectrum here has 22 to 26 of its 32
    eigenvalues below 1e-12 and the smallest is NEGATIVE at about -5e-17, so a
    reference that summed them all would be computing a different quantity, not a
    more accurate version of the same one.

    Nothing on this path touches the candidate: host eigh, QuSpin partial_trace,
    numpy eigvalsh, truncated Shannon sum. Matching the definition is not the same
    as grading against oneself, and gate G3 measures whether the threshold is doing
    any work at all.
    """
    p = np.linalg.eigvalsh(q3_host_rdm(f, h))
    kept = p[p > eps]
    return float(-np.sum(kept * np.log(kept)))


def q3_host_entropy_quspin(f: dict, h: float) -> float:
    """QuSpin's own untruncated `ent_entropy`, density=False. Descriptive (D2)."""
    _, psi = q3_host_ground_state(f, h)
    return float(f["basis"].ent_entropy(psi, sub_sys_A=range(f["LA"]),
                                        density=False)["Sent_A"])


def q3_reference_derivative(f: dict, h: float, eps: float = Q3_EPS) -> dict:
    """ARM B+. The independent reference gate G1 grades against."""
    return richardson_derivative(lambda x: q3_host_entropy_truncated(f, x, eps), h)


# -- QUSPIN-03 probes the gates take their windows from ---------------------


def q3_convention_probe(f: dict, h: float = 1.0) -> dict:
    """Gate G0(ii): the three conventions, measured on THIS configuration.

    Each is one keyword away from a plausible alternative, and each is invisible
    downstream: `density=True` is QuSpin's DEFAULT and divides by the subsystem
    site count; the logarithm could be base 2; and the subsystem index order can be
    reversed on both axes, which leaves eigenvalues, trace and entropy all correct.
    The package's `partial_trace_rdm` entry measured that last one giving a maximum
    element-wise error of 0.217 with every invariant agreeing, which is why the
    matrix is compared here and not only its spectrum.
    """
    _, psi = q3_host_ground_state(f, h)
    dens = float(f["basis"].ent_entropy(psi, sub_sys_A=range(f["LA"]),
                                        density=True)["Sent_A"])
    undiv = float(f["basis"].ent_entropy(psi, sub_sys_A=range(f["LA"]),
                                         density=False)["Sent_A"])
    rho = q3_host_rdm(f, h)
    p = np.linalg.eigvalsh(rho)
    kept = p[p > 0.0]
    natural = float(-np.sum(kept * np.log(kept)))
    base2 = float(-np.sum(kept * np.log2(kept)))
    return {
        "h": float(h),
        "density_true": dens,
        "density_false": undiv,
        "density_ratio": undiv / dens if dens else float("nan"),
        "expected_density_ratio": float(f["LA"]),
        "shannon_natural_log": natural,
        "deviation_natural_vs_density_false": abs(natural - undiv),
        "shannon_log2": base2,
        "log_base_verdict": ("natural" if abs(natural - undiv) < abs(base2 - undiv)
                             else "base2"),
        "entropy_upper_bound_ln_dA": float(np.log(f["dA"])),
    }


def q3_rdm_invariants(f: dict, h: float, eps: float = Q3_EPS) -> dict:
    """Gate G0(iii) and the Schmidt-degeneracy policy's measurements.

    The positive-semidefiniteness floor is measured rather than asserted: the
    smallest eigenvalue here is NEGATIVE floating-point noise around zero, so a
    gate written as "min eigenvalue >= 0" would read false on a correct
    computation. The spec declares the gate against a measured floor instead.
    """
    rho = q3_host_rdm(f, h)
    p = np.sort(np.linalg.eigvalsh(rho))
    gaps = np.diff(p)
    kept = p[p > eps]
    return {
        "h": float(h),
        "hermiticity_residual_max_abs": float(np.abs(rho - rho.conj().T).max()),
        "trace_deviation_from_one": float(abs(np.trace(rho).real - 1.0)),
        "min_eigenvalue": float(p.min()),
        "max_eigenvalue": float(p.max()),
        "n_eigenvalues": int(p.size),
        "n_below_truncation_eps": int((p <= eps).sum()),
        "min_kept_eigenvalue": float(kept.min()) if kept.size else float("nan"),
        "min_adjacent_gap": float(gaps.min()) if gaps.size else float("nan"),
        "n_bitwise_equal_adjacent_pairs": int((gaps == 0.0).sum()),
        "entropy_truncated": float(-np.sum(kept * np.log(kept))) if kept.size else 0.0,
        "entropy_upper_bound_ln_dA": float(np.log(f["dA"])),
    }


def q3_hamiltonian_degeneracy(f: dict, h: float) -> dict:
    """The OTHER eigendecomposition on the differentiated path. Gate G4(d) needs both."""
    return dict(spectrum_degeneracy(q3_hamiltonian(f, h)), h=float(h))


def q3_truncation_ladder(f: dict, h: float, ladder=Q3_EPS_LADDER) -> dict:
    """Gate G3: is the declared truncation doing any work?

    S and its derivative are recomputed host-side across decades of threshold. The
    gate looks only at the plateau the declared eps sits in; the wider ladder is
    reported so the plateau's width is visible rather than assumed.
    """
    rows = []
    for eps in ladder:
        reference = q3_reference_derivative(f, h, eps)
        rows.append({"eps": float(eps),
                     "entropy": q3_host_entropy_truncated(f, h, eps),
                     "d_entropy": reference["value"],
                     "convergence_band": reference["convergence_band"]})
    plateau = [r for r in rows if r["eps"] <= Q3_EPS]
    values = [r["d_entropy"] for r in plateau]
    return {
        "h": float(h),
        "ladder": rows,
        "declared_eps": Q3_EPS,
        "plateau_eps_values": [r["eps"] for r in plateau],
        "plateau_spread_d_entropy": float(max(values) - min(values)) if values else float("nan"),
        "meaning": ("the plateau spread is what gate G3 compares against the G1 window; "
                    "the looser rungs are reported so the plateau's extent is visible"),
    }
