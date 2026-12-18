# Configuraciones generales

Opciones generales del juego: modo de gráficos, textos, idiomas, pantallas...

## Configuración general

Las propiedades generales del juego (munición, vidas, modo arcade, música...) están en [Configuración general](configuracion-general.md).

## Configuración general en atributos del mapa (tiled)

### Configuración del módo de tratamiento de gráficos

Con el parámetro **graphicsModeUnshifted** indicas al motor cómo debe tratar los gráficos al compilar y ejecutar tu juego.

* *Desactivado* (preshifted sprites) el rendimiento del renderizado de objetos en pantalla mejorará a costa de perder espacio para funcionalidades.
* *Activado* ganarás mucho más espacio para activar funcionalidades pero bajando el rendimiento en el renderizado.

Es el developer el que debe valorar activar/desactivar esta opción en función de sus necesidades

### Configuración del módo de sprites con colores

Activa **graphicsSpriteColors** para activar los colores en los sprites. Por defecto está desactivado. Si se activa, se puede configurar el color de los sprites en los atributos del mapa.

### Modo de dibujo de sprites

* **spritesDrawMode** indica cómo se dibujan los sprites sobre el fondo:
    * *normal*: se suman al fondo.
    * *mask*: tapan el fondo con una máscara automática (ocupa el doble en el banco de sprites).
    * *xor*: invierten el fondo.
    * *clean_tiles*: las celdas con tile por las que pasa el sprite se borran enteras (no se pueden usar tiles de primer plano).

Sustituye a los antiguos *graphicsSpriteMask* y *spritesMergeModeXor*, que siguen funcionando en proyectos antiguos si no se define **spritesDrawMode**.

* **spritesAlternativeMode** indica qué activa el juego de sprites alternativo (sprites_alt.zxp):
    * *screens*: las pantallas que tengan el atributo *sprites_alternative*.
    * *darkness*: las pantallas oscuras (*dark* o activadas con el interruptor).
    * *screens&darkness*: cualquiera de las dos.

Si nada activa los sprites alternativos, no ocupan memoria.

### Tiles animados

* **animatedTilesMode** define el comportamiento de los tiles animados:
    * *Standar*: animación normal.
    * *Solid tiles disappears*: desaparecen los tiles animados sólidos.
    * *All tiles disappears*: desaparecen todos los tiles animados.

### Opciones genéricas

* **bright** valor numérico para indicar si se quiere la combinación de colores (ink, paper y background) con brillo

* **ulaPlusValidation** con esta opción puedes activar y configurar tu juego para que detecte si ULA Plus está disponible para su uso y hacer uso de él.

Visita [ULA Plus config](./ulaplus.md) donde tienes las instrucciones necesarias paso a paso.

*NOTA*: Se requiere tener conocimientos del uso de ZX Paintbrush con ULA Plus.

* **trampolinEnabled** activa los trampolines en el juego. Si está activo, el tile de la imagen se convierte en un objeto que al tocarlo el jugador salta.

![Trampolin tile](imgs/trampolinTile.png)

* **glueTileEnabled** activa el tile pegamento en el juego. Si está activo, el tile de la imagen se convierte en un objeto que al tocarlo el jugador se pega a él y le impide saltar y/o andar más despacio.

![Glue tile](imgs/glueTile.png)

Además del tile de la imagen, hay otro tile disponible, que es traspasable, que está justo debajo de la puerta de enemigos (tile cofre no traspasable en el ejemplo). Este segundo tile se puede usar como pegamento en una pared viscosa o para suelos viscosos en el modo **terreno** (ver atributos de pantalla) 

* **glueMode** define cómo se va a comportar el pegamento. Las opciones disponibles son las siguientes:
    * *slow down*: El jugador se mueve más lento
    * *prevent jump*: El jugador no puede saltar
    * *prevent jump and slow down*: El jugador se mueve más lento y no puede saltar

* **mechanicalBeltEnabled** activa las cintas automáticas en el juego. Si está activo, el tile de la imagen se convierte en un objeto que al tocarlo el jugador se mueve en la dirección indicada por la cinta.
    * *mechanicalBeltSlow* indica que las cintas van más lentas. Si no se indica nada, las cintas irán a la velocidad normal del player.

