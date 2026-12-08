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

from audio_dsp import (BITS, BLOCK, RATE, OLA, Stats, read_block, read_span, scan, sha256, stft)
from auxiliares import (POLICIES, VARIANTS, auxiliary_mask, coverage_report,
                        keep_with_support, representations)
from mascara_m1 import own_consensus
from mascaras import EPS, MODELS, POWER, PROFILES, blend, consensus

VERSION = "0.2.0"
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
                entries[role][1]["componente"] = component
            provenance = [entries[f"{group}/{letter}"][1] for letter in roles]
            for key in ("modelo", "servicio", "version"):
                if len({meta[key] for meta in provenance if meta[key] is not None}) > 1:
                    raise ValueError(f"{group}: las tres guías deben compartir {key}.")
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


def processing_entries(entries, variant):
    """Reserva la selección B/E para el control histórico del esquema 2."""
    return {role: entry for role, entry in entries.items()
            if variant != "historico" or "componente" not in entry[1]
            or MASK_SUPPORTS[role.split("/")[0]] == role.split("/")[1]}


def output_directory(root, output, entries, manifest):
    reserved = root / RESULTS_DIR
    requested = reserved if output is None else root / output
    destination = requested.resolve()
    if reserved.resolve() != reserved or not destination.is_relative_to(reserved):
        raise ValueError(f"La salida debe estar dentro de {reserved}, sin redirigir esa carpeta.")
    sources = [path for path, _ in entries.values()] + [manifest.resolve()]
    if any(path.is_relative_to(reserved) for path in sources):
        raise ValueError("La carpeta de resultados no puede contener las entradas de la corrida.")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def duplicates(entries):
    matches = {}
    for role, (_, meta) in entries.items():
        matches.setdefault(meta["sha256"], []).append(role)
    return [roles for roles in matches.values() if len(roles) > 1]


def assert_unchanged(entries, manifest, manifest_hash):
    if sha256(manifest) != manifest_hash:
        raise ValueError("El manifiesto cambió durante el proceso.")
    for role, (path, meta) in entries.items():
        if sha256(path) != meta["sha256"]:
            raise ValueError(f"{role}: la entrada cambió durante el proceso.")


