# Referencia de atributos

Todos los atributos del juego (Juego → Atributos del Juego), por categorías, con sus valores posibles y el valor que se usa si no se cambia. Las explicaciones con ejemplos e imágenes están en el resto de la documentación.

*Esta página se genera a partir del motor: no la edites a mano.*

## Juego y modos

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **gameName** | texto | `Game Name` | Nombre del juego. Aparece en la carga y da nombre al .tap. Máximo 10 caracteres, sin acentos ni ñ. |
| **gameLanguage** | idiomas del proyecto | `en` | Idioma de los textos del juego (es, en...). Debe existir langs/texts_&lt;idioma&gt;.bas en el proyecto. |
| **gameView** | `side`, `overhead` | `side` | Vista del juego: side (plataformas, con gravedad) u overhead (vista cenital). |
| **gameMode** | `normal`, `arcade`, `levels`, `vertical levels` | `normal` | Modo de juego. normal: mapa libre. arcade: hay que limpiar cada pantalla (matar enemigos / coger objetos) para pasar a la siguiente. levels: el juego se organiza por niveles (cada fila del mapa es un nivel) y al abrir la puerta del nivel se pasa al siguiente. vertical levels: como levels, pero cada columna del mapa es un nivel; arriba y abajo se cambia de pantalla y por los lados se vuelve por el lado contrario. El personaje empieza arriba o abajo de la primera columna y cada nivel empieza en la misma fila. |
| **finalBossMode** | `victory`, `darkness` | `victory` | Qué pasa al matar al jefe final (pantalla con finalScreen). victory: se gana la partida. darkness: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida (la linterna sigue dando luz y los interruptores ya no aclaran) y el juego se gana como si no hubiera pantalla final. Sin efecto en modo niveles. |
| **allItemsMode** | `victory`, `darkness` | `victory` | Qué pasa al conseguir todos los ítems (goalItems). victory: se gana la partida (o aparece el ítem final). darkness: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida (la linterna sigue dando luz y los interruptores ya no aclaran) y hay que ganar de otra forma (ítem final, que sigue apareciendo, o jefe final en victory). Sin efecto en arcade, niveles ni con goalItemsMode disabled. |
| **consoleMode** | `No`, `The Spectrum` | `No` | Modo consola (The Spectrum): controles y menús adaptados a joystick, sin redefinir teclas. |
| **password** | texto | (vacío) | Contraseña que se pide al empezar (8 caracteres alfanuméricos). Vacío = sin contraseña. |
| **explorationModeEnabled** | sí / no | no | Permite elegir en el menú entre modo arcade y exploración. |
| **explorationModeStart** | `arcade`, `exploration` | `arcade` | Modo con el que empieza seleccionado el menú cuando explorationModeEnabled está activo: arcade o exploration. |

## Modos arcade y levels

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **levelRestartOnDeath** | sí / no | no | Al perder una vida se reinicia el nivel entero (en arcade, la pantalla; en levels, todas las pantallas del nivel): objetos, enemigos y bloques rotos vuelven a su estado inicial y el personaje a su inicio. En estos modos no hay banderas (checkpoints). |
| **levelCompleteBig** | sí / no | no | Modos arcade y levels: el mensaje de nivel completado se muestra a doble tamaño (16x16 por letra, máximo 16 caracteres). |
| **levelCompleteWait** | `time`, `enter`, `fire` | `time` | Al completar el nivel, cuándo se continúa: time (pasado levelCompleteFrames), enter (al pulsar ENTER) o fire (al pulsar disparo). Con enter o fire se indica la tecla bajo el mensaje. |
| **levelCompleteFrames** | número | `100` | Con levelCompleteWait = time: frames que se muestra el mensaje o la pantalla de nivel completado (50 = 1 segundo). 0 = sin mensaje. |
| **levelCompleteClear** | sí / no | no | Modos arcade y levels: al completar el nivel se limpia la zona de juego antes de mostrar el mensaje. |
| **levelCompleteMulticolor** | sí / no | no | Modos arcade y levels: cada letra del mensaje de nivel completado se pinta con una tinta distinta, del 1 al 7. |
| **levelCompleteMusic** | sí / no | no | Modos arcade y levels: suena la música 3 (music3) mientras se muestra el mensaje de nivel completado; después vuelve la del juego. Requiere música y music3.tap. |
| **levelCompleteColor** | atributo de color (0 = sin color) | `0` | Modos arcade y levels: color al que cambian los tiles de la pantalla al completar el nivel (como livesDeadBackgroundColor al morir). 0 = sin cambio. |

