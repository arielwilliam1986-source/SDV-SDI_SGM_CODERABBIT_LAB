"""Ejecuta D01–D11: diagnóstico primero, evaluación sintética después."""
import argparse
import json
from itertools import combinations
from pathlib import Path
import numpy as np
from banco import project, serialize
from comparar_combinacion import evaluate as existing_metrics
from estrategias_combinacion import ORIENTATION, candidates, mask_for
from analisis_desacuerdo import NAMES, PAIRS, diagnostic
from fixtures_desacuerdo import cases


def evaluate(x, v, i, guides, method, reference=None):
    """Etapa posterior: el oráculo nunca regresa a diagnóstico ni combinaciones."""
    _, oracle, valid_truth, _, _ = project(x,v)
    valid_truth &= np.isfinite(v) & np.isfinite(i)
    gs=candidates(guides)
    masks={n:mask_for(x,gs[n],ORIENTATION[n],method) for n in NAMES}
    result={}
    for a,b in PAIRS:
        first,second=masks[a],masks[b]
        common=first['valid'] & second['valid'] & valid_truth
        ch=[]
        for c in range(2):
            sel=common[c]; n=int(sel.sum())
            r={'celdas':n, 'indices':np.argwhere(sel).tolist(),
               'error_medio_abs':{name:float(np.mean(np.abs(masks[name]['mask'][c][sel]-oracle[c][sel]))) if n else None for name in (a,b)},
               'oraculo':serialize(np.where(sel,oracle[c],np.nan))}
            if reference is not None:
                ok=sel & np.isfinite(reference[c])
                r['referencia_externa']={'celdas':int(ok.sum()),
                    'error_medio_abs':{name:float(np.mean(np.abs(masks[name]['mask'][c][ok]-reference[c][ok]))) if ok.any() else None for name in (a,b)}}
            ch.append(r)
        metrics={}
        for name in (a,b):
            guide=gs[name]
            target=v if ORIENTATION[name].startswith('vocal') else i
            native,_=existing_metrics(x,v,i,masks[name]['mask'],masks[name]['valid'],guide,target)
            paired,_=existing_metrics(x,v,i,masks[name]['mask'],common,guide,target)
            metrics[name]={'nativa':native,'interseccion':paired}
        result[a+'__'+b]={'oraculo':'ORACULO_NO_DESPLEGABLE','por_canal':ch,
                          'metricas_separacion':metrics}
    return result


def evaluate_strategies(x, v, i, native):
    """Métricas previas en coberturas nativa y común, sin retroalimentación."""
    result={}
    for policy, strategies in native['estrategias_fijas'].items():
        result[policy]={}
        for name, strategy in strategies.items():
            mask=np.asarray(strategy['mascara'],dtype=float)
            valid=np.asarray(strategy['validez'],dtype=bool)
            metrics,_=existing_metrics(x,v,i,mask,valid)
            result[policy][name]={'nativa':metrics}
    for name in native['estrategias_fijas']['ESTRICTA']:
        s=native['estrategias_fijas']['ESTRICTA'][name]
        r=native['estrategias_fijas']['RENORMALIZADA'][name]
        common=np.asarray(s['validez'],dtype=bool) & np.asarray(r['validez'],dtype=bool)
        for policy, data in (('ESTRICTA',s),('RENORMALIZADA',r)):
            metrics,_=existing_metrics(x,v,i,np.asarray(data['mascara'],dtype=float),common)
            result[policy][name]['interseccion_politicas']=metrics
    return result