![Mechanical belt tile](imgs/mechanicalBeltTile.png)

* **transpasableItems** tamaño de la zona reservada tras el último tile unlockable. Los tiles traspasables son los de esa zona menos el último: con 16, son traspasables los 15 tiles siguientes al unlockable. Las escaleras en diagonal (**stepsCount**) son los primeros de la zona.

Hay que tener en cuenta que ahora los 2 primeros tiles (de momento) se usarán para las escaleras diagonales.

* **borderDamageColor** valor numérico que si es distinto al atributo *border* hará que el borde se ponga de este color al recibir daño

* **dropTile** configura aquí un id de tile (puedes consultarlo pinchando en un tile en Tiled) para que al morir los enemigos, en algunas ocasiones, liberen un item o pinten tiles. Si el id indicado corresponde con un item reservado del juego (llaves, items, balas, etc...) liberará sólo 1, de lo contrario pintará 4 (por ejemplo: si haces un tile de sangre, parecerá que el enemigo ha sido reventado contra el fondo)

*NOTA*: Sólo se soltarán drops si no hay ningún tile configurado en la zona de drop

![Drop tile](imgs/droptile.png)

* **itemsMulticolor** indica que los items de juego cambiarán de color continuamente (al estilo bombas de Dynamite Dan)

* **checkpointsEnabled** permite revivir a tu personaje (en modo vidas) desde el último item de bandera (en tiles a la izquierda de la bala) por el que haya pasado el player

* **shouldPickUpItems** habilita la posibilidad de que los bloques de enemigos (los que desaparecen al matar todos los enemigos) se quiten también al coger un item en pantalla. Puede usarse de manera independiente.

* **playerReadyConfirmation** permite al desarrollador usar la parte que no visible de la imagen del HUD (hud.scr) como mensaje de inicio de nueva vida entre muertes (requiere modo graveyard de vidas). Lo que hace es esperar antes de empezar tras morir a que el usuario pulse disparo o enter (según configures *adventureTextsAcceptWithFire*).
En esa pantalla puedes meter información adicional como ayuda contextual, un mensaje de ánimo, etc etc... muy útil si quieres meter una pausa entre muertes para el player.

* **playerColor** permite dar un color al sprite del jugador. Por defecto es el color marcado en background. Puedes usar cualquier color del Spectrum.

NOTA: Para activar los colores de sprites debes tener activado **graphicsSpriteColors** en la configuración general del mapa.

* **fullChangeScreenAnimation** con esta opción cambias el modo en el que se repintan las nuevas pantallas. 
*Desactivado* pintará el cambio de pantalla sobre la pantalla anterior haciéndo más rápido el cambio y parece una transición
*Activado* limpia primero la pantalla y luego la nueva

* **screenAttributes** (ya no está en el motor pero se activan automáticamente) (ver [Screen attributes](./screen-attributes.md))

* **musicEnabled** habilita/deshabilita la música en el juego.
    * *musicToggleEnabled* activa la posiblidad de activar/desactivar la música in-game desde el menú de inicio pulsando **M**

* **soundSteps** activa un sonido de pasos con el beeper al andar y al subir o bajar escaleras. Sólo suena cuando no hay música: si el juego no tiene, si se ha quitado desde el menú (*musicToggleEnabled*) o en las pantallas sin música.

* **soundJump** activa un sonido de salto con el beeper (como en Bomb Jack): una nota más aguda cuanto más alto está el personaje, al saltar y al caer. Sólo en vista lateral y, como **soundSteps**, sólo cuando no hay música.

* **soundStepsTone** y **soundJumpTone** fijan el tono de los pasos y del salto: *very low*, *low*, *medium* (por defecto), *high* o *very high*.

* **soundWithMusic** hace que los pasos y el salto suenen también con la música.

* **buttonPauseEnabled** activa el botón de pausa en el juego. Por defecto es la *T*. Es redefinible en el juego.
    * *buttonQuitEnabled* activa el botón de salir del juego en el menú de pausa. Requiere botón de pausa. Por defecto es la *R*. Es redefinible en el juego.