## Menú y controles

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **waitPressKeyAfterLoad** | sí / no | no | Tras la carga espera a que se pulse una tecla antes de mostrar el menú. |
| **redefineKeysEnabled** | sí / no | no | Añade al menú la opción de redefinir teclas. |
| **buttonPauseEnabled** | sí / no | no | Permite pausar la partida con una tecla. |
| **buttonQuitEnabled** | sí / no | no | Permite abandonar la partida con una tecla (no en modo consola). |
| **playerReadyConfirmation** | sí / no | no | Tras morir espera confirmación del jugador mostrando la parte oculta de hud.scr (requiere vidas con tumba). |
| **hiScore** | sí / no | no | Activa la puntuación y guarda el récord, que se muestra en el menú. |
| **demoModeEnabled** | sí / no | no | Modo demostración: con el menú inactivo se muestran pantallas del juego en movimiento. |
| **demoModeIdleSeconds** | número | `15` | Segundos de inactividad en el menú antes de empezar la demostración. |
| **demoModeScreenSeconds** | número | `4` | Segundos que se muestra cada pantalla en la demostración. |

## Colores y pantalla

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **ink** | color (0-7) | `7` | Color de tinta durante el juego (0-7). |
| **paper** | color (0-7) | `0` | Color de papel durante el juego (0-7). |
| **bright** | número | `0` | Usa brillo en la combinación de colores (tinta, papel y fondo). |
| **border** | color (0-7) | `0` | Color del borde durante el juego (0-7). |
| **borderDamageColor** | color (0-7) | `0` | Color al que cambia el borde al recibir daño (si es distinto de border). |
| **backgroundAttribute** | atributo de color | `7` | Atributo de fondo del juego (tinta, papel, brillo y parpadeo). |
| **fontCustom** | `default`, `A1`, `ArtDeco_Bold`, `ArtDeco_Lines`, `ArtDeco_Lines_copy`, `Black_Letter`, `Block_bold`, `Bold`, `CGA`, `CP850`, `ChequeBook`, `ChequeBook_Small`, `Commando_Bold`, `Commando_Bold_test`, `Computer`, `Cyrillic`, `Defender`, `Digital`, `Electronic`, `Embossed`, `Fantasy`, `Glow`, `GotBold`, `Greek`, `Halfspace`, `Handwriting`, `Handwriting_Bold`, `Indian`, `Italic_`, `Lifeguard`, `MSX`, `Medieval`, `Military`, `Mirrored`, `NEGATIVE`, `Old_English`, `RCUNI`, `Rotated`, `Round`, `SEBasic`, `Sans_Bold`, `Script_Bold`, `Serif`, `Serif_Bold`, `Shadow`, `Simple`, `Sinclair_Bold`, `Slim`, `Small_Square_bold`, `Square`, `Square_2`, `Square_Bold`, `Symbols_1`, `Symbols_2`, `Symbols_3`, `Thick_Sans`, `Thin`, `Tiny`, `bolder`, `border`, `cartoon`, `didaktik`, `fant8`, `figo1`, `minimal`, `roman` | `default` | Fuente de los textos del juego (src/bin/fnts). |
| **layoutSkipWidth** | número | `0` | Caracteres que se desplaza a la derecha el área de juego (junto con el ancho no puede superar 32). |
| **layoutSkipHeight** | número | `0` | Caracteres que se desplaza hacia abajo el área de juego (junto con el alto no puede superar 24). |

## Gráficos y animación

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **spritesDrawMode** | `normal`, `mask`, `xor`, `clean_tiles` | `normal` | Cómo se dibujan los sprites sobre el fondo. normal: se suman al fondo. mask: lo tapan con una máscara automática (ocupa el doble en el banco de sprites). xor: lo invierten. clean_tiles: las celdas con tile por las que pasa el sprite se borran enteras (sin tiles de primer plano). |
| **spritesAlternativeMode** | `screens`, `darkness`, `screens&darkness` | `screens` | Qué activa el juego de sprites alternativo (sprites_alt.zxp). screens: las pantallas con sprites_alternative. darkness: las pantallas oscuras (dark o switcher). screens&darkness: cualquiera de las dos. Si nada lo activa no ocupa memoria. |
| **animatePeriodTile** | número | `10` | Velocidad de animación de los tiles: mayor número, animación más lenta. |
| **idleTime** | número | `0` | Tiempo de espera hasta la animación idle del protagonista. 0 = desactivada. |
| **maxAnimatedTilesPerScreen** | número | `6` | Máximo de tiles animados por pantalla. |
| **animatedTilesMode** | `Standar`, `Solid tiles disappears`, `All tiles disappears` | `Standar` | Comportamiento de los tiles animados: normales, desaparecen los sólidos o desaparecen todos. |
| **fadeTilesInScreenMax** | número | `0` | Cuántos tiles que se desvanecen puede haber por pantalla. 0 = desactivado. |
| **fadeTilesFramesCount** | número | `0` | Fotogramas hasta que un tile se desvanece; al quedar un 33% cambia de aspecto. |

