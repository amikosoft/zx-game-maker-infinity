import os
import sys
from pathlib import Path
import json
import subprocess
import xml.etree.ElementTree as ET

from configuration.project import getCurrentProjectName, getProjectFolder
from builder.GameAttributes import applyToMapsJson, getGameAttribute
from builder.MapProperties import gameModeFrom, spritesDrawModeFrom

# create function to get os separator
def getOsSeparator():
    if os.name == "nt":
        return "\\"
    else:
        return "/"

# assets/, dist/, textos y keys.cfg salen del proyecto activo (projects/<nombre>/)
PROJECT_NAME = getCurrentProjectName()
PROJECT_FOLDER = str(getProjectFolder(PROJECT_NAME)) + getOsSeparator()
ASSETS_FOLDER = str(Path(PROJECT_FOLDER + "assets/")) + getOsSeparator()
BIN_FOLDER = str(Path("../src/bin/")) + getOsSeparator()
OUTPUT_FOLDER = str(Path("output/")) + getOsSeparator()
SCREENS_FOLDER = str(Path(ASSETS_FOLDER + "screens/")) + getOsSeparator()
MAP_FOLDER = str(Path(ASSETS_FOLDER + "map/")) + getOsSeparator()
MAPS_FILE = str(Path(ASSETS_FOLDER + "map/maps.tmx"))
MAPS_PROJECT = str(Path(ASSETS_FOLDER + "map/maps.tiled-project"))
DIST_FOLDER = str(Path(PROJECT_FOLDER + "dist/")) + getOsSeparator()
LANGS_FOLDER = str(Path(PROJECT_FOLDER + "langs/")) + getOsSeparator()
KEYS_FILE = str(Path(PROJECT_FOLDER + "keys.cfg"))

if not os.path.exists(DIST_FOLDER):
    os.makedirs(DIST_FOLDER)

INITIAL_ADDRESS = 49152
MEMORY_BANK_SIZE = 16384

def screenDarkEnabled():
    """True si output/config.bas (escrito por tiled-build) usa los tiles oscuros (tiles_dark.zxp): pantallas
    oscuras sin lanternHalo (SCREEN_DARK_ENABLED sin LANTERN_HALO) o el atributo de pantalla tilesAlternative.
    Sin config no se sabe: se asume que si (se empaquetan los tiles oscuros, como antes)."""
    try:
        with open(OUTPUT_FOLDER + "config.bas", "r", encoding="utf-8", errors="replace") as f:
            lines = {line.strip() for line in f}
        # con lanternHalo (LANTERN_HALO) las pantallas oscuras no usan los tiles oscuros
        return ("#DEFINE SCREEN_DARK_ENABLED" in lines and "#DEFINE LANTERN_HALO" not in lines) or \
            "#DEFINE SCREEN_TILESALTERNATIVE_ENABLED" in lines
    except OSError:
        return True


def getZx0():
    if os.name == "nt":
        return "salvador.exe"
    else:
        return "salvador"

verbose = False

def setVerbose(value):
    global verbose
    verbose = value

def runCommand(command):
    global verbose
    if verbose:
        result = subprocess.call(command, shell=True)
    else:
        result = subprocess.call(command, shell=True, stdout=subprocess.DEVNULL)
    if result != 0:
        print("Error executing command: " + command)
        sys.exit(1)

def getPythonExecutable():
    from builder.PythonTools import pythonExecutable
    return '"' + pythonExecutable() + '" '

def runPythonScript(script):
    global verbose
    # Accept either a string (legacy) or a list/tuple of args to avoid shell quoting
    # issues on Windows. If a sequence is provided, call subprocess directly
    # with shell=False so paths with backslashes/spaces are handled correctly.
    if isinstance(script, (list, tuple)):
        from builder.PythonTools import pythonExecutable
        cmd = [pythonExecutable()] + list(script)
        if verbose:
            result = subprocess.call(cmd)
        else:
            result = subprocess.call(cmd, stdout=subprocess.DEVNULL)
        if result != 0:
            print("Error executing python command: " + " ".join(cmd))
            sys.exit(1)
    else:
        runCommand(getPythonExecutable() + script)

def getTiledExportCommand():
    if os.name == "nt":
        program_files = os.environ["ProgramFiles"]
        return "\"" + program_files + "\\Tiled\\tiled.exe\" --export-map json " + MAPS_FILE + " " + str(Path("output/maps.json"))
    else:
        return "tiled --export-map json " + MAPS_FILE + " " + str(Path("output/maps.json"))

def tiledExport():
    runCommand(getTiledExportCommand())
    # Los atributos del juego del proyecto (gameAttributes.json) sustituyen a los del maps.tmx
    if applyToMapsJson(str(Path("output/maps.json"))):
        print("Using game attributes from projects/" + PROJECT_NAME + "/gameAttributes.json")

