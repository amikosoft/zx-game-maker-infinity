#include "../../../output/config.bas"

#define arrayBasePtr(x) (PEEK(Uinteger, @x + 2))

Const SCREEN_ADJUSTMENT As Ubyte = 1
Const PROTA_SPRITE As Ubyte = 5
' las balas van detras de los sprites de 16x16 (SPRITES_2x2_COUNT lo calcula tiled-build.py de sprites.zxp)
Const BULLET_SPRITE_RIGHT_ID As Ubyte = SPRITES_2x2_COUNT + 1
Const BULLET_SPRITE_LEFT_ID As Ubyte = SPRITES_2x2_COUNT + 2

#ifdef BULLET_ANIMATION
    ' Const BULLET_SPRITE_RIGHT_2_ID As Ubyte = SPRITES_2x2_COUNT + 3
    ' Const BULLET_SPRITE_LEFT_2_ID As Ubyte = SPRITES_2x2_COUNT + 4
    #ifdef BULLET_ENEMIES
        ' bala enemiga: 2 frames seguidos (enemyBullet.zxp)
        Const BULLET_SPRITE_ENEMY_ID As Ubyte = SPRITES_2x2_COUNT + 3
    #endif
#else
    Const BULLET_SPRITE_UP_ID As Ubyte = SPRITES_2x2_COUNT + 3
    Const BULLET_SPRITE_DOWN_ID As Ubyte = SPRITES_2x2_COUNT + 4

    #ifdef BULLET_ENEMIES
        ' bala enemiga: 2 frames seguidos (enemyBullet.zxp)
        Const BULLET_SPRITE_ENEMY_ID As Ubyte = SPRITES_2x2_COUNT + 5
    #endif
#endif

#ifdef SWORD_ENABLED
    ' espada (sword.zxp): 4 sprites detras de las balas del protagonista y de las enemigas
    #ifdef BULLET_ANIMATION
        #ifdef BULLET_ENEMIES
            Const SWORD_SPRITE_RIGHT_ID As Ubyte = SPRITES_2x2_COUNT + 5
        #else
            Const SWORD_SPRITE_RIGHT_ID As Ubyte = SPRITES_2x2_COUNT + 3
        #endif
    #else
        #ifdef BULLET_ENEMIES
            Const SWORD_SPRITE_RIGHT_ID As Ubyte = SPRITES_2x2_COUNT + 7
        #else
            Const SWORD_SPRITE_RIGHT_ID As Ubyte = SPRITES_2x2_COUNT + 5
        #endif
    #endif
    Const SWORD_SPRITE_LEFT_ID As Ubyte = SWORD_SPRITE_RIGHT_ID + 1
    Const SWORD_SPRITE_UP_ID As Ubyte = SWORD_SPRITE_RIGHT_ID + 2
    Const SWORD_SPRITE_DOWN_ID As Ubyte = SWORD_SPRITE_RIGHT_ID + 3
#endif

' Const STEPS_TILE_INIT As Ubyte = 64
' Const STEPS_TILE_END As Ubyte = 67

' const MAX_SCREEN_LEFT as ubyte = 2
' const MAX_SCREEN_TOP as ubyte = 2
' const MAX_SCREEN_RIGHT as ubyte = 60
' const MAX_SCREEN_BOTTOM as ubyte = 40

' const MAX_GENERIC_TILE as ubyte = 188

const BULLET_DIRECTION_LEFT = 0
const BULLET_DIRECTION_RIGHT = 1
const BULLET_DIRECTION_UP = 8
const BULLET_DIRECTION_DOWN = 2

#ifdef BULLET_BOOMERANG
    const BULLET_DIRECTION_BOOMERANG = 10
#endif

#ifdef BULLET_ENEMIES
    #ifdef BULLET_ENEMIES_DIRECTION_AIMED
        ' x, y, signo x, signo y, |dx|, -|dy|, error (Bresenham)
        Dim enemyBullets(MAX_ENEMIES_PER_SCREEN, 6) As Byte at ENEMIES_SHOOT_DATA_ADDRESS
        Const ENEMY_BULLET_ROW_SIZE As Ubyte = 7
    #else
        Dim enemyBullets(MAX_ENEMIES_PER_SCREEN, 3) As Byte at ENEMIES_SHOOT_DATA_ADDRESS
        Const ENEMY_BULLET_ROW_SIZE As Ubyte = 4
    #endif
    ' bala del enemigo que se esta procesando (fila de enemyBullets): la mantiene moveEnemies
    ' y la usan moveEnemyBullet y enemyShoot con PEEK/POKE, sin la rutina generica de arrays
    Dim enemyBulletPtr As Uinteger

    #ifdef BULLET_ENEMIES_COOLDOWN
        ' Espera (en vueltas del bucle de enemigos) hasta el siguiente disparo de cada slot
        Dim enemyShootCooldown(MAX_ENEMIES_PER_SCREEN) As Ubyte
    #endif

    ' const ENEMY_BULLET_X as ubyte = 0
    ' const ENEMY_BULLET_Y as ubyte = 1
    ' const ENEMY_BULLET_X_DIRECTION as ubyte = 2
    ' const ENEMY_BULLET_Y_DIRECTION as ubyte = 3