## Protagonista y vidas

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **initialLife** | número | `40` | Vida inicial del protagonista. |
| **damageAmount** | número | `5` | Daño que hacen los enemigos al protagonista. |
| **lifeAmount** | número | `5` | Vida que dan los items de vida. |
| **secondCharacter** | `disabled`, `alternative skin`, `shield`, `menu`, `weapon` | `disabled` | Segundo protagonista (filas 2 y 3 de la hoja de sprites). alternative skin: el tile changer alterna entre los dos. shield: el tile shield da un escudo (otra barra de energía completa, en azul) con el aspecto del segundo; requiere energía. Sin esos tiles en el mapa no se activa. menu: se elige personaje en el menú con la tecla C antes de cada partida. weapon: lleva el aspecto del segundo mientras tiene el arma (item weapon) o, sin item weapon, mientras le quede munición. |
| **livesMode** | `disabled`, `instant respawn`, `show graveyard` | `disabled` | Modo vidas: cada daño quita una vida. instant respawn reaparece al momento; show graveyard muestra la tumba. |
| **livesEnergy** | número | `0` | Energía por vida en modo vidas, para que no se pierda una vida a cada golpe. |
| **livesDeadBackgroundColor** | atributo de color (0 = sin color) | `0` | Color del escenario al morir (solo con vidas show graveyard). En arcade con breakableIndividualArcade necesita levelRestartOnDeath: sin él la pantalla no se recarga al morir (los bloques rotos siguen rotos). |
| **checkpointsEnabled** | sí / no | no | En modo vidas, revive desde la última bandera por la que haya pasado el jugador. No funciona en modo arcade ni levels. |
| **invincibleItemPeriod** | número | `0` | Duración de la invencibilidad que da el item invincible (máximo 255). |
| **permanentMovement** | `Disabled`, `Free`, `Collisions`, `Bounce` | `Disabled` | Movimiento permanente del protagonista: libre, se para al chocar o rebota (rebote no vale en overhead). |

## Salto y movimiento

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **jumpType** | `constant`, `bombjack`, `accelerated`, `smooth`, `mini`, `levitate`, `custom` | `constant` | Tipo de salto: constant (normal, 5 tiles), bombjack (muy alto, 16 tiles), accelerated, smooth (frena al final), mini (corto), levitate (sube poco y flota) o custom (el que se dibuja en el editor de salto). |
| **jumpDouble** | sí / no | no | Doble salto (salto + soltar + salto) o salto más largo manteniendo pulsado. |
| **jumpGlide** | sí / no | no | Planeo: manteniendo pulsado el salto mientras cae, el personaje cae a la mitad de velocidad (como en Bomb Jack). |
| **glideHorizontal** | sí / no | no | Modo de planeo horizontal (con jumpGlide o el item glider): en vez de caer a mitad de velocidad, mantiene la altura mientras planea (sigue moviéndose a izquierda y derecha). |
| **respawnGlider** | sí / no | no | Si el planeador vuelve a aparecer al entrar otra vez en la pantalla. |
| **gliderCounter** | sí / no | no | Planeador con contador: planea mientras cae y el contador baja; al llegar a 0 se pierde. Desactivado: planea mientras lo lleves. |
| **gliderFuel** | número | `150` | Pasos de planeo del contador (con gliderCounter). Cada cuadro en el que planea gasta 1. |
| **jumpWalls** | sí / no | no | Permite saltar desde las paredes. |
| **jumpCancelAllowed** | sí / no | no | Permite cancelar el salto a la mitad pulsando abajo. |
| **jumpContinuous** | sí / no | no | El protagonista salta continuamente sin pulsar salto (no se usan arriba ni abajo y no se redefinen). Solo vista lateral. |
| **gravityLow** | sí / no | no | Gravedad más baja: el personaje flota. |
| **jetPackFuel** | número | `0` | Combustible del jetpack (1-255, se recarga al aterrizar). Distinto de 0: el personaje no salta, se impulsa con el jetpack. -1: jetpack infinito, sin contador en el HUD. |
| **stepsCount** | número | `4` | Cuántos tiles se reservan para las escaleras en diagonal (rampas que el personaje sube andando). Solo vista lateral. |
| **jumpOnEnemies** | sí / no | no | Saltar sobre los enemigos sin recibir daño (lo anula killJumpingOnTop). |
| **killJumpingOnTop** | sí / no | no | Mata a los enemigos saltando encima (solo vista side). |

