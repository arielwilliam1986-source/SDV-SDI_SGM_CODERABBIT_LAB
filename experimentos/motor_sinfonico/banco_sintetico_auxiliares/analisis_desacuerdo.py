"""Diagnóstico sintético prefijado. No recibe fuentes verdaderas ni etiquetas."""
from itertools import combinations
import math
import numpy as np
from banco import project, serialize
from estrategias_combinacion import ORIENTATION, candidates, catalog, calculate, mask_for, combine
from comparar_combinacion import PAIRS as STRATEGY_PAIRS

NAMES = ('C', 'D_K', 'E', 'K', 'B', 'R+', 'R-', 'D_R', 'A-B', 'A')
FAMILY = {**{n:'karaoke' for n in ('C','D_K','E','K')},
          **{n:'reverb' for n in ('B','R+','R-','D_R','A-B','A')}}
DEPENDENCY = {'K':'C + D_K', 'R+':'A - D_R', 'R-':'A + D_R', 'A-B':'A - B'}
PAIRS = tuple(combinations(NAMES, 2))
POLICIES = ('ESTRICTA', 'RENORMALIZADA')


def item(mask, valid, method, reasons=None, provenance='misma_ejecucion_sintetica'):
    mask, valid = np.asarray(mask), np.asarray(valid, dtype=bool)
    if mask.shape != valid.shape or mask.ndim != 3 or mask.shape[0] != 2:
        raise ValueError('Se requiere rejilla [2, frecuencia, trama]')
    if np.any(valid & (~np.isfinite(mask) | (mask < 0) | (mask > 1))):
        raise ValueError('Máscara válida fuera de [0,1] o no finita')
    return {'mask': mask, 'valid': valid, 'method': method, 'orientation':'conservacion_vocal',
            'grid': mask.shape, 'provenance':provenance, 'reasons': reasons}


def _energies(x, selected):
    with np.errstate(over='ignore', invalid='ignore'):
        e = np.abs(x)**2
    finite = np.isfinite(x) & np.isfinite(e)
    def total(indices):
        with np.errstate(over='ignore', invalid='ignore'):
            s = float(np.sum(e[indices]))
        return s if np.isfinite(s) else None
    return e, total(finite & selected), total(finite & ~selected), int((~finite).sum())


def pair(x, first, second):
    """Dos estimaciones compatibles; nada de V/I, oráculos ni etiquetas de fixture."""
    x = np.asarray(x)
    if (first['method'] != second['method'] or first['orientation'] != second['orientation']
            or first['provenance'] != second['provenance'] or not first['provenance']
            or first['grid'] != second['grid'] or first['grid'] != x.shape):
        return {'estado':'NO_COMPARABLE', 'motivo':'METODO_REJILLA_ORIENTACION_O_PROCEDENCIA', 'por_canal':None}
    a, b = first['mask'], second['mask']
    va, vb = first['valid'], second['valid']
    common = va & vb
    signed = np.where(common, a-b, np.nan)
    absolute = np.abs(signed)
    channels = []
    for c in range(2):
        valid=common[c]; values=sorted(float(v) for v in absolute[c][valid]); n=len(values)
        q=lambda p: values[math.ceil(p*n)-1] if n else None
        e, covered, excluded, unknown = _energies(x[c], valid)
        if n and covered is not None and covered > 0:
            weighted=float(np.sum(e[valid]*absolute[c][valid])/covered)
            if not np.isfinite(weighted): weighted=None
        else:
            weighted=None
        states=[]
        for f,t in np.ndindex(valid.shape):
            state=('COMPARABLE' if va[c,f,t] and vb[c,f,t] else
                   'UNA_CANDIDATA' if va[c,f,t] or vb[c,f,t] else 'NO_EVIDENCIA')
            missing=[]
            for label, source in (('primera', first), ('segunda', second)):
                if not source['valid'][c,f,t]:
                    reason=source.get('reasons')
                    missing.append({'candidata':label, 'motivo':str(reason[c,f,t]) if reason is not None else 'NO_VALIDA'})
            states.append({'indice':[f,t], 'estado':state,
                           'abstencion_diagnostica':state != 'COMPARABLE', 'ausentes':missing})
        def profile(axis):
            result=[]
            for j in range(absolute[c].shape[axis]):
                vals = absolute[c][j,:] if axis==0 else absolute[c][:,j]
                ok = valid[j,:] if axis==0 else valid[:,j]
                result.append({'indice':j, 'n':int(ok.sum()), 'media':float(np.mean(vals[ok])) if ok.any() else None})
            return result
        channels.append({'estado':'NO_EVALUABLE' if n==0 else 'EVALUABLE' if n==valid.size else 'PARCIALMENTE_EVALUABLE',
                         'cobertura':{'primera':int(va[c].sum()),'segunda':int(vb[c].sum()),
                                      'comparable':n,'total':valid.size,'energia_cubierta':covered,
                                      'energia_excluida':excluded,'energia_no_finita_celdas':unknown},
                         'diferencia_firmada':serialize(signed[c]), 'diferencia_absoluta':serialize(absolute[c]),
                         'validez_comparable':serialize(valid), 'celdas':states,
                         'media':sum(values)/n if n else None, 'minimo':values[0] if n else None,
                         'maximo':values[-1] if n else None, 'cuantil_50':q(.5), 'cuantil_90':q(.9),
                         'distribucion_ordenada':values, 'media_ponderada_energia':weighted,
                         'denominador_energia':covered, 'por_frecuencia':profile(0), 'por_trama':profile(1)})
    n=sum(ch['cobertura']['comparable'] for ch in channels)
    total=sum(ch['media']*ch['cobertura']['comparable'] for ch in channels if ch['media'] is not None)
    return {'estado':'COMPARABLE' if n else 'NO_EVALUABLE', 'por_canal':channels,
            'conjunto_por_cuentas':{'n':n, 'media':total/n if n else None}}


