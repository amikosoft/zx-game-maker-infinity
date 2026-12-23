import json
import os
import re
from pathlib import Path

# Catalogo de los atributos del juego: las propiedades globales que antes iban en maps.tmx
# (las del mapa, no las de pantallas u objetos) y que ahora guarda cada proyecto en
# gameAttributes.json (ver GameAttributes.py).
#
# Cada propiedad: (nombre, tipo, valor por defecto, descripcion es, descripcion en)
#   tipo: "bool", "int", "str" o "enum:<NombreTipoTiled>" (los valores salen de maps.tiled-project)
#   valor por defecto: el que usa tiled-build.py cuando el atributo no esta definido
#
# Al anadir una propiedad nueva al motor, anadela aqui para que aparezca en el editor;
# las que tenga el proyecto y no figuren en el catalogo salen en "Otras".

MAP_PROPERTY_CATEGORIES = [
    ("game", "Juego y modos", "Game and modes", [
        ("gameName", "str", "Game Name",
         "Nombre del juego. Aparece en la carga y da nombre al .tap. Máximo 10 caracteres, sin acentos ni ñ.",
         "Game name. Shown while loading and used as the .tap name. Max 10 characters, no accents."),
        ("gameLanguage", "enum:gameLanguages", "en",
         "Idioma de los textos del juego (es, en...). Debe existir langs/texts_<idioma>.bas en el proyecto.",
         "Language of the game texts (es, en...). langs/texts_<language>.bas must exist in the project."),
        ("gameView", "enum:gameView", "side",
         "Vista del juego: side (plataformas, con gravedad) u overhead (vista cenital).",
         "Game view: side (platformer, with gravity) or overhead (top-down)."),
        ("gameMode", "enum:gameMode", "normal",
         "Modo de juego. normal: mapa libre. arcade: hay que limpiar cada pantalla (matar enemigos / coger objetos) para pasar a la siguiente. levels: el juego se organiza por niveles (cada fila del mapa es un nivel) y al abrir la puerta del nivel se pasa al siguiente. vertical levels: como levels, pero cada columna del mapa es un nivel; arriba y abajo se cambia de pantalla y por los lados se vuelve por el lado contrario. El personaje empieza arriba o abajo de la primera columna y cada nivel empieza en la misma fila.",
         "Game mode. normal: free map. arcade: each screen must be cleared (enemies / items) to move to the next one. levels: the game is organised in levels (each map row is a level) and opening the level door takes you to the next one. vertical levels: like levels, but each map column is a level; up and down change screen and leaving through a side brings you back on the opposite side. The player starts at the top or bottom of the first column and every level starts on the same row."),
        ("finalBossMode", "enum:goalModes", "victory",
         "Qué pasa al matar al jefe final (pantalla con finalScreen). victory: se gana la partida. darkness: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida (la linterna sigue dando luz y los interruptores ya no aclaran) y el juego se gana como si no hubiera pantalla final. Sin efecto en modo niveles.",
         "What happens when the final boss (screen with finalScreen) is killed. victory: the game is won. darkness: the game is not won; every screen becomes dark until the game ends (the lantern still gives light and switchers no longer light up) and the game is won as if there were no final screen. No effect in levels mode."),
        ("allItemsMode", "enum:goalModes", "victory",
         "Qué pasa al conseguir todos los ítems (goalItems). victory: se gana la partida (o aparece el ítem final). darkness: no se gana; todas las pantallas pasan a ser oscuras hasta acabar la partida (la linterna sigue dando luz y los interruptores ya no aclaran) y hay que ganar de otra forma (ítem final, que sigue apareciendo, o jefe final en victory). Sin efecto en arcade, niveles ni con goalItemsMode disabled.",
         "What happens when all the items (goalItems) are collected. victory: the game is won (or the final item appears). darkness: the game is not won; every screen becomes dark until the game ends (the lantern still gives light and switchers no longer light up) and the game must be won another way (final item, which still appears, or final boss in victory). No effect in arcade, levels or with goalItemsMode disabled."),
        ("consoleMode", "enum:consoleMode", "No",
         "Modo consola (The Spectrum): controles y menús adaptados a joystick, sin redefinir teclas.",
         "Console mode (The Spectrum): joystick-friendly controls and menus, no key redefinition."),
        ("password", "str", "",
         "Contraseña que se pide al empezar (8 caracteres alfanuméricos). Vacío = sin contraseña.",
         "Password asked at start (8 alphanumeric characters). Empty = no password."),
        ("explorationModeEnabled", "bool", False,
         "Permite elegir en el menú entre modo arcade y exploración.",
         "Lets the player choose between arcade and exploration mode in the menu."),
        ("explorationModeStart", "enum:explorationModeStart", "arcade",
         "Modo con el que empieza seleccionado el menú cuando explorationModeEnabled está activo: arcade o exploration.",
         "Mode selected in the menu at start when explorationModeEnabled is on: arcade or exploration."),
    ]),
    ("arcadeLevels", "Modos arcade y levels", "Arcade and levels modes", [
        ("levelRestartOnDeath", "bool", False,
         "Al perder una vida se reinicia el nivel entero (en arcade, la pantalla; en levels, todas las pantallas del nivel): objetos, enemigos y bloques rotos vuelven a su estado inicial y el personaje a su inicio. En estos modos no hay banderas (checkpoints).",
         "When a life is lost the whole level restarts (in arcade, the screen; in levels, all the level's screens): objects, enemies and broken blocks go back to their initial state and the player to the start. There are no flags (checkpoints) in these modes."),
        ("levelCompleteBig", "bool", False,
         "Modos arcade y levels: el mensaje de nivel completado se muestra a doble tamaño (16x16 por letra, máximo 16 caracteres).",
         "Arcade and levels modes: the level complete message is shown at double size (16x16 per letter, 16 characters max)."),
        ("levelCompleteWait", "enum:levelCompleteWait", "time",
         "Al completar el nivel, cuándo se continúa: time (pasado levelCompleteFrames), enter (al pulsar ENTER) o fire (al pulsar disparo). Con enter o fire se indica la tecla bajo el mensaje.",
         "When the level is complete, when to continue: time (after levelCompleteFrames), enter (pressing ENTER) or fire (pressing fire). With enter or fire the key is shown under the message."),
        ("levelCompleteFrames", "int", 100,
         "Con levelCompleteWait = time: frames que se muestra el mensaje o la pantalla de nivel completado (50 = 1 segundo). 0 = sin mensaje.",
         "With levelCompleteWait = time: frames the level complete message or screen is shown (50 = 1 second). 0 = no message."),
        ("levelCompleteClear", "bool", False,
         "Modos arcade y levels: al completar el nivel se limpia la zona de juego antes de mostrar el mensaje.",
         "Arcade and levels modes: the play area is cleared before showing the level complete message."),
        ("levelCompleteMulticolor", "bool", False,
         "Modos arcade y levels: cada letra del mensaje de nivel completado se pinta con una tinta distinta, del 1 al 7.",
         "Arcade and levels modes: each letter of the level complete message is painted with a different ink, 1 to 7."),
        ("levelCompleteMusic", "bool", False,
         "Modos arcade y levels: suena la música 3 (music3) mientras se muestra el mensaje de nivel completado; después vuelve la del juego. Requiere música y music3.tap.",
         "Arcade and levels modes: music 3 (music3) plays while the level complete message is shown; then the game music returns. Requires music and music3.tap."),
        ("levelCompleteColor", "int", 0,
         "Modos arcade y levels: color al que cambian los tiles de la pantalla al completar el nivel (como livesDeadBackgroundColor al morir). 0 = sin cambio.",
         "Arcade and levels modes: colour the screen tiles change to when the level is complete (like livesDeadBackgroundColor when dying). 0 = no change."),
    ]),
    ("menu", "Menú y controles", "Menu and controls", [
        ("waitPressKeyAfterLoad", "bool", False,
         "Tras la carga espera a que se pulse una tecla antes de mostrar el menú.",
         "After loading, waits for a key press before showing the menu."),
        ("redefineKeysEnabled", "bool", False,
         "Añade al menú la opción de redefinir teclas.",
         "Adds the redefine keys option to the menu."),
        ("buttonPauseEnabled", "bool", False,
         "Permite pausar la partida con una tecla.",
         "Allows pausing the game with a key."),
        ("buttonQuitEnabled", "bool", False,
         "Permite abandonar la partida con una tecla (no en modo consola).",
         "Allows quitting the game with a key (not in console mode)."),
        ("playerReadyConfirmation", "bool", False,
         "Tras morir espera confirmación del jugador mostrando la parte oculta de hud.scr (requiere vidas con tumba).",
         "After dying, waits for player confirmation showing the hidden part of hud.scr (requires graveyard lives)."),
        ("hiScore", "bool", False,
         "Activa la puntuación y guarda el récord, que se muestra en el menú.",
         "Enables scoring and keeps the hi-score, shown in the menu."),
        ("demoModeEnabled", "bool", False,
         "Modo demostración: con el menú inactivo se muestran pantallas del juego en movimiento.",
         "Demo mode: when the menu is idle, game screens are shown running."),
        ("demoModeIdleSeconds", "int", 15,
         "Segundos de inactividad en el menú antes de empezar la demostración.",
         "Idle seconds in the menu before the demo starts."),
        ("demoModeScreenSeconds", "int", 4,
         "Segundos que se muestra cada pantalla en la demostración.",
         "Seconds each screen is shown during the demo."),
    ]),
    ("colors", "Colores y pantalla", "Colours and screen", [
        ("ink", "int", 7,
         "Color de tinta durante el juego (0-7).",
         "Ink colour in game (0-7)."),
        ("paper", "int", 0,
         "Color de papel durante el juego (0-7).",
         "Paper colour in game (0-7)."),
        ("bright", "int", 0,
         "Usa brillo en la combinación de colores (tinta, papel y fondo).",
         "Uses bright in the colour combination (ink, paper and background)."),
        ("border", "int", 0,
         "Color del borde durante el juego (0-7).",
         "Border colour in game (0-7)."),
        ("borderDamageColor", "str", "0",
         "Color al que cambia el borde al recibir daño (si es distinto de border).",
         "Colour the border flashes when taking damage (if different from border)."),
        ("backgroundAttribute", "int", 7,
         "Atributo de fondo del juego (tinta, papel, brillo y parpadeo).",
         "Game background attribute (ink, paper, bright and flash)."),
        ("fontCustom", "enum:fontCustomTypes", "default",
         "Fuente de los textos del juego (src/bin/fnts).",
         "Font used for the game texts (src/bin/fnts)."),
        ("layoutSkipWidth", "int", 0,
         "Caracteres que se desplaza a la derecha el área de juego (junto con el ancho no puede superar 32).",
         "Characters the play area is moved to the right (together with the width it can't exceed 32)."),
        ("layoutSkipHeight", "int", 0,
         "Caracteres que se desplaza hacia abajo el área de juego (junto con el alto no puede superar 24).",
         "Characters the play area is moved down (together with the height it can't exceed 24)."),
    ]),
    ("graphics", "Gráficos y animación", "Graphics and animation", [
        ("spritesDrawMode", "enum:spritesDrawModes", "normal",
         "Cómo se dibujan los sprites sobre el fondo. normal: se suman al fondo. mask: lo tapan con una máscara automática (ocupa el doble en el banco de sprites). xor: lo invierten. clean_tiles: las celdas con tile por las que pasa el sprite se borran enteras (sin tiles de primer plano).",
         "How sprites are drawn over the background. normal: added to the background. mask: cover it with an automatic mask (twice the space in the sprites bank). xor: invert it. clean_tiles: the tile cells the sprite goes over are fully erased (no front tiles)."),
        ("spritesAlternativeMode", "enum:spritesAlternativeModes", "screens",
         "Qué activa el juego de sprites alternativo (sprites_alt.zxp). screens: las pantallas con sprites_alternative. darkness: las pantallas oscuras (dark o switcher). screens&darkness: cualquiera de las dos. Si nada lo activa no ocupa memoria.",
         "What enables the alternative sprite set (sprites_alt.zxp). screens: screens with sprites_alternative. darkness: dark screens (dark or switcher). screens&darkness: either. If nothing enables it, it takes no memory."),
        ("animatePeriodTile", "int", 10,
         "Velocidad de animación de los tiles: mayor número, animación más lenta.",
         "Tile animation speed: higher number, slower animation."),
        ("idleTime", "int", 0,
         "Tiempo de espera hasta la animación idle del protagonista. 0 = desactivada.",
         "Wait time before the main character idle animation. 0 = disabled."),
        ("maxAnimatedTilesPerScreen", "int", 6,
         "Máximo de tiles animados por pantalla.",
         "Maximum animated tiles per screen."),
        ("animatedTilesMode", "enum:animatedTilesModes", "Standar",
         "Comportamiento de los tiles animados: normales, desaparecen los sólidos o desaparecen todos.",
         "Animated tiles behaviour: standard, solid ones disappear, or all disappear."),
        ("fadeTilesInScreenMax", "int", 0,
         "Cuántos tiles que se desvanecen puede haber por pantalla. 0 = desactivado.",
         "How many fading tiles a screen can have. 0 = disabled."),
        ("fadeTilesFramesCount", "int", 0,
         "Fotogramas hasta que un tile se desvanece; al quedar un 33% cambia de aspecto.",
         "Frames until a tile fades; it changes look when 33% remains."),
    ]),
    ("player", "Protagonista y vidas", "Player and lives", [
        ("initialLife", "int", 40,
         "Vida inicial del protagonista.",
         "Main character initial life."),
        ("damageAmount", "int", 5,
         "Daño que hacen los enemigos al protagonista.",
         "Damage enemies deal to the main character."),
        ("lifeAmount", "int", 5,
         "Vida que dan los items de vida.",
         "Life given by life items."),
        ("secondCharacter", "enum:secondCharacterModes", "disabled",
         "Segundo protagonista (filas 2 y 3 de la hoja de sprites). alternative skin: el tile changer alterna entre los dos. shield: el tile shield da un escudo (otra barra de energía completa, en azul) con el aspecto del segundo; requiere energía. Sin esos tiles en el mapa no se activa. menu: se elige personaje en el menú con la tecla C antes de cada partida. weapon: lleva el aspecto del segundo mientras tiene el arma (item weapon) o, sin item weapon, mientras le quede munición.",
         "Second main character (rows 2 and 3 of the sprite sheet). alternative skin: the changer tile switches between both. shield: the shield tile gives a shield (another full energy bar, in blue) with the second look; needs energy. Without those tiles in the map it is not enabled. menu: the character is chosen in the menu with the C key before each game. weapon: it has the second look while it carries the weapon (weapon item) or, without the weapon item, while it has ammo left."),
        ("livesMode", "enum:livesMode", "disabled",
         "Modo vidas: cada daño quita una vida. instant respawn reaparece al momento; show graveyard muestra la tumba.",
         "Lives mode: each hit costs a life. instant respawn respawns at once; show graveyard shows a grave."),
        ("livesEnergy", "int", 0,
         "Energía por vida en modo vidas, para que no se pierda una vida a cada golpe.",
         "Energy per life in lives mode, so a single hit doesn't cost a life."),
        ("livesDeadBackgroundColor", "int", 0,
         "Color del escenario al morir (solo con vidas show graveyard). En arcade con breakableIndividualArcade necesita levelRestartOnDeath: sin él la pantalla no se recarga al morir (los bloques rotos siguen rotos).",
         "Scenery colour when dying (only with show graveyard lives). In arcade with breakableIndividualArcade it needs levelRestartOnDeath: without it the screen is not reloaded on death (broken blocks stay broken)."),
        ("checkpointsEnabled", "bool", False,
         "En modo vidas, revive desde la última bandera por la que haya pasado el jugador. No funciona en modo arcade ni levels.",
         "In lives mode, respawns at the last flag the player went through. Not available in arcade or levels mode."),
        ("invincibleItemPeriod", "int", 0,
         "Duración de la invencibilidad que da el item invincible (máximo 255).",
         "Duration of the invincibility given by the invincible item (max 255)."),
        ("permanentMovement", "enum:permanentMovementModes", "Disabled",
         "Movimiento permanente del protagonista: libre, se para al chocar o rebota (rebote no vale en overhead).",
         "Permanent main character movement: free, stops on collision, or bounces (bounce not in overhead)."),
    ]),
    ("jump", "Salto y movimiento", "Jump and movement", [
        ("jumpType", "enum:jumpType", "constant",
         "Tipo de salto: constant (normal, 5 tiles), bombjack (muy alto, 16 tiles), accelerated, smooth (frena al final), mini (corto), levitate (sube poco y flota) o custom (el que se dibuja en el editor de salto).",
         "Jump type: constant (normal, 5 tiles), bombjack (very high, 16 tiles), accelerated, smooth (slows down at the top), mini (short), levitate (rises a little and floats) or custom (the one drawn in the jump editor)."),
        ("jumpDouble", "bool", False,
         "Doble salto (salto + soltar + salto) o salto más largo manteniendo pulsado.",
         "Double jump (jump + release + jump) or a longer jump holding the key."),
        ("jumpGlide", "bool", False,
         "Planeo: manteniendo pulsado el salto mientras cae, el personaje cae a la mitad de velocidad (como en Bomb Jack).",
         "Glide: holding jump while falling makes the character fall at half speed (like Bomb Jack)."),
        ("glideHorizontal", "bool", False,
         "Modo de planeo horizontal (con jumpGlide o el item glider): en vez de caer a mitad de velocidad, mantiene la altura mientras planea (sigue moviéndose a izquierda y derecha).",
         "Glide mode horizontal (with jumpGlide or the glider item): instead of falling at half speed, keeps its height while gliding (it can still move left and right)."),
        ("respawnGlider", "bool", False,
         "Si el planeador vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether the glider reappears when you enter the screen again."),
        ("gliderCounter", "bool", False,
         "Planeador con contador: planea mientras cae y el contador baja; al llegar a 0 se pierde. Desactivado: planea mientras lo lleves.",
         "Glider with a counter: glides while falling and the counter goes down; at 0 it is lost. Disabled: glides while you carry it."),
        ("gliderFuel", "int", 150,
         "Pasos de planeo del contador (con gliderCounter). Cada cuadro en el que planea gasta 1.",
         "Glide steps of the counter (with gliderCounter). Each frame of gliding uses 1."),
        ("jumpWalls", "bool", False,
         "Permite saltar desde las paredes.",
         "Allows jumping off walls."),
        ("jumpCancelAllowed", "bool", False,
         "Permite cancelar el salto a la mitad pulsando abajo.",
         "Allows cancelling a jump halfway by pressing down."),
        ("jumpContinuous", "bool", False,
         "El protagonista salta continuamente sin pulsar salto (no se usan arriba ni abajo y no se redefinen). Solo vista lateral.",
         "The player keeps jumping without pressing jump (up and down are not used or redefined). Side view only."),
        ("gravityLow", "bool", False,
         "Gravedad más baja: el personaje flota.",
         "Lower gravity: the character floats."),
        ("jetPackFuel", "int", 0,
         "Combustible del jetpack (1-255, se recarga al aterrizar). Distinto de 0: el personaje no salta, se impulsa con el jetpack. -1: jetpack infinito, sin contador en el HUD.",
         "Jetpack fuel (1-255, refilled when landing). Non-zero: the character doesn't jump, it flies with the jetpack. -1: infinite jetpack, with no counter in the HUD."),
        ("stepsCount", "int", 4,
         "Cuántos tiles se reservan para las escaleras en diagonal (rampas que el personaje sube andando). Solo vista lateral.",
         "How many tiles are reserved for diagonal steps (ramps the character walks up). Side view only."),
        ("jumpOnEnemies", "bool", False,
         "Saltar sobre los enemigos sin recibir daño (lo anula killJumpingOnTop).",
         "Jump on enemies without taking damage (overridden by killJumpingOnTop)."),
        ("killJumpingOnTop", "bool", False,
         "Mata a los enemigos saltando encima (solo vista side).",
         "Kills enemies by jumping on them (side view only)."),
    ]),
    ("shooting", "Disparo", "Shooting", [
        ("shooting", "bool", True,
         "El protagonista puede disparar.",
         "The main character can shoot."),
        ("shootingPreventJump", "bool", False,
         "No salta al disparar (disparo + salto).",
         "Doesn't jump when shooting (fire + jump)."),
        ("shootingSideHorizontal", "bool", False,
         "Vista side: el disparo (y la espada) solo va a izquierda o derecha, hacia donde mira el personaje; arriba y abajo no disparan en vertical. Desactivado: en todas direcciones.",
         "Side view: shots (and the sword) only go left or right, where the character faces; up and down don't shoot vertically. Off: all directions."),
        ("ammo", "int", -1,
         "Munición inicial. -1 = infinita.",
         "Initial ammo. -1 = infinite."),
        ("ammoIncrement", "int", 10,
         "Munición que da cada item de munición.",
         "Ammo given by each ammo item."),
        ("ammoMagazine", "bool", False,
         "La munición es un cargador de ammo disparos: se llena otra vez, vacío o a medias, tras ammoReloadTime sin disparar, sin límite de cargadores. En los modos arcade y levels también se llena al cambiar de pantalla. Los items de munición y de arma quedan desconectados (weaponNeedsItem, ammoIncrement, ammoDistance, coinsForAmmo y coinsForWeapon no se usan). Con bullet_sword y boomerang_sword se usa la espada mientras recarga; el boomerang no devuelve munición al volver.",
         "Ammo is a magazine of ammo shots: it fills up again, empty or not, after ammoReloadTime without shooting, with unlimited magazines. In arcade and levels modes it also fills up when changing screen. Ammo and weapon items are disconnected (weaponNeedsItem, ammoIncrement, ammoDistance, coinsForAmmo and coinsForWeapon are not used). With bullet_sword and boomerang_sword the sword is used while reloading; the boomerang doesn't give its ammo back when it returns."),
        ("ammoReloadTime", "int", 20,
         "Con ammoMagazine: tiempo sin disparar que tarda en recargarse el cargador, en décimas de segundo (20 = 2 segundos).",
         "With ammoMagazine: time without shooting the magazine takes to reload, in tenths of a second (20 = 2 seconds)."),
        ("ammoDistance", "bool", False,
         "El item de munición da distancia de disparo en vez de munición, por niveles (ammoDistanceLevels): cada nivel suma una parte de bulletDistance (por el redondeo, la total puede diferir un poco). Se empieza con el primero y se vuelve a él al morir. La munición es infinita (ammo y ammoIncrement no se usan). Necesita bulletDistance mayor que 0. En el HUD se muestra como una barra (una posición por nivel) en el hueco de la munición.",
         "The ammo item gives shooting distance instead of ammo, in levels (ammoDistanceLevels): each level adds a part of bulletDistance (rounding may make the full one differ slightly). You start with the first one and go back to it when dying. Ammo is infinite (ammo and ammoIncrement are not used). Needs bulletDistance greater than 0. The HUD shows it as a bar (one position per level) in the ammo slot."),
        ("ammoDistanceLevels", "int", 4,
         "Niveles de distancia de disparo de ammoDistance (de 2 a 10): el primero es bulletDistance / niveles y cada item suma esa parte hasta llegar a la total. También son las posiciones de la barra del HUD.",
         "Shooting distance levels of ammoDistance (2 to 10): the first one is bulletDistance / levels and each item adds that part until reaching the full one. They are also the positions of the HUD bar."),
        ("bulletDistance", "int", 0,
         "Distancia que recorre la bala. 0 = hasta chocar; valores bajos simulan un arma cuerpo a cuerpo.",
         "Distance the bullet travels. 0 = until it hits; low values simulate a melee weapon."),
        ("shootingMode", "enum:shootingMode", "bullet",
         "Arma: bullet (proyectil), boomerang, sword (espada: un golpe que no se mueve, justo al lado del personaje en la dirección pulsada, en 8 direcciones; daña 8x8 como la bala y usa su sprite), bullet_sword o boomerang_sword (el proyectil mientras haya munición y, sin munición, la espada, que no gasta ni muestra sprite). Bullet, boomerang, sword y crosshair gastan munición igual (ammo: -1 = infinita). crosshair (mirilla): no sale bala, el disparo da justo en el centro de la mirilla; se mueve con el personaje y, con el disparo pulsado, solo se mueve ella. Usa crosshair.zxp (si no existe se crea al compilar) y no tiene en cuenta bulletDistance ni permanentMovement.",
         "Weapon: bullet (projectile), boomerang, sword (a hit that doesn't move, right next to the player in the pressed direction, 8 directions; 8x8 damage like the bullet, with its sprite), bullet_sword or boomerang_sword (the projectile while there is ammo and, without ammo, the sword, which costs nothing and shows no sprite). Bullet, boomerang, sword and crosshair use ammo the same way (ammo: -1 = infinite). crosshair: no bullet, the shot hits right at the center of the crosshair; it moves along with the player and, while fire is held, only the crosshair moves. Uses crosshair.zxp (created when building if missing) and ignores bulletDistance and permanentMovement."),
        ("crosshairSpeed", "enum:crosshairSpeed", "normal",
         "Con crosshair: velocidad de la mirilla. normal (la del personaje) o double (el doble, también mientras el personaje anda).",
         "With crosshair: speed of the crosshair. normal (same as the player) or double (twice as fast, also while the player walks)."),
        ("crosshairPickup", "enum:crosshairPickup", "player",
         "Con crosshair: cómo se cogen los items. player (los toca el personaje), crosshair (solo disparándoles con la mirilla) o both (de las dos formas). El personaje sigue activando los checkpoints y lo que se usa con disparo (tiendas, interruptores, teleports...). Mientras no se pueda disparar por no tener el arma (weaponNeedsItem) o la munición (salvo con ammoMagazine), los coge el personaje.",
         "With crosshair: how items are picked up. player (the player touches them), crosshair (only by shooting them with the crosshair) or both. The player still activates checkpoints and whatever is used with fire (shops, switches, teleports...). While you can't shoot because you lack the weapon (weaponNeedsItem) or ammo (except with ammoMagazine), the player picks them up."),
        ("crosshairCooldown", "int", 7,
         "Con crosshair: vueltas del juego entre disparo y disparo con el botón pulsado (de 2 a 255). Más bajo = dispara más rápido.",
         "With crosshair: game loops between shots while fire is held (2 to 255). Lower = faster shooting."),
        ("swordFrames", "int", 4,
         "Con sword: frames que dura cada golpe (no se puede volver a atacar hasta que termina).",
         "With sword: frames each hit lasts (you can't attack again until it ends)."),
        ("weaponNeedsItem", "bool", False,
         "Hay que coger el item weapon (tile de tipo weapon) para poder disparar o atacar con el arma; se pierde al morir.",
         "The weapon item (tile of type weapon) must be picked up to shoot or attack with the weapon; it is lost when dying."),
        ("bulletAnimation", "bool", False,
         "Bala animada (solo vista side).",
         "Animated bullet (side view only)."),
        ("bulletDisableCollisions", "bool", False,
         "La bala atraviesa paredes (desactiva los bloques rompibles).",
         "The bullet goes through walls (disables breakable blocks)."),
        ("bulletsCollisionWithBullets", "bool", False,
         "Las balas enemigas chocan con las tuyas.",
         "Enemy bullets collide with yours."),
    ]),
    ("enemies", "Enemigos", "Enemies", [
        ("maxEnemiesPerScreen", "int", 3,
         "Máximo de enemigos por pantalla (hasta 8). No pongas más de los que uses para ahorrar memoria.",
         "Maximum enemies per screen (up to 8). Don't set more than you use, to save memory."),
        ("totalEnemiesPerScreen", "int", 0,
         "Enemigos que puede tener cada pantalla (hasta 32). Si es mayor que maxEnemiesPerScreen, solo se ven esos a la vez y al morir uno entra el siguiente de la lista (propiedad order del enemigo, o el orden de Tiled), parpadeando. Con enemiesRespawnInScreen la lista vuelve a empezar; sin él, tras el último ya no salen más. 0 = desactivado.",
         "Enemies each screen can have (up to 32). If greater than maxEnemiesPerScreen, only that many are shown at once and when one dies the next one in the list (enemy order property, or Tiled order) comes in, blinking. With enemiesRespawnInScreen the list starts over; without it, no more come after the last one. 0 = disabled."),
        ("enemiesRotationRandom", "bool", False,
         "Con totalEnemiesPerScreen, al morir un enemigo entra uno al azar de la lista en vez del siguiente.",
         "With totalEnemiesPerScreen, when an enemy dies a random one from the list comes in instead of the next one."),
        ("enemiesRespawn", "bool", True,
         "Los enemigos (no invencibles) reaparecen al volver a entrar en la pantalla.",
         "Enemies (not invincible) come back when re-entering the screen."),
        ("enemiesRespawnInScreen", "bool", False,
         "Los enemigos reaparecen tras matarlos sin salir de la pantalla, parpadeando antes.",
         "Enemies respawn after being killed without leaving the screen, blinking first."),
        ("enemiesSlowDown", "bool", False,
         "En lugar de morir, los enemigos se ralentizan y recuperan velocidad poco a poco.",
         "Instead of dying, enemies slow down and gradually recover their speed."),
        ("enemiesNormalCollide", "bool", False,
         "Los enemigos normales (diagonal) chocan con el escenario.",
         "Normal (diagonal) enemies collide with the scenery."),
        ("enemiesPursuitCollide", "bool", True,
         "Los enemigos perseguidores chocan con los tiles no traspasables.",
         "Pursuing enemies collide with non-passable tiles."),
        ("enemiesAlertDistance", "enum:enemiesAlertDistance", "near",
         "Distancia a la que se activan los enemigos en modo alerta: near, medium o far.",
         "Distance at which alert-mode enemies activate: near, medium or far."),
        ("enemiesRandomMovements", "bool", False,
         "Los enemigos hacen movimientos erráticos dentro de su configuración.",
         "Enemies move erratically within their configuration."),
        ("enemiesCollisionProtaDamage", "bool", False,
         "El contacto con los enemigos quita vida al enemigo.",
         "Touching enemies damages enemy."),
        ("enemiesSound", "bool", False,
         "Sonido al final del recorrido de los enemigos de una dirección y trampa (gota, golpe...).",
         "Sound at the end of the path of one-direction and trap enemies (drop, hit...)."),
        ("enemiesTrapShowWhileStatic", "bool", False,
         "Los enemigos trampa se ven mientras están quietos.",
         "Trap enemies are visible while static."),
        ("shouldKillEnemies", "bool", False,
         "No se puede salir de una pantalla con enemigos hasta matarlos a todos.",
         "You can't leave a screen with enemies until all are killed."),
        ("bossInvinciblePeriod", "int", 0,
         "Tiempo de invencibilidad del jefe tras recibir un golpe. 0 = desactivado.",
         "Boss invincibility time after being hit. 0 = disabled."),
        ("dropTile", "int", 0,
         "Tile que sueltan a veces los enemigos al morir (item o tile). 0 = nada.",
         "Tile enemies sometimes drop when killed (item or tile). 0 = nothing."),
    ]),
    ("enemyShots", "Disparo enemigo", "Enemy shots", [
        ("enemiesShoot", "int", 0,
         "Los enemigos disparan: 1 o más para activarlo, 0 para desactivarlo.",
         "Enemies shoot: 1 or more to enable, 0 to disable."),
        ("enemiesShootSpeed", "enum:enemiesShootSpeed", "fast",
         "Velocidad de la bala enemiga: slow o fast.",
         "Enemy bullet speed: slow or fast."),
        ("enemiesShootCooldown", "int", 0,
         "Espera de cada enemigo entre disparos (0-255), contada desde que desaparece su bala. 0 = sin espera.",
         "Wait between shots for each enemy (0-255), counted from when its bullet disappears. 0 = no wait."),
        ("enemiesShootDirection", "enum:enemiesShootDirection", "all",
         "Direcciones del disparo enemigo. aimed apunta al jugador en cualquier ángulo.",
         "Enemy shot directions. aimed aims at the player at any angle."),
        ("enemiesShootOnlyLookingPlayer", "bool", False,
         "Los enemigos solo disparan si van hacia el jugador.",
         "Enemies only shoot when moving towards the player."),
        ("enemiesShootingLookAtPlayer", "bool", False,
         "Los enemigos se giran hacia el jugador al disparar.",
         "Enemies turn towards the player when shooting."),
        ("enemiesBulletCollision", "bool", True,
         "Las balas enemigas chocan con los tiles no traspasables.",
         "Enemy bullets collide with non-passable tiles."),
    ]),
    ("items", "Objetos y llaves", "Items and keys", [
        ("goalItems", "int", 2,
         "Número de items necesarios para terminar el juego. No se usa en modo arcade; en levels se calcula solo (los items del mapa) y es una misión secundaria: el juego se gana llegando al final.",
         "Number of items needed to finish the game. Not used in arcade mode; in levels it is calculated (the map's items) and is a secondary mission: you win by reaching the end."),
        ("goalItemsMode", "enum:goalItemsModes", "manual",
         "Cómo se fija goalItems (normal). manual: el número de goalItems. automatic: todos los items del mapa (se calcula al compilar). disabled: los items no terminan el juego (no hay objetivo; no se puede usar itemsCountdown). En arcade no se usa; en levels siempre se calcula (misión secundaria).",
         "How goalItems is set (normal mode). manual: the goalItems number. automatic: all the map's items (calculated when building). disabled: items don't finish the game (no goal; itemsCountdown can't be used). Not used in arcade; in levels it is always calculated (secondary mission)."),
        ("itemsEnabled", "bool", True,
         "Muestra el marcador de items.",
         "Shows the items counter."),
        ("itemsCountdown", "bool", False,
         "El marcador de items empieza en el total y va bajando. En modo arcade siempre cuenta hacia arriba.",
         "The items counter starts at the total and counts down. In arcade mode it always counts up."),
        ("itemsAllBehaviour", "enum:itemsBehaviour", "Always shown",
         "Visibilidad de los items: siempre, ocultos en pantallas oscuras u ocultos con luz.",
         "Items visibility: always, hidden in dark screens or hidden in light."),
        ("finalItemTile", "int", 0,
         "Tile del item final del juego. 0 = sin item final. No funciona en modo arcade ni levels.",
         "Tile of the game's final item. 0 = no final item. Not available in arcade or levels mode."),
        ("finalItemMode", "enum:finalItemMode", "Always shown",
         "Cuándo se ve el item final: siempre, oculto hasta el final o visible hasta el final. No funciona en modo arcade ni levels.",
         "When the final item is shown: always, hidden until the end or shown until the end. Not available in arcade or levels mode."),
        ("keysEnabled", "bool", True,
         "Activa llaves y puertas.",
         "Enables keys and doors."),
        ("shouldPickUpItems", "bool", False,
         "Los bloques de enemigos también desaparecen al coger el item de la pantalla (solo se admite un item por pantalla). En modo arcade, al coger todos los items de la pantalla.",
         "Enemy blocks also disappear when picking up the screen item (only one item per screen is supported). In arcade mode, when all the screen's items are picked up."),
        ("useBreakableTile", "bool", False,
         "Permite usar tiles rompibles.",
         "Allows breakable tiles."),
        ("breakableIndividualArcade", "bool", True,
         "Modo arcade: los tiles rompibles se rompen de uno en uno y no se guarda su estado (ahorra un byte por pantalla; sin levelRestartOnDeath la pantalla no se recarga al morir). Desactivado: como en los demás modos, al romper uno se rompen todos los de la pantalla.",
         "Arcade mode: breakable tiles break one by one and their state is not stored (saves one byte per screen; without levelRestartOnDeath the screen is not reloaded on death). Disabled: as in the other modes, breaking one breaks all the screen's breakable tiles."),
        ("breakableCompletesScreen", "bool", False,
         "Al romper los tiles rompibles de la pantalla (si se rompen de uno en uno, al romper el último) se da por completada y se quita el muro de enemigos, como al matar a todos los enemigos. Requiere useBreakableTile.",
         "Breaking the screen's breakable tiles (if they break one by one, breaking the last one) completes the screen and removes the enemy wall, as when killing all enemies. Requires useBreakableTile."),
        ("transpasableItems", "int", 16,
         "Tamaño de la zona reservada tras el último tile unlockable: los tiles traspasables son los de esa zona menos el último (con 16, son traspasables los 15 siguientes al unlockable). Las escaleras en diagonal (stepsCount) son los primeros de la zona.",
         "Size of the reserved area after the last unlockable tile: the passable tiles are the ones in that area except the last one (with 16, the 15 tiles after the unlockable one are passable). The diagonal stairs (stepsCount) are the first ones of the area."),
        ("respawnKey", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla (no guarda estado por pantalla).",
         "Whether it reappears when you enter the screen again (no per-screen state is kept)."),
        ("respawnKey2", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnLife", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnAmmo", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnCoin", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnShield", "bool", False,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnWeapon", "bool", True,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("respawnLantern", "bool", True,
         "Si vuelve a aparecer al entrar otra vez en la pantalla.",
         "Whether it reappears when you enter the screen again."),
        ("lanternHalo", "bool", False,
         "Modo de la linterna. Desactivado: las pantallas oscuras usan tiles_dark.zxp y la linterna ilumina toda la pantalla. Activado: las pantallas oscuras quedan negras (no usa tiles_dark.zxp ni ocupa su memoria) y la linterna solo ilumina un halo alrededor del protagonista, con los tiles de un solo color (lanternHaloColor). En Next, con la linterna, fuera del halo los tiles y los sprites se ven oscurecidos con una trama en lugar de negros.",
         "Lantern mode. Off: dark screens use tiles_dark.zxp and the lantern lights the whole screen. On: dark screens go black (tiles_dark.zxp is not used and takes no memory) and the lantern only lights a halo around the player, with the tiles in a single colour (lanternHaloColor). On Next, with the lantern, tiles and sprites outside the halo are dimmed with a dither pattern instead of black."),
        ("lanternHaloColor", "int", 6,
         "Color del halo de lanternHalo: tinta (color de los tiles y sprites dentro del halo), papel y brillo. En Next solo cuentan la tinta y el brillo (color de los tiles); con 0 (negro) los tiles no se tinen y conservan sus colores.",
         "lanternHalo halo colour: ink (colour of the tiles and sprites inside the halo), paper and bright. On Next only ink and bright are used (tile colour); with 0 (black) the tiles are not tinted and keep their colours."),
        ("lanternHaloFlicker", "bool", False,
         "El halo de lanternHalo parpadea: lanternHaloColor va sin brillo (se le quita si lo tiene) y se le pone el brillo la mitad de cada ciclo de animacion de los enemigos. Solo 128K.",
         "The lanternHalo halo flickers: lanternHaloColor goes without bright (it is removed if set) and gets bright for half of every enemy animation cycle. ZX Spectrum 128K only."),
        ("lanternHaloDim", "int", 70,
         "Cuanto oscurece la trama de lanternHalo fuera del halo, en %: de 10 a 100, de 10 en 10 (otro valor va a la decena mas cercana; 100 = negro). Solo Next.",
         "How much the lanternHalo dither pattern darkens outside the halo, in %: 10 to 100, in steps of 10 (other values go to the nearest ten; 100 = black). Next only."),
    ]),
    ("coins", "Monedas", "Coins", [
        ("coinsEnabled", "bool", False,
         "Activa las monedas (necesita tiles de moneda en el mapa).",
         "Enables coins (needs coin tiles in the map)."),
        ("coinsInitial", "int", 40,
         "Monedas iniciales.",
         "Initial coins."),
        ("coinsIncrement", "int", 10,
         "Monedas que da cada tile de moneda.",
         "Coins given by each coin tile."),
        ("coinsForLives", "int", 0,
         "Monedas necesarias para conseguir vida. 0 = no se compra.",
         "Coins needed to get life. 0 = can't be bought."),
        ("coinsForAmmo", "int", 0,
         "Monedas necesarias para conseguir munición. 0 = no se compra.",
         "Coins needed to get ammo. 0 = can't be bought."),
        ("coinsForKey", "int", 0,
         "Monedas necesarias para conseguir una llave. 0 = no se compra.",
         "Coins needed to get a key. 0 = can't be bought."),
        ("coinsForShield", "int", 0,
         "Monedas necesarias para conseguir el escudo (se compra con la acción sobre su tile). 0 = no se compra.",
         "Coins needed to get the shield (bought with the action key on its tile). 0 = can't be bought."),
        ("coinsForWeapon", "int", 0,
         "Monedas necesarias para conseguir el arma (item weapon, se compra con la acción sobre su tile; el tile se queda). Requiere weaponNeedsItem. 0 = no se compra.",
         "Coins needed to get the weapon (weapon item, bought with the action key on its tile; the tile stays). Requires weaponNeedsItem. 0 = can't be bought."),
        ("coinsForGlider", "int", 0,
         "Monedas necesarias para conseguir el planeador (item glider, se compra con la acción sobre su tile; el tile se queda). Requiere el tile glider y jumpGlide desactivado. Con gliderCounter, la compra vuelve a llenar el contador. 0 = no se compra.",
         "Coins needed to get the glider (glider item, bought with the action key on its tile; the tile stays). Requires the glider tile and jumpGlide off. With gliderCounter, buying refills the counter. 0 = can't be bought."),
    ]),
    ("specialTiles", "Tiles especiales", "Special tiles", [
        ("codeAction", "enum:codeActions", "doors",
         "Qué quita el código correcto del tile teclado (propiedad password de la pantalla). doors: las puertas. enemy blocks: los bloques enemigos (la pantalla queda completada, como al matar a todos los enemigos). doors and enemy blocks: las dos cosas a la vez.",
         "What the right code of the keyboard tile removes (screen password property). doors: the doors. enemy blocks: the enemy blocks (the screen is completed, as when killing all enemies). doors and enemy blocks: both at once."),
        ("trampolinEnabled", "bool", False,
         "Activa los trampolines: al tocarlos el jugador salta.",
         "Enables trampolines: touching them makes the player jump."),
        ("mechanicalBeltEnabled", "bool", False,
         "Activa las cintas transportadoras: mueven al jugador en su dirección.",
         "Enables conveyor belts: they move the player in their direction."),
        ("mechanicalBeltSlow", "bool", True,
         "Las cintas van más lentas que el jugador.",
         "Belts move slower than the player."),
        ("glueTileEnabled", "bool", False,
         "Activa el tile pegamento: el jugador se pega y no puede saltar y/o va más lento.",
         "Enables the glue tile: the player sticks and can't jump and/or moves slower."),
        ("glueMode", "enum:glueModes", "prevent jump and slow down",
         "Efecto del pegamento: impide saltar, ralentiza o ambas.",
         "Glue effect: prevents jumping, slows down, or both."),
        ("platformMoveable", "bool", False,
         "Plataformas que controla el jugador.",
         "Player-controlled platforms."),
        ("teleportEnabled", "bool", False,
         "Activa portales/puertas entre pantallas (se configuran en los atributos de pantalla). No se activan en modo arcade ni levels.",
         "Enables portals/doors between screens (configured in the screen attributes). Not enabled in arcade or levels mode."),
        ("teleportAnimation", "bool", False,
         "Animación al teletransportarse (desactívala para simular puertas o escaleras).",
         "Teleport animation (disable it to simulate doors or stairs)."),
        ("teleportDisabledTile", "bool", False,
         "Los portales que no funcionan se pintan con otro tile (el anterior al del portal).",
         "Inactive portals are drawn with another tile (the one before the portal tile)."),
        ("teleportSound", "bool", False,
         "Sonido al teletransportarse.",
         "Sound when teleporting."),
    ]),
    ("hud", "HUD y mensajes", "HUD and messages", [
        ("hudMessagesEnabled", "bool", False,
         "Muestra mensajes de ayuda al tocar items, puertas... Cada mensaje tiene como máximo 10 letras (se centra en su hueco).",
         "Shows help messages when touching items, doors... Each message is 10 letters at most (centred in its slot)."),
        ("hudMessageGoodColor", "int", 160,
         "Color de los mensajes positivos (coger items, monedas, llaves, vidas...): tinta, papel, brillo y parpadeo. Por defecto, negro sobre verde parpadeando.",
         "Colour of the positive messages (picking up items, coins, keys, lives...): ink, paper, bright and flash. Black on green, flashing, by default."),
        ("hudMessageBadColor", "int", 144,
         "Color de los mensajes de aviso (falta la llave, monedas insuficientes, pausa, jefe...) y de escudo perdido. Por defecto, negro sobre rojo parpadeando.",
         "Colour of the warning messages (key missing, not enough coins, pause, boss...) and of the lost shield. Black on red, flashing, by default."),
        ("hudMessageShieldColor", "int", 143,
         "Color del mensaje al conseguir el escudo. Por defecto, blanco sobre azul parpadeando.",
         "Colour of the message when getting the shield. White on blue, flashing, by default."),
        ("hudShowProtaEnergyBar", "bool", False,
         "Muestra la energía del protagonista como barra.",
         "Shows the main character energy as a bar."),
        ("hudShowEnemiesEnergyBar", "bool", False,
         "Muestra la barra de energía del enemigo/jefe.",
         "Shows the enemy/boss energy bar."),
        ("hudEnergyBarLength", "int", 10,
         "Posiciones (caracteres) de las barras de energía del protagonista y de los enemigos, de 2 a 32. Por defecto, 10. La energía de cada barra (livesEnergy, vida de los enemigos, bossEnergy) por la longitud no puede pasar de 255: con 10, energías de 25 como máximo.",
         "Positions (characters) of the player and enemy energy bars, 2 to 32. 10 by default. The energy of each bar (livesEnergy, enemy life, bossEnergy) times the length cannot exceed 255: with 10, energies up to 25."),
        ("hudEnergyBarChar", "int", 32,
         "Carácter con el que se pintan las barras de energía (protagonista y enemigos; parte llena y vacía). Con el espacio (32, por defecto) la barra se colorea con el papel; con otro carácter, con la tinta.",
         "Character used to draw the energy bars (player and enemies; full and empty part). With the space (32, default) the bar is coloured with the paper; with any other character, with the ink."),
        ("hudEnergyBarFullColor", "int", 4,
         "Color de la parte llena de las barras de energía (protagonista sin escudo y enemigos). Por defecto, verde.",
         "Colour of the full part of the energy bars (player without shield and enemies). Green by default."),
        ("hudEnergyBarShieldColor", "int", 1,
         "Color de la parte llena de la barra del protagonista con escudo. Por defecto, azul.",
         "Colour of the full part of the player bar with the shield. Blue by default."),
        ("hudEnergyBarEmptyColor", "int", 2,
         "Color de la parte vacía de las barras de energía (protagonista y enemigos). Por defecto, rojo.",
         "Colour of the empty part of the energy bars (player and enemies). Red by default."),
        ("hudAmmoBarChar", "int", 32,
         "Carácter de la barra de distancia de disparo (ammoDistance). Con el espacio (32, por defecto) se colorea el papel; con otro carácter, la tinta. Las posiciones que faltan usan hudAmmoBarEmptyColor.",
         "Character of the shooting distance bar (ammoDistance). With the space (32, default) the paper is coloured; with any other character, the ink. The missing positions use hudAmmoBarEmptyColor."),
        ("hudAmmoBarColor", "int", 6,
         "Color de la barra de distancia de disparo (ammoDistance). Por defecto, amarillo.",
         "Colour of the shooting distance bar (ammoDistance). Yellow by default."),
        ("hudAmmoBarEmptyColor", "int", 0,
         "Color de las posiciones que faltan en la barra de distancia de disparo (ammoDistance). Por defecto, negro.",
         "Colour of the missing positions of the shooting distance bar (ammoDistance). Black by default."),
        ("hudShowScreenTitle", "bool", False,
         "Muestra el título de cada pantalla en el HUD (máximo 20 caracteres, propiedad title del objeto de atributos de la pantalla; title_<idioma> para otro idioma). Se coloca con el editor del HUD.",
         "Shows each screen title in the HUD (20 characters max, title property of the screen attributes object; title_<language> for another language). Placed with the HUD editor."),
        ("hudScreenTitleAlign", "enum:textAlign", "center",
         "Alineación del título de pantalla en sus 20 caracteres: start (inicio), center (centro) o end (final).",
         "Screen title alignment in its 20 characters: start, center or end."),
        ("hudMessagesAlign", "enum:textAlign", "center",
         "Alineación de los mensajes del HUD en sus 10 caracteres: start (inicio), center (centro) o end (final).",
         "HUD messages alignment in their 10 characters: start, center or end."),
        ("hudShowLivesMessage", "bool", True,
         "Mensaje al conseguir vida.",
         "Message when getting life."),
        ("hudShowCoinsMessage", "bool", True,
         "Mensaje al coger monedas.",
         "Message when picking up coins."),
        ("hudShowItemsMessage", "bool", True,
         "Mensaje al coger items.",
         "Message when picking up items."),
        ("hudShowAllItemsMessage", "bool", True,
         "Mensaje al coger todos los items (en arcade, los de la pantalla). El texto es TEXT_ALL_ITEMS de los textos del juego.",
         "Message when all items are picked up (in arcade, those of the screen). The text is TEXT_ALL_ITEMS in the game texts."),
        ("hudShowAmmoMessage", "bool", True,
         "Mensaje al coger munición.",
         "Message when picking up ammo."),
        ("hudShowKeysMessage", "bool", True,
         "Mensaje al coger llaves.",
         "Message when picking up keys."),
        ("hudShowDoorMessage", "bool", True,
         "Mensaje al tocar una puerta sin llave.",
         "Message when touching a door without a key."),
        ("hudShowEnemiesWallMessage", "bool", True,
         "Mensaje al tocar los bloques de enemigos.",
         "Message when touching enemy blocks."),
        ("hudShowChecksMessage", "bool", True,
         "Mensaje al pasar por un checkpoint.",
         "Message when passing a checkpoint."),
        ("hudShowBossMessage", "bool", True,
         "Mensaje relacionado con el jefe.",
         "Boss-related message."),
        ("hudShowChangerMessage", "bool", True,
         "Mensaje al cambiar de personaje con el changer (texto TEXT_CHANGER del editor de textos).",
         "Message when switching character with the changer (TEXT_CHANGER text in the texts editor)."),
        ("hudShowShieldMessage", "bool", True,
         "Mensaje al coger el escudo (texto TEXT_SHIELD del editor de textos).",
         "Message when picking up the shield (TEXT_SHIELD text in the texts editor)."),
        ("hudShowWeaponMessage", "bool", True,
         "Mensaje al coger el item weapon (TEXT_WEAPON de los textos del juego).",
         "Message when picking up the weapon item (TEXT_WEAPON in the game texts)."),
        ("hudShowShieldLostMessage", "bool", True,
         "Mensaje al perder el escudo (texto TEXT_SHIELD_LOST del editor de textos).",
         "Message when losing the shield (TEXT_SHIELD_LOST text in the texts editor)."),
        ("hudShowPuzzleMessage", "bool", True,
         "Mensaje al fallar el puzle de salidas de una pantalla (atributos puzzle/puzzleExit; texto TEXT_PUZZLE del editor de textos).",
         "Message when failing a screen exits puzzle (puzzle/puzzleExit attributes; TEXT_PUZZLE text in the texts editor)."),
        ("hudShowDoorCodeMessage", "bool", True,
         "Mensaje al pedir el código de una puerta (texto TEXT_CODE del editor de textos), en la caja de mensajes del HUD.",
         "Message when asking for a door code (TEXT_CODE text in the texts editor), in the HUD message box."),
    ]),
    ("gameMap", "Mapa del juego", "Game map", [
        ("gameMapRooms", "bool", False,
         "Activa el mapa del juego con las habitaciones.",
         "Enables the in-game map of the rooms."),
        ("gameMapXAdjustment", "int", 14,
         "Posición horizontal del mapa del juego, en caracteres.",
         "Horizontal position of the game map, in characters."),
        ("gameMapYAdjustment", "int", 10,
         "Posición vertical del mapa del juego, en caracteres.",
         "Vertical position of the game map, in characters."),
        ("gameMapSeparatedRooms", "bool", False,
         "Muestra las habitaciones del mapa separadas en lugar de juntas.",
         "Shows the map rooms separated instead of joined."),
        ("gameMapOnlyVisited", "bool", False,
         "Solo muestra las pantallas visitadas.",
         "Only shows visited screens."),
        ("gameMapCurrentChar", "str", "X",
         "Carácter que marca la habitación actual en el mapa del juego (uno, sin comillas ni barra \\).",
         "Character that marks the current room in the game map (one, no quotes or backslash)."),
        ("gameMapColorVisited", "int", 15,
         "Color de las pantallas visitadas en el mapa del juego: tinta, papel, brillo y parpadeo. La habitación actual se pinta con el color de su estado.",
         "Colour of the visited screens in the game map: ink, paper, bright and flash. The current room is drawn with its state's colour."),
        ("gameMapColorNotVisited", "int", 23,
         "Color de las pantallas no visitadas en el mapa del juego: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa solo en la habitación actual.",
         "Colour of the not visited screens in the game map: paper and bright (no flash). The ink (7 = white) is only used for the current room."),
        ("gameMapColorCompleted", "int", 39,
         "Color de las pantallas completadas en el mapa del juego: papel y brillo (sin parpadeo). La tinta (7 = blanco) se usa solo en la habitación actual.",
         "Colour of the completed screens in the game map: paper and bright (no flash). The ink (7 = white) is only used for the current room."),
        ("gameMapCurrentShowChar", "bool", True,
         "Muestra el carácter de la habitación actual (si no, solo su color y parpadeo).",
         "Shows the current room character (if not, only its colour and flash)."),
    ]),
    ("adventure", "Textos de aventura", "Adventure texts", [
        ("adventureTexts", "bool", False,
         "Activa los textos de aventura.",
         "Enables adventure texts."),
        ("adventureTextsLength", "enum:adventureTextsLength", "30",
         "Longitud máxima de los textos, para optimizar espacio.",
         "Maximum text length, to save space."),
        ("adventureTextsClearScreen", "bool", False,
         "Limpia la pantalla al mostrar los textos (admite adventuretexts.scr a pantalla completa).",
         "Clears the screen when showing texts (supports a full-screen adventuretexts.scr)."),
        ("adventureTextsBackgroundColor", "int", 0,
         "Color de pantalla al mostrar los textos (anula adventureTextsClearScreen).",
         "Screen colour when showing texts (overrides adventureTextsClearScreen)."),
        ("adventureTextsAcceptWithFire", "bool", False,
         "Los mensajes se aceptan pulsando disparo.",
         "Messages are accepted with fire."),
        ("adventureTextsHideTiles", "bool", False,
         "Oculta los tiles de pasos de la aventura mientras no se puedan coger.",
         "Hides adventure step tiles while they can't be picked up."),
        ("adventureTextsShowTiles", "bool", False,
         "Pinta los tiles de pasos de la aventura solo cuando se pueden coger.",
         "Draws adventure step tiles only when they can be picked up."),
        ("adventureTextsSound", "bool", False,
         "Sonido de máquina de escribir al mostrar los textos.",
         "Typewriter sound when showing texts."),
    ]),
    ("sound", "Sonido y música", "Sound and music", [
        ("soundSteps", "bool", False,
         "Sonido de pasos con el beeper al andar y al subir o bajar escaleras. Sin música (si el juego no tiene, si se quita en el menú o en las pantallas sin música), salvo con soundWithMusic.",
         "Footsteps sound with the beeper when walking and going up or down ladders. Without music (if the game has none, if it is turned off in the menu or on screens without music), unless soundWithMusic is on."),
        ("soundJump", "bool", False,
         "Sonido del salto con el beeper (como en Bomb Jack): una nota más aguda cuanto más alto está el personaje, al saltar y al caer. Solo vista lateral; sin música salvo con soundWithMusic, igual que soundSteps.",
         "Jump sound with the beeper (like Bomb Jack): a note that gets higher the higher the character is, when jumping and falling. Side view only; without music unless soundWithMusic is on, like soundSteps."),
        ("soundStepsTone", "enum:soundTone", "medium",
         "Tono del sonido de pasos: very low, low, medium, high o very high (de más grave a más agudo).",
         "Footsteps sound tone: very low, low, medium, high or very high."),
        ("soundJumpTone", "enum:soundTone", "medium",
         "Tono del sonido de salto: very low, low, medium, high o very high (de más grave a más agudo).",
         "Jump sound tone: very low, low, medium, high or very high."),
        ("soundWithMusic", "bool", False,
         "Los sonidos de pasos (soundSteps) y salto (soundJump) suenan también con la música.",
         "Footsteps (soundSteps) and jump (soundJump) sounds also play with the music."),
        ("musicEnabled", "bool", False,
         "Activa la música (128K).",
         "Enables music (128K)."),
        ("bossMusic", "bool", False,
         "Suena la música 3 (music3) al entrar en la pantalla de un jefe vivo (bossEnergy en los atributos de pantalla). Al matar al jefe se para la música, como en una pantalla no_music (vuelve en la siguiente pantalla que tenga atributo music); si ya estaba muerto al entrar, no se cambia la que haya. Requiere música y music3.tap.",
         "Music 3 (music3) plays when entering the screen of a living boss (bossEnergy in the screen attributes). Killing the boss stops the music, like a no_music screen (it comes back on the next screen with a music attribute); if it was already dead when entering, the current music is not changed. Requires music and music3.tap."),
        ("musicToggleEnabled", "bool", False,
         "Permite activar/desactivar la música desde el menú pulsando M.",
         "Allows toggling the music from the menu with M."),
        ("newBeeperPlayer", "bool", True,
         "Usa el nuevo reproductor de efectos del beeper.",
         "Uses the new beeper sound effects player."),
    ]),
    ("zx128", "ZX Spectrum 128K", "ZX Spectrum 128K", [
        ("ulaPlusValidation", "bool", False,
         "Detecta si hay ULAplus disponible y, si la hay, usa su paleta. La paleta sale de los tiles (tiles_ulaplus.zxp si existe, si no tiles.zxp) y es obligatoria. Usa también las pantallas _ulaplus.scr si existen.",
         "Detects whether ULAplus is available and uses its palette if so. The palette comes from the tiles (tiles_ulaplus.zxp if it exists, otherwise tiles.zxp) and is required. Also uses the _ulaplus.scr screens if they exist."),
        ("graphicsSpriteColors", "bool", False,
         "Los sprites tienen color propio (jugador y enemigos).",
         "Sprites have their own colour (player and enemies)."),
        ("playerColor", "int", 0,
         "Color del sprite del jugador (requiere graphicsSpriteColors). 0 = el del fondo.",
         "Player sprite colour (requires graphicsSpriteColors). 0 = background colour."),
        ("itemsMulticolor", "bool", False,
         "Los items cambian de color continuamente. No funciona en modo arcade.",
         "Items keep changing colour. Not available in arcade mode."),
    ]),
    ("next", "ZX Spectrum Next", "ZX Spectrum Next", [
        ("nextTileFlash", "bool", True,
         "Los tiles con FLASH en su atributo de tiles.zxp / tiles_dark.zxp parpadean durante la partida, como en 128K (intercambiando sus dos colores en la paleta). Solo tiles de 2 colores.",
         "Tiles with FLASH in their tiles.zxp / tiles_dark.zxp attribute blink during the game, as on 128K (swapping their two colours in the palette). 2-colour tiles only."),
        ("screenScrollTransition", "bool", False,
         "Al cambiar de pantalla, la pantalla vieja se desplaza y entra la nueva con scroll (de 16 en 16 píxeles), en horizontal o en vertical según por dónde se salga. El HUD no se mueve. No se hace al pasar de nivel ni en arcade.",
         "When changing screen, the old screen scrolls out and the new one scrolls in (16 pixels at a time), horizontally or vertically depending on where you leave it. The HUD does not move. Not done when passing a level nor in arcade mode."),
        ("nextHudBackground", "bool", False,
         "Las celdas vacías (tile 0) no tapan el HUD: lo que haya dibujado en hud.png / hud.scr en la zona de juego hace de fondo de todas las pantallas. Los demás tiles siguen siendo opacos.",
         "Empty cells (tile 0) do not cover the HUD: whatever is drawn in hud.png / hud.scr inside the play area becomes the background of every screen. Other tiles are still opaque."),
    ]),
]