## Disparo

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **shooting** | sí / no | sí | El protagonista puede disparar. |
| **shootingPreventJump** | sí / no | no | No salta al disparar (disparo + salto). |
| **shootingSideHorizontal** | sí / no | no | Vista side: el disparo (y la espada) solo va a izquierda o derecha, hacia donde mira el personaje; arriba y abajo no disparan en vertical. Desactivado: en todas direcciones. |
| **ammo** | número | `-1` | Munición inicial. -1 = infinita. |
| **ammoIncrement** | número | `10` | Munición que da cada item de munición. |
| **ammoMagazine** | sí / no | no | La munición es un cargador de ammo disparos: se llena otra vez, vacío o a medias, tras ammoReloadTime sin disparar, sin límite de cargadores. En los modos arcade y levels también se llena al cambiar de pantalla. Los items de munición y de arma quedan desconectados (weaponNeedsItem, ammoIncrement, ammoDistance, coinsForAmmo y coinsForWeapon no se usan). Con bullet_sword y boomerang_sword se usa la espada mientras recarga; el boomerang no devuelve munición al volver. |
| **ammoReloadTime** | número | `20` | Con ammoMagazine: tiempo sin disparar que tarda en recargarse el cargador, en décimas de segundo (20 = 2 segundos). |
| **ammoDistance** | sí / no | no | El item de munición da distancia de disparo en vez de munición, por niveles (ammoDistanceLevels): cada nivel suma una parte de bulletDistance (por el redondeo, la total puede diferir un poco). Se empieza con el primero y se vuelve a él al morir. La munición es infinita (ammo y ammoIncrement no se usan). Necesita bulletDistance mayor que 0. En el HUD se muestra como una barra (una posición por nivel) en el hueco de la munición. |
| **ammoDistanceLevels** | número | `4` | Niveles de distancia de disparo de ammoDistance (de 2 a 10): el primero es bulletDistance / niveles y cada item suma esa parte hasta llegar a la total. También son las posiciones de la barra del HUD. |
| **bulletDistance** | número | `0` | Distancia que recorre la bala. 0 = hasta chocar; valores bajos simulan un arma cuerpo a cuerpo. |
| **shootingMode** | `bullet`, `boomerang`, `sword`, `bullet_sword`, `boomerang_sword`, `crosshair` | `bullet` | Arma: bullet (proyectil), boomerang, sword (espada: un golpe que no se mueve, justo al lado del personaje en la dirección pulsada, en 8 direcciones; daña 8x8 como la bala y usa su sprite), bullet_sword o boomerang_sword (el proyectil mientras haya munición y, sin munición, la espada, que no gasta ni muestra sprite). Bullet, boomerang, sword y crosshair gastan munición igual (ammo: -1 = infinita). crosshair (mirilla): no sale bala, el disparo da justo en el centro de la mirilla; se mueve con el personaje y, con el disparo pulsado, solo se mueve ella. Usa crosshair.zxp (si no existe se crea al compilar) y no tiene en cuenta bulletDistance ni permanentMovement. |
| **crosshairSpeed** | `normal`, `double` | `normal` | Con crosshair: velocidad de la mirilla. normal (la del personaje) o double (el doble, también mientras el personaje anda). |
| **crosshairPickup** | `player`, `crosshair`, `both` | `player` | Con crosshair: cómo se cogen los items. player (los toca el personaje), crosshair (solo disparándoles con la mirilla) o both (de las dos formas). El personaje sigue activando los checkpoints y lo que se usa con disparo (tiendas, interruptores, teleports...). Mientras no se pueda disparar por no tener el arma (weaponNeedsItem) o la munición (salvo con ammoMagazine), los coge el personaje. |
| **crosshairCooldown** | número | `7` | Con crosshair: vueltas del juego entre disparo y disparo con el botón pulsado (de 2 a 255). Más bajo = dispara más rápido. |
| **swordFrames** | número | `4` | Con sword: frames que dura cada golpe (no se puede volver a atacar hasta que termina). |
| **weaponNeedsItem** | sí / no | no | Hay que coger el item weapon (tile de tipo weapon) para poder disparar o atacar con el arma; se pierde al morir. |
| **bulletAnimation** | sí / no | no | Bala animada (solo vista side). |
| **bulletDisableCollisions** | sí / no | no | La bala atraviesa paredes (desactiva los bloques rompibles). |
| **bulletsCollisionWithBullets** | sí / no | no | Las balas enemigas chocan con las tuyas. |

## Enemigos

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **maxEnemiesPerScreen** | número | `3` | Máximo de enemigos por pantalla (hasta 8). No pongas más de los que uses para ahorrar memoria. |
| **totalEnemiesPerScreen** | número | `0` | Enemigos que puede tener cada pantalla (hasta 32). Si es mayor que maxEnemiesPerScreen, solo se ven esos a la vez y al morir uno entra el siguiente de la lista (propiedad order del enemigo, o el orden de Tiled), parpadeando. Con enemiesRespawnInScreen la lista vuelve a empezar; sin él, tras el último ya no salen más. 0 = desactivado. |
| **enemiesRotationRandom** | sí / no | no | Con totalEnemiesPerScreen, al morir un enemigo entra uno al azar de la lista en vez del siguiente. |
| **enemiesRespawn** | sí / no | sí | Los enemigos (no invencibles) reaparecen al volver a entrar en la pantalla. |
| **enemiesRespawnInScreen** | sí / no | no | Los enemigos reaparecen tras matarlos sin salir de la pantalla, parpadeando antes. |
| **enemiesSlowDown** | sí / no | no | En lugar de morir, los enemigos se ralentizan y recuperan velocidad poco a poco. |
| **enemiesNormalCollide** | sí / no | no | Los enemigos normales (diagonal) chocan con el escenario. |
| **enemiesPursuitCollide** | sí / no | sí | Los enemigos perseguidores chocan con los tiles no traspasables. |
| **enemiesAlertDistance** | `near`, `medium`, `far` | `near` | Distancia a la que se activan los enemigos en modo alerta: near, medium o far. |
| **enemiesRandomMovements** | sí / no | no | Los enemigos hacen movimientos erráticos dentro de su configuración. |
| **enemiesCollisionProtaDamage** | sí / no | no | El contacto con los enemigos quita vida al enemigo. |
| **enemiesSound** | sí / no | no | Sonido al final del recorrido de los enemigos de una dirección y trampa (gota, golpe...). |
| **enemiesTrapShowWhileStatic** | sí / no | no | Los enemigos trampa se ven mientras están quietos. |
| **shouldKillEnemies** | sí / no | no | No se puede salir de una pantalla con enemigos hasta matarlos a todos. |
| **bossInvinciblePeriod** | número | `0` | Tiempo de invencibilidad del jefe tras recibir un golpe. 0 = desactivado. |
| **dropTile** | número | `0` | Tile que sueltan a veces los enemigos al morir (item o tile). 0 = nada. |