def render(out, entries, frames, weights, chunk=CHUNK, *, estimator=consensus,
           variant="historico", policy=None):
    window = .5 - .5 * np.cos(2 * np.pi * np.arange(FFT) / FFT)
    n_frames = (FFT // 2 + frames - 1) // HOP + 1
    coverage = {}
    with ExitStack() as stack:
        readers = {role: stack.enter_context(sf.SoundFile(str(path)))
                   for role, (path, _) in processing_entries(entries, variant).items()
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
                weight = weights[idx]
                if not weight:
                    keep = 1 - removal
                elif variant == "historico":
                    guides = (spectrum(role) for role in readers if role.startswith(group + "/"))
                    keep = blend(removal, ((guide, mix-guide) for guide in guides), weight)
                else:
                    with np.errstate(over="raise", invalid="raise"):
                        first_guide, second_guide = representations(group, spectrum)
                    support, valid, counts = auxiliary_mask(
                        mix, first_guide, second_guide, variant, policy)
                    if group not in coverage:
                        coverage[group] = counts
                    else:
                        for name, values in counts.items():
                            coverage[group][name] += values
                    keep = keep_with_support(removal, support, valid, weight)
                synthesis[idx].push(mix * keep)
        for ola in synthesis:
            ola.flush()
    cells = (FFT // 2 + 1) * n_frames
    return {group: coverage_report(coverage[group], cells, variant)
            if group in coverage else {"estado": "NOT_EVALUABLE",
                                       "motivo": "peso_cero" if not weight else "control_historico"}
            for group, weight in zip(("reverb", "karaoke"), weights, strict=True)}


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


def run(root, manifest, profile, weights, *, estimator="M0", output=None,
        variant=None, policy=None):
    estimate_base = {"M0": consensus, "M1": own_consensus}[estimator]
    entries, frames, manifest_hash = inventory(root, manifest)
    schema = 2 if "reverb/B" in entries else 1
    variant = variant or ("S" if schema == 2 else "historico")
    if schema == 1 and variant != "historico":
        raise ValueError("Las variantes S y M requieren el esquema 2.")
    if variant == "historico":
        if policy is not None:
            raise ValueError("La política de cobertura solo se aplica a S o M.")
    else:
        policy = policy or "renormalizada"
    if variant not in ("historico", *VARIANTS) or (policy is not None and policy not in POLICIES):
        raise ValueError("Variante auxiliar o política desconocida.")
    active = processing_entries(entries, variant)
    for role, (_, meta) in entries.items():
        if role.startswith(("reverb/", "karaoke/")):
            index = 0 if role.startswith("reverb/") else 1
            meta["uso"] = ("referencia" if role not in active else
                           "mascara_auxiliar" if weights[index] else "peso_cero")

    # El título procede del nombre declarado del Mix, no de las guías.
    title = Path(entries["mix"][1]["archivo"]).stem
    output_names = {name: f"{title} ({name}).wav" for name in ("SDV", "SDI")}
    for group, weight in zip(("reverb", "karaoke"), weights, strict=True):
        if weight and not any(key.startswith(group + "/") for key in entries):
            raise ValueError(f"La configuración seleccionada requiere apoyo de {group}.")
    assert_unchanged(entries, manifest, manifest_hash)
    destination = output_directory(root, output, entries, manifest)
    out = Path(tempfile.mkdtemp(prefix=f"{estimator}_{profile}_", dir=destination))
    try:
        coverage = render(out, entries, frames, weights, estimator=estimate_base,
                          variant=variant, policy=policy)
        metrics, outputs = measure(out, entries["mix"][0], frames, output_names)
        assert_unchanged(entries, manifest, manifest_hash)
        report = {
            "motor": VERSION, "fecha_utc": datetime.now(timezone.utc).isoformat(), "perfil": profile,
            "estado": "candidatas_para_escucha", "muestras": frames, "hz": RATE, "canales": 2,
            "parametros": {"fft": FFT, "salto": HOP, "bloque_tramas": CHUNK,
                           "ventana": "Hann periódica", "exponente": POWER, "umbral": EPS,
                           "peso_reverb_sdv": weights[0], "peso_karaoke_sdi": weights[1]},
            "precision": "acumulación Float64; una conversión final a WAV IEEE Float32",
            "numpy": np.__version__, "soundfile": sf.__version__,
            "libsndfile": sf.__libsndfile_version__, "python": sys.version.split()[0],
            "manifiesto_sha256": manifest_hash, "esquema_entradas": schema,
            "variante_auxiliar": variant, "politica_cobertura": policy,
            "cobertura_auxiliar": coverage,
            "verificaciones": {"entradas_sha256_sin_cambios": True,
                               "salidas_geometria_formato_y_finitud": True},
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
    commands.add_parser("diagnosticar", help="Emite un inventario de integridad sin generar salidas.")
    execute = commands.add_parser("ejecutar", help="Genera SDV, SDI y el informe en una subcarpeta nueva.")
    execute.add_argument("--perfil", choices=PROFILES, required=True)
    execute.add_argument("--variante-auxiliar", choices=(*VARIANTS, "historico"))
    execute.add_argument("--politica-cobertura", choices=POLICIES)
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
            entries, _, manifest_hash = inventory(root, manifest)
            assert_unchanged(entries, manifest, manifest_hash)
            print(json_text({
                "manifiesto_sha256": manifest_hash,
                "entradas": {k: m for k, (_, m) in entries.items()},
                "hashes_identicos": duplicates(entries),
            }), end="")
        else:
            weights = tuple(original if override is None else override
                            for original, override in zip(PROFILES[args.perfil],
                                (args.peso_reverb, args.peso_karaoke), strict=True))
            print(run(root, manifest, args.perfil, weights, estimator=args.estimador_base,
                      output=args.salida, variant=args.variante_auxiliar,
                      policy=args.politica_cobertura))
    except (ValueError, OSError, RuntimeError, FloatingPointError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
