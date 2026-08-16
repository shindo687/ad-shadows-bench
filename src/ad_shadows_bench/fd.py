"""The honest finite-difference baseline: central differences with a step scan.

Charter section 4's first hardening over the thouless fair contract. thouless uses a
fixed 1e-6 everywhere; this project has measured across five hosts that a global
step systematically convicts finite differences of an error that belongs to the
step, not to the method. So every step here is scanned per problem, per derivative
order, per quantity, and the whole scan is written into the frozen snapshot.

TWO OPTIMA ARE REPORTED, AND THE DIFFERENCE MATTERS

`oracle_tuned`  -- the step whose result is closest to the arm-C analytic value.
                   This gives the finite-difference arm STRICTLY MORE INFORMATION
                   than any practitioner has: it is told the answer and allowed to
                   pick the step that reproduces it. That is deliberate. A speed or
                   accuracy deficit reported against an oracle-tuned baseline is a
                   floor on how badly FD can do, not an artefact of a badly chosen
                   step, and it is the only way "we did not rig it against FD" can
                   be a measurement rather than an assurance.

`self_tuned`    -- the step chosen WITHOUT the oracle, by the self-consistency rule
                   a practitioner can actually apply: take the h whose result moves
                   least when h is refined one decade. Reported alongside, because
                   the oracle-tuned number answers "how good can FD be here" and
                   this one answers "how good would FD be in the workflow this
                   problem is adapted from". They are different questions and the
                   snapshot keeps them apart.

Both are descriptive. Neither is a gate: charter section 4 puts correctness on the
science gate and leaves the FD arm's accuracy as reported evidence.
"""

from __future__ import annotations

import numpy as np

#: Decade grid used for every scan in this repo unless a problem overrides it.
#: Deliberately wide on both ends: a scan that does not bracket its own minimum
#: cannot show that the minimum is a valley rather than an edge, and this project
#: has hit the degenerate "minimum is the largest step probed" case nine times
#: across three packages.
DEFAULT_STEPS = tuple(10.0 ** -k for k in range(1, 12))


def central_gradient(f, x0, h):
    """Central first difference of a scalar function of a vector. Shape (n,)."""
    x0 = np.asarray(x0, dtype=np.float64)
    out = np.zeros(x0.size, dtype=np.float64)
    for i in range(x0.size):
        xp, xm = x0.copy(), x0.copy()
        xp[i] += h
        xm[i] -= h
        out[i] = (f(xp) - f(xm)) / (2.0 * h)
    return out


def central_hessian(f, x0, h):
    """Central second difference of a scalar function of a vector. Shape (n, n).

    The diagonal uses the three-point second difference and the off-diagonal the
    four-point cross stencil. They are written separately on purpose: sharing a
    stencil between the two is a mistake this project has already made once, and it
    came out exactly 4x too large on the diagonal while still looking plausible.
    """
    x0 = np.asarray(x0, dtype=np.float64)
    n = x0.size
    f0 = f(x0)
    H = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        xp, xm = x0.copy(), x0.copy()
        xp[i] += h
        xm[i] -= h
        H[i, i] = (f(xp) - 2.0 * f0 + f(xm)) / (h * h)
    for i in range(n):
        for j in range(i + 1, n):
            a, b, c, d = (x0.copy() for _ in range(4))
            a[i] += h; a[j] += h
            b[i] += h; b[j] -= h
            c[i] -= h; c[j] += h
            d[i] -= h; d[j] -= h
            H[i, j] = H[j, i] = (f(a) - f(b) - f(c) + f(d)) / (4.0 * h * h)
    return H


def central_gradient_of_vector(f, x0, h):
    """Central first difference of a VECTOR-valued function of a vector. Shape (m, n).

    Used only by descriptive instrument comparisons, never by an arm: reaching a
    second derivative this way requires the host to ship a first analytic
    derivative, and the frozen no-AD arm must not assume a host does. Column j is
    the derivative with respect to x[j], so for f = velocity the result is the
    curvature in the same axis order the host returns it in.
    """
    x0 = np.asarray(x0, dtype=np.float64)
    columns = []
    for i in range(x0.size):
        xp, xm = x0.copy(), x0.copy()
        xp[i] += h
        xm[i] -= h
        columns.append((np.asarray(f(xp), dtype=np.float64)
                        - np.asarray(f(xm), dtype=np.float64)) / (2.0 * h))
    return np.stack(columns, axis=1)