## Disparo enemigo

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **enemiesShoot** | número | `0` | Los enemigos disparan: 1 o más para activarlo, 0 para desactivarlo. |
| **enemiesShootSpeed** | `slow`, `fast` | `fast` | Velocidad de la bala enemiga: slow o fast. |
| **enemiesShootCooldown** | número | `0` | Espera de cada enemigo entre disparos (0-255), contada desde que desaparece su bala. 0 = sin espera. |
| **enemiesShootDirection** | `all`, `horizontal`, `vertical`, `diagonal`, `aimed` | `all` | Direcciones del disparo enemigo. aimed apunta al jugador en cualquier ángulo. |
| **enemiesShootOnlyLookingPlayer** | sí / no | no | Los enemigos solo disparan si van hacia el jugador. |
| **enemiesShootingLookAtPlayer** | sí / no | no | Los enemigos se giran hacia el jugador al disparar. |
| **enemiesBulletCollision** | sí / no | sí | Las balas enemigas chocan con los tiles no traspasables. |

## Objetos y llaves

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **goalItems** | número | `2` | Número de items necesarios para terminar el juego. No se usa en modo arcade; en levels se calcula solo (los items del mapa) y es una misión secundaria: el juego se gana llegando al final. |
| **goalItemsMode** | `manual`, `automatic`, `disabled` | `manual` | Cómo se fija goalItems (normal). manual: el número de goalItems. automatic: todos los items del mapa (se calcula al compilar). disabled: los items no terminan el juego (no hay objetivo; no se puede usar itemsCountdown). En arcade no se usa; en levels siempre se calcula (misión secundaria). |
| **itemsEnabled** | sí / no | sí | Muestra el marcador de items. |
| **itemsCountdown** | sí / no | no | El marcador de items empieza en el total y va bajando. En modo arcade siempre cuenta hacia arriba. |
| **itemsAllBehaviour** | `Always shown`, `Hidden in dark`, `Hidden in light` | `Always shown` | Visibilidad de los items: siempre, ocultos en pantallas oscuras u ocultos con luz. |
| **finalItemTile** | número | `0` | Tile del item final del juego. 0 = sin item final. No funciona en modo arcade ni levels. |
| **finalItemMode** | `Always shown`, `Hide until finish`, `Show until finish` | `Always shown` | Cuándo se ve el item final: siempre, oculto hasta el final o visible hasta el final. No funciona en modo arcade ni levels. |
| **keysEnabled** | sí / no | sí | Activa llaves y puertas. |
| **shouldPickUpItems** | sí / no | no | Los bloques de enemigos también desaparecen al coger el item de la pantalla (solo se admite un item por pantalla). En modo arcade, al coger todos los items de la pantalla. |
| **useBreakableTile** | sí / no | no | Permite usar tiles rompibles. |
| **breakableIndividualArcade** | sí / no | sí | Modo arcade: los tiles rompibles se rompen de uno en uno y no se guarda su estado (ahorra un byte por pantalla; sin levelRestartOnDeath la pantalla no se recarga al morir). Desactivado: como en los demás modos, al romper uno se rompen todos los de la pantalla. |
| **breakableCompletesScreen** | sí / no | no | Al romper los tiles rompibles de la pantalla (si se rompen de uno en uno, al romper el último) se da por completada y se quita el muro de enemigos, como al matar a todos los enemigos. Requiere useBreakableTile. |
| **transpasableItems** | número | `16` | Tamaño de la zona reservada tras el último tile unlockable: los tiles traspasables son los de esa zona menos el último (con 16, son traspasables los 15 siguientes al unlockable). Las escaleras en diagonal (stepsCount) son los primeros de la zona. |
| **respawnKey** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla (no guarda estado por pantalla). |
| **respawnKey2** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnLife** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnAmmo** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnCoin** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnShield** | sí / no | no | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnWeapon** | sí / no | sí | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **respawnLantern** | sí / no | sí | Si vuelve a aparecer al entrar otra vez en la pantalla. |
| **lanternHalo** | sí / no | no | Modo de la linterna. Desactivado: las pantallas oscuras usan tiles_dark.zxp y la linterna ilumina toda la pantalla. Activado: las pantallas oscuras quedan negras (no usa tiles_dark.zxp ni ocupa su memoria) y la linterna solo ilumina un halo alrededor del protagonista, con los tiles de un solo color (lanternHaloColor). En Next, con la linterna, fuera del halo los tiles y los sprites se ven oscurecidos con una trama en lugar de negros. |
| **lanternHaloColor** | atributo de color | `6` | Color del halo de lanternHalo: tinta (color de los tiles y sprites dentro del halo), papel y brillo. En Next solo cuentan la tinta y el brillo (color de los tiles); con 0 (negro) los tiles no se tinen y conservan sus colores. |
| **lanternHaloFlicker** | sí / no | no | El halo de lanternHalo parpadea: lanternHaloColor va sin brillo (se le quita si lo tiene) y se le pone el brillo la mitad de cada ciclo de animacion de los enemigos. Solo 128K. |
| **lanternHaloDim** | número | `70` | Cuanto oscurece la trama de lanternHalo fuera del halo, en %: de 10 a 100, de 10 en 10 (otro valor va a la decena mas cercana; 100 = negro). Solo Next. |

