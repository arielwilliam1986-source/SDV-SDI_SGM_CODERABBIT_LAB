"""Investigación 3, primer incremento: soft gating causal sobre máscaras.

API: render_consensus(manifest_path, out_dir), sin CLI. Los WAV de entrada
y los registros siguen el esquema de procedencia de Inv. 1, excepto los
subtipos, el alcance y las guardas específicas que valida este adaptador.
Se requieren offset, recorte y latencia residual cero y polaridad nominal
no invertida en la evidencia o en alignment. VERIFIED es documental.

Cada rama declara fusion_domain, adaptive_mode, mask_extraction_mode,
custom_hz_edges mediante band_scheme y band_edges_hz, vocal_band_hz,
energy_floors_and_scales, transient_params, gating_params y safety_fallback.
Se exige prior_weights por ID (vectores por banda) o el literal "uniform".
Cada máscara requiere solo su piso: projected_epsilon_power para
|X|², magnitude_epsilon_amplitude para |X|; ambos en la escala de la
STFT del piloto y sin defaults calibrados. Opcionales: model_profiles por ID
(matrices banda x rasgo, orden percusividad, armonicidad, actividad vocal),
penalty_convex_weights (riesgos de la rama) y complementarity_ref para K=2.
El JSON de complementariedad contiene estimate_ids, strengths por ID, regime
y source_ref. Los parámetros experimentales deben declararse explícitamente:
aceptar sus rangos no los calibra. La rejilla del piloto es la de Inv. 1.
HPSS centrado usa halo de magnitud; causal_ema solo se refiere al suavizado
de pesos. No se aplica la compuerta vocal: su envolvente solo nutre riesgos.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
import hashlib
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
import soundfile as sf

import consenso_inv1 as io
from motor_base import OLA, stft

VERSION = "0.1.0-pilot"
SCOPES = {"instrumental": "instrumental_full", "vocal": "full_vocal_with_reverb"}
ROLES = (("sdv", "instrumental", "inst_estimates"), ("sdi", "vocal", "voc_estimates"))
MASK_EPSILONS = {
    "projected_real": ("projected_epsilon_power", "squared_spectral_magnitude"),
    "magnitude_ratio": ("magnitude_epsilon_amplitude", "spectral_magnitude"),
}


def _number(value, label, *, low=0.0, high=math.inf, strict=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{label}: se requiere un número finito.")
    if (value <= low if strict else value < low) or value > high:
        raise ValueError(f"{label}: fuera de rango.")
    return float(value)


def _integer(value, label, *, low=0):
    if type(value) is not int or value < low:
        raise ValueError(f"{label}: entero inválido.")
    return value


def _entries(raw, fields, label):
    obj = io._object(raw, label)
    if set(obj) != set(fields):
        raise ValueError(f"{label}: campos esperados: {', '.join(fields)}.")
    return obj


def _global_config(raw, role):
    c = io._object(raw, "rama")
    mask_mode = c.get("mask_extraction_mode")
    if mask_mode not in ("projected_real", "magnitude_ratio"):
        raise ValueError("Se requiere un modo de máscara admitido por Inv. 3.")
    epsilon_key, _ = MASK_EPSILONS[mask_mode]
    if "prior_weights" not in c:
        raise ValueError("Se requiere prior_weights por ID o el literal 'uniform'.")
    if epsilon_key not in c:
        raise ValueError(f"{mask_mode} requiere {epsilon_key} explícito.")
    required = {"fusion_domain", "adaptive_mode", "mask_extraction_mode", epsilon_key, "prior_weights",
                "band_scheme", "band_edges_hz", "vocal_band_hz", "energy_floors_and_scales",
                "transient_params", "gating_params", "safety_fallback"}
    optional = {"stereo_gating_mode", "model_profiles", "penalty_convex_weights",
                "complementarity_ref"}
    if not required <= set(c) <= required | optional:
        raise ValueError("Campos de rama incompatibles con el piloto de Inv. 3.")
    if (c["fusion_domain"] != "mask_stft" or c["adaptive_mode"] != "subband_soft_gating" or
            c.get("stereo_gating_mode", "independent_lr_gating") != "independent_lr_gating" or
            c["band_scheme"] != "custom_hz_edges"):
        raise ValueError("Solo soft gating causal, máscaras, bandas Hz y L/R independiente.")
    nyquist = io.RATE / 2
    edges = c["band_edges_hz"]
    if not isinstance(edges, list) or len(edges) < 2:
        raise ValueError("Se requieren los bordes de las bandas.")
    edges = [_number(value, "borde Hz", high=nyquist) for value in edges]
    if edges[0] != 0 or edges[-1] != nyquist or any(a >= b for a, b in zip(edges, edges[1:])):
        raise ValueError("Las bandas deben ser contiguas y cubrir 0 Nyquist.")
    hz = np.fft.rfftfreq(io.FFT, 1 / io.RATE)
    cuts = np.searchsorted(hz, edges)
    cuts[-1] = len(hz)
    if np.any(np.diff(cuts) <= 0):
        raise ValueError("No se admiten bandas sin bins.")
    vocal = c["vocal_band_hz"]
    if not isinstance(vocal, list) or len(vocal) != 2:
        raise ValueError("Declarar los dos límites de vocal_band_hz.")
    lo, hi = [_number(v, "límite vocal", high=nyquist) for v in vocal]
    vocal_bins = (hz >= lo) & (hz <= hi)
    if lo >= hi or not vocal_bins.any():
        raise ValueError("Banda vocal inválida.")
    scales_raw = c["energy_floors_and_scales"]
    fields = ["mix_energy_floor", "proj_excess_scale"]
    fields += ["sil_ratio_scale"] if role == "vocal" else ["decay_slope_scale", "rel_span_scale"]
    scales = {k: _number(v, k, strict=True, high=1.0 if k == "rel_span_scale" else math.inf)
              for k, v in _entries(scales_raw, fields, "escalas").items()}
    if scales["mix_energy_floor"] / max(np.diff(cuts)) <= 0.0:
        raise ValueError("mix_energy_floor no es representable por bin.")
    transient_fields = ["hpss_time_kernel", "hpss_freq_kernel", "hpss_gamma", "flux_scale", "flux_mix_weight"]
    if role == "instrumental":
        transient_fields += ["vad_attack_ms", "vad_release_ms"]
    tr = _entries(c["transient_params"], transient_fields, "parámetros de rasgos")
    transient = {}
    for k, v in tr.items():
        if k.endswith("_kernel"):
            n = _integer(v, k, low=1)
            if n % 2 == 0:
                raise ValueError(f"{k}: ventana de mediana impar requerida.")
            transient[k] = n
        else:
            transient[k] = _number(v, k, strict=k != "flux_mix_weight",
                                   high=1.0 if k == "flux_mix_weight" else math.inf)
    if role == "instrumental" and transient["vad_release_ms"] < transient["vad_attack_ms"]:
        raise ValueError("La liberación de la envolvente debe ser >= ataque.")
    gate = _entries(c["gating_params"], ("softmax_temperature", "alpha_reg", "alpha_pen",
                                         "band_smooth_radius", "temporal_ema"), "soft gating")
    gates = {k: _number(v, k, high=1.0 if k == "temporal_ema" else math.inf)
             for k, v in gate.items() if k != "band_smooth_radius"}
    gates["band_smooth_radius"] = _integer(gate["band_smooth_radius"], "band_smooth_radius")
    if gates["temporal_ema"] >= 1:
        raise ValueError("temporal_ema debe ser <1.")
    safe = _entries(c["safety_fallback"], ("den_eps", "sum_tol"), "guarda")
    safety = {k: _number(v, k, strict=True, high=1.0 if k == "sum_tol" else math.inf)
              for k, v in safe.items()}
    if safety["sum_tol"] >= 1 or safety["den_eps"] >= 1:
        raise ValueError("Guarda incompatible con pesos unitarios.")
    risk_keys = ("e_proj", "e_quad", "e_sil" if role == "vocal" else "e_decay")
    penalties = io._object(c.get("penalty_convex_weights", {}), "pesos de riesgo")
    if set(penalties) - set(risk_keys):
        raise ValueError("Riesgo incompatible con la rama.")
    penalties = {k: _number(v, k, high=1.0) for k,v in penalties.items()}
    if penalties and abs(math.fsum(penalties.values()) - 1.0) > safety["sum_tol"]:
        raise ValueError("Los pesos de riesgo deben sumar uno.")
    if penalties:
        total = math.fsum(penalties.values())
        penalties = {k: v / total for k,v in penalties.items()}
    effective = {**c, "stereo_gating_mode": "independent_lr_gating", "band_edges_hz": edges,
                 "vocal_band_hz": [lo, hi], epsilon_key: _number(c[epsilon_key], epsilon_key, strict=True),
                 "energy_floors_and_scales": scales, "transient_params": transient,
                 "gating_params": gates, "safety_fallback": safety, "penalty_convex_weights": penalties}
    return effective, cuts, vocal_bins


def _input(root, spec, fingerprints, *, mix=None):
    """Inv. 3 amplía Mix y restringe estimaciones, al contrario del piloto Inv. 1."""
    path = io._local_file(root, spec.get("file_path"), "file_path")
    actual = io._audio_info(path, io.BITS if mix is None else {"FLOAT"})
    for key, val in actual.items():
        if type(spec.get(key)) is not type(val) or spec[key] != val:
            raise ValueError(f"{key} no coincide con la cabecera.")
    n = actual["num_samples"]
    if mix is not None and n != mix.descriptor["num_samples"]:
        raise ValueError("La estimación no tiene la longitud del Mix.")
    sha = io.digest(path)
    if sha != io._sha(spec.get("sha256"), "archivo") or fingerprints.setdefault(path, sha) != sha:
        raise ValueError("SHA-256 ausente, inconsistente o cambiado.")
    active = False
    with sf.SoundFile(str(path)) as reader:
        for start in range(0, n, io.BLOCK):
            active |= bool(np.any(io._read_exact(reader, min(io.BLOCK, n - start))))
        if reader.read(1).size:
            raise ValueError("Muestras adicionales.")
    if not active:
        raise ValueError("Silencio digital completo.")
    return io.Input(path, {**spec, **actual, "sha256": sha})


def _linked(record, mix):
    """El vínculo es hash exacto o sesión explícita y trazable, sin contradicción."""
    if "source_mix_sha256" in record:
        return io._sha(record["source_mix_sha256"], "Mix de origen") == mix.descriptor["sha256"]
    session = mix.descriptor.get("session_id")
    return isinstance(session, str) and bool(session.strip()) and record.get("session_id") == session


def _alignment(spec, mix, sha, root, fingerprints, cache):
    alignment = io._object(spec.get("alignment"), "alignment")
    evidence = io._record(root, alignment.get("evidence_ref"), fingerprints, cache, "evidence_ref")
    if (alignment.get("status") != "VERIFIED" or evidence.get("status") != "VERIFIED" or
            evidence.get("same_sample_index") is not True or not _linked(evidence, mix) or
            io._sha(evidence.get("estimate_sha256"), "evidencia de estimación") != sha):
        raise ValueError("Falta acreditación documental vinculada al mismo Mix y estimación.")
    io._text(evidence.get("conclusion"), "conclusión de evidencia")
    for key, neutral in (("declared_offset_samples", 0), ("declared_trim_samples", 0),
                         ("known_residual_lag_samples", 0), ("declared_polarity_inverted", False)):
        values = [r[key] for r in (evidence, alignment) if key in r]
        if not values or any(type(v) is not type(neutral) or v != neutral for v in values):
            raise ValueError(f"{key}: falta acreditación o contradice el estado VERIFIED.")
    return alignment


def _admit(rows, role, mix, root, fingerprints, cache, seen_ids, seen_hashes, seen_roots):
    inputs, rejected = [], []
    for key, spec in io._index(rows).items():
        try:
            if (spec.get("role") != role or spec.get("target_scope") != SCOPES[role] or
                    spec.get("representation") != "waveform" or "grid" in spec):
                raise ValueError("Rol, alcance completo o representación incompatibles con el piloto.")
            if "weight_spec" in spec and spec["weight_spec"] != {"scheme": "arithmetic"}:
                raise ValueError("Los priors se declaran por rama y por ID.")
            for field in ("model_name", "family", "domain_origin"):
                io._text(spec.get(field), field)
            sha = io._sha(spec.get("sha256"), key)
            if not _linked(spec, mix):
                raise ValueError("No se acredita el Mix de origen.")
            transforms = spec.get("transformations")
            if not isinstance(transforms, list):
                raise ValueError("Falta el registro de transformaciones.")
            for item in transforms:
                item = io._object(item, "transformación")
                if item.get("operation") not in io.REPRESENTATION_OPERATIONS:
                    raise ValueError("Solo se admite recodificación; no correcciones de señal.")
                io._text(item.get("detail"), "detalle de transformación")
            origin = io._object(spec.get("origin"), "origin")
            run_id = io._text(origin.get("run_id"), "run_id")
            record = io._record(root, origin.get("source_ref"), fingerprints, cache, "source_ref")
            if record.get("run_id") != run_id or not _linked(record, mix):
                raise ValueError("Registro de origen no vinculado.")
            entries = io._index(record.get("estimates"))
            leaf = entries.get(key, {})
            if (io._sha(leaf.get("sha256"), "hash en origen") != sha or
                    any(leaf.get(f) != spec.get(f) for f in ("role", "model_name", "family",
                                                             "lineage", "transformations")) or
                    ("target_scope" in leaf and leaf["target_scope"] != spec["target_scope"])):
                raise ValueError("Identidad de estimación incompatible con el registro de origen.")
            roots = io._roots(key, entries, role, set())
            if key in seen_ids or sha in seen_hashes or roots & seen_roots:
                raise ValueError("Duplicado de ID, archivo o raíz.")
            try:
                _alignment(spec, mix, sha, root, fingerprints, cache)
            except (ValueError, OSError) as exc:
                rejected.append({"id": key, "kind": "alignment", "reason": str(exc)})
                continue
            item = _input(root, spec, fingerprints, mix=mix)
        except (ValueError, OSError) as exc:
            rejected.append({"id": key, "kind": "input", "reason": str(exc)})
            continue
        seen_ids.add(key)
        seen_hashes.add(sha)
        seen_roots.update(roots)
        inputs.append(item)
    return inputs, rejected


def _complementarity(config, ids, root, fingerprints, cache):
    obj = io._record(root, config.get("complementarity_ref"), fingerprints, cache, "complementariedad")
    participants = io._ids(obj.get("estimate_ids"), "estimate_ids")
    if set(participants) != set(ids):
        raise ValueError("La justificación de complementariedad no corresponde al par admitido.")
    strengths = io._object(obj.get("strengths"), "fortalezas")
    if set(strengths) != set(ids):
        raise ValueError("Se necesita una fortaleza documentada por modelo.")
    if len({io._text(v, "fortaleza").strip() for v in strengths.values()}) != 2:
        raise ValueError("No se describen fortalezas distintas.")
    io._text(obj.get("regime"), "banda o régimen")
    ref = io._local_file(root, obj.get("source_ref"), "respaldo de complementariedad")
    sha = io.digest(ref)
    if fingerprints.setdefault(ref, sha) != sha:
        raise ValueError("Cambió el respaldo de complementariedad.")


def _weights_config(config, ids, declared_ids, bands):
    tol = config["safety_fallback"]["sum_tol"]
    spec = config.get("prior_weights")
    if spec == "uniform":
        prior = np.full((len(ids), bands), 1.0 / len(ids)) if ids else np.empty((0, bands))
    else:
        spec = io._object(spec, "prior_weights: objeto por ID o literal 'uniform'")
        if not spec or set(spec) != declared_ids:
            raise ValueError("Declarar los priors por ID de la lista original.")
        keys = sorted(spec)
        rows = []
        for key in keys:
            row = spec[key]
            if not isinstance(row, list) or len(row) != bands:
                raise ValueError(f"{key}: el prior debe declarar un peso por banda.")
            rows.append([_number(v, "prior", strict=True, high=1.0) for v in row])
        weights = np.asarray(rows, dtype=np.float64)
        prior_tol = min(tol, 1e-12)
        if np.any(np.abs(weights.sum(axis=0) - 1) > prior_tol):
            raise ValueError("Los priors originales deben ser convexos en cada banda.")
        by_id = {key: i for i, key in enumerate(keys)}
        prior = weights[np.asarray([by_id[k] for k in ids], dtype=int)]
        if ids:
            prior = prior / prior.sum(axis=0)
    if ids and (not np.isfinite(prior).all() or np.any(prior <= 0) or
                np.any(np.abs(prior.sum(axis=0) - 1) > min(tol, 1e-12))):
        raise ValueError("Prior de los modelos admitidos no representable.")
    profiles = np.zeros((len(ids), bands, 3))
    source = io._object(config.get("model_profiles", {}), "perfiles")
    if set(source) - declared_ids:
        raise ValueError("Perfil de modelo sin ID declarado.")
    for i, key in enumerate(ids):
        if key in source:
            profile = np.asarray([[_number(v, "afinidad", high=1.0) for v in row]
                                  for row in source[key]])
            if profile.shape != (bands, 3) or np.any(np.abs(profile.sum(axis=1) - 1) > tol):
                raise ValueError("Cada perfil necesita tres pesos convexos por banda.")
            profiles[i] = profile / profile.sum(axis=1, keepdims=True)
    return prior, profiles


class _State:
    def __init__(self, prior):
        self.mag = self.log_mix = self.log_candidate = self.envelope = None
        self.weights = self.winners = None
        self.prior = prior
        self.sum_weights = np.zeros_like(prior)
        self.entropy = np.zeros(prior.shape[1])
        self.variation = np.zeros(prior.shape[1])
        self.switches = np.zeros(prior.shape[1], dtype=np.int64)
        self.counts = Counter()
        self.fallbacks = Counter()
        self.frames = 0

    def measure(self, weights, reasons):
        initial = self.weights is None
        winners = np.argmax(weights, axis=0)  # Solo diagnóstico, no se usa para seleccionar.
        if not initial:
            self.variation += np.abs(weights - self.weights).sum(axis=0)
            self.switches += winners != self.winners
        self.sum_weights += weights
        logw = np.log(weights, out=np.zeros_like(weights), where=weights > 0)
        self.entropy -= (weights * logw).sum(axis=0) / math.log(len(weights))
        self.weights, self.winners = weights, winners
        self.frames += 1
        for reason, band in reasons:
            self.fallbacks[f"{reason}:band_{band}"] += 1
            self.counts["adaptive_fallback_to_prior"] += 1

    def report(self):
        seconds = self.frames * io.HOP / io.RATE
        return {"mean_weight_by_model_band": (self.sum_weights / self.frames).tolist(),
                "mean_entropy_by_band": (self.entropy / self.frames).tolist(),
                "mean_temporal_l1_by_band": (self.variation / self.frames).tolist(),
                "dominant_weight_changes_per_second_by_band": (self.switches / seconds).tolist(),
                "adaptive_fallback_to_prior": self.counts["adaptive_fallback_to_prior"],
                "fallbacks_by_stage_band": dict(self.fallbacks)}


def _divide(num, den):
    # No convertir numeradores/denominadores defectuosos en ceros.
    good = np.isfinite(num) & np.isfinite(den) & (den > 0)
    return np.divide(num, den, out=np.full(np.shape(good), np.nan), where=good)


def _hpss(x_halo, radius_t, radius_f, count):
    """Magnitudes armónica/percusión mediante medianas ortogonales, sin alterar X."""
    from numpy.lib.stride_tricks import sliding_window_view
    h = np.median(sliding_window_view(x_halo, 2 * radius_t + 1, axis=-1), axis=-1)
    core = x_halo[..., radius_t:radius_t + count]
    pad = np.pad(core, ((0, 0), (radius_f, radius_f), (0, 0)), mode="edge")
    p = np.median(sliding_window_view(pad, 2 * radius_f + 1, axis=1), axis=-1)
    return core, h, p


def _indicators(x, guides, mag, h, p, cuts, vocal_bins, state, config, role):
    """Una trama/canal: rasgos [banda, rasgo] y diccionario de riesgos [modelo, banda]."""
    tr, sc = config["transient_params"], config["energy_floors_and_scales"]
    floor = sc["mix_energy_floor"]
    e_bin = mag**2
    e_x = np.add.reduceat(e_bin, cuts[:-1])
    volume = _divide(e_x, e_x + floor)
    vocal = _divide(e_bin[vocal_bins].sum(), e_bin.sum() + floor)
    if state.mag is None:
        flux_numerator = np.zeros(len(cuts) - 1)
    else:
        flux_numerator = np.add.reduceat(np.maximum(0.0, mag - state.mag), cuts[:-1])
    flux = _divide(flux_numerator, np.add.reduceat(mag, cuts[:-1]) + math.sqrt(floor))
    flux = _divide(flux, flux + tr["flux_scale"])
    hp = np.add.reduceat(h ** tr["hpss_gamma"], cuts[:-1])
    pp = np.add.reduceat(p ** tr["hpss_gamma"], cuts[:-1])
    perc = volume * ((1.0 - tr["flux_mix_weight"]) * _divide(pp, hp + pp + config["safety_fallback"]["den_eps"])
                     + tr["flux_mix_weight"] * flux)
    features = np.column_stack((perc, 1.0 - perc, np.full_like(perc, vocal)))
    cross = guides * x.conj()
    f_bins = np.repeat(floor / np.diff(cuts), np.diff(cuts))
    raw = _divide(cross.real, np.maximum(e_bin, f_bins))
    overshoot = np.maximum(0, -raw) + np.maximum(0, raw - 1.0)
    projection = _divide(np.add.reduceat(e_bin * overshoot, cuts[:-1], axis=-1), e_x + floor)
    quadrature = _divide(np.add.reduceat(np.abs(cross.imag), cuts[:-1], axis=-1),
                         np.add.reduceat(np.abs(guides) * mag, cuts[:-1], axis=-1) + floor)
    risks = {"e_proj": volume * _divide(projection, projection + sc["proj_excess_scale"]),
             "e_quad": volume * quadrature}

    if role == "vocal":
        energy = np.add.reduceat(np.abs(guides)**2, cuts[:-1], axis=-1)
        ratio = _divide(energy, e_x + floor)
        risks["e_sil"] = (1 - vocal) * volume * _divide(ratio, ratio + sc["sil_ratio_scale"])
    else:
        envelope = state.envelope
        if envelope is None:
            envelope = vocal
        else:
            ms = tr["vad_attack_ms"] if vocal >= envelope else tr["vad_release_ms"]
            alpha = np.exp(-(1000.0 * io.HOP / io.RATE) / np.float64(ms))
            envelope = alpha * envelope + (1 - alpha) * vocal
        rel = np.clip((envelope - vocal) / sc["rel_span_scale"], 0.0, 1.0)
        current_mix = np.log(e_x + floor)
        candidate = x - guides
        current_candidate = np.log(np.add.reduceat(np.abs(candidate)**2, cuts[:-1], axis=-1) + floor)
        if state.log_mix is None:
            delta = np.zeros_like(current_candidate)
        else:
            delta = np.maximum(0, (current_mix - state.log_mix) -
                                  (current_candidate - state.log_candidate))
        risks["e_decay"] = ((1 - vocal) * rel * volume *
                            _divide(delta, delta + sc["decay_slope_scale"]))
        if (np.isfinite(current_mix).all() and np.isfinite(current_candidate).all() and
                math.isfinite(envelope)):
            state.log_mix, state.log_candidate, state.envelope = current_mix, current_candidate, envelope
        else:
            risks["e_decay"][:] = np.nan
    if np.isfinite(mag).all():
        state.mag = mag.copy()
    return features, risks


def _normalize(values, den_eps, tol, *, check_total):
    den = values.sum()
    if not np.isfinite(values).all() or np.any(values < 0) or not np.isfinite(den) or den <= den_eps:
        return None
    if check_total and abs(den - 1.0) > tol:
        return None
    result = values / den
    if np.any(result > 1) or abs(result.sum() - 1.0) > tol:
        return None
    return result


def _gating(features, risks, profiles, state, config, hz, centers, prior_bins):
    gates, safe = config["gating_params"], config["safety_fallback"]
    den_eps, tol = safe["den_eps"], safe["sum_tol"]
    prior = state.prior
    affinities = np.einsum("kbd,bd->kb", profiles, features)
    penalty = sum((w * risks[key] for key, w in config["penalty_convex_weights"].items()),
                  np.zeros_like(prior))
    score = gates["alpha_reg"] * affinities - gates["alpha_pen"] * penalty
    logits = np.log(prior) + gates["softmax_temperature"] * score
    # Si cualquier indicador de la celda es inválido, preservar el prior incluso
    # si ese indicador no pondera; no enmascarar un NaN con beta o peso cero.
    valid = np.all(np.isfinite(features), axis=1) & np.all(np.isfinite(logits), axis=0)
    for val in risks.values():
        valid &= np.all(np.isfinite(val), axis=0)
    reasons = []
    failed = set()
    instant = prior.copy()
    for b in range(prior.shape[1]):
        if not valid[b]:
            reasons.append(("nonfinite_indicator_or_score", b))
            failed.add(b)
            continue
        logit = logits[:, b]
        max_score = logit.max()
        exp_shifted = np.exp(logit - max_score)
        den_shifted = exp_shifted.sum()
        norm = _normalize(exp_shifted, den_eps, tol, check_total=False)
        if norm is None or max_score + math.log(den_shifted) <= math.log(den_eps):
            reasons.append(("invalid_softmax", b))
            failed.add(b)
        elif np.all(score[:, b] == score[0, b]) or not gates["softmax_temperature"]:
            instant[:, b] = prior[:, b]
        else:
            instant[:, b] = norm
    bands = prior.shape[1]
    radius = gates["band_smooth_radius"]
    weights = prior.copy()
    for b in range(bands):
        if b in failed:
            continue
        region = instant[:, max(0, b-radius):min(bands, b+radius+1)]
        smoothed = region.mean(axis=1)
        if state.weights is not None:
            lam = gates["temporal_ema"]
            smoothed = lam * state.weights[:, b] + (1-lam) * smoothed
        norm = _normalize(smoothed, den_eps, tol, check_total=True)
        if norm is None:
            reasons.append(("invalid_smoothed_weights", b))
            failed.add(b)
        else:
            weights[:, b] = norm
    bins = np.stack([np.interp(hz, centers, row) for row in weights])
    # La interpolación convexa debe preservar el simplex; una celda defectuosa
    # vuelve al prior interpolado. Los bins de bandas fallidas no heredan EMA.
    total = bins.sum(axis=0)
    invalid = ~np.isfinite(bins).all(axis=0) | (bins < 0).any(axis=0) | (bins > 1).any(axis=0)
    invalid |= ~np.isfinite(total) | (total <= den_eps) | (np.abs(total - 1) > tol)
    bins = np.divide(bins, total, out=prior_bins.copy(), where=~invalid)
    invalid |= (~np.isfinite(bins).all(axis=0) | (bins < 0).any(axis=0) |
                (bins > 1).any(axis=0) | (np.abs(bins.sum(axis=0) - 1) > tol))
    if invalid.any():
        reasons.append(("invalid_interpolated_weights", -1))
        bins[:, invalid] = prior_bins[:, invalid]
    state.measure(weights, reasons)
    return bins, failed


def _mask(x, guides, config):
    mode = config["mask_extraction_mode"]
    epsilon_key, _ = MASK_EPSILONS[mode]
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        if mode == "projected_real":
            return io.projected_real(x, guides, config[epsilon_key])
        return np.clip(np.abs(guides) / (np.abs(x) + config[epsilon_key]), 0.0, 1.0)


def _synthesize(directory, name, role, mix, branch):
    frames = mix.descriptor["num_samples"]
    config, inputs, cuts, vocal_bins, prior, profiles = branch
    states = [_State(prior), _State(prior)]
    win = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(io.FFT) / io.FFT)
    half = io.FFT // 2
    n_frames = (frames - 1 + half) // io.HOP + 1
    hz = np.fft.rfftfreq(io.FFT, 1 / io.RATE)
    edges = np.asarray(config["band_edges_hz"])
    centers = (edges[1:] + edges[:-1]) * 0.5
    prior_bins = np.stack([np.interp(hz, centers, row) for row in prior])
    prior_bins /= prior_bins.sum(axis=0)
    tol = config["safety_fallback"]["sum_tol"]
    if (not np.isfinite(prior_bins).all() or np.any(prior_bins < 0) or
            np.any(prior_bins > 1) or np.any(np.abs(prior_bins.sum(axis=0) - 1) > tol)):
        raise ValueError("El prior interpolado no satisface la guarda del simplex.")
    radius_t = config["transient_params"]["hpss_time_kernel"] // 2
    radius_f = config["transient_params"]["hpss_freq_kernel"] // 2
    if radius_t >= n_frames or radius_f >= len(hz):
        raise ValueError("La ventana HPSS supera el soporte de tramas o bins del piloto.")
    with ExitStack() as stack:
        mix_reader = stack.enter_context(sf.SoundFile(str(mix.path)))
        reference = stack.enter_context(sf.SoundFile(str(mix.path)))
        readers = [stack.enter_context(sf.SoundFile(str(item.path))) for item in inputs]
        wav = stack.enter_context(sf.SoundFile(str(directory / f"{name.upper()}.wav"), "x",
                                               io.RATE, 2, "FLOAT", format="WAV"))
        writer = io._FloatWriter(wav)
        output = OLA(writer, frames, io.FFT, io.HOP, win)
        identity_sink = io._IdentitySink(reference)
        identity = io._CoverageOLA(identity_sink, frames, win)

        def spectrum(reader, first, last):
            return stft(io._read_span(reader, first*io.HOP-half, (last-1)*io.HOP+half, frames),
                        last-first, win, io.HOP)

        for first in range(0, n_frames, io.CHUNK):
            last = min(first + io.CHUNK, n_frames)
            left, right = max(0, first-radius_t), min(n_frames, last+radius_t)
            x_halo = spectrum(mix_reader, left, right)
            x = x_halo[..., first-left:last-left]
            identity.push(x)
            halo = np.pad(np.abs(x_halo), ((0, 0), (0, 0),
                          (left - first + radius_t, last + radius_t - right)), mode="edge")
            mags, harmonics, percussion = _hpss(halo, radius_t, radius_f, last-first)
            guides = np.stack([spectrum(reader, first, last) for reader in readers])
            retained = np.empty_like(x)
            for t in range(last-first):
                for c, state in enumerate(states):
                    mix_frame, estimates = x[c, :, t], guides[:, c, :, t]
                    with np.errstate(divide="ignore", over="ignore", invalid="ignore", under="ignore"):
                        f, risks = _indicators(mix_frame, estimates, mags[c, :, t],
                                              harmonics[c, :, t], percussion[c, :, t],
                                              cuts, vocal_bins, state, config, role)
                        weights, failed = _gating(f, risks, profiles, state, config, hz, centers, prior_bins)
                    for b in failed:
                        weights[:, cuts[b]:cuts[b+1]] = prior_bins[:, cuts[b]:cuts[b+1]]
                    masks = _mask(np.broadcast_to(mix_frame, estimates.shape), estimates, config)
                    removal = np.sum(weights * masks, axis=0)
                    retained[c, :, t] = mix_frame * (1 - removal)
            output.push(retained)
        identity.flush()
        output.flush()
        limit = 1e-12 * np.maximum(1.0, identity_sink.max_mix)
        if reference.read(1).size or np.any(identity_sink.max_error > limit):
            raise ValueError(f"{name}: roundtrip fuera de la tolerancia del piloto.")
    return writer.hash.hexdigest(), {
        "roundtrip_max_error_lr": identity_sink.max_error.tolist(),
        "roundtrip_rms_error_lr": np.sqrt(identity_sink.sum_error_sq / frames).tolist(),
        "roundtrip_limit_lr": limit.tolist(),
        "min_ola_denominator": identity.min_weight,
        "weights_and_fallbacks": {channel: state.report() for channel, state in zip(("L", "R"), states)},
    }


def _prepare(manifest, root, fingerprints):
    if set(manifest) != {"mix_original", "inst_estimates", "voc_estimates", "branch_sdv", "branch_sdi"}:
        raise ValueError("Claves de manifiesto incompatibles con el piloto.")
    prepared = {}
    for name, role, key in ROLES:
        config, cuts, vocal_bins = _global_config(manifest[f"branch_{name}"], role)
        declared = list(io._index(manifest[key]))
        _weights_config(config, declared, set(declared), len(cuts)-1)
        prepared[name] = (config, cuts, vocal_bins, set(declared))
    mix = _input(root, io._object(manifest["mix_original"], "Mix"), fingerprints)
    cache, ids, hashes, roots = {}, set(), {mix.descriptor["sha256"]}, set()
    branches, summaries = {}, {}
    for name, role, key in ROLES:
        config, cuts, vocal_bins, declared_ids = prepared[name]
        items, rejected = _admit(manifest[key], role, mix, root, fingerprints, cache, ids, hashes, roots)
        admitted = [item.descriptor["id"] for item in items]
        summary = {"role": role, "config": config, "admitted": [item.descriptor for item in items],
                   "rejected": rejected, "rejected_unaligned_inputs": [
                       row for row in rejected if row["kind"] == "alignment"],
                   "warnings": []}
        summaries[name] = summary
        mode = config["mask_extraction_mode"]
        epsilon_key, units = MASK_EPSILONS[mode]
        summary["mask_epsilon"] = {"mode": mode, "parameter": epsilon_key,
                                   "value": config[epsilon_key], "units": units,
                                   "stft_scaling": "unnormalized_forward"}
        if len(items) < 2:
            summary["consensus_suspended_reason"] = "Menos de dos estimaciones acreditadas."
            continue
        if len(items) == 2:
            try:
                _complementarity(config, admitted, root, fingerprints, cache)
            except (ValueError, OSError) as exc:
                summary["consensus_suspended_reason"] = f"K=2 sin complementariedad documentada: {exc}"
                continue
        prior, profiles = _weights_config(config, admitted, declared_ids, len(cuts)-1)
        if not config.get("model_profiles") and not config["penalty_convex_weights"]:
            summary["warnings"].append("Sin perfiles ni penalizaciones: no hay adaptación por rasgos.")
        summary["prior_by_model_band"] = {key: row.tolist() for key, row in zip(admitted, prior)}
        summary["fft_bins_per_band"] = np.diff(cuts).tolist()
        branches[name] = (config, items, cuts, vocal_bins, prior, profiles)
    return mix, branches, summaries


def render_consensus(manifest_path, out_dir):
    """Punto de uso futuro. Una suspensión entrega solo el diagnóstico."""
    path = Path(manifest_path).resolve(strict=True)
    out = Path(out_dir).absolute()
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Se requiere destino nuevo: {out}")
    manifest, manifest_hash = io.load_manifest(path)
    fingerprints = {path: manifest_hash}
    mix, branches, summaries = _prepare(manifest, path.parent, fingerprints)
    io._assert_unchanged(fingerprints)
    report = {
        "version": VERSION, "investigation": 3, "C7": "NOT_EXECUTED",
        "experimental_validation": "NOT_EXECUTED",
        "processing_status": "NOT_EXECUTED",
        "status": "SUSPENDED",
        "mix_original": mix.descriptor, "manifest_sha256": manifest_hash,
        "config_sha256": hashlib.sha256(io._json_bytes(
            {name: summary["config"] for name, summary in summaries.items()})).hexdigest(),
        "input_and_evidence_sha256": {str(path): sha for path, sha in fingerprints.items()},
        "dsp": {"n_fft": io.FFT, "hop_length": io.HOP, "window": "hann_periodic",
                "fft_scaling": "unnormalized_forward", "blocks": io.CHUNK,
                "center_padding": "zero", "hpss_halo_padding": "nearest_frame_at_track_edges"},
        "branches": summaries, "outputs": {},
        "dependencies": {"python": sys.version.split()[0], "numpy": np.__version__,
                         "soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__},
        "alignment_limitation": io.ALIGNMENT_LIMITATION,
        "alignment_ncc_diagnostic": {"value": None, "reason": "not_in_increment"},
        "interpretation": "Pesos y riesgos heurísticos no validan calidad perceptual.",
    }
    with tempfile.TemporaryDirectory(prefix=".consenso_inv3-", dir=out.parent) as temporary:
        staging = Path(temporary)
        names = ["report.json"]
        if len(branches) == 2:
            expected = {}
            for name, role, _ in ROLES:
                expected[name], diagnostics = _synthesize(staging, name, role, mix, branches[name])
                report["branches"][name]["diagnostics"] = diagnostics
            report["outputs"], report["metrics"] = io.verify_export(staging, mix, expected)
            report["processing_status"] = "EXECUTED"
            report["status"] = "OUTPUTS_WRITTEN"
            names = ["SDV.wav", "SDI.wav", *names]
        io.write_report(staging / "report.json", report)
        io._assert_unchanged(fingerprints)
        out.mkdir(exist_ok=False)
        created = []
        try:
            for name in names:
                target = out / name
                with (staging / name).open("rb") as src, target.open("xb") as dst:
                    created.append(target)
                    shutil.copyfileobj(src, dst, io.BLOCK)
        except BaseException:
            for target in created:
                target.unlink()
            out.rmdir()
            raise
    return report
