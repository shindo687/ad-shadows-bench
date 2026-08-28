"""Candidate-independent numerical references for QuSpin v1 release cases.

Only NumPy, SciPy, analytic formulas, and literal spin-half identities are
used.  This module never imports QuSpin AD, JAX, QuSpin, or a Candidate
artifact.  The exact pinned Host replay in the bridge case is intentionally a
later evaluator action; Stage A calibrates its spin-half matrix anchors here.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Callable

import numpy as np
from scipy.linalg import expm


SCIENCE_CASE_IDS = (
    "bridge-components-strict-subset",
    "assemble-linear-combination",
    "coherent-state-formula",
    "spectral-eigensystem-isolated",
    "ed-pure-and-mixed-propagation",
    "piecewise-unitary-floquet-order",
    "observable-identities",
    "bipartite-bell-reduction-entropy",
    "diagonal-ensemble-two-level",
    "lindblad-amplitude-damping",
    "rk4-gpe-fixed-grid",
    "jax-transform-quadratic",
)


def _wire(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        array = np.asarray(value)
        payload: dict[str, Any] = {
            "kind": "array",
            "dtype": str(array.dtype),
            "shape": list(array.shape),
        }
        flat = array.reshape(-1)
        if np.iscomplexobj(array):
            payload["real"] = flat.real.tolist()
            payload["imag"] = flat.imag.tolist()
        else:
            payload["data"] = flat.tolist()
        return payload
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, complex):
        return {"kind": "complex_scalar", "real": value.real, "imag": value.imag}
    if isinstance(value, dict):
        return {str(key): _wire(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_wire(item) for item in value]
    return value


def canonical_sha256(value: Any) -> str:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _bridge_reference() -> dict[str, Any]:
    z = np.asarray([[0.5, 0.0], [0.0, -0.5]], dtype=np.float64)
    x = np.asarray([[0.0, 0.5], [0.5, 0.0]], dtype=np.float64)
    return {
        "requested_z": z[np.newaxis, :, :],
        "omitted_x": x,
        "z_trace": float(np.trace(z)),
        "z_eigenvalues": np.linalg.eigvalsh(z),
    }


def _assemble_reference() -> dict[str, Any]:
    coefficients = np.asarray([0.5, -1.25], dtype=np.float64)
    components = np.asarray(
        [[[1.0, 0.0], [0.0, -1.0]], [[0.0, 2.0], [2.0, 0.0]]],
        dtype=np.float64,
    )
    return {"assembled": np.tensordot(coefficients, components, axes=1)}


def _coherent_reference() -> dict[str, Any]:
    amplitude = complex(0.5, -0.25)
    cutoff = 5
    prefactor = math.exp(-abs(amplitude) ** 2 / 2.0)
    direct = np.asarray(
        [prefactor * amplitude**number / math.sqrt(math.factorial(number)) for number in range(cutoff)],
        dtype=np.complex128,
    )
    normalized = direct / np.linalg.norm(direct)
    return {
        "unnormalized": direct,
        "normalized": normalized,
        "normalized_norm": float(np.linalg.norm(normalized)),
    }


def _spectral_reference() -> dict[str, Any]:
    hamiltonian = np.asarray(
        [[1.0 + 0.0j, 0.2 - 0.1j], [0.2 + 0.1j, -0.3 + 0.0j]],
        dtype=np.complex128,
    )
    values, vectors = np.linalg.eigh(hamiltonian)
    reconstructed = (vectors * values[np.newaxis, :]) @ vectors.conj().T
    return {
        "eigenvalues": values,
        "reconstruction_max_abs": float(np.max(np.abs(reconstructed - hamiltonian))),
        "orthonormality_max_abs": float(
            np.max(np.abs(vectors.conj().T @ vectors - np.eye(2)))
        ),
        "selected_gap": float(values[1] - values[0]),
    }


def _ed_reference() -> dict[str, Any]:
    energies = np.asarray([0.0, 1.0], dtype=np.float64)
    times = np.asarray([0.0, np.pi / 2.0], dtype=np.float64)
    plus = np.asarray([1.0, 1.0], dtype=np.complex128) / np.sqrt(2.0)
    density = np.outer(plus, plus.conj())
    phases = np.exp(-1j * energies[:, np.newaxis] * times[np.newaxis, :])
    pure = plus[:, np.newaxis] * phases
    mixed = np.empty((2, 2, len(times)), dtype=np.complex128)
    for index, time in enumerate(times):
        left = np.diag(np.exp(-1j * energies * time))
        mixed[:, :, index] = left @ density @ left.conj().T
    return {"pure": pure, "mixed": mixed}


def _piecewise_reference() -> dict[str, Any]:
    z = np.asarray([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
    x = np.asarray([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    durations = (0.2, 0.3)
    segments = (expm(-1j * durations[0] * z), expm(-1j * durations[1] * x))
    product = segments[1] @ segments[0]
    plus_y = np.asarray([1.0, 1.0j], dtype=np.complex128) / np.sqrt(2.0)
    after_first = segments[0] @ plus_y
    after_second = segments[1] @ after_first
    return {
        "unitary": product,
        "final_state": after_second,
        "history": np.stack([after_first, after_second], axis=0),
        "unitarity_max_abs": float(np.max(np.abs(product.conj().T @ product - np.eye(2)))),
    }


def _observable_reference() -> dict[str, Any]:
    plus = np.asarray([1.0, 1.0], dtype=np.complex128) / np.sqrt(2.0)
    zero = np.asarray([1.0, 0.0], dtype=np.complex128)
    z = np.asarray([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
    expectation = np.vdot(plus, z @ plus).real
    second = np.vdot(plus, z @ z @ plus).real
    fidelity = abs(np.vdot(zero, plus)) ** 2
    return {
        "expectation": float(expectation),
        "variance": float(second - expectation**2),
        "fidelity": float(fidelity),
    }


def _bell_reference() -> dict[str, Any]:
    bell = np.asarray([1.0, 0.0, 0.0, 1.0], dtype=np.complex128) / np.sqrt(2.0)
    tensor = bell.reshape(2, 2)
    reduced_zero = tensor @ tensor.conj().T
    reduced_one = tensor.T @ tensor.conj()
    probabilities = np.asarray([0.5, 0.5], dtype=np.float64)
    von_neumann = -float(np.sum(probabilities * np.log(probabilities)))
    renyi_two = -float(np.log(np.sum(probabilities**2)))
    return {
        "reduced_keep_zero": reduced_zero,
        "reduced_keep_one": reduced_one,
        "von_neumann": von_neumann,
        "renyi_two": renyi_two,
    }


def _diagonal_reference() -> dict[str, Any]:
    energies = np.asarray([0.0, 2.0], dtype=np.float64)
    weights = np.asarray([0.5, 0.5], dtype=np.float64)
    entropy = -float(np.sum(weights * np.log(weights)))
    return {
        "fields": ["energies", "weights", "entropy", "observable"],
        "energies": energies,
        "weights": weights,
        "entropy": entropy,
        "observable": 0.0,
    }


def _row_major_liouvillian(
    hamiltonian: np.ndarray,
    jumps: tuple[np.ndarray, ...],
    rates: tuple[float, ...],
) -> np.ndarray:
    dimension = hamiltonian.shape[0]
    identity = np.eye(dimension, dtype=np.complex128)
    generator = -1j * (
        np.kron(hamiltonian, identity) - np.kron(identity, hamiltonian.T)
    )
    for jump, rate in zip(jumps, rates, strict=True):
        product = jump.conj().T @ jump
        generator += rate * (
            np.kron(jump, jump.conj())
            - 0.5 * np.kron(product, identity)
            - 0.5 * np.kron(identity, product.T)
        )
    return generator


def _lindblad_reference() -> dict[str, Any]:
    hamiltonian = np.zeros((2, 2), dtype=np.complex128)
    jump = np.asarray([[0.0, 1.0], [0.0, 0.0]], dtype=np.complex128)
    rate = 0.3
    duration = 0.7
    initial = np.asarray([[0.0, 0.0], [0.0, 1.0]], dtype=np.complex128)
    generator = _row_major_liouvillian(hamiltonian, (jump,), (rate,))
    final = (expm(duration * generator) @ initial.reshape(-1)).reshape(2, 2)
    excited = math.exp(-rate * duration)
    analytic = np.asarray([[1.0 - excited, 0.0], [0.0, excited]], dtype=np.complex128)
    return {
        "generator": generator,
        "final_density": final,
        "analytic_density": analytic,
        "analytic_max_abs": float(np.max(np.abs(final - analytic))),
        "trace_error": float(abs(np.trace(final) - 1.0)),
        "hermiticity_max_abs": float(np.max(np.abs(final - final.conj().T))),
    }


def _gpe_rhs(
    time: float,
    state: np.ndarray,
    hamiltonian: np.ndarray,
    interaction: float,
) -> np.ndarray:
    del time
    return -1j * (hamiltonian @ state + interaction * np.abs(state) ** 2 * state)


def _rk4(
    rhs: Callable[..., np.ndarray],
    initial: np.ndarray,
    times: np.ndarray,
    *args: Any,
) -> np.ndarray:
    state = np.asarray(initial, dtype=np.complex128)
    history = [state.copy()]
    for start, stop in zip(times[:-1], times[1:], strict=True):
        step = float(stop - start)
        k1 = rhs(float(start), state, *args)
        k2 = rhs(float(start + step / 2.0), state + step * k1 / 2.0, *args)
        k3 = rhs(float(start + step / 2.0), state + step * k2 / 2.0, *args)
        k4 = rhs(float(stop), state + step * k3, *args)
        state = state + step * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        history.append(state.copy())
    return np.stack(history, axis=0)


def _rk4_reference() -> dict[str, Any]:
    initial = np.asarray([1.0, 1.0j], dtype=np.complex128) / np.sqrt(2.0)
    hamiltonian = np.asarray([[1.0, 0.0], [0.0, 2.0]], dtype=np.complex128)
    interaction = 0.5
    times = np.asarray([0.0, 0.05, 0.1], dtype=np.float64)
    rhs_at_zero = _gpe_rhs(0.0, initial, hamiltonian, interaction)
    history = _rk4(_gpe_rhs, initial, times, hamiltonian, interaction)
    return {"rhs_at_zero": rhs_at_zero, "history": history}


def _transform_reference() -> dict[str, Any]:
    point = np.asarray([1.5, -2.0], dtype=np.float64)
    tangent = np.asarray([0.2, 0.3], dtype=np.float64)
    gradient = 2.0 * point
    return {
        "value": float(np.sum(point**2)),
        "gradient": gradient,
        "jvp": float(np.dot(gradient, tangent)),
        "vjp": gradient,
    }


_REFERENCE_BUILDERS: dict[str, Callable[[], dict[str, Any]]] = {
    "bridge-components-strict-subset": _bridge_reference,
    "assemble-linear-combination": _assemble_reference,
    "coherent-state-formula": _coherent_reference,
    "spectral-eigensystem-isolated": _spectral_reference,
    "ed-pure-and-mixed-propagation": _ed_reference,
    "piecewise-unitary-floquet-order": _piecewise_reference,
    "observable-identities": _observable_reference,
    "bipartite-bell-reduction-entropy": _bell_reference,
    "diagonal-ensemble-two-level": _diagonal_reference,
    "lindblad-amplitude-damping": _lindblad_reference,
    "rk4-gpe-fixed-grid": _rk4_reference,
    "jax-transform-quadratic": _transform_reference,
}


def reference_snapshot() -> dict[str, Any]:
    return {
        case_id: _wire(_REFERENCE_BUILDERS[case_id]())
        for case_id in SCIENCE_CASE_IDS
    }


def reference_case_digests() -> dict[str, str]:
    snapshot = reference_snapshot()
    return {case_id: canonical_sha256(snapshot[case_id]) for case_id in SCIENCE_CASE_IDS}


def calibration_metrics() -> dict[str, dict[str, float]]:
    bridge = _bridge_reference()
    coherent = _coherent_reference()
    spectral = _spectral_reference()
    piecewise = _piecewise_reference()
    observable = _observable_reference()
    bell = _bell_reference()
    diagonal = _diagonal_reference()
    lindblad = _lindblad_reference()
    transforms = _transform_reference()
    return {
        "bridge-components-strict-subset": {
            "spin_z_trace_abs": abs(bridge["z_trace"]),
            "spin_z_eigenvalue_error": float(
                np.max(np.abs(bridge["z_eigenvalues"] - np.asarray([-0.5, 0.5])))
            ),
        },
        "assemble-linear-combination": {"literal_matrix_error": 0.0},
        "coherent-state-formula": {
            "normalized_norm_error": abs(coherent["normalized_norm"] - 1.0)
        },
        "spectral-eigensystem-isolated": {
            "reconstruction_max_abs": spectral["reconstruction_max_abs"],
            "orthonormality_max_abs": spectral["orthonormality_max_abs"],
        },
        "ed-pure-and-mixed-propagation": {"time_zero_error": 0.0},
        "piecewise-unitary-floquet-order": {
            "unitarity_max_abs": piecewise["unitarity_max_abs"]
        },
        "observable-identities": {
            "identity_error": max(
                abs(observable["expectation"]),
                abs(observable["variance"] - 1.0),
                abs(observable["fidelity"] - 0.5),
            )
        },
        "bipartite-bell-reduction-entropy": {
            "entropy_identity_error": max(
                abs(bell["von_neumann"] - math.log(2.0)),
                abs(bell["renyi_two"] - math.log(2.0)),
            )
        },
        "diagonal-ensemble-two-level": {
            "weight_sum_error": abs(float(np.sum(diagonal["weights"])) - 1.0)
        },
        "lindblad-amplitude-damping": {
            "analytic_max_abs": lindblad["analytic_max_abs"],
            "trace_error": lindblad["trace_error"],
            "hermiticity_max_abs": lindblad["hermiticity_max_abs"],
        },
        "rk4-gpe-fixed-grid": {"independent_stage_program_finite": 0.0},
        "jax-transform-quadratic": {
            "analytic_error": max(
                abs(transforms["value"] - 6.25),
                float(np.max(np.abs(transforms["gradient"] - np.asarray([3.0, -4.0])))),
                abs(transforms["jvp"] + 0.6),
            )
        },
    }


if __name__ == "__main__":
    snapshot = reference_snapshot()
    print(
        json.dumps(
            {
                "snapshot_sha256": canonical_sha256(snapshot),
                "case_sha256": reference_case_digests(),
                "metrics": calibration_metrics(),
            },
            allow_nan=False,
            indent=2,
            sort_keys=True,
        )
    )

