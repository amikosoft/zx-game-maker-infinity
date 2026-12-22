# -*- coding: utf-8 -*-
"""Propiedades que admite cada tipo de objeto del mapa, con su tipo de Tiled.

Sacado de maps.tmx (propiedades usadas) y de bin/tiled-build.py (propiedades que lee el build).
El editor las ofrece al añadir una propiedad, y ademas añade las que ya tenga el mapa cargado.
"""

CATALOG = {
    # atributos de pantalla (objeto type="screen_attributes")
    "screen": [
        ("background", "int"), ("bossEnergy", "int"), ("border", "int"), ("cenital", "bool"),
        ("dark", "bool"), ("finalScreen", "bool"), ("hud2", "bool"), ("music", "string"),
        ("password", "string"), ("puzzle", "int"), ("puzzleExit", "int"),
        ("sprites_alternative", "bool"), ("teleportTo", "int"), ("tilesAlternative", "bool"),
        ("tile", "int"), ("title", "string"), ("title_es", "string"), ("title_en", "string"),
    ],
    # texto (type="text"), se activa con el tile de su celda
    "text": [
        ("adventureState", "int"), ("en", "string"), ("es", "string"), ("itemAction", "int"),
    ],
    # punto de recorrido de un enemigo (sin gid, propiedad enemy = id del sprite)
    "enemy_point": [
        ("enemy", "object"),
    ],
    # sprites (gid): enemigos, plataformas...
    "sprite": [
        ("color", "int"), ("cooldown", "int"), ("energy", "int"), ("inmortal", "bool"), ("life", "int"), ("lives", "int"),
        ("mode", "string"), ("order", "int"), ("shoot", "bool"), ("speed", "int"), ("sprites", "int"),
        ("trapContinousMode", "string"),
    ],
    # jugador (type="player")
    "player": [
        ("color", "int"), ("energy", "int"), ("lives", "int"),
    ],
}


# Valores permitidos de las propiedades con lista cerrada (el build los compara literalmente).
ENUM_VALUES = {
    "mode": ["alert", "pursuit", "one direction", "anticlockwise", "clockwise", "trap all directions",
             "trap vertical", "trap horizontal", "trap diagonal"],
    "trapContinousMode": ["no", "horizontal", "vertical", "diagonal", "all including diagonals"],
    "music": ["music1", "music2", "music3", "title", "ending", "gameover", "no_music"],
}


def categoryOf(obj):
    """Categoria del catalogo de un objeto (elemento XML), o None."""
    kind = obj.get("type")
    if kind == "screen_attributes":
        return "screen"
    if kind == "text":
        return "text"
    if kind == "player":
        return "player"
    if obj.get("gid") is not None:
        return "sprite"
    if any(p.get("name") == "enemy" for p in obj.findall("properties/property")):
        return "enemy_point"
    return None


def knownProperties(category, observed):
    """Lista [(nombre, tipo)] de la categoria: el catalogo y lo que ya use el mapa (observed)."""
    names = dict(CATALOG.get(category, []))
    for name, ptype in observed.get(category, {}).items():
        names.setdefault(name, ptype)
    return sorted(names.items())