#endif

#ifdef SHOOTING_ENABLED
    dim bulletPositionX as byte = 0
    dim bulletPositionY as byte = 0
    dim bulletDirection as byte = 0
    dim bulletDirectionVertical as byte = 0
    dim bulletEndPositionX as byte = 0
    dim bulletEndPositionY as byte = 0
#endif

Dim protaLastFrame As Ubyte

Dim currentLife As Ubyte = 100

#ifdef ENERGY_ENABLED
Dim currentEnergy As Ubyte = INITIAL_ENERGY
#endif

#ifdef KEYS_ENABLED
Dim currentKeys As Ubyte = 0
#EndIf

#ifdef KEYS2_ENABLED
' segundo par llave-puerta (key2/door2): contador propio
Dim currentKeys2 As Ubyte = 0
#endif

Dim moveScreen As Ubyte
Dim currentScreen As Ubyte = 0
Dim currentBulletSpriteId As Ubyte

#ifdef CROSSHAIR_ENABLED
    ' mirilla (shootingMode = crosshair): crosshairX = 255 -> sin colocar (se pone al entrar en la pantalla)
    Dim crosshairX As Ubyte = 255
    #ifdef CROSSHAIR_PICKUP
        Dim crosshairPicking As Ubyte = 0 ' 1 mientras se miran los items bajo la mirilla
    #endif
    Dim crosshairY As Ubyte = 0
    ' vueltas hasta poder volver a disparar
    Dim crosshairTimer As Ubyte = 0
#endif

#ifdef SWORD_ENABLED
    ' espada: la bala con velocidad 0; swordTimer = frames que le quedan al golpe (0 = la bala es un disparo)
    Dim swordTimer As Ubyte
#endif
#ifdef WEAPON_ENABLED
    ' se ha cogido el item weapon (necesario para la espada)
    Dim hasWeapon As Ubyte = 0
#endif
Dim enemiesScreen as Ubyte = 0

Dim protaFrame As Ubyte = 0
dim enemiesFrame as ubyte = 0

#ifdef EXPLORATION_MODE_ENABLED
    Dim arcadeMode as ubyte ' lo inicializa el menu (explorationModeStart)
#endif

Const LEFT As Ubyte = 0
Const RIGHT As Ubyte = 1
Const UP As Ubyte = 2
Const DOWN As Ubyte = 3
Const FIRE As Ubyte = 4

#ifdef CONSOLE_MODE
    dim isPaused as ubyte
    Const PAUSE_BUTTON As Ubyte = 0
    Dim keyArray(0) As Uinteger = { KEYT }
#else
    Dim kempston As Ubyte

    #ifdef BUTTON_PAUSE_ENABLED
        Const PAUSE_BUTTON As Ubyte = 5
        dim isPaused as ubyte

        #ifdef BUTTON_QUIT_ENABLED
            Const QUIT_BUTTON As Ubyte = 6
            Dim keyArray(6) As Uinteger = { KEYO, KEYP, KEYQ, KEYA, KEYSPACE, KEYT, KEYR }
        #else
            Dim keyArray(5) As Uinteger = { KEYO, KEYP, KEYQ, KEYA, KEYSPACE, KEYT }
        #endif
    #else
        Dim keyArray(4) As Uinteger = { KEYO, KEYP, KEYQ, KEYA, KEYSPACE }
    #endif
#endif

'Dim framec As Ubyte AT 23672

' #ifdef NEW_BEEPER_PLAYER
'     Const BEEP_PERIOD As Ubyte = 1
'     Dim lastFrameBeep As Ubyte = 0
' #endif

' Dim lastFrameProta As Ubyte = 0
' Dim lastFrameEnemies As Ubyte = 0

Const INVINCIBLE_FRAMES As Ubyte = 30
Dim invincible As Ubyte = 0

Dim protaX As Ubyte
Dim protaY As Ubyte
Dim protaDirection As Ubyte
Dim protaTile As Ubyte



Dim protaLin As Ubyte
Dim protaCol As Ubyte

' Plantilla de 32 frames del protagonista. FRAME = posicion en la hoja (desde 0);
' TILE = numero de sprite (frame + 1, GuSprites empieza en 1)
Const PROTA_FRAME_RIGHT as ubyte = 0 ' correr derecha: frames 0-3
Const PROTA_FRAME_LEFT as ubyte = 4 ' correr izquierda: frames 4-7
Const PROTA_FRAME_UP as ubyte = 8 ' arriba: frames 8-11
Const PROTA_FRAME_DOWN as ubyte = 12 ' abajo: frames 12-15