## Monedas

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **coinsEnabled** | sí / no | no | Activa las monedas (necesita tiles de moneda en el mapa). |
| **coinsInitial** | número | `40` | Monedas iniciales. |
| **coinsIncrement** | número | `10` | Monedas que da cada tile de moneda. |
| **coinsForLives** | número | `0` | Monedas necesarias para conseguir vida. 0 = no se compra. |
| **coinsForAmmo** | número | `0` | Monedas necesarias para conseguir munición. 0 = no se compra. |
| **coinsForKey** | número | `0` | Monedas necesarias para conseguir una llave. 0 = no se compra. |
| **coinsForShield** | número | `0` | Monedas necesarias para conseguir el escudo (se compra con la acción sobre su tile). 0 = no se compra. |
| **coinsForWeapon** | número | `0` | Monedas necesarias para conseguir el arma (item weapon, se compra con la acción sobre su tile; el tile se queda). Requiere weaponNeedsItem. 0 = no se compra. |
| **coinsForGlider** | número | `0` | Monedas necesarias para conseguir el planeador (item glider, se compra con la acción sobre su tile; el tile se queda). Requiere el tile glider y jumpGlide desactivado. Con gliderCounter, la compra vuelve a llenar el contador. 0 = no se compra. |

## Tiles especiales

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **codeAction** | `doors`, `enemy blocks`, `doors and enemy blocks` | `doors` | Qué quita el código correcto del tile teclado (propiedad password de la pantalla). doors: las puertas. enemy blocks: los bloques enemigos (la pantalla queda completada, como al matar a todos los enemigos). doors and enemy blocks: las dos cosas a la vez. |
| **trampolinEnabled** | sí / no | no | Activa los trampolines: al tocarlos el jugador salta. |
| **mechanicalBeltEnabled** | sí / no | no | Activa las cintas transportadoras: mueven al jugador en su dirección. |
| **mechanicalBeltSlow** | sí / no | sí | Las cintas van más lentas que el jugador. |
| **glueTileEnabled** | sí / no | no | Activa el tile pegamento: el jugador se pega y no puede saltar y/o va más lento. |
| **glueMode** | `prevent jump and slow down`, `prevent jump`, `slow down` | `prevent jump and slow down` | Efecto del pegamento: impide saltar, ralentiza o ambas. |
| **platformMoveable** | sí / no | no | Plataformas que controla el jugador. |
| **teleportEnabled** | sí / no | no | Activa portales/puertas entre pantallas (se configuran en los atributos de pantalla). No se activan en modo arcade ni levels. |
| **teleportAnimation** | sí / no | no | Animación al teletransportarse (desactívala para simular puertas o escaleras). |
| **teleportDisabledTile** | sí / no | no | Los portales que no funcionan se pintan con otro tile (el anterior al del portal). |
| **teleportSound** | sí / no | no | Sonido al teletransportarse. |

