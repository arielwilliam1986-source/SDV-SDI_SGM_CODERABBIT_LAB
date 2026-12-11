"""Verificación Inv4 de solo señales sintéticas. Ejecutar sin -O desde un clon."""
import argparse
from collections import Counter
import copy
import hashlib
import io
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import traceback
from unittest.mock import patch

import numpy as np
import soundfile as sf

REV = "3fd42c90f736f98c1834f1f7a3e40acc62f01b25"
MODULE_SHA = "eb9c8cbfb1788aa855a206fe068db6d2b498bcd6d1116d31bec3aafe94bfe64e"
DIR = "experimentos/v2_evaluaciones/elis/motor"
FILES = ("consenso_inv4.py", "consenso_inv2.py", "consenso_inv1.py",
         "motor_base.py", "motor_dual.py", "requirements.txt")
SEED, SR, N = 20261212, 44100, 32769
NUM_TOL, WAV_TOL = 2e-12, 4e-8
CONFIG = {
    "stat_mode": "cov_gls_simplex", "calibration_source": "blind_per_window",
    "fusion_domain": "mask_stft", "shrinkage_mode": "fixed_delta",
    "mask_extraction_mode": "projected_real", "epsilon": 2.0**-52,
    "mix_energy_floor": 1e-12, "tau_unc": .01, "shrinkage_delta": .25,
    "min_variance_floor": 1e-8, "deg_variance_tol": 1e-15,
    "min_model_weight": .05, "max_cov_cond": 1e10, "sum_tol": 1e-12,
    "kkt_tol": 1e-11, "prior_shrinkage_gamma": .5, "max_iters": 100,
    "window_frames": 16, "band_edges": [0, 777, 2049],
}
PRIOR = np.array([.2, .3, .5])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def close(actual, expected, tol=NUM_TOL):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=tol)
    return float(np.max(np.abs(np.asarray(actual) - expected)))


def rejects(callback, text):
    try:
        callback()
    except ValueError as exc:
        assert text in str(exc), str(exc)
        return {"exception": type(exc).__name__, "message": str(exc)}
    raise AssertionError(f"Se esperaba rechazo: {text}")


def oracle(h, b, floor):
    """Enumeración independiente de soportes; sistema KKT aumentado por cara."""
    k = len(b)
    if floor == 1 / k:
        return np.full(k, floor)
    best = None
    for n in range(1, k+1):
        for free in combinations(range(k), n):
            active = sorted(set(range(k)) - set(free))
            matrix = np.block([[h[np.ix_(free, free)], np.ones((n, 1))],
                               [np.ones((1, n)), np.zeros((1, 1))]])
            rhs = np.r_[b[list(free)] - floor * h[np.ix_(free, active)].sum(axis=1), 1-len(active)*floor]
            w = np.full(k, floor)
            w[list(free)] = np.linalg.solve(matrix, rhs)[:-1]
            if w.min() < floor - NUM_TOL:
                continue
            value = float(w @ h @ w / 2 - b @ w)
            if best is None or value < best[0]:
                best = value, w
    if best is None:
        raise AssertionError("El oráculo no halló cara factible")
    return best[1]


