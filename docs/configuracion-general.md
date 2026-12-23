# Configuración general

Estas son las propiedades generales del juego

* **ammo**. Cantidad de munición con la que empezará el personaje principal. Si seteas -1 el personaje tendrá munición infinita.
* **ammoIncrement**. Cantidad de munición que se recarga cada vez que el protagonista recoja un item de recarga de munición.
* **ammoMagazine**. La munición es un cargador de ammo disparos: se llena otra vez, vacío o a medias, tras ammoReloadTime sin disparar, sin límite de cargadores. En los modos arcade y levels también se llena al cambiar de pantalla. Los items de munición y de arma quedan desconectados (weaponNeedsItem, ammoIncrement, ammoDistance, coinsForAmmo y coinsForWeapon no se usan). Con bullet_sword y boomerang_sword se usa la espada mientras recarga; el boomerang no devuelve munición al volver.
* **ammoReloadTime**. Con ammoMagazine: tiempo sin disparar que tarda en recargarse el cargador, en décimas de segundo (20 = 2 segundos).
* **ammoDistance**. El item de munición da distancia de disparo en vez de munición, por niveles (**ammoDistanceLevels**, 4 por defecto): el primero es **bulletDistance** / niveles y cada item suma esa parte hasta llegar a la total (por el redondeo puede diferir un poco de **bulletDistance**). Se empieza con el primero y al morir se vuelve a él. La munición es infinita (**ammo** y **ammoIncrement** no se usan) y necesita **bulletDistance** mayor que 0. No vale con la espada. En el HUD se muestra en el hueco de la munición como una barra con una posición por nivel (**hudAmmoBarChar**, **hudAmmoBarColor** y **hudAmmoBarEmptyColor**).
* **ammoDistanceLevels**. Niveles de distancia de disparo de **ammoDistance** (de 2 a 10, por defecto 4). También son las posiciones de la barra del HUD.
* **animatePeriodTile**. Número más alto, animación de los tiles más lenta.
* **arcadeMode**. Si esta propiedad está activada el juego se comportará en modo arcade.
* **backgroundAttribute**. Color de fondo del juego
* **border**. Color del borde in game. Muy útil cuando se cambia el color de fondo del juego y del hud.
* **breakableCompletesScreen**. Al romper los tiles rompibles de la pantalla (si se rompen de uno en uno, al romper el último) se da por completada y se quita el muro de enemigos, como al matar a todos los enemigos. Requiere **useBreakableTile**.
* **breakableIndividualArcade**. Modo arcade: los tiles rompibles se rompen de uno en uno y no se guarda su estado (ahorra un byte por pantalla; sin **levelRestartOnDeath** la pantalla no se recarga al morir). Desactivado: como en los demás modos, al romper uno se rompen todos los de la pantalla. Activado por defecto.
* **allItemsMode**. Qué pasa al conseguir todos los ítems (**goalItems**). *victory* (por defecto): se gana la partida (o aparece el ítem final). *darkness*: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida (la linterna sigue dando luz y los interruptores ya no aclaran) y hay que ganar de otra forma: ítem final (sigue apareciendo) o jefe final en *victory*. Sin efecto en arcade, niveles ni con **goalItemsMode** *disabled*.
* **finalBossMode**. Qué pasa al matar al jefe final (pantalla con **finalScreen**). *victory* (por defecto): se gana la partida. *darkness*: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida. La linterna sigue dando luz y los interruptores ya no aclaran. El juego se gana como si no hubiera pantalla final (ítems, última pantalla...). Sin efecto en modo niveles.
* **bossMusic**. Suena la música 3 (*music3*) al entrar en la pantalla de un jefe vivo (**bossEnergy** en los atributos de pantalla). Al matar al jefe se para la música, como en una pantalla *no_music* (vuelve en la siguiente pantalla que tenga atributo *music*); si ya estaba muerto al entrar, no se cambia la que haya. Requiere música y *music3.tap*.
* **bulletDistance**. Distancia que queramos que recorra la bala. El valor 0 se traduce como distancia infinita, la bala no parará hasta que choque con algún obstáculo. Si seteamos una distancia corta como de 2, da el efecto de que el personaje ataca con el arma a corta distancia como una espada.
* **damageAmount**. Cuánto daño le hacen al personaje los enemigos.
* **enemiesRespawn**. Si los enemigos (no invencibles) vuelven a aparecer des pués de matarlos al volver a entrar en la habitación.
* **gameName**. Nombre del juego. Aparecerá en el título loading cuando carga y el tap se generará con este nombre. 10 carácteres como máximo sin carácteres especiales (acentos, ñ...)
* **glideHorizontal**. Planeo horizontal (con **jumpGlide** o el item *glider*): en vez de caer a mitad de velocidad, el personaje mantiene la altura mientras planea (sigue moviéndose a izquierda y derecha).
* **gliderCounter**. Planeador con contador: planea mientras cae y el contador baja; al llegar a 0 se pierde. Desactivado: planea mientras lo lleves.
* **gliderFuel**. Pasos de planeo del contador (con **gliderCounter**). Cada cuadro en el que planea gasta 1. Por defecto, 150.
* **goalItems**. Número de items necesarios para finalizar el juego.
* **goalItemsMode**. Cómo se fija **goalItems**: *manual* (el número de **goalItems**, por defecto), *automatic* (todos los items del mapa, se calcula al compilar) o *disabled* (los items no terminan el juego; no se puede usar **itemsCountdown**). En arcade no se usa; en levels siempre se calcula.
* **hiScore**. Habilita la puntuación in game y el guardado de la misma para que aparezca en la pantalla de menú.
* **hudAmmoBarChar**, **hudAmmoBarColor** y **hudAmmoBarEmptyColor**. Carácter (por defecto el espacio: se colorea el papel; con otro carácter, la tinta), color (amarillo por defecto) y color de las posiciones que faltan (negro por defecto) de la barra de distancia de disparo de **ammoDistance**.
* **hudEnergyBarLength**. Posiciones (caracteres) de las barras de energía del protagonista y de los enemigos, de 2 a 32. Por defecto, 10. La energía de cada barra (**livesEnergy**, la vida de los enemigos y **bossEnergy**) por la longitud no puede pasar de 255 (con 10, energías de 25 como máximo): si se pasa, la compilación da un error.
* **hudEnergyBarChar**. Carácter con el que se pintan las barras de energía del protagonista y de los enemigos (el mismo para la parte llena y la vacía). Por defecto, el espacio (32): la barra se colorea con el papel. Con otro carácter se colorea con la tinta. En el editor de atributos se elige con un selector que muestra los caracteres de la fuente del juego.
* **hudEnergyBarFullColor**, **hudEnergyBarShieldColor** y **hudEnergyBarEmptyColor**. Colores (0-7) de las barras de energía: parte llena (protagonista sin escudo y enemigos; verde por defecto), parte llena del protagonista con escudo (azul) y parte vacía (protagonista y enemigos; rojo).
* **hudMessageGoodColor**, **hudMessageBadColor** y **hudMessageShieldColor**. Colores (atributo completo: tinta, papel, brillo y parpadeo) de los mensajes del HUD: positivos (items, monedas, llaves, vidas...; negro sobre verde por defecto), avisos y escudo perdido (negro sobre rojo) y escudo conseguido (blanco sobre azul). Todos parpadean por defecto.
* **hudMessagesAlign**. Alineación de los mensajes del HUD en sus 10 caracteres: *start*, *center* (por defecto) o *end*.
* **hudScreenTitleAlign**. Alineación del título de pantalla en sus 20 caracteres: *start*, *center* (por defecto) o *end*.
* **hudShowAllItemsMessage**. Mensaje al coger todos los items (en arcade, los de la pantalla). El texto es *TEXT_ALL_ITEMS* de los textos del juego. Activado por defecto.
* **hudShowWeaponMessage**. Mensaje al coger el item *weapon* (*TEXT_WEAPON* de los textos del juego). Activado por defecto.
* **idleTime**. Setea el tiempo a esperar a que el personaje haga la animación idle. Si está a 0 no se activará.
* **initialLife**. Cantidad de vida inicial del personaje.
* **ink**. Color de la tinta in game. Muy útil cuando se cambia el color de fondo del juego y del hud.
* **itemsCountdown**. El marcador de items mostrará el número total de items que tiene que conseguir el jugador al principio del juego e irá descendiendo para que veas los items que te quedan por recoger.
* **itemsEnabled**. Si no está habilitado no se mostrará el marcador de items.
* **jetPackFuel**. La cantidad de fuel para el jetPack, se es ditinto de 0 el personaje no saltará y se impulsará con el jetPack.
* **jumpContinuous**. El protagonista salta continuamente sin pulsar salto (no se usan arriba ni abajo y no se redefinen). Sólo vista lateral.
* **jumpGlide**. Planeo: manteniendo pulsado el salto mientras cae, el personaje cae a la mitad de velocidad (como en Bomb Jack).
* **jumpType**. tipo de salto
* **keysEnabled**. Si no está habilitado no se podrán usar llaves ni puertas de las que se abren con llaves.
* **killJumpingOnTop**. Habilita el poder de matar a los enemigos saltando encima. (Solo juego plataformas)
* **lifeAmount**. Cantidad de vida que incrementa al personaje los items **life**.
* **livesMode**. Habilitado tu personaje morirá cada vez que reciba daño perdiendo 1 vida y volviendo al punto donde entró de la pantalla actual. A su vez sólo ganará 1 vida con los items **life**.
* **mainCharacterExtraFrame**. Si está habilitado, la animación del personaje usara el frame extra.
* **maxAnimatedTilesPerScreen**. Máximo de tiles animados por pantalla.
* **maxEnemiesPerScreen**. Se puede configurar la cantidad de enemigos que aparecen en pantalla (hasta 5). Evitar poner más de los que se usan para optimizar espacio.
* **musicEnabled**. Para habilitar o deshabilitar la música AY. Si se habilita la música el juego resultante sólo funcionará en 128K, para hacer una versión 48K tendrás que desmarcar guardar y volver a compilar.
* **newBeeperPlayer**. Activa el nuevo beeper en el juego para reproducir sonidos.
* **paper**. Color del papel in game. Muy útil cuando se cambia el color de fondo del juego y del hud.
* **crosshairCooldown**. Con crosshair: vueltas del juego entre disparo y disparo con el botón pulsado (de 2 a 255). Más bajo = dispara más rápido. Por defecto, 7.
* **crosshairPickup**. Con crosshair: cómo se cogen los items: *player* (los toca el personaje, por defecto), *crosshair* (solo disparándoles con la mirilla) o *both* (de las dos formas). El personaje sigue activando los checkpoints y lo que se usa con disparo (tiendas, interruptores, teleports...). Mientras no se pueda disparar por no tener el arma (**weaponNeedsItem**) o la munición (salvo con **ammoMagazine**), los coge el personaje.
* **crosshairSpeed**. Con el modo *crosshair* de **shootingMode**: velocidad de la mirilla, *normal* (la del personaje, por defecto) o *double* (el doble, también mientras el personaje anda).
* **password**. Password que se pedirá al iniciar el juego para poder jugar. Útil para juegos con más de una carga con sistema de passwords. El password debe ser de 8 caracteres y puede ser alfanumérico, pero no utilices carácteres no ingleses como ñ, acentos...
* **redefineKeysEnabled**. Habilita la opción de redefinir teclas.
* **lanternHalo**. Modo de la linterna. Desactivado (por defecto): las pantallas oscuras usan **tiles_dark.zxp** y la linterna ilumina toda la pantalla. Activado: las pantallas oscuras quedan negras (no usa **tiles_dark.zxp** ni ocupa su memoria) y la linterna solo ilumina un halo alrededor del protagonista, con los tiles de un solo color (**lanternHaloColor**). En Next, con la linterna, fuera del halo los tiles y los sprites se ven oscurecidos con una trama en lugar de negros. Ver [Dark mode](screen-attributes.md#dark-mode).
* **lanternHaloColor**. Atributo del halo de **lanternHalo**: tinta (color de los tiles y sprites dentro del halo), papel y brillo. Por defecto 6 (tinta amarilla sobre negro). En Next solo cuentan la tinta y el brillo; con 0 (negro) los tiles no se tiñen y conservan sus colores.
* **lanternHaloFlicker**. El halo de **lanternHalo** parpadea: **lanternHaloColor** va sin brillo (se le quita si lo tiene) y se le pone el brillo la mitad de cada ciclo de animación de los enemigos. Solo 128K. Desactivado por defecto.
* **lanternHaloDim**. Cuánto oscurece la trama de **lanternHalo** fuera del halo, en %: de 10 a 100, de 10 en 10 (otro valor va a la decena más cercana; 100 = negro). Por defecto 70. Solo Next.
* **respawnAmmo**, **respawnCoin**, **respawnGlider**, **respawnKey**, **respawnKey2**, **respawnLantern**, **respawnLife**, **respawnShield**, **respawnWeapon**. Si ese item vuelve a aparecer al entrar otra vez en la pantalla. Activados por defecto sólo **respawnLantern** y **respawnWeapon**.
* **shooting**. Con esto habilitamos o deshabilitamos el disparo del personaje.
* **shootingMode**. Arma: *bullet* (proyectil, por defecto), *boomerang*, *sword* (espada: un golpe que no se mueve, justo al lado del personaje en la dirección pulsada, en 8 direcciones; daña 8x8 como la bala y usa su sprite), *bullet_sword* o *boomerang_sword* (el proyectil mientras haya munición y, sin munición, la espada, que no gasta ni muestra sprite). Bullet, boomerang, sword y crosshair gastan munición igual (**ammo**: -1 = infinita). *crosshair* (mirilla): no sale bala, el disparo da justo en el centro de la mirilla. La mirilla se mueve con las mismas direcciones que el personaje y, con el disparo pulsado, el personaje se queda quieto y sólo se mueve ella (dispara de forma continua). No la paran las paredes. Sus 2 sprites de 8x8 (apuntando y disparando) están en **crosshair.zxp**; si el proyecto no lo tiene, se crea al compilar. No usa **bulletDistance** ni **ammoDistance** y no es compatible con **permanentMovement**.
* **shootingSideHorizontal**. Vista lateral: el disparo (y la espada) sólo va a izquierda o derecha, hacia donde mira el personaje. Desactivado: en todas direcciones.
* **shouldKillEnemies**. Con esta propiedad activa, si una habitación tiene enemigos, no podremos salir de ella hasta que los matemos a todos. Al revés que estos bloques, los tiles de tipo *appear* solo aparecen al completar la pantalla (ver [Configuración de tiles](configuracion-tiles.md#tiles-que-aparecen-al-completar-la-pantalla)).
* **swordFrames**. Con *sword*: frames que dura cada golpe (no se puede volver a atacar hasta que termina). Por defecto, 4.
* **useBreakableTile**. Posibilidad de usar tiles que se rompen. 
* **waitPressKeyAfterLoad**. Si habilitas esta opción, tras la carga el juego esperará que pulses una tecla para mostrar el menú.
* **weaponNeedsItem**. Hay que coger el item *weapon* (tile de tipo weapon) para poder disparar o atacar con el arma; se pierde al morir.

![](images/general_settings.png)

## ZX Spectrum Next

* **nextTileFlash**. Los tiles con FLASH en su atributo de *tiles.zxp* / *tiles_dark.zxp* parpadean durante la partida, como en 128K (intercambiando sus dos colores en la paleta). Sólo tiles de 2 colores. Activado por defecto.
* **screenScrollTransition**. Al cambiar de pantalla, la pantalla vieja se desplaza y entra la nueva con scroll (de 16 en 16 píxeles), en horizontal o en vertical según por dónde se salga. El HUD no se mueve. No se hace al pasar de nivel ni en arcade.
