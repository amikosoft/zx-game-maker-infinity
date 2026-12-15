# Desarrollo de ZX Infini7y

Esta guía es para trabajar sobre el propio motor (el lanzador y los scripts de compilación en Python). Para crear juegos basta con la versión descargada de las [releases](https://github.com/amikosoft/zx-game-maker-infinity/releases) (ver el [README](README.md)).

## Entorno

Necesitas Python 3 (la versión compilada se genera con 3.13).

- Linux y macOS: ejecuta `./install.sh` y después `./zxsgm.linux.sh` o `./zxsgm.macos.sh`
- Windows: ejecuta `install.windows.bat` y después `zxsgm.windows.bat`

El instalador crea el entorno virtual en `src/venv` e instala `src/requirements.txt`. En Linux con X11, la interfaz necesita la librería del sistema `libxcb-cursor` (el instalador avisa si falta).

Igual que en la versión descargada, necesitas:

- [Tiled](https://www.mapeditor.org/) en el `PATH` (en Windows, en `Program Files\Tiled`).
- Boriel ZX Basic 1.19 o superior: descarga la distribución en binario desde las [descargas de Boriel](https://zxbasic.readthedocs.io/en/latest/archive/) y descomprímela en `boriel_dist/<sistema>` (`linux`, `windows` o `macos`), de forma que quede `boriel_dist/<sistema>/zxbc`. No va en `requirements.txt` ni en el repositorio. El lanzador también puede descargarlo e instalarlo: descarga la versión `BORIEL_PACKAGE_VERSION` (1.19.0) de las URL de `BORIEL_PACKAGES` (`src/builder/BorielTools.py`); para pasar a otra versión de Boriel basta con cambiar `BORIEL_PACKAGE_VERSION`.

## Estructura

- `src/launcher.py`: el lanzador (PySide6).
- `src/build.py` y `src/build-graphics.py`: compilan el juego del proyecto activo y generan tiles y sprites para Tiled. El lanzador los ejecuta con `src/scripts/make-game` y `make-graphics` (`.sh` o `.ps1`).
- `src/builder/`: el resto del código de compilación y los editores.
- `src/bin/`: scripts del build (`tiled-build.py`, `check-memory.py`, `memoryImageGenerator.py`) y herramientas nativas (zx0, salvador, Spectral).
- `src/targets/zx128/` y `src/targets/next/`: el código BASIC del juego para cada máquina.
- `src/ui/`: textos de Quick Info e interfaz.
- `projects/`: los proyectos; en el repositorio solo van las plantillas `default_zx128` y `default_next`.
- `src/zxinfinity.py`: punto de entrada de la versión compilada (ver abajo).

## Documentación

La documentación está en `docs/`, en Markdown normal (sin mkdocs): GitHub la muestra tal cual y el lanzador la enseña en Soporte → Docs. El índice es `docs/README.md`: cada `##` es una sección y cada enlace `- [Título](pagina.md)`, una página, en ese orden. Una página nueva hay que añadirla ahí para que salga en el lanzador. Las imágenes van en `docs/images/` o `docs/imgs/`, con rutas relativas al `.md`.

`docs/referencia-atributos.md` se genera a partir del catálogo de atributos (`src/builder/MapProperties.py`): no se edita a mano. El lanzador la genera al vuelo, así que siempre está al día; el fichero (el que se ve en GitHub) hay que regenerarlo al cambiar el catálogo, desde `src/`:

```sh
python -m builder.AttributesReference
```

## Versión compilada

La versión que se publica no necesita Python: se genera con PyInstaller a partir de `packaging/zxinfinity.spec`. Crea una carpeta `ZXInfini7y/` con:

- `ZXInfini7y`: el lanzador.
- `zxinfinity`: versión de consola que hace el build (`zxinfinity build`, `zxinfinity graphics`) y las herramientas de Python que antes se llamaban desde el venv (`bin2tap`, `tapsplit`, `tap2sna`, los scripts de `src/bin/`).
- `_internal/`: Python y las librerías.
- `src/` sin el código Python, las plantillas de `projects/`, `docs/`, `configuration.toml`, `README.md`, `LICENSE` y una carpeta `boriel_dist/<sistema>` vacía.

Todo el código funciona igual desde el venv y compilado:

- Las rutas del motor salen de `ROOT_FOLDER` y `SRC_ROOT` (`src/configuration/project.py`), no de `__file__`.
- Las herramientas de Python se llaman con `toolCommand` / `toolShell` (`src/builder/PythonTools.py`) y los scripts del motor con `runPythonScript` (`src/builder/helper.py`).
- Una herramienta o un script nuevo que se ejecute como proceso aparte hay que añadirlo a `src/zxinfinity.py` y, si es un script, a `SCRIPTS` en `packaging/zxinfinity.spec`.
- Si una librería nueva usa ficheros de datos (fuentes, plantillas...), hay que añadirla a `collect_all` en el `.spec`.

Para generarla en local, en el venv:

```sh
pip install pyinstaller
pyinstaller --noconfirm --distpath release --workpath build-pyinstaller packaging/zxinfinity.spec
```

Sale en `release/ZXInfini7y/`. Para probarla, copia dentro tu `boriel_dist/<sistema>`.

## Releases

El workflow `.github/workflows/release.yml` genera la versión compilada de Linux (Ubuntu 22.04) y de Windows:

- A mano (Actions → Build release → Run workflow): los ficheros quedan como artifacts de la ejecución.
- Al subir una etiqueta `v*` (por ejemplo `v7.0.0`): además crea la release de GitHub con `ZXInfini7y-linux.tar.gz` y `ZXInfini7y-windows.zip`.

macOS está desactivado: no hay binarios de zx0 ni salvador para macOS en `src/bin/`.

## Licencia

Las modificaciones del motor se publican bajo la [GNU AFFERO GENERAL PUBLIC LICENSE](LICENSE).
