"""Oráculos manuales y pruebas de aislamiento de D01–D11."""
import inspect
import unittest
import numpy as np
from analisis_desacuerdo import diagnostic, item, pair
from comparar_desacuerdo import compare_strategy_errors, duplicate_report, evaluate
from fixtures_desacuerdo import cases

ATOL=RTOL=1e-12

class DesacuerdoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=cases()
        cls.out={n:{m:diagnostic(c['x'],c['guides'],m) for m in ('P','W')} for n,c in cls.cases.items()}

    def p(self, fixture, a='E', b='K', method='P', c=0):
        return self.out[fixture][method]['pares'][a+'__'+b]['por_canal'][c]

    def ev(self, fixture, method='P'):
        c=self.cases[fixture]
        return evaluate(c['x'],c['v'],c['i'],c['guides'],method,c['reference'])

    def test_d01_consenso_erroneo(self):
        for c in (0,1):
            self.assertAlmostEqual(self.p('D01',c=c)['media'],0)
            self.assertAlmostEqual(self.ev('D01')['E__K']['por_canal'][c]['error_medio_abs']['E'],.3)

    def test_d02_compensacion(self):
        self.assertAlmostEqual(self.p('D02')['media'],.6)
        s=self.out['D02']['P']['estrategias_fijas']['ESTRICTA']['E_K_50']
        self.assertAlmostEqual(s['mascara'][0][0][0],.5)
        self.assertAlmostEqual(self.ev('D02')['E__K']['por_canal'][0]['error_medio_abs']['K'],.3)

    def test_d03_local_cuantiles_y_perfiles(self):
        c=self.p('D03'); np.testing.assert_allclose(c['diferencia_absoluta'],[[0,0,0,.6]],rtol=RTOL,atol=ATOL)
        self.assertAlmostEqual(c['media'],.15); self.assertAlmostEqual(c['maximo'],.6)
        self.assertEqual(c['cuantil_50'],0); self.assertAlmostEqual(c['cuantil_90'],.6)
        self.assertEqual([x['n'] for x in c['por_trama']],[1]*4)
        self.assertAlmostEqual(c['por_frecuencia'][0]['media'],.15)

    def test_d04_familias(self):
        p=self.out['D04']['P']; self.assertAlmostEqual(self.p('D04')['media'],0)
        self.assertAlmostEqual(p['pares']['B__R+']['por_canal'][0]['media'],0)
        self.assertAlmostEqual(p['grupos_prefijados']['ESTRICTA']['comparacion']['por_canal'][0]['media'],.6)
        self.assertEqual(p['pares']['E__B']['tipo'],'INTERFAMILIA')
        self.assertEqual(p['pares']['E__K']['tipo'],'INTRAFAMILIA')

    def test_d05_componentes(self):
        self.assertAlmostEqual(self.p('D05','C','E')['media'],.6)
        self.assertAlmostEqual(self.p('D05','E','K')['media'],.6)

    def test_d06_duplicacion(self):
        c=self.cases['D06']; d=duplicate_report(c['x'],c['guides'],'P')[0]
        self.assertEqual((d['pares_unicos_por_celda'],d['pares_con_copias_por_celda']),(1,6))
        self.assertAlmostEqual(d['media_lista_unica'],.6); self.assertAlmostEqual(d['media_lista_con_copias'],.3)

    def test_d07_cobertura_y_politicas(self):
        p=self.p('D07','C','E'); self.assertEqual(p['cobertura']['comparable'],2)
        self.assertAlmostEqual(p['media'],.15); self.assertEqual(p['celdas'][2]['estado'],'UNA_CANDIDATA')
        self.assertTrue(p['celdas'][2]['abstencion_diagnostica']); self.assertIsNone(p['diferencia_absoluta'][0][2])
        s=self.out['D07']['P']['estrategias_fijas']
        self.assertIsNone(s['ESTRICTA']['C_E_50']['mascara'][0][0][2])
        self.assertAlmostEqual(s['RENORMALIZADA']['C_E_50']['mascara'][0][0][2],.5)
        self.assertEqual(s['RENORMALIZADA']['C_E_50']['familias'][0]['votos_validos'][0][0][2],1)

    def test_d08_canales_y_conjunto(self):
        self.assertAlmostEqual(self.p('D08',c=0)['media'],.6)
        self.assertAlmostEqual(self.p('D08',c=1)['media'],0)
        self.assertAlmostEqual(self.out['D08']['P']['pares']['E__K']['conjunto_por_cuentas']['media'],.3)

    def test_d09_referencia_erronea(self):
        v=self.ev('D09')['E__K']['por_canal'][0]
        self.assertAlmostEqual(v['referencia_externa']['error_medio_abs']['E'],0)
        self.assertAlmostEqual(v['error_medio_abs']['E'],.3)

    def test_d10_sin_evidencia(self):
        for m in ('W','P'):
            p=self.p('D10',method=m); self.assertEqual(p['estado'],'NO_EVALUABLE')
            self.assertIsNone(p['media']); self.assertEqual(p['celdas'][0]['estado'],'NO_EVIDENCIA')
            self.assertIsNone(self.out['D10'][m]['candidatas']['E']['mascara_vocal'][0][0][0])
            self.assertEqual(self.ev('D10',m)['E__K']['por_canal'][0]['celdas'],0)

    def test_w_p_separados(self):
        p=self.p('D02')['media']; w=self.p('D02',method='W')['media']
        expected=.8**1.8/(.8**1.8+.2**1.8)-.2**1.8/(.2**1.8+.8**1.8)
        self.assertAlmostEqual(w,expected); self.assertNotAlmostEqual(w,p)
        x=np.ones((2,1,1)); a=item(x*.2,x.astype(bool),'W'); b=item(x*.2,x.astype(bool),'P')
        self.assertEqual(pair(x,a,b)['estado'],'NO_COMPARABLE')

    def test_orden_y_signo(self):
        x=np.ones((2,1,1)); a=item(x*.2,x.astype(bool),'P'); b=item(x*.8,x.astype(bool),'P')
        ab=pair(x,a,b)['por_canal'][0]; ba=pair(x,b,a)['por_canal'][0]
        self.assertAlmostEqual(ab['media'],ba['media'])
        self.assertAlmostEqual(ab['diferencia_firmada'][0][0],-ba['diferencia_firmada'][0][0])

    def test_permutacion_estereo(self):
        c=self.cases['D08']; original=self.out['D08']['P']['pares']['E__K']['por_canal']
        reversed_=diagnostic(c['x'][::-1],{k:v[::-1] for k,v in c['guides'].items()},'P')['pares']['E__K']['por_canal']
        self.assertEqual(original[0],reversed_[1]); self.assertEqual(original[1],reversed_[0])

    def test_aislamiento_oraculo(self):
        c=self.cases['D02']; g=c['guides']; x=c['x']
        before=diagnostic(x,g,'P'); alt_v=np.full(x.shape,.3,complex); alt_i=x-alt_v
        ev_before=evaluate(x,c['v'],c['i'],g,'P'); ev_after=evaluate(x,alt_v,alt_i,g,'P')
        self.assertEqual(before,diagnostic(x,g,'P'))
        self.assertNotEqual(ev_before['E__K']['por_canal'][0]['error_medio_abs'],ev_after['E__K']['por_canal'][0]['error_medio_abs'])
        self.assertEqual(list(inspect.signature(diagnostic).parameters),['x','guides','method'])

    def test_energia_y_nearest_rank(self):
        x=np.array([[[1,2,3,4]],[[1,2,3,4]]],complex)
        valid=np.ones(x.shape,bool); a=item(np.array([[[0,.1,.2,.9]]]*2),valid,'P'); b=item(np.zeros(x.shape),valid,'P')
        p=pair(x,a,b)['por_canal'][0]
        self.assertEqual(p['cuantil_50'],.1); self.assertEqual(p['cuantil_90'],.9)
        self.assertAlmostEqual(p['media_ponderada_energia'],(4*.1+9*.2+16*.9)/30)
        self.assertEqual(p['denominador_energia'],30)

    def test_limite_p_sin_acotar(self):
        c=self.cases['D01']; g={k:v.copy() for k,v in c['guides'].items()}; g['E'][:]=4
        p=diagnostic(c['x'],g,'P')['candidatas']['E']
        self.assertEqual(p['proyecciones_limitadas_L_R'],[1,1])
        self.assertEqual(p['mascara_vocal'][0][0][0],1)
        self.assertEqual(p['proyeccion_sin_acotar'][0][0][0],4)

    def test_rejilla_y_orientacion(self):
        x=np.ones((2,1,1)); a=item(x*.2,x.astype(bool),'P'); b=dict(a,orientation='otra')
        self.assertEqual(pair(x,a,b)['estado'],'NO_COMPARABLE')
        with self.assertRaises(ValueError): item(x*1.1,x.astype(bool),'P')

    def test_sin_verdad_evaluacion_no_altera_diagnostico(self):
        c=self.cases['D01']; truth=np.full(c['x'].shape,np.nan,complex)
        self.assertIsNone(evaluate(c['x'],truth,truth,c['guides'],'P')['E__K']['por_canal'][0]['error_medio_abs']['E'])
        self.assertEqual(self.out['D01']['P'],diagnostic(c['x'],c['guides'],'P'))

    def test_estrategias_no_alteradas(self):
        c=self.cases['D01']; p=self.out['D01']['P']['estrategias_fijas']['ESTRICTA']['E_K_50']
        self.assertAlmostEqual(p['mascara'][0][0][0],.2)
        np.testing.assert_allclose(np.array(p['familias'][0]['pesos_efectivos'])[:,0,0,0],[.5,.5])

    def test_energia_excluida(self):
        c=self.p('D07','C','E'); self.assertEqual(c['cobertura']['energia_cubierta'],2)
        self.assertEqual(c['cobertura']['energia_excluida'],1)

    def test_cobertura_parcial_con_dos_o_mas(self):
        c=self.cases['D07']; p=self.out['D07']['P']['estrategias_fijas']['RENORMALIZADA']['dos_familias']
        family=p['familias'][0]
        self.assertEqual(family['estado_cobertura'][0][0][2],'COBERTURA_PARCIAL')
        self.assertEqual(family['votos_validos'][0][0][2],3)
        self.assertAlmostEqual(sum(row[0][0][2] for row in family['pesos_efectivos']),1)

    def test_sin_modificar_entradas(self):
        c=self.cases['D03']; before={n:a.copy() for n,a in c['guides'].items()}; x=c['x'].copy()
        for m in ('W','P'): diagnostic(c['x'],c['guides'],m)
        np.testing.assert_array_equal(c['x'],x)
        for n in before: np.testing.assert_array_equal(c['guides'][n],before[n])

    def test_procedencia_diferente_no_comparable(self):
        x=np.ones((2,1,1)); a=item(x*.2,x.astype(bool),'P',provenance='a')
        b=item(x*.2,x.astype(bool),'P',provenance='b')
        self.assertEqual(pair(x,a,b)['estado'],'NO_COMPARABLE')

    def test_fixtures_mantienen_reconstrucciones(self):
        from estrategias_combinacion import candidates
        for c in self.cases.values():
            g=c['guides']; d=candidates(g)
            np.testing.assert_array_equal(d['K'],g['C']+g['D_K'])
            np.testing.assert_array_equal(d['R+'],g['A']-g['D_R'])

    def test_metricas_evaluacion_sobre_interseccion(self):
        e=self.ev('D07')['C__E']['metricas_separacion']
        self.assertEqual(e['C']['nativa']['por_canal'][0]['celdas_evaluadas'],3)
        self.assertEqual(e['C']['interseccion']['por_canal'][0]['celdas_evaluadas'],2)
        self.assertEqual(e['E']['interseccion']['por_canal'][0]['celdas_evaluadas'],2)

    def test_comparaciones_estrategias_y_politicas(self):
        p=self.out['D07']['P']
        comparison=p['comparaciones_politicas']['C_E_50']['por_canal'][0]
        self.assertEqual(comparison['cobertura']['comparable'],2)
        self.assertAlmostEqual(comparison['media'],0)
        self.assertIn('ind_E__E_K_50',p['comparaciones_estrategias']['ESTRICTA'])
        self.assertIn('comparacion_agrupacion_historica_completa',p['grupos_prefijados']['ESTRICTA'])

    def test_d11_consenso_correcto_en_w_y_p(self):
        for method in ('W', 'P'):
            ev = self.ev('D11', method)['E__K']['por_canal']
            for c, expected in enumerate(([[0, .5, 1]], [[1, 0, .5]])):
                with self.subTest(method=method, channel=c):
                    pair_result = self.p('D11', method=method, c=c)
                    self.assertEqual(pair_result['diferencia_absoluta'], [[0, 0, 0]])
                    self.assertEqual(pair_result['cobertura']['comparable'], 3)
                    self.assertEqual(ev[c]['oraculo'], expected)
                    self.assertEqual(ev[c]['celdas'], 3)
                    self.assertEqual(ev[c]['error_medio_abs'], {'E':0, 'K':0})
                    self.assertEqual(self.out['D11'][method]['candidatas']['K']['mascara_vocal'][c], expected)

    def common(self, fixture, method):
        c = self.cases[fixture]
        return compare_strategy_errors(c['x'], c['v'], c['i'], self.out[fixture][method])

    def test_cobertura_comun_metricas_por_metodo(self):
        for method, error in [('P', .15), ('W', (.8**1.8/(.8**1.8+.2**1.8)-.5)/2)]:
            result = self.common('D07', method)
            for policy, n in [('ESTRICTA', 2), ('RENORMALIZADA', 3)]:
                entries = result['entre_estrategias'][policy]
                rows = entries['C_E_50__ind_C']
                total = len(self.out['D07'][method]['estrategias_fijas'][policy])
                self.assertEqual(len(entries), total*(total-1)//2)
                for row in rows.values():
                    self.assertEqual(row['cobertura_nativa'][0]['celdas'], n)
                    self.assertEqual(row['cobertura_nativa'][1]['celdas'], 3)
                    self.assertEqual(row['cobertura_comun'],
                                     {'celdas': n, 'total': 3, 'porcentaje': 100*n/3})
                    self.assertEqual(row['indices_evaluados'], [[0, j] for j in range(n)])
                    expected = dict(mae=error/n, mse=error**2/n, error_maximo=error)
                    for metric, value in expected.items():
                        np.testing.assert_allclose(row['metricas'][0][metric], value, rtol=RTOL, atol=ATOL)
                        self.assertEqual(row['metricas'][1][metric], 0)
                        self.assertEqual(row['diferencia_primera_menos_segunda'][metric],
                                         row['metricas'][0][metric])
            row = result['entre_politicas']['C_E_50']['L']
            self.assertEqual(row['cobertura_comun']['celdas'], 2)
            self.assertEqual(row['diferencia_primera_menos_segunda'], dict(mae=0, mse=0, error_maximo=0))

    def test_cobertura_comun_l_r_independientes(self):
        for method, expected in [('P', .3), ('W', .5-.2**1.8/(.2**1.8+.8**1.8))]:
            rows = self.common('D08', method)['entre_estrategias']['ESTRICTA']['E_K_50__ind_E']
            np.testing.assert_allclose(rows['L']['metricas'][1]['mae'], expected, rtol=RTOL, atol=ATOL)
            self.assertEqual(rows['R']['metricas'][1]['mae'], 0)

    def test_cobertura_vacia_o_sin_oraculo(self):
        case = self.cases['D11']
        missing = case['v'].copy()
        missing[1] = np.nan
        for method in ('W','P'):
            empty = self.common('D10', method)['entre_estrategias']['ESTRICTA']['ind_E__ind_K']['L']
            self.assertEqual(empty['cobertura_comun']['celdas'], 0)
            self.assertEqual(empty['estado'], 'NOT_EVALUABLE')
            result = compare_strategy_errors(case['x'], missing, case['i'], self.out['D11'][method])
            rows = result['entre_estrategias']['ESTRICTA']['ind_E__ind_K']
            self.assertEqual(rows['L']['estado'], 'EVALUABLE')
            self.assertEqual(rows['R']['cobertura_comun']['celdas'], 3)
            self.assertEqual(rows['R']['cobertura_evaluada']['celdas'], 0)
            self.assertEqual(rows['R']['estado'], 'NOT_EVALUABLE')
            self.assertEqual(rows['R']['metricas'][0], dict(mae=None, mse=None, error_maximo=None))

if __name__=='__main__':
    unittest.main()
