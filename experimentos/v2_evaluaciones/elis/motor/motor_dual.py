#!/usr/bin/env python3
# Código generado por CodeRabbit. Experimental, no validado perceptualmente.
"""Dos ramas especializadas que utilizan guías y máscaras del motor propio o fusión."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
import soundfile as sf
from motor_base import OLA, stft, read_span, own_mask, fusion_mask

VERSION = '0.2.0-experimental'


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def ordered_inputs(manifest, manifest_dir):
    if set(manifest) != {'mix', 'reverb', 'karaoke', 'apoyo_sdv', 'apoyo_sdi'}:
        raise ValueError('Manifiesto: claves esperadas mix, reverb, karaoke, apoyo_sdv y apoyo_sdi.')
    if not all(isinstance(manifest[key], list) and len(manifest[key]) == 2
               for key in ('reverb', 'karaoke', 'apoyo_sdv', 'apoyo_sdi')):
        raise ValueError('Se requieren exactamente dos modelos por familia o grupo de apoyo.')
    paths = [manifest['mix']]
    for key, fields in (('reverb', ('nombre', 'A', 'B', 'D')),
                        ('karaoke', ('nombre', 'C', 'D', 'E'))):
        for model in manifest[key]:
            if not isinstance(model, dict) or set(model) != set(fields) or not isinstance(model['nombre'], str) or not model['nombre']:
                raise ValueError(f'Modelo {key}: se requieren las claves {fields}.')
            paths.extend(model[c] for c in fields[1:])
    paths.extend(manifest['apoyo_sdv'])
    paths.extend(manifest['apoyo_sdi'])
    if not all(isinstance(x, str) and x for x in paths):
        raise ValueError('Todas las entradas deben ser rutas no vacías.')
    resolved = [(manifest_dir / path).resolve(strict=True) for path in paths]
    if len(set(resolved)) != 17 or not all(p.is_file() for p in resolved):
        raise ValueError('Se requieren 17 archivos distintos existentes.')
    return resolved


def inspect_inputs(paths):
    info = []
    for p in paths:
        meta = sf.info(str(p))
        if meta.channels != 2 or meta.frames <= 0 or meta.samplerate < 8000:
            raise ValueError(f'Entrada estéreo no válida: {p}')
        info.append({'path': str(p), 'sha256': digest(p), 'frames': meta.frames,
                     'samplerate': meta.samplerate, 'channels': meta.channels,
                     'subtype': meta.subtype})
    geometry = tuple(info[0][k] for k in ('frames', 'samplerate', 'channels'))
    if any(tuple(v[k] for k in ('frames', 'samplerate', 'channels')) != geometry for v in info[1:]):
        raise ValueError('Las entradas deben tener las mismas muestras, canales y frecuencia.')
    return info


def branch_masks(spectra, mask_fn, power, principal_weight):
    # Orden: Mix, dos grupos Reverb A/B/D, dos grupos Karaoke C/D/E,
    # dos instrumentales de apoyo SDV y dos vocales de apoyo SDI.
    x = spectra[0]
    rv_masks = []
    for j in (1, 4):
        a, b, d = spectra[j:j+3]
        i2 = a-d
        v = np.stack([x-b, x-i2])
        i = np.stack([b, i2])
        # Dos alternativas del mismo modelo, agrupadas con igual peso.
        rv_masks.append(np.mean([mask_fn(v[k:k+1], i[k:k+1], power)
                                 for k in range(2)], axis=0))
    rv = np.mean(rv_masks, axis=0)
    ki_masks = []
    for j in (7, 10):
        c, d, e = spectra[j:j+3]
        vocals = (e, c+d)
        # E y C+D son alternativas, nunca se suman entre sí.
        ki_masks.append(np.mean([1-mask_fn(z[None, ...], (x-z)[None, ...], power)
                                 for z in vocals], axis=0))
    ki = np.mean(ki_masks, axis=0)
    inst_guides = np.stack(spectra[13:15])
    vocal_guides = np.stack(spectra[15:17])
    support_v = mask_fn(x[None, ...]-inst_guides, inst_guides, power)
    support_i = 1-mask_fn(vocal_guides, x[None, ...]-vocal_guides, power)
    mv = principal_weight*rv + (1-principal_weight)*support_v
    mi = principal_weight*ki + (1-principal_weight)*support_i
    return mv, mi


def measure_and_residual(mix, sdv, sdi, residual):
    energies = np.zeros((4, 2))
    peaks = np.zeros((4, 2))
    maximum_closure = 0.0
    count = 0
    with sf.SoundFile(str(mix)) as f, sf.SoundFile(str(sdv)) as v, sf.SoundFile(str(sdi)) as i, sf.SoundFile(str(residual), 'x', samplerate=f.samplerate, channels=2, subtype='FLOAT', format='WAV') as r:
        while True:
            x = f.read(65536, dtype='float64', always_2d=True)
            if not len(x):
                break
            a = v.read(len(x), dtype='float64', always_2d=True)
            b = i.read(len(x), dtype='float64', always_2d=True)
            if a.shape != x.shape or b.shape != x.shape:
                raise RuntimeError('Geometría incorrecta de los resultados.')
            delta = x-a-b
            r.write(delta)
            for k, value in enumerate((x, a, b, delta)):
                energies[k] += (value*value).sum(axis=0)
                peaks[k] = np.maximum(peaks[k], np.max(np.abs(value), axis=0))
            count += len(x)
        if v.read(1).size or i.read(1).size:
            raise RuntimeError('Los resultados tienen muestras adicionales.')
    with sf.SoundFile(str(mix)) as f, sf.SoundFile(str(sdv)) as v, sf.SoundFile(str(sdi)) as i, sf.SoundFile(str(residual)) as r:
        while True:
            x = f.read(65536, dtype='float64', always_2d=True)
            if not len(x): break
            delta = x-v.read(len(x), dtype='float64', always_2d=True)-i.read(len(x), dtype='float64', always_2d=True)-r.read(len(x), dtype='float64', always_2d=True)
            maximum_closure = max(maximum_closure, float(np.max(np.abs(delta))))
    return {'frames': count, 'rms_por_canal': (np.sqrt(energies/count)).tolist(),
            'picos_por_canal': peaks.tolist(), 'orden': ['Mix', 'SDV', 'SDI', 'Residual'],
            'cierre_mix_menos_sdv_sdi_residual_max': maximum_closure,
            'nota': 'Residual de reconstrucción: no es una métrica de calidad de separación.'}


def run(engine, manifest_file, outdir, principal_weight=0.75, n_fft=4096, chunk_frames=32, power=1.8):
    if engine not in ('propio','fusion'):
        raise ValueError('Motor desconocido.')
    if n_fft not in (1024, 2048, 4096, 8192) or not 1 <= chunk_frames <= 128:
        raise ValueError('FFT o bloque fuera de rango.')
    if not math.isfinite(power) or not 0.1 <= power <= 4 or not math.isfinite(principal_weight) or not 0 <= principal_weight <= 1:
        raise ValueError('Parámetros no válidos.')
    manifest_file = Path(manifest_file).resolve(strict=True)
    raw = manifest_file.read_bytes()
    manifest = json.loads(raw)
    paths = ordered_inputs(manifest, manifest_file.parent)
    inputs = inspect_inputs(paths)
    outdir = Path(outdir).absolute()
    outdir.mkdir(mode=0o700, parents=False, exist_ok=False)
    hop = n_fft//4
    window = .5-.5*np.cos(2*np.pi*np.arange(n_fft)/n_fft)
    num = (n_fft//2 + inputs[0]['frames']-1)//hop+1
    mask_fn = own_mask if engine == 'propio' else fusion_mask
    with ExitStack() as stack:
        readers = [stack.enter_context(sf.SoundFile(str(p))) for p in paths]
        writers = [stack.enter_context(sf.SoundFile(str(outdir/name), 'x',
                    samplerate=inputs[0]['samplerate'], channels=2, subtype='FLOAT', format='WAV'))
                   for name in ('SDV.wav','SDI.wav')]
        olas = [OLA(w, inputs[0]['frames'], n_fft, hop, window) for w in writers]
        for first in range(0, num, chunk_frames):
            last = min(first+chunk_frames,num)
            start = first*hop-n_fft//2
            end = (last-1)*hop+n_fft-n_fft//2
            spectra = [stft(read_span(f,start,end),last-first,window,hop) for f in readers]
            mv, mi = branch_masks(spectra, mask_fn, power, principal_weight)
            olas[0].push(spectra[0]*mv)
            olas[1].push(spectra[0]*mi)
        for ola in olas: ola.flush()
    if any(digest(Path(m['path'])) != m['sha256'] for m in inputs):
        raise RuntimeError('Una entrada cambió durante el procesamiento.')
    metrics = measure_and_residual(paths[0],outdir/'SDV.wav',outdir/'SDI.wav',outdir/'residual.wav')
    report = {'_provenance':'Generated by CodeRabbit','engine':engine,'version':VERSION,
              'parameters':{'n_fft':n_fft,'hop':hop,'chunk_frames':chunk_frames,
              'power':power,'window':'Hann periódica','peso_familia_principal':principal_weight,
              'stereo':'máscara independiente por canal','salida':'WAV float32'},
              'manifest':manifest,'manifest_sha256':hashlib.sha256(raw).hexdigest(),
              'inputs':inputs,'outputs':{n:digest(outdir/n) for n in ('SDV.wav','SDI.wav','residual.wav')},
              'metrics':metrics,'runtime':{'python':platform.python_version(),'numpy':np.__version__,'soundfile':sf.__version__},
              'limitations':['La correlación no prueba alineación perfecta.','No existe referencia de fuentes aisladas verificadas.','La elección de pesos no está calibrada perceptualmente.']}
    (outdir/'procedencia.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    return report


def main():
    parser=argparse.ArgumentParser(description='Motor dual experimental. El directorio de salida debe ser nuevo.')
    parser.add_argument('motor',choices=('propio','fusion'))
    parser.add_argument('--manifiesto',required=True)
    parser.add_argument('--out',required=True)
    parser.add_argument('--peso-principal',type=float,default=.75)
    args=parser.parse_args()
    try:
        report=run(args.motor,args.manifiesto,args.out,principal_weight=args.peso_principal)
        print(json.dumps(report['metrics'],ensure_ascii=False,indent=2))
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print('ERROR:',exc,file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
