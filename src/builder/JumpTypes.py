# -*- coding: utf-8 -*-
"""Arrays de salto: lo que sube el protagonista en cada frame del salto (jumpArray del motor).

Cada valor es el desplazamiento vertical de ese frame en unidades de 4 pixeles (medio caracter;
negativo = sube). El motor recorre el array y, al llegar al ultimo valor, termina el salto y empieza
a caer por gravedad (2 unidades por frame, 1 con gravityLow), asi que el ultimo valor nunca se aplica:
por eso todos los presets acaban en 0 y el salto personalizado lo anade solo.

Los usa tiled-build.py para generar el salto y el editor de salto (JumpEditor.py).
"""

UNIT_PIXELS = 4
MIN_STEP = -2
MAX_STEP = 0
MAX_STEPS = 60

# tipo -> (array normal, array con gravityLow)
PRESETS = {
    "constant":    ([-2, -2, -2, -2, -2, 0],
                    [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0]),
    "bombjack":    ([-2] * 13 + [0, 0],
                    [-2] * 13 + [0, 0]),
    "accelerated": ([-2, -2, -2, -2, -2, 0, 0, 0],
                    [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0]),
    "smooth":      ([-2, -2, -2, -2, -1, -1, 0, 0],
                    [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0]),
    "mini":        ([-2, -2, -2, 0, 0],
                    [-1, -1, -1, -1, -1, -1, 0, 0, 0, 0]),
    "levitate":    ([-2, -2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                    [-1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
}
DEFAULT_CUSTOM = "-2, -2, -2, -2, -2"


def parseSteps(text):
    """Pasos de un salto personalizado ("-2, -2, -1, 0"), o ValueError si no son validos."""
    parts = [p for p in str(text).replace(";", ",").replace(" ", ",").split(",") if p.strip()]
    steps = [int(p) for p in parts]
    if not steps:
        raise ValueError("empty")
    if len(steps) > MAX_STEPS:
        raise ValueError("too many steps")
    if any(s < MIN_STEP or s > MAX_STEP for s in steps):
        raise ValueError("out of range")
    return steps


def formatSteps(steps):
    return ", ".join(str(s) for s in steps)


def presetSteps(jumpType, gravityLow):
    """Pasos que se aplican de un preset (sin el ultimo valor, que el motor no usa)."""
    normal, low = PRESETS.get(jumpType, PRESETS["constant"])
    return list((low if gravityLow else normal)[:-1])


def jumpArrayFor(jumpType, gravityLow, customText=None):
    """Array completo para el motor (con el valor final que no se aplica)."""
    if jumpType == "custom":
        try:
            return parseSteps(customText if customText is not None else DEFAULT_CUSTOM) + [0]
        except ValueError:
            print("WARNING: invalid jumpCustomArray (" + str(customText) + "): using " + DEFAULT_CUSTOM)
            return parseSteps(DEFAULT_CUSTOM) + [0]
    if jumpType not in PRESETS:
        return list(PRESETS["constant"][0])     # como antes: tipo desconocido = salto normal
    normal, low = PRESETS[jumpType]
    return list(low if gravityLow else normal)


def trajectory(steps, gravityLow):
    """Altura (en unidades, 0 = suelo, positivo = arriba) en cada frame: subida y caida hasta el suelo."""
    heights = [0]
    height = 0
    for step in steps:
        height -= step
        heights.append(height)
    fall = 1 if gravityLow else 2
    while height > 0 and len(heights) < 400:
        height = max(0, height - fall)
        heights.append(height)
    return heights