Const PROTA_TILE_RIGHT as ubyte = 1
Const PROTA_TILE_LEFT as ubyte = 5
Const PROTA_TILE_UP as ubyte = 9
Const PROTA_TILE_DOWN as ubyte = 13

' salto y caida: 2 frames cada uno (frames 16-23 de la hoja)
Const PROTA_FRAME_JUMP_RIGHT as ubyte = 17
Const PROTA_FRAME_JUMP_LEFT as ubyte = 19
Const PROTA_FRAME_FALL_RIGHT as ubyte = 21
Const PROTA_FRAME_FALL_LEFT as ubyte = 23

' disparo: 1 frame por direccion (frames 24-27 de la hoja)
Const PROTA_TILE_SHOOT_RIGHT as ubyte = 25
Const PROTA_TILE_SHOOT_LEFT as ubyte = 26
Const PROTA_TILE_SHOOT_UP as ubyte = 27
Const PROTA_TILE_SHOOT_DOWN as ubyte = 28

Const PROTA_TILE_IDLE as ubyte = 29 ' 2 frames (frames 28-29 de la hoja)
Const PROTA_TILE_DEATH as ubyte = 31 ' frame 30 de la hoja

Const FIRST_RUNNING_PROTA_SPRITE_RIGHT As Ubyte = 1
Const FIRST_RUNNING_PROTA_SPRITE_LEFT As Ubyte = 5

#ifdef LIVES_MODE_ENABLED
    dim protaXRespawn as ubyte
    dim protaYRespawn as ubyte
    
    #ifdef CHECKPOINTS_ENABLED
        dim protaScreenRespawn as ubyte
    #endif
#endif

Dim animatedFrame As Ubyte = 1

#ifdef IDLE_ENABLED
    Dim protaLoopCounter As Ubyte = 0
#endif

' Segundo personaje (secondCharacter = alternative skin): protaCharacter = 1 dibuja al prota
' con las filas 2-3 de la hoja de sprites (32 sprites mas adelante); 0 = personaje normal.
' El tile changer lo alterna con la tecla de accion.
#ifdef SECOND_CHARACTER_ENABLED
    Dim protaCharacter As Ubyte = 0
    #ifdef CHANGER_ENABLED
        Dim changerHeld As Ubyte = 0
    #endif
    #define PROTA_DRAW_TILE (protaTile + (protaCharacter << 5))
#else
    #ifdef SECOND_CHARACTER_WEAPON
        ' secondCharacter = weapon: aspecto del segundo personaje mientras lleva el arma
        #define PROTA_DRAW_TILE (protaTile + (hasWeapon << 5))
    #else
        #ifdef SECOND_CHARACTER_AMMO
            ' secondCharacter = weapon sin item weapon: aspecto del segundo mientras le quede municion
            #define PROTA_DRAW_TILE (protaTile + (((currentAmmo <> 0) bAND 1) << 5))
        #else
            #define PROTA_DRAW_TILE protaTile
        #endif
    #endif
#endif

#ifdef PREVENT_JUMP_ON_FIRE
    Dim shootPressed As Ubyte = 0
#endif

Dim verticalAxisKeyPressed as byte
Dim horizontalAxisKeyPressed as byte

#ifdef PLATFORM_MOVEABLE
    Dim isOnPlatform as Ubyte = 0
#endif

Const gameBank As Ubyte = 0

    Dim textsBank As Ubyte = 3
    Dim screensBank As Ubyte = 7 '3
    Dim musicBank As Ubyte = 4
    Dim spritesBank As Ubyte = 6 ' sprites GuSprites
    Dim mapsBank As Ubyte = 1
    #ifdef SPRITES_ALT_ENABLED
        ' juego de sprites: 0 = sprites.zxp, 1 = sprites_alt.zxp (GuSprites lo lee al copiar cada sprite del banco).
        ' Lo pone swapScreen con el atributo sprites_alternative de cada pantalla.
        Dim spritesAlt As Ubyte = 0
        ' spritesAlt = spritesAlt bAnd 1 ' solo 0 o 1; ademas la usa Basic, si no el compilador la quita (GuSprites la lee desde asm)
    #endif
    If Peek(23312) = 1 Then ' Amstrad
        textsBank = 4
        screensBank = 7
        musicBank = 3
        spritesBank = 1
        mapsBank = 6
    End If

Dim tileSet(255, 7) As Ubyte at TILESET_DATA_ADDRESS
Dim attrSet(255) As Ubyte at ATTR_DATA_ADDRESS

Dim darkTileSet(255, 7) As Ubyte at DARKTILESET_DATA_ADDRESS
Dim darkAttrSet(255) As Ubyte at DARKATTR_DATA_ADDRESS

