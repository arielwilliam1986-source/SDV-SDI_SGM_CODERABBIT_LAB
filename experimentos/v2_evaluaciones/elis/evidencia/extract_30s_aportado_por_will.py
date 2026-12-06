#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SGM AUDIO & PSYCHOACOUSTICS RESEARCH LAB
extract_30s.py — Extractor de fragmentos por índices exactos de muestra
Versión 4.0.0 (Soporte Recursivo y Preservación de Estructura)

Corta un fragmento de audio usando índices exactos sobre todos los ficheros
WAV/FLAC de una carpeta y sus subcarpetas. Todos los ficheros comparten 
exactamente los mismos índices de inicio y fin:

    start_idx = round(start_s * sr)
    end_idx   = start_idx + round(duration_s * sr)

No se aplica ningún procesamiento DSP: ni cruces por cero, ni fades,
ni normalización, ni ganancia, ni EQ, ni dither. El recorte es un slice
literal de muestras.

Preservación de formato:
  Por defecto, cada fichero se exporta con el mismo subtipo que tenía en la
  entrada (PCM_16, PCM_24, PCM_32, FLOAT o DOUBLE), evitando conversiones
  innecesarias. Si se indica --subtype, todos los ficheros se convierten a
  ese subtipo (documentado y verificado estructuralmente).

Validaciones previas (sobre el conjunto a procesar):
  - Misma frecuencia de muestreo.
  - Mismo número de canales.
  - Mismo número total de frames.
  - end_idx dentro de rango.
  - Ficheros legibles y subtipo conocido o convertible.

Validaciones posteriores (por fichero generado):
  - sr, canales, frames y subtipo del WAV resultante.
  - Comparación bit-a-bit con el segmento original cuando los subtipos
    coinciden (roundtrip exacto esperado para PCM entero y IEEE float).
  - Aviso explícito cuando hay conversión de subtipo.

Uso:
    python3 extract_30s.py --dir /ruta --mix "Artista - Titulo.wav"
    python3 extract_30s.py --dir /ruta --start 90 --duration 20
    python3 extract_30s.py --dir /ruta --subtype PCM_24 --suffix _cut
    python3 extract_30s.py --self-test
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
from dataclasses import dataclass
from typing import Optional

import numpy as np

try:
    import soundfile as sf
except ImportError:
    sys.stderr.write("[FATAL] soundfile no disponible. pip install soundfile\n")
    sys.exit(1)


TOOL_NAME = "extract_30s"
TOOL_VERSION = "4.0.0"

DEFAULT_START_S = 60.0
DEFAULT_DURATION_S = 30.0

# Subtipos cuyo recorte es preservable directamente sin conversión.
PRESERVABLE_SUBTYPES = {"PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"}
FORCED_SUBTYPES = ("PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE")

# dtype nativo con el que se lee cada subtipo para preservar exactitud.
# PCM_24 se lee como int32 (libsndfile usa int32 para muestras de 24 bits).
SUBTYPE_TO_DTYPE = {
    "PCM_16": "int16",
    "PCM_24": "int32",
    "PCM_32": "int32",
    "FLOAT":  "float32",
    "DOUBLE": "float64",
}


# =============================================================================
# Estructuras
# =============================================================================
@dataclass
class FileInfo:
    path: str
    name: str
    rel_path: str  # Ruta relativa a --dir para preservar subcarpetas
    samplerate: int
    channels: int
    frames: int
    subtype: str
    format: str


# =============================================================================
# Utilidades
# =============================================================================
def probe(path: str, rel_path: str) -> FileInfo:
    info = sf.info(path)
    return FileInfo(
        path=os.path.abspath(path),
        name=os.path.basename(path),
        rel_path=rel_path,
        samplerate=info.samplerate,
        channels=info.channels,
        frames=info.frames,
        subtype=info.subtype,
        format=info.format,
    )