# Categorias exclusivas de unas plataformas (gameAttributes.json "platform"): el editor solo las
# muestra en los proyectos de esas plataformas. Las que no estan aqui se ven en todos.
CATEGORY_PLATFORMS = {
    "zx128": ("zx128",),
    "next": ("next",),
}


def categoryVisible(key, platform):
    return platform in CATEGORY_PLATFORMS.get(key, (platform,))


OTHER_CATEGORY = ("other", "Otras", "Other")

# Propiedades que son colores: el editor las edita con el selector de colores del Spectrum
#   "color": un color 0-7   "attr": atributo (tinta + papel*8 + brillo*64 + parpadeo*128)
#   "attr0": atributo en el que 0 significa sin color (desactivado / el del fondo)
COLOR_PROPERTIES = {
    "ink": "color",
    "paper": "color",
    "border": "color",
    "borderDamageColor": "color",
    "hudEnergyBarFullColor": "color",
    "hudAmmoBarColor": "color",
    "hudAmmoBarEmptyColor": "color",
    "hudMessageGoodColor": "attr",
    "hudMessageBadColor": "attr",
    "hudMessageShieldColor": "attr",
    "hudEnergyBarShieldColor": "color",
    "hudEnergyBarEmptyColor": "color",
    "backgroundAttribute": "attr",
    "lanternHaloColor": "attrNoFlash",
    "playerColor": "attr0",
    "livesDeadBackgroundColor": "attr0",
    "levelCompleteColor": "attr0",
    "gameMapColorVisited": "attr",
    "gameMapColorNotVisited": "paperNoFlash",
    "gameMapColorCompleted": "paperNoFlash",
    "adventureTextsBackgroundColor": "attr0",
}

