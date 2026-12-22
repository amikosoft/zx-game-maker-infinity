"""Compilador Boriel ZX Basic: la distribucion en binario de Boriel en boriel_dist/<sistema>/ (no va en el motor;
el lanzador la descarga de BORIEL_PACKAGES o el usuario de BORIEL_DOWNLOADS). Hace falta la version
BORIEL_MIN_VERSION o superior."""
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile

from configuration.project import ROOT_FOLDER

BORIEL_DIST_FOLDER = ROOT_FOLDER / "boriel_dist"
BORIEL_MIN_VERSION = (1, 19)
BORIEL_DOWNLOADS = "https://zxbasic.readthedocs.io/en/latest/archive/"
# version que descarga el lanzador (Descargar e instalar): para pasar a otra, basta con cambiarla aqui.
# El paquete de macOS no es binario: necesita Python 3.10+ instalado en el sistema.
BORIEL_PACKAGE_VERSION = "1.19.0"
BORIEL_PACKAGES = {
    "linux": "https://www.boriel.com/files/zxb/zxbasic-{version}-linux64.tar.gz",
    "windows": "https://www.boriel.com/files/zxb/zxbasic-{version}-win32.zip",
    "macos": "https://www.boriel.com/files/zxb/zxbasic-{version}-macos.tar.gz",
}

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


def borielPackage():
    """URL del paquete de Boriel (BORIEL_PACKAGE_VERSION) de este sistema para Descargar e instalar, o None."""
    url = BORIEL_PACKAGES.get(_platformFolder())
    return url.format(version=BORIEL_PACKAGE_VERSION) if url else None


def installBoriel(progress=None):
    """Descarga el paquete de Boriel de este sistema y lo deja en boriel_dist/<sistema>/ (sustituye al que hubiera
    solo si todo va bien). progress(hecho, total) durante la descarga (total 0 si no se sabe) y progress(-1, 0) al
    empezar a descomprimir. Devuelve el problema
    que quede (borielProblem) y lanza una excepcion si la descarga o el paquete fallan."""
    url = borielPackage()
    if not url:
        raise RuntimeError("No package for this system")
    BORIEL_DIST_FOLDER.mkdir(parents=True, exist_ok=True)
    work = tempfile.mkdtemp(prefix="boriel-", dir=BORIEL_DIST_FOLDER)
    try:
        archive = os.path.join(work, url.rsplit("/", 1)[-1])
        request = urllib.request.Request(url, headers={"User-Agent": "ZXInfini7y"})
        with urllib.request.urlopen(request, timeout=60) as response, open(archive, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
        if progress:
            progress(-1, 0)
        unpacked = os.path.join(work, "unpacked")
        if archive.endswith(".zip"):
            with zipfile.ZipFile(archive) as package:
                package.extractall(unpacked)
        else:
            with tarfile.open(archive) as package:
                package.extractall(unpacked, filter="data")
        # el paquete trae una carpeta (zxbasic/): zxbc tiene que quedar directamente en boriel_dist/<sistema>/
        entries = os.listdir(unpacked)
        root = os.path.join(unpacked, entries[0]) if len(entries) == 1 else unpacked
        if not os.path.isfile(os.path.join(root, "zxbc" + (".exe" if os.name == "nt" else ""))):
            raise RuntimeError("zxbc not found in " + url)
        target = borielFolder()
        old = os.path.join(work, "old")
        if target.exists():
            shutil.move(str(target), old)
        try:
            shutil.move(root, str(target))
        except Exception:
            if os.path.exists(old):
                shutil.move(old, str(target))  # deja la version de antes
            raise
    finally:
        shutil.rmtree(work, ignore_errors=True)
    _versionCache.clear()
    return borielProblem()
