import json
import os
import re
from pathlib import Path

from configuration.project import PROJECTS_FOLDER, getCurrentProjectName
from builder.GameAttributes import readGameAttributesData, writeGameAttributesData

# Posiciones de los elementos del HUD (en caracteres: x 0-31, y 0-23).
# Se guardan en la seccion "hud" de gameAttributes.json del proyecto activo y tiled-build.py las
# convierte en constantes HUD_<ELEMENTO>_X / HUD_<ELEMENTO>_Y para el codigo Basic.
# (La pantalla de titulo y la de redefinir teclas, en las secciones "title" y "redefine".)
#
# Los valores por defecto son las posiciones que tenia el motor fijas en el codigo.
SCREENS_FOLDER = PROJECTS_FOLDER / getCurrentProjectName() / "assets" / "screens"
HUD_LAYOUT_FILE = "hud"   # seccion de gameAttributes.json

# clave, constante, x, y, ancho (caracteres), nombre en espanol, nombre en ingles
HUD_ELEMENTS = [
    ("lives",          "HUD_LIVES",             4, 22,  3, "Vidas",                 "Lives"),
    ("energy",         "HUD_ENERGY",            4, 23,  3, "Energia",               "Energy"),
    ("energyBar",      "HUD_ENERGY_BAR",        2, 23, 10, "Barra de energia",      "Energy bar"),
    ("jetpackFuel",    "HUD_JETPACK_FUEL",      4, 21,  3, "Combustible jetpack",   "Jetpack fuel"),
    ("weapon",         "HUD_WEAPON",            4, 21,  1, "Arma (tile weapon)",    "Weapon (weapon tile)"),
    ("ammo",           "HUD_AMMO",              9, 22,  3, "Municion",              "Ammo"),
    ("keys",           "HUD_KEYS",             21, 22,  3, "Llaves",                "Keys"),
    ("keys2",          "HUD_KEYS2",            27, 23,  3, "Llaves 2 (key2)",       "Keys 2 (key2)"),
    ("lantern",        "HUD_LANTERN",          10, 21,  1, "Linterna (tile lantern)", "Lantern (lantern tile)"),
    ("glider",         "HUD_GLIDER",           18, 22,  1, "Planeador (tile glider)", "Glider (glider tile)"),
    ("gliderFuel",     "HUD_GLIDER_FUEL",      18, 23,  3, "Contador de planeo",   "Glide counter"),
    ("coins",          "HUD_COINS",            21, 23,  3, "Monedas",               "Coins"),
    ("items",          "HUD_ITEMS",            27, 22,  3, "Items",                 "Items"),
    ("level",          "HUD_LEVEL",             9, 23,  3, "Nivel",                 "Level"),
    ("hiScore",        "HUD_HISCORE",          13, 22,  5, "Record",                "Hi-score"),
    ("score",          "HUD_SCORE",            13, 23,  5, "Puntos",                "Score"),
    ("message",        "HUD_MESSAGE",          11, 21, 10, "Mensajes (máx. 10 letras)", "Messages (max 10 letters)"),
    ("enemyEnergyBar", "HUD_ENEMY_ENERGY_BAR", 11, 21, 10, "Barra energia enemigo", "Enemy energy bar"),
    ("screenTitle",    "HUD_SCREEN_TITLE",      6, 21, 20, "Titulo de pantalla",    "Screen title"),
    ("code",           "HUD_CODE",             14, 12,  4, "Codigo de la puerta (al escribirlo)", "Door code (while typing it)"),
]

# Elementos de la pantalla de titulo (menu), seccion "title"
TITLE_LAYOUT_FILE = "title"
TITLE_ELEMENTS = [
    ("mode",         "TITLE_MODE",          1, 1, 1, "Modo arcade/exploracion", "Arcade/exploration mode"),
    ("hiScore",      "TITLE_HISCORE",       26, 0, 5, "Record",                  "Hi-score"),
    ("character",    "TITLE_CHARACTER",     3, 1, 1, "Personaje (1/2)",         "Character (1/2)"),
]

# Pantalla de redefinir teclas (redefine.scr), seccion "redefine": donde se marca
# cada tecla ya definida (REDEFINE_X) y el texto de continuar. Por defecto, las posiciones de siempre.
REDEFINE_LAYOUT_FILE = "redefine"
REDEFINE_ELEMENTS = [
    ("left",     "REDEFINE_POS_LEFT",     20,  6,  1, "Izquierda",       "Left"),
    ("right",    "REDEFINE_POS_RIGHT",    20,  8,  1, "Derecha",         "Right"),
    ("up",       "REDEFINE_POS_UP",       20, 10,  1, "Arriba",          "Up"),
    ("down",     "REDEFINE_POS_DOWN",     20, 12,  1, "Abajo",           "Down"),
    ("fire",     "REDEFINE_POS_FIRE",     20, 14,  1, "Disparo/Accion",  "Fire/Action"),
    ("pause",    "REDEFINE_POS_PAUSE",    20, 16,  1, "Pausa",           "Pause"),
    ("quit",     "REDEFINE_POS_QUIT",     20, 18,  1, "Salir",           "Quit"),
    ("continue", "REDEFINE_POS_CONTINUE", 10, 21, 14, "Texto continuar", "Continue text"),
]