# Numericas que son el codigo de un caracter: el editor las muestra con el selector de caracteres de la fuente
CHAR_PROPERTIES = {"hudEnergyBarChar", "hudAmmoBarChar"}

# Numericas que solo valen 0 o 1: el editor las muestra como casilla y guarda 0 / 1
# (siguen siendo int en maps.tmx)
FLAG_PROPERTIES = {"bright"}

# Enums que rellena el editor (no existen en maps.tiled-project): en maps.tmx van como texto
EDITOR_ENUMS = {"gameLanguages"}

PROPERTY_LINE = re.compile(r'<property\s+([^>]*?)(/?)>')
ATTRIBUTE = re.compile(r'(\w+)="([^"]*)"')


def xmlUnescape(text):
    return (text.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")
            .replace("&apos;", "'").replace("&amp;", "&"))



def spritesDrawModeFrom(properties):
    """Modo de dibujo de los sprites (normal, mask o xor) a partir de las propiedades del mapa.
    Los proyectos antiguos sin spritesDrawMode usan graphicsSpriteMask / spritesMergeModeXor
    (si estaban los dos, ganan las mascaras: con mascaras el XOR no tenia efecto)."""
    values = {prop["name"]: prop["value"] for prop in properties}
    if "spritesDrawMode" in values:
        return values["spritesDrawMode"]
    if values.get("graphicsSpriteMask"):
        return "mask"
    if values.get("spritesMergeModeXor"):
        return "xor"
    return "normal"

