"""Emulador de ZX Spectrum Next para probar los .nex del proyecto (CSpect).

Orden de deteccion (el primero que exista gana):
  1. "emulators": {"next": "<ruta>"} en src/config.json (ruta a CSpect.exe o a un ejecutable cspect)
  2. emulators/CSpect/CSpect.exe del repositorio, con "mono" si esta en el PATH y si no "wine"
  3. un ejecutable "cspect" en el PATH

Uso (desde src/):
  python -m builder.NextEmulator              muestra que emulador se detecta
  python -m builder.NextEmulator fichero.nex  lo abre en CSpect (no espera a que se cierre)
"""
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_FOLDER = Path(__file__).resolve().parents[2]
SETTINGS_FILE = ROOT_FOLDER / "src" / "config.json"
CSPECT_FOLDER = ROOT_FOLDER / "emulators" / "CSpect"
CSPECT_EXE = "CSpect.exe"
# opciones de CSpect: Next, ventana x2, sin sonido ni SD (los .nex del build son autocontenidos)
CSPECT_ARGS = ["-zxnext", "-w2"]


def _settingsPath():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, ValueError):
        return None
    emulators = settings.get("emulators", {}) if isinstance(settings, dict) else {}
    path = emulators.get("next") if isinstance(emulators, dict) else None
    return path or None


def _commandFor(path):
    """Comando base (lista) para lanzar la ruta dada: .exe con mono/wine, o ejecutable directo."""
    path = Path(path)
    if path.suffix.lower() == ".exe" and platform.system() != "Windows":
        for runner in ("mono", "wine"):
            found = shutil.which(runner)
            if found:
                return [found, str(path)]
        return None
    return [str(path)]


def detectEmulator():
    """Devuelve (origen, comando base) del emulador, o None si no hay ninguno."""
    configured = _settingsPath()
    if configured:
        command = _commandFor(configured)
        if command and Path(configured).exists():
            return "config.json", command
        print(f"AVISO: emulators.next en src/config.json no existe o no se puede lanzar: {configured}")

    exe = CSPECT_FOLDER / CSPECT_EXE
    if exe.is_file():
        command = _commandFor(exe)
        if command:
            return "emulators/CSpect", command

    native = shutil.which("cspect")
    if native:
        return "PATH", [native]
    return None


def nextCommand(nexFile):
    """Lista de argumentos para abrir un .nex en el emulador detectado, o None si no hay emulador."""
    detected = detectEmulator()
    if detected is None:
        return None
    _, base = detected
    return base + CSPECT_ARGS + [str(nexFile)]


def launch(nexFile):
    """Abre el .nex en el emulador sin esperar a que se cierre. Devuelve False si no hay emulador."""
    command = nextCommand(nexFile)
    if command is None:
        return False
    cwd = Path(command[1]).parent if len(command) > 1 and Path(command[1]).suffix.lower() == ".exe" else None
    subprocess.Popen(command, cwd=str(cwd) if cwd else None, start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def main(argv):
    if len(argv) == 1:
        detected = detectEmulator()
        if detected is None:
            print("No se ha encontrado emulador de Next (CSpect). Configura emulators.next en src/config.json.")
            return 1
        origin, command = detected
        print(f"Emulador de Next: {' '.join(command)}  (origen: {origin})")
        return 0
    nexFile = Path(argv[1]).resolve()
    if not nexFile.is_file():
        print(f"No existe el fichero: {nexFile}")
        return 1
    if not launch(nexFile):
        print("No se ha encontrado emulador de Next (CSpect). Configura emulators.next en src/config.json.")
        return 1
    print(f"Abriendo {nexFile.name} en el emulador de Next...")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
