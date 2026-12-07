"""Experimentos sintéticos: cálculo de estrategias separado de evaluación."""
import argparse
import json
from pathlib import Path
import numpy as np
from banco import project, channel_metrics, combined_metrics, serialize
from estrategias_combinacion import ORIENTATION, catalog, calculate, candidates
from fixtures_combinacion import cases

# Intersecciones y comparaciones declaradas antes de calcular resultados.
PAIRS = (("C_E_50","duplicacion_E"),("ind_E","E_K_50"),("ind_K","E_K_50"),
         ("seis_votos","dos_familias"),("ind_C","C_E_50"),
         ("ind_B","B_R+_50"),("K_R+_50","E_B_50"),
         ("ind_E","ind_K"))
METHODS=("W","P")
POLICIES=("ESTRICTA","RENORMALIZADA")

def coverage(x, valid):
    result=[]
    for c in range(2):
        n=int(valid[c].sum()); total=valid[c].size
        finite=np.isfinite(x[c]) & np.isfinite(np.abs(x[c])**2)
        with np.errstate(invalid="ignore",over="ignore"):
            covered=float(np.sum(np.abs(x[c][finite & valid[c]])**2))
            excluded=float(np.sum(np.abs(x[c][finite & ~valid[c]])**2))
        result.append({"estado":"NO_EVALUABLE" if n==0 else "EVALUABLE" if n==total else "PARCIAL",
                       "validas":n,"total":total,"abstenciones":total-n,
                       "indices":np.argwhere(valid[c]).tolist(),
                       "energia_cubierta":covered,"energia_excluida":excluded})
    return result

def evaluate(x, v, i, mask, selected, guide=None, target=None):
    """Evaluación posterior: solo aquí se leen fuentes verdaderas."""
    _, oracle, oracle_valid, eps, states = project(x,v)
    valid=selected & oracle_valid & np.isfinite(v) & np.isfinite(i)
    individual = guide is not None
    if guide is None:
        guide=np.full(x.shape,complex(np.nan,0))
        target=v
    channels=[channel_metrics(x[c],v[c],i[c],mask[c],valid[c],oracle[c],guide[c],target[c],eps[c]) for c in range(2)]
    return {"cobertura":coverage(x,valid), "por_canal":channels,
            "conjunto":combined_metrics(channels,eps), "oraculo":"ORACULO_NO_DESPLEGABLE",
            "oraculo_estado":states, "fase_guia":"INDIVIDUAL" if individual else "NO_APLICA",
            "cierre":"CONTROL_ALGEBRAICO_NO_SEPARACION"},valid

def as_trace(result, spec):
    out={"mascara":serialize(result["mask"]), "validez":serialize(result["valid"]),
         "familias_validas":serialize(result["familias_validas"]),
         "pesos_familias":serialize(result["pesos_familias"]), "familias":[]}
    for group in result["familias"]:
        out["familias"].append({"nombre":group["nombre"],"votos":group["votos"],
             "validez":serialize(group["valid"]),"votos_validos":serialize(group["votos_validos"]),
             "validez_votos":serialize(np.stack(group["validez_votos"])), "motivos_votos":[v.tolist() for v in group["motivos_votos"]], "pesos_efectivos":serialize(group["pesos"])})
    invalid=[]
    for ix in np.ndindex(result["valid"].shape):
        if not result["valid"][ix]:
            missing=[{"familia":f["nombre"],
                      "candidatas_ausentes":[{"candidata":name,"motivo":reason[ix]}
                          for (name,_),valid,reason in zip(f["votos"],f["validez_votos"],f["motivos_votos"],strict=True) if not valid[ix]]}
                     for f in result["familias"] if not f["valid"][ix]]
            invalid.append({"celda":list(ix),"motivo":"VOTOS_INSUFICIENTES_O_SIN_ENERGIA_X", "familias":missing})
    out["abstenciones_por_celda"]=invalid
    return out

def limited_counts(x, guides, spec, evaluation_valid, method):
    if method != "P":
        return None
    output=[]
    all_guides=candidates(guides)
    for family,_,votes in spec:
        for pos,(name,_) in enumerate(votes):
            raw,_,valid,_,_=project(x,all_guides[name])
            valid &= evaluation_valid
            output.append({"familia":family,"indice_voto":pos,"candidata":name,
                           "por_canal":[int(np.count_nonzero(valid[c] & ((raw[c]<0)|(raw[c]>1)))) for c in range(2)]})
    return output