def compute_indices(sr: int, start_s: float, duration_s: float) -> tuple[int, int, int]:
    """Devuelve (start_idx, end_idx, n_samples) por redondeo exacto.

    end_idx es exclusivo. n_samples = end_idx - start_idx.
    """
    if not math.isfinite(start_s):
        raise ValueError(f"--start debe ser un número finito (recibido {start_s})")
    if not math.isfinite(duration_s):
        raise ValueError(f"--duration debe ser un número finito (recibido {duration_s})")
    if start_s < 0:
        raise ValueError(f"--start debe ser >= 0 (recibido {start_s})")
    if duration_s <= 0:
        raise ValueError(f"--duration debe ser > 0 (recibido {duration_s})")
    if sr <= 0:
        raise ValueError(f"sample rate inválido: {sr}")

    start_scaled = start_s * sr
    duration_scaled = duration_s * sr
    if not math.isfinite(start_scaled) or not math.isfinite(duration_scaled):
        raise ValueError(
            f"índices fuera de rango numérico: start*sr={start_scaled}, "
            f"duration*sr={duration_scaled}"
        )
    start_idx = int(round(start_scaled))
    n_samples = int(round(duration_scaled))
    if n_samples <= 0:
        raise ValueError(f"duración resultante 0 muestras (sr={sr})")
    end_idx = start_idx + n_samples
    return start_idx, end_idx, n_samples


def read_segment(path: str, start: int, length: int, dtype: str) -> np.ndarray:
    with sf.SoundFile(path) as fh:
        if start < 0 or start + length > fh.frames:
            raise ValueError(
                f"segmento [{start}, {start + length}) fuera de rango "
                f"(frames={fh.frames}) en {path}"
            )
        fh.seek(start)
        data = fh.read(length, dtype=dtype, always_2d=True)
    if data.shape[0] != length:
        raise ValueError(
            f"lectura incompleta en {path}: {data.shape[0]} != {length}"
        )
    return data


def is_finite(data: np.ndarray) -> bool:
    if np.issubdtype(data.dtype, np.floating):
        return bool(np.isfinite(data).all())
    return True


def pick_output_subtype(in_subtype: str, forced: Optional[str], name: str) -> str:
    if forced:
        return forced
    if in_subtype in PRESERVABLE_SUBTYPES:
        return in_subtype
    raise ValueError(
        f"{name}: subtipo de entrada '{in_subtype}' no preservable "
        f"automáticamente. Especifica --subtype con uno de {FORCED_SUBTYPES}."
    )


def discover_wav_flac(directory: str, out_dir: str) -> list[FileInfo]:
    """Lee recursivamente la carpeta ignorando el directorio de salida."""
    result = []
    out_dir_abs = os.path.realpath(os.path.abspath(out_dir))
    
    for root, dirs, files in os.walk(directory):
        # Evitar procesar la carpeta de salida si está dentro de --dir
        dirs[:] = [d for d in dirs if os.path.realpath(os.path.join(root, d)) != out_dir_abs]
        
        for name in sorted(files):
            if not name.lower().endswith((".wav", ".flac")):
                continue
            full_path = os.path.join(root, name)
            if not os.path.isfile(full_path):
                continue
            
            # Calcular ruta relativa (ej. "Stems Masks Simples/Mix.wav")
            rel_path = os.path.relpath(full_path, directory)
            result.append(probe(full_path, rel_path))
    return result


