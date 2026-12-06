#!/usr/bin/env python3
# Código generado por CodeRabbit. Candidatas experimentales para escucha.
"""Finalización diferencial de las salidas de los motores duales publicados."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import soundfile as sf

import motor_dual as base

VERSION = '2.0.0-experimental'
RATE = 44100
BLOCK = 65536
LAG = 2048
WINDOW = 16384
CONVENTIONS = {'menos-res': -1, 'sin-res': 0, 'mas-res': 1}
BITS = {'PCM_U8': 8, 'PCM_16': 16, 'PCM_24': 24, 'PCM_32': 32,
        'FLOAT': 32, 'DOUBLE': 64}
WAVE = {'WAV', 'WAVEX', 'RF64'}


class Stats:
    def __init__(self):
        self.peak = np.zeros(2)
        self.energy = np.zeros(2)
        self.sum = np.zeros(2)
        self.rail = np.zeros(2, dtype=np.int64)

    def add(self, x, rails=(-1.0, 1.0)):
        if not np.isfinite(x).all():
            raise ValueError('Audio con NaN o Inf.')
        self.peak = np.maximum(self.peak, np.max(np.abs(x), axis=0))
        self.energy += np.sum(x*x, axis=0)
        self.sum += np.sum(x, axis=0)
        self.rail += np.count_nonzero((x <= rails[0]) | (x >= rails[1]), axis=0)

    def report(self, frames):
        rms = np.sqrt(self.energy/frames)
        return {'rms_L_R': rms.tolist(), 'pico_L_R': self.peak.tolist(),
                'energia_L_R': self.energy.tolist(), 'dc_media_L_R': (self.sum/frames).tolist(),
                'silencio_L_R': (self.peak == 0).tolist(),
                'baja_energia_L_R': (rms < 1e-6).tolist(),
                'dc_supera_0_001_L_R': (np.abs(self.sum/frames) >= .001).tolist(),
                'muestras_en_o_fuera_del_limite_nominal_L_R': self.rail.tolist()}


def metadata(path):
    info = sf.info(str(path))
    if not ((info.format in WAVE and info.subtype in BITS) or
            (info.format == 'FLAC' and info.subtype in {'PCM_S8', 'PCM_16', 'PCM_24'})):
        raise ValueError(f'Se requiere WAV PCM/IEEE Float o FLAC real: {path.name}')
    if info.samplerate != RATE or info.channels != 2 or info.frames <= 0:
        raise ValueError(f'Se requiere audio estéreo no vacío a 44.100 Hz: {path.name}')
    bits = 8 if info.subtype == 'PCM_S8' else BITS[info.subtype]
    return {'ruta': str(path), 'formato': info.format, 'codificacion': info.subtype,
            'bits': bits, 'muestras': info.frames, 'hz': info.samplerate, 'canales': info.channels,
            'sha256': base.digest(path)}


def read_block(reader, count):
    data = reader.read(count, dtype='float64', always_2d=True)
    if data.shape != (count, 2):
        raise ValueError('Audio truncado o de longitud incompatible.')
    return data


def scan(path, meta):
    stats = Stats()
    rails = (-1., 1.)
    if meta['codificacion'].startswith('PCM'):
        rails = (-1., 1. - 2.**(1-meta['bits']))
    with sf.SoundFile(str(path)) as reader:
        for start in range(0, meta['muestras'], BLOCK):
            stats.add(read_block(reader, min(BLOCK, meta['muestras']-start)), rails)
        if reader.read(1).size:
            raise ValueError(f'Muestras adicionales: {path.name}')
    return stats.report(meta['muestras'])


def lag_estimate(ref, sample):
    """Retardo de la guía si hay un pico de correlación claro; None si es ambiguo."""
    sample = sample - sample.mean()
    cumulative = np.r_[0., np.cumsum(ref)]
    squares = np.r_[0., np.cumsum(ref*ref)]
    sums = cumulative[WINDOW:] - cumulative[:-WINDOW]
    variance = squares[WINDOW:] - squares[:-WINDOW] - sums*sums/WINDOW
    den = np.sqrt(np.maximum(variance, 0.) * np.dot(sample, sample))
    nfft = 1 << (len(ref)+WINDOW-2).bit_length()
    dot = np.fft.irfft(np.fft.rfft(ref, nfft)*np.fft.rfft(sample[::-1], nfft), nfft)
    score = np.divide(np.abs(dot[WINDOW-1:len(ref)]), den, out=np.zeros_like(den), where=den > 1e-12)
    best = int(np.argmax(score))
    far = score[np.abs(np.arange(len(score))-best) > 32]
    if score[best] < .8 or score[best] - far.max() < .015:
        return None
    if best != LAG and score[best] - score[LAG] <= 1e-6:
        return None
    return LAG - best


def alignment_starts(frames):
    """Conserva inicio, centro y fin; añade ventanas sin solapar la guía."""
    span = frames - WINDOW - 2*LAG
    if span < 2*WINDOW:
        return []
    # Impar para conservar el centro. Máximo fijo, aun en pistas largas.
    count = min(23, 2*(span // (2*WINDOW)) + 1)
    return [LAG + i*span//(count-1) for i in range(count)]


def alignment_diagnostic(paths, frames):
    starts = alignment_starts(frames)
    result = {}
    with sf.SoundFile(str(paths[0])) as mix:
        for path in paths[1:]:
            lags = [[], []]
            with sf.SoundFile(str(path)) as guide:
                for pos in starts:
                    mix.seek(pos-LAG)
                    ref = read_block(mix, WINDOW+2*LAG)
                    guide.seek(pos)
                    window = read_block(guide, WINDOW)
                    for c in range(2):
                        lags[c].append(lag_estimate(ref[:, c], window[:, c]))
            result[str(path)] = lags
    return result


def inventory(manifest_path):
    manifest_path = Path(manifest_path).resolve(strict=True)
    raw = manifest_path.read_bytes()
    paths = base.ordered_inputs(json.loads(raw), manifest_path.parent)
    entries = [metadata(path) for path in paths]
    frames = entries[0]['muestras']
    if any(m['muestras'] != frames for m in entries):
        raise ValueError('Todas las guías deben tener el mismo número exacto de muestras del Mix.')
    for path, entry in zip(paths, entries):
        entry['senal'] = scan(path, entry)
    lags = alignment_diagnostic(paths, frames)
    for entry in entries[1:]:
        entry['retardos_indicativos_L_R'] = lags[entry['ruta']]
        entry['inicios_ventanas_indicativas'] = alignment_starts(frames)
    sample = {'mix_sha256': entries[0]['sha256'], 'muestras': frames,
              'metodo': '', 'referencia': '',
              'guias': [{'sha256': item['sha256'], 'desplazamiento_L_R': [None, None]}
                         for item in entries[1:]]}
    return paths, entries, sample, hashlib.sha256(raw).hexdigest()


def verify_alignment(evidence, sample, entries):
    if (not isinstance(evidence, dict) or evidence.get('mix_sha256') != sample['mix_sha256'] or
            evidence.get('muestras') != sample['muestras'] or
            not all(isinstance(evidence.get(k), str) and evidence[k].strip()
                    for k in ('metodo', 'referencia'))):
        raise ValueError('Se requiere evidencia de alineación para este Mix y número de muestras.')
    guides = evidence.get('guias')
    if not isinstance(guides, list) or len(guides) != len(sample['guias']):
        raise ValueError('La evidencia debe cubrir las 16 guías en orden de manifiesto.')
    for entry, item in zip(entries[1:], guides):
        if not isinstance(item, dict) or item.get('sha256') != entry['sha256']:
            raise ValueError(f'La evidencia no corresponde a {entry["ruta"]}.')
        offsets = item.get('desplazamiento_L_R')
        if (not isinstance(offsets, list) or len(offsets) != 2 or
                any(type(d) is not int or d != 0 for d in offsets)):
            raise ValueError(f'Alineación sin verificar o con retardo: {entry["ruta"]}.')
        for lags in entry['retardos_indicativos_L_R']:
            nonzero = [lag for lag in lags if lag is not None and lag != 0]
            if any(nonzero.count(lag) >= 2 for lag in set(nonzero)):
                raise ValueError(f'La correlación contradice la evidencia de alineación: {entry["ruta"]} ({lags}).')


def render_finals(out, sources, frames, sign):
    outputs = ['SDV_F.wav', 'SDI_F.wav', 'SDI_F_dos_stems.wav']
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(path))) for path in sources]
        writers = [stack.enter_context(sf.SoundFile(str(out/name), 'x', samplerate=RATE,
                                       channels=2, format='WAV', subtype='DOUBLE')) for name in outputs]
        for start in range(0, frames, BLOCK):
            mix, instrumental, residual = [read_block(f, min(BLOCK, frames-start)) for f in readers]
            vocal = mix - instrumental + sign*residual
            pair = mix - vocal
            for writer, audio in zip(writers, (vocal, pair-residual, pair)):
                if not np.isfinite(audio).all():
                    raise ValueError('La operación produjo valores no finitos.')
                writer.write(audio)
    return outputs


def measure_finals(out, mix_path, base_sdi, residual_path, outputs, frames, sign):
    paths = [out/name for name in outputs]
    files = [metadata(path) for path in paths]
    if any(m['muestras'] != frames or m['codificacion'] != 'DOUBLE' for m in files):
        raise ValueError('Incompatibilidad de formato o longitud tras exportar.')
    stats = {k: Stats() for k in ('mix', 'con_res_original', 'dos_stems')}
    outputs_stats = [Stats() for _ in files]
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(path))) for path in
                   [mix_path, base_sdi, residual_path, *paths]]
        for start in range(0, frames, BLOCK):
            mix, instrumental, res, v, i, i_pair = [read_block(f, min(BLOCK, frames-start)) for f in readers]
            if not np.array_equal(v, mix - instrumental + sign*res):
                raise ValueError('SDV_F exportado no coincide con la fórmula elegida.')
            for accumulator, audio in zip(outputs_stats, (v, i, i_pair)):
                accumulator.add(audio)
            stats['mix'].add(mix)
            stats['con_res_original'].add(mix-v-i-res)
            stats['dos_stems'].add(mix-v-i_pair)
    metrics = {}
    for name in ('con_res_original', 'dos_stems'):
        error = stats[name]
        snr = [(10*(math.log10(m)-math.log10(e)) if m > 0 and e > 0 else None)
               for m, e in zip(stats['mix'].energy, error.energy)]
        metrics[name] = {'error_rms_L_R': np.sqrt(error.energy/frames).tolist(),
                         'error_max_L_R': error.peak.tolist(), 'energia_error_L_R': error.energy.tolist(),
                         'snr_L_R_db': snr,
                         'estado_snr_L_R': ['mix_silencioso' if m == 0 else 'error_cero' if e == 0 else 'medido'
                                             for m, e in zip(stats['mix'].energy, error.energy)]}
        limit = 1e-12 * np.maximum(1., stats['mix'].peak)
        if np.any(error.peak > limit):
            raise ValueError(f'El cierre exportado supera la tolerancia: {name}.')
    for name, meta, values in zip(outputs, files, outputs_stats):
        meta['ruta'] = name
        meta['senal'] = values.report(frames)
    return dict(zip(outputs, files)), metrics


def run(engine, manifest_path, evidence_path, outdir, vocal, weight=.75):
    paths, entries, sample, manifest_hash = inventory(manifest_path)
    evidence_raw = Path(evidence_path).read_bytes()
    evidence = json.loads(evidence_raw)
    verify_alignment(evidence, sample, entries)
    if base.digest(manifest_path) != manifest_hash:
        raise RuntimeError('Cambió el manifiesto durante la validación.')
    out = Path(outdir).absolute()
    out.mkdir(mode=0o700, exist_ok=False)
    inherited = base.run(engine, manifest_path, out/'base', principal_weight=weight)
    if ((inherited['manifest_sha256'] != manifest_hash) or
            [m['path'] for m in inherited['inputs']] != [str(p) for p in paths] or
            [m['sha256'] for m in inherited['inputs']] != [m['sha256'] for m in entries]):
        raise RuntimeError('Cambiaron datos de procedencia entre la validación y la separación.')
    return finalize(engine, vocal, out, paths[0], entries, out/'base', inherited,
                    inherited['manifest_sha256'],
                    {'modo': 'guias_validadas_con_evidencia_externa', 'evidencia': evidence,
                     'sha256': hashlib.sha256(evidence_raw).hexdigest(),
                     'nota': 'La correlación es parcial; la evidencia externa aporta la referencia exacta.'})


def verify_existing_base(engine, mix_path, source, provenance):
    mix = metadata(mix_path)
    n = mix['muestras']
    records = provenance.get('inputs') or [{}]
    outputs = provenance.get('outputs', {})
    names = ('SDV.wav', 'SDI.wav', 'residual.wav')
    if (provenance.get('version') != base.VERSION or provenance.get('engine') != engine or
            records[0].get('sha256') != mix['sha256'] or set(outputs) != set(names)):
        raise ValueError('La procedencia no corresponde al Mix o al motor base seleccionado.')
    files = [source/name for name in names]
    for path in files:
        entry = metadata(path)
        if (entry['muestras'] != n or entry['sha256'] != outputs[path.name] or
                entry['formato'] not in WAVE or entry['codificacion'] != 'FLOAT'):
            raise ValueError(f'Archivo de la corrida base incompatible o alterado: {path.name}')
    stats = Stats()
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(p))) for p in [mix_path, *files]]
        for start in range(0, n, BLOCK):
            x, v, i, r = [read_block(f, min(BLOCK, n-start)) for f in readers]
            if not all(np.isfinite(arr).all() for arr in (x, v, i, r)):
                raise ValueError('Audio con NaN o Inf en la corrida base.')
            if not np.array_equal((x-v-i).astype(np.float32), r):
                raise ValueError('El residual no es la diferencia de las salidas de la corrida base.')
            stats.add(x)
    mix['senal'] = stats.report(n)
    return mix


def reuse(engine, mix_path, source, outdir, vocal):
    mix_path = Path(mix_path).resolve(strict=True)
    source = Path(source).resolve(strict=True)
    provenance = json.loads((source/'procedencia.json').read_bytes())
    mix = verify_existing_base(engine, mix_path, source, provenance)
    out = Path(outdir).absolute()
    out.mkdir(mode=0o700, exist_ok=False)
    return finalize(engine, vocal, out, mix_path, [mix], source, provenance,
                    provenance.get('manifest_sha256'),
                    {'modo': 'salidas_sincronas_de_corrida_base',
                     'nota': 'Verificados el Mix y las salidas de la misma corrida. Guías originales no reevaluadas.'})


def finalize(engine, vocal, out, mix_path, entries, source, inherited, manifest_hash, alignment):
    sign = CONVENTIONS[vocal]
    residual = source/'residual.wav'
    base_sdi = source/'SDI.wav'
    frames = entries[0]['muestras']
    outputs = render_finals(out, [mix_path, base_sdi, residual], frames, sign)
    files, metrics = measure_finals(out, mix_path, base_sdi, residual, outputs, frames, sign)
    if (any(base.digest(Path(m['ruta'])) != m['sha256'] for m in entries) or
            any(base.digest(source/name) != digest for name, digest in inherited['outputs'].items())):
        raise RuntimeError('Cambió un archivo de entrada o de la corrida base.')
    linked = 'base/procedencia.json' if source == out/'base' else str(source/'procedencia.json')
    report = {'_provenance': 'Generated by CodeRabbit', 'version': VERSION, 'motor': engine,
              'fecha_utc': datetime.now(timezone.utc).isoformat(),
              'estado': 'validado_para_finalizacion',
              'alineacion': alignment, 'entradas': entries, 'procedencia_base': linked,
              'sha256_procedencia_base': base.digest(source/'procedencia.json'),
              'manifiesto_sha256': manifest_hash, 'variante_vocal': vocal, 'signo_res_vocal': sign,
              'precision': {'base': 'WAV float32 heredado', 'calculo_final': 'float64', 'final': 'WAV float64'},
              'transformaciones': ['Restas y sumas por canal'],
              'fuentes_codigo_sha256': {name: base.digest(Path(__file__).with_name(name))
                  for name in ('motor_dual_v2.py', 'motor_dual.py', 'motor_base.py')},
              'formulas': {'SDV_F.wav': 'Mix - SDI_base + signo * RES_base',
                           'SDI_F.wav': 'Mix - SDV_F - RES_base',
                           'SDI_F_dos_stems.wav': 'Mix - SDV_F'},
              'archivos': files, 'metricas': metrics}
    (out/'procedencia.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
                                       encoding='utf8')
    return report


def main(engine):
    parser = argparse.ArgumentParser(description=f'Motor {engine} dual v2: dos complementos para el SDV_F elegido.')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--manifiesto')
    source.add_argument('--corrida-base', help='Carpeta intacta producida por la versión publicada.')
    parser.add_argument('--mix', help='Mix exacto de --corrida-base.')
    parser.add_argument('--inventario', action='store_true', help='Emite una plantilla sin certificar y los indicios de retardo, sin generar audio.')
    parser.add_argument('--alineacion', help='JSON con evidencia externa de alineación exacta.')
    parser.add_argument('--out')
    parser.add_argument('--vocal', choices=CONVENTIONS)
    parser.add_argument('--peso-principal', type=float)
    args = parser.parse_args()
    if args.corrida_base:
        if not (args.mix and args.out and args.vocal) or (args.inventario or args.alineacion or
                                                          args.peso_principal is not None):
            parser.error('--corrida-base requiere --mix, --out y --vocal.')
    elif args.mix or (not args.inventario and not (args.alineacion and args.out and args.vocal)):
        parser.error('Para --manifiesto indica --alineacion, --out y --vocal, o usa --inventario.')
    weight = .75 if args.peso_principal is None else args.peso_principal
    if not math.isfinite(weight) or not 0 <= weight <= 1:
        parser.error('--peso-principal debe estar entre 0 y 1.')
    try:
        if args.inventario:
            _, entries, template, _ = inventory(args.manifiesto)
            print(f'Ventanas indicativas (muestras de inicio): {entries[1]["inicios_ventanas_indicativas"]}',
                  file=sys.stderr)
            for entry in entries[1:]:
                print(f'{entry["ruta"]}: {entry["retardos_indicativos_L_R"]}', file=sys.stderr)
            print(json.dumps(template, ensure_ascii=False, indent=2))
        else:
            if args.corrida_base:
                result = reuse(engine, args.mix, args.corrida_base, args.out, args.vocal)
            else:
                result = run(engine, args.manifiesto, args.alineacion, args.out, args.vocal, weight)
            print(json.dumps(result['metricas'], ensure_ascii=False, indent=2))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0
