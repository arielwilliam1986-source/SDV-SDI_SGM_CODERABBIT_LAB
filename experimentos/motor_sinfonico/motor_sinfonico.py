#!/usr/bin/env python3
"""Motor experimental SDV/SDI para metal sinfónico."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np
import soundfile as sf

from audio_dsp import (BITS, BLOCK, RATE, OLA, Stats, estimate, read_block,
                       read_span, regions_for, scan, sha256, stft)
from mascara_m1 import own_consensus
from mascaras import EPS, MODELS, POWER, PROFILES, blend, consensus

VERSION = "0.1.0"
RESULTS_DIR = "RESULTADOS_CODERABBIT_M0_M1"
SUPPORT_ROLES = {
    "reverb": {"A": "restored", "B": "instrumental", "D": "no-reverb-vocal"},
    "karaoke": {"C": "vocals-back", "E": "vocals-full", "D": "vocals-lead"},
}
MASK_SUPPORTS = {"reverb": "B", "karaoke": "E"}
FFT, HOP, CHUNK = 4096, 1024, 32
FORMATS = {"WAV": set(BITS) - {"PCM_S8"}, "FLAC": {"PCM_S8", "PCM_16", "PCM_24"}}
FORMATS.update({fmt: FORMATS["WAV"] for fmt in ("WAVEX", "RF64")})


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def add_entry(root, entries, role, spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("archivo"), str) or not spec["archivo"]:
        raise ValueError(f"{role}: indique archivo relativo a la carpeta maestra.")
    relative = Path(spec["archivo"])
    if relative.is_absolute():
        raise ValueError(f"{role}: se requiere una ruta relativa.")
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"{role}: la entrada debe ser un archivo de la carpeta maestra.")
    if any(path == item[0] for item in entries.values()):
        raise ValueError(f"{role}: un archivo ocupa más de un rol ({relative}).")
    info = sf.info(str(path))
    if info.subtype not in FORMATS.get(info.format, set()):
        raise ValueError(f"{role}: se requiere WAV PCM/IEEE Float o FLAC sin pérdida real.")
    if info.samplerate != RATE or info.channels != 2 or info.frames <= 0:
        raise ValueError(f"{role}: se requiere audio no vacío, estéreo a 44.100 Hz.")
    model = spec.get("modelo")
    service = spec.get("servicio")
    version = spec.get("version")
    prep = spec.get("transformaciones_previas")
    if role != "mix" and not all(isinstance(v, str) and v.strip() for v in (model, service)):
        raise ValueError(f"{role}: indique modelo y servicio.")
    if version is not None and not isinstance(version, str):
        raise ValueError(f"{role}: versión debe ser texto o null.")
    if prep is not None and (not isinstance(prep, list) or any(not isinstance(x, str) for x in prep)):
        raise ValueError(f"{role}: transformaciones_previas debe ser una lista de textos o null.")
    entries[role] = path, {
        "archivo": str(relative), "sha256": sha256(path), "hz": info.samplerate,
        "muestras": info.frames, "canales": info.channels, "formato": info.format,
        "codificacion": info.subtype, "bits": BITS[info.subtype], "modelo": model,
        "version": version, "servicio": service, "transformaciones_previas": prep,
        "modo": "extract-vocals-first" if role.startswith(("reverb/", "karaoke/")) else None,
    }


def inventory(root, manifest):
    raw = manifest.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, dict) or type(data.get("esquema")) is not int or data["esquema"] not in (1, 2):
        raise ValueError("Se requiere un manifiesto de esquema 1 o 2.")
    entries = {}
    add_entry(root, entries, "mix", data.get("mix"))
    pairs = data.get("base")
    if not isinstance(pairs, dict) or set(pairs) != set(MODELS):
        raise ValueError("La base debe incluir BS-Roformer, Mel-Band, PolarFormer y Sub Roformer.")
    for model in MODELS:
        pair = pairs[model]
        if not isinstance(pair, dict) or (data["esquema"] == 2 and set(pair) != {"vocal", "instrumental"}):
            raise ValueError(f"{model}: se requiere un par de guías.")
        for stem in ("vocal", "instrumental"):
            add_entry(root, entries, f"{model}/{stem}", pair.get(stem))
    for group, roles in SUPPORT_ROLES.items():
        if data["esquema"] == 2:
            supports = data.get(group)
            if not isinstance(supports, dict) or set(supports) != set(roles):
                raise ValueError(f"{group}: se requieren exactamente los roles {', '.join(roles)}.")
            for letter, component in roles.items():
                spec = supports[letter]
                role = f"{group}/{letter}"
                add_support(root, entries, role, spec)
                entries[role][1].update(componente=component,
                                        uso="mascara_auxiliar" if letter == MASK_SUPPORTS[group]
                                        else "referencia")
        else:
            supports = data.get(group, [])
            if not isinstance(supports, list) or len(supports) > 2:
                raise ValueError(f"{group}: se admiten hasta dos guías de apoyo.")
            for idx, support in enumerate(supports, 1):
                add_support(root, entries, f"{group}/{idx}", support)
    frames = entries["mix"][1]["muestras"]
    if any(meta["muestras"] != frames for _, meta in entries.values()):
        raise ValueError("Todas las guías deben tener el mismo número de muestras que el Mix.")
    for path, meta in entries.values():
        meta["senal"] = scan(path, meta)
    return entries, frames, hashlib.sha256(raw).hexdigest()


def add_support(root, entries, role, spec):
    if not isinstance(spec, dict) or spec.get("modo") != "extract-vocals-first":
        raise ValueError(f"{role}: declare modo extract-vocals-first.")
    add_entry(root, entries, role, spec)


def processing_entries(entries):
    """Selecciona señales de proceso; las referencias quedan en el inventario."""
    return {role: entry for role, entry in entries.items() if entry[1].get("uso") != "referencia"}


def output_directory(root, output, entries, manifest, evidence):
    reserved = root / RESULTS_DIR
    requested = reserved if output is None else root / output
    destination = requested.resolve()
    if reserved.resolve() != reserved or not destination.is_relative_to(reserved):
        raise ValueError(f"La salida debe estar dentro de {reserved}, sin redirigir esa carpeta.")
    sources = [path for path, _ in entries.values()] + [manifest.resolve(), evidence.resolve()]
    if any(path.is_relative_to(reserved) for path in sources):
        raise ValueError("La carpeta de resultados no puede contener las entradas de la corrida.")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def duplicates(entries):
    matches = {}
    for role, (_, meta) in entries.items():
        matches.setdefault(meta["sha256"], []).append(role)
    return [roles for roles in matches.values() if len(roles) > 1]


def alignment_template(entries, frames):
    return {"mix_sha256": entries["mix"][1]["sha256"], "muestras": frames, "hz": RATE,
            "metodo": "", "referencia": "", "guias": {
                role: {"sha256": meta["sha256"], "desplazamiento_L_R": [None, None]}
                for role, (_, meta) in entries.items() if role != "mix"}}


def diagnostics(entries, frames):
    radius = min(2048, frames // 8)
    window = min(16384, frames - 2 * radius)
    starts = regions_for(frames, window, radius) if window >= 256 and radius else []
    observations = {}
    with sf.SoundFile(str(entries["mix"][0])) as mix:
        for role, (path, _) in entries.items():
            if role == "mix":
                continue
            observations[role] = []
            with sf.SoundFile(str(path)) as guide:
                for start in starts:
                    mix.seek(start - radius)
                    guide.seek(start)
                    ref = read_block(mix, window + 2 * radius)
                    audio = read_block(guide, window)
                    observations[role].append({
                        "inicio": start, "fin_exclusivo": start + window,
                        **{name: estimate(ref[:, c], audio[:, c], radius)
                           for c, name in enumerate(("L", "R"))}})
    return observations


def verify_alignment(template, evidence, observations):
    if (not isinstance(evidence, dict) or any(evidence.get(k) != template[k]
            for k in ("mix_sha256", "muestras", "hz")) or not all(
            isinstance(evidence.get(k), str) and evidence[k].strip() for k in ("metodo", "referencia"))):
        raise ValueError("Se requiere evidencia externa de alineación del Mix exacto.")
    guides = evidence.get("guias")
    if not isinstance(guides, dict) or guides.keys() != template["guias"].keys():
        raise ValueError("La evidencia debe cubrir todas las guías del manifiesto.")
    for role, expected in template["guias"].items():
        item = guides[role]
        if not isinstance(item, dict) or item.get("sha256") != expected["sha256"]:
            raise ValueError(f"{role}: la evidencia no corresponde a esta guía (SHA-256).")
        offsets = item.get("desplazamiento_L_R")
        if (not isinstance(offsets, list) or len(offsets) != 2 or
                any(type(x) is not int or x != 0 for x in offsets)):
            raise ValueError(f"{role}: alineación desconocida o desplazamiento distinto de cero.")
        for region in observations[role]:
            for channel in ("L", "R"):
                finding = region[channel]
                if finding["estado"] == "INDICIO" and (
                        finding["lag_muestras"] != 0 or finding["correlacion"] < 0):
                    raise ValueError(f"{role}: indicio de retardo o polaridad opuesta en "
                                     f"{channel}, muestra {region['inicio']}. Revise la evidencia.")


def assert_unchanged(entries, manifest, manifest_hash, evidence_path=None, evidence_hash=None):
    if sha256(manifest) != manifest_hash or (
            evidence_path is not None and sha256(evidence_path) != evidence_hash):
        raise ValueError("El manifiesto o su evidencia cambió durante el proceso.")
    for role, (path, meta) in entries.items():
        if sha256(path) != meta["sha256"]:
            raise ValueError(f"{role}: la entrada cambió durante el proceso.")


def render(out, entries, frames, weights, chunk=CHUNK, *, estimator=consensus):
    window = .5 - .5 * np.cos(2 * np.pi * np.arange(FFT) / FFT)
    n_frames = (FFT // 2 + frames - 1) // HOP + 1
    with ExitStack() as stack:
        readers = {role: stack.enter_context(sf.SoundFile(str(path)))
                   for role, (path, _) in processing_entries(entries).items()
                   if not (role.startswith("reverb/") and not weights[0])
                   and not (role.startswith("karaoke/") and not weights[1])}
        synthesis = []
        for name in ("SDV", "SDI"):
            writer = stack.enter_context(sf.SoundFile(
                str(out / f"{name}.pendiente"), "x", RATE, 2, subtype="FLOAT", format="WAV"))
            synthesis.append(OLA(writer, frames, FFT, HOP, window))
        for first in range(0, n_frames, chunk):
            last = min(first + chunk, n_frames)
            start, end = first * HOP - FFT // 2, (last - 1) * HOP + FFT // 2

            def spectrum(role):
                return stft(read_span(readers[role], start, end), last - first, window, HOP)

            mix = spectrum("mix")
            base, _ = estimator((spectrum(f"{m}/vocal"), spectrum(f"{m}/instrumental")) for m in MODELS)
            for idx, (group, removal) in enumerate((("reverb", 1-base), ("karaoke", base))):
                guides = (spectrum(role) for role in readers if role.startswith(group + "/"))
                keep = blend(removal, ((guide, mix-guide) for guide in guides), weights[idx])
                synthesis[idx].push(mix * keep)
        for ola in synthesis:
            ola.flush()


def measure(out, mix_path, frames, output_names):
    names = ("SDV", "SDI")
    paths = [out / f"{name}.pendiente" for name in names]
    for path in paths:
        info = sf.info(str(path))
        if (info.format, info.subtype, info.samplerate, info.channels, info.frames) != (
                "WAV", "FLOAT", RATE, 2, frames):
            raise ValueError("Geometría o codificación de salida incorrecta.")
    stats = {name: Stats() for name in ("mix", *names, "residual")}
    sample_hash = {name: hashlib.sha256() for name in names}
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(path))) for path in (mix_path, *paths)]
        for start in range(0, frames, BLOCK):
            x, v, i = [read_block(reader, min(BLOCK, frames - start)) for reader in readers]
            for name, signal in zip(names, (v, i), strict=True):
                sample_hash[name].update(signal.astype("<f4").tobytes(order="C"))
            for name, signal in zip(stats, (x, v, i, x-v-i), strict=True):
                stats[name].add(signal, check_range=(name != "residual"))
        if any(reader.read(1).size for reader in readers):
            raise ValueError("Se encontraron muestras adicionales durante la verificación.")
    energy, resid = stats["mix"].energy, stats["residual"].energy
    report = {name: stat.report(frames) for name, stat in stats.items()}
    report["snr_reconstruccion_dB_L_R"] = [
        10 * math.log10(e/r) if e > 0 and r > 0 else None for e, r in zip(energy, resid, strict=True)]
    report["reconstruccion_exacta_L_R"] = (resid == 0).tolist()
    report["ajuste_ganancia"] = "ninguno"
    return report, {name: {"archivo": output_names[name], "sha256": sha256(path),
                            "sha256_muestras_f32le": sample_hash[name].hexdigest(),
                            "bits": 32, "codificacion": "FLOAT", "formato": "WAV"}
                    for name, path in zip(names, paths, strict=True)}


def run(root, manifest, evidence_path, profile, weights, *, estimator="M0", output=None):
    estimate_base = {"M0": consensus, "M1": own_consensus}[estimator]
    entries, frames, manifest_hash = inventory(root, manifest)
    # El título procede del nombre declarado del Mix, no de las guías.
    title = Path(entries["mix"][1]["archivo"]).stem
    output_names = {name: f"{title} ({name}).wav" for name in ("SDV", "SDI")}
    for group, weight in zip(("reverb", "karaoke"), weights, strict=True):
        if weight and not any(key.startswith(group + "/") for key in entries):
            raise ValueError(f"La configuración seleccionada requiere apoyo de {group}.")
    raw = evidence_path.read_bytes()
    evidence, evidence_hash = json.loads(raw), hashlib.sha256(raw).hexdigest()
    active = processing_entries(entries)
    observations = diagnostics(active, frames)
    verify_alignment(alignment_template(active, frames), evidence, observations)
    assert_unchanged(entries, manifest, manifest_hash, evidence_path, evidence_hash)
    destination = output_directory(root, output, entries, manifest, evidence_path)
    out = Path(tempfile.mkdtemp(prefix=f"{estimator}_{profile}_", dir=destination))
    try:
        render(out, entries, frames, weights, estimator=estimate_base)
        metrics, outputs = measure(out, entries["mix"][0], frames, output_names)
        assert_unchanged(entries, manifest, manifest_hash, evidence_path, evidence_hash)
        report = {
            "motor": VERSION, "fecha_utc": datetime.now(timezone.utc).isoformat(), "perfil": profile,
            "estado": "candidatas_para_escucha", "muestras": frames, "hz": RATE, "canales": 2,
            "parametros": {"fft": FFT, "salto": HOP, "bloque_tramas": CHUNK,
                           "ventana": "Hann periódica", "exponente": POWER, "umbral": EPS,
                           "peso_reverb_sdv": weights[0], "peso_karaoke_sdi": weights[1]},
            "precision": "acumulación Float64; una conversión final a WAV IEEE Float32",
            "numpy": np.__version__, "soundfile": sf.__version__,
            "libsndfile": sf.__libsndfile_version__, "python": sys.version.split()[0],
            "manifiesto_sha256": manifest_hash, "evidencia_sha256": evidence_hash,
            "verificaciones": {"entradas_sha256_sin_cambios": True,
                               "salidas_geometria_formato_y_finitud": True,
                               "alineacion": "evidencia externa cotejada; correlaciones indicativas"},
            "evidencia": evidence, "observaciones_alineacion": observations,
            "entradas": {k: m for k, (_, m) in entries.items()},
            "archivos_con_hash_identico": duplicates(entries), "salidas": outputs,
            "metricas_por_canal": metrics,
        }
        report["estimador_base"] = estimator
        report["directorio_salida"] = str(out)
        for name in outputs:
            (out / f"{name}.pendiente").rename(out / output_names[name])
        with (out / "procedencia.json").open("x", encoding="utf-8") as handle:
            handle.write(json_text(report))
    except BaseException:
        # Solo se limpian nombres propios en una carpeta recién creada.
        for name in ("SDV.pendiente", "SDI.pendiente", *output_names.values(), "procedencia.json"):
            (out / name).unlink(missing_ok=True)
        if not any(out.iterdir()):
            out.rmdir()
        raise
    return out


def weight(text):
    result = float(text)
    if not 0 <= result <= 1:
        raise argparse.ArgumentTypeError("el peso debe estar entre 0 y 1")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carpeta", required=True, type=Path, help="Carpeta maestra del proyecto.")
    parser.add_argument("--manifiesto", required=True, type=Path, help="JSON de entradas.")
    commands = parser.add_subparsers(dest="accion", required=True)
    commands.add_parser("diagnosticar", help="Emite JSON de diagnóstico y plantilla de evidencia.")
    execute = commands.add_parser("ejecutar", help="Genera SDV, SDI y el informe en una subcarpeta nueva.")
    execute.add_argument("--perfil", choices=PROFILES, required=True)
    execute.add_argument("--evidencia", type=Path, required=True)
    execute.add_argument("--estimador-base", choices=("M0", "M1"), default="M0",
                         help="Estimador principal (predeterminado: M0).")
    execute.add_argument("--salida", type=Path,
                         help=f"Ruta dentro de {RESULTS_DIR}, relativa a --carpeta o absoluta.")
    execute.add_argument("--peso-reverb", type=weight)
    execute.add_argument("--peso-karaoke", type=weight)
    args = parser.parse_args(argv)
    try:
        root = args.carpeta.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("La carpeta maestra debe ser un directorio.")
        manifest = args.manifiesto.resolve(strict=True)
        if args.accion == "diagnosticar":
            entries, frames, manifest_hash = inventory(root, manifest)
            active = processing_entries(entries)
            observations = diagnostics(active, frames)
            assert_unchanged(entries, manifest, manifest_hash)
            print(json_text({
                "estado_alineacion": "UNKNOWN", "manifiesto_sha256": manifest_hash,
                "entradas": {k: m for k, (_, m) in entries.items()},
                "plantilla_evidencia_externa": alignment_template(active, frames),
                "observaciones": observations, "hashes_identicos": duplicates(entries),
            }), end="")
        else:
            weights = tuple(original if override is None else override
                            for original, override in zip(PROFILES[args.perfil],
                                (args.peso_reverb, args.peso_karaoke), strict=True))
            print(run(root, manifest, args.evidencia.resolve(strict=True), args.perfil, weights,
                      estimator=args.estimador_base, output=args.salida))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
