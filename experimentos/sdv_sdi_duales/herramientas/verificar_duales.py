import os,json,hashlib,pathlib
import numpy as np,soundfile as sf
root=pathlib.Path(os.environ['WORKSPACE_ROOT'])
src=root/'inputs'/'highlights_0db668d'
inventory=json.loads((src/'inventario.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()
for v in inventory['files']:
 p=src/v['path']
 if sha(p)!=v['sha256']:raise AssertionError('Entrada cambiada: '+v['path'])
for experiment in ('highlights_dual_propio','highlights_dual_fusion','highlights_solo_principales_propio','highlights_solo_principales_fusion'):
 folder=root/'output'/experiment
 proc=json.loads((folder/'procedencia.json').read_text())
 streams=[]
 for name in ('SDV.wav','SDI.wav','residual.wav'):
  p=folder/name
  if sha(p)!=proc['outputs'][name]:raise AssertionError('Hash incorrecto: '+str(p))
  d,s=sf.read(str(p),dtype='float64',always_2d=True)
  assert (s,d.shape)==(44100,(1323000,2)),(name,s,d.shape)
  assert np.isfinite(d).all()
  streams.append(d)
 mix,_=sf.read(proc['inputs'][0]['path'],dtype='float64',always_2d=True)
 mx=float(np.max(np.abs(mix-streams[0]-streams[1]-streams[2])))
 assert mx < 1e-6,(experiment,mx)
 print(experiment,'salidas y hashes correctos; cierre máximo:',mx)
print('17 hashes de entrada conservados')
