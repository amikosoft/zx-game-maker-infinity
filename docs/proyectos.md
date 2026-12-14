# Gestión de proyectos

Cada juego es un proyecto. Todo se gestiona desde el menú **Proyecto** del lanzador, y el proyecto activo aparece en el panel izquierdo y en Soporte → Info Rápida.

## Qué hay en un proyecto

Cada proyecto vive en su carpeta `projects/<nombre>/`:

| Carpeta o fichero | Contenido |
|---|---|
| `assets/` | Gráficos y mapa (`map/`), pantallas (`screens/`), efectos de sonido (`fx/`) y música (`music/`) |
| `langs/` | Textos del juego en cada idioma |
| `gameAttributes.json` | Los atributos del juego (Juego → Atributos del Juego) |
| `keys.cfg` | Las opciones del modo consola |
| `project.json` | La versión del proyecto y su número de compilación |
| `dist/` | Los ficheros del juego compilado (`.tap`, `.tzx`, `.z80`, ejecutables... o `.nex` en Next): ver [Compilación y ficheros del juego](compilacion.md) |
| `builds/` | Los parámetros de cada compilación correcta (ver [Compilaciones guardadas](#compilaciones-guardadas)) |

## Plantillas

Hay un proyecto de plantilla por cada motor: **default_zx128** (ZX Spectrum 128K) y **default_next** (ZX Spectrum Next). Los proyectos nuevos se crean a partir de ellas y no se pueden borrar.

## Cambiar de proyecto

En **Proyecto → Proyectos** se elige el proyecto con el que trabajar. Al cambiar, el lanzador se reinicia. No se puede cambiar mientras se compila.

## Nuevo proyecto

**Proyecto → Nuevo proyecto...** pide en una sola ventana:

* **Nombre**: letras, números, `-` y `_`; máximo 40 caracteres, empezando por letra o número.
* **Motor**: ZX Spectrum 128K o ZX Spectrum Next (ver [Motor ZX Spectrum Next](next.md)).

El proyecto se copia de la plantilla de ese motor y empieza en la versión 1.0.0, compilación 0.

## Clonar el proyecto actual

**Proyecto → Clonar proyecto actual...** hace una copia con otro nombre: se copian sus assets, textos y atributos, pero no los compilados. La copia empieza en la versión 1.0.0.

Si al clonar se elige otro motor, la copia pasa a ese motor y los ficheros de `assets/` que le falten se toman de su plantilla (los que ya tiene no se tocan). Revisa después los gráficos: cada motor usa sus propios formatos.

## Versiones

El menú muestra la versión del proyecto y su número de compilación, por ejemplo *Versión 1.2.0 (compilación 14)*:

* El **número de compilación** sube solo con cada compilación correcta.
* La **versión** (MAYOR.MENOR.PARCHE, por ejemplo 1.2.0) se cambia a mano con **Establecer versión...**.

### Cerrar versión

**Cerrar versión (vX.Y.Z)...** guarda una copia del proyecto, sin los compilados, en `backups/<nombre>_vX_Y_Z.zip`. Sirve para conservar el estado de una versión publicada. La versión del proyecto no cambia: fija a mano la siguiente cuando empieces a trabajar en ella. No se puede cerrar dos veces la misma versión.

### Versiones cerradas

**Versiones cerradas** lista las copias de `backups/` del proyecto actual. Al elegir una, se crea un proyecto nuevo a partir de ella (con el nombre que indiques), que conserva su versión y su número de compilación.

## Compilaciones guardadas

Tras cada compilación correcta se guardan los parámetros del proyecto (`gameAttributes.json` y `keys.cfg`) en `builds/build_<número>`. Desde **Compilaciones guardadas** se puede, para cada compilación:

* **Restaurar** sus parámetros: sustituyen a los actuales. Para obtener ese juego hay que volver a compilar.
* **Borrar** sus parámetros guardados.

**Borrar todas** borra los parámetros de todas las compilaciones del proyecto.

## Borrar el proyecto actual

**Proyecto → Borrar proyecto actual...** borra el proyecto con todos sus assets y compilados (no se puede deshacer) y vuelve a la plantilla de 128K. Las plantillas no se pueden borrar.