def run(repo, temp):
    paths = [f"{DIR}/{f}" for f in FILES]
    committed = [subprocess.check_output(["git", "-C", str(repo), "show", f"{REV}:{p}"]) for p in paths]
    source = (repo / paths[0]).read_bytes()
    if source != committed[0] or hashlib.sha256(source).hexdigest() != MODULE_SHA:
        raise SystemExit("BLOCKED: el módulo del checkout no coincide con el SHA autorizado.")
    data = subprocess.check_output(["git", "-C", str(repo), "archive", REV, *paths])
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(temp, filter="data")
    for p, expected in zip(paths, committed):
        if (temp/p).read_bytes() != expected:
            raise SystemExit(f"BLOCKED: copia no coincide con el commit: {p}")
    sys.path.insert(0, str(temp/DIR))
    import consenso_inv4 as inv
    assert Path(inv.__file__).resolve() == temp/paths[0]
    assert all(Path(sys.modules[m].__file__).resolve().parent == temp/DIR for m in
               ("consenso_inv1", "consenso_inv2", "motor_base", "motor_dual"))
    results = []

    def case(case_id, name, expected, callback):
        try:
            evidence = callback()
            json.dumps(evidence, allow_nan=False)
            results.append(dict(id=case_id, name=name, expected=expected, status="PASS", evidence=evidence))
        except Exception:
            results.append(dict(id=case_id, name=name, expected=expected, status="FAIL",
                                evidence=traceback.format_exc().replace(str(temp), "<TEMP>")))

    def cfg(**kw):
        return {**CONFIG, "min_observations": 1, **kw}

    def votes(seed=SEED):
        rng = np.random.default_rng(seed)
        return .45 + rng.uniform(-1, 1, (3, 4, 5))*np.outer(
            [.001, .02, .2, .4], [.12, 1, .6, .02, .7])

    v = votes()
    x = np.ones(v.shape[1:], dtype=np.complex128)

    def evaluate(vv=v, **kw):
        return inv._weights(x, vv, PRIOR, cfg(**kw))

    def fallback(state, reason, run_case):
        w, row = run_case()
        close(w, PRIOR, 0)
        assert row["state"] == state and row["fallback_reason"] == reason, row
        assert row["weight_source"] == "prior"
        return row

    def identical():
        row = fallback("zero_discrepancy_consensus","exact_zero_omega",
                       lambda: evaluate(np.full_like(v,.37)))
        assert row["ess_diff"] == row["mean_disagreement"] == 0
        return row
    case("A01","Votos idénticos","ESS=0, desacuerdo=0 y prior",identical)

    def disagreement(vv, require_axes=False):
        w, row = evaluate(vv)
        assert row["state"] == "estimated", row
        k, bins, frames = vv.shape
        # Varianza poblacional mediante diferencias pareadas, sin centrar como Inv4.
        scatter = np.empty((bins, frames))
        for f in range(bins):
            for t in range(frames):
                scatter[f, t] = sum((vv[i,f,t]-vv[j,f,t])**2 for i,j in combinations(range(k), 2))/k**2
        normalized = scatter/(scatter+CONFIG["tau_unc"])
        expected = float(normalized.mean())
        averaged_band = scatter.mean(axis=0)
        wrong = float(np.mean(averaged_band/(averaged_band+CONFIG["tau_unc"])))
        err = close(row["mean_disagreement"], expected)
        if require_axes:
            assert expected < wrong and wrong-expected > NUM_TOL
        return {"map_shape_ft": list(scatter.shape), "error_disagreement": err,
                "actual": row["mean_disagreement"], "expected": expected,
                "would_be_band_first": wrong, "weights": w.tolist()}

    case("A02", "Discrepancia pequeña", "Coincide con oráculo pareado por celda",
         lambda: disagreement(.5 + (v-.45)*1e-3))
    case("A03", "Frecuencia y tiempo heterogéneos", "Normalización por celda distinta de normalización por banda",
         lambda: disagreement(v, True))

    def reproducible():
        w1, r1 = evaluate(votes())
        w2, r2 = evaluate(votes())
        assert r1 == r2
        return {"weight_error": close(w1,w2,0), "seed": SEED}
    case("A04", "Semilla repetida", "Pesos y diagnóstico idénticos", reproducible)

    def normal_conditions():
        _, row = evaluate()
        d = v - v.mean(axis=0)
        omega = d.reshape(3,-1) @ d.reshape(3,-1).T / x.size
        delta, floor = CONFIG["shrinkage_delta"], CONFIG["min_variance_floor"]
        reg = (1-delta)*omega + np.eye(3)*(delta*max(np.trace(omega)/3,floor)+floor)
        r = reg/np.sqrt(np.outer(np.diag(reg),np.diag(reg)))
        h = r + CONFIG["prior_shrinkage_gamma"]*np.eye(3)
        expected = np.array([np.linalg.cond(a, 2) for a in (reg,r,h)])
        observed = np.array([row[k] for k in ("cond_omega_reg","cond_r_reg","cond_h_qp")])
        err = close(observed,expected,1e-10)
        assert row["qp_status"] == "certified"
        return {"observed_omega_r_h": observed.tolist(), "svd_reference": expected.tolist(), "error_cond": err}
    case("B01", "Matrices bien condicionadas", "Tres números de condición contra SVD", normal_conditions)
    case("B02", "Límite de Ω_reg", "Prior y causa de condición de Ω_reg",
         lambda: fallback("statistical_failure", "max_cov_cond_exceeded", lambda: evaluate(max_cov_cond=1.0)))
    vv = np.broadcast_to(np.array([.25,.75,.5])[:,None,None],v.shape).copy()
    def degenerate():
        row = fallback("degenerate_marginal_variance","unregularized_diagonal",lambda:evaluate(vv))
        assert row["ess_diff"] is None and row["mean_disagreement"] > 0
        return row
    case("B03","Marginal degenerada","Prior, ESS no evaluable y discrepancia positiva",degenerate)

    def guard(matrix, reason):
        cond, failure = inv._check_qp_matrix(matrix)
        assert failure == reason, (cond, failure)
        return {"condition": cond, "reason": failure}
    for case_id, name, mat, reason in (
        ("B04","Regular", np.diag([1.,2.,3.]), None),
        ("B05","Próxima a singularidad, admisible", np.diag([1.,1e-10,2.]), None),
        ("B06","Positiva pero excede límite", np.diag([1.,1e-17,2.]), "numerically_ill_conditioned"),
        ("B07","Singular", np.diag([1.,0.,2.]), "not_positive_definite"),
        ("B08","Indefinida", np.diag([1.,-1.,2.]), "not_positive_definite"),
        ("B09","No finita", np.diag([1.,np.nan,2.]), "nonfinite"),
        ("B10","No simétrica", np.array([[1.,.25],[0.,1.]]), "not_symmetric"),
    ):
        case(case_id, name, f"Guarda matricial: {reason or 'admisible'}",
             lambda mat=mat, reason=reason: guard(mat,reason))

    def matrix_fault(stage, category, expected):
        # Inyectar una matriz únicamente en la frontera indicada. La guarda y
        # el retorno al prior son reales; no sustituimos el veredicto de la guarda.
        real = inv._check_qp_matrix
        seen = []
        bad = {"condition":np.diag([1.,1e-17,1.]), "nonfinite":np.diag([1.,np.inf,1.]),
               "indefinite":np.diag([-1.,1.,1.]), "asymmetric":np.array([[1.,.25,0.],[0.,1.,0.],[0.,0.,1.]])}[category]
        def check(matrix):
            seen.append(matrix.copy())
            return real(bad if len(seen) == stage else matrix)

        with patch.object(inv, "_check_qp_matrix", side_effect=check), patch.object(
                inv, "_simplex_qp", wraps=inv._simplex_qp) as solver:
            row = fallback("statistical_failure", expected, evaluate)
            assert not solver.called
        assert row["cond_omega_reg"] < CONFIG["max_cov_cond"] and len(seen) == stage
        if stage == 2:
            close(seen[1], seen[0]+CONFIG["prior_shrinkage_gamma"]*np.eye(3),0)
            assert row["cond_r_reg"] is not None
        return row

    for i,(stage,cat,label,reason) in enumerate([
        (1,"condition","R","numerically_ill_conditioned"), (2,"condition","H","numerically_ill_conditioned"),
        (1,"indefinite","R","not_positive_definite"), (2,"nonfinite","H","nonfinite"),
        (2,"asymmetric","H","not_symmetric"), (1,"nonfinite","R","nonfinite"),
    ],11):
        tag = ("r_reg" if label == "R" else "h_qp") + "_" + reason
        case(f"B{i:02}",f"Ω admisible, {label} {cat} (inyección)",f"Prior y causa {tag}",
             lambda stage=stage,cat=cat,tag=tag: matrix_fault(stage,cat,tag))

    def qp(h, floor, expected_active):
        prior = np.full(len(h),1/len(h))
        c = cfg(min_model_weight=floor)
        w, row = inv._simplex_qp(h,prior,c)
        assert row["qp_status"] == "certified", row
        target = oracle(h,c["prior_shrinkage_gamma"]*prior,floor)
        err = close(w,target)
        assert np.count_nonzero(w == floor) == expected_active, w
        assert w.min() >= floor and w.max() <= 1 and abs(w.sum()-1) <= c["sum_tol"]
        assert max(row["kkt"][key] for key in ("stationarity","dual_violation","complementarity")) <= c["kkt_tol"]
        repeat, again = inv._simplex_qp(h,prior,c)
        assert row == again
        close(repeat,w,0)
        return {"weights":w.tolist(),"oracle":target.tolist(),"error_qp":err,**row}
    for i,(label,h,floor,active) in enumerate([
        ("Interior", np.diag([2.,3.,4.]),.05,0),
        ("Un piso", np.diag([1.,4.,100.]),.05,1),
        ("Dos pisos y empate", np.diag([1.,3.,100.,100.]),.06,2),
        ("Próximo al piso", np.diag([1.,4.,100.]),.0079,0),
        ("Todos en piso", np.diag([1.,4.,100.]),1/3,3),
        ("Cara degenerada: multiplicador nulo", np.diag([1.,1.,4.]),1/9,1),
    ],1):
        if i == 6:
            # 4*(1/9) = (1-1/9)/2 en aritmética exacta. El conjunto
            # activo representado depende del redondeo; comprobar KKT, no etiqueta.
            def weak(h=h,floor=floor):
                q = cfg(min_model_weight=floor, prior_shrinkage_gamma=0.)
                w, row = inv._simplex_qp(h,PRIOR,q)
                assert row["qp_status"] == "certified", row
                return {"error_qp":close(w,np.array([4.,4.,1.])/9), **row}
            case(f"C{i:02}",label,"Solución exacta y certificado pese a actividad débil",weak)
        else:
            case(f"C{i:02}",label,"Coincide con oráculo de caras, KKT y repetición",
                 lambda h=h,floor=floor,active=active:qp(h,floor,active))

    def inject_solver(kind):
        if kind == "singular":
            fault = {"side_effect":np.linalg.LinAlgError("sistema singular inyectado")}
        elif kind == "den":
            fault = {"return_value":np.zeros((3,2))}
        else:
            fault = {"return_value":np.array([[np.inf,1.],[.2,1.],[.3,1.]])}
        with patch.object(inv.np.linalg,"solve",**fault):
            return fallback("optimization_failure","numerical_failure",evaluate)
    for i,kind in enumerate(("singular","den","nonfinite"),7):
        case(f"C{i:02}", f"solve {kind} (inyección)", "Prior: numerical_failure",
             lambda kind=kind:inject_solver(kind))

    def budget():
        h = np.diag([1.,3.,100.])
        with patch.object(inv,"_simplex_qp",side_effect=lambda _,p,c: solver(h,p,c)):
            return fallback("optimization_failure","iteration_budget",lambda:evaluate(max_iters=1))
    solver = inv._simplex_qp
    case("C10","Presupuesto agotado (H de control)", "Prior: iteration_budget", budget)

    def strict_kkt():
        h = np.array([[1.7,.11,.18],[.11,1.9,.13],[.18,.13,1.6]])
        with patch.object(inv,"_simplex_qp",side_effect=lambda _,p,c:solver(h,p,c)):
            return fallback("optimization_failure","uncertified",lambda:evaluate(kkt_tol=1e-30))
    case("C11","KKT exigente (H de control)","Prior si el residuo supera 1e-30",strict_kkt)

    case("E01","Dimensiones inválidas","Rechazo",lambda:rejects(lambda:evaluate(v[:2]),"Dimensiones"))
    case("E02","NaN en máscara","Rechazo",lambda:rejects(lambda:evaluate(np.full_like(v,np.nan)),"no finitos"))
    case("E03","Máscara fuera de rango","Rechazo",lambda:rejects(lambda:evaluate(v+1),"fuera de rango"))
    case("E04","Inf en Mix","Rechazo",lambda:rejects(
         lambda:inv._weights(np.full(x.shape,complex(float("inf"),0)),v,PRIOR,cfg()),"no finitos"))
    case("E05","Sin criterio de suficiencia","Prior: support_criterion_missing",
         lambda:fallback("statistics_not_evaluable","support_criterion_missing",lambda:evaluate(min_observations=None)))
    case("E06","Muestras insuficientes","Prior: insufficient_observations",
         lambda:fallback("statistics_not_evaluable","insufficient_observations",lambda:evaluate(min_observations=x.size+1)))

    rng = np.random.default_rng(SEED)
    mix = rng.integers(-96,97,(N,2))/256
    mix[[0,-1]] = [[.25,-.125],[-.125,.25]]
    gains = {"inst_estimates":np.array([[2,6],[4,7],[9,10]]),
             "voc_estimates":np.array([[8,1],[10,3],[13,6]])}
    roles = {"inst_estimates":("instrumental","instrumental_full","sdv"),
             "voc_estimates":("vocal","full_vocal_with_reverb","sdi")}
    align = dict(declared_offset_samples=0, declared_trim_samples=0,
                 known_residual_lag_samples=0, declared_polarity_inverted=False)

    def describe(path):
        info = sf.info(path)
        return {"file_path": path.name, "sha256":digest(path),"format":info.format,"subtype":info.subtype,
                "bits":{"FLOAT":32,"PCM_24":24,"PCM_16":16}[info.subtype],
                "sample_rate":info.samplerate,"channels":info.channels,"num_samples":info.frames}

    def fixture(root, factors, missing=False):
        root.mkdir()
        sf.write(root/"mix.wav",mix,SR,subtype="FLOAT")
        md = describe(root/"mix.wav")
        manifest = {"mix_original":md}
        entries = []
        for group,(role,scope,branch) in roles.items():
            manifest[group] = []
            names = [f"{branch}-{i}" for i in range(3)]
            for pos,key in enumerate(names):
                path = root/f"{key}.wav"
                sf.write(path,mix*factors[group][pos]/16,SR,subtype=("FLOAT","PCM_24","PCM_16")[pos])
                row = {**describe(path),"id":key,"role":role,"target_scope":scope,
                       "source_mix_sha256":md["sha256"],"model_name":key,"family":"synthetic",
                       "domain_origin":"synthetic","representation":"waveform","transformations":[],
                       "lineage":{"kind":"direct","source_ids":[key],"parent_ids":[]},
                       "origin":{"run_id":"synthetic","source_ref":"origin.json"},
                       "alignment":{"status":"VERIFIED","evidence_ref":f"{key}.json"}}
                entries.append({k:row[k] for k in ("id","sha256","role","target_scope","model_name",
                                                    "family","lineage","transformations")})
                manifest[group].append(row)
                dump(root/f"{key}.json",{**align,"status":"VERIFIED","same_sample_index":True,
                     "conclusion":"Mismo índice y polaridad positiva por construcción.",
                     "source_mix_sha256":md["sha256"],"estimate_sha256":row["sha256"]})
            config = {**CONFIG,"shrinkage_delta":1.0,"prior_weights":{
                "L":dict(zip(names,[.18,.25,.57])),"R":dict(zip(names,[.51,.27,.22]))}}
            if not missing:
                config["support_ref"] = f"{branch}-support.json"
                # APPROVED solo ejercita el esquema de admisión con datos sintéticos.
                profile = dict(grid=inv.GRID,band_edges=config["band_edges"],window_frames=config["window_frames"],
                               mix_energy_floor=config["mix_energy_floor"],epsilon=config["epsilon"],
                               mask_extraction_mode=config["mask_extraction_mode"],vote_order=names,
                               counting_rule="all_cells_in_active_window_band")
                dump(root/config["support_ref"],dict(status="APPROVED",role=role,profile=profile,
                     min_observations=20,evidence_ref="synthetic-protocol.json"))
            manifest[f"branch_{branch}"] = config
        dump(root/"synthetic-protocol.json",{"only_fixture":True,"seed":SEED})
        dump(root/"origin.json",{"run_id":"synthetic","source_mix_sha256":md["sha256"],"estimates":entries})
        return manifest

    def snapshot(root):
        return {p.name:digest(p) for p in root.iterdir() if p.is_file()}

    def integral(name, factors, missing=False):
        root = temp/name
        m = fixture(root,factors,missing)
        inp = root/"manifest.json"
        dump(inp,m)
        before = snapshot(root)
        out = root/"export"
        r = inv.render_consensus(inp,out)
        assert set(p.name for p in out.iterdir()) == {"SDV.wav","SDI.wav","report.json"}
        assert read(out/"report.json") == r and snapshot(root) == before
        assert [r[k] for k in ("processing_status","status","experimental_validation","auditory_evaluation","C7")] == [
            "EXECUTED","OUTPUTS_WRITTEN","NOT_EXECUTED","NOT_EXECUTED","NOT_EXECUTED"]
        assert r["code_sha256"]["consenso_inv4.py"] == MODULE_SHA
        traced = r["input_and_evidence_sha256"]
        assert set(traced) == {str(root/key) for key in before if not (missing and key=="synthetic-protocol.json")}
        assert all(digest(Path(path)) == want for path,want in traced.items())
        notes, ys = {}, {}
        for group,(_,_,branch) in roles.items():
            path = out/f"{branch.upper()}.wav"
            y, rate = sf.read(path,dtype="float32",always_2d=True)
            meta = sf.info(path)
            assert (rate,meta.frames,meta.channels,meta.subtype)==(SR,N,2,"FLOAT")
            rec = r["outputs"][branch]
            assert rec["sha256"] == digest(path)
            assert rec["sha256_samples_f32le"] == hashlib.sha256(y.astype("<f4").tobytes()).hexdigest()
            br = r["branches"][f"branch_{branch}"]
            diag = br["diagnostics_lr"]
            win0 = []
            for ci,ch in enumerate(("L","R")):
                prior = np.array(list(m[f"branch_{branch}"]["prior_weights"][ch].values()))
                # delta=1 => R=I, interior: mezcla analítica de uniforme y prior.
                gamma = CONFIG["prior_shrinkage_gamma"]
                w = prior if missing else (np.ones(3)/3+gamma*prior)/(1+gamma)
                assert np.ptp(y[:,ci]) > 0
                for row in diag[ch]["windows_and_bands"]:
                    close(row["weights"],w)
                    if missing:
                        assert row["fallback_reason"]=="support_criterion_missing"
                    else:
                        assert row["qp_status"]=="certified"
                        close([row["cond_r_reg"],row["cond_h_qp"]],[1.,1.])
                if missing:
                    assert diag[ch]["counts"]["stat_fallback_to_prior"]==diag[ch]["decision_count"]
                assert not np.array_equal(y[:,0],y[:,1])
                win0.append(w @ (factors[group][:,ci]/16))
            err = close(y,mix*(1-np.array(win0)),WAV_TOL)
            rt = r["validation"]["per_branch"][branch]["roundtrip"]
            assert rt["sample_count"]==N and max(rt["max_error_lr"]) <= 1e-12
            assert min(rt["min_ola_denominator_lr"]) > 0
            notes[branch] = dict(error_wav=err,roundtrip_max_lr=rt["max_error_lr"],
                                 counters={ch:diag[ch]["counts"] for ch in ("L","R")})
            ys[branch] = y.copy()
        residual = mix-ys["sdv"]-ys["sdi"]
        close(r["metrics"]["residual"]["peak_lr"],np.max(abs(residual),axis=0))
        close(r["metrics"]["residual"]["rms_lr"],np.sqrt(np.mean(residual**2,axis=0)))
        return notes, ys, r

    baseline = {}
    def paired():
        notes, ys, report = integral("baseline",gains)
        baseline.update(ys=ys, report=report)
        return notes

    def independence():
        alt = copy.deepcopy(gains)
        alt["inst_estimates"][:,0] += [1,2,1]
        notes, ys, report = integral("instrumental_l_only",alt)
        assert not np.array_equal(ys["sdv"][:,0],baseline["ys"]["sdv"][:,0])
        close(ys["sdv"][:,1],baseline["ys"]["sdv"][:,1],0)
        close(ys["sdi"],baseline["ys"]["sdi"],0)
        for branch,ch in (("branch_sdv","R"),("branch_sdi","L"),("branch_sdi","R")):
            assert report["branches"][branch]["diagnostics_lr"][ch] == baseline["report"]["branches"][branch]["diagnostics_lr"][ch]
        return {**notes,"unaltered":["SDV R","SDI L","SDI R"], "unaltered_weights_and_diagnostics":True}
    case("D01","Render completo PI/QP por rama y canal","Oráculos analíticos, dos WAV y trazabilidad",paired)
    if baseline:
        case("D02","Cambiar solo instrumental L","SDV L cambia; SDV R y SDI quedan idénticos",independence)
    else:
        results.append(dict(id="D02",name="Aislamiento L/R y ramas",expected="Render de referencia",
                            status="BLOCKED",evidence="No hay referencia D01 válida."))
    case("D03","Render sin criterio de suficiencia","Prior en todas las celdas y estados separados",
         lambda:integral("no_support",gains,True)[0])

    def invalid_manifest(label, change, expected):
        root = temp/label
        m = fixture(root,gains)
        b = m["branch_sdv"]
        first = m["inst_estimates"][0]
        if change == "domain":
            b["fusion_domain"] = "waveform"
        elif change == "k":
            m["inst_estimates"].pop()
        elif change == "prior":
            b["prior_weights"]["L"][first["id"]] = 0.
        elif change in ("evidence","polarity"):
            f = root/first["alignment"]["evidence_ref"]
            e = read(f)
            e["declared_polarity_inverted" if change=="polarity" else "estimate_sha256"] = (
                True if change=="polarity" else "0"*64)
            dump(f,e)
        elif change == "hash":
            f = root/first["file_path"]
            f.write_bytes(f.read_bytes()+b"tampered")
        elif change == "profile":
            b["window_frames"] //= 2
        elif change in ("mono","nan","length","sr"):
            f = root/first["file_path"]
            y = mix.copy()
            if change == "nan":
                y[0,0] = np.nan
            if change == "mono":
                y = y[:,0]
            if change == "length":
                y = y[:-1]
            sf.write(f,y,48000 if change=="sr" else SR,subtype="FLOAT")
            first.update(describe(f))
            for filename, key in (("origin.json","sha256"),(first["alignment"]["evidence_ref"],"estimate_sha256")):
                f = root/filename
                record = read(f)
                target = record["estimates"][0] if key=="sha256" else record
                target[key] = first["sha256"]
                dump(f,record)
        inp = root/"manifest.json"
        dump(inp,m)
        before = snapshot(root)
        out = root/"output"
        result = rejects(lambda:inv.render_consensus(inp,out),expected)
        assert not out.exists() and snapshot(root)==before
        return result

    for i,(change,expected) in enumerate((
        ("domain","Solo Método 1B"),("k","K≥3"),("prior","fuera de rango"),
        ("evidence","evidencia temporal no vinculada"),("polarity","declared_polarity_inverted"),
        ("hash","SHA-256 no coincide"),("profile","suficiencia no corresponde"),
        ("mono","estéreo"),("nan","no finitas"),("length","longitud"),("sr","44.100"),
    ),7):
        tag = f"E{i:02}"
        case(tag,change,f"Rechazo: {expected}; sin archivos de salida",
             lambda tag=tag,change=change,expected=expected:invalid_manifest(tag,change,expected))

    for key,status,name,why in (
        ("X01","NOT_TESTED","C7","Restringido; NOT_EXECUTED."),
        ("X02","NOT_TESTED","Audio real, escucha y rendimiento de canciones","Fuera de alcance."),
        ("X03","BLOCKED","Fallo natural aislado de condición de H con R admisible",
         "H=R+gamma I y gamma≥0 no empeoran kappa_2 de una R SPD en aritmética exacta; B12 es inyección."),
    ):
        results.append(dict(id=key,name=name,status=status,expected="No afirmar cobertura natural",evidence=why))
    return {"revision":REV,"source_sha256":{f:digest(temp/DIR/f) for f in FILES},
            "versions":dict(python=sys.version.split()[0],numpy=np.__version__,soundfile=sf.__version__,
                            libsndfile=sf.__libsndfile_version__),
            "seed":SEED,"config":CONFIG,"counts":dict(Counter(r["status"] for r in results)),
            "results":results}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("BLOCKED: ejecutar sin -O.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path.cwd())
    args = p.parse_args()
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory(prefix="inv4-synthetic-") as tmp:
        result = run(args.repo.resolve(),Path(tmp).resolve())
    print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    sys.exit(int(result["counts"].get("FAIL",0)>0))