# =============================================================================
# Verificación de cada salida
# =============================================================================
def verify_output(
    out_path: str,
    expected_sr: int,
    expected_ch: int,
    expected_n: int,
    expected_subtype: str,
    in_path: str,
    start_idx: int,
    written_data: np.ndarray,
    dtype: str,
) -> dict:
    """Verifica estructura y contenido del fichero generado.

    Devuelve un dict:
        {'exact': True}                        -> todo coincide bit-a-bit
        {'exact': False, 'converted': True}    -> subtipos distintos
        {'exact': False, 'max_diff': float}    -> diferencia float mínima

    Lanza ValueError ante fallos estructurales.
    """
    out_info = sf.info(out_path)
    if out_info.samplerate != expected_sr:
        raise ValueError(
            f"verificación: sr {out_info.samplerate} != {expected_sr}"
        )
    if out_info.channels != expected_ch:
        raise ValueError(
            f"verificación: canales {out_info.channels} != {expected_ch}"
        )
    if out_info.frames != expected_n:
        raise ValueError(
            f"verificación: frames {out_info.frames} != {expected_n}"
        )
    if out_info.subtype != expected_subtype:
        raise ValueError(
            f"verificación: subtipo {out_info.subtype} != {expected_subtype}"
        )

    readback = read_segment(out_path, 0, expected_n, dtype)
    if readback.shape != written_data.shape:
        raise ValueError(
            f"verificación: forma leída {readback.shape} != "
            f"esperada {written_data.shape}"
        )

    in_subtype = sf.info(in_path).subtype

    # Roundtrip raw sólo cuando realmente se conserva el subtipo.
    if in_subtype == expected_subtype and not np.array_equal(written_data, readback):
        raise ValueError(
            "verificación: la salida no es idéntica a los datos escritos "
            "aunque se conserva el subtipo"
        )

    if in_subtype != expected_subtype:
        # Referencia normalizada independiente del dtype entero usado en archivo.
        # Para PCM se compara contra la cuantización del rango permitido; el
        # clipping se mide y se reporta, sin aplicar ganancia ni normalización.
        orig_norm = read_segment(in_path, start_idx, expected_n, "float64")
        out_norm = read_segment(out_path, 0, expected_n, "float64")
        if orig_norm.shape != out_norm.shape or not is_finite(orig_norm) or not is_finite(out_norm):
            raise ValueError("verificación numérica: forma o valores no finitos inválidos")

        is_pcm = expected_subtype in {"PCM_16", "PCM_24", "PCM_32"}
        reference = np.clip(orig_norm, -1.0, 1.0) if is_pcm else orig_norm
        tolerances = {
            "PCM_16": 1.0 / 32768.0,
            "PCM_24": 1.0 / 8388608.0,
            "PCM_32": 1.0 / 2147483648.0,
            "FLOAT": 2.0 ** -24,
            "DOUBLE": 0.0,
        }
        tolerance = tolerances[expected_subtype]
        max_error = float(np.max(np.abs(out_norm - reference)))
        max_diff_original = float(np.max(np.abs(out_norm - orig_norm)))
        if not math.isfinite(max_error) or max_error > tolerance:
            raise ValueError(
                f"verificación de conversión {in_subtype}->{expected_subtype}: "
                f"error {max_error} supera tolerancia {tolerance}"
            )
        out_of_range = int(np.count_nonzero(np.abs(orig_norm) > 1.0)) if is_pcm else 0
        positive_full_scale = {
            "PCM_16": 32767.0 / 32768.0,
            "PCM_24": 8388607.0 / 8388608.0,
            "PCM_32": 2147483647.0 / 2147483648.0,
        }.get(expected_subtype, math.inf)
        full_scale = int(np.count_nonzero(np.abs(out_norm) >= positive_full_scale)) if is_pcm else 0
        return {
            "exact": False,
            "converted": True,
            "max_error_vs_expected": max_error,
            "max_diff_vs_original": max_diff_original,
            "quantization_tolerance": tolerance,
            "input_out_of_range_samples": out_of_range,
            "clipped_samples": out_of_range,
            "output_full_scale_samples": full_scale,
            "note": f"conversión {in_subtype} -> {expected_subtype} verificada numéricamente",
        }

    orig = read_segment(in_path, start_idx, expected_n, dtype)
    if orig.shape != readback.shape:
        raise ValueError("verificación: forma del original distinta")

    if np.array_equal(orig, readback):
        return {"exact": True}

    max_diff = float(
        np.abs(orig.astype(np.float64) - readback.astype(np.float64)).max()
    )
    raise ValueError(
        f"verificación: el recorte no es numéricamente idéntico al original "
        f"con el mismo subtipo (max_diff={max_diff})"
    )


