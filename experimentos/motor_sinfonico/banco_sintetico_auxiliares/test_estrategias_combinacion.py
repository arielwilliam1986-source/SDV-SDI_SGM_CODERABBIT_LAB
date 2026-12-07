import ast
import inspect
import unittest
import numpy as np
from banco import w_mask, project
from fixtures_combinacion import cases, swapped
from estrategias_combinacion import calculate, catalog, candidates, mask_for
from comparar_combinacion import evaluate, coverage, limited_counts, make_report, PAIRS

ATOL=1e-12

class CombinationTests(unittest.TestCase):
    def setUp(self):
        self.cases=cases()
        self.spec=catalog()
    def calc(self, name, strategy, method="P", policy="ESTRICTA"):
        case=self.cases[name]
        return calculate(case["x"],case["guides"],self.spec[strategy],method,policy)
    def value(self,name,strategy,method="P",policy="ESTRICTA"):
        return self.calc(name,strategy,method,policy)["mask"][0,0,0]
    def test_N01_duplicacion(self):
        a=1/(1+4**1.8)
        for method, expected1, expected2 in (("P",.35,.275),("W",(.5+a)/2,(.5+3*a)/4)):
            self.assertAlmostEqual(self.value("N01","C_E_50",method),expected1,delta=ATOL)
            self.assertAlmostEqual(self.value("N01","duplicacion_E",method),expected2,delta=ATOL)
    def test_N02_error_compartido(self):
        for method in ("W","P"):
            np.testing.assert_allclose(self.calc("N02","E_K_50",method)["mask"],self.calc("N02","ind_E",method)["mask"],atol=ATOL,rtol=0)
    def test_N03_error_cruzado(self):
        for method in ("W","P"):
            individual=self.calc("N03","ind_E",method)["mask"]
            mean=self.calc("N03","E_K_50",method)["mask"]
            np.testing.assert_allclose(mean[:,:,1:3],.5,atol=ATOL)
            self.assertAlmostEqual(np.mean((mean-.5)**2),np.mean((individual-.5)**2)/2,delta=ATOL)
    def test_N04_familia_degradada(self):
        for name,expected in (("E_B_50",.35),("K_R+_50",.35),("seis_votos",4/15),("dos_familias",.325)):
            self.assertAlmostEqual(self.value("N04",name),expected,delta=ATOL)
        a=1/(1+4**1.8)
        expected=(w_mask(self.cases["N04"]["x"],self.cases["N04"]["guides"]["C"])[0][0,0,0]*2+a*2+.5*2)/6
        self.assertAlmostEqual(self.value("N04","seis_votos","W"),expected,delta=ATOL)
    def test_N05_calidad_local(self):
        e=self.calc("N05","ind_E")["mask"]; k=self.calc("N05","ind_K")["mask"]; m=self.calc("N05","E_K_50")["mask"]
        self.assertTrue(np.any(abs(e-.5)<abs(k-.5)))
        self.assertTrue(np.any(abs(k-.5)<abs(e-.5)))
        np.testing.assert_allclose(m,(e+k)/2,atol=ATOL)
    def test_N06_cobertura_estereo(self):
        for method in ("W","P"):
            strict=self.calc("N06","C_E_50",method); ren=self.calc("N06","C_E_50",method,"RENORMALIZADA")
            self.assertEqual([x["validas"] for x in coverage(self.cases["N06"]["x"],strict["valid"])],[3,3])
            self.assertEqual([x["validas"] for x in coverage(self.cases["N06"]["x"],ren["valid"])],[4,4])
            np.testing.assert_allclose(strict["mask"][strict["valid"]],ren["mask"][strict["valid"]],atol=ATOL)
            np.testing.assert_array_equal(ren["familias"][0]["pesos"][:,0,0,1],[1,0])
            np.testing.assert_array_equal(ren["familias"][0]["pesos"][:,1,1,0],[0,1])
    def test_N07_contradiccion(self):
        for method in ("W","P"):
            self.assertAlmostEqual(self.value("N07","K_R+_50",method), (self.value("N07","ind_K",method)+self.value("N07","ind_R+",method))/2,delta=ATOL)
            case=self.cases["N07"]
            self.assertAlmostEqual(self.calc("N07","K_B_50",method)["mask"][0,0,0],.5,delta=ATOL)
    def test_N08_fase(self):
        self.assertAlmostEqual(self.value("N08","ind_E","W"),.190233430421,delta=ATOL)
        self.assertEqual(self.value("N08","ind_E","P"),0)
        self.assertAlmostEqual(self.value("N08","E_K_50","W"),.3451167152105,delta=ATOL)
        self.assertAlmostEqual(self.value("N08","E_K_50","P"),.25,delta=ATOL)
        c=self.cases["N08"]; q=self.calc("N08","ind_E","P")
        met,_=evaluate(c["x"],c["v"],c["i"],q["mask"],q["valid"],c["guides"]["E"],c["v"])
        self.assertAlmostEqual(met["por_canal"][0]["fase_guia_vs_fuente"]["radianes"][0],np.pi/2,delta=ATOL)
    def test_N09_dominancia(self):
        for method in ("P","W"):
            np.testing.assert_allclose(self.calc("N09","ind_E",method)["mask"],self.calc("N09","ind_B",method)["mask"],atol=ATOL)
        np.testing.assert_allclose(self.calc("N09","ind_E")["mask"][0,0],[.8,.2],atol=ATOL)
    def test_N10_pesos(self):
        a=1/(1+4**1.8)
        for suffix, p,w in (("25",.275,.25*.5+.75*a),("50",.35,(.5+a)/2),("75",.425,.75*.5+.25*a)):
            self.assertAlmostEqual(self.value("N10","C_E_"+suffix),p,delta=ATOL)
            self.assertAlmostEqual(self.value("N10","C_E_"+suffix,"W"),w,delta=ATOL)
    def test_N11_ausencia(self):
        for method in ("W","P"):
            strict=self.calc("N11","C_E_50",method); ren=self.calc("N11","C_E_50",method,"RENORMALIZADA")
            self.assertEqual(int(strict["valid"].sum()),2); self.assertEqual(int(ren["valid"].sum()),4)
            self.assertTrue(np.isnan(strict["mask"][:,0,1]).all())
            np.testing.assert_array_equal(ren["familias"][0]["pesos"][:,0,0,1],[1,0])
            np.testing.assert_allclose(strict["mask"][strict["valid"]],ren["mask"][strict["valid"]],atol=ATOL)
    def test_N12_polaridad_y_limites(self):
        for fixture, good, limited in (("N12_positivo","R+","R-"),("N12_negativo","R-","R+")):
            c=self.cases[fixture]; g=candidates(c["guides"])
            np.testing.assert_allclose(g[good],g["B"],atol=ATOL)
            np.testing.assert_allclose(g[limited],1.1,atol=ATOL)
            p=mask_for(c["x"],g[limited],"instrumental_hipotesis","P")
            self.assertEqual(p["mask"][0,0,0],0)
            count=limited_counts(c["x"],c["guides"],self.spec["ind_"+limited],p["valid"],"P")
            self.assertEqual(count[0]["por_canal"],[1,1])
            self.assertNotEqual(self.value(fixture,"ind_"+limited,"W"),self.value(fixture,"ind_"+limited,"P"))
    def test_ceros_y_votos_ausentes(self):
        c=self.cases["N11"]
        g={k:np.full_like(v,np.nan) for k,v in c["guides"].items()}
        for method in ("P","W"):
            for policy in ("ESTRICTA","RENORMALIZADA"):
                r=calculate(c["x"],g,self.spec["C_E_50"],method,policy)
                self.assertFalse(r["valid"].any()); self.assertTrue(np.isnan(r["mask"]).all())
                self.assertFalse(calculate(np.zeros_like(c["x"]),c["guides"],self.spec["ind_C"],method,policy)["valid"].any())
    def test_familias_renormalizan_en_dos_niveles(self):
        c=self.cases["N06"]; r=self.calc("N06","dos_familias","P","RENORMALIZADA")
        # Falta E, no se altera el peso externo 1/2; familia Karaoke reparte 1/3.
        np.testing.assert_allclose(r["pesos_familias"][:,0,0,1],[.5,.5],atol=ATOL)
        np.testing.assert_allclose(r["familias"][0]["pesos"][:,0,0,1],[1/3,1/3,1/3,0],atol=ATOL)
        g={k:v.copy() for k,v in c["guides"].items()}
        for k in ("A","B","D_R"): g[k][0,0,0]=np.nan
        r=calculate(c["x"],g,self.spec["dos_familias"],"P","RENORMALIZADA")
        np.testing.assert_allclose(r["pesos_familias"][:,0,0,0],[1,0],atol=ATOL)
        self.assertFalse(calculate(c["x"],g,self.spec["dos_familias"],"P","ESTRICTA")["valid"][0,0,0])
    def test_cobertura_comun_vacia_y_resumen(self):
        c=self.cases["N06"]; e=self.calc("N06","ind_E"); k=self.calc("N06","ind_C")
        ev,valid_e=evaluate(c["x"],c["v"],c["i"],e["mask"],e["valid"])
        _,valid_k=evaluate(c["x"],c["v"],c["i"],k["mask"],k["valid"])
        common=valid_e & valid_k
        self.assertEqual([x["validas"] for x in coverage(c["x"],common)],[3,3])
        empty,valid=evaluate(c["x"],c["v"],c["i"],e["mask"],np.zeros_like(common))
        self.assertEqual(empty["cobertura"][0]["estado"],"NO_EVALUABLE")
        self.assertIsNone(empty["conjunto"]["error_v_relativo"])
        channels=ev["por_canal"]
        self.assertAlmostEqual(ev["conjunto"]["error_mascara_media_abs"],sum(t["error_mascara_suma_abs"] for t in channels)/sum(t["celdas_evaluadas"] for t in channels),delta=ATOL)
    def test_intercambio_canales(self):
        for name,c in self.cases.items():
            s=swapped(c)
            for method in ("W","P"):
                for policy in ("ESTRICTA","RENORMALIZADA"):
                    original=calculate(c["x"],c["guides"],self.spec["dos_familias"],method,policy)
                    reversed_=calculate(s["x"],s["guides"],self.spec["dos_familias"],method,policy)
                    np.testing.assert_allclose(original["mask"][::-1],reversed_["mask"],atol=ATOL,equal_nan=True)
                    np.testing.assert_array_equal(original["valid"][::-1],reversed_["valid"])
    def test_orientacion_y_metodos_separados(self):
        c=self.cases["N09"]
        for method in ("W","P"):
            b=self.calc("N09","ind_B",method)
            e=self.calc("N09","ind_E",method)
            np.testing.assert_allclose(b["mask"],e["mask"],atol=ATOL)
        self.assertFalse(np.allclose(self.calc("N09","ind_E","P")["mask"],self.calc("N09","ind_E","W")["mask"]))
    def test_estrategia_no_recibe_verdad(self):
        import estrategias_combinacion as strategy
        self.assertEqual(list(inspect.signature(strategy.calculate).parameters),["x","guides","spec","method","policy"])
        tree=ast.parse(inspect.getsource(strategy))
        names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
        self.assertFalse(names & {"v","i","oracle","oraculo","fixture","case","evaluate","cases"})
        imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        self.assertFalse(imports & {"fixtures_combinacion","comparar_combinacion","motor_sinfonico","mascaras","mascara_m1"})
    def test_aislamiento_izquierda_derecha(self):
        case=self.cases["N06"]; altered=swapped(swapped(case))
        altered["guides"]["E"][0,:,:]=.8
        for method in ("W","P"):
            for policy in ("ESTRICTA","RENORMALIZADA"):
                left=calculate(case["x"],case["guides"],self.spec["C_E_50"],method,policy)
                changed=calculate(altered["x"],altered["guides"],self.spec["C_E_50"],method,policy)
                np.testing.assert_allclose(left["mask"][1],changed["mask"][1],equal_nan=True,atol=ATOL)
                np.testing.assert_array_equal(left["valid"][1],changed["valid"][1])
                self.assertFalse(np.allclose(left["mask"][0],changed["mask"][0],equal_nan=True))

    def test_comparaciones_predeclaradas_y_reproducibilidad(self):
        self.assertGreaterEqual(len(PAIRS),8)
        first=make_report()
        self.assertEqual(first,make_report())
        method=first["fixtures"]["N11"]["metodos"]["P"]
        paired=method["comparaciones_politicas"]["C_E_50"]
        self.assertEqual([x["validas"] for x in paired["cobertura_comun"]],[1,1])
        self.assertEqual(paired["politicas"]["ESTRICTA"]["evaluacion"]["por_canal"],
                         paired["politicas"]["RENORMALIZADA"]["evaluacion"]["por_canal"])
        self.assertEqual(method["ESTRICTA"]["estrategias"]["C_E_50"]["traza"]["abstenciones_por_celda"][0]["familias"][0]["candidatas_ausentes"],[{"candidata":"E","motivo":"GUIA_NO_FINITA"}])
        clipped=first["fixtures"]["N12_positivo"]["metodos"]["P"]["ESTRICTA"]["estrategias"]["ind_R-"]["proyecciones_limitadas"][0]
        self.assertEqual(clipped["por_canal"],[1,1])

if __name__=="__main__":
    unittest.main(verbosity=2)