' Dim sprites(47, 31) As Ubyte at SPRITES_DATA_ADDRESS
Dim screenObjectsInitial(SCREENS_COUNT, MAX_ITEMS_COUNT_INDEX) As Ubyte at SCREEN_OBJECTS_INITIAL_DATA_ADDRESS
Dim enemiesInScreenOffsets(SCREENS_COUNT) As Uinteger at ENEMIES_IN_SCREEN_OFFSETS_DATA_ADDRESS
Dim damageTiles(DAMAGE_TILES_COUNT) As Ubyte at DAMAGE_TILES_DATA_ADDRESS
Dim enemiesPerScreen(SCREENS_COUNT) As byte at ENEMIES_PER_SCREEN_INITIAL_DATA_ADDRESS
' screenObjects: una fila por pantalla = objetos (MAX_ITEMS_COUNT_INDEX+1 bytes) + atributos (si los hay),
' con la fila de atributos en SCREEN_ATTRS_OFFSET; SCREEN_ROW_SIZE es el tamano de cada fila
' fila de screenObjects de la pantalla actual (se calcula en swapScreen): leer y escribir con
' peek/poke sobre ella evita el calculo del array 2D (multiplicacion) en cada acceso
Dim screenObjectsRow As Uinteger
#define getScreenObject(index) peek(screenObjectsRow + index)
#define clearScreenObject(index) poke screenObjectsRow + index, 0
#define setScreenObject(index, value) poke screenObjectsRow + index, value
Dim screensStatus(SCREENS_COUNT) As Ubyte at SCREENS_WON_DATA_ADDRESS
Dim decompressedEnemiesScreen(MAX_ENEMIES_PER_SCREEN, ENEMIES_ATTRIBUTES_TOTAL) As Byte at DECOMPRESSED_ENEMIES_SCREEN_DATA_ADDRESS
' fila de decompressedEnemiesScreen(MAX_ENEMIES_PER_SCREEN, ENEMIES_ATTRIBUTES_TOTAL): atributos de un enemigo
Const ENEMY_ROW_SIZE As Ubyte = ENEMIES_ATTRIBUTES_TOTAL + 1
Dim screensOffsets(SCREENS_COUNT) As Uinteger at SCREEN_OFFSETS_DATA_ADDRESS

dim decompressedMap(SCREEN_LENGTH) as ubyte
#ifdef ARCADE_MODE
    ' arcade: quita un tile del mapa descomprimido (lo que se usa al repintar la pantalla)
    #define clearMapCell(c, l) decompressedMap(cast(uinteger, (l) - SKIP_HEIGHT_SIZE) * screenWidth + (c) - SKIP_WIDTH_SIZE) = 0
#endif

dim firstTimeEnemiesScreen as ubyte = 1

Const SCREEN_STATUS_VISITED as ubyte = 0
Const SCREEN_STATUS_NOT_VISITED as ubyte = 1
Const SCREEN_STATUS_COMPLETED as ubyte = 3

#ifdef ENEMIES_RESPAWN_IN_SCREEN_ENABLED
    Dim enemiesInitialLife(MAX_ENEMIES_PER_SCREEN) As Byte at ENEMIES_INITIAL_LIFE_DATA_ADDRESS
#endif

' rotacion de enemigos (totalEnemiesPerScreen): la pantalla tiene una lista de enemigosPoolCount enemigos y
' solo enemiesScreen huecos en pantalla; al morir uno entra el siguiente (enemiesNext) de la lista
#ifdef ENEMIES_ROTATION_ENABLED
    #ifdef SCREEN_BOSSENERGY_ENABLED
        ' pantallas de jefe con rotacion: cada golpe baja la barra del jefe y tambien la vida del enemigo
        #define ENEMIES_ROTATION_BOSS
    #endif
    Dim enemiesPoolCount as Ubyte
    Dim enemiesNext as Ubyte
    #ifdef ENEMIES_ROTATION_LOOP
        ' en bucle la lista se guarda intacta detras de los huecos; enemiesSlotSource: que enemigo hay en cada hueco
        Dim enemiesSlotSource(MAX_ENEMIES_PER_SCREEN) as Ubyte
        #define ENEMIES_POOL_ADDRESS (DECOMPRESSED_ENEMIES_SCREEN_DATA_ADDRESS + cast(uinteger, MAX_ENEMIES_PER_SCREEN) * ENEMY_ROW_SIZE)
    #else
        ' sin bucle los huecos son las primeras filas de la lista (las siguientes no se tocan hasta salir)
        #define ENEMIES_POOL_ADDRESS DECOMPRESSED_ENEMIES_SCREEN_DATA_ADDRESS
        #ifdef ENEMIES_ROTATION_RANDOM
            ' rota entre los que faltan por salir (enemiesNext a enemiesPoolCount - 1): el que toca al morir uno
            Dim enemiesRandom as Ubyte
        #endif
    #endif
#endif

#ifdef COINS_ENABLED
    Dim protaCoins as Uinteger
#endif
    
' Dim animatedTilesInScreen(SCREENS_COUNT, MAX_ANIMATED_TILES_PER_SCREEN, 2) As Ubyte at ANIMATED_TILES_IN_SCREEN_DATA_ADDRESS

