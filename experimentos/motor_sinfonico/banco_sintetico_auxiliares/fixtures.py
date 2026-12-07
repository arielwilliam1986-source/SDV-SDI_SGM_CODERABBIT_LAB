"""Valores complejos sintéticos determinados por el diseño, sin lectura de audio."""
import numpy as np

OVERRIDES = {
    "F1": {"C": .5, "D_K": 0, "E": .2},
    "F2": {"C": 0, "D_K": .5, "E": .2},
    "F3": {"C": .1, "D_K": .2, "E": .5},
    "F4": {"C": .25, "D_K": .25, "E": .2},
    "F5": {"A": .7, "B": .2, "D_R": .2},
    "F6": {"A": .7, "B": .2, "D_R": .5},
    "F7": {"A": .9, "B": .5, "D_R": .2},
    "F8": {"A": .8, "B": .2, "D_R": .3},
    "F9": {"C": .5, "D_K": 0, "E": -.5},
    "F10_normal": {"A": .8, "B": .5, "D_R": .3},
    "F10_invertida": {"A": .8, "B": .5, "D_R": -.3},
    "F11": {"C": .5, "E": .2},
    "F12": {},
}

def one_cell(value):
    return np.full((2, 1, 1), value, dtype=np.complex128)

def cases():
    result = {}
    for name, changes in OVERRIDES.items():
        guides = dict(A=.8, B=.5, D_R=.3, C=.25, D_K=.25, E=.5)
        guides.update(changes)
        result[name] = {
            "v": one_cell(.5), "i": one_cell(.5),
            "guides": {k: one_cell(v) for k, v in guides.items()},
            "contradiccion_declarada": name == "F9",
        }
    v = np.array([[[.5+.25j, 0], [1, .2]], [[.2, .5], [1, 0]]], dtype=np.complex128)
    i = np.array([[[.5-.25j, 1], [-.75, .8]], [[.8, .5], [-1, 0]]], dtype=np.complex128)
    result["ESTEREO"] = {
        "v": v, "i": i,
        "guides": {"B": i.copy(), "E": v.copy(), "C": v/2, "D_K": v/2,
                   "D_R": v.copy(), "A": i+v},
        "contradiccion_declarada": False,
    }
    result["FASE"] = {
        "v": one_cell(.5), "i": one_cell(.5),
        "guides": {k: one_cell(v) for k, v in
                   dict(A=.8, B=.5, D_R=.3, C=.5, D_K=0, E=.5j).items()},
        "contradiccion_declarada": False,
    }
    values = [amplitude * phase for amplitude in (0, .1, .5, 1)
              for phase in (1, 1j, -1, -1j)]
    v_grid = np.broadcast_to(np.array(values, dtype=np.complex128)[:, None], (16, 16))
    i_grid = np.broadcast_to(np.array(values, dtype=np.complex128)[None, :], (16, 16))
    v2 = np.stack([v_grid, v_grid[::-1]])
    i2 = np.stack([i_grid, i_grid[:, ::-1]])
    result["BATERIA"] = {
        "v": v2, "i": i2,
        "guides": {"B": i2.copy(), "E": v2.copy(), "C": v2/2, "D_K": v2/2,
                   "D_R": v2.copy(), "A": i2+v2},
        "contradiccion_declarada": False,
    }
    return result
