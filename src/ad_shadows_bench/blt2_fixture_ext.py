"""Host side of ADBC-BLT2-02 and ADBC-BLT2-03: the transport half of BoltzTraP2.

SEPARATE FILE, NOT AN EDIT TO `blt2_fixture.py`. That module is the frozen host
configuration ADBC-BLT2-01 was graded on, and its snapshot pins its digest; adding
to it would move a file another problem's frozen record points at. This module
imports it (for the band ADBC-BLT2-03 stands on) and adds only what the two
transport problems need.

WHAT IS HERE, AND WHY THE TWO PROBLEMS SIT IN ONE FILE

They share the host chain -- `fermiintegrals` then `calc_Onsager_coefficients` --
and differ in what feeds it and in what is differentiated:

  ADBC-BLT2-02  a CONSTRUCTED single parabolic band with a constant relaxation
                time, so that the Fermi integrals collapse to closed form and the
                problem has an analytic oracle at every reduced Fermi level.
                Differentiation variable: the chemical potential.

  ADBC-BLT2-03  ADBC-BLT2-01's INTERPOLATED band, with an injected mean-free-path
                model. No closed form; the oracle is the injected parameter and
                three exact identities. Differentiation variable: the scattering
                model's parameters.

02 CONSTRUCTS ITS BAND AND 03 DOES NOT, AND THAT IS NOT AN INCONSISTENCY

02's gates resolve an effect of relative size (k_B T / (mu - E0))^2 and read a
Sommerfeld coefficient off it. A histogram-binned transport DOS carries binning
noise far above that, so 02 would be grading two numerical programs against each
other rather than against an identity. 03's oracle is an injected parameter and
its forward operator is bit-identical on both sides of the fit, so the binning
noise cancels exactly -- and 03 is therefore the one that should stand on a real
interpolated band. The two choices come from the same rule applied to two
different gates. Both problem specs say so in their section 2.

NOTHING IN THIS MODULE TOUCHES A CANDIDATE AD PACKAGE. The host arms and the
constructed-analytic arm live here; the shadow-AD arm reaches its package only
through `adapters/`, per charter section 3.

UNITS. Hartree atomic units throughout, except where the host converts: the host's
`uniform_tau` path returns sigma/tau in S/(m*s), not sigma, because
`calc_Onsager_coefficients` divides by `Siemens/(Meter*Second)`. Both problems
adopt the host's convention and freeze tau as a UNIT CHOICE rather than a
lifetime; the quantities they grade (mu*, the exponent) are invariant under a
constant rescaling of tau, which is measured rather than asserted.
"""

from __future__ import annotations

import numpy as np
import scipy.integrate as si
import scipy.optimize as so

from BoltzTraP2.fd import _FD_XMAX
from BoltzTraP2.units import (Angstrom, BOLTZMANN, Meter, Second, Siemens, Volt)

# ===========================================================================
# ADBC-BLT2-02 -- constructed single parabolic band, constant relaxation time
# ===========================================================================

# Configuration, frozen in docs/problems/adbc-blt2-02.md section 3.
P2_MSTAR = 0.35              # electron masses, INJECTED
P2_E0 = 0.30                 # Ha, band bottom
P2_TAU = 1.0                 # atomic units -- a UNIT CHOICE, not a lifetime
P2_A_LATTICE = 6.0           # angstrom, only used to fix the cell volume
P2_DOSWEIGHT = 2.0           # spin
P2_NPTS = 240001             # energy grid points
P2_GRID_PAD_KT = _FD_XMAX + 4.0
P2_GRID_PAD_HA = 0.001
P2_T_OPTIMUM = 300.0         # K, sub-configuration O
P2_ETA_DERIVATIVE = (0.5, 1.5, 4.0, 8.0)      # sub-configuration O gate points
P2_ETA_SEARCH = (-1.0, 8.0)                   # sub-configuration O search bracket
P2_ETA_START = 0.0                            # shared starting point, all routes
P2_ETA_TOL = 1e-12                            # shared stopping condition
P2_MAX_ITER = 100                             # shared iteration cap
P2_DELTA = 0.02              # Ha, sub-configuration D: mu - E0, held fixed
P2_ETA_LADDER = (30.0, 60.0, 120.0, 240.0, 480.0)      # D, graded rungs
P2_ETA_BOUNDARY = (5.0, 10.0, 20.0)                    # D, descriptive rungs
P2_TAU_SCALE = 1.0e3         # gate G6's rescaling factor
P2_S_EXPONENT = 1.5          # transport exponent s for a constant tau

P2_VUC = (P2_A_LATTICE * Angstrom) ** 3
#: dos(eps) = P2_DOS_PREFACTOR * sqrt(eps - E0), states per Ha per cell per spin.
P2_DOS_PREFACTOR = P2_VUC / (2.0 * np.pi ** 2) * (2.0 * P2_MSTAR) ** 1.5

_P2_GRIDS = {}


