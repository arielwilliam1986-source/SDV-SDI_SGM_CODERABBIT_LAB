import argparse, json, hashlib
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path('/home/vercel-sandbox/workspace')
INP=ROOT/'inputs/epica_obsessive_3b4e035'
REPO=ROOT/'repos/epica-obsessive-devotion-coderabbit-audio'
MAX_LAG=2048

def lag(ref,stem,max_lag=MAX_LAG):
    n=min(len(ref),len(stem)); ref=np.asarray(ref[:n],dtype=np.float64); stem=np.asarray(stem[:n],dtype=np.float64)
    ref=ref-ref.mean(); stem=stem-stem.mean()
    den=np.linalg.norm(ref)*np.linalg.norm(stem)
    if den < 1e-12: return {'lag':None,'corr':None,'margen_segundo':None}
    nfft=1 << (2*n-2).bit_length()
    c=np.fft.irfft(np.fft.rfft(stem,nfft)*np.conj(np.fft.rfft(ref,nfft)),nfft)
    corr=np.r_[c[-max_lag:],c[:max_lag+1]]/den
    k=int(np.argmax(np.abs(corr))); val=float(corr[k])
    runner_up=float(np.max(np.abs(np.delete(corr,k))))
    return {'lag':k-max_lag,'corr':val,'margen_segundo':abs(val)-runner_up}

def self_test():
    rng=np.random.default_rng(1215); ref=rng.normal(size=24000)
    for delay in (-1,0,1):
        stem=np.roll(ref,delay)
        for sign in (1,-1):
            r=lag(ref,stem*sign,32)
            assert r['lag']==delay,(delay,sign,r)
    assert lag(ref,np.zeros_like(ref),32)['lag'] is None
    print('PASS: correlación global sintética con retardos 0 y ±1, polaridad ± y silencio')

def real():
    inv=json.loads((INP/'inventario.json').read_text())['inputs']; arrays=[]
    for e in inv:
        p=Path(e['ruta']); h=hashlib.sha256(p.read_bytes()).hexdigest()
        if h!=e['sha256']: raise RuntimeError('La entrada cambió: '+str(p))
    ref,sr=sf.read(inv[0]['ruta'],dtype='float64',always_2d=True)
    if sr!=44100 or ref.shape!=(1323000,2): raise RuntimeError('Mix incompatible')
    n=ref.shape[0]; slices={'completo':slice(0,n),'primera_mitad':slice(0,n//2),'segunda_mitad':slice(n//2,n)}
    results=[]
    for e in inv[1:]:
        y,rate=sf.read(e['ruta'],dtype='float64',always_2d=True)
        if rate!=sr or y.shape!=ref.shape: raise RuntimeError('Guía incompatible')
        measurements={name:[lag(ref[s,c],y[s,c]) for c in range(2)] for name,s in slices.items()}
        row={'archivo':str(Path(e['ruta']).relative_to(REPO)),'sha256':e['sha256'],'mediciones':measurements}
        results.append(row)
        print(row['archivo'],{k:[x['lag'] for x in v] for k,v in measurements.items()},flush=True)
    report={'_provenance':'CodeRabbit, correlación por canal; no garantiza alineación perfecta o fase','mix_sha256':inv[0]['sha256'],'limite_busqueda_muestras':MAX_LAG,'resultados':results}
    (INP/'correlacion_canal_completo.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print('TOTAL_GLOBAL_Y_MITADES_CERO',sum(all(x['lag']==0 for v in y['mediciones'].values() for x in v) for y in results),'/',len(results))

p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--real',action='store_true');a=p.parse_args()
if a.self_test: self_test()
elif a.real: real()
else: p.error('Selecciona --self-test o --real')