# Propiedades renombradas: nombre antiguo -> nuevo (los proyectos antiguos siguen funcionando)
RENAMED_PROPERTIES = {"jumpContinous": "jumpContinuous", "messagesEnabled": "hudMessagesEnabled",
                      "bulletType": "shootingMode", "swordNeedsWeapon": "weaponNeedsItem"}

# Propiedades que se editan en su propio editor y no salen en los atributos del juego
EDITOR_MANAGED_PROPERTIES = {"jumpCustomArray"}      # editor de salto (JumpEditor.py)

# Propiedades que el motor ya no usa: el editor no las muestra y desaparecen al guardar
OBSOLETE_PROPERTIES = {"weaponOnce", "mainCharacterExtraFrame", "animatePeriodEnemy", "animatePeriodMain", "graphicsModeUnshifted",
                       "gameMapIfNoImage", "screenAttributes", "jumpFallingSprite", "laddersEnabled", "stepsEnabled"}


def withRenamedProperties(values):
    """Copia de {nombre: valor} con los nombres antiguos cambiados por los nuevos (si estan los dos, gana el nuevo)."""
    result = {RENAMED_PROPERTIES.get(name, name): value for name, value in values.items() if name in RENAMED_PROPERTIES}
    result.update({name: value for name, value in values.items() if name not in RENAMED_PROPERTIES})
    return result


