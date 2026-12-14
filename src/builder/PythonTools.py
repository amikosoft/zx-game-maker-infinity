"""Herramientas de Python (bin2tap, tapsplit, tap2sna) y scripts del motor (bin/*.py).

En desarrollo se usan las del venv. En la version compilada (PyInstaller) no hay Python: todo lo hace
el ejecutable zxinfinity, con el nombre de la herramienta como primer argumento (ver zxinfinity.py).
"""
import os
import sys
from pathlib import Path

from configuration.project import FROZEN

# ejecutable de consola de la version compilada (el del lanzador, ZXInfini7y, no tiene salida de texto en Windows)
CLI_EXE = str(Path(sys.executable).with_name("zxinfinity" + (".exe" if os.name == "nt" else ""))) if FROZEN else None


def toolCommand(name):
    """Orden (lista de argumentos) para ejecutar una herramienta de Python por su nombre."""
    return [CLI_EXE, name] if FROZEN else [name]


def toolShell(name):
    """Igual que toolCommand, como texto para una orden de shell."""
    return f'"{CLI_EXE}" {name}' if FROZEN else name


def pythonExecutable():
    """El interprete que ejecuta los scripts del motor: el del venv o, compilado, zxinfinity."""
    return CLI_EXE if FROZEN else sys.executable
