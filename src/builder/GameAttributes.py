import json
import os

from configuration.project import DEFAULT_PLATFORM, PROJECTS_FOLDER, getCurrentProjectName

from builder.MapProperties import catalogProperties, readMapProperties, saveMapProperties

# Atributos del juego de cada proyecto: projects/<nombre>/gameAttributes.json
#
# Son las propiedades globales que antes vivian solo en maps.tmx. Si el proyecto tiene este
# fichero, sus atributos sustituyen a los del mapa al exportar output/maps.json (de ahi los
# leen tiled-build.py y los helpers). Si no lo tiene, se siguen usando los de maps.tmx.
#
# Es el unico fichero de configuracion del proyecto:
# {"attributes": {"ammo": 100, "gameName": "Game Name", ...},   valores ya tipados (bool, int o texto)
#  "hud": {...}, "title": {...}, "redefine": {...}}              posiciones de los editores de pantallas
GAME_ATTRIBUTES_FILENAME = "gameAttributes.json"

# Plataforma del proyecto: "platform" en gameAttributes.json, fijada al crear el proyecto y no editable
# desde el editor. El build la usa para elegir runtime (ver configuration/project.py).


def gameAttributesFile(projectName=None):
    return PROJECTS_FOLDER / (projectName or getCurrentProjectName()) / GAME_ATTRIBUTES_FILENAME


PLATFORM_NAMES = {"zx128": "ZX Spectrum 128K", "next": "ZX Spectrum Next"}


def getProjectPlatform(path=None):
    return readGameAttributesData(path).get("platform", DEFAULT_PLATFORM)


def platformName(platform):
    """Nombre legible de una plataforma (el codigo si no se conoce)."""
    return PLATFORM_NAMES.get(platform, str(platform))


def readGameAttributesData(path=None):
    """Contenido completo del fichero (todas las secciones), o {} si no existe o no se puede leer."""
    path = path or gameAttributesFile()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def writeGameAttributesData(data, path=None):
    path = path or gameAttributesFile()
    ordered = {"attributes": data["attributes"]} if "attributes" in data else {}
    ordered.update({key: value for key, value in data.items() if key != "attributes"})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, indent=4, ensure_ascii=False)
        f.write("\n")


def loadGameAttributes(path=None):
    """Atributos del proyecto, o None si el proyecto aun no tiene atributos propios (se usan los de maps.tmx)."""
    attributes = readGameAttributesData(path).get("attributes")
    return attributes if isinstance(attributes, dict) else None


def saveGameAttributes(attributes, path=None):
    """Guarda los atributos conservando las demas secciones del fichero."""
    data = readGameAttributesData(path)
    data["attributes"] = dict(sorted(attributes.items()))
    writeGameAttributesData(data, path)


def attributesFromMap(mapsFile):
    """Propiedades globales de maps.tmx con su valor tal cual (mismos tipos que exporta Tiled)."""
    return {name: prop["value"] for name, prop in readMapProperties(mapsFile).items()}


def importFromMap(mapsFile, path=None):
    """Sustituye los atributos del proyecto por los de maps.tmx."""
    attributes = attributesFromMap(mapsFile)
    saveGameAttributes(attributes, path)
    return attributes


def exportToMap(mapsFile, path=None):
    """Copia los atributos del proyecto a las propiedades globales de maps.tmx.

    Actualiza las que ya estan y anade las que faltan; las demas propiedades del mapa se
    conservan. Devuelve cuantas se han escrito, o None si el proyecto no tiene atributos."""
    attributes = loadGameAttributes(path)
    if attributes is None:
        return None
    catalog = catalogProperties()
    changes = {}
    for name, value in attributes.items():
        if name in catalog:
            kind = catalog[name][1]
        else:
            kind = "bool" if isinstance(value, bool) else "int" if isinstance(value, int) else "str"
        changes[name] = (kind, value)
    saveMapProperties(mapsFile, changes)
    return len(changes)


def jsonType(value):
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    return "string"


def applyToMapsJson(mapsJsonPath, path=None):
    """Pone los atributos del proyecto como propiedades del mapa en output/maps.json.

    Devuelve True si el proyecto tiene atributos propios (y se han aplicado)."""
    attributes = loadGameAttributes(path)
    if attributes is None:
        return False
    with open(mapsJsonPath, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["properties"] = [{"name": name, "type": jsonType(value), "value": value}
                          for name, value in sorted(attributes.items())]
    with open(mapsJsonPath, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return True


def setGameAttribute(name, value, mapsFile):
    """Cambia un atributo donde se lee al compilar: en el fichero del proyecto si lo tiene,
    si no en maps.tmx. Devuelve "project" o "map" segun donde se haya guardado."""
    attributes = loadGameAttributes()
    if attributes is not None:
        attributes[name] = value
        saveGameAttributes(attributes)
        return "project"
    catalog = catalogProperties()
    kind = catalog[name][1] if name in catalog else "str"
    saveMapProperties(mapsFile, {name: (kind, value)})
    return "map"


def getGameAttribute(name, default, mapsFile):
    """Valor de un atributo: del proyecto si tiene fichero propio, si no de maps.tmx."""
    attributes = loadGameAttributes()
    if attributes is None:
        attributes = attributesFromMap(mapsFile)
    return attributes.get(name, default)
