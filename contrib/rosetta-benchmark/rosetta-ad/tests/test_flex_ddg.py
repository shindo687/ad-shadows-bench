import unittest

import numpy as np

from rosetta_ad import calibration_loss_and_grad, flex_ddg_value_and_grad


def oracle_ddg(energies, weights):
    energies = np.asarray(energies, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    signed = energies[:, 2, :] - energies[:, 3, :] - energies[:, 0, :] + energies[:, 1, :]
    return float(np.mean(np.dot(signed, weights)))


class FlexDdGTest(unittest.TestCase):
    def setUp(self):
        self.energies = np.asarray([
            [[-2.0, 0.5, 1.0], [-1.0, 0.4, 0.5], [-1.4, 0.8, 0.7], [-0.8, 0.2, 0.2]],
            [[-1.8, 0.6, 1.1], [-0.9, 0.3, 0.4], [-1.2, 0.7, 0.8], [-0.7, 0.1, 0.3]],
        ])
        self.weights = np.asarray([1.2, -0.4, 0.7])

    def test_value_and_gradient_match_independent_oracle(self):
        result = flex_ddg_value_and_grad(self.energies, self.weights)
        self.assertAlmostEqual(result["value"], oracle_ddg(self.energies, self.weights), places=14)
        signed = self.energies[:, 2, :] - self.energies[:, 3, :] - self.energies[:, 0, :] + self.energies[:, 1, :]
        np.testing.assert_allclose(result["gradient"], np.mean(signed, axis=0), rtol=0, atol=1e-14)

    def test_calibration_gradient_matches_central_fd(self):
        batch = np.stack([self.energies, self.energies + 0.13], axis=0)
        targets = np.asarray([0.3, -0.2])
        result = calibration_loss_and_grad(batch, self.weights, targets)
        h = 1e-6
        fd = []
        for index in range(self.weights.size):
            plus = self.weights.copy(); plus[index] += h
            minus = self.weights.copy(); minus[index] -= h
            fd.append((calibration_loss_and_grad(batch, plus, targets)["value"] -
                       calibration_loss_and_grad(batch, minus, targets)["value"]) / (2.0 * h))
        np.testing.assert_allclose(result["gradient"], fd, rtol=1e-8, atol=1e-10)

    def test_state_sign_mutation_changes_value(self):
        reference = flex_ddg_value_and_grad(self.energies, self.weights)["value"]
        mutated = self.energies.copy()
        mutated[:, [0, 2], :] = mutated[:, [2, 0], :]
        changed = flex_ddg_value_and_grad(mutated, self.weights)["value"]
        self.assertNotEqual(reference, changed)

    def test_shape_and_finite_validation(self):
        with self.assertRaises(ValueError):
            flex_ddg_value_and_grad(self.energies[:, :3], self.weights)
        with self.assertRaises(ValueError):
            flex_ddg_value_and_grad(self.energies, [1.0, 2.0])
        with self.assertRaises(ValueError):
            flex_ddg_value_and_grad(np.full_like(self.energies, np.nan), self.weights)
        with self.assertRaises(ValueError):
            calibration_loss_and_grad(self.energies[None], self.weights, [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()

