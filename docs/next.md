# Motor ZX Spectrum Next

Además de ZX Spectrum 128K, el motor genera juegos para ZX Spectrum Next. El juego es el mismo (mapa de Tiled, atributos, textos, sonidos y música), pero los gráficos y las pantallas aprovechan el color del Next.

## Crear un proyecto para Next

* **Proyecto nuevo**: en **Proyecto → Nuevo proyecto...** elige el motor *ZX Spectrum Next*. Se copia de la plantilla **default_next**.
* **Pasar un proyecto de 128K a Next**: en **Proyecto → Clonar proyecto actual...** elige el motor *ZX Spectrum Next*. La copia toma de la plantilla de Next los ficheros que le falten; revisa después los gráficos y las pantallas.

Ver [Gestión de proyectos](proyectos.md).

## Compilar y probar

**Compilar Juego** funciona igual que en 128K, pero genera un fichero `.nex` en `dist/` (no hay `.tap`, `.z80` ni ejecutables). Las opciones *Jugar Normal / RF / Experimental* son sólo de 128K.

Para probarlo se usa **Ejecutar en emulador**, con el emulador CSpect. Configúralo en **Configuración → Herramientas externas** (emulador de Next); `{file}` es el `.nex` compilado. Por ejemplo, en Linux con wine:

```
wine CSpect.exe -zxnext -w2 "{file_inverted}"
```

El visor de **Memoria** muestra una gráfica por cada banco del `.nex` con lo que ocupa cada parte del juego.

## Gráficos

En Next, los tiles y los sprites salen de los PNG de `assets/map/` (en 128K, de los `.zxp`):

| Fichero | Contenido |
|---|---|
| `tiles.png` | Tiles de 8x8 a todo color (hasta 256 tiles) |
| `darktiles.png` | Los mismos tiles en su versión oscura (pantallas oscuras) |
| `sprites.png` | Sprites de 16x16 (hasta 128) |
| `sprites_alt.png` | Sprites alternativos |
| `bullet.png`, `sword.png`... | Balas y espada (8x8), con los mismos fotogramas que su `.zxp`; sin PNG se pintan en blanco |

Ten en cuenta:

* Cada color se redondea a la paleta del Next (3 bits por canal).
* Los tiles normales y los oscuros comparten paleta: hasta 256 colores entre los dos.
* Cada hoja de sprites puede tener hasta 15 colores, más el transparente (los píxeles con transparencia).
* Los tiles de delante (entre *front* y *front_end* en Tiled) se pintan por encima de los sprites, salvo su color negro, para que el sprite se vea por los huecos.
* Los tiles con FLASH en su atributo de `tiles.zxp` parpadean como en 128K (atributo **nextTileFlash**). Sólo los tiles de 2 colores.

En **Herramientas → Gráficos** se elige si ver el `.zxp` o el PNG, y se puede crear (o rehacer) el PNG a partir del `.zxp`.

## Pantallas

Las pantallas del juego (título, final, HUD...) se muestran a todo color. Se usa el PNG de `assets/screens/`, de 256x192 y hasta 256 colores (si tiene más, se reducen). Las variantes de idioma y de modo consola se nombran igual que en 128K (`title_es.png`, `title_console.png`...).

Si una pantalla sólo tiene `.scr`, al compilar se crea su PNG una vez (con los colores del Spectrum) y a partir de ahí se usa el PNG, que puedes editar. En **Herramientas → Pantallas (SCR)** se puede crear o rehacer el PNG de una pantalla a partir de su `.scr`.

* `loading.png` es la pantalla de carga del `.nex`.
* El HUD comparte la paleta con los tiles, que se pintan encima.

## Sonido y música

Los efectos de sonido (beeper) y la música AY son los mismos que en 128K. Los efectos se ajustan solos a la velocidad del Next.

## Atributos propios de cada motor

En **Atributos del Juego** sólo aparecen los atributos del motor del proyecto:

* Sólo Next: **nextTileFlash** y **screenScrollTransition** (cambio de pantalla con scroll).
* Sólo 128K: **ulaPlusValidation**, **graphicsSpriteColors**, **playerColor** e **itemsMulticolor**.

Están todos en la [Referencia de atributos](referencia-atributos.md).