def p2_arrays(mu_max: float, T: float, tau: float = P2_TAU) -> dict:
    """The (epsilon, dos, sigma) triple the host chain consumes, built in closed form.

    The grid rule is part of the configuration, not a convenience: the host's Fermi
    integrals are a uniform-grid rectangle sum, so a different grid is a different
    model and the fair contract's "same model" clause would be violated by letting
    an arm pick its own. `mu_max` fixes the upper end once for a whole
    sub-configuration, so the grid does NOT move when mu is perturbed -- which is
    what makes the finite-difference arm differentiate one function rather than a
    family of them.
    """
    key = (round(float(mu_max), 15), round(float(T), 15), round(float(tau), 15))
    if key in _P2_GRIDS:
        return _P2_GRIDS[key]

    kBT = BOLTZMANN * float(T)
    lo = min(P2_E0, float(mu_max)) - P2_GRID_PAD_KT * kBT - P2_GRID_PAD_HA
    hi = float(mu_max) + P2_GRID_PAD_KT * kBT
    epsilon = np.linspace(lo, hi, P2_NPTS)

    above = np.maximum(epsilon - P2_E0, 0.0)
    dos = np.where(epsilon > P2_E0, P2_DOS_PREFACTOR * np.sqrt(above), 0.0)
    # Sigma_ij = (1/3) v^2 g tau delta_ij, with v^2 = 2(eps - E0)/m. The 1/3 is the
    # isotropic angular average of v_i v_j, and it is what makes the constructed
    # transport DOS agree with what BTPDOS would produce from a real mesh.
    diagonal = (1.0 / 3.0) * (2.0 * above / P2_MSTAR) * dos * float(tau)
    sigma = np.zeros((3, 3, epsilon.size), dtype=np.float64)
    for i in range(3):
        sigma[i, i] = diagonal

    out = {"epsilon": epsilon, "dos": dos, "sigma": sigma,
           "de": float(epsilon[1] - epsilon[0]), "T": float(T),
           "kBT": kBT, "tau": float(tau), "npts": int(epsilon.size),
           "grid_lo": float(lo), "grid_hi": float(hi),
           "de_over_kBT": float((epsilon[1] - epsilon[0]) / kBT)}
    _P2_GRIDS[key] = out
    return out


def p2_config_o(tau: float = P2_TAU) -> dict:
    """Sub-configuration O: one grid, T = 300 K, mu spanning the optimum region."""
    T = P2_T_OPTIMUM
    mu_max = P2_E0 + max(P2_ETA_SEARCH[1], max(P2_ETA_DERIVATIVE)) * BOLTZMANN * T
    return p2_arrays(mu_max, T, tau)


def p2_config_d(eta: float) -> dict:
    """Sub-configuration D, one rung: mu - E0 held at P2_DELTA, T set by eta."""
    T = P2_DELTA / (float(eta) * BOLTZMANN)
    return p2_arrays(P2_E0 + P2_DELTA, T)


def p2_mu_of_eta(eta, T) -> float:
    return P2_E0 + float(eta) * BOLTZMANN * float(T)


def p2_eta_of_mu(mu, T) -> float:
    return (float(mu) - P2_E0) / (BOLTZMANN * float(T))


def p2_host_transport(arrays: dict, mu: float) -> dict:
    """The host's OWN chain at one chemical potential. Arm B's value function.

    Both host calls, in the order and with the arguments the host documents. The
    conductivity's condition number comes back with it because
    `calc_Onsager_coefficients` reaches the Seebeck tensor through a Moore-Penrose
    pseudo-inverse whose derivative changes discontinuously with numerical rank --
    a property of THIS configuration, graded rather than assumed, exactly as the
    candidate package's own entry metadata insists.
    """
    import BoltzTraP2.bandlib as bl
    mur = np.array([float(mu)], dtype=np.float64)
    Tr = np.array([arrays["T"]], dtype=np.float64)
    N, L0, L1, L2, _ = bl.fermiintegrals(
        arrays["epsilon"], arrays["dos"], arrays["sigma"], mur, Tr,
        dosweight=P2_DOSWEIGHT)
    L11, seebeck, kappa, _ = bl.calc_Onsager_coefficients(L0, L1, L2, mur, Tr, P2_VUC)
    tensor = L11[0, 0]
    singular = np.linalg.svd(tensor, compute_uv=False)
    # A chemical potential far enough below the band bottom empties the whole Fermi
    # window, and then L11 is the zero tensor and its condition number is 0/0. That
    # is a real state of this model, not an error, and it is reachable: an
    # optimisation loop with a badly chosen step walks there. Reported as a typed
    # absence rather than a NaN, because a NaN in a frozen snapshot reads as a bug.
    degenerate = bool(singular.max() == 0.0)
    return {
        "sigma_xx": float(L11[0, 0, 0, 0]),
        "seebeck_xx": float(seebeck[0, 0, 0, 0]),
        "power_factor_xx": float(seebeck[0, 0, 0, 0] ** 2 * L11[0, 0, 0, 0]),
        "carriers": float(N[0, 0]),
        "L11_singular_values": singular.tolist(),
        "L11_condition_number": (
            None if degenerate or singular.min() == 0.0
            else float(singular.max() / singular.min())),
        "L11_condition_number_status": (
            "the whole Fermi window lies below the band bottom; L11 is exactly zero "
            "and its condition number is undefined" if degenerate else "defined"),
        "L11_numerical_rank": int(np.linalg.matrix_rank(tensor)),
    }