def make_report():
    experiments={}
    specs=catalog()
    for fixture_id,case in cases().items():
        x,v,i=case["x"],case["v"],case["i"]
        g=case["guides"]; derived=candidates(g)
        info={"entradas":case["entradas"],"entradas_sha256":case["entradas_sha256"],
              "transformaciones_y_errores":case["transformaciones_y_errores"],
              "expectativa_previa":case["expectativa_previa"],
              "diferencias":{"E-K":serialize(g["E"]-derived["K"]),
                             "R+-B":serialize(derived["R+"]-g["B"]),
                             "R--B":serialize(derived["R-"]-g["B"])},
              "proyecciones_sin_acotar":{name:serialize(project(x,guide)[0]) for name,guide in derived.items()},
              "metodos":{}}
        for method in METHODS:
            info["metodos"][method]={}
            results_by_policy={}
            for policy in POLICIES:
                calculated={name:calculate(x,g,spec,method,policy) for name,spec in specs.items()}
                entry={"estrategias":{}, "comparaciones":{}}
                valid_evaluations={}
                for name, result in calculated.items():
                    spec=specs[name]
                    target=None; guide=None
                    if name.startswith("ind_"):
                        candidate=name[4:]; guide=derived[candidate]
                        target=v if ORIENTATION[candidate].startswith("vocal") else i
                    metric,evvalid=evaluate(x,v,i,result["mask"],result["valid"],guide,target)
                    valid_evaluations[name]=evvalid
                    entry["estrategias"][name]={"configuracion":spec,
                        "cobertura_nativa":coverage(x,result["valid"]),
                        "traza":as_trace(result,spec),"evaluacion":metric,
                        "proyecciones_limitadas":limited_counts(x,g,spec,evvalid,method)}
                for a,b in PAIRS:
                    common=valid_evaluations[a] & valid_evaluations[b]
                    comparisons={}
                    for name in (a,b):
                        guide=None; target=None
                        if name.startswith("ind_"):
                            candidate=name[4:]; guide=derived[candidate]
                            target=v if ORIENTATION[candidate].startswith("vocal") else i
                        metric, paired=evaluate(x,v,i,calculated[name]["mask"],common,guide,target)
                        comparisons[name]={"evaluacion":metric,
                            "proyecciones_limitadas":limited_counts(x,g,specs[name],paired,method)}
                    entry["comparaciones"][a+"__"+b]={"cobertura_comun":coverage(x,common),"estrategias":comparisons}
                info["metodos"][method][policy]=entry
                results_by_policy[policy]=(calculated,valid_evaluations)
            info["metodos"][method]["comparaciones_politicas"]={}
            for name in specs:
                strict, strict_valid = results_by_policy["ESTRICTA"]
                renorm, renorm_valid = results_by_policy["RENORMALIZADA"]
                common = strict_valid[name] & renorm_valid[name]
                comparison={}
                for policy,result in (("ESTRICTA",strict[name]),("RENORMALIZADA",renorm[name])):
                    guide=None; target=None
                    if name.startswith("ind_"):
                        candidate=name[4:]; guide=derived[candidate]
                        target=v if ORIENTATION[candidate].startswith("vocal") else i
                    metric,paired=evaluate(x,v,i,result["mask"],common,guide,target)
                    comparison[policy]={"evaluacion":metric,
                        "proyecciones_limitadas":limited_counts(x,g,specs[name],paired,method)}
                info["metodos"][method]["comparaciones_politicas"][name]={
                    "cobertura_comun":coverage(x,common),"politicas":comparison}
        experiments[fixture_id]=info
    return {"base":"ed15c71c674fd588b247543fce65cefe1fc70ea2","numpy":np.__version__,
            "estrategias_predeclaradas":specs,"comparaciones_predeclaradas":PAIRS,
            "fixtures":experiments,"oraculo":"ORACULO_NO_DESPLEGABLE",
            "advertencia":"Coeficientes independientes no garantizan STFT consistente; no es validación acústica ni perceptual."}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--salida",type=Path,required=True)
    args=parser.parse_args()
    raw=json.dumps(make_report(),ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    with args.salida.open("x",encoding="utf-8") as f:
        f.write(raw)

if __name__=="__main__":
    main()
