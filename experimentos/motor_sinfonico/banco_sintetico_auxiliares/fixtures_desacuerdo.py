"""D01–D11: coeficientes sintéticos prefijados; nunca audio."""
import hashlib
import json
import numpy as np
from banco import serialize


def cases():
    def make(n=1):
        shape = (2, 1, n)
        v = np.full(shape, .5, dtype=complex)
        i = np.full(shape, .5, dtype=complex)
        g = {k: np.full(shape, val, dtype=complex) for k, val in
             {'A': 1, 'B': .5, 'D_R': .5, 'C': .25, 'D_K': .25, 'E': .5}.items()}
        return v, i, g

    def pack(v, i, g, expectation, ref=None):
        x = v+i
        inputs = {'V': serialize(v), 'I': serialize(i), 'X': serialize(x),
                  'guias': {k: serialize(a) for k, a in g.items()},
                  'referencia_externa': serialize(ref) if ref is not None else None}
        raw = json.dumps(inputs, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        return {'v': v, 'i': i, 'x': x, 'guides': g, 'reference': ref,
                'inputs': inputs, 'sha256': hashlib.sha256(raw).hexdigest(),
                'expectation': expectation}

    out = {}
    v,i,g=make(); g['E'][:]=.2; g['C'][:]=g['D_K'][:]=.1
    out['D01']=pack(v,i,g,'P: E=K=0.2, desacuerdo 0; error compartido 0.3.')
    v,i,g=make(); g['E'][:]=.2; g['C'][:]=g['D_K'][:]=.4
    out['D02']=pack(v,i,g,'P: E=0.2, K=0.8, diferencia 0.6; media 0.5.')
    v,i,g=make(4); g['E'][:]=[.5,.5,.5,.2]; g['C'][:]=g['D_K'][:]=np.array([.5,.5,.5,.8])/2
    out['D03']=pack(v,i,g,'P: desacuerdo [0,0,0,0.6], media 0.15, máximo 0.6.')
    v,i,g=make(); g['E'][:]=.8; g['C'][:]=g['D_K'][:]=.4; g['B'][:]=.8; g['A'][:]=1.3
    out['D04']=pack(v,i,g,'P: E=K=0.8; B y R+ orientadas=0.2; diferencia entre grupos=0.6.')
    v,i,g=make(); g['C'][:]=.2; g['D_K'][:]=0; g['E'][:]=.8
    out['D05']=pack(v,i,g,'P: C=K=0.2, E=0.8, diferencia 0.6.')
    v,i,g=make(); g['E'][:]=.2; g['C'][:]=g['D_K'][:]=.4
    out['D06']=pack(v,i,g,'P: pares [E,K] 0.6; [E,K,K,K] media 0.3.')
    v,i,g=make(3); g['C'][:]=.5; g['E'][:]=[.5,.8,np.nan]
    out['D07']=pack(v,i,g,'P: C/E 2/3, diferencias 0 y 0.3; última UNA_CANDIDATA.')
    v,i,g=make(); g['E'][0]=.2; g['E'][1]=.5; g['C'][0]=g['D_K'][0]=.4; g['C'][1]=g['D_K'][1]=.25
    out['D08']=pack(v,i,g,'P: E/K L 0.6, R 0; global por cuentas 0.3.')
    v,i,g=make(); g['E'][:]=.2; g['C'][:]=g['D_K'][:]=.1
    out['D09']=pack(v,i,g,'P: referencia externa equivocada 0.2 coincide; oráculo 0.5.', np.full(v.shape,.2))
    v,i,g=make(); v[:]=1; i[:]=-1
    out['D10']=pack(v,i,g,'X=0: sin candidatas comparables ni oráculo; abstención.')
    v, i, g = make(3)
    v[:, 0, :] = [[0, .5, 1], [1, 0, .5]]
    i[:] = 1-v
    g['E'][:] = v
    g['C'][:] = g['D_K'][:] = v/2
    out['D11'] = pack(v, i, g, 'W y P: E=K=oráculo, 3/3 por canal, desacuerdo y error cero.')
    return out
