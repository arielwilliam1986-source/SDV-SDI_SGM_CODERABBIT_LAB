#!/usr/bin/env python3
"""Banco aislado de coeficientes sintéticos; no procesa archivos de audio."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from fixtures import cases

POWER = 1.8
W_EPS = 1e-10
ABS_EPS = 1e-24
REL_EPS = 1e-12
PHASE_EPS = 1e-12

def project(x, g):
    """Proyección y cobertura por canal; celdas inválidas son NaN internos."""
    x, g = np.asarray(x, dtype=np.complex128), np.asarray(g, dtype=np.complex128)
    if x.shape != g.shape or x.ndim != 3 or x.shape[0] != 2:
        raise ValueError("Se requieren arreglos compatibles [2, frecuencia, trama]")
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        energy = np.abs(x)**2
        numer = np.real(g * np.conj(x))
    raw = np.full(x.shape, np.nan)
    valid = np.zeros(x.shape, dtype=bool)
    eps, states = [], []
    for c in range(2):
        finite_energy = np.isfinite(energy[c]) & np.isfinite(x[c])
        ref = float(np.max(energy[c][finite_energy])) if finite_energy.any() else 0.0
        threshold = max(ABS_EPS, REL_EPS * ref)
        eps.append(threshold)
        candidate = finite_energy & np.isfinite(g[c]) & np.isfinite(numer[c]) & (energy[c] > threshold)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            np.divide(numer[c], energy[c], out=raw[c], where=candidate)
        valid[c] = candidate & np.isfinite(raw[c])
        raw[c][~valid[c]] = np.nan
        n, total = int(valid[c].sum()), valid[c].size
        states.append("NO_EVALUABLE" if n == 0 else "EVALUABLE" if n == total else "PARCIALMENTE_EVALUABLE")
    return raw, np.clip(raw, 0, 1), valid, eps, states

def w_mask(x, g):
    """W con validez matemática propia y sin sustitutos para puntos inválidos."""
    x, g = np.asarray(x, dtype=np.complex128), np.asarray(g, dtype=np.complex128)
    if x.shape != g.shape or x.ndim != 3 or x.shape[0] != 2:
        raise ValueError("Se requieren arreglos compatibles [2, frecuencia, trama]")
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        a, b = np.abs(g)**POWER, np.abs(x-g)**POWER
        denom = a+b
        valid = np.isfinite(x) & np.isfinite(g) & np.isfinite(denom) & (denom > W_EPS)
        out = np.full(x.shape, np.nan)
        np.divide(a, denom, out=out, where=valid)
    valid &= np.isfinite(out)
    out[~valid] = np.nan
    return out, valid

def serialize(a):
    """Listas con null para celdas no evaluables; complejos como [real, imag]."""
    a = np.asarray(a)
    if np.iscomplexobj(a):
        return [[serialize(a[c].real), serialize(a[c].imag)] for c in range(a.shape[0])]
    if a.ndim:
        return [serialize(i) for i in a]
    if a.dtype.kind == "b":
        return bool(a)
    v = float(a)
    return v if np.isfinite(v) else None

def channel_metrics(x, v, i, m_v, valid, oracle_v, guide, target, eps):
    """Suma las energías sobre la misma cobertura; sin atribuir percepción."""
    mask = valid & np.isfinite(v) & np.isfinite(i) & np.isfinite(m_v) & np.isfinite(oracle_v)
    mi = 1-m_v
    def total(z):
        if not mask.any():
            return None
        with np.errstate(over="ignore", invalid="ignore"):
            s = float(np.sum(np.abs(z[mask])**2))
        return s if np.isfinite(s) else None
    def ratio(num, den):
        return num/den if num is not None and den is not None and den > eps else None
    count = int(mask.sum())
    with np.errstate(over="ignore", invalid="ignore"):
        ev = total(m_v*x-v)
        ei = total(mi*x-i)
        vocal = total(v)
        inst = total(i)
        leak_v = total(mi*v)
        leak_i = total(m_v*i)
        loss_v = total((1-m_v)*v)
        loss_i = total((1-mi)*i)
        close = total(x-(m_v*x+mi*x))
        energy_x = total(x)
        if count:
            errors = np.abs(m_v[mask]-oracle_v[mask])
            mean_err = float(np.mean(errors))
            max_err = float(np.max(errors))
        else:
            mean_err = max_err = None
    def phase(a, b):
        ok = mask & np.isfinite(a) & np.isfinite(b) & (np.abs(a)>PHASE_EPS) & (np.abs(b)>PHASE_EPS)
        with np.errstate(over="ignore", invalid="ignore"):
            z = a*np.conj(b)
        ok &= np.isfinite(z)
        return {"indices": np.argwhere(ok).tolist(), "radianes": np.angle(z[ok]).tolist(),
                "celdas": int(ok.sum())}
    return {
        "celdas_evaluadas": count, "indices_evaluados": np.argwhere(mask).tolist(),
        "energia_mix_evaluada": energy_x,
        "error_mascara_suma_abs": mean_err*count if mean_err is not None else None,
        "error_mascara_media_abs": mean_err, "error_mascara_max_abs": max_err,
        "error_fuente_v_suma": ev, "error_fuente_i_suma": ei,
        "rms_error_v": float(np.sqrt(ev/count)) if count and ev is not None else None,
        "rms_error_i": float(np.sqrt(ei/count)) if count and ei is not None else None,
        "energia_v": vocal, "energia_i": inst,
        "error_v_relativo": ratio(ev, vocal), "error_i_relativo": ratio(ei, inst),
        "fuga_v_sdi": leak_v, "fuga_v_sdi_relativa": ratio(leak_v, vocal),
        "fuga_i_sdv": leak_i, "fuga_i_sdv_relativa": ratio(leak_i, inst),
        "perdida_v": loss_v, "perdida_i": loss_i, "cierre_mix": close,
        "fase_sdv_vs_v": phase(m_v*x, v), "fase_sdi_vs_i": phase(mi*x, i),
        "fase_guia_vs_fuente": phase(guide, target),
    }

def combined_metrics(channels, eps):
    """Agregar sumas y denominadores, sin mezclar muestras de L/R."""
    keys = ("energia_mix_evaluada", "error_mascara_suma_abs", "error_fuente_v_suma",
            "error_fuente_i_suma", "energia_v", "energia_i", "fuga_v_sdi",
            "fuga_i_sdv", "perdida_v", "perdida_i", "cierre_mix")
    included = [j for j, c in enumerate(channels) if c["celdas_evaluadas"]]
    sums = {}
    for k in keys:
        val = sum(channels[j][k] for j in included) if included and all(
            channels[j][k] is not None for j in included) else None
        sums[k] = val if val is not None and np.isfinite(val) else None
    threshold = sum(eps[j] for j in included)
    def rel(n, d):
        return sums[n]/sums[d] if sums[n] is not None and sums[d] is not None and sums[d] > threshold else None
    count = sum(channels[j]["celdas_evaluadas"] for j in included)
    return {"canales_incluidos": ["LR"[j] for j in included], "celdas_evaluadas": count,
            "sumas": sums, "umbral_energia_conjunto": threshold,
            "error_mascara_media_abs": sums["error_mascara_suma_abs"]/count if count and sums["error_mascara_suma_abs"] is not None else None,
            "error_v_relativo": rel("error_fuente_v_suma", "energia_v"),
            "error_i_relativo": rel("error_fuente_i_suma", "energia_i"),
            "fuga_v_sdi_relativa": rel("fuga_v_sdi", "energia_v"),
            "fuga_i_sdv_relativa": rel("fuga_i_sdv", "energia_i")}

def fixed_fusion(x, guides):
    """Media fija de candidatas vocales válidas, sin selector ni pesos adaptativos."""
    _, _, x_valid, _, _ = project(x, x)
    values, masks = zip(*(w_mask(x, g) for g in guides), strict=True)
    valid = np.stack(masks) & x_valid[None, ...]
    stack = np.stack(values)
    count = valid.sum(axis=0)
    out = np.full(x.shape, np.nan)
    np.divide(np.where(valid, stack, 0).sum(axis=0), count, out=out, where=count > 0)
    return out, count

def evaluate(fixture):
    v, i = fixture["v"], fixture["i"]
    with np.errstate(over="ignore", invalid="ignore"):
        x = v+i
    guides = fixture["guides"]
    with np.errstate(over="ignore", invalid="ignore"):
        derived = {"R+": guides["A"]-guides["D_R"], "R-": guides["A"]+guides["D_R"],
                   "K": guides["C"]+guides["D_K"], "A-B": guides["A"]-guides["B"]}
    candidates = {**guides, **derived}
    # Directo = guía vocal; invertido = guía instrumental. A se prueba solo bajo hipótesis.
    vocal = {"C", "D_K", "E", "D_R", "A-B", "K"}
    _, oracle_v, oracle_valid, eps, states = project(x, v)
    _, oracle_i, _, _, _ = project(x, i)
    energy_ref = []
    with np.errstate(over="ignore", invalid="ignore"):
        xe = np.abs(x)**2
    for c in range(2):
        finite = np.isfinite(x[c]) & np.isfinite(xe[c])
        energy_ref.append(float(np.max(xe[c][finite])) if finite.any() else None)
    inputs = {"V": serialize(v), "I": serialize(i), "X": serialize(x),
              "guias": {k: serialize(a) for k, a in guides.items()},
              "contradiccion_declarada": fixture["contradiccion_declarada"]}
    encoded = json.dumps(inputs, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    out = {"entradas": inputs, "entradas_sha256": hashlib.sha256(encoded).hexdigest(),
           "oraculo": {"vocal": serialize(oracle_v), "instrumental": serialize(oracle_i),
                       "validez": serialize(oracle_valid), "energia_referencia_L_R": energy_ref, "epsilon_x": eps, "estado_L_R": states},
           "candidatas": {},
           "contradiccion": "CONTRADICCION" if fixture["contradiccion_declarada"] else "NO_DECLARADA"}
    for name, g in candidates.items():
        p, p_clip, p_valid, _, _ = project(x, g)
        w, w_valid = w_mask(x, g)
        rec = {"orientacion": "vocal" if name in vocal else "instrumental_hipotesis" if name == "A" else "instrumental",
               "guia": serialize(g), "proyeccion_sin_acotar": serialize(p),
               "W_validez_matematica": serialize(w_valid), "metodos": {}}
        for label, m, valid in (("W", w, w_valid), ("proyeccion", p_clip, p_valid)):
            valid = valid & oracle_valid
            m = np.where(valid, m, np.nan)
            mv = m if name in vocal else 1-m
            metrics = [channel_metrics(x[c], v[c], i[c], mv[c], valid[c], oracle_v[c],
                                       g[c], v[c] if name in vocal else i[c], eps[c]) for c in range(2)]
            n = [int(valid[c].sum()) for c in range(2)]
            total = valid.shape[1]*valid.shape[2]
            def safe_energy(c, selection):
                with np.errstate(over="ignore", invalid="ignore"):
                    value = float(np.sum(np.abs(x[c][selection])**2))
                return value if np.isfinite(value) else None
            energy = [safe_energy(c, valid[c]) for c in range(2)]
            available_energy = [safe_energy(c, oracle_valid[c]) for c in range(2)]
            reasons = []
            for index in np.ndindex(valid.shape):
                if not valid[index]:
                    why = []
                    if not np.isfinite(x[index]):
                        why.append("X_NO_FINITO")
                    elif not np.isfinite(xe[index]):
                        why.append("ENERGIA_X_DESBORDE")
                    elif xe[index] <= eps[index[0]]:
                        why.append("X_ENERGIA_INSUFICIENTE")
                    if not np.isfinite(g[index]):
                        why.append("GUIA_NO_FINITA")
                    if not oracle_valid[index]:
                        why.append("ORACULO_NO_EVALUABLE")
                    if not (w_valid if label == "W" else p_valid)[index]:
                        why.append("FORMULA_NO_VALIDA_O_DESBORDE")
                    reasons.append({"celda": list(index), "motivos": why})
            rec["metodos"][label] = {
                "mascara_objetivo": serialize(m), "mascara_vocal": serialize(mv),
                "validez": serialize(valid), "abstenciones_por_celda": reasons, "por_canal": metrics,
                "cobertura_L_R": [{"validas": n[c], "total": total,
                    "abstenciones": total-n[c], "estado": "ABSTENER" if n[c] == 0 else "PARCIAL" if n[c] < total else "EVALUABLE",
                    "energia_valida": energy[c], "energia_oraculo": available_energy[c],
                    "fraccion_energia": energy[c]/available_energy[c] if energy[c] is not None and available_energy[c] is not None and available_energy[c] > eps[c] else None}
                    for c in range(2)],
                "conjunto": combined_metrics(metrics, eps),
            }
            if label == "proyeccion":
                limited = valid & ((p < 0) | (p > 1))
                for c, coverage in enumerate(rec["metodos"][label]["cobertura_L_R"]):
                    coverage["proyecciones_limitadas"] = int(np.count_nonzero(limited[c]))
        out["candidatas"][name] = rec
    fused, fusion_count = fixed_fusion(x, [guides["C"], guides["E"]])
    out["fusion_fija_C_E"] = {
        "mascara_vocal": serialize(fused), "votos_validos": serialize(fusion_count),
        "abstenciones_L_R": [int((fusion_count[c] == 0).sum()) for c in range(2)],
        "regla": "media de W válidas por celda; sin selector; 50/50 si ambas válidas"}
    if fixture["contradiccion_declarada"]:
        out["control_abstencion"] = {"estado": "ABSTENER", "motivo": "contradicción declarada del fixture; control no desplegable",
                                     "mascara": None}
    duplicated, duplicated_count = fixed_fusion(x, [guides["C"], guides["E"], guides["E"], guides["E"]])
    out["control_duplicacion"] = {"mascara_vocal": serialize(duplicated),
                                 "votos_validos": serialize(duplicated_count)}
    fusion_valid = (fusion_count > 0) & oracle_valid
    no_guide = np.full(x.shape, complex(float("nan"), 0))
    fusion_metrics = [channel_metrics(x[c], v[c], i[c], fused[c], fusion_valid[c], oracle_v[c],
                                      no_guide[c], v[c], eps[c]) for c in range(2)]
    out["fusion_fija_C_E"]["por_canal"] = fusion_metrics
    out["fusion_fija_C_E"]["conjunto"] = combined_metrics(fusion_metrics, eps)
    out["diferencias"] = {"K_vs_E": serialize(guides["E"]-derived["K"]),
                           "R+_vs_B": serialize(derived["R+"]-guides["B"]),
                           "R-_vs_B": serialize(derived["R-"]-guides["B"])}
    return out

def report():
    data = {name: evaluate(case) for name, case in cases().items()}
    return {"version": 1, "base_diseno": "284c8dc861873798d3baea8531988a955690e117",
            "python_numpy": np.__version__, "fixtures": data,
            "limitacion": "Coeficientes complejos independientes pueden no ser STFT consistente. No es validación acústica ni perceptual."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, help="Escribir JSON nuevo, sin sobrescribir")
    args = parser.parse_args()
    raw = json.dumps(report(), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n"
    if args.salida:
        with args.salida.open("x", encoding="utf-8") as f:
            f.write(raw)
    else:
        print(raw, end="")

if __name__ == "__main__":
    main()
