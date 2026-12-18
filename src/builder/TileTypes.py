# -*- coding: utf-8 -*-
"""Tipos de tile del tileset "tiles" (atributo type de cada <tile> en maps.tmx) que lee tiled-build.py.

El editor de mapas los muestra con su descripcion (nunca el codigo interno) y los guarda en maps.tmx.
- single: un solo tile.
- range: un tile o un rango (el ultimo se guarda como <codigo>_end).
- multi: tantos tiles sueltos como se quiera.
El tipo "solid" no esta: la solidez va por posicion (las 3 primeras filas del tileset).
"""

# (categoria es, categoria en, [(codigo, clase, descripcion es, descripcion en)])
TILE_TYPE_GROUPS = [
    ("Escenario", "Scenery", [
        ("unlockable", "range", "Bloque de enemigos (se quita al completar la pantalla)",
         "Enemy block (removed when the screen is completed)"),
        ("appear", "range", "Aparece al completar la pantalla", "Appears when the screen is completed"),
        ("breakable", "single", "Bloque rompible", "Breakable block"),
        ("damage", "multi", "Hace daño", "Deals damage"),
        ("animated", "multi", "Animado", "Animated"),
        ("animated-damage", "multi", "Animado y hace daño", "Animated and deals damage"),
        ("front", "range", "Se dibuja delante de los sprites", "Drawn in front of the sprites"),
        ("trampolin", "single", "Trampolín", "Trampoline"),
        ("left", "single", "Cinta transportadora hacia la izquierda", "Conveyor belt to the left"),
        ("right", "single", "Cinta transportadora hacia la derecha", "Conveyor belt to the right"),
        ("glue", "single", "Suelo pegajoso", "Sticky floor"),
        ("terrain_wall_glue", "range", "Terreno pegajoso (se atraviesa)", "Sticky terrain (passable)"),
        ("teleport", "single", "Portal de teletransporte", "Teleport portal"),
        ("switcher", "single", "Interruptor de luz", "Light switch"),
        ("changer", "range", "Cambio de personaje", "Character changer"),
        ("keyboard", "range", "Teclado de código", "Code keypad"),
    ]),
    ("Puertas y llaves", "Doors and keys", [
        ("door", "range", "Puerta", "Door"),
        ("key", "range", "Llave", "Key"),
        ("door2", "range", "Puerta 2", "Door 2"),
        ("key2", "range", "Llave 2", "Key 2"),
    ]),
    ("Items", "Items", [
        ("flag", "single", "Bandera de checkpoint (empieza la zona de items)",
         "Checkpoint flag (the items area starts here)"),
        ("item", "single", "Item a recoger", "Item to collect"),
        ("coin", "range", "Moneda", "Coin"),
        ("life", "range", "Vida", "Life"),
        ("ammo", "range", "Munición", "Ammo"),
        ("shield", "range", "Escudo", "Shield"),
        ("weapon", "range", "Arma", "Weapon"),
        ("invincible", "single", "Invencibilidad", "Invincibility"),
        ("lantern", "range", "Linterna", "Lantern"),
        ("glider", "range", "Planeador", "Glider"),
    ]),
]

TYPE_KIND = {code: kind for _es, _en, types in TILE_TYPE_GROUPS for code, kind, _des, _den in types}
SOLID_ROWS = 3   # filas del tileset que son solidas

# avisos (los mismos que comprueba tiled-build.py al compilar)
WARNINGS = {
    "es": {
        "after_flag": "Tiene que estar después de la bandera (zona de items).",
        "before_flag": "Tiene que estar antes de la bandera (los items no pueden aparecer).",
        "not_animated": "No puede ser un tile animado.",
        "together": "La llave 2 y la puerta 2 van juntas: falta la otra.",
    },
    "en": {
        "after_flag": "It must be after the flag (items area).",
        "before_flag": "It must be before the flag (items cannot appear).",
        "not_animated": "It cannot be an animated tile.",
        "together": "Key 2 and door 2 go together: the other one is missing.",
    },
}


def tileTypeWarnings(assigned):
    """assigned: codigo -> lista de tiles que ocupa. Devuelve codigo -> clave de WARNINGS."""
    warnings = {}
    flag = assigned["flag"][0] if assigned.get("flag") else None
    for code in ("weapon", "shield"):
        if assigned.get(code) and flag is not None and min(assigned[code]) <= flag:
            warnings[code] = "after_flag"
    if assigned.get("appear"):
        animated = set(assigned.get("animated", [])) | set(assigned.get("animated-damage", []))
        if flag is None or max(assigned["appear"]) >= flag:
            warnings["appear"] = "before_flag"
        elif animated & set(assigned["appear"]):
            warnings["appear"] = "not_animated"
    if bool(assigned.get("key2")) != bool(assigned.get("door2")):
        warnings["key2" if assigned.get("key2") else "door2"] = "together"
    return warnings

# atributos del juego que dicen que tiles son de algo (pestaña Atributos del popup de tiles del editor de
# mapas). Cada uno se marca en el tileset con su color
TILE_ATTRIBUTES = ["transpasableItems", "stepsCount", "dropTile", "finalItemTile", "finalItemMode"]
# atributos cuyo valor es un numero de tile: se pueden elegir pulsando en el tileset
TILE_NUMBER_ATTRIBUTES = {"dropTile", "finalItemTile"}
ATTRIBUTE_COLORS = {"transpasableItems": "#4aa3ff", "stepsCount": "#ff8c1a", "dropTile": "#e04ae0",
                    "finalItemTile": "#00e0c0"}


def attributeTiles(values, unlockableLast, sideView):
    """Tiles que marca cada atributo, como los usa el motor (tiled-build.py):
    - traspasables: despues del ultimo unlockable, hasta TRANSPASABLE_ITEMS sin incluirlo
    - escaleras (solo vista lateral): los stepsCount primeros tras el ultimo unlockable
    - dropTile y finalItemTile: su tile (0 = ninguno)"""
    def number(name):
        value = values.get(name)
        return value if isinstance(value, int) and not isinstance(value, bool) else 0
    tiles = {}
    if unlockableLast is not None:
        tiles["transpasableItems"] = list(range(unlockableLast + 1, unlockableLast + number("transpasableItems")))
        if sideView:
            tiles["stepsCount"] = list(range(unlockableLast + 1, unlockableLast + number("stepsCount") + 1))
    for name in ("dropTile", "finalItemTile"):
        if number(name) > 0:
            tiles[name] = [number(name)]
    return tiles
