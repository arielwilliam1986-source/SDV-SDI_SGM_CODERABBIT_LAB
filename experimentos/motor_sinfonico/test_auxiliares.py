"""Oráculos de máscaras en celdas STFT, sin archivos de audio."""
import unittest

import numpy as np

from auxiliares import auxiliary_mask, coverage_report, keep_with_support, representations
from mascaras import EPS, POWER


class AuxiliaryTest(unittest.TestCase):
    def test_coverage_partial_and_cancellation_by_channel(self):
        mix = np.zeros((2, 1, 4), dtype=complex)
        first = np.array([[[0, 0, 1, 1]], [[1, 1, 1, 1]]], dtype=complex)
        second = np.array([[[0, 1, -1, 1]], [[1, 1, 1, 1]]], dtype=complex)
        for variant, policy, expected in (
            ("S", "estricta", [False, False, False, True]),
            ("S", "renormalizada", [False, True, False, True]),
            ("M", "estricta", [False, False, True, True]),
            ("M", "renormalizada", [False, True, True, True]),
        ):
            with self.subTest(variant=variant, policy=policy):
                mask, valid, counts = auxiliary_mask(mix, first, second, variant, policy)
                np.testing.assert_array_equal(valid[:, 0], [expected, [True] * 4])
                np.testing.assert_array_equal(mask[valid], .5)
                report = coverage_report(counts, 4, variant)
                self.assertEqual(report["L"]["primera"], {"celdas": 2, "porcentaje": 50})
                self.assertEqual(report["L"]["segunda"]["celdas"], 3)
                self.assertEqual(report["L"]["interseccion"]["celdas"], 2)
                self.assertEqual(report["L"]["apoyo"]["celdas"], sum(expected))
                self.assertEqual(report["R"]["apoyo"]["celdas"], 4)
                keep = keep_with_support(np.full(mix.shape, .8), mask, valid, .25)
                np.testing.assert_allclose(keep[~valid], .2, atol=1e-12, rtol=0)
                np.testing.assert_allclose(keep[valid], .275, atol=1e-12, rtol=0)

    def test_complex_reconstruction_and_nonlinear_mean(self):
        values = {name: np.array([[[value]]], dtype=complex) for name, value in (
            ("reverb/B", 0), ("reverb/A", .5+.25j), ("reverb/D", .25j),
            ("karaoke/E", 0), ("karaoke/C", .25-.25j), ("karaoke/D", .25+.25j),
        )}
        for group in ("reverb", "karaoke"):
            first, second = representations(group, values.__getitem__)
            self.assertEqual(second.item(), .5)
            for variant, expected in (("S", 1/(1+3**POWER)), ("M", .25)):
                mask, valid, _ = auxiliary_mask(np.ones_like(first), first, second,
                                                variant, "estricta")
                self.assertTrue(valid.item())
                self.assertAlmostEqual(mask.item(), expected, delta=1e-12)

    def test_threshold_and_nonfinite(self):
        mix = np.zeros((1, 1, 2), dtype=complex)
        edge = (EPS / 2)**(1 / POWER)
        guide = np.array([[[edge * (1-1e-6), edge * (1+1e-6)]]], dtype=complex)
        _, valid, _ = auxiliary_mask(mix, guide, guide, "S", "estricta")
        np.testing.assert_array_equal(valid, [[[False, True]]])
        for bad in (np.nan, np.inf):
            with self.assertRaises(ValueError):
                auxiliary_mask(mix, np.full_like(mix, bad), guide, "M", "estricta")
        with self.assertRaises(FloatingPointError):
            huge = np.full_like(mix, 1e250)
            auxiliary_mask(mix, huge, huge, "M", "estricta")


if __name__ == "__main__":
    unittest.main()