# =============================================================================
# Proceso principal
# =============================================================================
def run(args: argparse.Namespace) -> int:
    def log(msg: str) -> None:
        if not args.quiet:
            print(msg, flush=True)

    if not os.path.isdir(args.dir):
        print(f"[FATAL] Carpeta no encontrada: {args.dir}", file=sys.stderr)
        return 1

    out_dir = args.out_dir or os.path.join(args.dir, "_30s_extracted")

    # --- Descubrimiento recursivo ---
    try:
        infos_all = discover_wav_flac(args.dir, out_dir)
    except OSError as exc:
        print(f"[FATAL] {exc}", file=sys.stderr)
        return 1

    if not infos_all:
        print("[FATAL] No hay ficheros WAV/FLAC en la carpeta ni subcarpetas.", file=sys.stderr)
        return 1

    # --- Lista a procesar (aplicando --exclude) ---
    exclude_set = set(args.exclude)
    to_process = [i for i in infos_all if i.name not in exclude_set and i.rel_path not in exclude_set]
    if not to_process:
        print(
            "[FATAL] No hay ficheros a procesar tras aplicar --exclude.",
            file=sys.stderr,
        )
        return 1

    # --- Validación cruzada entre los ficheros a procesar ---
    proc_ref = to_process[0]
    for info in to_process:
        if info.samplerate != proc_ref.samplerate:
            print(
                f"[FATAL] {info.rel_path}: samplerate {info.samplerate} != "
                f"{proc_ref.samplerate} ({proc_ref.rel_path})",
                file=sys.stderr,
            )
            return 1
        if info.channels != proc_ref.channels:
            print(
                f"[FATAL] {info.rel_path}: canales {info.channels} != "
                f"{proc_ref.channels} ({proc_ref.rel_path})",
                file=sys.stderr,
            )
            return 1
        if info.frames != proc_ref.frames:
            print(
                f"[FATAL] {info.rel_path}: frames {info.frames} != "
                f"{proc_ref.frames} ({proc_ref.rel_path})",
                file=sys.stderr,
            )
            return 1

    # --- Referencia temporal (Mix si se indica) ---
    if args.mix:
        ref = next((i for i in infos_all if i.name == args.mix or i.rel_path == args.mix), None)
        if ref is None:
            print(f"[FATAL] Mix no encontrado: {args.mix}", file=sys.stderr)
            return 1
        if ref.samplerate != proc_ref.samplerate:
            print(
                f"[FATAL] Mix sr {ref.samplerate} != sr de procesado "
                f"{proc_ref.samplerate}",
                file=sys.stderr,
            )
            return 1
        if ref.channels != proc_ref.channels:
            print(
                f"[FATAL] Mix canales {ref.channels} != canales de procesado "
                f"{proc_ref.channels}",
                file=sys.stderr,
            )
            return 1
        if ref.frames != proc_ref.frames:
            print(
                f"[FATAL] Mix frames {ref.frames} != frames de procesado "
                f"{proc_ref.frames}",
                file=sys.stderr,
            )
            return 1
    else:
        ref = proc_ref

    sr = proc_ref.samplerate
    ch = proc_ref.channels
    total_frames = proc_ref.frames

    # --- Cálculo de índices ---
    try:
        start_idx, end_idx, n_samples = compute_indices(
            sr, args.start, args.duration
        )
    except ValueError as exc:
        print(f"[FATAL] {exc}", file=sys.stderr)
        return 1

    if end_idx > total_frames:
        print(
            f"[FATAL] Fragmento fuera de rango: se requieren "
            f"{end_idx} frames ({end_idx / sr:.6f}s) pero el fichero "
            f"tiene {total_frames} frames ({total_frames / sr:.6f}s).",
            file=sys.stderr,
        )
        return 1

    # --- Cabecera informativa ---
    log(f"[*] {TOOL_NAME} v{TOOL_VERSION} (Recursivo)")
    log(f"[*] Referencia: {ref.rel_path} @ {sr} Hz, {ch} canales, {total_frames} frames")
    log(f"[*] Ficheros detectados: {len(infos_all)} | A procesar: {len(to_process)}")
    log(f"[*] Índices: start={start_idx}, end={end_idx}, n_samples={n_samples}")
    log(f"[*] Duración real por corte: {n_samples / sr:.6f}s "
        f"({n_samples} muestras por canal)")
    log(f"[*] Cálculo: start=round({args.start} * {sr})={start_idx}, "
        f"n=round({args.duration} * {sr})={n_samples}")

    # --- Nombres de salida y colisiones ---
    suffix = args.suffix or ""
    
    out_map: dict[str, str] = {}
    seen_out: dict[str, str] = {}
    for info in to_process:
        base = os.path.splitext(info.name)[0]
        # Preservar subcarpeta
        rel_dir = os.path.dirname(info.rel_path)
        out_name = os.path.join(rel_dir, f"{base}{suffix}.wav")
        
        if out_name in seen_out and seen_out[out_name] != info.rel_path:
            print(
                f"[FATAL] Colisión de nombres de salida: "
                f"'{info.rel_path}' y '{seen_out[out_name]}' -> '{out_name}'",
                file=sys.stderr,
            )
            return 1
        seen_out[out_name] = info.rel_path
        out_map[info.path] = out_name

    # --- Protección contra sobrescritura de TODOS los originales ---
    original_paths = {
        os.path.realpath(os.path.abspath(i.path)): i.rel_path for i in infos_all
    }
    for out_name in out_map.values():
        out_path_abs = os.path.realpath(os.path.abspath(os.path.join(out_dir, out_name)))
        if out_path_abs in original_paths:
            print(
                f"[FATAL] La salida coincidiría con el original "
                f"'{original_paths[out_path_abs]}': {out_path_abs}. "
                f"Usa --out-dir o --suffix distintos.",
                file=sys.stderr,
            )
            return 1

    # --- Comprobación de ficheros existentes ---
    if not args.dry_run:
        conflicts = [
            os.path.join(out_dir, out_name)
            for out_name in out_map.values()
            if os.path.exists(os.path.join(out_dir, out_name))
        ]
        if conflicts and not args.overwrite:
            print(
                "[FATAL] Los siguientes archivos de salida ya existen "
                "(usa --overwrite para sobrescribir):",
                file=sys.stderr,
            )
            for c in conflicts[:10]:
                print(f"  {c}", file=sys.stderr)
            if len(conflicts) > 10:
                print(f"  ... y {len(conflicts) - 10} más", file=sys.stderr)
            return 1
        if conflicts:
            log(f"[WARN] Sobrescribiendo {len(conflicts)} archivos existentes.")
        os.makedirs(out_dir, exist_ok=True)

    if args.dry_run:
        log("[*] DRY-RUN: no se escribirán ficheros.")

    # --- Bucle principal ---
    processed = 0
    skipped: list[tuple[str, str]] = []

    for info in to_process:
        out_name = out_map[info.path]
        out_path = os.path.join(out_dir, out_name)
        
        # Crear subcarpeta en el destino si es necesario
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        try:
            out_subtype = pick_output_subtype(
                info.subtype, args.subtype, info.name
            )
        except ValueError as exc:
            skipped.append((info.rel_path, str(exc)))
            continue

        dtype = SUBTYPE_TO_DTYPE.get(info.subtype, SUBTYPE_TO_DTYPE[out_subtype])

        if args.dry_run:
            log(f"  [dry] {info.rel_path} ({info.subtype}) -> "
                f"{out_name} ({out_subtype})")
            processed += 1
            continue

        temp_path = None
        try:
            data = read_segment(info.path, start_idx, n_samples, dtype)
            if data.shape != (n_samples, ch):
                raise ValueError(
                    f"forma extraída {data.shape} != ({n_samples}, {ch})"
                )
            if not is_finite(data):
                raise ValueError("el segmento contiene NaN/Inf")

            fd, temp_path = tempfile.mkstemp(
                prefix=f".{os.path.basename(out_name)}.", suffix=".tmp.wav", dir=os.path.dirname(out_path)
            )
            os.close(fd)
            sf.write(temp_path, data, sr, subtype=out_subtype, format="WAV")

            result = verify_output(
                out_path=temp_path,
                expected_sr=sr,
                expected_ch=ch,
                expected_n=n_samples,
                expected_subtype=out_subtype,
                in_path=info.path,
                start_idx=start_idx,
                written_data=data,
                dtype=SUBTYPE_TO_DTYPE[out_subtype],
            )
            os.replace(temp_path, out_path)
            temp_path = None

            processed += 1
            if result.get("exact"):
                log(f"  ✓ {info.rel_path} -> {out_name} "
                    f"[{info.subtype}->{out_subtype}, exacto]")
            elif result.get("converted"):
                log(f"  ✓ {info.rel_path} -> {out_name} "
                    f"[{info.subtype}->{out_subtype}, conversión]")
            else:
                log(f"  ⚠ {info.rel_path} -> {out_name} "
                    f"[{info.subtype}->{out_subtype}, "
                    f"max_diff={result.get('max_diff')}]")
        except Exception as exc:
            skipped.append((info.rel_path, str(exc)))
            if temp_path is not None and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    # --- Resumen ---
    log("")
    log("=" * 60)
    log("RESUMEN")
    log(f"  Procesados       : {processed}")
    log(f"  Omitidos         : {len(skipped)}")
    for name, reason in skipped:
        log(f"    - {name}: {reason}")
    log(f"  Índices          : start={start_idx}, end={end_idx} "
        f"(n={n_samples})")
    log(f"  Duración         : {n_samples / sr:.6f}s @ {sr} Hz, {ch} canales")
    if args.dry_run:
        log("  DRY-RUN: no se escribió nada.")
    else:
        log(f"  Salida           : {out_dir}")
    log("=" * 60)

    return 0 if not skipped else 2


