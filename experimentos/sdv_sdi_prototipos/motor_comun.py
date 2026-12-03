#!/usr/bin/env python3
# Código generado por CodeRabbit para investigación SDV/SDI. No está validado para producción.
"""Base compartida: STFT estéreo, máscaras reales, síntesis y procedencia."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import soundfile as sf

VERSION = "0.1.0-experimental"
EPS = 1e-20


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mask_wiener(v, i, power):
    v_power = np.power(v, power)
    i_power = np.power(i, power)
    den = v_power + i_power
    return np.divide(v_power, den, out=np.full_like(den, 0.5), where=den > EPS)


def fusion_mask(v, i, power):
    # v/i: guía por modelo, canal, frecuencia y trama.
    av, ai = np.abs(v), np.abs(i)
    masks = mask_wiener(av, ai, power)
    magnitude_first = mask_wiener(av.mean(axis=0), ai.mean(axis=0), power)
    if len(masks) == 1:
        confidence_consensus = masks[0]
    else:
        delta = np.abs(masks[:, None] - masks[None, :])
        agreement = 1.0 - delta.sum(axis=1) / (len(masks) - 1)
        weights = np.maximum(agreement, 1e-6)
        confidence_consensus = (masks * weights).sum(axis=0) / weights.sum(axis=0)
    # Razón compleja de v3 solo aporta su módulo como evidencia; la máscara final es real.
    vc, ic = v.mean(axis=0), i.mean(axis=0)
    denominator = vc + ic + 1e-3 * (np.abs(vc) + np.abs(ic)) + 1e-12
    ratio = np.divide(vc, denominator, out=np.zeros_like(vc), where=np.abs(denominator) > EPS)
    bounded_ratio = np.clip(np.abs(ratio), 0.0, 1.0)
    return np.clip(0.50 * magnitude_first + 0.35 * confidence_consensus
                   + 0.15 * bounded_ratio, 0.0, 1.0)


def own_mask(v, i, power):
    # Consenso robusto de log-razones: pesos reducen la influencia de guías atípicas.
    av, ai = np.abs(v), np.abs(i)
    logits = np.log(av + 1e-10) - np.log(ai + 1e-10)
    median = np.median(logits, axis=0)
    weights = 1.0 / (1.0 + np.abs(logits - median))
    center = (weights * logits).sum(axis=0) / weights.sum(axis=0)
    mask = 1.0 / (1.0 + np.exp(-np.clip(power * center, -40.0, 40.0)))
    # Promedio triangular solo en frecuencia, sin comunicación entre bloques temporales.
    padded = np.pad(mask, ((0, 0), (1, 1), (0, 0)), mode="edge")
    return np.clip(0.25 * padded[:, :-2] + 0.50 * padded[:, 1:-1]
                   + 0.25 * padded[:, 2:], 0.0, 1.0)


def read_span(handle, start, end):
    samples = np.zeros((end - start, 2), dtype=np.float64)
    first = max(0, start)
    last = min(handle.frames, end)
    if last > first:
        handle.seek(first)
        block = handle.read(last - first, dtype="float64", always_2d=True)
        if block.shape != (last - first, 2):
            raise RuntimeError("Lectura incompleta de una entrada.")
        if not np.isfinite(block).all():
            raise ValueError("La entrada contiene NaN o infinito.")
        if np.max(np.abs(block), initial=0.0) > 1000:
            raise ValueError("La entrada contiene muestras fuera del rango seguro de procesamiento.")
        samples[first - start:last - start] = block
    return samples


def stft(samples, frame_count, window, hop):
    frames = np.lib.stride_tricks.sliding_window_view(samples, len(window), axis=0)[::hop][:frame_count]
    return np.fft.rfft((frames * window).transpose(1, 0, 2), axis=-1).transpose(0, 2, 1)


class OLA:
    def __init__(self, writer, n_samples, n_fft, hop, window):
        self.writer = writer
        self.n_samples = n_samples
        self.n_fft = n_fft
        self.hop = hop
        self.window = window
        self.carry = np.zeros((n_fft, 2), dtype=np.float64)
        self.weight = np.zeros(n_fft, dtype=np.float64)
        self.pos = 0
        self.written = 0

    def emit(self, values, weights, n):
        start = self.pos - self.n_fft // 2
        self.pos += n
        low, high = max(0, start), min(self.n_samples, start + n)
        if high <= low:
            return
        sel = slice(low - start, high - start)
        w = weights[sel]
        if np.any(w <= 1e-12):
            raise RuntimeError("La ventana y el salto no cubren todas las muestras.")
        out = values[sel] / w[:, None]
        if not np.isfinite(out).all():
            raise RuntimeError("La salida contiene valores no finitos.")
        self.writer.write(out)
        self.written += len(out)

    def push(self, spectra):
        frames = spectra.shape[2]
        size = frames * self.hop + self.n_fft
        y = np.zeros((size, 2), dtype=np.float64)
        w = np.zeros(size, dtype=np.float64)
        y[:self.n_fft] += self.carry
        w[:self.n_fft] += self.weight
        for frame in range(frames):
            start = frame * self.hop
            y[start:start + self.n_fft] += np.fft.irfft(spectra[:, :, frame], n=self.n_fft, axis=1).T * self.window[:, None]
            w[start:start + self.n_fft] += self.window ** 2
        emitted = frames * self.hop
        self.emit(y, w, emitted)
        self.carry = y[emitted:emitted + self.n_fft].copy()
        self.weight = w[emitted:emitted + self.n_fft].copy()

    def flush(self):
        self.emit(self.carry, self.weight, self.n_fft)
        if self.written != self.n_samples:
            raise RuntimeError(f"Longitud de salida incorrecta: {self.written} != {self.n_samples}.")


def inspect(path):
    p = Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError(f"Entrada no es un archivo: {p}")
    info = sf.info(str(p))
    if info.channels != 2 or info.frames <= 0 or info.samplerate < 8000:
        raise ValueError(f"Se requiere audio estéreo no vacío con frecuencia >= 8000 Hz: {p}")
    return {"path": str(p), "sha256": sha256(p), "frames": info.frames,
            "sample_rate": info.samplerate, "channels": info.channels,
            "subtype": info.subtype}


def output_metrics(mix_path, vocal_path, inst_path):
    result = {"energy": 0.0, "error": 0.0, "peak_vocal": 0.0, "peak_instrumental": 0.0, "frames": 0}
    with sf.SoundFile(mix_path) as mix, sf.SoundFile(vocal_path) as vocal, sf.SoundFile(inst_path) as inst:
        while True:
            x = mix.read(65536, dtype="float64", always_2d=True)
            if not len(x):
                break
            v = vocal.read(len(x), dtype="float64", always_2d=True)
            i = inst.read(len(x), dtype="float64", always_2d=True)
            if v.shape != x.shape or i.shape != x.shape:
                raise RuntimeError("Los WAV finales no tienen la longitud esperada.")
            result["energy"] += float(np.square(x).sum())
            result["error"] += float(np.square(x - v - i).sum())
            result["peak_vocal"] = max(result["peak_vocal"], float(np.max(np.abs(v))))
            result["peak_instrumental"] = max(result["peak_instrumental"], float(np.max(np.abs(i))))
            result["frames"] += len(x)
        if vocal.read(1).size or inst.read(1).size:
            raise RuntimeError("Los WAV finales contienen muestras adicionales.")
    snr = None if result["energy"] == 0 else (math.inf if result["error"] == 0 else 10 * math.log10(result["energy"] / result["error"]))
    return {"frames": result["frames"], "reconstruction_snr_db": snr if snr is not None and math.isfinite(snr) else None,
            "exact_reconstruction": result["error"] == 0,
            "peak_vocal_sample": result["peak_vocal"], "peak_instrumental_sample": result["peak_instrumental"],
            "note": "SNR de reconstrucción SDV+SDI vs mezcla, no mide la calidad de separación."}


def run(engine, mix_path, pairs, output_path, n_fft=4096, chunk_frames=32, power=1.8):
    if engine not in ("fusion", "propio"):
        raise ValueError("Motor no reconocido.")
    if n_fft not in (1024, 2048, 4096, 8192) or not 1 <= chunk_frames <= 128:
        raise ValueError("n_fft o chunk_frames fuera de los valores permitidos.")
    if not math.isfinite(power) or not 0.1 <= power <= 4.0:
        raise ValueError("power debe estar entre 0.1 y 4.0.")
    if not 1 <= len(pairs) <= 8:
        raise ValueError("Se requieren entre uno y ocho pares de guías.")
    outdir = Path(output_path).absolute()
    all_info = [inspect(mix_path)]
    for vocal, instrumental in pairs:
        all_info.extend((inspect(vocal), inspect(instrumental)))
    mix = all_info[0]
    for info in all_info[1:]:
        if (info["frames"], info["sample_rate"], info["channels"]) != (mix["frames"], mix["sample_rate"], mix["channels"]):
            raise ValueError(f"Geometría incompatible con la mezcla: {info['path']}")
    # Creación exclusiva: una salida previa o un enlace no se reemplazan.
    outdir.mkdir(mode=0o700, parents=False, exist_ok=False)
    hop = n_fft // 4
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n_fft) / n_fft)
    n_frames = (n_fft // 2 + mix["frames"] - 1) // hop + 1
    pending_v = outdir / "SDV.parcial.wav"
    pending_i = outdir / "SDI.parcial.wav"
    try:
        with ExitStack() as stack:
            handles = [stack.enter_context(sf.SoundFile(info["path"])) for info in all_info]
            writer_v = stack.enter_context(sf.SoundFile(str(pending_v), "w", samplerate=mix["sample_rate"], channels=2, subtype="FLOAT", format="WAV"))
            writer_i = stack.enter_context(sf.SoundFile(str(pending_i), "w", samplerate=mix["sample_rate"], channels=2, subtype="FLOAT", format="WAV"))
            ola_v = OLA(writer_v, mix["frames"], n_fft, hop, window)
            ola_i = OLA(writer_i, mix["frames"], n_fft, hop, window)
            mask_function = fusion_mask if engine == "fusion" else own_mask
            for first in range(0, n_frames, chunk_frames):
                last = min(first + chunk_frames, n_frames)
                start = first * hop - n_fft // 2
                end = (last - 1) * hop + n_fft - n_fft // 2
                spectra = [stft(read_span(h, start, end), last - first, window, hop) for h in handles]
                x = spectra[0]
                v = np.stack(spectra[1::2])
                i = np.stack(spectra[2::2])
                mask = mask_function(v, i, power)
                ola_v.push(x * mask)
                ola_i.push(x * (1.0 - mask))
            ola_v.flush()
            ola_i.flush()
        # Verifica entradas de nuevo; no garantiza integridad contra un adversario concurrente.
        for info in all_info:
            if sha256(info["path"]) != info["sha256"]:
                raise RuntimeError(f"La entrada cambió durante el proceso: {info['path']}")
        metrics = output_metrics(mix["path"], str(pending_v), str(pending_i))
        outputs = {"SDV": {"path": "SDV.wav", "sha256": sha256(pending_v)},
                   "SDI": {"path": "SDI.wav", "sha256": sha256(pending_i)}}
        # Nombres finales únicamente tras medición completa y comprobación de las entradas.
        os.rename(pending_v, outdir / "SDV.wav")
        os.rename(pending_i, outdir / "SDI.wav")
        report = {"_provenance": "Generated by CodeRabbit", "engine": engine, "version": VERSION,
                  "parameters": {"n_fft": n_fft, "hop": hop, "chunk_frames": chunk_frames, "power": power,
                                 "window": "Hann periódica", "mask_mode": "per_channel",
                                 "output_subtype": "FLOAT", "automatic_gain_alignment_normalization": False},
                  "input_mix": mix, "guide_pairs": [{"vocal": all_info[1 + 2*k], "instrumental": all_info[2 + 2*k]} for k in range(len(pairs))],
                  "outputs": outputs, "metrics": metrics,
                  "runtime": {"python": sys.version.split()[0], "numpy": np.__version__, "soundfile": sf.__version__},
                  "limitations": ["No validado perceptualmente ni para producción.", "No se garantiza inmutabilidad frente a procesos concurrentes del mismo usuario.", "Las guías no son referencias verificadas de verdad de separación."]}
        with open(outdir / "procedencia.json", "x", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False, allow_nan=False)
            fh.write("\n")
        return report
    except BaseException:
        # Preservar archivos parciales para diagnóstico; no alterar entradas.
        raise


def cli(engine):
    parser = argparse.ArgumentParser(description="Motor SDV/SDI experimental; siempre procesa estéreo sin normalizar.")
    parser.add_argument("--mix", required=True, help="WAV/FLAC estéreo original")
    parser.add_argument("--guia", action="append", nargs=2, required=True, metavar=("VOCAL", "INSTRUMENTAL"), help="Par de guías externas; repetir para varios pares")
    parser.add_argument("--out", required=True, help="Directorio NUEVO; su padre debe existir")
    parser.add_argument("--n-fft", type=int, default=4096, choices=(1024, 2048, 4096, 8192))
    parser.add_argument("--chunk-frames", type=int, default=32)
    parser.add_argument("--power", type=float, default=1.8)
    args = parser.parse_args()
    try:
        report = run(engine, args.mix, args.guia, args.out, args.n_fft, args.chunk_frames, args.power)
        print(json.dumps(report["metrics"], indent=2, ensure_ascii=False))
        print(f"Archivos guardados en: {args.out}")
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