## HUD y mensajes

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **hudMessagesEnabled** | sí / no | no | Muestra mensajes de ayuda al tocar items, puertas... Cada mensaje tiene como máximo 10 letras (se centra en su hueco). |
| **hudMessageGoodColor** | atributo de color | `160` | Color de los mensajes positivos (coger items, monedas, llaves, vidas...): tinta, papel, brillo y parpadeo. Por defecto, negro sobre verde parpadeando. |
| **hudMessageBadColor** | atributo de color | `144` | Color de los mensajes de aviso (falta la llave, monedas insuficientes, pausa, jefe...) y de escudo perdido. Por defecto, negro sobre rojo parpadeando. |
| **hudMessageShieldColor** | atributo de color | `143` | Color del mensaje al conseguir el escudo. Por defecto, blanco sobre azul parpadeando. |
| **hudShowProtaEnergyBar** | sí / no | no | Muestra la energía del protagonista como barra. |
| **hudShowEnemiesEnergyBar** | sí / no | no | Muestra la barra de energía del enemigo/jefe. |
| **hudEnergyBarLength** | número | `10` | Posiciones (caracteres) de las barras de energía del protagonista y de los enemigos, de 2 a 32. Por defecto, 10. La energía de cada barra (livesEnergy, vida de los enemigos, bossEnergy) por la longitud no puede pasar de 255: con 10, energías de 25 como máximo. |
| **hudEnergyBarChar** | número | `32` | Carácter con el que se pintan las barras de energía (protagonista y enemigos; parte llena y vacía). Con el espacio (32, por defecto) la barra se colorea con el papel; con otro carácter, con la tinta. |
| **hudEnergyBarFullColor** | color (0-7) | `4` | Color de la parte llena de las barras de energía (protagonista sin escudo y enemigos). Por defecto, verde. |
| **hudEnergyBarShieldColor** | color (0-7) | `1` | Color de la parte llena de la barra del protagonista con escudo. Por defecto, azul. |
| **hudEnergyBarEmptyColor** | color (0-7) | `2` | Color de la parte vacía de las barras de energía (protagonista y enemigos). Por defecto, rojo. |
| **hudAmmoBarChar** | número | `32` | Carácter de la barra de distancia de disparo (ammoDistance). Con el espacio (32, por defecto) se colorea el papel; con otro carácter, la tinta. Las posiciones que faltan usan hudAmmoBarEmptyColor. |
| **hudAmmoBarColor** | color (0-7) | `6` | Color de la barra de distancia de disparo (ammoDistance). Por defecto, amarillo. |
| **hudAmmoBarEmptyColor** | color (0-7) | `0` | Color de las posiciones que faltan en la barra de distancia de disparo (ammoDistance). Por defecto, negro. |
| **hudShowScreenTitle** | sí / no | no | Muestra el título de cada pantalla en el HUD (máximo 20 caracteres, propiedad title del objeto de atributos de la pantalla; title_&lt;idioma&gt; para otro idioma). Se coloca con el editor del HUD. |
| **hudScreenTitleAlign** | `center`, `start`, `end` | `center` | Alineación del título de pantalla en sus 20 caracteres: start (inicio), center (centro) o end (final). |
| **hudMessagesAlign** | `center`, `start`, `end` | `center` | Alineación de los mensajes del HUD en sus 10 caracteres: start (inicio), center (centro) o end (final). |
| **hudShowLivesMessage** | sí / no | sí | Mensaje al conseguir vida. |
| **hudShowCoinsMessage** | sí / no | sí | Mensaje al coger monedas. |
| **hudShowItemsMessage** | sí / no | sí | Mensaje al coger items. |
| **hudShowAllItemsMessage** | sí / no | sí | Mensaje al coger todos los items (en arcade, los de la pantalla). El texto es TEXT_ALL_ITEMS de los textos del juego. |
| **hudShowAmmoMessage** | sí / no | sí | Mensaje al coger munición. |
| **hudShowKeysMessage** | sí / no | sí | Mensaje al coger llaves. |
| **hudShowDoorMessage** | sí / no | sí | Mensaje al tocar una puerta sin llave. |
| **hudShowEnemiesWallMessage** | sí / no | sí | Mensaje al tocar los bloques de enemigos. |
| **hudShowChecksMessage** | sí / no | sí | Mensaje al pasar por un checkpoint. |
| **hudShowBossMessage** | sí / no | sí | Mensaje relacionado con el jefe. |
| **hudShowChangerMessage** | sí / no | sí | Mensaje al cambiar de personaje con el changer (texto TEXT_CHANGER del editor de textos). |
| **hudShowShieldMessage** | sí / no | sí | Mensaje al coger el escudo (texto TEXT_SHIELD del editor de textos). |
| **hudShowWeaponMessage** | sí / no | sí | Mensaje al coger el item weapon (TEXT_WEAPON de los textos del juego). |
| **hudShowShieldLostMessage** | sí / no | sí | Mensaje al perder el escudo (texto TEXT_SHIELD_LOST del editor de textos). |
| **hudShowPuzzleMessage** | sí / no | sí | Mensaje al fallar el puzle de salidas de una pantalla (atributos puzzle/puzzleExit; texto TEXT_PUZZLE del editor de textos). |
| **hudShowDoorCodeMessage** | sí / no | sí | Mensaje al pedir el código de una puerta (texto TEXT_CODE del editor de textos), en la caja de mensajes del HUD. |

## Mapa del juego

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **gameMapRooms** | sí / no | no | Activa el mapa del juego con las habitaciones. |
| **gameMapXAdjustment** | número | `14` | Posición horizontal del mapa del juego, en caracteres. |
| **gameMapYAdjustment** | número | `10` | Posición vertical del mapa del juego, en caracteres. |
| **gameMapSeparatedRooms** | sí / no | no | Muestra las habitaciones del mapa separadas en lugar de juntas. |
| **gameMapOnlyVisited** | sí / no | no | Solo muestra las pantallas visitadas. |
| **gameMapCurrentChar** | texto | `X` | Carácter que marca la habitación actual en el mapa del juego (uno, sin comillas ni barra \). |
| **gameMapColorVisited** | atributo de color | `15` | Color de las pantallas visitadas en el mapa del juego: tinta, papel, brillo y parpadeo. La habitación actual se pinta con el color de su estado. |
| **gameMapColorNotVisited** | papel y brillo | `23` | Color de las pantallas no visitadas en el mapa del juego: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa solo en la habitación actual. |
| **gameMapColorCompleted** | papel y brillo | `39` | Color de las pantallas completadas en el mapa del juego: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa solo en la habitación actual. |
| **gameMapCurrentShowChar** | sí / no | sí | Muestra el carácter de la habitación actual (si no, solo su color y parpadeo). |

