"""Punto de entrada de la version compilada (PyInstaller): un solo programa que hace de lanzador, de build
y de cada herramienta de Python que el motor ejecutaba desde el venv.

  zxinfinity                         el lanzador
  zxinfinity build [-v]              compila el juego del proyecto activo (build.py)
  zxinfinity graphics                genera tiles y sprites para Tiled (build-graphics.py)
  zxinfinity sprites-preview         vista previa de los sprites (sprites-preview.py)
  zxinfinity bin/<script>.py ...     un script del motor (tiled-build, check-memory, memoryImageGenerator)
  zxinfinity bin2tap|tapsplit|tap2sna ...

Se ejecuta desde src/ (el lanzador cambia a esa carpeta y los scripts que lanza heredan el directorio).
En desarrollo tambien funciona con el Python del venv: python zxinfinity.py build
"""
import os
import runpy
import sys
from pathlib import Path

# numpy (matplotlib, PIL...) usa OpenBLAS, que reserva un bufer por hilo/nucleo al importarse: en Windows con
# muchos nucleos o poca memoria falla ("Memory allocation still failed"). El motor no hace algebra pesada.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

# scripts del motor: en la version compilada van dentro del paquete (sys._MEIPASS), si no junto a este fichero
BUNDLE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
SCRIPTS = {"build": "build.py", "graphics": "build-graphics.py", "music": "build-music.py", "sprites-preview": "sprites-preview.py"}


def runScript(path, args):
    sys.argv = [str(path)] + args
    runpy.run_path(str(path), run_name="__main__")


def scriptPath(name):
    """Script del motor por su ruta (bin/check-memory.py, ../src/bin/memoryImageGenerator.py...): el fichero si
    existe o, en la version compilada, el del paquete (en su raiz o en bin/)."""
    local = Path(name)
    if local.is_file():
        return local
    bundled = BUNDLE / local.parent.name / local.name
    return bundled if bundled.is_file() else BUNDLE / local.name


def tapsplit(args):
    import argparse
    from zxtaputils import tapsplit as split
    parser = argparse.ArgumentParser(prog="tapsplit")
    parser.add_argument("tapfile")
    parser.add_argument("--outdir", default=None)
    split.tapsplit(parser.parse_args(args))


def tap2sna(args):
    from skoolkit import SkoolKitError, error, tap2sna as tool
    try:
        tool.main(args)
    except SkoolKitError as e:
        error(e.args[0])


def entryPoint(module, args):
    """Herramienta con main() que lee sys.argv (bin2tap)."""
    import importlib
    sys.argv = [module] + args
    return importlib.import_module(module).main()


TOOLS = {
    "bin2tap": lambda args: entryPoint("zxbin2tap.cli", args),
    "tapsplit": tapsplit,
    "tap2sna": tap2sna,
}


def main():
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("launcher", [])
    if command == "launcher":
        runpy.run_module("launcher", run_name="__main__")
    elif command in SCRIPTS:
        runScript(BUNDLE / SCRIPTS[command], args)
    elif command.endswith(".py"):
        runScript(scriptPath(command), args)
    elif command in TOOLS:
        sys.exit(TOOLS[command](args))
    else:
        sys.exit(f"zxinfinity: orden desconocida «{command}»")


def restoreLibraryPath():
    """En Linux, el ejecutable compilado pone LD_LIBRARY_PATH en sus librerias (_internal/) y los programas
    externos (Tiled, emuladores, juegos) lo heredarian, cargando el Qt del paquete en vez del suyo. Se deja
    como estaba (el proceso actual ya cargo sus librerias; zxinfinity lo vuelve a poner al lanzarse)."""
    if not getattr(sys, "frozen", False):
        return
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is not None:
        os.environ["LD_LIBRARY_PATH"] = original
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)


if __name__ == "__main__":
    restoreLibraryPath()
    # Windows: la salida va a la consola del lanzador (QProcess); que no se pierdan acentos
    for stream in (sys.stdout, sys.stderr):
        if stream and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    main()