def compare_strategy_errors(x, v, i, native):
    """Compara salidas prefijadas, usando verdad exclusivamente en esta etapa."""
    _, oracle, truth_valid, _, _ = project(x, v)
    truth_valid &= np.isfinite(v) & np.isfinite(i)
    prepared = {}
    for policy, strategies in native['estrategias_fijas'].items():
        prepared[policy] = {}
        for name, result in strategies.items():
            mask = np.asarray(result['mascara'], dtype=float)
            valid = np.asarray(result['validez'], dtype=bool)
            prepared[policy][name] = (mask, valid)

    def coverage(valid):
        n = int(valid.sum())
        return {'celdas': n, 'total': valid.size,
                'porcentaje': 100*n/valid.size if valid.size else None}

    def metrics(mask, truth, selected):
        err = np.abs(mask[selected]-truth[selected])
        if not err.size:
            return dict(mae=None, mse=None, error_maximo=None)
        return dict(mae=float(err.mean()), mse=float(np.mean(err**2)),
                    error_maximo=float(err.max()))

    def compare(left, right):
        a, va = left
        b, vb = right
        channels = {}
        for c, label in enumerate(('L', 'R')):
            common = va[c] & vb[c]
            selected = common & truth_valid[c]
            first = metrics(a[c], oracle[c], selected)
            second = metrics(b[c], oracle[c], selected)
            channels[label] = {
                'estado': 'EVALUABLE' if selected.any() else 'NOT_EVALUABLE',
                'cobertura_nativa': [coverage(va[c]), coverage(vb[c])],
                'cobertura_comun': coverage(common),
                'cobertura_evaluada': coverage(selected),
                'indices_comunes': np.argwhere(common).tolist(),
                'indices_evaluados': np.argwhere(selected).tolist(),
                'metricas': [first, second],
                'diferencia_primera_menos_segunda': {
                    k: first[k]-second[k] if first[k] is not None else None
                    for k in first},
            }
        return channels

    distinct = {
        policy: {a+'__'+b: compare(entries[a], entries[b])
                 for a, b in combinations(sorted(entries), 2)}
        for policy, entries in prepared.items()
    }
    strict, renormalized = (prepared[p] for p in ('ESTRICTA', 'RENORMALIZADA'))
    return {'entre_estrategias': distinct,
            'entre_politicas': {name: compare(strict[name], renormalized[name])
                                for name in sorted(strict)}}


def duplicate_report(x, guides, method):
    derived=candidates(guides)
    e=mask_for(x,derived['E'],ORIENTATION['E'],method)
    k=mask_for(x,derived['K'],ORIENTATION['K'],method)
    result=[]
    for c in range(2):
        sel=e['valid'][c] & k['valid'][c]
        ds=np.abs(e['mask'][c][sel]-k['mask'][c][sel])
        # Único E/K: d; con 3 copias declaradas de K: 3*d + 3*0 entre 6 pares.
        result.append({'celdas_comparables':int(sel.sum()), 'pares_unicos_por_celda':1,
                       'pares_con_copias_por_celda':6, 'copias_de_K':3,
                       'media_lista_unica':float(ds.mean()) if ds.size else None,
                       'media_lista_con_copias':float(ds.sum()*3/(ds.size*6)) if ds.size else None})
    return result


def report():
    output={}
    for ident,case in cases().items():
        results={}
        for method in ('W','P'):
            # El diagnóstico recibe exactamente X y guías; ni verdad ni nombre de fixture.
            native=diagnostic(case['x'],case['guides'],method)
            evaluation=evaluate(case['x'],case['v'],case['i'],case['guides'],method,case['reference'])
            results[method]={'diagnostico':native, 'evaluacion_posterior':evaluation,
                             'evaluacion_estrategias':evaluate_strategies(case['x'],case['v'],case['i'],native),
                             'evaluacion_cobertura_comun':compare_strategy_errors(case['x'],case['v'],case['i'],native),
                             'duplicacion_E_K':duplicate_report(case['x'],case['guides'],method)}
        output[ident]={'entradas':case['inputs'], 'entradas_sha256':case['sha256'],
                       'expectativa_antes_de_evaluar':case['expectation'], 'metodos':results}
    return {'base':'81d81785a1feba7d8c23e9700b75c88d656a9af3', 'numpy':np.__version__,
            'base_ampliacion':'aac6ef51403257071ee2e31c225ac015ed0845fd',
            'fixtures':output, 'oraculo':'ORACULO_NO_DESPLEGABLE',
            'advertencia':'Coeficientes complejos independientes no garantizan STFT consistente ni validan separación acústica o calidad perceptual.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,required=True)
    args=p.parse_args()
    raw=json.dumps(report(),ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n'
    with args.salida.open('x',encoding='utf-8') as f:
        f.write(raw)

if __name__=='__main__':
    main()
