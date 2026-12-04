import os
import platform
import subprocess
from pathlib import Path

# Raiz del proyecto: src/builder/BorielTools.py -> ../..
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BORIEL_DIST_FOLDER = PROJECT_ROOT / "boriel_dist"


def _platformFolder():
    if os.name == "nt":
        return "windows"
    if platform.system() == "Darwin":
        return "macos"
    return "linux"


def findBorielTool(name):
    """Devuelve la ruta de una herramienta de Boriel (zxbc, zxbasm, zxbpp).

    Si existe boriel_dist/<sistema>/<herramienta> (la distribucion en binario de Boriel,
    p. ej. la 1.19 con su Python incluido o la 2.0) se usa esa; si no, se devuelve el
    nombre tal cual para usar la del entorno de Python (paquete zxbasic de requirements.txt).
    """
    executable = name + (".exe" if os.name == "nt" else "")
    candidate = BORIEL_DIST_FOLDER / _platformFolder() / executable
    if candidate.is_file():
        return str(candidate)
    return name


def borielToolForShell(name):
    """Igual que findBorielTool, pero entrecomillado para usar en una orden de shell."""
    tool = findBorielTool(name)
    if tool == name:
        return tool
    return '"' + tool + '"'


def borielVersion():
    """Texto de version del compilador que se va a usar (p. ej. 'zxbc 2.0.0')."""
    try:
        result = subprocess.run([findBorielTool("zxbc"), "--version"], capture_output=True, text=True)
        return (result.stdout or result.stderr).strip().splitlines()[0]
    except Exception:
        return "zxbc (version desconocida)"


def borielVersionNumber():
    """Solo el numero de version del compilador (p. ej. '2.0.0'), o '?' si no se puede saber."""
    parts = borielVersion().split()
    return parts[-1] if len(parts) >= 2 and parts[-1][0].isdigit() else "?"