#ifdef ANIMATED_TILES_ENABLED
    Dim animatedTilesPerScreen(ANIMATED_TILES_TOTAL, 3) As Ubyte at ANIMATED_TILES_IN_SCREEN_DATA_ADDRESS
    dim firstTileInScreen as integer = 0
    Dim lastFrameTiles As Ubyte = 0

    #ifdef ANIMATED_ALL_HIDDEN 
        dim tileMustHide as ubyte = 0
    #else
        #ifdef ANIMATED_SOLID_HIDDEN
            dim tileMustHide as ubyte = 0
        #endif
    #endif
#endif

#ifdef FADE_TILES_ENABLED
    const FADE_TILE as UByte = 32
    const FADE_TILE_END as UByte = 33
    Dim maxFadeTile as ubyte = 0
    dim fadeTileStatus(FADE_TILE_TOTAL, 2) as ubyte 
#endif

#ifdef GLUE_TILE_ENABLED
    Dim isOnGlue as ubyte = 0
#endif

#ifdef MESSAGES_ENABLED
    ' mensajes del HUD en el banco de textos (MSG_<nombre> es el indice), MESSAGE_LENGTH letras cada uno
    dim hudMessages(MESSAGES_COUNT - 1, MESSAGE_LENGTH - 1) as ubyte at MESSAGES_DATA_ADDRESS
#endif

#ifdef SCREEN_TITLES_ENABLED
    ' titulos de pantalla en el banco de textos: una fila de SCREEN_TITLE_LENGTH caracteres por pantalla
    dim screenTitles(SCREENS_COUNT, SCREEN_TITLE_LENGTH - 1) as ubyte at SCREEN_TITLES_DATA_ADDRESS
#endif

#ifdef IN_GAME_TEXT_ENABLED
    dim textsCoord(AVAILABLE_ADVENTURES, 5) as ubyte at TEXTS_COORD_DATA_ADDRESS
    'dim textToDisplay(AVAILABLE_TEXTS, TEXTS_SIZE) as ubyte at TEXTS_DATA_ADDRESS
    ' const TEXTS_DATA_ADDRESS2 as uinteger = 49152
    SetBank(spritesBank)
    dim textToDisplay(AVAILABLE_TEXTS, TEXTS_SIZE) as ubyte at TEXTS_DATA_ADDRESS
    SetBank(gameBank)

    #ifdef IS_TEXT_ADVENTURE
        dim currentAdventureState as ubyte = 0
    #endif
    dim currentScreenFirstText as ubyte = 0
#endif

dim isActionPerformed as ubyte = 0

#ifdef MUSIC_ENABLED
    Dim musicPlayed as Ubyte = 0
            
    #ifdef MUSIC_TOGGLE_ENABLED
        Dim isMusicEnabled as Ubyte = 1
    #endif
#endif

#ifdef MULTICOLOR_ENABLED
    dim multicolorCurrent as ubyte = 1

    #ifdef ITEMS_MULTICOLOR_ENABLED
        dim multicolorItem(1) as ubyte
    #endif
#endif

Dim isPlayerBucle as ubyte = 0

#ifdef SCREEN_DARK_ENABLED
Dim screenIsDark as ubyte = 0
#ifdef GAME_DARKNESS
' 1 tras matar al jefe final / coger todos los items (modo darkness): todas las pantallas oscuras hasta la siguiente partida
Dim finalDark as ubyte = 0
#endif
#endif

#ifdef SCREEN_ATTRIBUTES
    #ifdef TELEPORT_ENABLED
    Dim currentTeleportTo as ubyte = 0
    #endif
    #define getScreenAttribute(index) peek(screenObjectsRow + SCREEN_ATTRS_OFFSET + index)

    #ifdef SCREEN_PUZZLE_ENABLED
        ' puzle de salidas: suma de las salidas intentadas y lado por el que se entro (10 - direccion)
        Dim puzzleSum as ubyte = 0
        Dim puzzleBack as ubyte = 0
    #endif
    
    #ifdef SCREEN_PASSWORD_ENABLED
        Dim currentScreenPass(3) as ubyte = {0, 0, 0, 0}
    #endif

    #ifdef SCREEN_BACKGROUND_ENABLED
        Dim currentScreenBackground as ubyte = 0
    #EndIf

    #ifdef SCREEN_TILE_ENABLED
        Dim currentTileBackground as ubyte = 0
    #EndIf
    
    #ifdef SCREEN_CENITAL_ENABLED
    Dim screenIsTerrain as ubyte = 0
    #endif

    #ifdef HUD2_SCREEN_ENABLED
        #ifdef SCREEN_HUD2_ENABLED
            Dim screenHud as ubyte = 0
            Dim currentHud as ubyte = 0
        #endif
    #endif

    #ifdef SCREEN_BOSSENERGY_ENABLED
        Dim bossTotalEnergy As Ubyte
        Dim bossCurEnergy As Ubyte

        #ifdef BOSS_INVINCIBLE_LOOPS_ENABLED
            Dim bossInvincible As Ubyte
        #endif
    #endif
