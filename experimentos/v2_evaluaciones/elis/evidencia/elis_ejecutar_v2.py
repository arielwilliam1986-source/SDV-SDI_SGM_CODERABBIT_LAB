import json, hashlib, sys
from pathlib import Path
root=Path('/home/vercel-sandbox/workspace')
tools=root/'repos/github.com/arielwilliam1986-source/sdv-sdi_sgm_coderabbit_lab/experimentos/sdv_sdi_duales/herramientas'
sys.path.insert(0,str(tools))
import motor_dual_v2 as v2
inp=root/'inputs/elis_die_stadt_d74f212'
manifest=inp/'manifiesto.json'
paths, entries, evidence, manifest_hash=v2.inventory(manifest)
measurements=json.loads((inp/'correlacion_canal_completo.json').read_text())
if measurements['mix_sha256']!=entries[0]['sha256']: raise ValueError('Mix diferente')
for e,g,observed in zip(entries[1:],evidence['guias'],measurements['resultados'],strict=True):
    if e['sha256']!=observed['sha256']: raise ValueError('Guía diferente')
    if not all(z['lag']==0 for pair in observed['mediciones'].values() for z in pair):
        raise ValueError('Correlación no indicativa de cero en uno o más tramos/canales')
    g['desplazamiento_L_R']=[0,0]
evidence['metodo']='Retardo estimado por maximo de correlacion: fragmento completo y dos mitades, L y R; seleccion 0 en ±2048. Estimacion, no prueba absoluta de fase o alineacion.'
evidence['referencia']='Will reporta 16 guias completas con maxima correlacion en 0 global y ambas mitades mono; recorte usa mismos indices segun script recibido. Los archivos completos y hashes no estan disponibles aqui.'
evidence['limitaciones']='En tres guias, algunas ventanas cortas arrojan picos no nulos; correlacion no garantiza alineacion exacta por muestra ni demuestra un retraso real. No se aplico correccion.'
evidence['diagnostico_canal_sha256']=v2.base.digest(inp/'correlacion_canal_completo.json')
evidence['diagnostico_ventanas_sha256']=v2.base.digest(inp/'alineacion_ampliada.json')
evidence_path=inp/'evidencia_corte_correlacion.json'
evidence_path.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
out=root/'output/elis_propio_v2_75_25'
result=v2.run('propio',str(manifest),str(evidence_path),str(out),'menos-res',.75)
result['alineacion']['modo']='correlaciones_empiricas_con_limitaciones'
result['alineacion']['nota']='Los ceros son estimaciones de correlacion del fragmento por canal y del audio completo reportado por Will. Tres guias tuvieron discrepancias en algunas ventanas cortas; no se garantiza alineacion perfecta, ni se corrigio automaticamente.'
result['estado']='formulas_y_cierre_verificados_con_alineacion_estimada'
(out/'procedencia.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps({'metricas':result['metricas'],'archivos':result['archivos'],'alineacion_nota':result['alineacion']['nota']},ensure_ascii=False,indent=2))