def gameModeFrom(values):
    """Modo de juego (normal, arcade, levels o vertical levels) a partir de los atributos {nombre: valor}.
    Los proyectos antiguos sin gameMode usan los booleanos arcadeMode / levelsMode."""
    if "gameMode" in values:
        return values["gameMode"]
    if values.get("arcadeMode"):
        return "arcade"
    if values.get("levelsMode"):
        return "levels"
    return "normal"

def catalogProperties():
    """nombre -> (categoria, tipo, defecto, es, en)"""
    result = {}
    for key, _, _, props in MAP_PROPERTY_CATEGORIES:
        for name, kind, default, es, en in props:
            result[name] = (key, kind, default, es, en)
    return result


def mapPropertiesBlock(text):
    """(inicio, fin) del bloque <properties> del mapa (no el de tilesets, capas u objetos)."""
    mapStart = text.find("<map")
    if mapStart < 0:
        return None
    limit = len(text)
    for tag in ("<tileset", "<layer", "<objectgroup", "<group", "<imagelayer"):
        pos = text.find(tag, mapStart)
        if 0 <= pos < limit:
            limit = pos
    start = text.find("<properties>", mapStart, limit)
    if start < 0:
        return None
    end = text.find("</properties>", start, limit)
    if end < 0:
        return None
    return start, end


