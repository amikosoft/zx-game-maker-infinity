# -*- mode: python ; coding: utf-8 -*-
# Version compilada de ZX Infini7y (sin Python instalado): pyinstaller packaging/zxinfinity.spec
# Sale en dist/ZXInfini7y/ (o en --distpath) con la misma estructura que el repo:
#   ZXInfini7y (lanzador), zxinfinity (consola: build y herramientas), _internal/ (Python y librerias),
#   src/ (codigo BASIC, ui, bin...), projects/ (plantillas), docs/, configuration.toml, README.md, LICENSE
import os
import shutil
import sys

from PyInstaller.utils.hooks import collect_all

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "src")
WINDOWS = os.name == "nt"

# scripts del motor que zxinfinity ejecuta (van dentro del paquete; se analizan para incluir lo que importan)
SCRIPTS = ["build.py", "build-graphics.py", "build-music.py", "sprites-preview.py",
           "bin/tiled-build.py", "bin/check-memory.py", "bin/memoryImageGenerator.py"]

datas = [(os.path.join(SRC, script), os.path.dirname(script) or ".") for script in SCRIPTS]
binaries = []
hiddenimports = ["launcher"]
# herramientas de pip que el build llamaba por consola (Boriel no: va aparte, en boriel_dist/)
# pyfiglet, por sus fuentes (el banner del log), y markdown, que carga sus extensiones por nombre (visor de la docu)
for package in ("skoolkit", "zxbin2tap", "zxtaputils", "pyfiglet", "markdown"):
    packageDatas, packageBinaries, packageImports = collect_all(package)
    datas += packageDatas
    binaries += packageBinaries
    hiddenimports += packageImports

a = Analysis(
    [os.path.join(SRC, "zxinfinity.py")] + [os.path.join(SRC, script) for script in SCRIPTS],
    pathex=[SRC],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "cv2"],
)
pyz = PYZ(a.pure)
# los dos ejecutables arrancan solo zxinfinity.py (los demas scripts se analizan, pero no se ejecutan al arrancar)
scripts = [entry for entry in a.scripts if entry[0] == "zxinfinity" or entry[0].startswith("pyi_rth")]


def executable(name, console):
    return EXE(pyz, scripts, [], exclude_binaries=True, name=name, console=console,
               icon=os.path.join(SRC, "ui", "icon.ico") if WINDOWS and os.path.exists(os.path.join(SRC, "ui", "icon.ico")) else None)


# ZXInfini7y: el lanzador (sin consola en Windows); zxinfinity: build y herramientas, con salida de texto
coll = COLLECT(executable("ZXInfini7y", console=False), executable("zxinfinity", console=True),
               a.binaries, a.datas, name="ZXInfini7y")

# ------------------------------------------------------------------ ficheros del motor junto al ejecutable
TARGET = os.path.join(DISTPATH, "ZXInfini7y")
# src/ sin el Python (va compilado), el venv ni lo que genera cada compilacion o cada usuario
SRC_IGNORE_PATTERNS = ["*.py", "venv", "__pycache__", "scripts", "config.json", "requirements.txt",
                       ".Spectral", "Spectral.sav", "*.tiled-session"]
if sys.platform == "darwin":
    # no hay Spectral para macOS: el build no hace los ejecutables del juego (build.py) y no hacen falta
    SRC_IGNORE_PATTERNS += ["spectral*", "Spectral*"]
SRC_IGNORE = shutil.ignore_patterns(*SRC_IGNORE_PATTERNS)
shutil.copytree(SRC, os.path.join(TARGET, "src"), ignore=SRC_IGNORE, dirs_exist_ok=True)
for folder in ("output", "dist"):
    shutil.rmtree(os.path.join(TARGET, "src", folder), ignore_errors=True)
    os.makedirs(os.path.join(TARGET, "src", folder))
# proyectos de plantilla, sin compilados ni parametros guardados
for project in ("default_zx128", "default_next"):
    target = os.path.join(TARGET, "projects", project)
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "projects", project), target,
                    ignore=shutil.ignore_patterns("builds", "*.tiled-session"))
    shutil.rmtree(os.path.join(target, "dist"), ignore_errors=True)
    os.makedirs(os.path.join(target, "dist"))
# Boriel no va en el paquete: carpeta vacia donde descomprimirlo (el lanzador avisa si no esta)
platformFolder = "windows" if WINDOWS else "macos" if sys.platform == "darwin" else "linux"
os.makedirs(os.path.join(TARGET, "boriel_dist", platformFolder), exist_ok=True)
# documentacion (Soporte > Docs la muestra dentro del launcher)
shutil.rmtree(os.path.join(TARGET, "docs"), ignore_errors=True)
shutil.copytree(os.path.join(ROOT, "docs"), os.path.join(TARGET, "docs"))
for name in ("configuration.toml", "README.md", "LICENSE"):
    shutil.copy2(os.path.join(ROOT, name), TARGET)