def diagnostic(x, guides, method):
    """Etapa pura: candidatos, diagnósticos y estrategias fijas; sin oráculo."""
    if method not in ('W','P'):
        raise ValueError('W o P')
    gs=candidates(guides)
    items={}
    trace={}
    for name in NAMES:
        rec=mask_for(x,gs[name],ORIENTATION[name],method)
        items[name]=item(rec['mask'],rec['valid'],method,rec['motivos'])
        raw=rec['raw']
        clipped=rec['valid'] & ((raw<0)|(raw>1))
        trace[name]={'familia':FAMILY[name], 'orientacion_original':ORIENTATION[name],
                     'derivacion':DEPENDENCY.get(name), 'mascara_vocal':serialize(rec['mask']),
                     'validez':serialize(rec['valid']), 'motivos':rec['motivos'].tolist(),
                     'proyeccion_sin_acotar':serialize(raw) if method=='P' else None,
                     'proyecciones_limitadas_L_R':[int(np.count_nonzero(clipped[c])) for c in range(2)] if method=='P' else None}
    pairs={}
    for a,b in PAIRS:
        result=pair(x,items[a],items[b])
        result['tipo']='INTRAFAMILIA' if FAMILY[a]==FAMILY[b] else 'INTERFAMILIA'
        result['dependencia_declarada']={k:DEPENDENCY[k] for k in (a,b) if k in DEPENDENCY}
        pairs[a+'__'+b]=result
    # Resúmenes prefijados del fixture y agrupación histórica completa, por política.
    groups={}
    for policy in POLICIES:
        subsets={'karaoke_E_K':('E','K'), 'reverb_B_R+':('B','R+')}
        gi={}
        for name, names in subsets.items():
            combined=combine([items[n] for n in names], [1.]*len(names),policy)
            gi[name]=item(combined['mask'],combined['valid'],method)
            states=np.full(combined['count'].shape, 'NO_EVIDENCIA', dtype=object)
            states[combined['count']==1]='UNA_CANDIDATA'
            states[combined['count']==len(names)]='COMPARABLE'
            groups.setdefault(policy,{})[name]={'votos':names,'mascara':serialize(combined['mask']),
                'validez':serialize(combined['valid']), 'votos_validos':serialize(combined['count']),
                'estado_cobertura':states.tolist(),
                'pesos_efectivos':serialize(combined['weights'])}
        groups[policy]['comparacion']=pair(x,gi['karaoke_E_K'],gi['reverb_B_R+'])
    strategies={}
    strategy_pairs={}
    for policy in POLICIES:
        strategies[policy]={}
        for name,spec in catalog().items():
            calculated=calculate(x,guides,spec,method,policy)
            current=item(calculated['mask'],calculated['valid'],method)
            # Cada voto conserva su posición, incluso copias, para mostrar multiplicidad.
            comparisons=[]
            for family in calculated['familias']:
                for index,(candidate,_) in enumerate(family['votos']):
                    comparisons.append({'familia':family['nombre'],'indice':index,'candidata':candidate,
                                        'diferencia_salida_entrada':pair(x,current,items[candidate])})
            def states(f):
                n=f['votos_validos']; total=len(f['votos'])
                state=np.full(n.shape,'NO_EVIDENCIA',dtype=object)
                state[n==1]='UNA_CANDIDATA'
                if total>=2:
                    state[(n>=2)&(n<total)]='COBERTURA_PARCIAL'
                    state[n==total]='COMPARABLE'
                return state.tolist()
            strategies[policy][name]={'mascara':serialize(calculated['mask']), 'validez':serialize(calculated['valid']),
                'pesos_familias':serialize(calculated['pesos_familias']),
                'familias':[{'nombre':f['nombre'],'votos':f['votos'],'votos_validos':serialize(f['votos_validos']),
                             'mascara':serialize(f['mask']), 'validez':serialize(f['valid']), 'estado_cobertura':states(f),
                             'pesos_efectivos':serialize(f['pesos'])} for f in calculated['familias']],
                'comparacion_entradas':comparisons}
        def strategy_item(name):
            entry=strategies[policy][name]
            return item(np.asarray(entry['mascara'],dtype=float),np.asarray(entry['validez'],dtype=bool),method)
        strategy_pairs[policy]={a+'__'+b:pair(x,strategy_item(a),strategy_item(b)) for a,b in STRATEGY_PAIRS}
        families=strategies[policy]['dos_familias']['familias']
        k,r=(item(np.asarray(f['mascara'],dtype=float),np.asarray(f['validez'],dtype=bool),method) for f in families)
        groups[policy]['comparacion_agrupacion_historica_completa']=pair(x,k,r)
    policies={}
    for name in strategies['ESTRICTA']:
        s=strategies['ESTRICTA'][name]; r=strategies['RENORMALIZADA'][name]
        policies[name]=pair(x,item(np.asarray(s['mascara'],dtype=float),np.asarray(s['validez'],dtype=bool),method),
                            item(np.asarray(r['mascara'],dtype=float),np.asarray(r['validez'],dtype=bool),method))
    return {'metodo':method, 'candidatas':trace, 'pares':pairs, 'grupos_prefijados':groups,
            'estrategias_fijas':strategies, 'comparaciones_estrategias':strategy_pairs,
            'comparaciones_politicas':policies, 'dependencias':DEPENDENCY,
            'polaridad_D_R':'UNKNOWN', 'region':'todos los índices de la rejilla sintética',
            'advertencia':'K es derivada; la coincidencia no demuestra independencia ni calidad.'}