## Textos de aventura

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **adventureTexts** | sí / no | no | Activa los textos de aventura. |
| **adventureTextsLength** | `30`, `45`, `60`, `75`, `90` | `30` | Longitud máxima de los textos, para optimizar espacio. |
| **adventureTextsClearScreen** | sí / no | no | Limpia la pantalla al mostrar los textos (admite adventuretexts.scr a pantalla completa). |
| **adventureTextsBackgroundColor** | atributo de color (0 = sin color) | `0` | Color de pantalla al mostrar los textos (anula adventureTextsClearScreen). |
| **adventureTextsAcceptWithFire** | sí / no | no | Los mensajes se aceptan pulsando disparo. |
| **adventureTextsHideTiles** | sí / no | no | Oculta los tiles de pasos de la aventura mientras no se puedan coger. |
| **adventureTextsShowTiles** | sí / no | no | Pinta los tiles de pasos de la aventura solo cuando se pueden coger. |
| **adventureTextsSound** | sí / no | no | Sonido de máquina de escribir al mostrar los textos. |

## Sonido y música

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **soundSteps** | sí / no | no | Sonido de pasos con el beeper al andar y al subir o bajar escaleras. Sin música (si el juego no tiene, si se quita en el menú o en las pantallas sin música), salvo con soundWithMusic. |
| **soundJump** | sí / no | no | Sonido del salto con el beeper (como en Bomb Jack): una nota más aguda cuanto más alto está el personaje, al saltar y al caer. Solo vista lateral; sin música salvo con soundWithMusic, igual que soundSteps. |
| **soundStepsTone** | `very low`, `low`, `medium`, `high`, `very high` | `medium` | Tono del sonido de pasos: very low, low, medium, high o very high (de más grave a más agudo). |
| **soundJumpTone** | `very low`, `low`, `medium`, `high`, `very high` | `medium` | Tono del sonido de salto: very low, low, medium, high o very high (de más grave a más agudo). |
| **soundWithMusic** | sí / no | no | Los sonidos de pasos (soundSteps) y salto (soundJump) suenan también con la música. |
| **musicEnabled** | sí / no | no | Activa la música (128K). |
| **bossMusic** | sí / no | no | Suena la música 3 (music3) al entrar en la pantalla de un jefe vivo (bossEnergy en los atributos de pantalla). Al matar al jefe se para la música, como en una pantalla no_music (vuelve en la siguiente pantalla que tenga atributo music); si ya estaba muerto al entrar, no se cambia la que haya. Requiere música y music3.tap. |
| **musicToggleEnabled** | sí / no | no | Permite activar/desactivar la música desde el menú pulsando M. |
| **newBeeperPlayer** | sí / no | sí | Usa el nuevo reproductor de efectos del beeper. |

## ZX Spectrum 128K

Sólo en ZX Spectrum 128K.

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **ulaPlusValidation** | sí / no | no | Detecta si hay ULAplus disponible y, si la hay, usa su paleta. La paleta sale de los tiles (tiles_ulaplus.zxp si existe, si no tiles.zxp) y es obligatoria. Usa también las pantallas _ulaplus.scr si existen. |
| **graphicsSpriteColors** | sí / no | no | Los sprites tienen color propio (jugador y enemigos). |
| **playerColor** | atributo de color (0 = sin color) | `0` | Color del sprite del jugador (requiere graphicsSpriteColors). 0 = el del fondo. |
| **itemsMulticolor** | sí / no | no | Los items cambian de color continuamente. No funciona en modo arcade. |

## ZX Spectrum Next

Sólo en ZX Spectrum Next.

| Atributo | Valores | Por defecto | Descripción |
|---|---|---|---|
| **nextTileFlash** | sí / no | sí | Los tiles con FLASH en su atributo de tiles.zxp / tiles_dark.zxp parpadean durante la partida, como en 128K (intercambiando sus dos colores en la paleta). Solo tiles de 2 colores. |
| **screenScrollTransition** | sí / no | no | Al cambiar de pantalla, la pantalla vieja se desplaza y entra la nueva con scroll (de 16 en 16 píxeles), en horizontal o en vertical según por dónde se salga. El HUD no se mueve. No se hace al pasar de nivel ni en arcade. |
| **nextHudBackground** | sí / no | no | Las celdas vacías (tile 0) no tapan el HUD: lo que haya dibujado en hud.png / hud.scr en la zona de juego hace de fondo de todas las pantallas. Los demás tiles siguen siendo opacos. |
