# -*- coding: utf-8 -*-
"""
Gestión de proyectos: cada juego vive en projects/<nombre>/ con sus assets, sus textos
(langs/), sus opciones de consola (keys.cfg) y su dist/ con los compilados.

El proyecto activo se guarda en src/config.json ("project") y se puede forzar con la
variable de entorno ZXSGM_PROJECT. Las rutas se devuelven relativas a src/, que es el
directorio de trabajo que asumen todas las herramientas.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

# raiz del motor: la del repo o, en la version compilada (PyInstaller), la carpeta del ejecutable
FROZEN = getattr(sys, "frozen", False)
ROOT_FOLDER = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parents[2]
SRC_ROOT = ROOT_FOLDER / "src"
PROJECTS_FOLDER = ROOT_FOLDER / "projects"
BACKUPS_FOLDER = ROOT_FOLDER / "backups"  # versiones cerradas (nombre_vM_m_p.zip), fuera de la lista de proyectos
SETTINGS_FILE = ROOT_FOLDER / "src" / "config.json"
DEFAULT_PROJECT = "default_zx128"
# proyectos de plantilla (uno por plataforma): no se pueden borrar
TEMPLATE_PROJECTS = (DEFAULT_PROJECT, "default_next")
PROJECT_ENV = "ZXSGM_PROJECT"
# Plataforma de cada proyecto: "platform" en gameAttributes.json (sin el campo, zx128).
# El build usa la plataforma del proyecto activo para elegir runtime y compilador.
DEFAULT_PLATFORM = "zx128"
SUPPORTED_PLATFORMS = ("zx128", "next")

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")


class ProjectError(Exception):
    """Error de gestión de proyectos; 'key' es la clave de traducción del mensaje."""

    def __init__(self, key, name=""):
        super().__init__(f"{key}: {name}")
        self.key = key
        self.name = name


def listProjects():
    """Nombres de los proyectos existentes, con 'default_zx128' el primero."""
    if not PROJECTS_FOLDER.is_dir():
        return [DEFAULT_PROJECT]
    names = sorted(
        (p.name for p in PROJECTS_FOLDER.iterdir() if (p / "assets").is_dir()),
        key=str.lower,
    )
    if DEFAULT_PROJECT in names:
        names.remove(DEFAULT_PROJECT)
    return [DEFAULT_PROJECT] + names


def projectExists(name):
    return isValidProjectName(name) and (PROJECTS_FOLDER / name / "assets").is_dir()


def _backupPath(snapshot):
    """Version cerrada en backups/: el zip nombre_vM_m_p.zip o, si es antigua, la carpeta nombre_vM_m_p.
    None si no hay ninguna valida (con assets/)."""
    path = BACKUPS_FOLDER / f"{snapshot}.zip"
    if path.is_file():
        try:
            with zipfile.ZipFile(path) as archive:
                if any(entry.startswith("assets/") for entry in archive.namelist()):
                    return path
        except (OSError, zipfile.BadZipFile):
            pass
    path = BACKUPS_FOLDER / snapshot
    return path if (path / "assets").is_dir() else None


def listBackups(name=None):
    """Versiones cerradas (nombre_vM_m_p) de un proyecto guardadas en backups/, ordenadas.
    Por defecto, las del proyecto actual."""
    name = name or getCurrentProjectName()
    if not BACKUPS_FOLDER.is_dir():
        return []
    pattern = re.compile(rf"^{re.escape(name)}_v(\d+)_(\d+)_(\d+)$")
    found = {(tuple(int(g) for g in m.groups()), snapshot) for p in BACKUPS_FOLDER.iterdir()
             if (m := pattern.match(snapshot := p.name.removesuffix(".zip"))) and _backupPath(snapshot)}
    return [nombre for _, nombre in sorted(found)]


def getProjectPlatformName(name=None):
    """Plataforma del proyecto (o del activo): el campo "platform" de su gameAttributes.json."""
    path = PROJECTS_FOLDER / (name or getCurrentProjectName()) / "gameAttributes.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return DEFAULT_PLATFORM
    if not isinstance(data, dict):
        return DEFAULT_PLATFORM
    return data.get("platform", DEFAULT_PLATFORM)


def getCurrentProjectName():
    name = os.environ.get(PROJECT_ENV)
    if not name and SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r") as f:
                name = json.load(f).get("project")
        except Exception:
            name = None
    return name if projectExists(name) else DEFAULT_PROJECT


def getProjectFolder(name=None):
    """Carpeta del proyecto relativa a src/ (p. ej. ../projects/default_zx128)."""
    return Path("..", "projects", name or getCurrentProjectName())


def isValidProjectName(name):
    return bool(_NAME_RE.match(name or ""))


VERSION_FILE = "project.json"
DEFAULT_VERSION = (1, 0, 0)
_SEMVER_RE = re.compile(r"^(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})$")


def parseSemver(text):
    """(MAJOR, MINOR, PATCH) de un texto 'M.m.p', o None si no es semver."""
    match = _SEMVER_RE.match(str(text or "").strip())
    return tuple(int(part) for part in match.groups()) if match else None


def formatSemver(version):
    return ".".join(str(part) for part in version)


def snapshotName(name, version):
    """Carpeta de una version cerrada: nombre_v_M_m_p (p. ej. arcade_v1_2_0)."""
    return f"{name}_v" + "_".join(str(part) for part in version)


def _versionFile(name):
    return PROJECTS_FOLDER / (name or getCurrentProjectName()) / VERSION_FILE


def _readVersionData(name):
    try:
        with open(_versionFile(name), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def getProjectVersion(name=None):
    """Version semver del proyecto (MAJOR, MINOR, PATCH); 1.0.0 si no la tiene."""
    data = _readVersionData(name)
    value = data.get("version")
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return (value, 0, 0)  # formato antiguo: version entera N -> N.0.0
    return parseSemver(value) or DEFAULT_VERSION


def getProjectBuild(name=None):
    """Numero de compilacion (sube solo en cada compilacion correcta)."""
    try:
        return max(0, int(_readVersionData(name).get("build", 0)))
    except (TypeError, ValueError):
        return 0


def _writeVersionData(name, data):
    with open(_versionFile(name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def setProjectVersion(name, version):
    """Fija la version semver a mano (no sube sola); la compilacion no cambia."""
    if isinstance(version, str):
        parsed = parseSemver(version)
        if parsed is None:
            raise ProjectError("project_version_invalid", version)
        version = parsed
    data = _readVersionData(name)
    data["version"] = formatSemver(version)
    data["build"] = getProjectBuild(name)
    _writeVersionData(name, data)


def incrementBuildNumber(name=None):
    """Sube el numero de compilacion (lo llama build.py tras una compilacion correcta)."""
    name = name or getCurrentProjectName()
    data = _readVersionData(name)
    data["version"] = formatSemver(getProjectVersion(name))
    data["build"] = getProjectBuild(name) + 1
    _writeVersionData(name, data)
    return data["build"]


BUILDS_FOLDER = "builds"  # dentro de projects/<nombre>/: parametros de cada compilacion correcta
BUILD_PARAMETER_FILES = ("gameAttributes.json", "keys.cfg")
MAX_SAVED_BUILDS = 15     # se guardan las ultimas; las mas antiguas se borran solas


def _buildsFolder(name):
    return PROJECTS_FOLDER / (name or getCurrentProjectName()) / BUILDS_FOLDER


def saveBuildParameters(name, build):
    """Copia los parametros del proyecto (gameAttributes.json, keys.cfg) en builds/build_N tras una compilacion correcta."""
    name = name or getCurrentProjectName()
    target = _buildsFolder(name) / f"build_{build}"
    target.mkdir(parents=True, exist_ok=True)
    for fileName in BUILD_PARAMETER_FILES:
        source = PROJECTS_FOLDER / name / fileName
        if source.is_file():
            shutil.copy2(source, target / fileName)
    for old in listBuildParameters(name)[MAX_SAVED_BUILDS:]:
        deleteBuildParameters(old, name)
    return target


def deleteBuildParameters(build, name=None):
    """Borra los parametros guardados de la compilacion 'build'."""
    shutil.rmtree(_buildsFolder(name) / f"build_{build}", ignore_errors=True)


def listBuildParameters(name=None):
    """Numeros de compilacion con parametros guardados, del mas reciente al mas antiguo."""
    folder = _buildsFolder(name)
    if not folder.is_dir():
        return []
    numbers = [int(m.group(1)) for p in folder.iterdir()
               if p.is_dir() and (m := re.match(r"^build_(\d+)$", p.name))]
    return sorted(numbers, reverse=True)


def restoreBuildParameters(build, name=None):
    """Vuelve a poner los parametros guardados de la compilacion 'build'. No compila: hay que volver a compilar."""
    name = name or getCurrentProjectName()
    source = _buildsFolder(name) / f"build_{build}"
    if not source.is_dir():
        raise ProjectError("project_build_not_found", str(build))
    for fileName in BUILD_PARAMETER_FILES:
        if (source / fileName).is_file():
            shutil.copy2(source / fileName, PROJECTS_FOLDER / name / fileName)


def closeProjectVersion(name):
    """Cierra la version actual: comprime el proyecto en backups/nombre_vM_m_p.zip. La version del proyecto
    no cambia (se indica a mano). Devuelve el nombre de la copia (sin .zip)."""
    if not projectExists(name):
        raise ProjectError("project_not_found", name)
    snapshot = snapshotName(name, getProjectVersion(name))
    if (BACKUPS_FOLDER / f"{snapshot}.zip").exists() or (BACKUPS_FOLDER / snapshot).exists():
        raise ProjectError("project_version_exists", snapshot)
    with tempfile.TemporaryDirectory() as temp:
        copy = _copyProject(PROJECTS_FOLDER / name, Path(temp) / snapshot, keepVersion=True)
        shutil.make_archive(str(BACKUPS_FOLDER / snapshot), "zip", root_dir=copy)
    return snapshot


def restoreBackup(snapshot, name):
    """Clona una version cerrada de backups/ (zip o carpeta) a projects/<name>. Conserva su version y compilacion."""
    if not isValidProjectName(name):
        raise ProjectError("project_invalid_name", name)
    source = _backupPath(snapshot)
    if not source:
        raise ProjectError("project_not_found", snapshot)
    target = PROJECTS_FOLDER / name
    if target.exists():
        raise ProjectError("project_exists", name)
    if source.is_dir():
        return _copyProject(source, target, keepVersion=True)
    try:
        with zipfile.ZipFile(source) as archive:
            archive.extractall(target)
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    (target / "dist").mkdir(exist_ok=True)
    return target


def _copyProject(source, target, keepVersion):
    """Copia una carpeta de proyecto sin sus compilados. Sin keepVersion, la copia empieza en 1.0.0 / build 0."""
    def ignore(folder, entries):
        # dist/ se crea vacío y las sesiones de Tiled son locales a cada proyecto
        ignored = {e for e in entries if e.endswith(".tiled-session")}
        if Path(folder) == source:
            # dist/ y builds/ (parametros de compilaciones) no se copian
            ignored |= {e for e in ("dist", BUILDS_FOLDER) if e in entries}
        return ignored

    shutil.copytree(source, target, ignore=ignore)
    (target / "dist").mkdir(exist_ok=True)
    if not keepVersion:
        _writeVersionData(target.name, {"version": formatSemver(DEFAULT_VERSION), "build": 0})
    return target


def createProject(name, source=DEFAULT_PROJECT, keepVersion=False):
    """Crea projects/<name> copiando projects/<source> (sin sus compilados). Un proyecto nuevo o clonado
    empieza en la version 1.0.0 y compilacion 0 (keepVersion: conserva ambas)."""
    if not isValidProjectName(name):
        raise ProjectError("project_invalid_name", name)
    if (PROJECTS_FOLDER / name).exists():
        raise ProjectError("project_exists", name)
    if not projectExists(source):
        raise ProjectError("project_not_found", source)
    return _copyProject(PROJECTS_FOLDER / source, PROJECTS_FOLDER / name, keepVersion)


def cloneProject(source, name, platform=None):
    """Copia completa de un proyecto (assets, textos, atributos...) sin sus compilados.
    Con otra plataforma, la copia pasa a ella y toma de su plantilla (default_<platform>)
    todos los ficheros de assets/ que no tenga; los que ya tiene no se tocan."""
    target = createProject(name, source)
    if platform and platform != getProjectPlatformName(source):
        template = PROJECTS_FOLDER / f"default_{platform}"
        if not template.is_dir():
            raise ProjectError("project_not_found", template.name)
        shutil.copytree(template / "assets", target / "assets", dirs_exist_ok=True,
                        copy_function=lambda src, dst: os.path.exists(dst) or shutil.copy2(src, dst),
                        ignore=lambda folder, entries: {e for e in entries if e.endswith(".tiled-session")})
        path = target / "gameAttributes.json"
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["platform"] = platform
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    return target


def deleteProject(name):
    if name in TEMPLATE_PROJECTS:
        raise ProjectError("project_cannot_delete_default", name)
    if not projectExists(name):
        raise ProjectError("project_not_found", name)
    shutil.rmtree(PROJECTS_FOLDER / name)