# Mapa del juego (gamemap.scr, al pausar): donde se dibuja el mapa de habitaciones. No tiene seccion propia:
# la posicion son los atributos gameMapXAdjustment / gameMapYAdjustment (y el espaciado doble,
# gameMapSeparatedRooms). El ancho y el alto dependen del mapa (gameMapSize).
GAMEMAP_LAYOUT_FILE = "gamemap"
GAMEMAP_ELEMENTS = [
    ("map", "MAP", 14, 10, 1, "Mapa de habitaciones", "Rooms map"),
]


def gameMapSize(mapsFile, screenWidth):
    """(columnas, filas) de habitaciones como las dibuja el motor (pathDraw): tantas columnas como pantallas
    de ancho tiene la capa del mapa y las pantallas seguidas por filas."""
    import math
    import xml.etree.ElementTree as ET
    try:
        root = ET.parse(mapsFile).getroot()
    except (OSError, ET.ParseError):
        return 1, 1
    for layer in root.iter("layer"):
        data = layer.find("data")
        chunks = data.findall("chunk") if data is not None else []
        if chunks:
            # columnas por la posicion de los chunks (el ancho de la capa puede ser mayor que el mapa real)
            xs = [int(chunk.get("x", 0)) for chunk in chunks]
            columns = (max(xs) - min(xs)) // max(1, int(screenWidth)) + 1
            return columns, max(1, math.ceil(len(chunks) / columns))
    return 1, 1


# Cuando usa el juego cada elemento: defines de config.bas que tienen que estar (True) o no (False).
# Varios nombres separados por | : basta con que este uno. Los que no aparecen se usan siempre. Sirve para que los editores muestren solo lo que imprime el juego.
USED_WHEN = {
    # HUD
    "energy":         [("ENERGY_ENABLED", True), ("HUD_PROTA_ENERGY_BAR", False)],
    "energyBar":      [("ENERGY_ENABLED", True), ("HUD_PROTA_ENERGY_BAR", True)],
    "jetpackFuel":    [("JETPACK_FUEL", True), ("JETPACK_INFINITE", False)],
    "weapon":         [("WEAPON_ENABLED", True), ("SWORD_COMBINED", False)],
    "ammo":           [("AMMO_ENABLED|AMMO_DISTANCE", True)],
    "keys":           [("KEYS_ENABLED", True), ("ARCADE_MODE", False)],
    "keys2":          [("KEYS2_ENABLED", True), ("ARCADE_MODE", False)],
    "lantern":        [("LANTERN_ENABLED", True)],
    "glider":         [("GLIDER_ENABLED", True), ("GLIDER_COUNTER", False)],
    "gliderFuel":     [("GLIDER_COUNTER", True)],
    "coins":          [("COINS_ENABLED", True)],
    "items":          [("ITEMS_ENABLED", True), ("ARCADE_MODE", False)],
    "level":          [("LEVELS_MODE", True)],
    "hiScore":        [("HISCORE_ENABLED", True)],
    "score":          [("HISCORE_ENABLED", True)],
    "message":        [("MESSAGES_ENABLED", True)],
    "enemyEnergyBar": [("HUD_ENEMIES_ENERGY_BAR", True)],
    "screenTitle":    [("SCREEN_TITLES_ENABLED", True)],
    "code":           [("SCREEN_PASSWORD_ENABLED", True)],
    "map":            [("GAMEMAP_SHOW_ENABLED", True)],
    # pantalla de inicio
    "mode":           [("EXPLORATION_MODE_ENABLED", True)],
    "character":      [("SECOND_CHARACTER_MENU", True)],
    # pantalla de redefinir teclas
    "up":             [("JUMP_CONTINUOUS", False)],
    "down":           [("JUMP_CONTINUOUS", False)],
    "pause":          [("BUTTON_PAUSE_ENABLED", True)],
    "quit":           [("BUTTON_PAUSE_ENABLED", True), ("BUTTON_QUIT_ENABLED", True)],
}

# Defines de la ultima compilacion (los escribe tiled-build.py; output/ no se borra al compilar)
CONFIG_DEFINES_FILE = os.path.join("output", "configDefines.json")


def writeConfigDefines(configStr, path=CONFIG_DEFINES_FILE):
    """Guarda los #define de config.bas y el proyecto al que pertenecen."""
    defines = sorted(set(re.findall(r"^\s*#define\s+(\w+)", configStr, re.IGNORECASE | re.MULTILINE)))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"project": getCurrentProjectName(), "defines": defines}, f, indent=1)