* **teleportEnabled** activa los portales/puertas en el juego (requiere activar **screenAttributes**). Para configurar los portales/puertas visita [Screen attributes](./screen-attributes.md)

* **teleportAnimation** activa la animación de teletransporte en el juego. Esto es útil activar si el efecto deseado es un teletransporte o desactivar si lo que se quiere es simular una puerta/escalera.

* **teleportSound** reproduce un sonido al teletransportarse.

* **teleportDisabledTile** hace que los portales que no funcionan se muestren con un tile distinto. Por defecto es el tile anterior al del portal.

* **shootingPreventJump** si activas esto tu personaje no saltará cuando dispares (secuencia de botones: disparo+salto)

* **jumpFallingSprite** si activas esto tu personaje mostrará un sprite distinto cuando esté cayendo. Los sprites donde se representa esto son los que anteriormente se usaban para plataformas.

### Modo consola

* **consoleMode** activa el modo consola. Valores: *No* (por defecto) o *The Spectrum*.

Habilitando el modo consola el compilador prepara el juego para que funcione como una consola, de momento viene preconfigurado para The Spectrum.

En la carpeta de distribución encontrarás, además del tap de tu juego, un fichero .cfg con el mismo nombre que debes distribuir con tu juego.

Además, el compilador buscará primero aquellos SCR que terminen en _console.scr, no pasando nada si no los encuentra ya que seguirá buscando los de siempre.

![Modo consola](./imgs/modo_consola.png)

En el modo consola los controles cambian. De hecho, vienen preconfigurados y no pueden cambiarse. En el fichero .cfg anterior puedes encontrar el premapeado del mando para The Spectrum. En el proyecto de ejemplo encontrarás un ejemplo de ficheros SCR.

Por último, si tu juego tiene ULA+ podrás activarlo para el modo consola o no desde la interfaz del compilador (hay que activarlo en ambos sitios)

El comportamiento del juego cambia en modo consola y no hay manera de modificarlo. Se siguen las siguientes pautas:

**Pagina de inicio**

Pulsar disparo para iniciar y salto (en otro botón) para activar/desactivar la música,

**Controles**
La cruceta sirve para las direcciones y además se tiene un salto y un dispaor mapeado en los botones

El botón de menú se usa para pausar/ver mapa. 
- Pulsando otra vez se sale de la partida.
- Pulsando disparo se continúa.

**Otras características**

Todos los textos/acciones se confirman/realizan con el botón de disparo.

### Modo demostración

* **demoModeEnabled** activa el modo demostración: si el menú se queda inactivo, se muestran pantallas del juego en movimiento.

* **demoModeIdleSeconds** son los segundos de inactividad en el menú antes de empezar la demostración. Por defecto, 15.

* **demoModeScreenSeconds** son los segundos que se muestra cada pantalla durante la demostración. Por defecto, 4.

### Idioma del juego

Con infinity puedes generar tu juego en múltiples idiomas de manera sencilla y sin límite de idiomas.

* **gameLanguage** indica al motor qué idioma debe tener en cuenta a la hora de compilar, tanto para textos del juego como los de la interfaz.

Para configurar un idioma nuevo sólo tienes que ir a la carpeta *boriel/langs* y coger uno de los ficheros de idiomas existentes y copiarlo a otro nuevo. El nombre tiene que tener la siguiente extructura: 'lang_' + (tu código de idioma en minúsculas y sin espacios) + '.bas'.

Siguiendo las pequeñas instrucciones del fichero podrás tener tus propios textos.

Para los textos de aventura hay que meterles un atributo por cada idioma en el que quieras que aparezca. Por ejemplo, si vas a generar en inglés y español deberás tener los textos en el atributo 'es' y también en 'en'. Si no tienes el atributo correspondiente al idioma el texto no será incluído en el juego.

También puedes tener una traducción para cada SCR. Simplemente crea un fichero SCR con el mismo nombre que el original pero con el sufijo _(idioma), por ejemplo: intro_es.scr

Para el modo consola sería _(idioma)_console.scr. Por ejemplo: intro_es_console.scr

### Mensajes del HUD

