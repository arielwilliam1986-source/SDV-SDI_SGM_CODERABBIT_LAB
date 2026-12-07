"""Cálculo de estrategias predefinidas, sin acceso a fuentes ni evaluadores."""
import numpy as np
from banco import project, w_mask

ORIENTATION = {"C":"vocal", "D_K":"vocal", "E":"vocal", "K":"vocal",
               "D_R":"vocal_hipotesis", "A-B":"vocal_hipotesis",
               "B":"instrumental", "R+":"instrumental_hipotesis",
               "R-":"instrumental_hipotesis", "A":"instrumental_hipotesis"}

# Declaradas antes de la evaluación. Cada familia es (nombre, peso, votos).
def catalog():
    specs = {}
    for name in ORIENTATION:
        specs["ind_"+name] = (("unica", 1., ((name,1.),)),)
    for a,b in (("C","E"),("E","K"),("B","R+"),("E","B"),("K","R+"),("K","B")):
        for w in (.25,.5,.75):
            specs[f"{a}_{b}_{int(w*100)}"] = (("unica",1.,((a,w),(b,1-w))),)
    specs["duplicacion_E"] = (("unica",1.,(("C",1.),("E",1.),("E",1.),("E",1.))),)
    specs["seis_votos"] = (("unica",1.,tuple((n,1.) for n in ("C","D_K","K","E","B","R+"))),)
    specs["dos_familias"] = (("karaoke",1.,tuple((n,1.) for n in ("C","D_K","K","E"))),
                              ("reverb",1.,(("B",1.),("R+",1.))))
    return specs

def candidates(guides):
    a, b, d, c, dk = (guides[k] for k in ("A","B","D_R","C","D_K"))
    with np.errstate(invalid="ignore", over="ignore"):
        return {**guides, "K":c+dk, "R+":a-d, "R-":a+d, "A-B":a-b}

def mask_for(x, guide, orientation, method):
    if orientation not in ("vocal","vocal_hipotesis","instrumental","instrumental_hipotesis"):
        raise ValueError("orientación desconocida")
    _, _, x_valid, _, _ = project(x,x)
    raw, clipped, p_valid, _, _ = project(x,guide)
    if method == "P":
        mask, valid = clipped, p_valid
    elif method == "W":
        mask, valid = w_mask(x,guide)
    else:
        raise ValueError("método desconocido")
    valid = valid & x_valid
    if orientation.startswith("instrumental"):
        mask = 1-mask
    reasons = np.full(valid.shape, "", dtype=object)
    reasons[~x_valid] = "X_NO_EVALUABLE"
    reasons[x_valid & ~np.isfinite(guide)] = "GUIA_NO_FINITA"
    reasons[x_valid & np.isfinite(guide) & ~valid] = method+"_INVALIDO_O_DESBORDE"
    return {"mask":np.where(valid,mask,np.nan), "valid":valid, "raw":raw, "motivos":reasons}

def combine(items, weights, policy):
    if policy not in ("ESTRICTA", "RENORMALIZADA"):
        raise ValueError("política desconocida")
    if len(items) != len(weights) or not items or any(not np.isfinite(w) or w <= 0 for w in weights):
        raise ValueError("pesos positivos requeridos")
    masks = np.stack([a["mask"] for a in items])
    available = np.stack([a["valid"] for a in items])
    weights = np.asarray(weights,dtype=float).reshape((-1,)+(1,)*(masks.ndim-1))
    weighted = np.where(available, weights, 0.)
    denom = weighted.sum(axis=0)
    usable = (denom > 0) & (available.all(axis=0) if policy == "ESTRICTA" else True)
    effective = np.full(masks.shape,np.nan)
    np.divide(weighted,denom[None,...],out=effective,where=usable[None,...])
    # Ceros solo como sumandos internos para votos ausentes; nunca como máscara de salida.
    numerator = np.sum(np.where(available,masks,0.)*weighted,axis=0)
    out=np.full(denom.shape,np.nan)
    np.divide(numerator,denom,out=out,where=usable)
    return {"mask":out, "valid":usable, "count":available.sum(axis=0), "weights":effective}

def calculate(x, guides, spec, method, policy):
    """Recibe exclusivamente X, guías y configuración; sin verdad ni etiquetas."""
    all_guides=candidates(guides)
    groups=[]
    for group_name, group_weight, votes in spec:
        items=[mask_for(x,all_guides[name],ORIENTATION[name],method) for name,_ in votes]
        result=combine(items,[weight for _,weight in votes],policy)
        groups.append((group_name,group_weight,votes,result,items))
    top=combine([r for _,_,_,r,_ in groups],[w for _,w,_,_,_ in groups],policy)
    return {"mask":top["mask"], "valid":top["valid"], "familias_validas":top["count"],
            "pesos_familias":top["weights"],
            "familias":[{"nombre":n,"votos":list(votes),"mask":r["mask"],"valid":r["valid"],
                         "votos_validos":r["count"],"pesos":r["weights"], "validez_votos":[a["valid"] for a in items], "motivos_votos":[a["motivos"] for a in items]}
                        for n,_,votes,r,items in groups]}
