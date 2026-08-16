"""Host side of ADBC-MDA-01 and ADBC-MDA-02: the benchmark's own MDAnalysis fixtures.

THESE ARE NOT mda-ad's `tests/targets.py` FIXTURES, AND THAT IS THE POINT.

Charter section 1 makes AD-BENCH presuppose the CI quality gate rather than repeat
it. The package's CI grades ADBC-MDA-01's entry on a 12-atom iid Gaussian cloud at
coord_scale 2.0, and ADBC-MDA-02's entry on two independent 10-point clouds with
UNIFORM weights. Both problems here sit deliberately elsewhere; the axis-by-axis
distance is in each spec's branch_distance_from_graded_domain section and the
numbers this module measures go into the snapshot so the distance is evidenced.

THE TWO PROBLEMS SIT ON OPPOSITE DTYPE PATHS OF THE SAME HOST, ON PURPOSE

ADBC-MDA-01 reaches `AtomGroup.radius_of_gyration()`, whose only storage is
float32 -- there is no bare-array route, and `no_float64_route_probe` measures
that rather than citing it. ADBC-MDA-02 reaches `lib.qcprot`, a genuine float64
compiled kernel. Together they say what neither says alone: the finite-difference
floor MDA-01 measures belongs to the STORAGE DTYPE, not to finite differences as a
method and not to MDAnalysis as a package -- same host, same package, other path,
ordinary floor.

WHY THE UNIVERSE IS BUILT ONCE AND REUSED, AND WHY THAT IS MEASURED

The package's own R1 note asks its host_fn to build a fresh Universe per call,
because a Universe is mutable state. The fair contract pulls the other way:
charter section 4 puts setup OUTSIDE every timed region, and building a Universe
inside arm B's loop would time construction rather than differentiation. This
module builds one Universe in `build_rg()` and overwrites its positions per call,
and `universe_reuse_probe` measures that a reused Universe returns bit-identical
values to a freshly built one over the whole evaluation set. Reuse is therefore a
measurement here, not an assumption.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# ADBC-MDA-01 -- radius of gyration as a collective variable
# Configuration frozen in docs/problems/adbc-mda-01.md section 3.
# ---------------------------------------------------------------------------

RG_SEED = 20260816
RG_N = 64                     # beads
RG_BOND = 3.8                 # Angstrom, CA-CA virtual bond
RG_MASS_LO, RG_MASS_HI = 57.0, 186.0     # Da, amino-acid residue range
RG_SELF_AVOID = 0.8           # nearest-neighbour exclusion, in units of the bond
RG_RESAMPLE_CAP = 200

#: Per-problem step grid. `fd.DEFAULT_STEPS` starts at 1e-1 and this problem's
#: valley sits AT 1e-1, so the default grid would report the optimum at its own
#: coarse edge with minimum_is_interior false -- the degenerate case fd.py warns
#: about. Declared here rather than by editing the shared module, per the spec's
#: section 4. Fifteen decades, coarse end extended by four.
RG_STEPS = tuple(10.0 ** k for k in range(3, -12, -1))

#: Sizes for the descriptive parameter-count sweep, spec D6.
RG_SCALING_SIZES = (16, 32, 64, 128, 256)

#: mda-ad's CI fixture for this entry, for the distance table. Stated here only so
#: the snapshot can carry the comparison; nothing in this module uses the package.
RG_GRADED_FIXTURE = {
    "source": "mda-ad:entries/atomgroup_radius_of_gyration/tests/targets.py",
    "n_atoms": 12,
    "geometry": "iid Gaussian cloud",
    "coord_scale": 2.0,
    "masses": "uniform(1.0, 16.0)",
    "seed": 20260815,
    "oracle": "host central finite difference (C3), single-component step scan 1e-1..1e-8",
    "invariant_gates": "none",
}

_RG_CACHE: dict = {}


def _chain(n: int, seed: int, bond: float = RG_BOND) -> np.ndarray:
    """A seeded freely jointed chain with nearest-neighbour exclusion.

    A chain rather than an iid cloud because the radius of gyration is a CHAIN
    collective variable: the workflow this problem is adapted from biases chain
    collapse, and a cloud has no connectivity to collapse. It is also an axis of
    distance from the CI fixture (spec section 9a).
    """
    rng = np.random.default_rng(seed)
    pos = np.zeros((n, 3), dtype=np.float64)
    for i in range(1, n):
        step = None
        for _ in range(RG_RESAMPLE_CAP):
            v = rng.normal(size=3)
            v = bond * v / np.linalg.norm(v)
            candidate = pos[i - 1] + v
            if i < 2 or np.min(np.linalg.norm(pos[:i] - candidate, axis=1)) > RG_SELF_AVOID * bond:
                step = v
                break
        if step is None:                       # exclusion unsatisfiable; recorded, not hidden
            step = v
        pos[i] = pos[i - 1] + step
    return pos - pos.mean(axis=0)


def to_float32_roundtrip(x) -> np.ndarray:
    """The host's storage quantisation, applied explicitly.

    Every arm evaluates HERE and only here. The host stores float32, so this is
    the only point the host can ever be probed at; evaluating arm A or arm C
    anywhere else would put the arms on two different configurations and break the
    fair contract's same-parameter-coordinate clause.
    """
    return np.asarray(x, dtype=np.float32).astype(np.float64)


def build_rg(n: int = RG_N, seed: int = RG_SEED) -> dict:
    """Build (once) and cache the benchmark's Rg configuration."""
    key = (n, seed)
    if key in _RG_CACHE:
        return _RG_CACHE[key]

    import MDAnalysis as mda

    rng = np.random.default_rng(seed)
    masses = rng.uniform(RG_MASS_LO, RG_MASS_HI, size=n)
    coords_full = _chain(n, seed)
    coords = to_float32_roundtrip(coords_full)

    universe = mda.Universe.empty(n, trajectory=True)
    universe.add_TopologyAttr("masses", masses)
    universe.atoms.positions = coords

    _RG_CACHE[key] = {
        "universe": universe,
        "masses": masses,
        "coords_float64": coords_full,
        "coords": coords,                      # the frozen evaluation point
        "total_mass": float(masses.sum()),
        "config": {
            "problem": "ADBC-MDA-01",
            "n_atoms": n,
            "geometry": "freely jointed chain, bond %.1f A, nearest-neighbour exclusion %.1f*bond"
                        % (RG_BOND, RG_SELF_AVOID),
            "bond_angstrom": RG_BOND,
            "masses": "uniform(%.1f, %.1f) Da, amino-acid residue range" % (RG_MASS_LO, RG_MASS_HI),
            "seed": seed,
            "coord_absmax_angstrom": float(np.abs(coords).max()),
            "evaluation_point": "float32 round-trip of the chain coordinates -- the only "
                                "point the host can be probed at",
            "n_differentiated_parameters": 3 * n,
            "host_callable": "MDAnalysis.core.groups.AtomGroup.radius_of_gyration",
            "host_dtype_path": "float32 Universe storage; no bare-array route (gate G0(iii))",
            "units": {"coords": "Angstrom", "Rg": "Angstrom", "gradient": "dimensionless"},
            "fd_step_grid": list(RG_STEPS),
            "fd_step_grid_note": "per-problem override of fd.DEFAULT_STEPS; the valley sits at "
                                 "the default grid's coarse edge, see spec section 4",
            "model_note": "a constructed coarse-grained chain; an adaptation, not a "
                          "reproduction of any published configuration",
        },
    }
    return _RG_CACHE[key]


