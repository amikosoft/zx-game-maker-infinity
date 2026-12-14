# Configuración general

Estas son las propiedades generales del juego

* **ammo**. Cantidad de munición con la que empezará el personaje principal. Si seteas -1 el personaje tendrá munición infinita.
* **ammoIncrement**. Cantidad de munición que se recarga cada vez que el protagonista recoja un item de recarga de munición.
* **animatePeriodTile**. Número más alto, animación de los tiles más lenta.
* **arcadeMode**. Si esta propiedad está activada el juego se comportará en modo arcade.
* **backgroundAttribute**. Color de fondo del juego
* **border**. Color del borde in game. Muy útil cuando se cambia el color de fondo del juego y del hud.
* **breakableCompletesScreen**. Al romper los tiles rompibles de la pantalla (si se rompen de uno en uno, al romper el último) se da por completada y se quita el muro de enemigos, como al matar a todos los enemigos. Requiere **useBreakableTile**.
* **breakableIndividualArcade**. Modo arcade: los tiles rompibles se rompen de uno en uno y no se guarda su estado (ahorra un byte por pantalla; sin **levelRestartOnDeath** la pantalla no se recarga al morir). Desactivado: como en los demás modos, al romper uno se rompen todos los de la pantalla. Activado por defecto.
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
* **password**. Password que se pedirá al iniciar el juego para poder jugar. Útil para juegos con más de una carga con sistema de passwords. El password debe ser de 8 caracteres y puede ser alfanumérico, pero no utilices carácteres no ingleses como ñ, acentos...
* **redefineKeysEnabled**. Habilita la opción de redefinir teclas.
* **respawnAmmo**, **respawnCoin**, **respawnGlider**, **respawnKey**, **respawnKey2**, **respawnLantern**, **respawnLife**, **respawnShield**, **respawnWeapon**. Si ese item vuelve a aparecer al entrar otra vez en la pantalla. Activados por defecto sólo **respawnLantern** y **respawnWeapon**.
* **shooting**. Con esto habilitamos o deshabilitamos el disparo del personaje.
* **shootingMode**. Arma: *bullet* (proyectil, por defecto), *boomerang*, *sword* (espada: un golpe que no se mueve, justo al lado del personaje en la dirección pulsada, en 8 direcciones; daña 8x8 como la bala y usa su sprite), *bullet_sword* o *boomerang_sword* (el proyectil mientras haya munición y, sin munición, la espada, que no gasta ni muestra sprite). Bullet, boomerang y sword gastan munición igual (**ammo**: -1 = infinita).
* **shootingSideHorizontal**. Vista lateral: el disparo (y la espada) sólo va a izquierda o derecha, hacia donde mira el personaje. Desactivado: en todas direcciones.
* **shouldKillEnemies**. Con esta propiedad activa, si una habitación tiene enemigos, no podremos salir de ella hasta que los matemos a todos.
* **swordFrames**. Con *sword*: frames que dura cada golpe (no se puede volver a atacar hasta que termina). Por defecto, 4.
* **useBreakableTile**. Posibilidad de usar tiles que se rompen. 
* **waitPressKeyAfterLoad**. Si habilitas esta opción, tras la carga el juego esperará que pulses una tecla para mostrar el menú.
* **weaponNeedsItem**. Hay que coger el item *weapon* (tile de tipo weapon) para poder disparar o atacar con el arma; se pierde al morir.

![](images/general_settings.png)

## ZX Spectrum Next

* **nextTileFlash**. Los tiles con FLASH en su atributo de *tiles.zxp* / *tiles_dark.zxp* parpadean durante la partida, como en 128K (intercambiando sus dos colores en la paleta). Sólo tiles de 2 colores. Activado por defecto.
* **screenScrollTransition**. Al cambiar de pantalla, la pantalla vieja se desplaza y entra la nueva con scroll (de 16 en 16 píxeles), en horizontal o en vertical según por dónde se salga. El HUD no se mueve. No se hace al pasar de nivel ni en arcade.
