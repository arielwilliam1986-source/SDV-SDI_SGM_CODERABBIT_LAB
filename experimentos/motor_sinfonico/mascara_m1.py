"""Máscara vocal base M1: consenso de log-razones con evidencia local."""

import numpy as np

from mascaras import EPS, MODELS, POWER

LOG_FLOOR = 1e-10


def own_consensus(pairs):
    """Recibe cuatro pares espectrales (canal, frecuencia, trama)."""
    logits, votes = [], []
    for vocal, instrumental in pairs:
        if not (np.isfinite(vocal).all() and np.isfinite(instrumental).all()):
            raise ValueError("M1 recibió un espectro con NaN o infinito.")
        a = np.abs(vocal).astype(np.float64, copy=False)
        b = np.abs(instrumental).astype(np.float64, copy=False)
        votes.append(a**POWER + b**POWER > EPS)
        logits.append(np.log(a + LOG_FLOOR) - np.log(b + LOG_FLOOR))
    if len(logits) != len(MODELS):
        raise ValueError("M1 requiere las cuatro parejas de guías.")
    active = np.stack(votes)
    values = np.stack(logits)
    count = active.sum(axis=0)
    valid = count > 0

    # Los votos inválidos quedan después de las observaciones de la mediana.
    ranked = np.sort(np.where(active, values, np.inf), axis=0)
    last = np.maximum(count - 1, 0)
    lower = np.take_along_axis(ranked, (last // 2)[None], axis=0)[0]
    upper = np.take_along_axis(ranked, (count // 2)[None], axis=0)[0]
    median = np.where(valid, (lower + upper) * .5, 0.)
    weights = np.where(active, 1. / (1. + np.abs(values - median)), 0.)
    center = np.divide((weights * values).sum(axis=0), weights.sum(axis=0),
                       out=np.zeros_like(median), where=valid)
    raw = 1. / (1. + np.exp(-np.clip(POWER * center, -40., 40.)))
    return _smooth_frequency(raw, valid), valid


def _smooth_frequency(raw, valid):
    pad = ((0, 0), (1, 1), (0, 0))
    neighbors = np.pad(np.where(valid, raw, 0.), pad, mode="edge")
    evidence = np.pad(valid, pad, mode="edge")

    def triangular(padded):
        return .25 * padded[:, :-2] + .50 * padded[:, 1:-1] + .25 * padded[:, 2:]

    return np.clip(np.divide(triangular(neighbors), triangular(evidence),
                             out=np.full_like(raw, .5), where=valid), 0., 1.)