def p2_host_power_factor(arrays: dict, mu: float) -> float:
    """Scalar PF(mu) through the host chain. THIS is what arm B differentiates."""
    return p2_host_transport(arrays, mu)["power_factor_xx"]


# ---------------------------------------------------------------------------
# Arm C: the constructed-analytic closed form
# ---------------------------------------------------------------------------
#
# NOT the host's analytic derivative -- BoltzTraP2 ships none for this chain. This
# arm exists only because the band was constructed, and the problem spec names it
# "constructed analytic" rather than "host analytic" for that reason: a real
# interpolated band would not have it, so a speed or accuracy statement made
# against it does not transfer.


#: Worst relative quadrature error estimate SciPy reported across every Fermi
#: integral evaluated in this process. Arm C is an oracle, so the claim "its own
#: numerical error is far below the windows declared against it" has to be a
#: measurement carried in the snapshot rather than a remark. SciPy warns about
#: roundoff at the tolerances requested here; the warning is caught and turned into
#: this number instead of being printed and forgotten.
QUAD_DIAGNOSTICS = {"worst_relative_abserr": 0.0, "evaluations": 0}


def fermi_integral(j: float, eta: float) -> float:
    """F_j(eta) = int_0^inf x^j / (1 + exp(x - eta)) dx.

    Substituting x = u^2 turns the integrable x^(-1/2) singularity that F_{-1/2}
    carries at the origin into a bounded integrand, which is what lets one
    quadrature routine serve every order the closed form needs. Split at the point
    where the integrand's decay takes over so the tail is not sampled at the same
    density as the peak.
    """
    import warnings

    j = float(j)
    eta = float(eta)

    def integrand(u):
        return 2.0 * u ** (2.0 * j + 1.0) / (1.0 + np.exp(np.clip(u * u - eta, -700.0, 700.0)))

    split = np.sqrt(max(eta, 0.0) + 60.0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", si.IntegrationWarning)
        head, head_err = si.quad(integrand, 0.0, split, limit=500,
                                 epsabs=1e-15, epsrel=1e-14)
        tail, tail_err = si.quad(integrand, split, split + 40.0, limit=500,
                                 epsabs=1e-15, epsrel=1e-14)
    value = head + tail
    if value != 0.0:
        relative = (abs(head_err) + abs(tail_err)) / abs(value)
        QUAD_DIAGNOSTICS["worst_relative_abserr"] = max(
            QUAD_DIAGNOSTICS["worst_relative_abserr"], float(relative))
    QUAD_DIAGNOSTICS["evaluations"] += 1
    return value


def p2_bracket(eta: float, s: float = P2_S_EXPONENT) -> float:
    """B(eta) = ((s+1)/s) F_s/F_{s-1} - eta. The Seebeck coefficient is -(kB/Volt) B."""
    return (s + 1.0) / s * fermi_integral(s, eta) / fermi_integral(s - 1.0, eta) - float(eta)


def p2_bracket_derivative(eta: float, s: float = P2_S_EXPONENT) -> float:
    """dB/deta, using dF_j/deta = j F_{j-1}. Closed form, no differencing."""
    Fm = fermi_integral(s - 2.0, eta)
    F0 = fermi_integral(s - 1.0, eta)
    F1 = fermi_integral(s, eta)
    return (s + 1.0) / s * (s * F0 * F0 - F1 * (s - 1.0) * Fm) / (F0 * F0) - 1.0


def p2_seebeck_analytic(eta: float) -> float:
    """S(eta) in V/K. kB/Volt is k_B/e = 86.17 uV/K."""
    return -(BOLTZMANN / Volt) * p2_bracket(eta)


def p2_seebeck_mott(eta: float, T: float) -> float:
    """The Mott relation, S = -(pi^2/3) kB^2 T dln(Sigma)/dE at E = mu, in V/K.

    For the constructed band dln(Sigma)/dE = s/(mu - E0) exactly, so this reduces to
    -(kB/Volt) pi^2 s / (3 eta). It is the LEADING Sommerfeld term and the problem
    grades it only where that is what it is: on the degenerate ladder, never at the
    power-factor optimum, where the spec measures how wrong it is instead.
    """
    del T                       # eta already carries the temperature dependence
    return -(BOLTZMANN / Volt) * np.pi ** 2 * P2_S_EXPONENT / (3.0 * float(eta))


#: The closed-form second-order Sommerfeld coefficient of the Mott relation's
#: deviation: S_exact/S_Mott - 1 = -(11 pi^2 / 60)/eta^2 + O(eta^-4). A pure number
#: fixed by the Sommerfeld coefficients of F_{1/2} and F_{3/2}; NOT a measured
#: constant, which is why the spec is allowed to freeze it before measurement.
P2_MOTT_SECOND_ORDER_COEFFICIENT = 11.0 * np.pi ** 2 / 60.0


def p2_sigma_prefactor(T: float, tau: float = P2_TAU) -> float:
    """The eta-independent factor in sigma(eta), in the host's own output units."""
    kBT = BOLTZMANN * float(T)
    C = 2.0 * P2_DOS_PREFACTOR * float(tau) / (3.0 * P2_MSTAR)
    L0_prefactor = P2_DOSWEIGHT * C * P2_S_EXPONENT * kBT ** P2_S_EXPONENT
    return L0_prefactor / (Siemens / (Meter * Second)) / P2_VUC


def p2_sigma_analytic(eta: float, T: float, tau: float = P2_TAU) -> float:
    return p2_sigma_prefactor(T, tau) * fermi_integral(P2_S_EXPONENT - 1.0, eta)


def p2_power_factor_analytic(eta: float, T: float, tau: float = P2_TAU) -> float:
    return p2_seebeck_analytic(eta) ** 2 * p2_sigma_analytic(eta, T, tau)


def p2_dpower_factor_dmu_analytic(eta: float, T: float, tau: float = P2_TAU) -> float:
    """d(PF)/d(mu), closed form. Arm C's first-order product.

    PF(eta) = (kB/Volt)^2 * prefactor * B(eta)^2 F_{s-1}(eta), so the derivative
    needs only dF_j/deta = j F_{j-1} and dB/deta; the chain rule to mu is the
    constant 1/(k_B T). No finite difference appears anywhere in this arm.
    """
    s = P2_S_EXPONENT
    eta = float(eta)
    B = p2_bracket(eta)
    Bp = p2_bracket_derivative(eta)
    F0 = fermi_integral(s - 1.0, eta)
    Fm = fermi_integral(s - 2.0, eta)
    dshape = 2.0 * B * Bp * F0 + B * B * (s - 1.0) * Fm
    return ((BOLTZMANN / Volt) ** 2 * p2_sigma_prefactor(T, tau) * dshape
            / (BOLTZMANN * float(T)))


def p2_eta_star(bracket=(1.0, 5.0)) -> dict:
    """The stationary point of the exact power-factor shape.

    Root of the closed-form stationarity condition frozen in the problem spec's
    section 6, NOT an argmax of sampled values: a maximum located by sampling is
    accurate to the square root of the sampling error, and this value is the oracle
    a gate is declared against.
    """
    s = P2_S_EXPONENT

    def stationarity(eta):
        Fm = fermi_integral(s - 2.0, eta)
        F0 = fermi_integral(s - 1.0, eta)
        B = p2_bracket(eta)
        Bp = p2_bracket_derivative(eta)
        return (s - 1.0) * Fm * B * B + 2.0 * F0 * B * Bp

    root, result = so.brentq(stationarity, bracket[0], bracket[1],
                             xtol=1e-14, rtol=8.9e-16, full_output=True)
    return {"eta_star": float(root),
            "stationarity_residual": float(stationarity(root)),
            "iterations": int(result.iterations),
            "function_calls": int(result.function_calls),
            "bracket": list(bracket),
            "converged": bool(result.converged)}


def p2_seebeck_analytic_truncated(eta: float) -> float:
    """S(eta) with the HOST's truncation window applied to the Fermi kernel.

    Gate G1b. The host sets dFDde identically to zero beyond |eps - mu| =
    _FD_XMAX * kB T (its `_FD_THRESHOLD` is 1e-8), while the closed form integrates
    to infinity. That difference, not this repo's discretisation, is what sets the
    floor of gate G1 -- and the only way to say so as a measurement rather than an
    estimate is to compute the same closed form under the same window and show the
    residual collapses. Integration by parts is NOT used here: its boundary terms
    do not vanish once the domain is truncated.
    """
    import warnings

    s = P2_S_EXPONENT
    eta = float(eta)

    def kernel(x):
        return 0.25 / np.cosh(0.5 * x) ** 2

    lo = max(-_FD_XMAX, -eta)           # (eps - E0) = kB T (x + eta) must stay >= 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", si.IntegrationWarning)
        I0, _ = si.quad(lambda x: kernel(x) * (x + eta) ** s, lo, _FD_XMAX,
                        limit=800, epsabs=1e-16, epsrel=1e-14)
        I1, _ = si.quad(lambda x: kernel(x) * (x + eta) ** s * x, lo, _FD_XMAX,
                        limit=800, epsabs=1e-16, epsrel=1e-14)
    return -(BOLTZMANN / Volt) * (I1 / I0)


def p2_truncated_moments(eta: float) -> dict:
    """The truncated-window moments and their eta-derivatives, in closed form.

    Gate G3b, the derivative-order twin of G1b. G1 and G3 are both declared against
    the UNtruncated closed form, so both inherit a floor from the host's own
    `_FD_THRESHOLD`; G1b showed that for the value. The derivative floor is larger
    and it is not obvious a priori that it has the same cause -- the rectangle sum
    also has a mu-dependent artefact (descriptive record D5) that could produce a
    similar number for a different reason. Computing the truncated model's
    derivative separates them.

    Differentiating under the integral sign is legitimate here despite the moving
    lower limit: when the limit moves it is at -eta, where the integrand carries a
    factor (x + eta)^s = 0, so the Leibniz boundary term vanishes.
    """
    import warnings

    s = P2_S_EXPONENT
    eta = float(eta)

    def kernel(x):
        return 0.25 / np.cosh(0.5 * x) ** 2

    lo = max(-_FD_XMAX, -eta)
    integrands = {
        "J0": lambda x: kernel(x) * (x + eta) ** s,
        "J1": lambda x: kernel(x) * (x + eta) ** s * x,
        "dJ0": lambda x: s * kernel(x) * (x + eta) ** (s - 1.0),
        "dJ1": lambda x: s * kernel(x) * (x + eta) ** (s - 1.0) * x,
    }
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", si.IntegrationWarning)
        for name, f in integrands.items():
            out[name], _ = si.quad(f, lo, _FD_XMAX, limit=800,
                                   epsabs=1e-16, epsrel=1e-14)
    return out


def p2_dpower_factor_dmu_analytic_truncated(eta: float, T: float,
                                            tau: float = P2_TAU) -> float:
    """d(PF)/d(mu) of the truncated-window model. Arm C's G3b variant."""
    s = P2_S_EXPONENT
    m = p2_truncated_moments(eta)
    ratio = m["J1"] / m["J0"]
    dratio = (m["dJ1"] * m["J0"] - m["J1"] * m["dJ0"]) / (m["J0"] ** 2)
    # sigma = prefactor * J0 / s, because the untruncated J0 equals s * F_{s-1}.
    prefactor = p2_sigma_prefactor(T, tau) / s
    coefficient = (BOLTZMANN / Volt) ** 2 * prefactor
    dshape = 2.0 * ratio * dratio * m["J0"] + ratio ** 2 * m["dJ0"]
    return coefficient * dshape / (BOLTZMANN * float(T))


def p2_power_factor_analytic_truncated(eta: float, T: float,
                                       tau: float = P2_TAU) -> float:
    s = P2_S_EXPONENT
    m = p2_truncated_moments(eta)
    seebeck = -(BOLTZMANN / Volt) * (m["J1"] / m["J0"])
    return seebeck ** 2 * p2_sigma_prefactor(T, tau) * m["J0"] / s


def p2_boundary_flux(eta: float) -> dict:
    """The Leibniz boundary flux the AD arm structurally cannot see.

    THE PROBLEM'S SHARPEST MEASUREMENT, AND IT WAS NOT ANTICIPATED WHEN THE SPEC
    WAS FROZEN. The host's Fermi kernel is truncated: dFDde is exactly zero beyond
    |eps - mu| = _FD_XMAX * kB T, and the shadow reproduces that with a `where`. The
    grid is in eps, so moving mu sweeps the window across fixed grid points, and

        L(mu) = integral over |eps - mu| < X kT of w((eps-mu)/kT) Sigma(eps) deps/kT

    has TWO mu-dependences: the integrand's and the window's. Substituting
    x = (eps-mu)/kT and integrating by parts,

        AD derivative  =  continuum derivative  -  (1/kT)[ w Sigma ]_(-X)^(+X)

    Automatic differentiation returns the derivative of the branch it is standing
    on, so it sees the first term and NOT the boundary term. Finite differences with
    a step larger than the grid spacing average over the window's crossings and DO
    see it, as does the closed form. Neither answer is wrong; they are derivatives
    of two different functions, and w(X) ~ 1e-8 is small only until it is divided by
    the near-cancellation that makes the power factor's slope small near its own
    maximum -- where the resulting relative offset reaches 1e-5.

    Returns the flux in the same J-moment units `p2_truncated_moments` uses, so a
    gate can compare the AD arm against a corrected closed form rather than against
    a discrepancy nobody has accounted for.
    """
    s = P2_S_EXPONENT
    eta = float(eta)
    w = 0.25 / np.cosh(0.5 * _FD_XMAX) ** 2
    upper = (_FD_XMAX + eta) ** s
    # The lower edge contributes only when the whole window clears the band bottom;
    # below that Sigma is zero there and the flux is one-sided.
    lower = (eta - _FD_XMAX) ** s if eta > _FD_XMAX else 0.0
    return {"w_at_window_edge": float(w),
            "flux_J0": float(w * (upper - lower)),
            "flux_J1": float(w * _FD_XMAX * (upper + lower)),
            "one_sided": bool(eta <= _FD_XMAX)}


def p2_dpower_factor_dmu_analytic_window_frozen(eta: float, T: float,
                                                tau: float = P2_TAU) -> float:
    """d(PF)/d(mu) of the function the AD arm actually differentiates.

    The truncated closed form with the boundary flux removed -- i.e. the derivative
    taken with the window's membership held fixed, which is what a `where` branch
    gives. Gate G3c grades arm A against THIS, and gates G3/G3b keep the
    uncorrected comparisons so the size of the effect stays on the record instead
    of being defined away.
    """
    s = P2_S_EXPONENT
    m = p2_truncated_moments(eta)
    flux = p2_boundary_flux(eta)
    dJ0 = m["dJ0"] - flux["flux_J0"]
    dJ1 = m["dJ1"] - flux["flux_J1"]
    J0, J1 = m["J0"], m["J1"]
    ratio = J1 / J0
    dratio = (dJ1 * J0 - J1 * dJ0) / (J0 ** 2)
    coefficient = (BOLTZMANN / Volt) ** 2 * p2_sigma_prefactor(T, tau) / s
    dshape = 2.0 * ratio * dratio * J0 + ratio ** 2 * dJ0
    return coefficient * dshape / (BOLTZMANN * float(T))


# ===========================================================================
# ADBC-BLT2-03 -- injected mean-free-path model on ADBC-BLT2-01's band
# ===========================================================================

# Configuration, frozen in docs/problems/adbc-blt2-03.md section 3.
P3_DELTA_REG = 1.0e-3        # Ha, moves the model off the band-bottom singularity
P3_E_SCALE = 0.05            # Ha, makes the base dimensionless
P3_NPTS = 400                # DOS bins
P3_MU_FRACTIONS = (0.10, 0.20, 0.35, 0.50)
P3_TEMPERATURES = (300.0, 600.0)
P3_S_SCALE = 1.0e-6          # V/K; a declared unit choice, NOT an estimated noise
P3_INJECTIONS = ({"name": "I0", "p": 0.0, "log_lambda0": 0.0},
                 {"name": "I1", "p": 0.75, "log_lambda0": 0.0})
P3_STARTS = ((0.5, 0.5), (-0.5, -1.0), (1.5, 2.0))
P3_PROBE_THETA = (0.5, 0.5)  # gate G5's deliberately non-stationary point
P3_GTOL = 1e-10
P3_MAX_ITER = 200
P3_GRID_RANGE = ((-1.0, 2.0), (-2.0, 2.0))     # (p, log lambda0) scan box
P3_HOST_MASK_THRESHOLD = 1e-8                  # the host's own, read not chosen

_P3_CACHE = {}


def p3_bands() -> dict:
    """ADBC-BLT2-01's frozen host configuration, reconstructed on the full FFT grid.

    Reuses `blt2_fixture.build()` rather than rebuilding: the two problems must
    stand on the IDENTICAL least-squares coefficients, and "we ran the same code
    twice" is not the same statement as "it is the same array". ADBC-BLT2-03's
    distance from the candidate package's CI-graded domain is therefore ADBC-BLT2-01's
    distance, inherited, plus its own distance in the differentiation variable --
    which is where its distance actually lives (spec section 9a).
    """
    if _P3_CACHE:
        return _P3_CACHE
    import BoltzTraP2.fite as fite
    from . import blt2_fixture

    f = blt2_fixture.build()
    eband, vvband, _ = fite.getBTPbands(f["equivalences"], f["coeffs"], f["lattvec"],
                                        curvature=False, nworkers=1)
    energies = np.ascontiguousarray(eband[0])
    vsquared = np.trace(vvband[0], axis1=0, axis2=1)
    erange = (float(energies.min()), float(energies.max()))
    _P3_CACHE.update({
        "eband": np.ascontiguousarray(eband),
        "vvband": np.ascontiguousarray(vvband),
        "energies": energies,
        "vsquared": vsquared,
        "erange": erange,
        "e_ref": erange[0],
        "n_modes": int(energies.size),
        "vuc": float(abs(np.linalg.det(f["lattvec"]))),
        "n_irreducible_k": f["n_irreducible_k"],
        "n_equivalence_classes": f["n_equivalence_classes"],
        "n_star_members_total": f["n_star_members_total"],
    })
    return _P3_CACHE


def p3_bin_centres() -> np.ndarray:
    """The DOS bin centres, matching `BoltzTraP2.bandlib.DOS`'s own convention."""
    lo, hi = p3_bands()["erange"]
    edges = np.linspace(lo, hi, P3_NPTS + 1)
    return 0.5 * (edges[:-1] + edges[1:])


def p3_chemical_potentials() -> np.ndarray:
    lo, hi = p3_bands()["erange"]
    return np.array([lo + q * (hi - lo) for q in P3_MU_FRACTIONS], dtype=np.float64)


def p3_temperatures() -> np.ndarray:
    return np.array(P3_TEMPERATURES, dtype=np.float64)


def p3_mean_free_path(theta) -> np.ndarray:
    """lambda_n = lambda0 * ((E_n - E_ref + Delta_reg)/E_scale)^p, in numpy.

    Delta_reg is part of the MODEL, not a numerical convenience: (E - E_ref)^p has a
    divergent p-derivative at the band bottom, where E - E_ref is exactly zero. The
    spec freezes it alongside the injected values, because changing it changes what
    "the injected exponent" means.
    """
    b = p3_bands()
    p, log_lambda0 = float(theta[0]), float(theta[1])
    base = (b["energies"] - b["e_ref"] + P3_DELTA_REG) / P3_E_SCALE
    return np.exp(log_lambda0) * base ** p


def p3_host_forward(theta, mask_threshold: float | None = None) -> dict:
    """The host's OWN chain end to end. Arm B's value function.

    `bl.lambda_to_tau` -> `bl.BTPDOS` -> `bl.fermiintegrals` ->
    `bl.calc_Onsager_coefficients`, in the host's documented order with the host's
    own `scattering_model` array interface.

    `mask_threshold` exists only for descriptive record D3, which measures what the
    host's `|v|^2 >= 1e-8` cut is worth on this configuration. When it is given, tau
    is formed HERE by the host's own formula at a different cut -- the host is not
    patched and the candidate package is not touched. The default path calls the
    host's own function and is the only one any gate sees.
    """
    import BoltzTraP2.bandlib as bl
    b = p3_bands()
    lambdas = p3_mean_free_path(theta)[None, :]
    if mask_threshold is None:
        tau = bl.lambda_to_tau(b["vvband"], np.ascontiguousarray(lambdas))
    else:
        live = b["vsquared"] >= float(mask_threshold)
        tau = np.where(live, lambdas[0] / np.sqrt(np.where(live, b["vsquared"], 1.0)),
                       0.0)[None, :]

    epsilon, dos, vvdos, _ = bl.BTPDOS(b["eband"], b["vvband"], erange=b["erange"],
                                       npts=P3_NPTS, scattering_model=tau)
    mur = p3_chemical_potentials()
    Tr = p3_temperatures()
    N, L0, L1, L2, _ = bl.fermiintegrals(epsilon, dos, vvdos, mur, Tr, dosweight=2.0)
    L11, seebeck, kappa, _ = bl.calc_Onsager_coefficients(L0, L1, L2, mur, Tr, b["vuc"])
    return {"seebeck_xx": np.ascontiguousarray(seebeck[:, :, 0, 0]),
            "sigma_xx": np.ascontiguousarray(L11[:, :, 0, 0]),
            "epsilon": epsilon, "dos": dos, "vvdos": vvdos, "tau": tau,
            "L11": L11}


def p3_make_data(injection: dict) -> dict:
    """Synthetic data at an injected parameter pair. The constructed oracle.

    Noiseless on purpose. The problem measures RECOVERABILITY -- whether a gradient
    walk returns the parameter that generated the data -- and not the statistical
    performance of the estimator under measurement noise, which would need a noise
    model nobody has measured. The spec's non-claims say so explicitly, because the
    two questions have the same-looking answer and different meanings.
    """
    theta = np.array([injection["p"], injection["log_lambda0"]], dtype=np.float64)
    out = p3_host_forward(theta)
    return {"injection": injection["name"], "theta_true": theta.tolist(),
            "seebeck_xx": out["seebeck_xx"].copy(),
            "log_sigma_xx": np.log(out["sigma_xx"]).copy()}


def p3_misfit_from_products(seebeck_xx, log_sigma_xx, data: dict) -> float:
    """The frozen misfit, given a forward model's two products.

    Written to take products rather than parameters so the identical expression can
    be applied to the host arm and to a candidate's arm without either of them
    reimplementing it -- if each arm carried its own copy of the misfit, "the same
    scientific product" would be an assumption instead of a construction.
    """
    rS = (np.asarray(seebeck_xx) - data["seebeck_xx"]) / P3_S_SCALE
    rL = np.asarray(log_sigma_xx) - data["log_sigma_xx"]
    return 0.5 * float(np.sum(rS * rS) + np.sum(rL * rL))


def p3_host_misfit(theta, data: dict) -> float:
    out = p3_host_forward(theta)
    return p3_misfit_from_products(out["seebeck_xx"], np.log(out["sigma_xx"]), data)


def p3_crta_host_forward(log_tau0: float) -> dict:
    """The CRTA negative control: one uniform lifetime, one free parameter.

    `uniform_tau` is the host's own default scattering model, so this arm is the
    standard practice the problem is contrasted against, not a straw man built for
    the occasion.
    """
    import BoltzTraP2.bandlib as bl
    b = p3_bands()
    tau = np.exp(float(log_tau0)) * np.ones_like(b["eband"])
    epsilon, dos, vvdos, _ = bl.BTPDOS(b["eband"], b["vvband"], erange=b["erange"],
                                       npts=P3_NPTS, scattering_model=tau)
    mur = p3_chemical_potentials()
    Tr = p3_temperatures()
    N, L0, L1, L2, _ = bl.fermiintegrals(epsilon, dos, vvdos, mur, Tr, dosweight=2.0)
    L11, seebeck, kappa, _ = bl.calc_Onsager_coefficients(L0, L1, L2, mur, Tr, b["vuc"])
    return {"seebeck_xx": np.ascontiguousarray(seebeck[:, :, 0, 0]),
            "sigma_xx": np.ascontiguousarray(L11[:, :, 0, 0])}


def p3_mask_census() -> dict:
    """Where this configuration sits relative to the host's masked branch.

    Descriptive record D3. The candidate draft's risk entry says the mask "sits at
    band extrema, which are physically load-bearing rather than remote"; whether
    that matters HERE is a property of this configuration and is measured, not
    argued. Counts per decade rather than one count, because the distance to a
    branch is what the spec's branch_distance field asks for and a single count
    below the threshold cannot express it.
    """
    b = p3_bands()
    v2 = b["vsquared"]
    decades = {}
    for exponent in range(-8, -3):
        threshold = 10.0 ** exponent
        decades["below_1e%d" % exponent] = int((v2 < threshold).sum())
    masked = v2 < P3_HOST_MASK_THRESHOLD
    live = ~masked
    return {
        "host_mask_threshold": P3_HOST_MASK_THRESHOLD,
        "n_modes": int(v2.size),
        "n_masked": int(masked.sum()),
        "fraction_masked": float(masked.mean()),
        "counts_below_threshold_by_decade": decades,
        "masked_mode_energies": (
            {"min": float(b["energies"][masked].min()),
             "max": float(b["energies"][masked].max())} if masked.any() else None),
        "band_minimum": float(b["energies"].min()),
        "smallest_live_vsquared": float(v2[live].min()) if live.any() else None,
        "largest_masked_vsquared": float(v2[masked].max()) if masked.any() else None,
        "vsquared_quantiles": {
            str(q): float(np.quantile(v2, q))
            for q in (0.0, 0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 1.0)},
        "reading": ("the masked modes carry tau = 0 and therefore an exactly zero "
                    "derivative with respect to every scattering parameter; that is "
                    "the shape of the function, not a defect, and it means the "
                    "gradient is blind to them"),
    }


def p3_fermi_window_bins() -> list:
    """Which DOS bins the host's Fermi kernel is nonzero in, per (T, mu).

    Needed to READ record D3 rather than merely report it. The mask's effect on the
    graded quantities turns out to be exactly zero in float64, and "exactly zero" is
    the kind of number that is either a deep fact or a broken pipeline. It is the
    former here, and this function is what shows which: the modes the mask removes
    sit in bins the Fermi window never reaches, so their transport weight is
    multiplied by an exactly-zero kernel before it can matter.
    """
    b = p3_bands()
    centres = p3_bin_centres()
    out = []
    for T in P3_TEMPERATURES:
        kBT = BOLTZMANN * float(T)
        for mu in p3_chemical_potentials():
            x = (centres - float(mu)) / kBT
            inside = np.flatnonzero((x > -_FD_XMAX) & (x < _FD_XMAX))
            out.append({"T_kelvin": float(T), "mu_hartree": float(mu),
                        "first_bin": int(inside[0]), "last_bin": int(inside[-1]),
                        "energy_lo": float(centres[inside[0]]),
                        "energy_hi": float(centres[inside[-1]])})
    del b
    return out


def p3_masked_mode_bins(threshold: float) -> dict:
    """Where in the energy grid the modes below a given |v|^2 cut actually live."""
    b = p3_bands()
    lo, hi = b["erange"]
    edges = np.linspace(lo, hi, P3_NPTS + 1)
    masked = b["vsquared"] < float(threshold)
    if not masked.any():
        return {"threshold": float(threshold), "n_masked": 0, "bins": []}
    energies = b["energies"][masked]
    indices = np.clip(np.searchsorted(edges, energies, side="right") - 1,
                      0, P3_NPTS - 1)
    bins = sorted(int(i) for i in np.unique(indices))
    windows = p3_fermi_window_bins()
    covered = set()
    for w in windows:
        covered.update(range(w["first_bin"], w["last_bin"] + 1))
    return {"threshold": float(threshold), "n_masked": int(masked.sum()),
            "bins": bins,
            "bins_inside_some_fermi_window": sorted(set(bins) & covered),
            "bins_outside_every_fermi_window": sorted(set(bins) - covered),
            "energy_min": float(energies.min()), "energy_max": float(energies.max()),
            "band_bottom": float(b["energies"].min()),
            "band_top": float(b["energies"].max())}