def central_scalar_derivative(f, x0, h):
    """Central first difference of a scalar function of a scalar."""
    return (f(float(x0) + h) - f(float(x0) - h)) / (2.0 * h)


def _err(a, b):
    a = np.atleast_1d(np.asarray(a, dtype=np.float64))
    b = np.atleast_1d(np.asarray(b, dtype=np.float64))
    abs_err = float(np.max(np.abs(a - b)))
    scale = float(np.max(np.abs(b)))
    return abs_err, (abs_err / scale if scale > 0.0 else float("nan"))


def scan(estimator, reference, steps=DEFAULT_STEPS):
    """Run `estimator(h)` over the step grid and pick both optima.

    `estimator` returns the finite-difference estimate at step h (scalar or array).
    `reference` is the arm-C analytic value, used ONLY for the oracle-tuned optimum
    and for reporting; the self-tuned optimum never looks at it.

    Returns a dict carrying the full scan, so the snapshot has the evidence and not
    just the conclusion.
    """
    rows = []
    for h in steps:
        try:
            value = np.asarray(estimator(h), dtype=np.float64)
            abs_err, rel_err = _err(value, reference)
            rows.append({"h": float(h), "value": value.tolist(),
                         "abs_err_vs_analytic": abs_err,
                         "rel_err_vs_analytic": rel_err,
                         "status": "ok"})
        except Exception as exc:                   # noqa: BLE001
            rows.append({"h": float(h), "value": None,
                         "abs_err_vs_analytic": None, "rel_err_vs_analytic": None,
                         "status": "failed: %s" % (exc,)})

    ok = [r for r in rows if r["status"] == "ok"]
    if not ok:
        return {"steps_scanned": [float(h) for h in steps], "rows": rows,
                "oracle_tuned": None, "self_tuned": None,
                "status": "every step failed"}

    best = min(ok, key=lambda r: r["abs_err_vs_analytic"])

    # Self-consistency: how much does the estimate move when h is refined one
    # decade? Defined between consecutive successful rows, and attributed to the
    # COARSER of the pair, which is the one a practitioner would keep.
    moves = []
    for r, nxt in zip(ok, ok[1:]):
        delta, _ = _err(np.asarray(r["value"]), np.asarray(nxt["value"]))
        moves.append({"h": r["h"], "h_refined": nxt["h"],
                      "max_abs_move": delta})
    self_row = None
    if moves:
        chosen = min(moves, key=lambda m: m["max_abs_move"])
        self_row = next(r for r in ok if r["h"] == chosen["h"])
        self_row = dict(self_row, self_consistency_move=chosen["max_abs_move"])

    return {
        "steps_scanned": [float(h) for h in steps],
        "rows": rows,
        "oracle_tuned": {
            "h": best["h"], "value": best["value"],
            "abs_err_vs_analytic": best["abs_err_vs_analytic"],
            "rel_err_vs_analytic": best["rel_err_vs_analytic"],
            "meaning": ("step chosen by minimising the deviation from the arm-C "
                        "analytic value; the FD arm is given more information than "
                        "a practitioner has, deliberately, so this is a floor"),
            "minimum_is_interior": (best["h"] != ok[0]["h"] and best["h"] != ok[-1]["h"]),
        },
        "self_tuned": (
            None if self_row is None else {
                "h": self_row["h"], "value": self_row["value"],
                "abs_err_vs_analytic": self_row["abs_err_vs_analytic"],
                "rel_err_vs_analytic": self_row["rel_err_vs_analytic"],
                "self_consistency_move": self_row["self_consistency_move"],
                "meaning": ("step chosen WITHOUT the oracle, by minimising how much "
                            "the estimate moves under one decade of refinement -- "
                            "the rule a practitioner can actually apply"),
            }),
        "scan_note": ("if minimum_is_interior is false the scan did not bracket a "
                      "valley and the reported optimum is an edge of the grid, "
                      "which is a different and weaker statement"),
    }