# -- arm B input: the host value function ------------------------------------


def host_rgyr(coords, n: int = RG_N, seed: int = RG_SEED) -> float:
    """The host value function. Arm B differentiates THIS, and only this.

    The Universe is the cached one; only positions are overwritten. Assigning a
    float64 array quantises it to float32 on the way in, which is exactly the
    behaviour under study -- the quantisation is NOT applied here by hand.
    """
    fixture = build_rg(n, seed)
    fixture["universe"].atoms.positions = np.asarray(coords, dtype=np.float64)
    return float(fixture["universe"].atoms.radius_of_gyration())


def host_moment_of_inertia(coords, n: int = RG_N, seed: int = RG_SEED) -> np.ndarray:
    """Host inertia tensor. Descriptive cross-route only (spec D4)."""
    fixture = build_rg(n, seed)
    fixture["universe"].atoms.positions = np.asarray(coords, dtype=np.float64)
    return np.asarray(fixture["universe"].atoms.moment_of_inertia(), dtype=np.float64)


def rgyr_float64(coords, n: int = RG_N, seed: int = RG_SEED) -> float:
    """The SAME quantity in float64, in numpy. Spec D2's control, and nothing else.

    This is the load-bearing control of ADBC-MDA-01: it differs from the host value
    function in EXACTLY ONE respect, the storage dtype. Not the framework (numpy,
    like the host, not JAX), not the formula, not the evaluation point. So when the
    finite-difference floor against this function comes out orders below the floor
    against the host, the difference is attributable to storage and to nothing else.
    Without it the problem's headline is an overclaim -- spec sections 5 and 10.
    """
    fixture = build_rg(n, seed)
    m = fixture["masses"]
    c = np.asarray(coords, dtype=np.float64)
    com = (c * m[:, None]).sum(axis=0) / m.sum()
    return float(np.sqrt((m * ((c - com) ** 2).sum(axis=1)).sum() / m.sum()))


