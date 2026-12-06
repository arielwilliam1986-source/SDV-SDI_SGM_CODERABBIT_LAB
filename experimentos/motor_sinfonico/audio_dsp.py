"""DSP y diagnóstico estéreo adaptados de las pruebas del laboratorio (10eeb65)."""
from __future__ import annotations

import hashlib

import numpy as np
import soundfile as sf

RATE = 44100
BLOCK = 65536
REGIONS = 24
FLOAT_MAX = float(np.finfo(np.float32).max)
BITS = {"PCM_U8": 8, "PCM_S8": 8, "PCM_16": 16, "PCM_24": 24,
        "PCM_32": 32, "FLOAT": 32, "DOUBLE": 64}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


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
        if np.max(np.abs(block), initial=0.0) > FLOAT_MAX:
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
        if not np.isfinite(out).all() or np.any(np.abs(out) > FLOAT_MAX):
            raise ValueError("La salida no se puede representar en WAV Float32.")
        self.writer.write(out.astype(np.float32))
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


class Stats:
    def __init__(self):
        self.peak = np.zeros(2)
        self.energy = np.zeros(2)
        self.sum = np.zeros(2)
        self.rail = np.zeros(2, dtype=np.int64)

    def add(self, x, rails=(-1.0, 1.0), check_range=True):
        if not np.isfinite(x).all():
            raise ValueError('Audio con NaN o Inf.')
        if check_range and np.any(np.abs(x) > FLOAT_MAX):
            raise ValueError('Audio fuera del rango representable de Float32.')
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


def estimate(ref, guide, radius):
    """Lag positivo: la guía está retrasada respecto al Mix, en muestras."""
    guide = guide - guide.mean()
    width = len(guide)
    sums = np.r_[0., np.cumsum(ref)]
    squares = np.r_[0., np.cumsum(ref * ref)]
    total = sums[width:] - sums[:-width]
    variance = squares[width:] - squares[:-width] - total**2 / width
    den = np.sqrt(np.maximum(variance, 0) * np.dot(guide, guide))
    if not np.any(den > 1e-12):
        return {'estado': 'UNKNOWN', 'lag_muestras': None, 'correlacion': None,
                'margen_segundo': None, 'margen_lejano': None}
    fft = 1 << (len(ref) + width - 2).bit_length()
    dots = np.fft.irfft(np.fft.rfft(ref, fft) * np.fft.rfft(guide[::-1], fft), fft)
    scores = np.clip(np.divide(dots[width-1:len(ref)], den,
                              out=np.zeros_like(den), where=den > 1e-12), -1, 1)
    magnitude = np.abs(scores)
    idx = int(np.argmax(magnitude))
    distances = np.abs(np.arange(len(scores)) - idx)
    second = float(magnitude[idx] - magnitude[distances > 0].max(initial=0.))
    far = float(magnitude[idx] - magnitude[distances > 32].max(initial=0.))
    informative = magnitude[idx] >= .8 and second > 1e-6 and far >= .015 and 0 < idx < 2*radius
    return {'estado': 'INDICIO' if informative else 'UNKNOWN',
            'lag_muestras': radius - idx, 'correlacion': float(scores[idx]),
            'margen_segundo': second, 'margen_lejano': far}


def regions_for(frames, window, radius):
    span = frames - window - 2*radius
    if span < 0:
        return []
    count = min(REGIONS, 1 + span // window)
    if count == 1:
        return [radius + span // 2]
    return [radius + i * span // (count - 1) for i in range(count)]
