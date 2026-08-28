"""Forward-mode AD for the post-extraction Flex ddG score-table objective.

This module deliberately starts *after* Rosetta has produced unweighted term
energies. It preserves the signs in Kortemme-Lab's public ``calc_ddg`` and does
not know how to run Rosetta, parse a PDB, or calculate a score term.
"""

from __future__ import division

import numpy as np


_STATE_CONTRAST = np.asarray([-1.0, 1.0, 1.0, -1.0], dtype=np.float64)


class _Dual(object):
    """Small dense forward-mode dual number used only inside this module."""

    __slots__ = ("value", "derivative")

    def __init__(self, value, derivative):
        self.value = float(value)
        self.derivative = np.asarray(derivative, dtype=np.float64)

    def __add__(self, other):
        other = _as_dual(other, self.derivative.size)
        return _Dual(self.value + other.value, self.derivative + other.derivative)

    __radd__ = __add__

    def __sub__(self, other):
        other = _as_dual(other, self.derivative.size)
        return _Dual(self.value - other.value, self.derivative - other.derivative)

    def __rsub__(self, other):
        other = _as_dual(other, self.derivative.size)
        return _Dual(other.value - self.value, other.derivative - self.derivative)

    def __mul__(self, other):
        other = _as_dual(other, self.derivative.size)
        return _Dual(self.value * other.value,
                     self.derivative * other.value + other.derivative * self.value)

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = _as_dual(other, self.derivative.size)
        if other.value == 0.0:
            raise ValueError("division by zero in score-table objective")
        return _Dual(self.value / other.value,
                     (self.derivative * other.value - other.derivative * self.value)
                     / (other.value * other.value))

    def __div__(self, other):  # Python 2 compatibility for archived workflows.
        return self.__truediv__(other)

    def __rtruediv__(self, other):
        other = _as_dual(other, self.derivative.size)
        return other.__truediv__(self)

    def __neg__(self):
        return _Dual(-self.value, -self.derivative)


def _as_dual(value, dimension):
    if isinstance(value, _Dual):
        return value
    return _Dual(value, np.zeros(dimension, dtype=np.float64))


def _finite_array(value, name):
    array = np.asarray(value, dtype=np.float64)
    if array.size == 0 or not np.all(np.isfinite(array)):
        raise ValueError("%s must contain at least one finite real value" % name)
    return array


def _validate_single(energies, weights):
    table = _finite_array(energies, "energies")
    coeff = _finite_array(weights, "weights").reshape(-1)
    if table.ndim != 3 or table.shape[1] != 4:
        raise ValueError("energies must have shape (trajectories, 4, terms)")
    if table.shape[2] != coeff.size:
        raise ValueError("weights length must equal the score-term dimension")
    if table.shape[0] == 0:
        raise ValueError("at least one trajectory is required")
    return table, coeff


def _dual_weights(weights):
    return [_Dual(weights[i], np.eye(weights.size, dtype=np.float64)[i])
            for i in range(weights.size)]


def flex_ddg_value_and_grad(energies, weights):
    """Return the Flex ddG trajectory mean and d(ddG)/d(score weights).

    ``energies[t, state, term]`` is an *unweighted* score-term energy. State
    order is fixed to ``bound_wt, unbound_wt, bound_mut, unbound_mut`` and the
    signs match the upstream ``calc_ddg`` implementation.
    """
    table, coeff = _validate_single(energies, weights)
    dual_weights = _dual_weights(coeff)
    total = _Dual(0.0, np.zeros(coeff.size, dtype=np.float64))
    for trajectory in table:
        for term in range(coeff.size):
            contrast = float(np.dot(_STATE_CONTRAST, trajectory[:, term]))
            total = total + dual_weights[term] * contrast
    result = total / float(table.shape[0])
    return {"value": result.value, "gradient": result.derivative}


def calibration_loss_and_grad(energies, weights, experimental_ddg):
    """Return mean ``0.5 * (predicted_ddG - target)**2`` and its gradient.

    ``energies`` has shape ``(cases, trajectories, 4, terms)``. All cases use
    the same score-term order and weight vector. The returned ``predictions``
    are the per-case trajectory means. This objective is intended for
    score-weight calibration, not for selecting mutations or running Rosetta.
    """
    batch = _finite_array(energies, "energies")
    targets = _finite_array(experimental_ddg, "experimental_ddg").reshape(-1)
    coeff = _finite_array(weights, "weights").reshape(-1)
    if batch.ndim != 4 or batch.shape[2] != 4:
        raise ValueError("energies must have shape (cases, trajectories, 4, terms)")
    if batch.shape[0] != targets.size:
        raise ValueError("experimental_ddg length must equal the case dimension")
    if batch.shape[1] == 0 or batch.shape[3] != coeff.size:
        raise ValueError("each case needs trajectories and weights must match terms")

    predictions = []
    residuals = []
    gradients = []
    for case in batch:
        value_grad = flex_ddg_value_and_grad(case, coeff)
        predictions.append(value_grad["value"])
        residuals.append(value_grad["value"] - targets[len(predictions) - 1])
        gradients.append(value_grad["gradient"])
    predictions = np.asarray(predictions, dtype=np.float64)
    residuals = np.asarray(residuals, dtype=np.float64)
    jacobian = np.asarray(gradients, dtype=np.float64)
    loss = 0.5 * float(np.mean(residuals * residuals))
    gradient = np.mean(residuals[:, None] * jacobian, axis=0)
    return {"value": loss, "gradient": gradient, "predictions": predictions,
            "jacobian": jacobian}

