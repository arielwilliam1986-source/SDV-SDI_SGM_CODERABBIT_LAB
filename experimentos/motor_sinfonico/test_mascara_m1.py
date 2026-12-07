"""Oráculos de M1 sobre espectros sintéticos; la referencia se fija en Git."""

import ast
import itertools
import math
from pathlib import Path
import subprocess
import unittest

import numpy as np

from mascara_m1 import _smooth_frequency, own_consensus


ATOL = 1e-12
REFERENCE = ("9b8e7909042b79000efd336e6c888cb77c1ebf3c:"
             "experimentos/v2_evaluaciones/elis/motor/motor_base.py")


def spectra(vocal, instrumental):
    return list(zip(vocal, instrumental, strict=True))


class OwnConsensusTest(unittest.TestCase):
    def test_coverage_medians_and_weighted_centers(self):
        cases = [([], 0.), ([1.], 1.), ([0., 2.], 1.),
                 ([0., 0., 3.], 1/3), ([0., 0., 2., 4.], 8/7)]
        v, i = np.zeros((4, 2, 3, len(cases))), np.zeros((4, 2, 3, len(cases)))
        for t, (logits, _) in enumerate(cases):
            for j, ell in enumerate(logits):
                v[j, :, :, t] = (1 + 1e-10) * math.exp(ell) - 1e-10
                i[j, :, :, t] = 1.
        mask, valid = own_consensus(spectra(v, i))
        np.testing.assert_array_equal(valid[0, 0], [False, True, True, True, True])
        self.assertTrue(np.all(mask[:, :, 0] == .5))
        expected = [1/(1 + math.exp(-1.8 * g)) for _, g in cases]
        np.testing.assert_allclose(mask, np.broadcast_to(expected, mask.shape), atol=ATOL, rtol=0)

    def test_energy_gate_and_sigmoid_limits(self):
        # Dos amplitudes alrededor de la frontera para un par vocal puro.
        edge = np.float64((1e-10)**(1/1.8))
        low, high = edge * (1 - 1e-12), edge * (1 + 1e-12)
        v = np.zeros((4, 2, 1, 4))
        i = np.zeros_like(v)
        v[0] = [low, high, 1., 0.]
        i[0, :, :, 3] = 1.
        mask, valid = own_consensus(spectra(v, i))
        np.testing.assert_array_equal(valid[0, 0], [False, True, True, True])
        self.assertEqual(mask[0, 0, 0], .5)
        self.assertGreater(mask[0, 0, 1], .5)
        np.testing.assert_allclose(mask[:, :, 2], 1/(1 + math.exp(-40)), atol=ATOL, rtol=0)
        # Tolerancia relativa: detecta omitir el recorte cerca de cero.
        np.testing.assert_allclose(mask[:, :, 3], 1/(1 + math.exp(40)), atol=0, rtol=ATOL)

    def test_strict_threshold_at_equality(self):
        # Suma exactamente igual al EPS en el dtype utilizado por el motor.
        v = np.zeros((4, 2, 1, 1))
        i = np.zeros_like(v)
        a = np.float64((.5e-10)**(1/1.8))
        candidates = [a]
        for toward in (0., np.inf):
            x = a
            for _ in range(32):
                x = np.nextafter(x, toward)
                candidates.append(x)
        a, b = next((x, y) for x, y in itertools.product(candidates, repeat=2)
                    if np.power(x, 1.8) + np.power(y, 1.8) == 1e-10)
        v[0], i[0] = a, b
        mask, valid = own_consensus(spectra(v, i))
        self.assertFalse(valid.any())
        self.assertTrue(np.all(mask == .5))

    def test_frequency_edges_and_holes(self):
        raw = np.array([.2, .8, .99, .6]).reshape(1, 4, 1)
        valid = np.array([True, True, False, True]).reshape(raw.shape)
        smoothed = _smooth_frequency(raw, valid)
        np.testing.assert_allclose(smoothed.ravel(), [.35, .60, .50, .60], atol=ATOL, rtol=0)
        self.assertEqual(smoothed[0, 2, 0], .5)
        np.testing.assert_array_equal(_smooth_frequency(raw[:, :1], valid[:, :1]), raw[:, :1])

    def test_permutations_and_channel_time_isolation(self):
        rng = np.random.default_rng(291)
        v, i = rng.uniform(.1, 2, (2, 4, 2, 7, 5))
        v[0, :, 2], i[0, :, 2] = 0., 0.
        mask, valid = own_consensus(spectra(v, i))
        for order in itertools.permutations(range(4)):
            permuted, flags = own_consensus(spectra(v[list(order)], i[list(order)]))
            np.testing.assert_array_equal(flags, valid)
            np.testing.assert_allclose(permuted, mask, atol=ATOL, rtol=0)
        v[:, 0, :, 1], i[:, 0, :, 1] = 1., 0.
        changed, _ = own_consensus(spectra(v, i))
        self.assertTrue(np.any(changed[0, :, 1] != mask[0, :, 1]))
        np.testing.assert_array_equal(changed[1], mask[1])
        np.testing.assert_array_equal(changed[0, :, [0, 2, 3, 4]], mask[0, :, [0, 2, 3, 4]])
        self.assertTrue(np.isfinite(changed).all() and ((0 <= changed) & (changed <= 1)).all())

    def test_nonfinite_is_rejected(self):
        v = np.ones((4, 2, 3, 2), dtype=complex)
        for invalid in (np.nan, np.inf, complex(0, -np.inf)):
            for side in (0, 1):
                inputs = [v.copy(), v.copy()]
                inputs[side][3, 1, 2, 0] = invalid
                with self.subTest(invalid=invalid, side=side), self.assertRaisesRegex(ValueError, "NaN"):
                    own_consensus(spectra(*inputs))

    def test_dual_v2_equivalence_only_with_full_coverage(self):
        source = subprocess.check_output(["git", "show", REFERENCE], text=True,
                                         cwd=Path(__file__).resolve().parent)
        fn = next(n for n in ast.parse(source).body
                  if isinstance(n, ast.FunctionDef) and n.name == "own_mask")
        scope = {"np": np}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), REFERENCE, "exec"), scope)
        rng = np.random.default_rng(123)
        v, i = (rng.uniform(.1, 5., (2, 4, 2, 11, 5))
                * np.exp(1j * rng.uniform(-math.pi, math.pi, (2, 4, 2, 11, 5))))
        mask, valid = own_consensus(spectra(v, i))
        self.assertTrue(valid.all())
        np.testing.assert_allclose(mask, scope["own_mask"](v, i, 1.8), atol=ATOL, rtol=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