#endif

Const ENEMY_TILE As Ubyte = 0
Const ENEMY_LIN_INI As Ubyte = 1
Const ENEMY_COL_INI As Ubyte = 2
Const ENEMY_LIN_END As Ubyte = 3
Const ENEMY_COL_END As Ubyte = 4
Const ENEMY_HORIZONTAL_DIRECTION As Ubyte = 5
Const ENEMY_CURRENT_LIN As Ubyte = 6
Const ENEMY_CURRENT_COL As Ubyte = 7
Const ENEMY_ALIVE As Ubyte = 8
Const ENEMY_MODE As Ubyte = 9
Const ENEMY_VERTICAL_DIRECTION As Ubyte = 10
Const ENEMY_SPEED As Ubyte = 11

Const ENEMY_MODE_NORMAL = 0
Const ENEMY_MODE_ALERT = 1
Const ENEMY_MODE_PURSUIT = 2
Const ENEMY_MODE_ONEDIRECTION = 4
Const ENEMY_MODE_ANTICLOCKWISE = 5
Const ENEMY_MODE_CLOCKWISE = 6

Const ENEMY_MODE_TRAP_ALL = 10
Const ENEMY_MODE_TRAP_VERTICAL = 11
Const ENEMY_MODE_TRAP_HORIZONAL = 12
Const ENEMY_MODE_TRAP_DIAGONAL = 13

#ifdef DEMO_MODE_ENABLED
    ' 1 mientras el menu muestra la demostracion (bucle del juego sin jugador)
    Dim demoActive As Ubyte = 0
    Dim demoFrames As Uinteger = 0   ' valor de FRAMES al mostrar la pantalla actual
    Dim demoNextScreen As Ubyte = 0  ' recorre en bucle las pantallas; al cambiar se va a la que marque
#endif

#ifdef TILE_RANGES
    ' Un unico metodo para quitar tiles: quitar un tile es quitar el rango (tile, tile)
    #define removeTilesFromScreen(tile) removeTileRangeFromScreen(tile, tile)
#endif

' IS_<TIPO>_TILE(t): el tile t es del tipo (si el tipo tiene rango, cualquiera entre TIPO_TILE y TIPO_TILE_END)
#ifdef COIN_TILE_RANGE
    #define IS_COIN_TILE(t) (t >= COIN_TILE and t <= COIN_TILE_END)
#else
    #define IS_COIN_TILE(t) (t = COIN_TILE)
#endif
#ifdef LIFE_TILE_RANGE
    #define IS_LIFE_TILE(t) (t >= LIFE_TILE and t <= LIFE_TILE_END)
#else
    #define IS_LIFE_TILE(t) (t = LIFE_TILE)
#endif
#ifdef AMMO_TILE_RANGE
    #define IS_AMMO_TILE(t) (t >= AMMO_TILE and t <= AMMO_TILE_END)
#else
    #define IS_AMMO_TILE(t) (t = AMMO_TILE)
#endif
#ifdef SHIELD_TILE_RANGE
    #define IS_SHIELD_TILE(t) (t >= SHIELD_TILE and t <= SHIELD_TILE_END)
#else
    #define IS_SHIELD_TILE(t) (t = SHIELD_TILE)
#endif
#ifdef WEAPON_TILE_RANGE
    #define IS_WEAPON_TILE(t) (t >= WEAPON_TILE and t <= WEAPON_TILE_END)
#else
    #define IS_WEAPON_TILE(t) (t = WEAPON_TILE)
#endif
#ifdef KEYBOARD_TILE_RANGE
    #define IS_KEYBOARD_TILE(t) (t >= KEYBOARD_TILE and t <= KEYBOARD_TILE_END)
#else
    #define IS_KEYBOARD_TILE(t) (t = KEYBOARD_TILE)
#endif
#ifdef CHANGER_TILE_RANGE
    #define IS_CHANGER_TILE(t) (t >= CHANGER_TILE and t <= CHANGER_TILE_END)
#else
    #define IS_CHANGER_TILE(t) (t = CHANGER_TILE)
#endif
#ifdef GLUE_TERRAIN_TILE_RANGE
    #define IS_GLUE_TERRAIN_TILE(t) (t >= GLUE_TERRAIN_TILE and t <= GLUE_TERRAIN_TILE_END)
#else
    #define IS_GLUE_TERRAIN_TILE(t) (t = GLUE_TERRAIN_TILE)
#endif
#ifdef ENEMY_DOOR_TILE_RANGE
    #define IS_ENEMY_DOOR_TILE(t) (t >= ENEMY_DOOR_TILE and t <= ENEMY_DOOR_TILE_END)
#else
    #define IS_ENEMY_DOOR_TILE(t) (t = ENEMY_DOOR_TILE)
