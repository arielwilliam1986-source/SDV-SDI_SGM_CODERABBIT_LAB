"""Piloto aislado de Investigación 2. Sin CLI ni validación experimental.

render_consensus(manifest_path, out_dir) usa las listas, descriptores y
registros de procedencia de Inv. 1, con target_scope homogéneo por rama
(instrumental_full / full_vocal_with_reverb). Los priors son configuración de
rama, no de archivo. La API de este piloto solo lee WAV; las representaciones
espectrales se calculan dentro del módulo.

Cada branch_sdv/branch_sdi declara fusion_domain y robust_method. En
mask_stft añade mask_extraction_mode y epsilon (unidades del denominador
de la fórmula elegida); para recorte/winsorización, trim_params con p_low y
p_high. IRLS usa m_estimator_params (threshold, max_iters, tol, den_eps,
scale_floor para máscara o alpha_min y epsilon_amp para complejo, y
prior_weights opcionales en orden de manifiesto), stereo_weight_coupling y,
en modo conjunto, silent_channel_ratio y silent_energy_floor.

La evidencia directa amplía el JSON de alignment.evidence_ref con run_id,
sample_rate, num_samples y channels (objetos L y R, descritos en
_direct_evidence). complex_stft añade stft_grid. El módulo coteja registros
vinculados: no realiza una medición acústica independiente.

geometric_median usa geometric_params (epsilon_w, den_eps, tol, max_iters,
calibration_ref). Solo se habilita con un registro local validado para
esa rejilla y los parámetros exactos; no hay valores calibrados por defecto.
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

import consenso_inv1 as pilot
from motor_base import OLA, stft

VERSION = "0.1.0-pilot"
GRID = {
    "n_fft": pilot.FFT, "hop_length": pilot.HOP,
    "analysis_window": "hann_periodic", "synthesis_window": "hann_periodic",
    "center_padding": "centered_zero", "first_frame_center": 0,
    "stft_scaling": "unnormalized_forward",
}
DOMAINS = {
    "mask_stft": {"median", "trimmed_mean", "winsorized_mean", "huber_irls", "tukey_biweight_irls"},
    "waveform": {"median"},
    "complex_stft": {"geometric_median", "huber_complex"},
}
IRLS = {"huber_irls", "tukey_biweight_irls", "huber_complex"}
SCOPES = {"instrumental": "instrumental_full", "vocal": "full_vocal_with_reverb"}


class ConsensusError(ValueError):
    """Rechazo explícito con diagnóstico para el llamador, sin salida válida."""

    def __init__(self, reason, **diagnostics):
        super().__init__(reason)
        self.diagnostics = diagnostics


def _positive(value, label):
    try:
        if type(value) in (int, float) and math.isfinite(value) and value > 0:
            return float(value)
    except OverflowError:
        pass
    raise ValueError(f"{label} debe ser positivo y finito.")


def _integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} debe ser un entero >= {minimum}.")
    return value


def _parameters(raw, count, root, fingerprints, cache):
    config = pilot._object(raw, "configuración de rama")
    domain, method = config.get("fusion_domain"), config.get("robust_method")
    if not isinstance(domain, str) or not isinstance(method, str) or method not in DOMAINS.get(domain, ()):
        raise ValueError("Método/dominio no autorizado por Investigación 2.")
    if count < 3:
        raise ValueError("Investigación 2 requiere K >= 3 votos admisibles por rama.")
    expected = {"fusion_domain", "robust_method"}
    result = {"fusion_domain": domain, "robust_method": method}
    if domain != "waveform":
        expected.add("stft_params")
        if config.get("stft_params", GRID) != GRID:
            raise ValueError("Rejilla fuera del piloto.")
        result["stft_params"] = dict(GRID)
    if domain == "mask_stft":
        expected.update(("mask_extraction_mode", "epsilon"))
        mode = config.get("mask_extraction_mode")
        if mode not in ("projected_real", "magnitude_ratio"):
            raise ValueError("Extracción de máscara no autorizada.")
        result.update(mask_extraction_mode=mode, epsilon=_positive(config.get("epsilon"), "epsilon"))
    if method in ("trimmed_mean", "winsorized_mean"):
        expected.add("trim_params")
        trim = pilot._object(config.get("trim_params"), "trim_params")
        if set(trim) != {"p_low", "p_high"}:
            raise ValueError("Declarar p_low y p_high sin otros parámetros.")
        low, high = (_integer(trim.get(key), key) for key in ("p_low", "p_high"))
        if count - low - high < 2:
            raise ValueError("Las colas dejan menos de dos votos en el núcleo.")
        result["trim_params"] = {"p_low": low, "p_high": high}
    if method == "geometric_median":
        expected.add("geometric_params")
        params = pilot._object(config.get("geometric_params"), "geometric_params")
        scales = {"epsilon_w", "den_eps", "tol", "max_iters"}
        if set(params) != scales | {"calibration_ref"}:
            raise ValueError("Weiszfeld requiere parámetros explícitos y una referencia de calibración.")
        values = {key: _positive(params.get(key), key) for key in ("epsilon_w", "den_eps", "tol")}
        values["max_iters"] = _integer(params.get("max_iters"), "max_iters", 1)
        ref = params.get("calibration_ref")
        try:
            calibration = pilot._record(root, ref, fingerprints, cache, "calibration_ref")
            pilot._text(calibration.get("validation_ref"), "validation_ref")
        except (ValueError, OSError) as exc:
            raise ConsensusError("Weiszfeld pendiente de habilitación.", calibration="NOT_VALIDATED") from exc
        if (calibration.get("status") != "VALIDATED" or calibration.get("stft_grid") != GRID or
                calibration.get("den_eps_units") != "inverse_spectral_magnitude" or
                calibration.get("parameters") != values):
            raise ConsensusError("La calibración no cubre los parámetros y la rejilla de Weiszfeld.",
                                 calibration="NOT_VALIDATED")
        # La evidencia de validación debe ser un archivo local que quede en la procedencia.
        validation_path = pilot._local_file(root, calibration["validation_ref"], "validation_ref")
        checksum = pilot.digest(validation_path)
        if fingerprints.setdefault(validation_path, checksum) != checksum:
            raise ValueError("Cambió el respaldo de calibración.")
        result["geometric_params"] = {**values, "calibration_ref": ref,
                                      "den_eps_units": "inverse_spectral_magnitude"}
    if method in IRLS:
        expected.update(("m_estimator_params", "stereo_weight_coupling"))
        params = pilot._object(config.get("m_estimator_params"), "m_estimator_params")
        floors = ("alpha_min", "epsilon_amp") if method == "huber_complex" else ("scale_floor",)
        required = {"threshold", "tol", "den_eps", "max_iters", *floors}
        if not required <= set(params) <= required | {"prior_weights"}:
            raise ValueError("Parámetros IRLS incompletos o incompatibles.")
        values = {key: _positive(params.get(key), key) for key in required - {"max_iters"}}
        values["max_iters"] = _integer(params.get("max_iters"), "max_iters", 1)
        priors = params.get("prior_weights", [1.0 / count] * count)
        if not isinstance(priors, list) or len(priors) != count:
            raise ValueError("Declarar un prior por voto, en orden de manifiesto.")
        priors = [_positive(weight, "prior_weights") for weight in priors]
        if not math.isclose(math.fsum(priors), 1.0, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError("Los priors deben sumar uno.")
        values["prior_weights"] = priors
        coupling = config.get("stereo_weight_coupling")
        if coupling not in ("independent_lr", "joint_lr_distance"):
            raise ValueError("Modo estéreo IRLS no autorizado.")
        if coupling == "joint_lr_distance":
            expected.update(("silent_channel_ratio", "silent_energy_floor"))
            ratio = _positive(config.get("silent_channel_ratio"), "silent_channel_ratio")
            if ratio >= 1.0:
                raise ValueError("silent_channel_ratio debe ser menor que uno.")
            result.update(silent_channel_ratio=ratio,
                          silent_energy_floor=_positive(config.get("silent_energy_floor"),
                                                        "silent_energy_floor"))
        result.update(m_estimator_params=values, stereo_weight_coupling=coupling)
    if set(config) - expected:
        raise ValueError("Configuración ajena al método o dominio seleccionado.")
    return result


def _direct_evidence(evidence, spec, mix, config, root, fingerprints):
    """Resuelve respaldo para cada propiedad directa; no analiza fase ni polaridad."""
    if (evidence.get("run_id") != spec["origin"]["run_id"] or
            evidence.get("sample_rate") != mix.descriptor["sample_rate"] or
            evidence.get("num_samples") != mix.descriptor["num_samples"]):
        raise ValueError("Evidencia directa de otra corrida o geometría.")
    channels = pilot._object(evidence.get("channels"), "canales de evidencia")
    if set(channels) != {"L", "R"}:
        raise ValueError("Falta el respaldo explícito de L y R.")
    for channel, record in channels.items():
        record = pilot._object(record, channel)
        if (record.get("mix_channel") != channel or
                type(record.get("start_sample")) is not int or record["start_sample"] != 0 or
                type(record.get("end_sample_exclusive")) is not int or
                record["end_sample_exclusive"] != mix.descriptor["num_samples"] or
                type(record.get("residual_lag_samples")) is not int or
                record["residual_lag_samples"] != 0 or
                record.get("polarity_coherent") is not True or record.get("phase_coherent") is not True or
                record.get("declared_polarity_inverted", False) is not False):
            raise ValueError(f"{channel}: correspondencia, fase o polaridad insuficiente.")
        latency = _integer(record.get("origin_latency_samples"), f"{channel} origin_latency_samples")
        compensated = record.get("compensated_at_origin")
        if type(compensated) is not bool or (latency and not compensated):
            raise ValueError(f"{channel}: latencia de origen sin compensación acreditada.")
        for field in ("timing_ref", "latency_ref", "polarity_ref", "phase_ref"):
            ref = pilot._local_file(root, record.get(field), f"{channel} {field}")
            actual = pilot.digest(ref)
            if fingerprints.setdefault(ref, actual) != actual:
                raise ValueError(f"{channel}: cambió el respaldo {field}.")
    if config["fusion_domain"] == "complex_stft" and evidence.get("stft_grid") != config["stft_params"]:
        raise ValueError("La evidencia no acredita la rejilla STFT común.")


def _admit(rows, role, mix, config, root, fingerprints, cache, ids, hashes, roots):
    inputs = []
    mix_sha = mix.descriptor["sha256"]
    for key, spec in pilot._index(rows).items():
        try:
            for field in ("model_name", "family", "domain_origin"):
                pilot._text(spec.get(field), field)
            if (spec.get("role") != role or spec.get("target_scope") != SCOPES[role] or
                    spec.get("representation") != "waveform" or "grid" in spec):
                raise ValueError("Rol, alcance o representación incompatible.")
            if "weight_spec" in spec and spec["weight_spec"] != {"scheme": "arithmetic"}:
                raise ValueError("Los priors se configuran por rama, no por estimación.")
            sha = pilot._sha(spec.get("sha256"), key)
            if pilot._sha(spec.get("source_mix_sha256"), key) != mix_sha:
                raise ValueError("Estimación de otro Mix.")
            transformations = spec.get("transformations")
            if not isinstance(transformations, list):
                raise ValueError("Falta el registro de transformaciones.")
            for transform in transformations:
                item = pilot._object(transform, "transformación")
                if item.get("operation") not in pilot.REPRESENTATION_OPERATIONS:
                    raise ValueError("Transformación distinta de una recodificación admitida.")
                pilot._text(item.get("detail"), "detail")
            origin = pilot._object(spec.get("origin"), "origin")
            run_id = pilot._text(origin.get("run_id"), "run_id")
            if "model_version" in origin:
                pilot._text(origin["model_version"], "model_version")
            source = pilot._record(root, origin.get("source_ref"), fingerprints, cache, "source_ref")
            if source.get("run_id") != run_id or pilot._sha(source.get("source_mix_sha256"), key) != mix_sha:
                raise ValueError("Registro de origen de otra corrida o Mix.")
            entries = pilot._index(source.get("estimates"))
            leaf = entries.get(key, {})
            fields = ("role", "model_name", "family", "lineage", "transformations")
            if (pilot._sha(leaf.get("sha256"), key) != sha or
                    any(field not in leaf or field not in spec or leaf[field] != spec[field] for field in fields) or
                    ("target_scope" in leaf and leaf["target_scope"] != spec["target_scope"])):
                raise ValueError("El registro de origen no corresponde a la estimación.")
            lineage = pilot._roots(key, entries, role, set())
            if key in ids or sha in hashes or lineage & roots:
                raise ValueError("ID, SHA-256 o raíz duplicada.")
            pilot._check_alignment(spec, root, mix_sha, sha, fingerprints, cache)
            if config["fusion_domain"] != "mask_stft":
                evidence = pilot._record(root, spec["alignment"]["evidence_ref"],
                                         fingerprints, cache, "evidence_ref")
                _direct_evidence(evidence, spec, mix, config, root, fingerprints)
            item = pilot._inspect_input(root, spec, fingerprints, mix_frames=mix.descriptor["num_samples"])
        except (ValueError, OSError) as exc:
            raise ConsensusError(str(exc), role=role, domain=config["fusion_domain"],
                                 estimate_id=key, status="REJECTED") from exc
        inputs.append(item)
        ids.add(key)
        hashes.add(sha)
        roots.update(lineage)
    return inputs


def _validate_manifest(manifest, root, fingerprints):
    if set(manifest) != {"mix_original", "inst_estimates", "voc_estimates", "branch_sdv", "branch_sdi"}:
        raise ValueError("Claves de manifiesto incompatibles.")
    mix = pilot._inspect_input(root, pilot._object(manifest["mix_original"], "Mix"), fingerprints)
    cache, ids, hashes, roots, branches = {}, set(), {mix.descriptor["sha256"]}, set(), {}
    for name, role, key in (("sdv", "instrumental", "inst_estimates"), ("sdi", "vocal", "voc_estimates")):
        rows = manifest[key]
        try:
            pilot._index(rows)
            config = _parameters(manifest[f"branch_{name}"], len(rows), root, fingerprints, cache)
            inputs = _admit(rows, role, mix, config, root, fingerprints, cache, ids, hashes, roots)
        except ConsensusError as exc:
            raise ConsensusError(str(exc), branch=name, **exc.diagnostics) from exc
        branches[name] = (inputs, config)
    return mix, branches


def _geometric_median(votes, params):
    """Weiszfeld por celda/canal. El despacho solo lo habilita con calibración."""
    initial = np.mean(votes, axis=0)
    theta = initial.copy()
    active = np.ones(theta.shape, dtype=bool)
    counts = Counter()
    with np.errstate(over="ignore", invalid="ignore", divide="ignore", under="ignore"):
        for _ in range(params["max_iters"]):
            distance = np.hypot(np.abs(votes - theta), params["epsilon_w"])
            weights = (1.0 / len(votes)) / distance
            den = weights.sum(axis=0)
            valid = np.isfinite(theta) & np.all(np.isfinite(distance), axis=0) & np.isfinite(den)
            invalid = active & ~valid
            fallback = active & valid & (den <= params["den_eps"])
            update = active & valid & ~fallback
            normalized = np.divide(weights, den, out=np.zeros_like(weights), where=update)
            candidate = np.sum(normalized * votes, axis=0)
            step = np.abs(candidate - theta)
            invalid |= ((update & (~np.isfinite(candidate) | ~np.isfinite(step))) |
                        (fallback & ~np.isfinite(initial)))
            if np.any(invalid):
                counts["weiszfeld_invalid_iterate"] += int(np.count_nonzero(invalid))
                raise ConsensusError("Iterado Weiszfeld no finito.", **counts)
            converged = update & (step < params["tol"])
            counts["weiszfeld_fallback_denominator"] += int(np.count_nonzero(fallback))
            counts["weiszfeld_converged"] += int(np.count_nonzero(converged))
            theta = np.where(fallback, initial, np.where(update, candidate, theta))
            active &= ~(fallback | converged)
            if not np.any(active):
                return theta, counts
    counts["weiszfeld_non_converged"] += int(np.count_nonzero(active))
    raise ConsensusError("Weiszfeld agotó el presupuesto sin converger.", **counts)


def _weight(distance, threshold, tukey):
    if tukey:
        scaled = np.minimum(distance / threshold, 1.0)
        return (1.0 - scaled**2)**2
    return threshold / np.maximum(distance, threshold)


def _loss(distance, threshold, tukey):
    if tukey:
        q = np.minimum(distance / threshold, 1.0)**2
        return (np.float64(threshold) * (np.float64(threshold) / 6.0)) * q * (3.0 - q * (3.0 - q))
    inner = np.minimum(distance, threshold)
    return inner**2 * 0.5 + threshold * np.maximum(distance - threshold, 0.0)


def _distances(votes, theta, sigma, gamma):
    distance = np.abs(votes - theta) / sigma
    if gamma is None:
        return distance
    terms = np.where(gamma, distance, 0.0)
    joint = np.hypot(terms[:, 0], terms[:, 1]) / np.sqrt(gamma.sum(axis=0))
    return np.where(np.isfinite(distance).all(axis=1), joint, np.nan)[:, None, :]


def _group_valid(valid, joint):
    return np.all(valid, axis=0, keepdims=True) if joint else valid


def _irls(votes, mix, config):
    """Votos en (modelo, canal, frecuencia, trama); dos centros aun en modo conjunto."""
    shape = votes.shape[1:]
    values = votes.reshape(len(votes), 2, -1)
    params = config["m_estimator_params"]
    joint = config["stereo_weight_coupling"] == "joint_lr_distance"
    tukey = config["robust_method"] == "tukey_biweight_irls"
    complex_mode = config["fusion_domain"] == "complex_stft"
    # §6.3.A.1 permite un inicial por componentes en complejo. Solo es
    # una semilla; todas las distancias, pesos y objetivos son radiales.
    if complex_mode:
        initial = np.median(values.real, axis=0) + 1j * np.median(values.imag, axis=0)
        floor = params["alpha_min"] * np.maximum(np.median(np.abs(values), axis=0), params["epsilon_amp"])
    else:
        initial = np.median(values, axis=0)
        floor = params["scale_floor"]
    sigma = np.maximum(1.4826 * np.median(np.abs(values - initial), axis=0), floor)
    if not np.all(np.isfinite(sigma) & (sigma > 0.0)):
        raise ConsensusError("Escala IRLS no representable.", irls_invalid_scale=True)
    gamma = None
    if joint:
        energy = np.abs(mix.reshape(2, -1))**2
        if not np.isfinite(energy).all():
            raise ConsensusError("Energía del Mix no representable para H13.")
        other = energy[::-1]
        gamma = ~((other >= config["silent_energy_floor"]) &
                  (energy < config["silent_channel_ratio"] * other))
    priors = np.asarray(params["prior_weights"])[:, None, None]
    threshold = params["threshold"]
    theta = initial.copy()
    active = np.ones((1 if joint else 2, values.shape[-1]), dtype=bool)
    invalid = np.zeros_like(active)
    low = np.zeros_like(active)
    reduced = np.zeros_like(active)
    discarded = np.zeros_like(active, dtype=np.intp)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore", under="ignore"):
        for _ in range(params["max_iters"]):
            distance = _distances(values, theta, sigma, gamma)
            weights = _weight(distance, threshold, tukey)
            combined = priors * weights
            den = combined.sum(axis=0)
            valid = np.all(np.isfinite(distance), axis=0) & np.isfinite(den)
            low |= active & valid & (den <= params["den_eps"])
            invalid |= active & ~valid
            update = active & ~low & ~invalid
            normalized = np.divide(combined, den, out=np.zeros_like(combined), where=update)
            candidate = np.sum(normalized * values, axis=0)
            step = np.abs(candidate - theta)
            invalid |= update & ~_group_valid(np.isfinite(candidate) & np.isfinite(step), joint)
            update &= ~invalid
            theta = np.where(update, candidate, theta)
            reduced = np.where(update, np.any((weights > 0.0) & (weights < 1.0), axis=0), reduced)
            discarded = np.where(update, np.count_nonzero(weights == 0.0, axis=0), discarded)
            converged = update & _group_valid(step < params["tol"], joint)
            active = update & ~converged
            if not np.any(active):
                break
        candidate = theta if complex_mode else np.clip(theta, 0.0, 1.0)
        new_loss = np.sum(priors * _loss(_distances(values, candidate, sigma, gamma), threshold, tukey), axis=0)
        old_loss = np.sum(priors * _loss(_distances(values, initial, sigma, gamma), threshold, tukey), axis=0)
    eligible = ~(low | invalid)
    improved = eligible & np.isfinite(new_loss) & np.isfinite(old_loss) & (new_loss < old_loss)
    result = np.where(improved, candidate, initial).reshape(shape)
    counts = {
        "irls_fallback_zero_weight": int(np.count_nonzero(low)),
        "irls_converged": int(np.count_nonzero(eligible & ~active)),
        "irls_non_converged": int(np.count_nonzero(active | invalid)),
        "irls_invalid_iterate": int(np.count_nonzero(invalid)),
        "irls_retained_lower_objective": int(np.count_nonzero(improved)),
    }
    return (result, counts, np.broadcast_to(reduced & improved, theta.shape).reshape(shape),
            np.broadcast_to(np.where(improved, discarded, 0), theta.shape).reshape(shape))


def _aggregate(votes, mix, config):
    method = config["robust_method"]
    reduced = np.zeros(votes.shape[1:], dtype=bool)
    discarded = np.zeros_like(reduced, dtype=np.intp)
    winsorized = np.zeros_like(discarded)
    counts = {}
    if method == "median":
        # NumPy usa el valor central impar y la media de los dos centrales par.
        result = np.median(votes, axis=0)
    elif method in ("trimmed_mean", "winsorized_mean"):
        low, high = (config["trim_params"][key] for key in ("p_low", "p_high"))
        votes_sorted = np.sort(votes, axis=0)
        stop = len(votes) - high
        core = votes_sorted[low:stop]
        if method == "trimmed_mean":
            result = core.mean(axis=0)
            discarded.fill(low + high)
        else:
            result = (low * core[0] + core.sum(axis=0) + high * core[-1]) / len(votes)
            if low:
                winsorized += np.count_nonzero(votes_sorted[:low] < core[0], axis=0)
            if high:
                winsorized += np.count_nonzero(votes_sorted[stop:] > core[-1], axis=0)
    elif method == "geometric_median":
        result, counts = _geometric_median(votes, config["geometric_params"])
    else:
        result, counts, reduced, discarded = _irls(votes, mix, config)
    if not np.isfinite(result).all():
        raise ConsensusError("El estimador produjo valores no finitos.")
    return result, counts, reduced, discarded, winsorized


def _mask(mix, guide, config):
    epsilon = config["epsilon"]
    if config["mask_extraction_mode"] == "projected_real":
        return pilot.projected_real(mix, guide, epsilon)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        return np.clip(np.abs(guide) / (np.abs(mix) + epsilon), 0.0, 1.0)


class _Diagnostics:
    """Acumula resúmenes por canal y banda (un bin en el piloto)."""

    def __init__(self):
        self.counts = Counter()
        self.frames = 0
        self.vote_observations = 0
        self.mad = self.iqr = self.reduced = self.discarded = self.winsorized = 0

    def add(self, votes, counts, reduced, discarded, winsorized):
        values = np.abs(votes) if np.iscomplexobj(votes) else votes
        if np.iscomplexobj(votes):
            initial = np.median(votes.real, axis=0) + 1j * np.median(votes.imag, axis=0)
        else:
            initial = np.median(votes, axis=0)
        mad = np.median(np.abs(votes - initial), axis=0)
        q1, q3 = np.percentile(values, [25, 75], axis=0)
        self.frames += votes.shape[-1]
        self.vote_observations += len(votes) * votes.shape[-1]
        self.mad = self.mad + mad.sum(axis=-1)
        self.iqr = self.iqr + (q3 - q1).sum(axis=-1)
        self.reduced = self.reduced + reduced.sum(axis=-1)
        self.discarded = self.discarded + discarded.sum(axis=-1)
        self.winsorized = self.winsorized + winsorized.sum(axis=-1)
        self.counts.update(counts)

    def report(self, domain, joint):
        spectral = domain != "waveform"
        counters = dict(self.counts)
        for key in ("irls_fallback_zero_weight", "irls_non_converged"):
            counters.setdefault(key, 0)
        return {
            "frames_or_samples_per_band": self.frames,
            "band_hz": np.fft.rfftfreq(pilot.FFT, 1 / pilot.RATE).tolist() if spectral else None,
            "mad_mean_lr": (self.mad / self.frames).tolist(),
            "iqr_mean_lr": (self.iqr / self.frames).tolist(),
            "iqr_domain": "spectral_magnitude" if domain == "complex_stft" else domain,
            "reduced_fraction_lr": (self.reduced / self.frames).tolist(),
            "discarded_fraction_lr": (self.discarded / self.vote_observations).tolist(),
            "winsorized_fraction_lr": (self.winsorized / self.vote_observations).tolist(),
            "fraction_units": {
                "reduced_fraction_lr": "cells_with_positive_weight_reduction_per_cell",
                "discarded_fraction_lr": "removed_votes_per_vote",
                "winsorized_fraction_lr": "modified_votes_per_vote",
            },
            "counts": counters,
            "decision_unit": "channel_pair_per_cell" if joint else "channel_per_cell",
            "attack_and_decay": {"value": None, "reason": "no_annotated_segments"},
            "interpretation": "Desacuerdo estadístico, no error acústico.",
        }


class _SubtractSink:
    def __init__(self, mix, writer):
        self.mix = mix
        self.writer = writer

    def write(self, estimate):
        self.writer.write(pilot._read_exact(self.mix, len(estimate)) - estimate)


def _render_branch(directory, name, mix, inputs, config):
    frames = mix.descriptor["num_samples"]
    domain = config["fusion_domain"]
    diagnostic = _Diagnostics()
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(item.path))) for item in inputs]
        x_reader = stack.enter_context(sf.SoundFile(str(mix.path)))
        file = stack.enter_context(sf.SoundFile(str(directory / f"{name.upper()}.wav"), "x",
                                                pilot.RATE, 2, "FLOAT", format="WAV"))
        writer = pilot._FloatWriter(file)
        validation = {"roundtrip": None, "reason": "waveform_no_stft"}
        if domain == "waveform":
            for first in range(0, frames, pilot.BLOCK):
                n = min(pilot.BLOCK, frames - first)
                x = pilot._read_exact(x_reader, n)
                votes = np.stack([pilot._read_exact(f, n).T for f in readers])
                estimate, counts, reduced, discarded, winsorized = _aggregate(votes, x.T, config)
                writer.write(x - estimate.T)
                diagnostic.add(votes, counts, reduced, discarded, winsorized)
        else:
            reference = stack.enter_context(sf.SoundFile(str(mix.path)))
            window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(pilot.FFT) / pilot.FFT)
            sink = pilot._IdentitySink(reference)
            identity = pilot._CoverageOLA(sink, frames, window)
            if domain == "complex_stft":
                original = stack.enter_context(sf.SoundFile(str(mix.path)))
                target = _SubtractSink(original, writer)
            else:
                target = writer
            ola = OLA(target, frames, pilot.FFT, pilot.HOP, window)
            half = pilot.FFT // 2
            n_frames = (frames - 1 + half) // pilot.HOP + 1
            for first in range(0, n_frames, pilot.CHUNK):
                last = min(first + pilot.CHUNK, n_frames)
                start, end = first * pilot.HOP - half, (last - 1) * pilot.HOP + half

                def spectrum(reader):
                    return stft(pilot._read_span(reader, start, end, frames),
                                last - first, window, pilot.HOP)

                x = spectrum(x_reader)
                identity.push(x)
                guides = (spectrum(f) for f in readers)
                votes = np.stack([_mask(x, z, config) if domain == "mask_stft" else z for z in guides])
                try:
                    estimate, counts, reduced, discarded, winsorized = _aggregate(votes, x, config)
                except ConsensusError as exc:
                    totals = diagnostic.counts.copy()
                    totals.update({key: value for key, value in exc.diagnostics.items()
                                   if type(value) is int})
                    raise ConsensusError(str(exc), branch=name, first_frame=first,
                                         **(exc.diagnostics | dict(totals))) from exc
                diagnostic.add(votes, counts, reduced, discarded, winsorized)
                ola.push(x * (1.0 - estimate) if domain == "mask_stft" else estimate)
            identity.flush()
            ola.flush()
            if (reference.read(1).size or
                    (domain == "complex_stft" and original.read(1).size)):
                raise ValueError(f"{name}: el Mix excede el soporte reconstruido.")
            limit = 1e-12 * np.maximum(1.0, sink.max_mix)
            if np.any(sink.max_error > limit):
                raise ConsensusError("Roundtrip STFT fuera de tolerancia.", branch=name)
            validation = {"roundtrip": {
                "max_error_lr": sink.max_error.tolist(),
                "rms_error_lr": np.sqrt(sink.sum_error_sq / frames).tolist(),
                "min_ola_denominator_lr": [identity.min_weight] * 2,
                "tolerance_lr": limit.tolist(), "sample_count": identity.written,
            }}
    joint = config.get("stereo_weight_coupling") == "joint_lr_distance"
    return writer.hash.hexdigest(), validation, diagnostic.report(domain, joint)


def _spectral_diagnostics(directory, mix):
    """Diagnóstico sobre los WAV definitivos, no sobre espectros pre-iSTFT."""
    frames = mix.descriptor["num_samples"]
    half = pilot.FFT // 2
    n_frames = (frames - 1 + half) // pilot.HOP + 1
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(pilot.FFT) / pilot.FFT)
    with ExitStack() as stack:
        readers = {
            name: stack.enter_context(sf.SoundFile(str(path)))
            for name, path in {"mix": mix.path, "sdv": directory / "SDV.wav",
                               "sdi": directory / "SDI.wav"}.items()
        }
        previous = {}
        ild_sum = {name: 0.0 for name in ("sdv", "sdi")}
        ild_count = dict.fromkeys(ild_sum, 0)
        flux_sum = {name: np.zeros(2) for name in ild_sum}
        flux_count = 0

        def ild(magnitude):
            valid = (magnitude[0] > 0.0) & (magnitude[1] > 0.0)
            result = np.zeros(valid.shape)
            result[valid] = 20.0 * (np.log10(magnitude[0][valid]) -
                                    np.log10(magnitude[1][valid]))
            return result, valid

        for first in range(0, n_frames, pilot.CHUNK):
            last = min(first + pilot.CHUNK, n_frames)
            start = first * pilot.HOP - half
            end = (last - 1) * pilot.HOP + half
            mag = {name: np.abs(stft(pilot._read_span(f, start, end, frames),
                                   last - first, window, pilot.HOP)) for name, f in readers.items()}
            mix_ild, mix_valid = ild(mag["mix"])
            flux = {}
            for name, values in mag.items():
                across = (np.concatenate((previous[name], values), axis=-1)
                          if name in previous else values)
                positive = np.maximum(np.diff(across, axis=-1), 0.0)
                flux[name] = np.linalg.norm(positive, axis=1)
                previous[name] = values[..., -1:].copy()
            flux_count += flux["mix"].shape[-1]
            for name in ild_sum:
                other_ild, other_valid = ild(mag[name])
                valid = mix_valid & other_valid
                ild_sum[name] += float(np.abs(other_ild[valid] - mix_ild[valid]).sum())
                ild_count[name] += int(valid.sum())
                flux_sum[name] += np.abs(flux[name] - flux["mix"]).sum(axis=-1)
    return {
        name: {
            "ild_vs_mix_db": {"mean_abs": ild_sum[name] / ild_count[name] if ild_count[name] else None,
                              "bins_evaluated": ild_count[name],
                              "reason": None if ild_count[name] else "no_nonzero_stereo_bins"},
            "flux_vs_mix": {"mean_abs_lr": (flux_sum[name] / flux_count).tolist() if flux_count else None,
                            "transitions": flux_count,
                            "reason": None if flux_count else "no_frame_transitions"},
            "vs_arithmetic_baseline": {"value": None, "reason": "comparison_not_executed"},
        } for name in ild_sum
    }


def _cardinality_note(config, count):
    method = config["robust_method"]
    if method in ("trimmed_mean", "winsorized_mean"):
        trim = config["trim_params"]
        low, high = trim["p_low"], trim["p_high"]
        if not (low or high):
            return "ordinary_mean_no_robust_claim"
        if count == 3:
            return "k3_unilateral_admissible_not_recommended_for_robust_evaluation"
        if min(low, high) == 0:
            return "unilateral_no_global_contamination_tolerance"
    if count == 3 and method == "tukey_biweight_irls":
        return "k3_admissible_k4_recommended"
    return None


def render_consensus(manifest_path, out_dir):
    """API del piloto; el éxito futuro no constituye validación experimental."""
    path = Path(manifest_path).resolve(strict=True)
    output = Path(out_dir).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Se requiere un destino nuevo: {output}")
    manifest, manifest_sha = pilot.load_manifest(path)
    fingerprints = {path: manifest_sha}
    mix, branches = _validate_manifest(manifest, path.parent, fingerprints)
    pilot._assert_unchanged(fingerprints)
    with tempfile.TemporaryDirectory(prefix=".consenso_inv2-", dir=output.parent) as temp:
        directory = Path(temp)
        expected, validation, summaries = {}, {}, {}
        for name, (inputs, config) in branches.items():
            expected[name], validation[name], summary = _render_branch(directory, name, mix, inputs, config)
            summaries[name] = {
                "config": config, "k": len(inputs), "cardinality_note": _cardinality_note(config, len(inputs)),
                "admitted": [item.descriptor for item in inputs], "rejected": [], "diagnostics": summary,
            }
        outputs, metrics = pilot.verify_export(directory, mix, expected)
        metrics["spectral"] = _spectral_diagnostics(directory, mix)
        configs = {name: config for name, (_, config) in branches.items()}
        report = {
            "version": VERSION, "investigation": 2, "pilot_format": "wav_stereo_44100_float32_output",
            "grid": GRID, "blocks": {"samples": pilot.BLOCK, "frames": pilot.CHUNK},
            "calculation": {"samples": "float64", "spectrum": "complex128"},
            "dependencies": {"python": sys.version.split()[0], "numpy": np.__version__,
                             "soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__},
            "mix_original": mix.descriptor, "manifest_sha256": manifest_sha,
            "config_sha256": hashlib.sha256(pilot._json_bytes(configs)).hexdigest(),
            "input_and_evidence_sha256": {str(file): sha for file, sha in fingerprints.items()},
            "alignment_limitation": pilot.ALIGNMENT_LIMITATION,
            "branches": summaries, "outputs": outputs, "metrics": metrics,
            "processing_status": "EXECUTED",
            "status": "OUTPUTS_WRITTEN",
            "experimental_validation": "NOT_EXECUTED",
            "C7": "NOT_EXECUTED",
            "validation": {"per_branch": validation},
        }
        pilot.write_report(directory / "report.json", report)
        pilot._assert_unchanged(fingerprints)
        output.mkdir(exist_ok=False)
        created = []
        try:
            for name in ("SDV.wav", "SDI.wav", "report.json"):
                target = output / name
                with (directory / name).open("rb") as src, target.open("xb") as dst:
                    created.append(target)
                    shutil.copyfileobj(src, dst, pilot.BLOCK)
        except BaseException:
            for target in created:
                target.unlink()
            output.rmdir()
            raise
    return report
