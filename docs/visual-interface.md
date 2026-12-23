# Interfaz del lanzador

El lanzador es la ventana principal de ZX Infini7y. Desde aquí se gestionan los proyectos, se compila y se prueba el juego, y se abren todas las herramientas y editores.

> 📷 **Captura pendiente:** ventana completa del lanzador con un proyecto abierto (`imgs/launcher.png`).

La ventana tiene tres zonas:

* **Menú superior**: botón **≡** (muestra el panel izquierdo), Proyecto, Jugar y compilar, Soporte, Configuración y los botones **Docs** y **Donar**.
* **Panel izquierdo**: consola, editores del juego, herramientas, diseño de pantallas y memoria. Está oculto y se abre con **≡**; el contenido ocupa todo el ancho.
* **Zona central**: el log (o el editor que esté abierto) y, debajo, la barra de estado.

## Menú Proyecto

Crear, abrir, clonar, renombrar y borrar proyectos, cerrar versiones (copias de seguridad en ZIP) y restaurarlas. Está explicado en [Gestión de proyectos](proyectos.md). Al final del menú, **Abrir carpeta assets** y **Abrir carpeta dist** abren esas carpetas del proyecto en el explorador de archivos.

## Menú Jugar y compilar

* **Compilar Juego**: compila el proyecto completo y genera el juego en `dist/`.
* **Compilar Detallado**: igual que el anterior pero con salida detallada (`--verbose`), útil para localizar errores.
* **Compilar Gráficos**: regenera solo los PNG de tiles y sprites a partir de los `.zxp`, para usarlos en Tiled sin compilar el juego entero.
* **Compilar TZX**: avisa, pregunta si los TZX llevan pantalla de carga y si se generan los turbo, y hace una compilación completa que además genera tres TZX en `dist/`: `<juego>.tzx`, igual que el TAP; `<juego>-turbo.tzx`, con carga turbo (tras el programa principal, el resto de bloques carga a doble velocidad), y `<juego>-turbo-experimental.tzx`, con el programa principal también en turbo. Tarda más porque compila el programa dos veces. Solo en proyectos ZX Spectrum 128K.
* **Jugar Normal / RF / Experimental**: ejecuta la versión ejecutable del juego que genera la compilación en `dist/`: normal, con efecto de imagen RF o la experimental (esta solo en Linux). Solo en proyectos ZX Spectrum 128K y no en macOS, donde no hay Spectral.
* **Ejecutar en emulador**: abre el juego en el emulador externo configurado (el `.z80` en 128K, el `.nex` en Next). Se configura en [Herramientas externas](#herramientas-externas).
* **Ejecutar TZX / TZX turbo / TZX turbo experimental en emulador**: abre en el emulador de 128K los TZX que genera **Compilar TZX**. Solo se activan si existen. Más detalles en [Compilación y ficheros del juego](compilacion.md#cintas-tzx).

Antes de compilar se comprueba que Boriel ZX Basic 1.19 o superior esté en `boriel_dist/<sistema>`; si no, avisa y ofrece **Descargar e instalar** (lo deja en esa carpeta y, si venías de compilar, compila después) o abrir la página de descargas. En macOS Boriel necesita Python 3.10 o superior instalado.

## Menú Soporte

* **Info Rápida**: muestra en el log la información del motor, la versión de Boriel, un resumen de uso y los datos del juego actual. Es lo que aparece al arrancar.
* **Amikonsejos**: el consejo del día, con trucos sueltos sobre compilar, el mapa, los gráficos, las pantallas, etc. Sale también al arrancar, salvo que desmarques **Mostrar al iniciar**. Los consejos están en `src/ui/tips_es.txt` y `tips_en.txt` (uno por bloque, separados por una línea en blanco; `-> pagina.md` añade el botón para abrir esa página de la documentación).
* **Web, GitHub, Telegram, Discord**: enlaces a la web del proyecto y a la comunidad.

## Botones Docs y Donar

* **📖 Docs**: abre esta documentación en una ventana aparte, con índice a la izquierda y buscador (`Ctrl+F` para ir al buscador, `Enter` o `F3` para saltar a la siguiente coincidencia).
* **Donar ❤️**: abre la página para apoyar el proyecto.

> 📷 **Captura pendiente:** ventana de documentación con una búsqueda hecha (`imgs/launcher_docs.png`).

## Menú Configuración

* **Idioma**: español o inglés. Afecta al lanzador y a la documentación.
* **Tema**: claro u oscuro.
* **Tamaño de letra del log**.
* **Comprobar cambios cada…**: cada cuánto revisa el lanzador si hay ficheros modificados desde la última compilación (1, 3, 5, 10 segundos u otro valor).
* **🧰 Herramientas externas**: ver la sección siguiente.
* **⬇️ Actualizar Boriel**: descarga e instala la versión de Boriel ZX Basic que trae configurada el motor (se ve en el menú, ahora la 1.19.0) en `boriel_dist/<sistema>`, sustituyendo la que haya. Antes muestra la versión instalada y pide confirmación.

### Herramientas externas

Lista de programas externos que el lanzador puede abrir: Tiled, editores de gráficos, de imágenes, de efectos, de música y emuladores. Para cada uno se indica:

* **Título**: el nombre que aparece en los menús y botones.
* **Comando**: la línea de comandos. El botón de la carpeta permite elegir el ejecutable.
* **Tipo**: dónde se usa.

| Tipo | Dónde aparece |
|---|---|
| Menú Herramientas | Como entrada propia en el panel Herramientas (por ejemplo, Tiled). |
| Editor de gráficos | Botón «Editar con…» del gestor de Gráficos (`.zxp`). |
| Editor de imágenes (PNG) | Botón «Editar con…» para PNG (gráficos y pantallas Next). |
| Editor de efectos | Botón «Editar con…» de los efectos en Sonidos. |
| Editor de música | Botón «Editar con…» de las músicas en Sonidos. |
| Emulador ZX 128K / Emulador Next | «Ejecutar en emulador» según la plataforma del proyecto. |

En el comando se pueden usar estas variables:

| Variable | Valor |
|---|---|
| `{project}` | Carpeta del proyecto. |
| `{assets}` | Carpeta `assets` del proyecto. |
| `{map}` | Carpeta `assets/map`. |
| `{tmx}` | Fichero `maps.tmx`. |
| `{screens}` | Carpeta de pantallas. |
| `{file}` | Fichero sobre el que se lanza la herramienta (gráfico, sonido, juego…). |
| `{file_inverted}` | Igual que `{file}` pero con las barras invertidas (`\`), para programas de Windows. |

Con **Probar** se lanza la herramienta para comprobar el comando; **Subir/Bajar** cambian el orden y **Quitar** la elimina. Los cambios se aplican al pulsar **GUARDAR**.

> 📷 **Captura pendiente:** ventana de Herramientas externas con varias herramientas configuradas (`imgs/launcher_tools.png`).

## Barra de estado

Debajo del log:

* Botones rápidos **Compilar Juego**, **Jugar Normal** y **Ejecutar en emulador**.
* Estado del script en marcha y barra de progreso.
* Indicador **Hay cambios sin compilar** / **Al día**, según si se ha tocado algún fichero del proyecto desde la última compilación.
* Datos de la última compilación, incluida la memoria libre.

> 📷 **Captura pendiente:** detalle de la barra de estado tras una compilación (`imgs/launcher_status.png`).

## Panel izquierdo

Está oculto para que el contenido ocupe todo el ancho. Se abre con el botón **≡** del menú superior y flota sobre el contenido; se oculta solo al elegir una opción, al pulsar fuera de él o con `Escape`.

### Consola

* **Principal**: el log del lanzador. Los enlaces que aparecen se pueden pulsar.
* **map.txt**: el mapa de memoria de la última compilación, con buscador de etiquetas. Indica la dirección final del código frente al límite `$C000`.

### Juego

* **Atributos del Juego**: editor de toda la configuración del juego, agrupada por categorías, con buscador. Cada atributo muestra su valor por defecto y se marca si está modificado; los colores se eligen con un selector de colores del Spectrum. Se guarda en `gameAttributes.json`. **IMPORTAR DE MAPS.TMX** trae los atributos que haya en el mapa y **COPIAR A MAPS.TMX** hace lo contrario. **VALORES POR DEFECTO** pone todos los atributos en su valor por defecto salvo el nombre del juego (no se guarda hasta pulsar **GUARDAR**). Los caracteres de las barras e indicadores se eligen con un selector que muestra la fuente del juego. **GUARDAR Y COMPILAR** guarda y lanza la compilación. La lista completa está en [Referencia de atributos](referencia-atributos.md).
* **Editar Textos Juego**: tabla con todos los textos del juego (clave, texto y longitud) por idioma. Los mensajes del HUD tienen longitud máxima. Se puede filtrar para ver solo los textos que usa tu configuración, cambiar de idioma y crear uno nuevo (**+ Nuevo idioma**). Los textos se guardan en `langs/texts_<idioma>.bas`.
* **Opciones Modo Consola**: configuración de teclas y opciones para el modo consola (The Spectrum), guardada en `keys.cfg`.

> 📷 **Captura pendiente:** editor de Atributos del Juego con una categoría abierta (`imgs/launcher_attributes.png`).

> 📷 **Captura pendiente:** editor de textos (`imgs/launcher_texts.png`).

### Herramientas

* **Herramientas externas de tipo menú**: cada una aparece aquí con su título (por ejemplo, Tiled para editar el mapa).
* **Gráficos**: vista previa de los `.zxp` del proyecto (tiles, sprites y otros) con su tamaño; se refresca solo al cambiar el fichero. Permite abrirlos con el editor de gráficos, exportarlos a PNG, clonarlos y borrarlos. En Next se puede alternar entre ZXP y PNG, regenerar el PNG y editar los PNG con el editor integrado de colores de 9 bits.
* **Sonidos**: efectos (`.spj` de BeepFX, que se exportan a `.asm`) y músicas (`.pt3` de Vortex Tracker, que se exportan a `.tap`). Indica cuáles usa el juego y si falta exportar alguno. Permite abrirlos con su editor, reemplazarlos, clonarlos y borrarlos.
* **Pantallas (SCR)**: lista de pantallas del juego (título, fin, mapa…) marcando las obligatorias, opcionales y las que no usa el motor. Permite ver, añadir, sobrescribir, clonar y borrar. Admite variantes por idioma (`_<idioma>`), modo consola (`_console`) y ULAplus (`_ulaplus`). En Next las pantallas son PNG.
* **Recargar/Ver Fuentes**: lista de fuentes disponibles (en `bin/fnts`) con vista previa. Se puede elegir la fuente del proyecto, duplicarla, renombrarla y editar sus caracteres: se pulsa un carácter del mapa y se pinta en la rejilla de 8×8. Más fuentes en [ZX Origins](https://damieng.com/typography/zx-origins/).
* **Editor de salto**: define la curva de salto arrastrando las barras de cada frame (0, 1 o 2 píxeles). Al guardar se activa el salto personalizado (`jumpType` = custom, `jumpCustomArray`).
* **Editor de mapa (beta)**: editor de `maps.tmx` dentro del lanzador. Se abre en solo lectura; **Desbloquear edición** permite modificarlo (con «No volver a preguntar» se abre ya desbloqueado, hasta que vuelvas a bloquearlo).
    * **Distribución**: a la izquierda el panel de propiedades del objeto o celda seleccionados, en el centro la pantalla y a la derecha las pestañas **Objetos** (sprites y puntos) y **Tiles** (tiles y textos de celda) con su paleta.
    * **Selector de objetos**: en cada pestaña, un desplegable con los objetos (o los textos, en Tiles) de la pantalla. Elegir uno lo selecciona en la pantalla y al pulsar en la pantalla se marca en el desplegable.
    * **Propiedades**: cada valor se edita según su tipo: casilla para *bool*, desplegable para las listas cerradas y popup de texto (doble clic) para *string*. El popup usa letra de ancho fijo, tiene una regla con marcas cada 5 caracteres, muestra columna, línea y total de caracteres, y permite un **Ajuste visual** a N caracteres (solo para verlo, p. ej. el ancho de un texto de pantalla; no cambia el texto).
    * **Propiedades de pantalla**: se editan en un popup con el botón **PROPIEDADES DE PANTALLA…** de la barra inferior (si la pantalla no tiene objeto de atributos, se crea al aplicar).
    * **CONFIGURAR TILES…**: en la pestaña **Tiles**, abre un popup con el tileset normal a la izquierda y dos pestañas a la derecha. Los cambios se guardan al pulsar **APLICAR** (y se pueden deshacer con `Ctrl+Z`).
        * El tileset marca con una barra roja la zona de sólidos (las 3 primeras filas, siempre sólidas) y con una verde la de items (desde el tile **flag**). Los tiles que ya tienen tipo llevan un borde blanco y, al pasar el ratón, se ve su número y su tipo.
        * **Tipos**: lista de los tipos de tile por grupos (escenario, puertas y llaves, items), con su descripción en lugar del nombre interno. Se elige un tipo y se pulsa su tile en el tileset; los tiles del tipo elegido se marcan en amarillo. Según el tipo, un clic asigna un tile, o bien se pulsa el primero y **Mayúsculas+clic** marca el último del rango, o cada clic añade o quita un tile. **QUITAR** deja el tipo sin asignar. Si un tile ya tenía otro tipo se le quita, y se avisa de las combinaciones que no compilarían (por ejemplo, un item antes de la bandera, un tile **appear** animado o la llave 2 sin la puerta 2).
        * **Atributos**: los atributos del juego que señalan tiles (**transpasableItems**, **stepsCount**, **dropTile**, **finalItemTile** y **finalItemMode**). Cada uno se marca en el tileset con su color, así se ve qué tiles afecta. Para **dropTile** y **finalItemTile**, el botón ◎ permite elegir el tile pulsándolo en el tileset. Se guardan en los atributos del proyecto (`gameAttributes.json`); si el proyecto aún no tiene atributos propios, se ven pero no se pueden cambiar.
        * En solo lectura (editor bloqueado) se puede consultar pero no cambiar.
    * **EXPORTAR IMAGEN…**: guarda el mapa completo en un PNG en alta resolución (hasta ×4), con una cabecera con la pantalla de carga a la izquierda y el nombre y la versión del juego a la derecha con la fuente del juego. No se ven las trayectorias de los enemigos ni los objetos de propiedades (puntos, textos y atributos).
    * Permite añadir o quitar filas y columnas de pantallas, ver el mapa completo y mostrar la rejilla de caracteres. `Ctrl+Z` deshace y `Ctrl+S` guarda.

> 📷 **Captura pendiente:** gestor de Gráficos (`imgs/launcher_graphics.png`).

> 📷 **Captura pendiente:** gestor de Pantallas (`imgs/launcher_screens.png`).

> 📷 **Captura pendiente:** fuentes con el editor de caracteres abierto (sustituye a `imgs/font_preview.png`).

> 📷 **Captura pendiente:** editor de salto (`imgs/launcher_jump.png`).

> 📷 **Captura pendiente:** editor de mapa (`imgs/launcher_map.png`).

### Diseño de pantallas

Editor visual de la posición de los elementos sobre las pantallas del juego. Se arrastran los elementos y se ajustan a la rejilla de caracteres:

* **HUD**: vidas, energía, objetos, mensajes, etc.
* **Pantalla de título**: indicador de modo (A/E), récord y selección de personaje (1/2).
* **Redefinir teclas**: marcas de las teclas y texto de continuar sobre `redefine.scr`.
* **Mapa del juego**: posición del mapa de habitaciones sobre `gamemap.scr`.

> 📷 **Captura pendiente:** diseño del HUD (`imgs/launcher_hud.png`).

### Memoria

Gráficas del uso de memoria de cada banco tras la última compilación. Al pulsar una se amplía.

> 📷 **Captura pendiente:** gráficas de memoria (`imgs/launcher_memory.png`).

## Migración

Si vienes de una versión anterior de v6 es recomendable seguir estos pasos:

* Descargar la última versión de ZX Infini7y e instalar en una carpeta nueva
* Copiar la carpeta assets de tu proyecto original teniendo en cuenta lo siguiente:
    * De la carpeta del mapa sólo hay que copiar los ficheros con extensión _.zxp_ y el _map.tmx_ para que te reconozca bien los nuevos parámetros de configuración introducidos
* Lanzar una primera compilación para generar los png de tiles y todo para usar en tiled

No hay migración desde versiones anteriores.

## Solución de problemas

* Los usuarios de linux es posible que necesiten dar permisos de ejecución al compilado tras la primera instalación (dentro de la carpeta **dist**)