* **hudMessagesEnabled**. Si se activa esta opción se mostrará un mensaje de ayuda cuando se entre en contacto con algún item, puerta...

Una vez activado se puede configurar individualmente cada texto desde la interfaz del compilador. Además puedes activar/desactivar individualmente cada uno de los eventos. 

![HUD messages config](./imgs/hud_messages.png)

Cabe destacar estas configs: **hudShowProtaEnergyBar** y **hudShowEnemiesEnergyBar**. La primera te permitirá ver la barra de energía del protagonista en lugar de un nuḿero y la segunda la de los enemigos que acabas de golpear y tienen energía.

![HUD energy bar](./imgs/energy_bar.png)

* **hudShowScreenTitle** muestra en el HUD el título de cada pantalla (máximo 20 caracteres). El título se define en la propiedad *title* del objeto de atributos de la pantalla (*title_&lt;idioma&gt;* para otros idiomas) y su posición se ajusta con el editor del HUD.

Cada mensaje del HUD se puede activar o desactivar por separado. Todos están activados por defecto:

| Parámetro | Cuándo se muestra |
|---|---|
| **hudShowLivesMessage** | Al conseguir una vida |
| **hudShowCoinsMessage** | Al coger monedas |
| **hudShowItemsMessage** | Al coger items |
| **hudShowAmmoMessage** | Al coger munición |
| **hudShowKeysMessage** | Al coger llaves |
| **hudShowDoorMessage** | Al tocar una puerta sin llave |
| **hudShowEnemiesWallMessage** | Al tocar los bloques de enemigos |
| **hudShowChecksMessage** | Al pasar por un checkpoint |
| **hudShowBossMessage** | En eventos relacionados con el jefe |
| **hudShowChangerMessage** | Al cambiar de personaje con el tile changer (texto TEXT_CHANGER) |
| **hudShowShieldMessage** | Al coger el escudo (texto TEXT_SHIELD) |
| **hudShowShieldLostMessage** | Al perder el escudo (texto TEXT_SHIELD_LOST) |
| **hudShowPuzzleMessage** | Al fallar el puzle de salidas de una pantalla (texto TEXT_PUZZLE) |
| **hudShowDoorCodeMessage** | Al pedir el código de una puerta (texto TEXT_CODE) |

Los textos entre paréntesis se editan desde el editor de textos.

### Fuente personalizada

* **fontCustom** te permite cambiar la fuente para mostrar en los textos del juego dándole su toque especial.