def getProjectName():
    with open(str(Path("output/maps.json")), "r") as f:
        maps_json = json.load(f)
    project_name = next((prop["value"] for prop in maps_json["properties"] if prop["name"] == "gameName"), "Game Name")
    return project_name

def getProjectFileName():
    return getProjectName().replace(" ", "-")

def getMapGameFileName():
    """Nombre de fichero del juego del proyecto activo (sus atributos o, si no tiene, su maps.tmx).

    output/maps.json es del último proyecto compilado, que puede ser otro."""
    return str(getGameAttribute("gameName", "Game Name", MAPS_FILE)).replace(" ", "-")

def getGameView():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return next((prop["value"] for prop in maps_json["properties"] if prop["name"] == "gameView"), 'side')

def getGameLanguage():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return next((prop["value"] for prop in maps_json["properties"] if prop["name"] == "gameLanguage"), 'en')

def getGameMode():
    """Modo de juego: normal, arcade o levels."""
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return gameModeFrom({prop["name"]: prop["value"] for prop in maps_json["properties"]})

def getUlaPlusValidation():
    """ulaPlusValidation: el juego usa la paleta ULAplus (y las variantes _ulaplus de tiles y pantallas)."""
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "ulaPlusValidation" and prop["value"] for prop in maps_json["properties"])

def getMapProperty(name, default):
    """Valor de un atributo del juego en maps.json (el exportado para el build), o default si no esta.
    Para las opciones que solo usa el build de Python (p. ej. las exclusivas de Next)."""
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return next((prop["value"] for prop in maps_json["properties"] if prop["name"] == name), default)

def getConsoleMode():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return next((prop["value"] for prop in maps_json["properties"] if prop["name"] == "consoleMode"), 'No')

def getMusicEnabled():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "musicEnabled" and prop["value"] for prop in maps_json["properties"])

def getUseBreakableTile():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "useBreakableTile" and prop["value"] for prop in maps_json["properties"])

def getAttrsEnabled():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "screenAttributes" and prop["value"] for prop in maps_json["properties"])

def getAdventureTexts():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "adventureTexts" and prop["value"] for prop in maps_json["properties"])

def getEnemiesShoot():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "enemiesShoot" and prop["value"] for prop in maps_json["properties"])

def getBulletAnimation():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "bulletAnimation" and prop["value"] for prop in maps_json["properties"])

def getSpriteMasks():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return spritesDrawModeFrom(maps_json["properties"]) == "mask"

def getSpritesAlt():
    """Segundo juego de sprites (sprites_alt.zxp) en el banco de sprites, detras del principal.
    Lo decide tiled-build.py segun spritesAlternativeMode (pantallas con sprites_alternative y/o oscuridad)."""
    with open(OUTPUT_FOLDER + "config.bas", "r") as f:
        return "#DEFINE SPRITES_ALT_ENABLED" in f.read()

def getShootingMode():
    """shootingMode (los proyectos antiguos tienen bulletType: bullet o boomerang)."""
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    values = {prop["name"]: prop["value"] for prop in maps_json["properties"]}
    return values.get("shootingMode", values.get("bulletType", "bullet"))

def getSwordEnabled():
    """La espada esta activa (lo decide tiled-build.py: shootingMode con espada y disparo)."""
    with open(OUTPUT_FOLDER + "config.bas", "r") as f:
        return "#DEFINE SWORD_ENABLED" in f.read()

def getCrosshairEnabled():
    """Disparo con mirilla activo (lo decide tiled-build.py: shootingMode crosshair y disparo)."""
    with open(OUTPUT_FOLDER + "config.bas", "r") as f:
        return "#DEFINE CROSSHAIR_ENABLED" in f.read()

def getBoomerangEnabled():
    return getShootingMode() in ("boomerang", "boomerang_sword")

def getBulletDisableCollisions():
    with open(OUTPUT_FOLDER + "maps.json", "r") as f:
        maps_json = json.load(f)
    return any(prop["name"] == "bulletDisableCollisions" and prop["value"] for prop in maps_json["properties"])

def getBulletType():
    return "boomerang" if getBoomerangEnabled() else "bullet"

def concatenateFiles(output_file, input_files):
    with open(output_file, "wb") as out_file:
        for file in input_files:
            with open(file, "rb") as in_file:
                out_file.write(in_file.read())

def screenExists(screen_name):  
    return os.path.isfile(SCREENS_FOLDER + screen_name + ".scr")

def musicExists(music_name):
    return os.path.isfile(ASSETS_FOLDER + "music/" + music_name + ".tap")