"""Banco aislado. Ejecutar con Python 3.14, NumPy y SoundFile del requirements fijado."""
import argparse
import copy
import hashlib
import io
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

REV = "2b1c38e98a5b5cb395a4ff5b25b8a4a578da9a64"
DIR = "experimentos/v2_evaluaciones/elis/motor"
FILES = ("consenso_inv2.py", "consenso_inv1.py", "motor_base.py", "motor_dual.py", "requirements.txt")
COMBOS = {
    "mask_stft": ("median", "trimmed_mean", "winsorized_mean", "huber_irls", "tukey_biweight_irls"),
    "waveform": ("median",),
    "complex_stft": ("geometric_median", "huber_complex"),
}
IRLS = ("huber_irls", "tukey_biweight_irls", "huber_complex")
EPS = 2.0**-52
NUM_TOL, WAV_TOL = 1e-12, 2e-7
RATE, N, SEED = 44100, 32769, 20261211


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def close(actual, expected, tol=NUM_TOL):
    np.testing.assert_allclose(actual, expected, atol=tol, rtol=0)
    return float(np.max(np.abs(np.asarray(actual) - expected)))


def reject(fn, reason, diagnostic=None):
    try:
        fn()
    except ValueError as exc:
        assert reason in str(exc), str(exc)
        details = getattr(exc, "diagnostics", {})
        if diagnostic:
            assert details.get(diagnostic, 0) > 0, details
        return {"error": str(exc), "diagnostics": details}
    raise AssertionError("No se rechazó la entrada")


