import hashlib,json,math
from pathlib import Path
from contextlib import ExitStack
import numpy as np
import soundfile as sf
root=Path('/home/vercel-sandbox/workspace')
out=root/'output/epica_fusion_v2_75_25'
prov=json.loads((out/'procedencia.json').read_text())
paths={'mix':Path(prov['entradas'][0]['ruta']),'base_sdv':out/'base/SDV.wav','base_sdi':out/'base/SDI.wav','res':out/'base/residual.wav','v':out/'SDV_F.wav','i':out/'SDI_F.wav','pair':out/'SDI_F_dos_stems.wav'}
for key,name in [('v','SDV_F.wav'),('i','SDI_F.wav'),('pair','SDI_F_dos_stems.wav')]:
 h=hashlib.sha256(paths[key].read_bytes()).hexdigest()
 assert h==prov['archivos'][name]['sha256'],(name,h)
counts=0
max_err={'formula_v':0.,'mix_pair':0.,'mix_res':0.,'v_vs_base':0.}
sum_sq=np.zeros(2,dtype=np.float64); maxdiff=np.zeros(2,dtype=np.float64)
with ExitStack() as st:
 fs={k:st.enter_context(sf.SoundFile(str(p))) for k,p in paths.items()}
 assert all(f.channels==2 and f.samplerate==44100 and len(f)==1323000 for f in fs.values())
 while counts<1323000:
  n=min(65536,1323000-counts); d={k:f.read(n,dtype='float64',always_2d=True) for k,f in fs.items()}
  assert all(x.shape==(n,2) and np.isfinite(x).all() for x in d.values())
  max_err['formula_v']=max(max_err['formula_v'],float(np.max(abs(d['v']-(d['mix']-d['base_sdi']+d['res'])))))
  max_err['mix_pair']=max(max_err['mix_pair'],float(np.max(abs(d['mix']-d['v']-d['pair']))))
  max_err['mix_res']=max(max_err['mix_res'],float(np.max(abs(d['mix']-d['v']-d['i']-d['res']))))
  max_err['v_vs_base']=max(max_err['v_vs_base'],float(np.max(abs(d['v']-d['base_sdv']))))
  delta=d['pair']-d['base_sdi']; sum_sq+=np.sum(delta*delta,axis=0); maxdiff=np.maximum(maxdiff,np.max(abs(delta),axis=0))
  counts+=n
assert max_err['formula_v']==0 and max_err['mix_pair']==0 and max_err['mix_res']==0,max_err
res={'_provenance':'CodeRabbit: lectura independiente de las salidas; no es validacion perceptual','frames':counts,'errores_maximos':max_err,'diferencia_sdi_dos_stems_frente_a_base':{'rms_L_R':np.sqrt(sum_sq/counts).tolist(),'pico_L_R':maxdiff.tolist()}}
(out/'verificacion_independiente.json').write_text(json.dumps(res,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(res,indent=2,ensure_ascii=False))