De serie se incluyen una amplia variedad de fuentes preconfiguradas (entre ellas las de Duefectu, fuentes de ejemplo del [Manual para torpes](https://github.com/Duefectu/BorielBasicManualParaTorpes))

![Font custom](imgs/font_custom.png)

También puedes editar fuentes usando [ZXBasicStudio](https://github.com/boriel-basic/ZXBasicStudio) o añadir las de tu gusto

Todas las fuentes pueden previsualizarse desde la interfaz del compilador, incluso si añades una nueva, desde la opción de previsualización de fuentes.

![Font preview](imgs/font_preview.png)

### Final item

Con esta opción podrás indicar que un objeto haga de final de partida. Es decir, cuando el jugador entre en contacto con este objeto se producirá la secuencia de fin del juego.

El tile que se desea como último se indica en **finalItemTile**.

Con **allItemsMode** en *darkness* el ítem final sigue apareciendo al conseguir todos los items, a la vez que se oscurece todo el mapa. Cogerlo da la victoria.

![Final item](./imgs/final_item.png)

También se puede definir el comportamiento que se desea para este item final de modo que el juego puede terminar de diversas maneras. Para esto tendremos que configurar **finalItemMode**. Con esto tendremos las siguientes opciones:

* **Always shown** El item aparecerá de manera normal
* **Hidden until finish** El item no aparecerá hasta que se consiga el objetivo de items
* **Show until finish** El item aparecerá al iniciar el juego y desaparecerá una vez se consiga el objetivo de items (ideal para poner un muro que se rompe al coger todos los items y continuar al boss final)

### Monedas

Con la opción **coinsEnabled** podrás activar las monedas de tu juego.

![Monedas](./imgs/coins.png)

Una vez activado podrás configurar qué items quieres que funcionen con monedas indicando su coste. 

Los items configurados con coste no se cogerán directamente sino que habrá que pulsar disparar para cogerlos y estos no desaparecen nunca. 

* **coinsInitial** monedas con las que empieza el jugador. Por defecto, 40.

* **coinsIncrement** monedas que da cada tile de moneda. Por defecto, 10.

* **coinsForLives** monedas necesarias para comprar una vida.

* **coinsForAmmo** monedas necesarias para comprar munición.

* **coinsForKey** monedas necesarias para comprar una llave.

* **coinsForShield** monedas necesarias para comprar el escudo (con la acción sobre su tile).

* **coinsForWeapon** monedas necesarias para comprar el arma (item *weapon*; el tile se queda). Requiere **weaponNeedsItem**.

* **coinsForGlider** monedas necesarias para comprar el planeador (item *glider*; el tile se queda). Requiere el tile *glider* y **jumpGlide** desactivado. Con **gliderCounter**, la compra vuelve a llenar el contador.

En todos los *coinsFor*, el valor 0 (por defecto) significa que ese item no se puede comprar.

### Tile teclado (código)

* **codeAction** indica qué se quita al introducir el código correcto en el tile teclado (el código se define en la propiedad *password* de la pantalla):
    * *doors*: las puertas.
    * *enemy blocks*: los bloques de enemigos (la pantalla queda completada, como al matar a todos los enemigos).
* Las 4 letras que se van escribiendo salen en la posición del elemento **Código de la puerta** del editor del HUD (por defecto en el centro de la zona de juego, fila 12, columna 14); se borran al terminar.

### Tiles evanescentes (fade tiles)

Con esto podrás activar la funcionalidad de los fade tiles que son aqueloos que al pisarlos se rompen con el tiempo.
Si activas esta funcionalidad el tile 32 (más del 33% de energía) y 33 (menos del 33% de energía) quedan reservados para

* **fadeTilesInScreenMax** indica cuántos fade tiles pueden haber en una pantalla (0 para desactivar)

* **fadeTilesFramesCount** es el número de fotogramas que tienen que pasar para que se desvanezca. Cuando quede un 33% de esta cantidad el tile cambiará.

![Fade tile](imgs/fade-tile.png)

### Tile invencibilidad

Este tile da un tiempo de invencibilidad al jugador. Este tiempo es configurable en la propiedad **invincibleItemPeriod** (máximo 255).
Al contrario que otros items, éste no desaparece y sólo puede cogerse si no se es invencible.

![Invincible tile](imgs/invincible.png)

### Tile interruptor

Este tile permite al jugador cambiar entre el modo oscuro y normal en la pantalla actual. Cuando todo el mapa se ha oscurecido con **allItemsMode** o **finalBossMode** en *darkness*, el interruptor ya no aclara.

![Switch tile](imgs/switchTile.png)

### Comportamiento de los items

Con el atributo **itemsAllBehaviour** puedes indicar al motor cómo quieres que se comporten los items cuando tienes habilitado el "Tile interruptor".

Dependiendo del valor de este parámetros pasará lo siguiente:

* **Always shown** indica que siempre se muestren los items especiales
* **Hidden in dark** hace que los items no se muestren ni se puedan coger cuando la pantalla está en modo oscuro
* **Hidden in light** hace que los items no se muestren ni se puedan coger cuando la pantalla está en modo normal o luminoso

### Comportamiento del personaje

* **laddersEnabled** activando esta opción harás que el personaje suba escaleras (tiles transpasables) usando una animación de subir. La velocidad de subida será más lenta simulando la subida de escaleras. No afecta a la velocidad de bajada.

La animación de subir usa el sprite usado para el *mainCharacterExtraFrame* por lo que se dicha opción se deshabilitará si se activa esta.

* **livesEnergy** añade energía a tu personaje para que la muerte no sea tan traumática

* **livesDeadBackgroundColor** cambia el color del escenario cuando mueres (sólo en modo vidas con tumba "show graveyard")

* **gravityLow** configura el entorno con una gravedad más baja haciendo que el personaje flote

* **permanentMovement** hace que el protagonista se mueva de forma permanente:
    * *Disabled*: desactivado (por defecto).
    * *Free*: movimiento libre.
    * *Collisions*: se para al chocar.
    * *Bounce*: rebota al chocar (no funciona en vista overhead).

### Segundo protagonista

* **secondCharacter** activa un segundo protagonista, que se dibuja en las filas 2 y 3 de la hoja de sprites:
    * *disabled*: desactivado (por defecto).
    * *alternative skin*: el tile changer alterna entre los dos personajes.
    * *shield*: el tile shield da un escudo (otra barra de energía completa, en azul) con el aspecto del segundo personaje. Requiere energía.
    * *menu*: el jugador elige personaje en el menú con la tecla **C** antes de cada partida.

En los modos *alternative skin* y *shield*, si no hay tiles changer o shield en el mapa, no se activa.

### Escaleras en diagonal / Rampas

* **stepsEnabled** habilita/deshabilita las escaleras en diagonal. Aquellas las que el personaje sube sólo como laderas de montaña, rampas, escaleras laterales, etc.... 

* **stepsCount** indica al motor cuantos tiles reservar para las escaleras en diagonal. Por defecto, 4.

### Configuración de salto

* **jumpDouble** permite tener un doble salto tras el primero (salto+suelto+salto) o un salto más largo (salto+no soltar)

* **jumpWalls** habilita el poder saltar apoyado contra una pared

* **jumpContinous** hace que el personaje salte continuamente mientras se mantiene pulsado el salto

* **jumpCancelAllowed** esto permite al jugador cancelar el salto a la mitad pulsando "abajo"

### Plataformas controlables

* **platformMoveable** habilita la opción de tener plataformas controladas por el jugador.

Una vez activado, si configuras una plataforma móvil con los siguientes parámetros podrá ser controlada por el player al subirse encima pero no será capaz de moverse entre pantallas.

Los parámetros son **velocidad normal o 3** y **sin desplazamiento horizontal o vertical**.

Una vez el jugador se sitúe encima de la plataforma ésta caerá mientras que el jugador no pulse **dirección abajo**.

Para salir de la plataforma se deberá de saltar y quedará inmóvil.

### Animación de la bala

* **bulletAnimation** habilita la animación de la bala (sólo en modo side)

* **bulletDisableCollisions** permite que la bala de nuestro personaje atraviese paredes (esta opción deshabilita los bloques rompibles)

* **bulletType** te permite poder seleccionar entre 2 tipos de disparo para tú personaje: **bullet** (clásico) o **boomerang**

Para modo **bullet**, para editar la animación se debe usar bullet_animated.zxp siguiendo estas sencillas instrucciones

![Bullet animation](imgs/bullet_animation_tile.png)

* Las balas en azul corresponden a la animación de dirección derecha
* Las balas en rosa corresponden a la animación de dirección izquierda

Para modo **boomerang** se usará siempre el fichero bullet.zxp

Las balas de los enemigos no son animadas

### Pantallas SCR

A continuación se enumeran aquellas pantallas que pueden ser sustituidas por SCR

* **Redefine Keys** muestra el SCR (redefine.scr) en lugar de la lógica de texto permitiendo ahorrar espacio y ganar en vistosidad. Renombrar/Quitar el fichero para desactivar.

* **Créditos** el fichero (credits.scr) se muestra nada más cargar el juego dando información del motor y agradecimientos que quieras meter. Quitándolo no se mostrará pero tampoco se ahorrará mucho espacio. Renombrar/Quitar el fichero para desactivar.

* **Instructions** muestra el SCR (instructions.scr) al iniciar cada partida. Muy útil para indicar al player como jugar a tu juego. Se muestra antes de la pantalla de historia del juego. Renombrar/Quitar el fichero para desactivar.

* **Adventure Texts** muestra el SCR (adventuretexts.scr) al escribir los textos de la aventura. Requiere activar la opción de textos a pantalla completa. Renombrar/Quitar el fichero para desactivar.

### Atributos que han dejado de tener utilidad

* Tanto *animatePeriodEnemy* como *animatePeriodMain* no tienen efecto puesto que han sido eliminados y unificados.