def run(repo, root):
    archive = subprocess.check_output(["git", "-C", str(repo), "archive", REV, *[f"{DIR}/{f}" for f in FILES]])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(root, filter="data")
    source = root / DIR
    sys.path.insert(0, str(source))
    import consenso_inv2 as inv
    import consenso_inv1
    import motor_base
    import motor_dual
    assert all(Path(m.__file__).resolve().parent == source for m in
               (inv, consenso_inv1, motor_base, motor_dual))
    for f in FILES:
        assert (source / f).read_bytes() == subprocess.check_output(
            ["git", "-C", str(repo), "show", f"{REV}:{DIR}/{f}"])

    rows = []

    def case(label, expected, fn):
        try:
            rows.append({"case": label, "expected": expected, "status": "PASS", "observed": fn()})
        except Exception:
            rows.append({"case": label, "expected": expected, "status": "FAIL",
                         "observed": traceback.format_exc().replace(str(root), "<TEMP>")})

    def grid(left, right=None):
        return np.column_stack((left, left if right is None else right)).reshape(-1, 2, 1, 1)

    geo = {"epsilon_w": .01, "den_eps": 1e-12, "tol": NUM_TOL, "max_iters": 500}
    dump(root / "lab-check.json", {"scope": "synthetic-only fixture", "production_calibration": False})
    dump(root / "calibration.json", {"status": "VALIDATED", "validation_ref": "lab-check.json",
         "parameters": geo, "stft_grid": inv.GRID, "den_eps_units": "inverse_spectral_magnitude"})

    def config(domain, method, mode="independent_lr", low=1, high=0, **extra):
        c = {"fusion_domain": domain, "robust_method": method}
        if domain == "mask_stft":
            c.update(mask_extraction_mode="projected_real", epsilon=EPS)
        if method in ("trimmed_mean", "winsorized_mean"):
            c["trim_params"] = {"p_low": low, "p_high": high}
        if method == "geometric_median":
            c["geometric_params"] = {**geo, "calibration_ref": "calibration.json"}
        if method in IRLS:
            p = {"threshold": .75, "den_eps": 1e-12, "tol": NUM_TOL, "max_iters": 200}
            p.update({"alpha_min": .1, "epsilon_amp": .05} if method == "huber_complex"
                     else {"scale_floor": .1})
            c.update(m_estimator_params={**p, **extra}, stereo_weight_coupling=mode)
            if mode == "joint_lr_distance":
                c.update(silent_channel_ratio=.01, silent_energy_floor=1e-12)
        return c

    def params(c, k):
        return inv._parameters(c, k, root, {}, {})

    def agg(v, c):
        return inv._aggregate(v, np.ones(v.shape[1:]), params(c, len(v)))

    for domain, methods in COMBOS.items():
        for method in methods:
            c = config(domain, method)
            label = f"{domain}/{method}"
            case(f"N {label} K2", "Rechazo K < 3", lambda c=c: reject(lambda: params(c, 2), "K >= 3"))
            for k in (3, 4):
                def identical(c=c, k=k, domain=domain):
                    a, b = (.25 + .5j, -.25 + 1j) if domain == "complex_stft" else (.25, .75)
                    v = grid([a]*k, [b]*k)
                    return {"max_error": close(agg(v, c)[0], v[0])}
                case(f"N {label} idénticos K{k}", "Centro idéntico y finito", identical)
    forbidden = [(d, m) for d in COMBOS for m in sorted({x for ms in COMBOS.values() for x in ms})
                 if m not in COMBOS[d]]
    for d, m in forbidden:
        case(f"N prohibido {d}/{m}", "Rechazo método/dominio",
             lambda d=d, m=m: reject(lambda: params(config(d, m), 4), "Método/dominio"))

    def orders(method, v, low, high, expected, discarded, winsorized):
        v = grid(v)
        a, c, r, d, w = agg(v, config("mask_stft", method, low=low, high=high))
        diag = inv._Diagnostics()
        diag.add(v, c, r, d, w)
        out = diag.report("mask_stft", False)
        close(a, expected)
        close(out["discarded_fraction_lr"], discarded)
        close(out["winsorized_fraction_lr"], winsorized)
        close(out["reduced_fraction_lr"], 0)
        return {"center": a.ravel().tolist(), "discarded": discarded, "winsorized": winsorized}

    for method in ("trimmed_mean", "winsorized_mean"):
        for low, high, data, center in (
            (1, 1, [0, .125, .375, 1], .25),
            (0, 1, [0, .25, 1], .125 if method == "trimmed_mean" else 1/6),
            (1, 2, [0, .25, .5, .75, 1], .375 if method == "trimmed_mean" else .4),
            (0, 1, [0, .5, .5], .25 if method == "trimmed_mean" else 1/3),
        ):
            k = len(data)
            discarded = (low+high)/k if method == "trimmed_mean" else 0
            winsorized = (low+high)/k if method == "winsorized_mean" and data[-1] != data[-2] else 0
            case(f"N {method} K{k} colas {low}/{high} {data}",
                 f"centro={center}; descarte={discarded}; winsorización efectiva={winsorized}",
                 lambda method=method, data=data, low=low, high=high, center=center,
                 discarded=discarded, winsorized=winsorized:
                 orders(method, data, low, high, center, discarded, winsorized))
        case(f"N {method} K3 bilateral", "Rechazo por núcleo menor que dos",
             lambda method=method: reject(lambda: params(config("mask_stft", method, high=1), 3), "núcleo"))

    def geom(v, expected, **kw):
        a, c = inv._geometric_median(grid(v), {**geo, **kw})
        if kw.get("den_eps", 0) >= 100:
            assert c["weiszfeld_fallback_denominator"] == 2
        else:
            assert c["weiszfeld_converged"] == 2
        return {"max_error": close(a, expected), "counts": c}

    case("N Weiszfeld triángulo equilátero complejo", "Centro en 0 por simetría",
         lambda: geom([1, -.5 + .5j*np.sqrt(3), -.5 - .5j*np.sqrt(3)], 0))
    case("N Weiszfeld denominador insuficiente", "Media 3+1j y contador de fallback",
         lambda: geom([1+1j, 2+1j, 6+1j], 3+1j, den_eps=100))
    for suffix, v, options, key, msg in (
        ("agotamiento", [0, 1+1j, 4j], {"max_iters": 1}, "weiszfeld_non_converged", "presupuesto"),
        ("no finito", [0, np.inf, 1j], {}, "weiszfeld_invalid_iterate", "no finito"),
    ):
        case(f"N Weiszfeld {suffix}", key, lambda v=v, options=options, key=key, msg=msg:
             reject(lambda: inv._geometric_median(grid(v), {**geo, **options}), msg, key))
    bad_geo = config("complex_stft", "geometric_median")
    bad_geo["geometric_params"]["calibration_ref"] = "ausente.json"
    case("N Weiszfeld sin respaldo", "Rechazo antes de habilitar la vía",
         lambda: reject(lambda: params(bad_geo, 3), "pendiente"))

    def irls(method, v, mode="independent_lr", **kw):
        domain = "complex_stft" if method == "huber_complex" else "mask_stft"
        return agg(v, config(domain, method, mode, **kw))

    def irls_gate(kind):
        v = grid([0, .25, 1])
        cfg = config("mask_stft", "huber_irls", tol=10, max_iters=1)
        if kind == "improvement":
            a, c, *_ = agg(v, cfg)
            assert c["irls_retained_lower_objective"] == c["irls_converged"] == 2
            assert (a > .25).all()
            return {"center": a.ravel().tolist(), "counts": c}
        # Inyección aislada del objetivo: no altera candidatos ni el código fuente.
        final = {"tie": 1., "worse": 2., "nonfinite": np.inf}[kind]
        with patch.object(inv, "_loss", side_effect=[np.full((len(v), 2, 1), final), np.ones((len(v), 2, 1))]):
            a, c, *_ = agg(v, cfg)
        assert c["irls_converged"] == 2 and c["irls_retained_lower_objective"] == 0
        return {"max_error": close(a, .25, 0), "counts": c}

    for name in ("improvement", "tie", "worse", "nonfinite"):
        case(f"N IRLS celda convergida {name}", "Convergencia 2; mejora estricta o semilla según objetivo",
             lambda name=name: irls_gate(name))

    def fallback(method, v, expected, key, **kw):
        a, c, r, d, _ = irls(method, v, **kw)
        assert c[key] == 2 and not np.any(r) and not np.any(d)
        return {"max_error": close(a, expected), "counts": c}

    case("N Tukey todos los pesos nulos", "Semilla 0.5 y dos fallbacks",
         lambda: fallback("tukey_biweight_irls", grid([0, 0, 1, 1]), .5,
                          "irls_fallback_zero_weight", threshold=.1))
    case("N Huber denominador bajo el piso", "Semilla 0.25 y dos fallbacks",
         lambda: fallback("huber_irls", grid([0, .25, 1]), .25, "irls_fallback_zero_weight", den_eps=2.))
    def tukey_discards():
        v = grid([.1, .2, .25, 1.])
        a, counts, r, d, w = irls("tukey_biweight_irls", v, threshold=.5, prior_weights=[.1, .4, .3, .2])
        assert counts["irls_retained_lower_objective"] == 2
        assert (a > .2).all() and (a < .225).all()
        close(d, 2, 0)
        diag = inv._Diagnostics()
        diag.add(v, counts, r, d, w)
        info = diag.report("mask_stft", False)
        close(info["discarded_fraction_lr"], .5, 0)
        close(info["winsorized_fraction_lr"], 0, 0)
        return {"center_lr": a.ravel().tolist(), "counts": counts,
                "discarded_fraction_lr": info["discarded_fraction_lr"]}

    case("N Tukey pesos nulos parciales", "Dos votos de cuatro descartados por celda aceptada", tukey_discards)

    def exhausted():
        with patch.object(inv, "_loss", return_value=np.ones((3, 2, 1))):
            return fallback("huber_irls", grid([0, .25, 1]), .25, "irls_non_converged",
                            max_iters=1, tol=1e-20)
    case("N Huber agotamiento sin mejora", "Semilla y contador de no convergencia (empate inyectado)", exhausted)
    def joint(mode):
        # La rama R es afín de L. Si comparten pesos, mantienen la relación;
        # cambiar R no modifica L en el modo independiente.
        l = [.05, .2, .9]
        v = grid(l, [.3 + .5*x for x in l])
        a, c, *_ = irls("huber_irls", v, mode)
        if mode == "joint_lr_distance":
            close(a[1], .3+.5*a[0])
            dist = inv._distances(v.reshape(3, 2, -1), a.reshape(2, -1),
                                  np.ones((2,1)), np.ones((2,1), dtype=bool))
            close(dist[:, 0, 0], np.sqrt(np.mean((v-a)**2, axis=1)).ravel())
        else:
            b, *_ = irls("huber_irls", grid(l, [.9, .05, .1]), mode)
            close(a[0], b[0], 0)
        assert a[0].item() != a[1].item()
        return {"center_lr": a.ravel().tolist(), "counts": c}
    for mode in ("independent_lr", "joint_lr_distance"):
        case(f"N estéreo {mode}", "Separación de señales y acoplamiento solo estadístico",
             lambda mode=mode: joint(mode))

    def radial():
        v = grid([0j, .25+.5j, 2+1j], [.1j, .25+.5j, -.5+1j])
        cfg = config("complex_stft", "huber_complex", tol=10, max_iters=1)
        p = cfg["m_estimator_params"]
        init = np.median(v.real, axis=0) + 1j*np.median(v.imag, axis=0)
        r = abs(v-init)
        sigma = np.maximum(1.4826*np.median(r, axis=0), p["alpha_min"] *
                           np.maximum(np.median(abs(v), axis=0), p["epsilon_amp"]))
        w = np.minimum(1., p["threshold"]/np.maximum(r/sigma, p["threshold"]))
        candidate = (w*v).sum(axis=0)/w.sum(axis=0)
        def loss(x):
            q = abs(v-x)/sigma
            t = p["threshold"]
            return np.where(q <= t, q*q/2, t*(q-t/2)).mean(axis=0)
        improved = loss(candidate) < loss(init)
        assert improved.any()
        a, c, *_ = agg(v, cfg)
        return {"max_error": close(a, np.where(improved, candidate, init)), "counts": c}
    case("N Huber complejo radial", "Candidato y objetivo de referencia euclídeos por fasor", radial)

    base = root / "inputs"
    base.mkdir()
    rng = np.random.default_rng(SEED)
    mix = rng.integers(-100, 101, size=(N, 2))/256
    mix[[0, -1]] = [[.25, -.125], [-.25, .125]]
    sf.write(base/"mix.wav", mix, RATE, subtype="FLOAT")

    def descriptor(path):
        meta = sf.info(path)
        return {"file_path": path.name, "sha256": sha(path), "format": meta.format,
                "subtype": meta.subtype, "bits": {"FLOAT":32, "PCM_24":24, "PCM_16":16}[meta.subtype],
                "sample_rate": meta.samplerate, "channels": meta.channels, "num_samples": meta.frames}

    md = descriptor(base/"mix.wav")
    roles = {"inst_estimates": ("instrumental", "instrumental_full"),
             "voc_estimates": ("vocal", "full_vocal_with_reverb")}
    factors = {"inst_estimates": [(2,8), (3,9), (5,11), (6,12)],
               "voc_estimates": [(7,1), (8,2), (10,4), (11,5)]}
    dump(base/"construction.json", {"seed": SEED, "latency": 0, "construction": "same-index positive gain"})
    for file in ("calibration.json", "lab-check.json"):
        (base/file).write_bytes((root/file).read_bytes())
    manifest = {"mix_original": md}
    records = []

    for group, (role, scope) in roles.items():
        manifest[group] = []
        for pos, gain in enumerate(factors[group]):
            label = f"{role}{pos}"
            path = base/f"{label}.wav"
            sf.write(path, mix*np.array(gain)/16, RATE, subtype=("FLOAT","PCM_24","PCM_16","FLOAT")[pos])
            desc = descriptor(path)
            row = {**desc, "id": label, "role": role, "target_scope": scope,
                   "model_name": label, "family": "synthetic", "domain_origin": "synthetic",
                   "representation": "waveform", "source_mix_sha256": md["sha256"],
                   "origin": {"run_id": "synthetic", "source_ref": "origin.json"},
                   "lineage": {"kind": "direct", "source_ids": [label], "parent_ids": []},
                   "transformations": [],
                   "alignment": {"status": "VERIFIED", "evidence_ref": f"{label}.json"}}
            records.append({k: row[k] for k in ("id", "sha256", "role", "model_name", "family",
                                               "lineage", "transformations", "target_scope")})
            manifest[group].append(row)
            channels = {ch: {"mix_channel": ch, "start_sample": 0, "end_sample_exclusive": N,
                             "residual_lag_samples": 0, "origin_latency_samples": 0,
                             "compensated_at_origin": False, "polarity_coherent": True,
                             "phase_coherent": True, **{f"{key}_ref": "construction.json" for key in
                                                        ("timing", "latency", "polarity", "phase")}}
                        for ch in ("L","R")}
            dump(base/f"{label}.json", {"status": "VERIFIED", "same_sample_index": True,
                 "conclusion": "Correspondencia conocida por construcción sintética.",
                 "source_mix_sha256": md["sha256"], "estimate_sha256": desc["sha256"],
                 "run_id": "synthetic", "sample_rate": RATE, "num_samples": N,
                 "channels": channels, "stft_grid": inv.GRID})
    dump(base/"origin.json", {"run_id": "synthetic", "source_mix_sha256": md["sha256"], "estimates": records})

    def full(label, c1, c2):
        inp = base/"manifest.json"
        m = {**manifest, "branch_sdv": c1, "branch_sdi": c2}
        dump(inp, m)
        before = {f.name: sha(f) for f in base.iterdir()}
        out = root/label
        r = inv.render_consensus(inp, out)
        assert {f.name for f in out.iterdir()} == {"SDV.wav", "SDI.wav", "report.json"}
        assert r == read(out/"report.json")
        assert (r["processing_status"], r["status"], r["experimental_validation"], r["C7"]) == (
            "EXECUTED", "OUTPUTS_WRITTEN", "NOT_EXECUTED", "NOT_EXECUTED")
        assert r["manifest_sha256"] == before["manifest.json"] and r["mix_original"]["sha256"] == md["sha256"]
        traced = r["input_and_evidence_sha256"]
        assert all(sha(Path(path)) == checksum for path, checksum in traced.items())
        assert all(str(base/f) in traced for f in before if f not in ("construction.json", "lab-check.json", "calibration.json"))
        if any(c["fusion_domain"] != "mask_stft" for c in (c1,c2)):
            assert str(base/"construction.json") in traced
        if any(c["robust_method"] == "geometric_median" for c in (c1,c2)):
            assert all(str(base/f) in traced for f in ("calibration.json", "lab-check.json"))
        actual, notes = [], {}
        for branch, group, cfg in zip(("sdv", "sdi"), factors, (c1,c2)):
            f = out/(branch.upper()+".wav")
            info = sf.info(f)
            y, rate = sf.read(f, dtype="float32", always_2d=True)
            assert (rate, info.frames, info.channels, info.format, info.subtype) == (RATE,N,2,"WAV","FLOAT")
            gain = np.mean(factors[group], axis=0)/16
            err = close(y, mix*(1-gain), WAV_TOL)
            assert not np.array_equal(y[:,0], y[:,1])
            hashes = r["outputs"][branch]
            assert hashes["sha256"] == sha(f)
            assert hashes["sha256_samples_f32le"] == hashlib.sha256(y.astype("<f4").tobytes()).hexdigest()
            br = r["branches"][branch]
            assert br["config"]["robust_method"] == cfg["robust_method"]
            diag = br["diagnostics"]
            assert "no error acústico" in diag["interpretation"]
            for key in ("mad_mean_lr", "iqr_mean_lr", "reduced_fraction_lr",
                        "discarded_fraction_lr", "winsorized_fraction_lr"):
                values = np.asarray(diag[key])
                assert values.shape[0] == 2 and np.isfinite(values).all() and (values >= 0).all()
                if "fraction" in key:
                    assert (values <= 1).all()
            assert all(isinstance(diag["counts"][k], int) for k in
                       ("irls_fallback_zero_weight", "irls_non_converged"))
            if cfg["fusion_domain"] == "waveform":
                # MAD e IQR independientes, calculados directamente sobre las muestras.
                votes = np.stack([mix*np.array(g)/16 for g in factors[group]])
                close(diag["mad_mean_lr"], np.median(abs(votes-np.median(votes, axis=0)), axis=0).mean(axis=0))
                q = np.percentile(votes, [25,75], axis=0)
                close(diag["iqr_mean_lr"], (q[1]-q[0]).mean(axis=0))
            if cfg["robust_method"] == "trimmed_mean":
                close(diag["discarded_fraction_lr"], .5)
            if cfg["robust_method"] == "winsorized_mean":
                close(diag["discarded_fraction_lr"], 0)
            rt = r["validation"]["per_branch"][branch]["roundtrip"]
            if cfg["fusion_domain"] == "waveform":
                assert rt is None
            else:
                assert rt["sample_count"] == N and min(rt["min_ola_denominator_lr"]) > 0
                close(rt["tolerance_lr"], [NUM_TOL, NUM_TOL], 0)
                assert np.max(rt["max_error_lr"]) <= NUM_TOL
            actual.append(y.astype(np.float64))
            notes[branch] = {"error_max": err, "roundtrip": rt,
                             "counts": diag["counts"], "gain_lr": gain.tolist()}
        residual = mix-actual[0]-actual[1]
        close(r["metrics"]["residual"]["peak_lr"], np.max(abs(residual), axis=0))
        close(r["metrics"]["residual"]["rms_lr"], np.sqrt(np.mean(residual**2, axis=0)))
        assert before == {f.name: sha(f) for f in base.iterdir()}
        return notes

    integrations = [(d,m,"independent_lr") for d,ms in COMBOS.items() for m in ms]
    integrations += [(("complex_stft" if m == "huber_complex" else "mask_stft"), m, "joint_lr_distance") for m in IRLS]
    for i,(d,m,mode) in enumerate(integrations):
        primary = config(d,m,mode,high=1)
        secondary = config("waveform", "median") if d != "waveform" else config("mask_stft", "median")
        if d == "waveform":
            secondary["mask_extraction_mode"] = "magnitude_ratio"
        case(f"I {d}/{m}/{mode}", "Dos WAV y reporte, oráculo por canal, cobertura y huellas",
             lambda i=i,c1=primary,c2=secondary: full(f"integral-{i}",c1,c2))

    for i, m in enumerate(COMBOS["mask_stft"]):
        branch = config("mask_stft", m, high=1)
        branch["mask_extraction_mode"] = "magnitude_ratio"
        case(f"I mask_stft/{m}/magnitude_ratio", "Oráculo por canal con extracción de magnitud",
             lambda i=i, branch=branch: full(f"magnitude-{i}", branch, config("waveform", "median")))

    def admission(label, changes, reason, domain="waveform"):
        with tempfile.TemporaryDirectory(dir=root) as scratch:
            import shutil
            wd = Path(scratch)/"fixtures"
            shutil.copytree(base, wd)
            m = copy.deepcopy(manifest)
            m.update(branch_sdv=config(domain, "median" if domain == "waveform" else "huber_complex"),
                     branch_sdi=config("mask_stft","median"))
            first = m["inst_estimates"][0]
            src = wd/"origin.json"
            evid = wd/first["alignment"]["evidence_ref"]
            origin, evidence = read(src), read(evid)
            if changes == "sha":
                (wd/first["file_path"]).write_bytes((wd/first["file_path"]).read_bytes()+b"tampered")
            elif changes == "origin": origin["run_id"] = "wrong"
            elif changes == "binding": evidence["estimate_sha256"] = "0"*64
            elif changes == "ref":
                dump(wd.parent/"external.json", {"synthetic": True})
                evidence["channels"]["L"]["timing_ref"] = "../external.json"
            elif changes == "status": first["alignment"]["status"] = "UNKNOWN"
            elif changes == "lag": evidence["channels"]["L"]["residual_lag_samples"] = 1
            elif changes == "polarity": evidence["channels"]["R"]["declared_polarity_inverted"] = True
            elif changes == "phase": evidence["channels"]["L"]["phase_coherent"] = False
            elif changes == "latency": evidence["channels"]["R"]["origin_latency_samples"] = 2
            elif changes == "grid": evidence["stft_grid"]["hop_length"] = 2048
            elif changes == "root":
                first["lineage"]["source_ids"] = ["vocal0"]
                origin["estimates"][0]["lineage"] = first["lineage"]
            elif changes in ("sr","mono","length","nan","inf"):
                data = mix.copy()
                if changes == "mono": data = data[:,0]
                if changes == "length": data = data[:-1]
                if changes == "nan": data[0,0] = np.nan
                if changes == "inf": data[0,0] = np.inf
                path = wd/first["file_path"]
                sf.write(path, data, 48000 if changes == "sr" else RATE, subtype="FLOAT")
                first.update(descriptor(path))
                origin["estimates"][0]["sha256"] = evidence["estimate_sha256"] = first["sha256"]
            dump(src,origin)
            dump(evid,evidence)
            inp, out = wd/"manifest.json", wd/"out"
            dump(inp,m)
            before = {f.name: sha(f) for f in wd.iterdir()}
            result = reject(lambda: inv.render_consensus(inp,out), reason)
            assert not out.exists() and before == {f.name: sha(f) for f in wd.iterdir()}, label
            return result

    for name, reason, domain in (
        ("sr","44.100","waveform"), ("mono","estéreo","waveform"), ("length","longitud","waveform"),
        ("nan","no finitas","waveform"), ("inf","no finitas","waveform"), ("sha","SHA-256","waveform"),
        ("origin","otra corrida","waveform"), ("binding","no vinculada","waveform"),
        ("ref","directorio autorizado","waveform"), ("status","VERIFIED","waveform"),
        ("lag","correspondencia","waveform"), ("polarity","polaridad","waveform"),
        ("phase","fase","waveform"), ("latency","latencia","waveform"),
        ("root","raíz duplicada","waveform"), ("grid","rejilla STFT común","complex_stft"),
    ):
        case(f"A {name}/{domain}", f"Rechazo por {reason}; sin salida ni modificación de entradas",
             lambda name=name,reason=reason,domain=domain: admission(name,name,reason,domain))

    for name, status, detail in (
        ("C7", "NOT_TESTED", "Excluido expresamente: NOT_EXECUTED."),
        ("Evaluación real o auditiva", "NOT_TESTED", "Solo señales sintéticas."),
        ("Habilitación de Weiszfeld para uso real", "BLOCKED", "Falta calibración autorizada; el respaldo es una fixture."),
    ):
        rows.append({"case": name, "status": status, "expected": "Fuera de esta verificación",
                     "observed": detail})
    for row in rows:
        row["observed"] = json.loads(json.dumps(row["observed"], ensure_ascii=False).replace(str(root), "<TEMP>"))
    return {"commit": REV, "source_sha256": {f:sha(source/f) for f in FILES},
            "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                         "soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__},
            "cases": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory(prefix="inv2-synthetic-") as tmp:
        result = run(args.repo.resolve(), Path(tmp))
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    sys.exit(int(any(row["status"] == "FAIL" for row in result["cases"])))
