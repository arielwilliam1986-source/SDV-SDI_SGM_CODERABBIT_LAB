import os, pathlib, json, soundfile as sf, numpy as np
root=pathlib.Path(os.environ['WORKSPACE_ROOT'])/'inputs'/'highlights_0db668d'
files=list(root.rglob('*.wav'))
def unique(s):
 found=[p for p in files if s in p.name]
 if len(found)!=1: raise RuntimeError((s,found))
 return found[0]
def read(p): return sf.read(str(p),dtype='float64',always_2d=True)[0]
mix=read(unique('Theatre Of Tragedy - Highlights.wav'))
n=len(mix); fft_len=1 << ((2*n-1).bit_length())
mx=[np.fft.rfft(mix[:,ch],n=fft_len) for ch in range(2)]
res=[]
for p in sorted(files):
 x=read(p)
 cs=[]
 for ch in range(2):
  corr=np.fft.irfft(mx[ch]*np.conj(np.fft.rfft(x[:,ch],n=fft_len)),n=fft_len)
  win=np.r_[corr[-2048:],corr[:2049]]
  pos=int(np.argmax(np.abs(win)))-2048
  cs.append({'lag_de_max_correlacion':pos,'corr_cero':float(win[2048]/np.sqrt(np.dot(mix[:,ch],mix[:,ch])*np.dot(x[:,ch],x[:,ch]))) if np.dot(x[:,ch],x[:,ch])>0 else None})
 res.append({'name':p.name,'peak':float(np.max(np.abs(x))),'rms':np.sqrt(np.mean(x*x,axis=0)).tolist(),'correlation':cs})
 print(p.name, 'max',round(res[-1]['peak'],6), 'lag L/R',[c['lag_de_max_correlacion'] for c in cs])
def group(prefix):
 ps=[p for p in files if prefix in p.name]
 def component(c):
  matches=[p for p in ps if f'[{c}]' in p.name]
  if len(matches)!=1: raise RuntimeError((prefix,c))
  return read(matches[0])
 return component
compare={}
for groupname in ['anvuew_v2','sucial']:
 get=group(groupname); a,b,d=get('A'),get('B'),get('D')
 e=a-b-d
 compare[groupname]={'rms_per_channel':np.sqrt(np.mean(e*e,axis=0)).tolist(),'peak':float(np.max(np.abs(e)))}
for groupname in ['124_bands_by_MVSep_Team','viperx_and_aufr33']:
 get=group(groupname); c,d,e=get('C'),get('D'),get('E')
 diff=e-c-d
 compare[groupname]={'rms_per_channel':np.sqrt(np.mean(diff*diff,axis=0)).tolist(),'peak':float(np.max(np.abs(diff)))}
print('residuales',json.dumps(compare))
(root/'diagnostico.json').write_text(json.dumps({'files':res,'comparisons':compare,'lag_note':'Correlación con la mezcla solo es un indicio, no prueba que las fuentes estén alineadas.'},ensure_ascii=False,indent=2)+'\n')
