"""Piloto de Investigación 1: máscaras proyectadas y media aritmética.

API sin CLI: render_consensus(ruta_manifiesto, directorio_nuevo).
Cada branch_sdv/branch_sdi declara fusion_domain, weighting_scheme,
mask_extraction_mode y epsilon. El epsilon explícito se expresa en potencia
espectral de la FFT directa sin normalizar sobre Hann periódica. 2**-52 es
solo un candidato numérico, no un umbral acústico validado.

Las referencias source_ref y evidence_ref son rutas locales de registros
JSON, relativas al manifiesto. source_ref contiene run_id, source_mix_sha256
y estimates (lista de registros de esa corrida, incluidos los progenitores,
con id, sha256, role, model_name, family, lineage y transformations).
alignment declara status y evidence_ref. La evidencia registra status,
source_mix_sha256, estimate_sha256, same_sample_index=true y conclusion.
La comprobación de status, hashes, same_sample_index y registros de evidencia
verifica coherencia documental y vinculación de archivos. No constituye por sí
sola una medición acústica independiente que demuestre alineación temporal real.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile

import numpy as np
import soundfile as sf

from motor_base import OLA, stft
from motor_dual import digest

VERSION = "0.1.0-pilot"
RATE, FFT, HOP, CHUNK, BLOCK = 44100, 4096, 1024, 32, 65536
BITS = {"FLOAT": 32, "PCM_24": 24, "PCM_16": 16}
MODE = {
    "fusion_domain": "mask_stft",
    "weighting_scheme": "arithmetic",
    "mask_extraction_mode": "projected_real",
}
REPRESENTATION_OPERATIONS = {"reencode", "recodificación"}
FLOAT_MAX = float(np.finfo(np.float32).max)
ALIGNMENT_LIMITATION = (
    "La comprobación de status, hashes, same_sample_index y registros de evidencia "
    "verifica coherencia documental y vinculación de archivos. No constituye por sí "
    "sola una medición acústica independiente que demuestre alineación temporal real."
)


@dataclass(frozen=True)
class Input:
    path: Path
    descriptor: dict


def _object(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label}: se requiere un objeto.")
    return value


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: se requiere texto no vacío.")
    return value


def _ids(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label}: se requiere una lista de IDs.")
    ids = [_text(item, label) for item in value]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label}: IDs repetidos.")
    return ids


def _sha(value, label):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-fA-F]{64}", value):
        raise ValueError(f"{label}: SHA-256 inválido.")
    return value.lower()


def _json_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      indent=2).encode("utf-8") + b"\n"


def _read_json(path):
    # Una clave duplicada no debe ocultar un peso, un estado o una identidad.
    def unique_pairs(pairs):
        result = {}
        for key, val in pairs:
            if key in result:
                raise ValueError(f"{path}: clave duplicada: {key}.")
            result[key] = val
        return result

    def reject_constant(token):
        raise ValueError(f"{path}: constante JSON no finita: {token}.")

    data = path.read_bytes()
    obj = json.loads(data, object_pairs_hook=unique_pairs, parse_constant=reject_constant)
    return _object(obj, str(path)), hashlib.sha256(data).hexdigest()


def load_manifest(manifest_path):
    """Lee el manifiesto sin modificarlo y conserva el hash de sus bytes."""
    path = Path(manifest_path).resolve(strict=True)
    return _read_json(path)


def _local_file(root, reference, label):
    root = root.resolve(strict=True)
    path = (root / _text(reference, label)).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError(f"{label}: la ruta sale del directorio autorizado del manifiesto.")
    if not path.is_file():
        raise ValueError(f"{label}: no apunta a un archivo regular.")
    return path


def _record(root, reference, fingerprints, cache, label):
    path = _local_file(root, reference, label)
    if path not in cache:
        obj, checksum = _read_json(path)
        if path in fingerprints and fingerprints[path] != checksum:
            raise ValueError(f"{label}: cambió el archivo referenciado.")
        cache[path] = obj
        fingerprints[path] = checksum
    return cache[path]


def _read_exact(reader, count):
    values = reader.read(count, dtype="float64", always_2d=True)
    if values.shape != (count, 2) or not np.isfinite(values).all():
        raise ValueError("Lectura estéreo incompleta o con muestras no finitas.")
    return values


def _audio_info(path, subtypes):
    info = sf.info(str(path))
    if (info.format != "WAV" or info.subtype not in subtypes or
            info.samplerate != RATE or info.channels != 2 or info.frames <= 0):
        raise ValueError(f"{path}: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto.")
    return {
        "format": info.format, "subtype": info.subtype, "bits": BITS[info.subtype],
        "sample_rate": info.samplerate, "channels": info.channels, "num_samples": info.frames,
    }


def _inspect_input(root, spec, fingerprints, *, mix_frames=None):
    path = _local_file(root, spec.get("file_path"), "file_path")
    actual = _audio_info(path, BITS if mix_frames is not None else {"FLOAT"})
    for key, val in actual.items():
        if type(spec.get(key)) is not type(val) or spec[key] != val:
            raise ValueError(f"{path}: {key} no coincide con la cabecera.")
    frames = actual["num_samples"]
    if mix_frames is not None and frames != mix_frames:
        raise ValueError(f"{path}: longitud distinta de la del Mix.")
    checksum = digest(path)
    if checksum != _sha(spec.get("sha256"), str(path)):
        raise ValueError(f"{path}: SHA-256 no coincide.")
    if path in fingerprints and fingerprints[path] != checksum:
        raise ValueError(f"{path}: el archivo cambió durante el inventario.")
    fingerprints[path] = checksum
    active = False
    with sf.SoundFile(str(path)) as reader:
        for start in range(0, frames, BLOCK):
            values = _read_exact(reader, min(BLOCK, frames - start))
            active |= bool(np.any(values))
        if reader.read(1).size:
            raise ValueError(f"{path}: el audio excede su longitud declarada.")
    if not active:
        raise ValueError(f"{path}: silencio digital completo.")
    return Input(path, {**spec, **actual, "sha256": checksum})


def _index(records):
    if not isinstance(records, list):
        raise ValueError("Las estimaciones de procedencia deben ser una lista.")
    indexed = {}
    for row in records:
        row = _object(row, "registro de estimación")
        key = _text(row.get("id"), "id de origen")
        if key in indexed:
            raise ValueError(f"ID repetido en procedencia: {key}.")
        indexed[key] = row
    return indexed


def _roots(key, indexed, role, active):
    if key in active:
        raise ValueError(f"Ciclo de linaje: {key}.")
    if key not in indexed:
        raise ValueError(f"Progenitor sin registro de origen: {key}.")
    row = indexed[key]
    _sha(row.get("sha256"), key)
    if row.get("role") != role:
        raise ValueError(f"{key}: rol de linaje incompatible con {role}.")
    lineage = _object(row.get("lineage"), key)
    parents = _ids(lineage.get("parent_ids"), key)
    declared = set(_ids(lineage.get("source_ids"), key))
    kind = lineage.get("kind")
    if kind == "direct" and not parents and len(declared) == 1:
        if "operation" in lineage:
            raise ValueError(f"{key}: una raíz directa no puede declarar una operación.")
        return declared
    if kind != "representation" or len(parents) != 1:
        raise ValueError(f"{key}: linaje derivado, residual o incompatible con un voto.")
    if lineage.get("operation") not in REPRESENTATION_OPERATIONS:
        raise ValueError(f"{key}: operación no admitida como recodificación temporal.")
    inherited = _roots(parents[0], indexed, role, active | {key})
    if inherited != declared:
        raise ValueError(f"{key}: raíces declaradas distintas de las del progenitor.")
    return inherited


def _check_alignment(spec, root, mix_sha, estimate_sha, fingerprints, cache):
    alignment = _object(spec.get("alignment"), "alignment")
    status = alignment.get("status")
    if status != "VERIFIED":
        raise ValueError(f"{spec['id']}: alineación {status!r}; se requiere VERIFIED.")
    ref = alignment.get("evidence_ref")
    evidence = _record(root, ref, fingerprints, cache, "evidence_ref")
    if (evidence.get("status") != "VERIFIED" or
            evidence.get("same_sample_index") is not True or
            _sha(evidence.get("source_mix_sha256"), "Mix de evidencia") != mix_sha or
            _sha(evidence.get("estimate_sha256"), "estimación de evidencia") != estimate_sha):
        raise ValueError(f"{spec['id']}: evidencia temporal no vinculada a ambos archivos.")
    for record in (alignment, evidence):
        for key in ("declared_offset_samples", "declared_trim_samples", "known_residual_lag_samples"):
            if key in record and (type(record[key]) is not int or record[key] != 0):
                raise ValueError(f"{spec['id']}: {key} contradice VERIFIED.")
    _text(evidence.get("conclusion"), "conclusión de correspondencia temporal")


def admit_estimates(rows, role, mix, root, fingerprints, cache, seen_ids, seen_hashes, seen_roots):
    """Valida la rama completa: ante un conflicto no elimina ni repondera votos."""
    indexed = _index(rows)
    admitted = []
    mix_sha = mix.descriptor["sha256"]
    for key, spec in indexed.items():
        for field in ("model_name", "family", "domain_origin"):
            _text(spec.get(field), field)
        if spec.get("role") != role or spec.get("representation") != "waveform" or "grid" in spec:
            raise ValueError(f"{key}: rol o representación incompatible.")
        scope = spec.get("target_scope")
        if "target_scope" in spec:
            _text(scope, "target_scope")
            if ((role == "vocal" and scope == "instrumental_full") or
                    (role == "instrumental" and scope == "full_vocal_with_reverb")):
                raise ValueError(f"{key}: target_scope contradice el rol.")
        if spec.get("weight_spec") != {"scheme": "arithmetic"}:
            raise ValueError(f"{key}: solo se admite weight_spec aritmético sin peso manual.")
        if _sha(spec.get("source_mix_sha256"), key) != mix_sha:
            raise ValueError(f"{key}: procede de otro Mix.")
        transformations = spec.get("transformations")
        if not isinstance(transformations, list):
            raise ValueError(f"{key}: transformations debe ser una lista.")
        for transformation in transformations:
            details = _object(transformation, key)
            if _text(details.get("operation"), "operation") not in REPRESENTATION_OPERATIONS:
                raise ValueError(f"{key}: transformación no admitida como recodificación temporal.")
            _text(details.get("detail"), "detail")
        origin = _object(spec.get("origin"), "origin")
        run_id = _text(origin.get("run_id"), "run_id")
        if "model_version" in origin:
            _text(origin["model_version"], "model_version")
        record = _record(root, origin.get("source_ref"), fingerprints, cache, "source_ref")
        if record.get("run_id") != run_id or _sha(record.get("source_mix_sha256"), key) != mix_sha:
            raise ValueError(f"{key}: procedencia de corrida o Mix inconsistente.")
        sources = _index(record.get("estimates"))
        row = sources.get(key, {})
        estimate_sha = _sha(spec.get("sha256"), key)
        if (_sha(row.get("sha256"), "estimación en origen") != estimate_sha or
                any(field not in row or field not in spec or row[field] != spec[field]
                    for field in ("role", "model_name", "family", "lineage", "transformations"))):
            raise ValueError(f"{key}: la estimación no coincide con el registro de origen.")
        roots = _roots(key, sources, role, set())
        if key in seen_ids or estimate_sha in seen_hashes or roots & seen_roots:
            raise ValueError(f"{key}: ID, SHA-256 o raíz duplicada.")
        _check_alignment(spec, root, mix_sha, estimate_sha, fingerprints, cache)
        admitted.append(_inspect_input(root, spec, fingerprints, mix_frames=mix.descriptor["num_samples"]))
        seen_ids.add(key)
        seen_hashes.add(estimate_sha)
        seen_roots.update(roots)
    if len(admitted) < 2:
        raise ValueError(f"{role}: el consenso requiere dos o más votos admisibles.")
    return admitted


def _epsilon(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError("epsilon debe ser un número positivo y finito.")
    return float(value)


def validate_inputs(manifest, root, fingerprints):
    """Admite ambos conjuntos o falla antes de crear salidas."""
    if set(manifest) != {"mix_original", "inst_estimates", "voc_estimates", "branch_sdv", "branch_sdi"}:
        raise ValueError("Claves de manifiesto incompatibles con el piloto.")
    mix = _inspect_input(root, _object(manifest["mix_original"], "Mix"), fingerprints)
    cache, seen_ids, seen_hashes, branches = {}, set(), {mix.descriptor["sha256"]}, {}
    seen_roots = set()
    for name, role, key in (("sdv", "instrumental", "inst_estimates"), ("sdi", "vocal", "voc_estimates")):
        config = _object(manifest[f"branch_{name}"], name)
        if set(config) != {*MODE, "epsilon"} or any(config[k] != v for k, v in MODE.items()):
            raise ValueError(f"{name}: configuración ajena al piloto.")
        epsilon = _epsilon(config["epsilon"])
        inputs = admit_estimates(manifest[key], role, mix, root, fingerprints,
                                  cache, seen_ids, seen_hashes, seen_roots)
        branches[name] = (inputs, {**MODE, "epsilon": epsilon})
    return mix, branches


def projected_real(mix, estimate, epsilon):
    """Proyección aprobada sobre el Mix, sin piso de energía ni ajuste de votos."""
    epsilon = _epsilon(epsilon)
    mix = np.asarray(mix, dtype=np.complex128)
    estimate = np.asarray(estimate, dtype=np.complex128)
    if mix.shape != estimate.shape or not (np.isfinite(mix).all() and np.isfinite(estimate).all()):
        raise ValueError("Espectros de proyección incompatibles o no finitos.")
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        return np.clip((estimate * mix.conj()).real / (np.abs(mix)**2 + epsilon), 0.0, 1.0)


def mean_removal_masks(mix, estimates, count, epsilon):
    """Acota antes de sumar y aplica el escalar 1/K a cada voto y canal."""
    if type(count) is not int or count < 2:
        raise ValueError("El consenso aritmético requiere dos o más votos.")
    total = np.zeros(mix.shape, dtype=np.float64)
    weight = 1.0 / count
    seen = 0
    for estimate in estimates:
        total += weight * projected_real(mix, estimate, epsilon)
        seen += 1
    if seen != count:
        raise ValueError("La cantidad de espectros no coincide con los votos admitidos.")
    return total


def _read_span(reader, start, end, frames):
    result = np.zeros((end - start, 2), dtype=np.float64)
    low, high = max(0, start), min(frames, end)
    if high > low:
        reader.seek(low)
        result[low - start:high - start] = _read_exact(reader, high - low)
    return result


def _assert_unchanged(fingerprints):
    for path, expected in fingerprints.items():
        if digest(path) != expected:
            raise ValueError(f"{path}: la entrada o la evidencia cambió durante la corrida.")


def _sample_bytes(samples):
    return samples.astype("<f4", copy=False).tobytes(order="C")


class _FloatWriter:
    def __init__(self, writer):
        self.writer = writer
        self.hash = hashlib.sha256()

    def write(self, values):
        if not np.isfinite(values).all() or np.any(np.abs(values) > FLOAT_MAX):
            raise ValueError("La salida no es representable en WAV IEEE Float32.")
        # Una sola reducción de precisión; Float32 a Float32 no requiere escalar.
        samples = values.astype(np.float32)
        self.hash.update(_sample_bytes(samples))
        self.writer.write(samples)


class _IdentitySink:
    def __init__(self, mix):
        self.mix = mix
        self.max_error = np.zeros(2)
        self.sum_error_sq = np.zeros(2)
        self.max_mix = np.zeros(2)

    def write(self, values):
        original = _read_exact(self.mix, len(values))
        error = values - original
        self.max_error = np.maximum(self.max_error, np.max(np.abs(error), axis=0))
        self.sum_error_sq += np.sum(error**2, axis=0)
        self.max_mix = np.maximum(self.max_mix, np.max(np.abs(original), axis=0))


class _CoverageOLA(OLA):
    """Registra el denominador que usa OLA antes de emitir el soporte real."""

    def __init__(self, writer, n_samples, window):
        super().__init__(writer, n_samples, FFT, HOP, window)
        self.min_weight = math.inf

    def emit(self, values, weights, n):
        start = self.pos - self.n_fft // 2
        low, high = max(0, start), min(self.n_samples, start + n)
        if high > low:
            self.min_weight = min(self.min_weight, float(weights[low-start:high-start].min()))
        super().emit(values, weights, n)


def _render(directory, mix, branches, window):
    frames = mix.descriptor["num_samples"]
    n_frames = (frames - 1 + FFT // 2) // HOP + 1
    with ExitStack() as stack:
        x_reader = stack.enter_context(sf.SoundFile(str(mix.path)))
        reference = stack.enter_context(sf.SoundFile(str(mix.path)))
        sink = _IdentitySink(reference)
        identity = _CoverageOLA(sink, frames, window)
        readers, writers, synthesis = {}, {}, {}
        for name, (inputs, _) in branches.items():
            readers[name] = [stack.enter_context(sf.SoundFile(str(item.path))) for item in inputs]
            path = directory / f"{name.upper()}.wav"
            writer = stack.enter_context(sf.SoundFile(str(path), "x", RATE, 2, "FLOAT", format="WAV"))
            writers[name] = _FloatWriter(writer)
            synthesis[name] = OLA(writers[name], frames, FFT, HOP, window)
        for first in range(0, n_frames, CHUNK):
            last = min(first + CHUNK, n_frames)
            start = first * HOP - FFT // 2
            end = (last - 1) * HOP + FFT // 2

            def spectrum(reader):
                return stft(_read_span(reader, start, end, frames), last-first, window, HOP)

            x = spectrum(x_reader)
            identity.push(x)
            for name, (_, config) in branches.items():
                removal = mean_removal_masks(x, (spectrum(f) for f in readers[name]),
                                             len(readers[name]), config["epsilon"])
                synthesis[name].push(x * (1.0 - removal))
        identity.flush()
        for output in synthesis.values():
            output.flush()
        if reference.read(1).size:
            raise ValueError("El Mix excede el soporte del roundtrip.")
        limit = 1e-12 * np.maximum(1.0, sink.max_mix)
        if np.any(sink.max_error > limit):
            raise ValueError("El roundtrip STFT/iSTFT excede la tolerancia del piloto.")
    identity_metrics = {
        "max_error_lr": sink.max_error.tolist(),
        "rms_error_lr": np.sqrt(sink.sum_error_sq / frames).tolist(),
        "tolerance_lr": limit.tolist(),
        "min_ola_denominator_lr": [identity.min_weight] * 2,
        "sample_count": identity.written,
    }
    return {name: writer.hash.hexdigest() for name, writer in writers.items()}, identity_metrics


class _Correlation:
    """Momentos centrados combinables para una correlación L/R por archivo."""

    def __init__(self):
        self.n = 0
        self.mean = np.zeros(2)
        self.energy = np.zeros(2)
        self.cross = 0.0
        self.peak = np.zeros(2)

    def add(self, values):
        size = len(values)
        mean = np.mean(values, axis=0)
        # Una columna constante debe tener varianza exactamente cero.
        mean = np.where(np.all(values == values[0], axis=0), values[0], mean)
        centered = values - mean
        delta = mean - self.mean
        total = self.n + size
        factor = self.n * size / total
        self.energy += np.sum(centered**2, axis=0) + factor * delta**2
        self.cross += float(np.sum(centered[:, 0] * centered[:, 1]) + factor * delta.prod())
        self.peak = np.maximum(self.peak, np.max(np.abs(values), axis=0))
        self.mean += delta * (size / total)
        self.n = total

    def report(self):
        if np.any(self.energy == 0.0):
            return {"value": None, "reason": "zero_channel_variance", "peak_lr": self.peak.tolist()}
        denom = math.sqrt(float(self.energy[0])) * math.sqrt(float(self.energy[1]))
        # Acotar únicamente el diagnóstico para absorber el redondeo.
        return {"value": max(-1.0, min(1.0, self.cross / denom)), "reason": None,
                "peak_lr": self.peak.tolist()}


def verify_export(directory, mix, expected_hashes):
    """Coteja geometría y muestras releídas; mide RES sin exportarlo."""
    frames = mix.descriptor["num_samples"]
    paths = {name: directory / f"{name.upper()}.wav" for name in ("sdv", "sdi")}
    outputs, hashes = {}, {}
    for name, path in paths.items():
        metadata = _audio_info(path, {"FLOAT"})
        if metadata["num_samples"] != frames:
            raise ValueError(f"{path}: longitud de salida incompatible.")
        outputs[name] = {"file_path": path.name, **metadata}
        hashes[name] = hashlib.sha256()
    stats = {name: _Correlation() for name in ("mix", "sdv", "sdi")}
    energy = np.zeros(2)
    peak = np.zeros(2)
    with ExitStack() as stack:
        readers = {name: stack.enter_context(sf.SoundFile(str(path)))
                   for name, path in {"mix": mix.path, **paths}.items()}
        for start in range(0, frames, BLOCK):
            signals = {name: _read_exact(reader, min(BLOCK, frames-start))
                       for name, reader in readers.items()}
            for name, values in signals.items():
                stats[name].add(values)
                if name in hashes:
                    hashes[name].update(_sample_bytes(values))
            residual = signals["mix"] - signals["sdv"] - signals["sdi"]
            energy += np.sum(residual**2, axis=0)
            peak = np.maximum(peak, np.max(np.abs(residual), axis=0))
        if any(reader.read(1).size for reader in readers.values()):
            raise ValueError("Muestras adicionales durante la verificación de salida.")
    for name, path in paths.items():
        actual = hashes[name].hexdigest()
        if actual != expected_hashes[name]:
            raise ValueError(f"{path}: las muestras releídas difieren de las entregadas al escritor.")
        outputs[name].update(sha256=digest(path), sha256_samples_f32le=actual)
    return outputs, {
        "residual": {"peak_lr": peak.tolist(), "rms_lr": np.sqrt(energy / frames).tolist()},
        "correlation_lr": {name: stat.report() for name, stat in stats.items()},
    }


def write_report(path, report):
    """Escribe con exclusividad; nunca reemplaza un informe anterior."""
    with Path(path).open("xb") as file:
        file.write(_json_bytes(report))


def render_consensus(manifest_path, out_dir):
    """Ejecuta el piloto explícitamente; conserva las dos salidas independientes."""
    manifest_path = Path(manifest_path).resolve(strict=True)
    output = Path(out_dir).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Se requiere un directorio de salida nuevo: {output}")
    manifest, manifest_hash = load_manifest(manifest_path)
    fingerprints = {manifest_path: manifest_hash}
    mix, branches = validate_inputs(manifest, manifest_path.parent, fingerprints)
    _assert_unchanged(fingerprints)
    params = {
        "n_fft": FFT, "hop_length": HOP, "window": "periodic_hann",
        "center_padding": "zero", "frames_per_block": CHUNK,
        "stft_scaling": "unnormalized_forward",
        "dtype": {"samples_and_ola": "float64", "stft": "complex128", "export": "float32"},
        "epsilon_scale": "squared magnitude of unnormalized STFT coefficients",
    }
    configs = {name: config for name, (_, config) in branches.items()}
    window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(FFT) / FFT)
    with tempfile.TemporaryDirectory(prefix=".consenso_inv1-", dir=output.parent) as tmp_dir:
        staging = Path(tmp_dir)
        expected, identity = _render(staging, mix, branches, window)
        outputs, metrics = verify_export(staging, mix, expected)
        audio_paths = {mix.path, *(item.path for inputs, _ in branches.values() for item in inputs)}
        report = {
            "version": VERSION,
            "dependencies": {"python": sys.version.split()[0],
                             "numpy": np.__version__, "soundfile": sf.__version__,
                             "libsndfile": sf.__libsndfile_version__},
            "mix_original": mix.descriptor,
            "manifest_sha256": manifest_hash,
            "config_sha256": hashlib.sha256(_json_bytes({"dsp": params, "branches": configs})).hexdigest(),
            "dsp": params,
            "outputs": outputs,
            "branches": {name: {"config": config, "estimates": [row.descriptor for row in inputs],
                                "weight_per_vote_lr": [1.0 / len(inputs)] * 2,
                                "rejected": []}
                         for name, (inputs, config) in branches.items()},
            "evidence_files": {str(path): checksum for path, checksum in fingerprints.items()
                               if path != manifest_path and path not in audio_paths},
            "validation": {"roundtrip": identity, "epsilon": "PENDING_NUMERICAL_VALIDATION",
                           "alignment_limitation": ALIGNMENT_LIMITATION,
                           "C7": "NOT_EXECUTED"},
            "metrics": metrics,
        }
        write_report(staging / "report.json", report)
        _assert_unchanged(fingerprints)
        output.mkdir(exist_ok=False)
        moved = []
        try:
            for name in ("SDV.wav", "SDI.wav", "report.json"):
                # Copia binaria exclusiva: no necesita hard links, ni recodifica el WAV.
                target = output / name
                with (staging / name).open("rb") as source, target.open("xb") as dest:
                    moved.append(target)
                    shutil.copyfileobj(source, dest, BLOCK)
        except BaseException:
            for target in moved:
                target.unlink()
            output.rmdir()
            raise
    return report