#endif
#ifdef APPEAR_TILE_ENABLED
    ' tiles appear: solo se ven con la pantalla completada. Al completarla se redibuja la pantalla, que
    ' quita los bloques enemigos y pinta los appear
    #ifdef APPEAR_TILE_RANGE
        #define IS_APPEAR_TILE(t) (t >= APPEAR_TILE and t <= APPEAR_TILE_END)
    #else
        #define IS_APPEAR_TILE(t) (t = APPEAR_TILE)
    #endif
    #define removeEnemyDoorTiles mapDraw(0)
#else
    #ifdef ENEMY_DOOR_TILE_RANGE
        #define removeEnemyDoorTiles removeTileRangeFromScreen(ENEMY_DOOR_TILE, ENEMY_DOOR_TILE_END)
    #else
        #define removeEnemyDoorTiles removeTilesFromScreen(ENEMY_DOOR_TILE)
    #endif
#endif

#ifdef KEYS2_ENABLED
    #ifdef KEY2_TILE_RANGE
        #define IS_KEY2_TILE(t) (t >= KEY2_TILE and t <= KEY2_TILE_END)
    #else
        #define IS_KEY2_TILE(t) (t = KEY2_TILE)
    #endif
    #ifdef DOOR2_TILE_RANGE
        #define IS_DOOR2_TILE(t) (t >= DOOR2_TILE and t <= DOOR2_TILE_END)
    #else
        #define IS_DOOR2_TILE(t) (t = DOOR2_TILE)
    #endif
#endif

' el codigo correcto actua sobre door y door2 de la pantalla actual
#ifdef ARCADE_MODE
    ' arcade: las puertas no guardan estado (se dibujan siempre que esten en el mapa)
    #define CODE_DOORS_PRESENT doorsInScreen()
#else
    #define DOOR_OBJECT getScreenObject(SCREEN_OBJECT_DOOR_INDEX)
    #define DOOR2_OBJECT getScreenObject(SCREEN_OBJECT_DOOR2_INDEX)
    #ifdef KEYS2_ENABLED
        #define CODE_DOORS_PRESENT (DOOR_OBJECT or DOOR2_OBJECT)
    #else
        #define CODE_DOORS_PRESENT DOOR_OBJECT
    #endif
#endif


' presencia de un objeto por pantalla: con respawn siempre esta (no guarda estado)
#ifdef KEY_RESPAWN
    #define KEY_OBJECT 1
    #define clearKeyObject
    #define returnIfNoKeyObject
#else
    #define KEY_OBJECT getScreenObject(SCREEN_OBJECT_KEY_INDEX)
    #define clearKeyObject clearScreenObject(SCREEN_OBJECT_KEY_INDEX)
    #define returnIfNoKeyObject If not KEY_OBJECT Then Return 0
#endif
#ifdef KEY2_RESPAWN
    #define KEY2_OBJECT 1
    #define clearKey2Object
    #define returnIfNoKey2Object
#else
    #define KEY2_OBJECT getScreenObject(SCREEN_OBJECT_KEY2_INDEX)
    #define clearKey2Object clearScreenObject(SCREEN_OBJECT_KEY2_INDEX)
    #define returnIfNoKey2Object If not KEY2_OBJECT Then Return 0
#endif
#ifdef LIFE_RESPAWN
    #define LIFE_OBJECT 1
    #define clearLifeObject
    #define returnIfNoLifeObject
#else
    #define LIFE_OBJECT getScreenObject(SCREEN_OBJECT_LIFE_INDEX)
    #define clearLifeObject clearScreenObject(SCREEN_OBJECT_LIFE_INDEX)
    #define returnIfNoLifeObject If not LIFE_OBJECT Then Return 0
#endif
#ifdef AMMO_RESPAWN
    #define AMMO_OBJECT 1
    #define clearAmmoObject
    #define returnIfNoAmmoObject
#else
    #define AMMO_OBJECT getScreenObject(SCREEN_OBJECT_AMMO_INDEX)
    #define clearAmmoObject clearScreenObject(SCREEN_OBJECT_AMMO_INDEX)
    #define returnIfNoAmmoObject If not AMMO_OBJECT Then Return 0
#endif
#ifdef COIN_RESPAWN
    #define COIN_OBJECT 1
    #define clearCoinObject
    #define returnIfNoCoinObject
#else
    #define COIN_OBJECT getScreenObject(SCREEN_OBJECT_COIN_INDEX)
    #define clearCoinObject clearScreenObject(SCREEN_OBJECT_COIN_INDEX)
    #define returnIfNoCoinObject If not COIN_OBJECT Then Return 0
#endif
#ifdef SHIELD_RESPAWN
    #define SHIELD_OBJECT 1
    #define clearShieldObject
    #define returnIfNoShieldObject
#else
    #define SHIELD_OBJECT getScreenObject(SCREEN_OBJECT_SHIELD_INDEX)
    #define clearShieldObject clearScreenObject(SCREEN_OBJECT_SHIELD_INDEX)
    #define returnIfNoShieldObject If not SHIELD_OBJECT Then Return 0