# -- arm C: the theory arm ---------------------------------------------------


def rgyr_closed_form_gradient(coords, n: int = RG_N, seed: int = RG_SEED) -> dict:
    """Arm C. dRg/dr_i = m_i (r_i - R_com) / (M * Rg), in numpy.

    A THEORY arm, not a host arm: MDAnalysis ships no analytic Rg gradient. The
    candidate draft writes the equal-mass special case (x_i - x_com)/(N*Rg); the
    host is mass-weighted, so the general form carries m_i and M = sum(m). The
    R_com dependence cancels exactly because sum_j m_j (r_j - R_com) is identically
    zero, which is why there is no extra term -- spec section 2.

    Rg itself is taken from the HOST, so the arm's only non-host content is the
    closed form. Its credibility comes from gates G2/G3/G4 and from control D2, not
    from the host, and the spec says so in section 10.
    """
    fixture = build_rg(n, seed)
    m = fixture["masses"]
    c = np.asarray(coords, dtype=np.float64)
    total = m.sum()
    com = (c * m[:, None]).sum(axis=0) / total
    rg = host_rgyr(c, n, seed)
    return {"rg": rg, "com": com,
            "gradient": m[:, None] * (c - com) / (total * rg)}


def rgyr_invariants(coords, gradient, n: int = RG_N, seed: int = RG_SEED) -> dict:
    """The three exact identities gates G2/G3/G4 grade. Any arm can be handed here.

    Translation and rotation are both insensitive to an overall scale error in the
    gradient; Euler homogeneity is not, which is why the spec calls it the sharpest
    of the three. All three are exact, so they need no external reference at all --
    gate_policy tier (1).
    """
    fixture = build_rg(n, seed)
    m = fixture["masses"]
    c = np.asarray(coords, dtype=np.float64)
    g = np.asarray(gradient, dtype=np.float64)
    com = (c * m[:, None]).sum(axis=0) / m.sum()
    centred = c - com
    rg = host_rgyr(c, n, seed)
    return {
        "translation_residual_max_abs": float(np.abs(g.sum(axis=0)).max()),
        "euler_residual_abs": float(abs((centred * g).sum() - rg)),
        "euler_reference_rg": rg,
        "rotation_residual_max_abs": float(np.abs(np.cross(centred, g).sum(axis=0)).max()),
        "gradient_absmax": float(np.abs(g).max()),
    }