def usedElements(elements, path=CONFIG_DEFINES_FILE):
    """Claves de los elementos que usa el juego segun la ultima compilacion del proyecto activo,
    o None si no se sabe (no se ha compilado, o lo ultimo compilado es otro proyecto)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if data.get("project") != getCurrentProjectName():
        return None
    defines = set(data.get("defines", []))
    return {key for key, *_ in elements
            if all(any(n in defines for n in name.split("|")) == wanted for name, wanted in USED_WHEN.get(key, []))}


# Caracteres del indicador de modo (se guardan en la seccion "title", clave "modeChars")
# y los del personaje (pantalla de inicio): character1 / character2 es lo que se ve con el personaje 1 / 2
DEFAULT_MODE_CHARS = {"arcade": "A", "exploration": "E", "character1": "1", "character2": "2"}

SCREEN_COLUMNS = 32
SCREEN_ROWS = 24


def defaultLayout(elements=HUD_ELEMENTS):
    return {key: {"x": x, "y": y} for key, _, x, y, _, _, _ in elements}


def elementWidth(key, elements=HUD_ELEMENTS):
    for k, _, _, _, width, _, _ in elements:
        if k == key:
            return width
    return 1


def clampPosition(key, x, y, elements=HUD_ELEMENTS):
    """Mantiene el elemento entero dentro de la pantalla."""
    width = elementWidth(key, elements)
    x = max(0, min(SCREEN_COLUMNS - width, int(x)))
    y = max(0, min(SCREEN_ROWS - 1, int(y)))
    return x, y


def loadLayout(path=HUD_LAYOUT_FILE, elements=HUD_ELEMENTS):
    """Lee las posiciones guardadas; lo que falte se completa con los valores por defecto."""
    layout = defaultLayout(elements)
    saved = readJson(path)
    if saved:
        for key in layout:
            if isinstance(saved.get(key), dict):
                x = saved[key].get("x", layout[key]["x"])
                y = saved[key].get("y", layout[key]["y"])
                layout[key]["x"], layout[key]["y"] = clampPosition(key, x, y, elements)
    return layout


def legacyFile(section):
    """Fichero suelto de antes (assets/screens/<seccion>.json): se lee si gameAttributes.json aun no
    tiene la seccion y se borra al guardarla."""
    return SCREENS_FOLDER / (section + ".json")


def readJson(section):
    """Seccion de gameAttributes.json (o el fichero suelto antiguo si todavia no se ha pasado)."""
    data = readGameAttributesData().get(section)
    if isinstance(data, dict):
        return data
    try:
        with open(legacyFile(section), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def writeJson(section, data):
    allData = readGameAttributesData()
    allData[section] = data
    writeGameAttributesData(allData)
    if os.path.isfile(legacyFile(section)):
        os.remove(legacyFile(section))


def validModeChar(ch):
    """Un caracter imprimible del Spectrum (32-126) que se pueda poner entre comillas en Basic."""
    return isinstance(ch, str) and len(ch) == 1 and 32 <= ord(ch) <= 126 and ch not in '"\\'


def loadModeChars(path=None):
    saved = readJson(path or TITLE_LAYOUT_FILE).get("modeChars", {})
    chars = dict(DEFAULT_MODE_CHARS)
    for mode in chars:
        if validModeChar(saved.get(mode)):
            chars[mode] = saved[mode]
    return chars


def saveModeChars(chars, path=None):
    path = path or TITLE_LAYOUT_FILE
    data = readJson(path)
    data["modeChars"] = {mode: chars[mode] for mode in DEFAULT_MODE_CHARS if validModeChar(chars.get(mode))}
    writeJson(path, data)


def modeCharDefines(chars):
    """Macros del preprocesador: el Basic queda igual que con las letras escritas a mano."""
    return ('#define TITLE_MODE_ARCADE_CHAR "' + chars["arcade"] + '"\n' +
            '#define TITLE_MODE_EXPLORATION_CHAR "' + chars["exploration"] + '"\n' +
            '#define TITLE_CHARACTER_1_CHAR "' + chars["character1"] + '"\n' +
            '#define TITLE_CHARACTER_2_CHAR "' + chars["character2"] + '"\n')


def saveLayout(layout, path=HUD_LAYOUT_FILE, elements=HUD_ELEMENTS):
    data = readJson(path)   # conserva otras claves (p. ej. modeChars)
    for key, _, _, _, _, _, _ in elements:
        x, y = clampPosition(key, layout[key]["x"], layout[key]["y"], elements)
        data[key] = {"x": x, "y": y}
    writeJson(path, data)


def configConstants(layout, elements=HUD_ELEMENTS):
    """Constantes Basic con las posiciones (HUD_<ELEMENTO>_X/_Y, TITLE_<ELEMENTO>_X/_Y)."""
    lines = ""
    for key, const, _, _, _, _, _ in elements:
        lines += "const " + const + "_X as ubyte = " + str(layout[key]["x"]) + "\n"
        lines += "const " + const + "_Y as ubyte = " + str(layout[key]["y"]) + "\n"
    return lines