#endif
#ifdef WEAPON_RESPAWN
    #define WEAPON_OBJECT 1
    #define clearWeaponObject
    #define returnIfNoWeaponObject
#else
    #define WEAPON_OBJECT getScreenObject(SCREEN_OBJECT_WEAPON_INDEX)
    #define clearWeaponObject clearScreenObject(SCREEN_OBJECT_WEAPON_INDEX)
    #define returnIfNoWeaponObject If not WEAPON_OBJECT Then Return 0
#endif
#ifdef LANTERN_RESPAWN
    #define LANTERN_OBJECT 1
    #define clearLanternObject
    #define returnIfNoLanternObject
#else
    #define LANTERN_OBJECT getScreenObject(SCREEN_OBJECT_LANTERN_INDEX)
    #define clearLanternObject clearScreenObject(SCREEN_OBJECT_LANTERN_INDEX)
    #define returnIfNoLanternObject If not LANTERN_OBJECT Then Return 0
#endif

#ifdef LANTERN_ENABLED
    ' 1 si el jugador lleva la linterna (las pantallas oscuras se ven con luz)
    Dim lanternOn As Ubyte = 0
    #ifdef LANTERN_TILE_RANGE
        #define IS_LANTERN_TILE(t) (t >= LANTERN_TILE and t <= LANTERN_TILE_END)
    #else
        #define IS_LANTERN_TILE(t) (t = LANTERN_TILE)
    #endif
#endif

#ifdef LANTERN_ENABLED
    #define SCREEN_LOOKS_DARK (screenIsDark and not lanternOn)
#else
    #define SCREEN_LOOKS_DARK screenIsDark
#endif

' Segundo juego de tiles (tiles_dark.zxp; en Next, el banco T1): en las pantallas oscuras sin lanternHalo
' y en las que tienen el atributo tilesAlternative. SCREEN_TILES_ALT solo existe si alguna lo usa
#ifdef SCREEN_DARK_ENABLED
    #ifndef LANTERN_HALO
        #define TILES_ALT_BY_DARK
    #endif
#endif
#ifdef SCREEN_TILESALTERNATIVE_ENABLED
    #ifdef TILES_ALT_BY_DARK
        #define SCREEN_TILES_ALT (SCREEN_LOOKS_DARK or getScreenAttribute(SCREEN_TILESALTERNATIVE))
    #else
        #define SCREEN_TILES_ALT getScreenAttribute(SCREEN_TILESALTERNATIVE)
    #endif
#else
    #ifdef TILES_ALT_BY_DARK
        #define SCREEN_TILES_ALT SCREEN_LOOKS_DARK
    #endif
#endif

#ifdef GLIDER_ENABLED
    ' item glider: 1 si el jugador lo lleva; con contador (GLIDER_COUNTER) gliderFuel son los pasos de planeo
    Dim hasGlider As Ubyte = 0
    #ifdef GLIDER_COUNTER
        Dim gliderFuel As Ubyte = 0
    #endif
    #ifdef GLIDER_TILE_RANGE
        #define IS_GLIDER_TILE(t) (t >= GLIDER_TILE and t <= GLIDER_TILE_END)
    #else
        #define IS_GLIDER_TILE(t) (t = GLIDER_TILE)
    #endif
#endif

#ifdef GLIDER_RESPAWN
    #define GLIDER_OBJECT 1
    #define clearGliderObject
    #define returnIfNoGliderObject
#else
    #define GLIDER_OBJECT getScreenObject(SCREEN_OBJECT_GLIDER_INDEX)
    #define clearGliderObject clearScreenObject(SCREEN_OBJECT_GLIDER_INDEX)
    #define returnIfNoGliderObject If not GLIDER_OBJECT Then Return 0
#endif

#ifdef ARCADE_MODE
    ' posicion de inicio (x, y) del personaje en cada pantalla, en el banco 0
    Dim mainCharactersArray(SCREENS_COUNT, 1) as ubyte at ARCADE_START_POSITIONS_DATA_ADDRESS
    Dim mainCharactersRow As Uinteger
    #define getMainCharacter(index) peek(mainCharactersRow + index)
#endif

#ifdef LEVELS_MODE
    #ifdef LEVELS_COLUMNS
        #define LEVEL_NEXT 3
    #else
        #define LEVEL_NEXT 2
    #endif
    Dim currentLevel As Ubyte = 0
    #ifdef LEVEL_RESTART_ON_DEATH
        ' llaves e items al empezar el nivel (se recuperan al reiniciarlo)
        Dim levelStartKeys, levelStartItems As Ubyte
        #ifdef KEYS2_ENABLED
            Dim levelStartKeys2 As Ubyte
        #endif
    #endif
#endif

' Const BREAKABLE_TILE As Ubyte = 62
' Const ENEMY_DOOR_TILE As Ubyte = 63