# -- G0 probes ---------------------------------------------------------------


def quantisation_probe(n: int = RG_N, seed: int = RG_SEED) -> dict:
    """Gate G0(ii): the float32 round-trip loss, measured on THIS fixture.

    This is the mechanism quantity of the whole problem, so it is measured rather
    than cited from the package's meta.json (which reports 4.5e-07 on ITS smaller
    coordinates -- a different number for a different configuration, which is the
    point of the coordinate-scale axis in spec section 9a).
    """
    fixture = build_rg(n, seed)
    full = fixture["coords_float64"]
    quantised = fixture["coords"]
    absmax = float(np.abs(full).max())
    return {
        "coord_absmax_angstrom": absmax,
        "float32_roundtrip_loss_max_abs": float(np.abs(full - quantised).max()),
        "float32_ulp_at_coord_absmax": float(np.spacing(np.float32(absmax))),
        "float32_eps": float(np.finfo(np.float32).eps),
        "reading": ("the quantisation step scales with the ABSOLUTE coordinate magnitude, "
                    "so a fixture at O(1) coordinates understates this effect; spec "
                    "section 3 keeps the coordinates at chain scale for that reason"),
    }


def no_float64_route_probe(n: int = RG_N, seed: int = RG_SEED) -> dict:
    """Gate G0(iii): the host has NO float64 route. Measured, and by exact equality.

    Every conclusion in this problem rests on this: if the host had a float64 path,
    "the floor is caused by storage dtype" would be false. The test is bitwise --
    a float64 array written into positions and read back must equal its own float32
    round-trip EXACTLY. A tolerance here would be meaningless: the claim is about
    representability, not about closeness.
    """
    fixture = build_rg(n, seed)
    full = fixture["coords_float64"]
    fixture["universe"].atoms.positions = full
    readback = np.asarray(fixture["universe"].atoms.positions, dtype=np.float64)
    fixture["universe"].atoms.positions = fixture["coords"]     # restore
    return {
        "storage_dtype": str(fixture["universe"].atoms.positions.dtype),
        "assign_float64_readback_loss_max_abs": float(np.abs(readback - full).max()),
        "readback_equals_float32_roundtrip_exactly": bool(
            np.array_equal(readback, to_float32_roundtrip(full))),
        "statement": "a float64 array written into AtomGroup.positions reads back as its "
                     "own float32 round-trip, bit for bit; there is no bare-array route",
    }


def universe_reuse_probe(n: int = RG_N, seed: int = RG_SEED) -> dict:
    """Reusing one Universe returns bit-identical values to building a fresh one.

    The package's R1 note builds a fresh Universe per call because a Universe is
    mutable state; the fair contract wants setup outside the timed region. This
    measures that the two agree bitwise on this problem's own evaluation set, so
    the reuse in `host_rgyr` is an evidenced choice rather than an assumption.
    """
    import MDAnalysis as mda
    fixture = build_rg(n, seed)
    masses = fixture["masses"]
    points = [fixture["coords"],
              fixture["coords"] + 1e-1,
              fixture["coords"] * 1.05,
              to_float32_roundtrip(fixture["coords_float64"] + 3.0)]
    deltas = []
    for point in points:
        fresh = mda.Universe.empty(n, trajectory=True)
        fresh.add_TopologyAttr("masses", masses)
        fresh.atoms.positions = point
        deltas.append(abs(float(fresh.atoms.radius_of_gyration()) - host_rgyr(point, n, seed)))
    return {"n_points_compared": len(points),
            "max_abs_difference": max(deltas),
            "bit_identical": all(d == 0.0 for d in deltas),
            "statement": "one reused Universe versus a freshly built one, same positions"}


# ---------------------------------------------------------------------------
# ADBC-MDA-02 -- gradient of the optimal-superposition rotation
# Configuration frozen in docs/problems/adbc-mda-02.md section 3.
# ---------------------------------------------------------------------------

