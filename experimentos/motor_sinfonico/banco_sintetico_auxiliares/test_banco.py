import unittest
import numpy as np
from banco import (ABS_EPS, W_EPS, channel_metrics, evaluate, fixed_fusion,
                   project, report, w_mask)
from fixtures import cases, one_cell

ATOL = 1e-12

class FixturesTests(unittest.TestCase):
    def setUp(self):
        self.cases = cases()

    def val(self, case, name, method="W", c=0):
        return evaluate(self.cases[case])["candidatas"][name]["metodos"][method]["mascara_objetivo"][c][0][0]

    def test_F1(self):
        self.assertAlmostEqual(self.val("F1", "C"), .5, delta=ATOL)
        self.assertLess(self.val("F1", "E"), .5)
        self.assertAlmostEqual(self.val("F1", "C", "proyeccion"), .5, delta=ATOL)
    def test_F2(self):
        self.assertAlmostEqual(self.val("F2", "D_K"), .5, delta=ATOL)
        self.assertLess(self.val("F2", "E"), .5)
    def test_F3(self):
        self.assertAlmostEqual(self.val("F3", "E"), .5, delta=ATOL)
        for name in ("C", "D_K", "K"):
            self.assertLess(self.val("F3", name), .5)
    def test_F4(self):
        self.assertAlmostEqual(self.val("F4", "K"), .5, delta=ATOL)
        for name in ("C", "D_K", "E"):
            self.assertLess(self.val("F4", name), .5)
    def test_F5(self):
        self.assertAlmostEqual(self.val("F5", "A-B"), .5, delta=ATOL)
        self.assertAlmostEqual(self.val("F5", "R+"), .5, delta=ATOL)
        self.assertLess(self.val("F5", "B"), .5)
    def test_F6(self):
        self.assertAlmostEqual(self.val("F6", "D_R"), .5, delta=ATOL)
        self.assertLess(self.val("F6", "B"), .5)
        self.assertAlmostEqual(self.val("F6", "R+"), self.val("F6", "B"), delta=ATOL)
    def test_F7(self):
        self.assertAlmostEqual(self.val("F7", "B"), .5, delta=ATOL)
        self.assertGreater(self.val("F7", "R+"), .5)
    def test_F8(self):
        self.assertAlmostEqual(self.val("F8", "R+"), .5, delta=ATOL)
        self.assertLess(self.val("F8", "B"), .5)
    def test_F9(self):
        r = evaluate(self.cases["F9"])
        self.assertEqual(r["contradiccion"], "CONTRADICCION")
        self.assertEqual(r["control_abstencion"]["estado"], "ABSTENER")
        self.assertAlmostEqual(r["diferencias"]["K_vs_E"][0][0][0][0], -1, delta=ATOL)
    def test_F10(self):
        a, b = (evaluate(self.cases[n]) for n in ("F10_normal", "F10_invertida"))
        for item, plus, minus in ((a, 0, .6), (b, .6, 0)):
            self.assertAlmostEqual(item["diferencias"]["R+_vs_B"][0][0][0][0], plus, delta=ATOL)
            self.assertAlmostEqual(item["diferencias"]["R-_vs_B"][0][0][0][0], minus, delta=ATOL)
    def test_F11(self):
        x, good, bad = one_cell(1), one_cell(.5), one_cell(.2)
        two, n2 = fixed_fusion(x, [good, bad])
        four, n4 = fixed_fusion(x, [good, bad, bad, bad])
        self.assertAlmostEqual(two[0,0,0], .288093112044, delta=ATOL)
        self.assertAlmostEqual(four[0,0,0], .182139668066, delta=ATOL)
        self.assertEqual((n2[0,0,0], n4[0,0,0]), (2,4))
        self.assertGreater(abs(four[0,0,0]-.5), abs(two[0,0,0]-.5))
    def test_F12(self):
        for x, y in (("R+", "B"), ("K", "E")):
            self.assertAlmostEqual(self.val("F12", x), self.val("F12", y), delta=ATOL)
        mask, count = fixed_fusion(one_cell(1), [one_cell(.5), one_cell(.5)])
        self.assertAlmostEqual(mask[0,0,0], .5, delta=ATOL)
        self.assertEqual(count[0,0,0], 2)
    def test_estereo_fuentes_y_aislamiento(self):
        case = self.cases["ESTEREO"]
        r = evaluate(case)
        self.assertAlmostEqual(r["oraculo"]["vocal"][0][0][0], .5, delta=ATOL)
        self.assertEqual(r["oraculo"]["vocal"][0][1][0], 1)
        self.assertIsNone(r["oraculo"]["vocal"][1][1][0])
        self.assertEqual(r["oraculo"]["estado_L_R"], ["EVALUABLE", "PARCIALMENTE_EVALUABLE"])
        new = cases()["ESTEREO"]
        new["guides"]["C"][0] *= 2
        changed = evaluate(new)
        self.assertEqual(r["candidatas"]["C"]["metodos"]["W"]["por_canal"][1],
                         changed["candidatas"]["C"]["metodos"]["W"]["por_canal"][1])
        self.assertNotEqual(r["candidatas"]["C"]["metodos"]["W"]["por_canal"][0],
                            changed["candidatas"]["C"]["metodos"]["W"]["por_canal"][0])
    def test_fase(self):
        self.assertAlmostEqual(self.val("FASE", "C", "proyeccion"), .5, delta=ATOL)
        self.assertAlmostEqual(self.val("FASE", "E", "proyeccion"), 0, delta=ATOL)
        self.assertAlmostEqual(self.val("FASE", "E"), .190233430421, delta=ATOL)

