"""Fixtures N01–N12; solo coeficientes sintéticos, sin archivos de audio."""
import copy
import hashlib
import json
import numpy as np
from banco import serialize

def _array(value, shape):
    return np.full(shape, value, dtype=np.complex128)

def cases():
    def base(shape=(2, 1, 1)):
        v = _array(.5, shape)
        i = _array(.5, shape)
        g = {k: _array(value, shape) for k, value in
             dict(A=1, B=.5, D_R=.5, C=.25, D_K=.25, E=.5).items()}
        return v, i, g

    def pack(name, v, i, g, changes, expectation):
        inputs = {"V": serialize(v), "I": serialize(i), "X": serialize(v+i),
                  "guias": {k: serialize(a) for k, a in g.items()}}
        raw = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return {"id": name, "v": v, "i": i, "x": v+i, "guides": g,
                "transformaciones_y_errores": changes, "expectativa_previa": expectation,
                "entradas": inputs, "entradas_sha256": hashlib.sha256(raw).hexdigest()}

    out = {}
    v, i, g = base(); g["C"][:]=.5; g["D_K"][:]=0; g["E"][:]=.2
    out["N01"] = pack("N01",v,i,g,"E=0.2 degradada; C=0.5; D_K=0", "Duplicar E aleja la media de 0.5.")
    v,i,g=base((2,1,4)); g["E"][:]=[.2,.2,.8,.8]; g["C"][:]=g["E"]/2; g["D_K"][:]=g["E"]/2
    out["N02"] = pack("N02",v,i,g,"E=K con errores del mismo signo", "E/K conserva el error individual.")
    v,i,g=base((2,1,4)); g["E"][:]=[.2,.2,.8,.8]; g["C"][:]=np.array([.2,.8,.2,.8])/2; g["D_K"][:]=g["C"]
    out["N03"] = pack("N03",v,i,g,"Errores cruzados E/K en las cuatro combinaciones", "Error cuadrático medio de E/K es la mitad del individual.")
    v,i,g=base(); g["E"][:]=.2; g["C"][:]=.1; g["D_K"][:]=.1
    out["N04"] = pack("N04",v,i,g,"Familia Karaoke degradada; B y R+ válidas", "P: E/B=K/R+=.35, seis votos=4/15, familias=.325.")
    v,i,g=base((2,2,2)); g["E"][:]=[[.5,.2],[.2,.5]]; g["C"][:]=np.array([[.2,.5],[.5,.2]])/2; g["D_K"][:]=g["C"]
    out["N05"] = pack("N05",v,i,g,"Calidad local alternada E/K", "Cada guía es mejor en diferentes celdas.")
    v,i,g=base((2,2,2)); g["E"][:]=.5; g["C"][:]=.5; g["D_K"][:]=0; g["E"][0,0,1]=np.nan; g["C"][1,1,0]=np.nan
    out["N06"] = pack("N06",v,i,g,"E no finita en L; C no finita en R", "C/E estricta 3/4; renormalizada 4/4 por canal.")
    v,i,g=base(); g["C"][:]=.8; g["D_K"][:]=0; g["E"][:]=.2; g["B"][:]=.8
    out["N07"] = pack("N07",v,i,g,"K vocal y B orientada discrepan", "K/B tiene media vocal .5.")
    v,i,g=base(); g["E"][:]=.5j; g["C"][:]=.5; g["D_K"][:]=0
    out["N08"] = pack("N08",v,i,g,"Guía E con fase de 90 grados", "E W≈0.190233430421 y P=0.")
    v,i,g=base((2,1,2)); v[:]=[.8,.2]; i[:]=[.2,.8]; g["E"][:]=v; g["C"][:]=v/2; g["D_K"][:]=v/2; g["B"][:]=i; g["D_R"][:]=v
    out["N09"] = pack("N09",v,i,g,"Dominancia alternada; E=V y B=I", "E y B orientadas coinciden en W y P; P=[.8,.2].")
    v,i,g=base(); g["C"][:]=.5; g["D_K"][:]=0; g["E"][:]=.2
    out["N10"] = pack("N10",v,i,g,"E degradada; pesos C/E fijados", "P con 25/75, 50/50, 75/25: .275, .35, .425.")
    v,i,g=base((2,1,2)); g["C"][:]=.5; g["D_K"][:]=0; g["E"][:]=[.2,np.nan]
    out["N11"] = pack("N11",v,i,g,"E ausente en segunda celda", "Estricto 1/2; renormalizado 2/2 con 100% C en segunda.")
    for name, sign in (("N12_positivo",1),("N12_negativo",-1)):
        v,i,g=base(); g["A"][:]=.8; g["B"][:]=.5; g["D_R"][:]=sign*.3
        out[name] = pack(name,v,i,g,"D_R=+0.3 o -0.3; sin corrección", "Una de R± es .5; la otra 1.1; P limita esta última.")
    return out

def swapped(case):
    """Copia de control que intercambia los canales de todas las entradas."""
    result=copy.deepcopy(case)
    for k in ("v","i","x"):
        result[k]=result[k][::-1].copy()
    result["guides"]={k:a[::-1].copy() for k,a in result["guides"].items()}
    return result