# =============================================================================
# Self-test (verificación ejecutable completa)
# =============================================================================
def run_self_test() -> int:
    """Genera señales de prueba en cada subtipo, ejecuta extracción y
    verifica roundtrip bit-a-bit contra el original.
    """
    import tempfile

    sr = 44100
    total_s = 4
    n_total = sr * total_s
    t = np.arange(n_total) / sr
    # Señal estéreo con contenido diverso (frecuencias, amplitudes)
    left = (0.7 * np.sin(2 * np.pi * 440 * t)
            + 0.1 * np.sin(2 * np.pi * 73 * t))
    right = (0.6 * np.cos(2 * np.pi * 660 * t)
             + 0.05 * np.cos(2 * np.pi * 37 * t))
    signal = np.clip(np.column_stack([left, right]), -1.0, 1.0).astype(np.float64)

    test_specs = [
        ("wav_pcm16",  "PCM_16", "WAV"),
        ("wav_pcm24",  "PCM_24", "WAV"),
        ("wav_pcm32",  "PCM_32", "WAV"),
        ("wav_float",  "FLOAT",  "WAV"),
        ("wav_double", "DOUBLE", "WAV"),
        ("flac_pcm16", "PCM_16", "FLAC"),
        ("flac_pcm24", "PCM_24", "FLAC"),
    ]

    results: list[tuple[str, bool, str]] = []

    with tempfile.TemporaryDirectory() as tmp:
        # MODIFICACIÓN: Poner los archivos en una subcarpeta para probar la recursividad
        in_dir = os.path.join(tmp, "in", "subfolder")
        out_dir = os.path.join(tmp, "out")
        os.makedirs(in_dir)

        created: list[tuple[str, str]] = []  # (in_name, subtype)
        for base, st, fmt in test_specs:
            name = f"{base}.{'flac' if fmt == 'FLAC' else 'wav'}"
            path = os.path.join(in_dir, name)
            try:
                sf.write(path, signal, sr, subtype=st, format=fmt)
                created.append((name, st))
            except Exception as exc:
                results.append((name, False, f"no se pudo crear: {exc}"))

        # Ejecutar extracción recursiva
        argv = [
            "--dir", os.path.join(tmp, "in"),
            "--start", "1",
            "--duration", "2",
            "--out-dir", out_dir,
            "--quiet",
        ]
        rc = main(argv)
        results.append(("run", rc == 0, f"rc={rc}"))

        start_idx = int(round(1.0 * sr))
        n_samples = int(round(2.0 * sr))

        for in_name, in_subtype in created:
            base = os.path.splitext(in_name)[0]
            out_name = f"{base}.wav"
            # MODIFICACIÓN: Buscar en la subcarpeta de salida
            out_path = os.path.join(out_dir, "subfolder", out_name)
            in_path = os.path.join(in_dir, in_name)

            if not os.path.exists(out_path):
                results.append((in_name, False, "salida no creada"))
                continue

            try:
                out_info = sf.info(out_path)
                errs = []
                if out_info.samplerate != sr:
                    errs.append(f"sr={out_info.samplerate}")
                if out_info.channels != 2:
                    errs.append(f"ch={out_info.channels}")
                if out_info.frames != n_samples:
                    errs.append(f"frames={out_info.frames}")
                if out_info.subtype != in_subtype:
                    errs.append(f"subtype={out_info.subtype}")

                dtype = SUBTYPE_TO_DTYPE[in_subtype]
                orig = read_segment(in_path, start_idx, n_samples, dtype)
                got = read_segment(out_path, 0, n_samples, dtype)
                if not np.array_equal(orig, got):
                    diff = float(np.abs(orig.astype(np.float64)
                                        - got.astype(np.float64)).max())
                    errs.append(f"max_diff={diff}")

                results.append((in_name, not errs,
                                "; ".join(errs) if errs else "exacto"))
            except Exception as exc:
                results.append((in_name, False, f"error: {exc}"))

    print("=" * 60)
    print(f"SELF-TEST {TOOL_NAME} v{TOOL_VERSION} (Recursivo)")
    print("=" * 60)
    all_ok = True
    for name, ok, msg in results:
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {name}: {msg}")
        if not ok:
            all_ok = False
    print("=" * 60)
    print("RESULTADO:", "TODO OK" if all_ok else "FALLOS DETECTADOS")
    return 0 if all_ok else 1