SUP_SEED = 20260816
SUP_N = 24
SUP_SCALE = 8.0
SUP_NOISE = 1.2
SUP_ANGLE = 0.7               # rad, about z
SUP_WEIGHT_LO, SUP_WEIGHT_HI = 0.5, 3.0

#: Spec G3's direct cross-check: R must be unchanged under ref -> alpha*ref.
SUP_HOMOGENEITY_ALPHA = 3.7

SUP_GRADED_FIXTURE = {
    "source": "mda-ad:entries/qcprot_calc_rmsd_rotational_matrix/tests/targets.py",
    "n_points": 10,
    "configuration": "two INDEPENDENT Gaussian clouds (not superimposable)",
    "scale": 2.0,
    "seed": 20260815,
    "gradient_weights": "None (uniform); non-uniform weights appear only in a VALUE target",
    "oracle": "host central finite difference (C2/C3)",
    "invariant_gates": "none",
    "stationarity_residual": "not measured",
}

_SUP_CACHE: dict = {}


def build_superposition(n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """Build (once) and cache the benchmark's superposition configuration.

    `conf` is `ref` rotated and perturbed rather than an independent cloud, because
    this problem is about the OPTIMAL SUPERPOSITION and its derivative: two
    independent clouds have an optimum too, but it is not the configuration the
    adapted workflow lives in, and the CI fixture already covers that case (spec
    section 9a).
    """
    key = (n, seed)
    if key in _SUP_CACHE:
        return _SUP_CACHE[key]

    rng = np.random.default_rng(seed)
    ref = rng.normal(size=(n, 3)) * SUP_SCALE
    c, s = np.cos(SUP_ANGLE), np.sin(SUP_ANGLE)
    rotation = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    conf = ref @ rotation.T + rng.normal(size=(n, 3)) * SUP_NOISE
    weights = rng.uniform(SUP_WEIGHT_LO, SUP_WEIGHT_HI, size=n)

    _SUP_CACHE[key] = {
        "ref": ref, "conf": conf, "weights": weights,
        "config": {
            "problem": "ADBC-MDA-02",
            "n_points": n,
            "seed": seed,
            "ref": "Gaussian, scale %.1f A" % SUP_SCALE,
            "conf": "ref rotated %.1f rad about z, plus isotropic noise sigma %.1f A"
                    % (SUP_ANGLE, SUP_NOISE),
            "weights": "uniform(%.1f, %.1f), used RAW (host does not normalise)"
                       % (SUP_WEIGHT_LO, SUP_WEIGHT_HI),
            "differentiated_with_respect_to": "ref, all 3N components; conf and weights fixed",
            "n_differentiated_parameters": 3 * n,
            "rotation_jacobian_elements": 9 * 3 * n,
            "host_callable": "MDAnalysis.lib.qcprot.CalcRMSDRotationalMatrix",
            "host_dtype_path": "genuine float64 bare array (compiled QCP kernel) -- "
                               "deliberately the opposite path from ADBC-MDA-01",
            "host_conventions": "no centering; RAW weights; denominator N (not sum w); "
                                "orientation R = Vt.T diag(1,1,d) U.T for H = (ref*w).T conf "
                                "-- all four re-measured by gate G0(iii) on THIS fixture",
            "units": {"coords": "Angstrom", "rmsd": "Angstrom",
                      "rotation": "dimensionless", "d_rotation_d_ref": "1/Angstrom"},
            "model_note": "a constructed superposition pair; an adaptation, not a "
                          "reproduction of any published calculation",
        },
    }
    return _SUP_CACHE[key]


def host_superposition(ref, n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """The host value function. Arm B differentiates THIS, and only this.

    Returns both products from one call, which is also what makes arm B affordable:
    the same 6N host calls yield the RMSD gradient and the whole rotation Jacobian.
    """
    from MDAnalysis.lib import qcprot

    fixture = build_superposition(n, seed)
    rot = np.zeros(9)
    value = qcprot.CalcRMSDRotationalMatrix(
        np.ascontiguousarray(ref, dtype=np.float64),
        np.ascontiguousarray(fixture["conf"], dtype=np.float64),
        n, rot, np.ascontiguousarray(fixture["weights"], dtype=np.float64))
    return {"rmsd": float(value), "rotation": rot.reshape(3, 3)}


def host_rmsd(ref, n: int = SUP_N, seed: int = SUP_SEED) -> float:
    return host_superposition(ref, n, seed)["rmsd"]


def host_rotation(ref, n: int = SUP_N, seed: int = SUP_SEED) -> np.ndarray:
    return host_superposition(ref, n, seed)["rotation"]


# -- arm C: the envelope closed form -----------------------------------------


def rmsd_closed_form_gradient(ref, rotation=None, n: int = SUP_N,
                              seed: int = SUP_SEED) -> np.ndarray:
    """Arm C. dRMSD/dref_i = w_i (ref_i - R^T conf_i) / (N * RMSD), in numpy.

    THE ENVELOPE THEOREM IS WHY THIS IS EXACT AND NOT AN APPROXIMATION. R* is the
    argmax over SO(3) of S(R) = <R, K>, so the derivative of S along every TANGENT
    direction of SO(3) vanishes at R*. dR*/dx is tangent by construction, so the
    chain-rule term through R* contributes nothing and differentiating at fixed R*
    gives the exact total derivative. Gate G1 is that statement, measured.

    `rotation` defaults to the HOST's R*, which is what keeps this arm independent
    of the package under test -- the same discipline ADBC-QUSPIN-01 section 4
    applies to its arm C. Passing the candidate's R* instead is the descriptive
    variant D5, and the difference between the two is exactly the G0(ii) rotation
    deviation propagated through this formula.
    """
    fixture = build_superposition(n, seed)
    ref = np.asarray(ref, dtype=np.float64)
    if rotation is None:
        rotation = host_rotation(ref, n, seed)
    value = host_rmsd(ref, n, seed)
    w = fixture["weights"]
    return w[:, None] * (ref - fixture["conf"] @ np.asarray(rotation)) / (n * value)


# -- G0 probes ---------------------------------------------------------------


def convention_probe(n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """Gate G0(iii): the host's four conventions, re-measured on THIS fixture.

    Four readings are computed and they must be MUTUALLY DISTINCT before the
    attribution means anything: on a fixture where two readings coincide, matching
    the host proves nothing about which convention it follows. The gate therefore
    grades discriminability first and attribution second.

    One measured surprise is recorded here rather than in prose: "divide by sum(w)"
    and "normalise the weights by their mean" are the SAME error, because
    sum(w) = N*mean(w). The package's entry docstring lists them as two independent
    conventions; numerically they are one, and the two readings come out bit-equal.
    """
    from MDAnalysis.lib import qcprot

    fixture = build_superposition(n, seed)
    ref, conf, w = fixture["ref"], fixture["conf"], fixture["weights"]

    def call(a, b, weights):
        rot = np.zeros(9)
        ww = None if weights is None else np.ascontiguousarray(weights, dtype=np.float64)
        return float(qcprot.CalcRMSDRotationalMatrix(
            np.ascontiguousarray(a, dtype=np.float64),
            np.ascontiguousarray(b, dtype=np.float64), len(a), rot, ww))

    raw = call(ref, conf, w)
    normalised = call(ref, conf, w / w.mean())
    uniform = call(ref, conf, None)
    centred = call(ref - ref.mean(axis=0), conf - conf.mean(axis=0), w)
    sum_w_denominator = float(np.sqrt(raw ** 2 * n / w.sum()))

    readings = {"raw_weights_uncentred_denominator_N": raw,
                "mean_normalised_weights": normalised,
                "uniform_weights": uniform,
                "centred_inputs": centred}
    values = list(readings.values())
    pairwise_min = min(abs(a - b) for i, a in enumerate(values) for b in values[i + 1:])
    return {
        "readings": readings,
        "host_value": host_rmsd(ref, n, seed),
        "all_readings_mutually_distinct": bool(pairwise_min > 0.0),
        "min_pairwise_separation": pairwise_min,
        "host_matches_reading": "raw_weights_uncentred_denominator_N",
        "host_matches_exactly": bool(host_rmsd(ref, n, seed) == raw),
        "denominator_sum_w_would_give": sum_w_denominator,
        "measured_note": ("dividing by sum(w) and normalising the weights by their mean are "
                          "the SAME error since sum(w) = N*mean(w); the two readings agree to "
                          "%.3e here, so the package docstring's two 'independent' conventions "
                          "are numerically one" % abs(sum_w_denominator - normalised)),
    }


def stationarity_probe(ref=None, rotation=None, n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """Gate G0(iv): how converged the superposition actually is.

    The envelope identity of gate G1 holds only AT the optimum, and the candidate
    draft's second risk item asks the problem to state how converged the
    superposition is. This is that number, and it is a direct measurement rather
    than an appeal to the host's iteration count.

    S(R) = <R, K> with K = (conf*w).T @ ref. Tangent directions at R are R*Omega
    with Omega antisymmetric, so dS = <Omega, R^T K>, which vanishes for every
    antisymmetric Omega exactly when R^T K is SYMMETRIC. The residual below is
    therefore the tangential gradient of the objective at the reported optimum.
    """
    fixture = build_superposition(n, seed)
    ref = fixture["ref"] if ref is None else np.asarray(ref, dtype=np.float64)
    if rotation is None:
        rotation = host_rotation(ref, n, seed)
    rotation = np.asarray(rotation, dtype=np.float64)
    k_matrix = (fixture["conf"] * fixture["weights"][:, None]).T @ ref
    rtk = rotation.T @ k_matrix
    residual = float(np.abs(rtk - rtk.T).max())
    scale = float(np.abs(k_matrix).max())
    return {
        "stationarity_residual_max_abs": residual,
        "objective_scale_max_abs_K": scale,
        "relative_residual": residual / scale if scale > 0 else float("nan"),
        "definition": "max|R^T K - (R^T K)^T| with K = (conf*w).T @ ref; the tangential "
                      "gradient of the superposition objective at the reported optimum",
    }


def degeneracy_margins(ref=None, n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """Gate G4: distance to every declared degenerate configuration.

    The candidate draft requires the degenerate domain be EXCLUDED by a declared
    policy rather than probed -- probing it is the package CI's section 3.4 job and
    charter section 1 forbids repeating it here. So this measures the distance to
    each one and the gate is a tripwire on those distances.

    The third margin is the one that belongs to arm A alone. The host's QCP route
    has no explicit SVD and therefore no 1/(sigma_i - sigma_j); the candidate's
    Kabsch/SVD route has both, and its sign(det) branch can only flip as the
    smallest singular value passes through zero. Two routes equivalent in VALUE are
    not equivalent in SINGULARITY STRUCTURE, and only a cross-algorithm comparison
    can see that.
    """
    fixture = build_superposition(n, seed)
    ref = fixture["ref"] if ref is None else np.asarray(ref, dtype=np.float64)
    conf, w = fixture["conf"], fixture["weights"]

    def aspect_ratio_centred(x):
        """Smallest over largest singular value of a centred cloud. Zero iff collinear."""
        sv = np.linalg.svd(x - x.mean(axis=0), compute_uv=False)
        return float(sv[-1]), float(sv[-1] / sv[0])

    ref_abs, ref_rel = aspect_ratio_centred(ref)
    conf_abs, conf_rel = aspect_ratio_centred(conf)
    h_matrix = (ref * w[:, None]).T @ conf
    singular = np.linalg.svd(h_matrix, compute_uv=False)
    rmsd_value = host_rmsd(ref, n, seed)
    cloud_scale = float(np.linalg.norm(ref - ref.mean(axis=0), axis=1).max())

    return {
        # EVERY MARGIN IS REPORTED BOTH WAYS AND GATED ON THE RELATIVE ONE. An absolute
        # Angstrom margin is not a distance to a degeneracy, it is a distance times a
        # coordinate scale this problem chose arbitrarily: doubling SUP_SCALE would
        # double every absolute margin while leaving the configuration exactly as close
        # to collinear as before. The dimensionless forms are the ones that mean
        # something, so those are what gate G4 grades.
        "collinearity_margin": min(ref_abs, conf_abs),
        "collinearity_margin_relative": min(ref_rel, conf_rel),
        "collinearity_margin_definition":
            "min over both clouds of the smallest singular value of the centred coordinates, "
            "absolute and divided by that cloud's largest singular value. Zero iff that cloud "
            "is collinear; the host returns a SILENT NaN there",
        "coincidence_margin_rmsd": rmsd_value,
        "coincidence_margin_relative": rmsd_value / cloud_scale,
        "cloud_scale": cloud_scale,
        "coincidence_margin_definition":
            "the RMSD itself, absolute and divided by the reference cloud's radius; sqrt is "
            "not differentiable at perfect superposition",
        "h_singular_values": singular.tolist(),
        "h_smallest_singular_value": float(singular[-1]),
        "h_smallest_singular_value_relative": float(singular[-1] / singular[0]),
        "h_min_singular_value_gap": float(np.min(np.diff(singular[::-1]))),
        "h_min_singular_value_gap_relative": float(np.min(np.diff(singular[::-1])) / singular[0]),
        "svd_margin_definition":
            "smallest singular value and smallest gap of H = (ref*w).T conf, absolute and "
            "divided by the largest. The SVD derivative rule carries 1/(sigma_i - sigma_j) and "
            "the sign(det) branch can only flip as sigma_3 crosses zero. ARM A ONLY -- the "
            "host's QCP route has neither, so this branch belongs to the implementation, not "
            "to the problem",
        "n_points": n,
        "identity_fallback_margin": n - 2,
        "identity_fallback_definition":
            "the host's evecprec cascade exhausts and silently returns the identity at N<=2",
    }


def alternative_convention_readings(n: int = SUP_N, seed: int = SUP_SEED) -> dict:
    """Spec D4: the align/qcprot convention divergence, PREDICTED then measured.

    align.rotation_matrix divides the weights by their mean before calling the same
    kernel. H therefore scales by 1/mean(w), which leaves U and Vt -- and so R --
    completely unchanged, while E0 and sum(lambda) both scale, so the RMSD scales by
    1/sqrt(mean w). The prediction is written down first and the measurement is put
    next to it, rather than the measurement being described afterwards as expected.
    """
    from MDAnalysis.analysis import align, rms

    fixture = build_superposition(n, seed)
    ref, conf, w = fixture["ref"], fixture["conf"], fixture["weights"]
    align_rotation, align_rmsd = align.rotation_matrix(ref, conf, weights=w)
    host = host_superposition(ref, n, seed)
    predicted = 1.0 / np.sqrt(w.mean())
    measured = align_rmsd / host["rmsd"]
    return {
        "prediction": "align normalises weights by their mean, so H scales by 1/mean(w): "
                      "R is UNCHANGED and RMSD scales by 1/sqrt(mean w)",
        "predicted_rmsd_ratio": float(predicted),
        "measured_rmsd_ratio": float(measured),
        "prediction_deviation": float(abs(measured - predicted)),
        "align_rmsd": float(align_rmsd),
        "qcprot_rmsd": host["rmsd"],
        "rotation_max_abs_difference": float(np.abs(np.asarray(align_rotation)
                                                    - host["rotation"]).max()),
        "rms_rmsd_centred": float(rms.rmsd(ref, conf, weights=w, superposition=True)),
        "rms_rmsd_note": "rms.rmsd centres its inputs and divides by sum(w); a third reading, "
                         "distinct from both, and not a defect in any of them",
    }
