"""Compilador Boriel ZX Basic: la distribucion en binario de Boriel en boriel_dist/<sistema>/ (no va en el motor;
cada usuario la descarga de BORIEL_DOWNLOADS). Hace falta la version BORIEL_MIN_VERSION o superior."""
import os
import platform
import re
import subprocess

from configuration.project import ROOT_FOLDER

BORIEL_DIST_FOLDER = ROOT_FOLDER / "boriel_dist"
BORIEL_MIN_VERSION = (1, 19)
BORIEL_DOWNLOADS = "https://zxbasic.readthedocs.io/en/latest/archive/"

_versionCache = {}


def _platformFolder():
    if os.name == "nt":
        return "windows"
    if platform.system() == "Darwin":
        return "macos"
    return "linux"


def borielFolder():
    """Carpeta donde se espera Boriel en este sistema: boriel_dist/<linux|windows|macos>."""
    return BORIEL_DIST_FOLDER / _platformFolder()


def findBorielTool(name):
    """Ruta de una herramienta de Boriel (zxbc, zxbasm, zxbpp) en boriel_dist/<sistema>/, o None si no esta."""
    candidate = borielFolder() / (name + (".exe" if os.name == "nt" else ""))
    return str(candidate) if candidate.is_file() else None


def borielCommand(name):
    """Orden (lista de argumentos) para ejecutar una herramienta de Boriel."""
    return [findBorielTool(name) or name]


def borielToolForShell(name):
    """Igual que borielCommand, como texto para una orden de shell."""
    return '"' + (findBorielTool(name) or name) + '"'


def borielVersion():
    """Texto de version del compilador (p. ej. 'zxbc.py 1.19.0'), o None si no esta en boriel_dist/.
    Se guarda por ruta y fecha del fichero: si se cambia la version de boriel_dist/, se vuelve a leer."""
    tool = findBorielTool("zxbc")
    if not tool:
        return None
    key = (tool, os.path.getmtime(tool))
    if key not in _versionCache:
        try:
            result = subprocess.run([tool, "--version"], capture_output=True, text=True)
            _versionCache[key] = (result.stdout or result.stderr).strip().splitlines()[0]
        except Exception:
            _versionCache[key] = "zxbc (?)"
    return _versionCache[key]


def borielVersionNumber():
    """Solo el numero de version del compilador (p. ej. '1.19.0'), o '?' si no se puede saber."""
    match = re.search(r"\d+\.\d+(?:\.\d+)?", borielVersion() or "")
    return match.group(0) if match else "?"


def borielMinVersion():
    return ".".join(str(part) for part in BORIEL_MIN_VERSION)


def borielProblem():
    """None si Boriel esta listo; si no, "missing" (no esta en boriel_dist/) u "old" (anterior a la minima)."""
    if not findBorielTool("zxbc"):
        return "missing"
    match = re.match(r"(\d+)\.(\d+)", borielVersionNumber())
    if match and tuple(int(part) for part in match.groups()) < BORIEL_MIN_VERSION:
        return "old"
    return None