# =============================================================================
# Entry point
# =============================================================================
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=os.path.basename(sys.argv[0]),
        description=(
            f"{TOOL_NAME} v{TOOL_VERSION} — recorte de fragmentos por "
            f"índices exactos de muestra, sin procesamiento DSP."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--dir", help="Carpeta raíz con los WAV/FLAC a procesar.")
    p.add_argument("--mix", default=None,
                   help="Nombre o ruta relativa del Mix a usar como referencia "
                        "temporal (opcional).")
    p.add_argument("--start", type=float, default=DEFAULT_START_S,
                   help="Segundo de inicio del fragmento (s).")
    p.add_argument("--duration", type=float, default=DEFAULT_DURATION_S,
                   help="Duración del fragmento (s).")
    p.add_argument("--out-dir", default=None,
                   help="Carpeta de salida (default: <dir>/_30s_extracted).")
    p.add_argument("--suffix", default="",
                   help="Sufijo añadido al nombre base de cada fichero.")
    p.add_argument("--subtype", default=None, choices=FORCED_SUBTYPES,
                   help="Forzar subtipo de salida para todos los ficheros. "
                        "Si se omite, se preserva el subtipo de cada entrada.")
    p.add_argument("--exclude", action="append", default=[],
                   help="Nombre o ruta relativa a excluir del procesado (repetible).")
    p.add_argument("--overwrite", action="store_true",
                   help="Permitir sobrescribir ficheros existentes en --out-dir.")
    p.add_argument("--dry-run", action="store_true",
                   help="Calcula y muestra el plan sin escribir ficheros.")
    p.add_argument("--quiet", action="store_true",
                   help="Reduce la salida por consola.")
    p.add_argument("--self-test", action="store_true",
                   help="Ejecuta un test de integridad de roundtrip y sale.")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.dir:
        parser.error("--dir es obligatorio (o usa --self-test).")

    return run(args)


if __name__ == "__main__":
    sys.exit(main())
