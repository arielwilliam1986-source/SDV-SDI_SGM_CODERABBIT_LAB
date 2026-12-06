"""Máscaras reales por canal; las guías no se usan como audio de salida."""
import numpy as np

POWER = 1.8
EPS = 1e-10
MODELS = ("bs-roformer", "mel-band", "polarformer", "sub-roformer")
PROFILES = {"base-sola": (0., 0.), "denso-duro": (.25, .25),
            "voces-multiples": (.25, 1/3)}


def ratio(target, other):
    a = np.abs(target)**POWER
    b = np.abs(other)**POWER
    total = a + b
    valid = total > EPS
    return np.divide(a, total, out=np.full_like(total, .5), where=valid), valid


def consensus(pairs):
    total = count = None
    for target, other in pairs:
        mask, valid = ratio(target, other)
        if total is None:
            total = np.zeros_like(mask)
            count = np.zeros(mask.shape, dtype=np.uint8)
        total += np.where(valid, mask, 0)
        count += valid
    return np.divide(total, count, out=np.full_like(total, .5), where=count > 0), count > 0


def blend(base_removal, supports, weight):
    if not weight:
        return 1 - base_removal
    support, valid = consensus(supports)
    # Sin evidencia local de apoyo, la base conserva todo su peso.
    removal = base_removal + np.where(valid, weight * (support - base_removal), 0)
    return 1 - removal