def parseValue(raw, typeAttr):
    if typeAttr == "bool":
        return raw == "true"
    if typeAttr == "int":
        try:
            return int(raw)
        except ValueError:
            return raw
    return raw


def readMapProperties(path):
    """nombre -> {"type": tipo Tiled, "propertytype": enum, "value": valor} de las propiedades del mapa."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    block = mapPropertiesBlock(text)
    result = {}
    if not block:
        return result
    for match in PROPERTY_LINE.finditer(text, block[0], block[1]):
        attrs = dict(ATTRIBUTE.findall(match.group(1)))
        if "name" not in attrs or "value" not in attrs:
            continue      # valores multilinea: no se editan aqui
        typeAttr = attrs.get("type", "string")
        result[attrs["name"]] = {"type": typeAttr, "propertytype": attrs.get("propertytype", ""),
                                 "value": parseValue(xmlUnescape(attrs["value"]), typeAttr)}
    return result


def readEnums(projectPath):
    try:
        with open(projectPath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return {t["name"]: list(t.get("values", [])) for t in data.get("propertyTypes", []) if t.get("type") == "enum"}


def loadEnums(projectPath):
    """nombre del enum -> lista de valores, desde maps.tiled-project del proyecto.

    Se completan con los de la plantilla (projects/default_zx128): los proyectos creados con una
    version anterior del motor tambien ven los valores y enums nuevos."""
    from configuration.project import DEFAULT_PROJECT, PROJECTS_FOLDER
    enums = readEnums(projectPath)
    template = Path(PROJECTS_FOLDER, DEFAULT_PROJECT, "assets", "map", "maps.tiled-project")
    for name, values in readEnums(template).items():
        current = enums.setdefault(name, [])
        current.extend(value for value in values if value not in current)
    return enums


def xmlEscape(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def valueToText(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def newPropertyLine(name, kind, value, indent):
    if kind == "bool":
        typePart = ' type="bool"'
    elif kind == "int":
        typePart = ' type="int"'
    elif kind.startswith("enum:") and kind[5:] not in EDITOR_ENUMS:
        typePart = ' propertytype="' + kind[5:] + '"'
    else:
        typePart = ""
    return indent + '<property name="' + name + '"' + typePart + ' value="' + xmlEscape(valueToText(value)) + '"/>\n'


def saveMapProperties(path, changes):
    """Escribe en maps.tmx los valores indicados: {nombre: (tipo catalogo, valor)}.

    Solo toca el atributo value de cada propiedad (o anade la linea, en orden alfabetico
    como hace Tiled); el resto del fichero queda igual."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    block = mapPropertiesBlock(text)
    if not block:
        # sin bloque de propiedades: se crea tras la etiqueta <map ...> (y <editorsettings> si existe)
        mapTagEnd = text.index(">", text.find("<map")) + 1
        settingsEnd = text.find("</editorsettings>", mapTagEnd)
        insertAt = settingsEnd + len("</editorsettings>") if settingsEnd >= 0 else mapTagEnd
        text = text[:insertAt] + "\n <properties>\n </properties>" + text[insertAt:]
        block = mapPropertiesBlock(text)
    start, end = block
    head, body, tail = text[:start], text[start:end], text[end:]

    for name, (kind, value) in changes.items():
        pattern = re.compile(r'(<property\s+name="' + re.escape(name) + r'"[^>]*?\svalue=")([^"]*)(")')
        if pattern.search(body):
            body = pattern.sub(lambda m: m.group(1) + xmlEscape(valueToText(value)) + m.group(3), body, count=1)
            continue
        lines = body.splitlines(keepends=True)
        indent = "  "
        insertIndex = len(lines)
        for i, line in enumerate(lines):
            m = re.match(r'(\s*)<property\s+name="([^"]+)"', line)
            if m:
                indent = m.group(1)
                if m.group(2) > name:
                    insertIndex = i
                    break
        newLine = newPropertyLine(name, kind, value, indent)
        if insertIndex == len(lines):
            # al final del bloque: antes de la indentacion de </properties>
            stripped = body.rstrip(" \t")
            body = stripped + ("" if stripped.endswith("\n") else "\n") + newLine + body[len(stripped):]
        else:
            lines.insert(insertIndex, newLine)
            body = "".join(lines)

    with open(path, "w", encoding="utf-8") as f:
        f.write(head + body + tail)
