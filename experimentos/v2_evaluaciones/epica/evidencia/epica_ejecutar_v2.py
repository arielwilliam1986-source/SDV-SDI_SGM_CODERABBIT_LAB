import json,sys
from pathlib import Path
root=Path('/home/vercel-sandbox/workspace')
tools=root/'repos/github.com/arielwilliam1986-source/sdv-sdi_sgm_coderabbit_lab/experimentos/sdv_sdi_duales/herramientas'
sys.path.insert(0,str(tools))
import motor_dual_v2 as v2
inp=root/'inputs/epica_obsessive_3b4e035'; manifest=inp/'manifiesto.json'
paths,entries,evidence,manifest_hash=v2.inventory(manifest)
measurements=json.loads((inp/'correlacion_canal_completo.json').read_text())
if measurements['mix_sha256']!=entries[0]['sha256']: raise ValueError('Mix diferente')
for e,g,observed in zip(entries[1:],evidence['guias'],measurements['resultados'],strict=True):
 if e['sha256']!=observed['sha256']: raise ValueError('Guía diferente')
 if not all(z['lag']==0 for pair in observed['mediciones'].values() for z in pair): raise ValueError('Resultado diferente de cero en algún tramo o canal')
 g['desplazamiento_L_R']=[0,0]
evidence['metodo']='Correlación por canal del fragmento completo y sus dos mitades: máximo en cero en búsqueda ±2048. Los desplazamientos expresan los máximos observados, no prueban la fase o ausencia de desviaciones locales.'
evidence['referencia']='Will indica que los archivos completos estaban alineados; se usó el extractor compartido que aplica los mismos índices. No se dispone aquí de los originales completos ni sus hashes.'
evidence['limitaciones']='La guía Sucial NoReverb tiene correlación débil en una de las mitades. Este método no garantiza alineación perfecta de todas las muestras. No se aplicó corrección.'
evidence['diagnostico_canal_sha256']=v2.base.digest(inp/'correlacion_canal_completo.json')
evidence_path=inp/'evidencia_corte_correlacion.json'
evidence_path.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
out=root/'output/epica_fusion_v2_75_25'
result=v2.run('fusion',str(manifest),str(evidence_path),str(out),'mas-res',.75)
result['alineacion']['modo']='correlaciones_empiricas_con_limitaciones'
result['alineacion']['nota']='Los máximos de correlación son cero para el fragmento completo y sus mitades en ambos canales. Una mitad de Sucial NoReverb presenta correlación débil; esto no garantiza alineación perfecta. Will afirma que los originales estaban alineados. No se corrigió el audio.'
result['estado']='formulas_y_cierre_verificados_con_alineacion_estimada'
(out/'procedencia.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps({'metricas':result['metricas'],'archivos':result['archivos'],'alineacion_nota':result['alineacion']['nota']},ensure_ascii=False,indent=2))