class NumericsTests(unittest.TestCase):
    def test_projection_complements_and_clipping(self):
        x = one_cell(.25); v = one_cell(1); i = one_cell(-.75)
        raw, clip, valid, _, _ = project(x, v)
        other, otherclip, _, _, _ = project(x, i)
        np.testing.assert_allclose(raw, 4, atol=ATOL)
        np.testing.assert_allclose(other, -3, atol=ATOL)
        np.testing.assert_allclose(clip+otherclip, 1, atol=ATOL)
        self.assertTrue(valid.all())
    def test_all_zero_mix_no_scores(self):
        case = cases()["F1"]
        case["v"] = one_cell(1); case["i"] = one_cell(-1)
        r = evaluate(case)
        self.assertEqual(r["oraculo"]["estado_L_R"], ["NO_EVALUABLE"]*2)
        self.assertEqual(r["oraculo"]["energia_referencia_L_R"], [0, 0])
        reasons = r["candidatas"]["C"]["metodos"]["W"]["abstenciones_por_celda"]
        self.assertIn("X_ENERGIA_INSUFICIENTE", reasons[0]["motivos"])
        m = r["candidatas"]["C"]["metodos"]["W"]
        self.assertIsNone(m["mascara_vocal"][0][0][0])
        self.assertIsNone(m["por_canal"][0]["error_fuente_v_suma"])
        self.assertEqual(m["cobertura_L_R"][0]["estado"], "ABSTENER")
        self.assertEqual(m["conjunto"]["canales_incluidos"], [])
    def test_invalid_and_overflow(self):
        x, g = one_cell(1), one_cell(.5)
        x[0,0,0] = np.inf
        g[1,0,0] = np.nan
        _, _, valid, _, _ = project(x, g)
        _, wvalid = w_mask(x, g)
        self.assertFalse(valid.any())
        self.assertFalse(wvalid.any())
        x = one_cell(1e308)
        _, _, valid, _, state = project(x, one_cell(1))
        self.assertFalse(valid.any())
        self.assertEqual(state, ["NO_EVALUABLE"]*2)
    def test_projection_limited_counts_by_candidate_and_channel(self):
        result = evaluate(cases()["ESTEREO"])
        for name, raw, clipped in (("E", 4, 1), ("B", -3, 0)):
            with self.subTest(candidate=name):
                candidate = result["candidatas"][name]
                projection = candidate["metodos"]["proyeccion"]
                self.assertEqual(candidate["proyeccion_sin_acotar"][0][1][0], raw)
                self.assertEqual(projection["mascara_objetivo"][0][1][0], clipped)
                coverage = projection["cobertura_L_R"]
                self.assertEqual([c["proyecciones_limitadas"] for c in coverage], [1, 0])
                self.assertEqual([c["abstenciones"] for c in coverage], [0, 2])
                self.assertNotIn("proyecciones_limitadas", candidate["metodos"]["W"]["cobertura_L_R"][0])

    def test_thresholds_strict(self):
        # X=0 and G=1e-6: W denominator is below threshold; 1e-5 is above.
        x = one_cell(0)
        self.assertFalse(w_mask(x, one_cell(1e-6))[1].any())
        self.assertTrue(w_mask(x, one_cell(1e-5))[1].all())
        exact = np.float64(2.7825594022071256e-06)
        self.assertEqual(np.abs(np.complex128(exact))**1.8, W_EPS)
        self.assertFalse(w_mask(one_cell(exact), one_cell(exact))[1].any())
        self.assertTrue(w_mask(one_cell(np.nextafter(exact, np.inf)),
                               one_cell(np.nextafter(exact, np.inf)))[1].all())
        self.assertFalse(project(one_cell(1e-12), one_cell(1))[2].any())
        self.assertTrue(project(one_cell(2e-12), one_cell(1))[2].all())
    def test_metrics_known(self):
        r = evaluate(cases()["F12"])
        c = r["candidatas"]["E"]["metodos"]["W"]["por_canal"][0]
        self.assertAlmostEqual(c["error_fuente_v_suma"], 0, delta=ATOL)
        self.assertAlmostEqual(c["fuga_v_sdi"], .0625, delta=ATOL)
        self.assertAlmostEqual(c["fuga_i_sdv"], .0625, delta=ATOL)
        self.assertEqual(c["fase_sdv_vs_v"]["celdas"], 1)
        self.assertEqual(c["indices_evaluados"], [[0, 0]])
        combined = r["candidatas"]["E"]["metodos"]["W"]["conjunto"]
        self.assertEqual(combined["canales_incluidos"], ["L", "R"])
        self.assertAlmostEqual(combined["fuga_v_sdi_relativa"], .25, delta=ATOL)
    def test_bateria_determinista(self):
        fixture = cases()["BATERIA"]
        self.assertEqual(fixture["v"].shape, (2, 16, 16))
        r = evaluate(fixture)
        self.assertEqual(r["oraculo"]["estado_L_R"], ["PARCIALMENTE_EVALUABLE"]*2)
        self.assertEqual(r["candidatas"]["E"]["metodos"]["W"]["cobertura_L_R"][0]["total"], 256)

    def test_json_nonfinite_and_overflow(self):
        import json
        case = cases()["F1"]
        case["v"][0, 0, 0] = complex(float("inf"), 0)
        case["guides"]["E"][1, 0, 0] = complex(float("nan"), 0)
        with np.errstate(all="ignore"):
            text = json.dumps(evaluate(case), allow_nan=False)
        self.assertIn("NO_EVALUABLE", text)

    def test_synthetic_reproducibility(self):
        self.assertEqual(report(), report())
    def test_complement_orientation_and_fixed_control(self):
        r = evaluate(cases()["F1"])
        for name in ("B", "D_R", "A-B", "E", "C", "R+", "K"):
            for method in ("W", "proyeccion"):
                c = r["candidatas"][name]["metodos"][method]
                m = c["mascara_objetivo"][0][0][0]
                mv = c["mascara_vocal"][0][0][0]
                expected = m if r["candidatas"][name]["orientacion"] == "vocal" else 1-m
                self.assertAlmostEqual(mv, expected, delta=ATOL)
        fused = r["fusion_fija_C_E"]
        self.assertAlmostEqual(fused["mascara_vocal"][0][0][0], .288093112044, delta=ATOL)
        self.assertEqual(fused["por_canal"][0]["celdas_evaluadas"], 1)

    def test_no_import_motor(self):
        import ast
        from pathlib import Path
        for filename in ("banco.py", "fixtures.py"):
            tree = ast.parse(Path(__file__).with_name(filename).read_text())
            names = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
            names += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
            self.assertFalse(set(names) & {"mascaras", "motor_sinfonico", "mascara_m1"})

    def test_fusion_abstains(self):
        output, votes = fixed_fusion(one_cell(0), [one_cell(1), one_cell(2)])
        self.assertTrue(np.isnan(output).all())
        self.assertFalse(votes.any())

if __name__ == "__main__":
    unittest.main(verbosity=2)
