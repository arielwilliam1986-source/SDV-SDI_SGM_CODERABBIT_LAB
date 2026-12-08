"""Apoyos del esquema 2 sobre una STFT (canal, frecuencia, trama)."""
import numpy as np

from mascaras import ratio


POLICIES = ("estricta", "renormalizada")
VARIANTS = ("S", "M")


def representations(group, spectrum):
    if group == "reverb":
        return spectrum("reverb/B"), spectrum("reverb/A") - spectrum("reverb/D")
    return spectrum("karaoke/E"), spectrum("karaoke/C") + spectrum("karaoke/D")


def auxiliary_mask(mix, first, second, variant, policy):
    """Devuelve máscara de retirada, validez y conteos por bloque y canal."""
    if not all(np.isfinite(x).all() for x in (mix, first, second)):
        raise ValueError("Apoyo auxiliar o Mix con NaN o infinito.")
    with np.errstate(over="raise", invalid="raise"):
        q1, v1 = ratio(first, mix - first)
        q2, v2 = ratio(second, mix - second)
        both = v1 & v2
        allowed = both if policy == "estricta" else v1 | v2
        support = np.zeros(mix.shape, dtype=q1.dtype)
        if variant == "S":
            h = first[allowed].copy()
            first_valid = v1[allowed]
            both_valid = both[allowed]
            h[~first_valid] = second[allowed][~first_valid]
            h[both_valid] = (h[both_valid] + second[allowed][both_valid]) / 2
            support[allowed], valid_h = ratio(h, mix[allowed] - h)
            valid = allowed.copy()
            valid[allowed] = valid_h
        else:
            support[v1 & allowed] = q1[v1 & allowed]
            support[v2 & ~v1 & allowed] = q2[v2 & ~v1 & allowed]
            support[both] = (q1[both] + q2[both]) / 2
            valid = allowed

    counts = {name: mask.sum(axis=(1, 2)) for name, mask in
              (("primera", v1), ("segunda", v2), ("interseccion", both),
               ("apoyo", valid))}
    return support, valid, counts


def keep_with_support(removal, support, valid, weight):
    """Conserva la secuencia de blend y no opera sobre razones inválidas."""
    adjusted = removal.copy()
    adjusted[valid] += weight * (support[valid] - removal[valid])
    return 1 - adjusted


def coverage_report(counts, cells, variant):
    channels = {}
    for i, channel in enumerate(("L", "R")):
        metrics = {name: {"celdas": int(value[i]), "porcentaje": 100 * int(value[i]) / cells}
                   for name, value in counts.items()}
        if variant == "S":
            metrics["media_compleja_S"] = metrics["apoyo"]
        channels[channel] = {"N": cells, **metrics}
    return channels
