' dim dmAddress as integer = arrayBasePtr(decompressedMap)

#ifdef HISCORE_ENABLED
' Puntuación con ceros a la izquierda hasta 5 cifras. Sin STR$: usa la calculadora de la ROM, que
' escribe en la zona de trabajo de BASIC; en el .nex no está preparada y cuelga el juego.
sub printScore5(y as ubyte, x as ubyte, n as uinteger)
    Print AT y, x; "";
    If n < 10000 Then Print "0";
    If n < 1000 Then Print "0";
    If n < 100 Then Print "0";
    If n < 10 Then Print "0";
    Print n
end sub
#endif

sub waitForReleaseKey()
    while GetKeyScanCode():wend
end sub

sub pauseUntilPressKey()
    ' while INKEY$<>"":wend
    ' while INKEY$="":wend
    ' Do Loop While GetKeyScanCode()
    waitForReleaseKey()
    Do Loop Until GetKeyScanCode()
end sub

Sub loadScreen(screen_address as Integer)
    ' clearScreen()
    'Ink 7: Paper 0: Border 0: BRIGHT 0: FLASH 0: Cls

    ' Next: cada pantalla del 128K tiene su version en Layer 2 (nextscreens.bas, del builder).
    ' Se elige por la direccion que pide el juego; si no hay version de Next se limpia la pantalla.
    Dim info As UInteger = 0
    #ifdef NEXT_SCREEN_TITLE
        If screen_address = TITLE_SCREEN_ADDRESS Then info = @nextScr_title(0)
    #endif
    #ifdef NEXT_SCREEN_ENDING
        If screen_address = ENDING_SCREEN_ADDRESS Then info = @nextScr_ending(0)
    #endif
    #ifdef NEXT_SCREEN_HUD
        If screen_address = HUD_SCREEN_ADDRESS Then info = @nextScr_hud(0)
    #endif
    #ifdef INTRO_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_INTRO
        If screen_address = INTRO_SCREEN_ADDRESS Then info = @nextScr_intro(0)
    #endif
    #endif
    #ifdef GAMEOVER_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_GAMEOVER
        If screen_address = GAMEOVER_SCREEN_ADDRESS Then info = @nextScr_gameover(0)
    #endif
    #endif
    #ifdef GAMEMAP_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_GAMEMAP
        If screen_address = GAMEMAP_SCREEN_ADDRESS Then info = @nextScr_gamemap(0)
    #endif
    #endif
    #ifdef CREDITS_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_CREDITS
        If screen_address = CREDITS_SCREEN_ADDRESS Then info = @nextScr_credits(0)
    #endif
    #endif
    #ifdef REDEFINE_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_REDEFINE
        If screen_address = REDEFINE_SCREEN_ADDRESS Then info = @nextScr_redefine(0)
    #endif
    #endif
    #ifdef INSTRUCTIONS_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_INSTRUCTIONS
        If screen_address = INSTRUCTIONS_SCREEN_ADDRESS Then info = @nextScr_instructions(0)
    #endif
    #endif
    #ifdef LEVELCOMPLETE_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_LEVELCOMPLETE
        If screen_address = LEVELCOMPLETE_SCREEN_ADDRESS Then info = @nextScr_levelcomplete(0)
    #endif
    #endif
    #ifdef HUD2_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_HUD2
        If screen_address = HUD2_SCREEN_ADDRESS Then info = @nextScr_hud2(0)
    #endif
    #endif
    #ifdef ADVENTURETEXTS_SCREEN_ENABLED
    #ifdef NEXT_SCREEN_ADVENTURETEXTS
        If screen_address = ADVENTURETEXTS_SCREEN_ADDRESS Then info = @nextScr_adventuretexts(0)
    #endif
    #endif
    Cls                                 ' textos de la ULA de la pantalla anterior
    NextSpritesHide()                   ' los sprites de hardware no se borran con la pantalla
    If info Then
        NextGfxShowScreen(info)
    Else
        CLS256(0)
    End If
    #ifdef NEXT_HUD_BACKGROUND
        ' el HUD (o HUD2) recien cargado se copia a NEXT_HUD_BG_BANK: de ahi sale el tile 0
        #ifdef HUD2_SCREEN_ENABLED
        If screen_address = HUD_SCREEN_ADDRESS or screen_address = HUD2_SCREEN_ADDRESS Then
        #else
        If screen_address = HUD_SCREEN_ADDRESS Then
        #endif
            Dim k As UByte
            Dim saved As UByte = GetBank()
            For k = 0 To 2
                SetBank(NEXT_HUD_BG_BANK + k)
                #ifndef MUSIC_ENABLED
                ASM
                DI
                END ASM
                #endif
                NextGfxMapBank(NEXT_MMU_0000, NEXT_LAYER2_BANK + k)
                ASM
                ld hl,0
                ld de,$C000
                ld bc,16384
                ldir
                END ASM
                NextRegA(NEXT_MMU_0000, $FF)          ' ROM de nuevo en $0000-$3FFF
                NextRegA(NEXT_MMU_0000 + 1, $FF)
                #ifndef MUSIC_ENABLED
                ASM
                EI
                END ASM
                #endif
            Next k
            SetBank(saved)
        End If
    #endif
end sub

#ifdef HUD2_SCREEN_ENABLED
    #ifdef SCREEN_HUD2_ENABLED
        Sub loadHUDScreen()
            currentHud = screenHud
            if currentHud then
                loadScreen(HUD2_SCREEN_ADDRESS)
            else
                loadScreen(HUD_SCREEN_ADDRESS)
            end if
        end sub
    #endif
#endif


sub pauseUntilPressEnter()
    #ifdef CONSOLE_MODE
        Do
        Loop Until MultiKeys(KEYSPACE)
    #else
        Do
        Loop Until MultiKeys(KEYENTER)
    #endif
    waitForReleaseKey()
end sub

' Function pressingDown() As Ubyte
'     Return ((kempston = 0 And MultiKeys(keyArray(DOWN))) Or (kempston = 1 And (In(31) bAND %100)))
' End Function

' Function pressingUp() As Ubyte
'     Return ((kempston = 0 And MultiKeys(keyArray(UP)) <> 0) Or (kempston = 1 And In(31) bAND %1000 <> 0))
' End Function

sub pauseUntilPressFire()
    #ifdef CONSOLE_MODE
        Do
        Loop Until MultiKeys(KEYSPACE)
    #else
        Do
        Loop Until ((kempston = 0 And MultiKeys(keyArray(FIRE)) <> 0) Or (kempston = 1 And In(31) bAND %10000 <> 0))
    #endif
    waitForReleaseKey()
End Sub

function tileAttrSet(tile as ubyte) as ubyte
    if SCREEN_LOOKS_DARK then return darkAttrSet(tile)
    return attrSet(tile)
end function

Function checkProtaTop() As Ubyte
    If protaY < PLAYER_BOUNDS_TOP Then
        #ifdef ARCADE_MODE
            ' 2 por encima del borde de abajo: si el salto termina aqui, la caida no lo devuelve arriba
            protaY = MAX_SCREEN_BOTTOM - 4
        #Else
            #ifdef LEVELS_ROWS
                protaY = PLAYER_BOUNDS_TOP
            #Else
                #ifdef LEVELS_COLUMNS
                    if currentScreen < MAP_SCREENS_WIDTH_COUNT then
                        protaY = PLAYER_BOUNDS_TOP
                        Return 1
                    end if
                #endif
                moveScreen = 8
            #endif
        #endif
        Return 1
    End If

    return 0
end Function

sub decrementLife()
    if not currentLife or invincible then return
    #ifdef DEMO_MODE_ENABLED
        if demoActive then return
    #endif
    
    invincible = INVINCIBLE_FRAMES

    #ifdef BORDER_DAMAGE_COLOR
        NextBorder(BORDER_DAMAGE_VALUE)
    #endif

    #ifdef LIVES_MODE_ENABLED
        ' if currentLife > 1 then
        #ifdef ENERGY_ENABLED
            currentEnergy = currentEnergy - 1

            #ifdef SHIELD_ENABLED
            if not currentEnergy and protaCharacter Then
                ' se acaba el escudo: vuelve el personaje normal con su barra de energia llena
                protaCharacter = 0
                currentEnergy = INITIAL_ENERGY
                #ifdef HUD_SHOW_SHIELD_LOST_MESSAGE
                    printMessage(MSG_SHIELD_LOST, HUD_MESSAGE_BAD_ATTR)
                #endif
            elseif not currentEnergy Then
            #else
            if not currentEnergy Then
            #endif

            #ifndef LIVES_MODE_GRAVEYARD
                currentEnergy = INITIAL_ENERGY
            #endif 
        #endif
        
        currentLife = currentLife - 1

        #ifdef WEAPON_ENABLED
            hasWeapon = 0 ' el arma (espada) se pierde al morir
        #endif
        #ifdef AMMO_DISTANCE
            ammoLevel = 1 ' la distancia de disparo ganada se pierde al morir
            currentBulletDistance = BULLET_DISTANCE_PART
        #endif
        #ifdef LANTERN_ENABLED
            lanternOn = 0 ' la linterna tambien se pierde al morir
        #endif
        #ifdef GLIDER_ENABLED
            hasGlider = 0 ' el planeador tambien se pierde al morir
        #endif

        #ifdef LIVES_MODE_GRAVEYARD
            #ifdef MAP_COLOR_DEAD_ENABLED
                mapColor(MAP_COLOR_DEAD_COLOR)
            #endif
        #endif
        
        #ifdef LEVEL_RESTART_ON_DEATH
            ' arcade / levels: al perder una vida se reinicia el nivel entero. Con respawn al momento; con
            ' graveyard al terminar la animacion de muerte (screensFlow.bas, donde reaparece)
            #ifdef LIVES_MODE_RESPAWN
                if currentLife Then
                    #include "levelRestart.bas"
                    jumpCurrentKey = jumpStopValue
                    moveScreen = 1
                end if
            #endif
        #else
        #ifdef LIVES_MODE_RESPAWN
            #ifndef ARCADE_MODE
            #ifdef CHECKPOINTS_ENABLED
                if currentScreen <> protaScreenRespawn Then
                    currentScreen = protaScreenRespawn
                    moveScreen = 1
                end if

                jumpCurrentKey = jumpStopValue
            #endif
            #endif

            if currentLife Then updateProtaData( protaYRespawn, protaXRespawn, 1, protaDirection)
        #endif
        #endif

        #ifdef ENERGY_ENABLED
            end if
        #endif
    #else
        if currentLife > DAMAGE_AMOUNT then
            currentLife = currentLife - DAMAGE_AMOUNT
        else
            currentLife = 0
        end if
    #endif
    printHud()
    BeepFX_Play(1)
end sub

' fullColor: color de la parte llena (HUD_ENERGY_BAR_FULL_COLOR; HUD_ENERGY_BAR_SHIELD_COLOR con escudo)
sub printEnergyBar(partial as ubyte, total as ubyte, x as ubyte, y as ubyte, fullColor as ubyte)
    ' partial * HUD_ENERGY_BAR_LENGTH en 8 bits: tiled-build comprueba que no pase de 255
    dim percent as ubyte = (partial*HUD_ENERGY_BAR_LENGTH)/total

    ' if percent < 4 then flash 1
    ' Next: el papel de la ULA es transparente, asi que la barra es un bloque lleno con el color en la tinta
    for posX=0 to HUD_ENERGY_BAR_LENGTH - 1
        if posX < percent then
            INK fullColor
        else
            INK HUD_ENERGY_BAR_EMPTY_COLOR
        end if

        PRINT AT y, x + posX; CHR$(HUD_ENERGY_BAR_CHAR)
    next posX

    Ink INK_VALUE: flash 0
end sub

sub printHud()
    Ink INK_VALUE: Paper PAPER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
    
    PRINT AT HUD_LIVES_Y, HUD_LIVES_X; TEXT_3_SPACES
    PRINT AT HUD_LIVES_Y, HUD_LIVES_X; currentLife

    #ifdef ENERGY_ENABLED
        if currentEnergy > INITIAL_ENERGY Then currentEnergy = 0

        #ifdef HUD_PROTA_ENERGY_BAR        
            'printEnergyBar(currentEnergy, INITIAL_ENERGY, 1, 21)
            #ifdef SHIELD_ENABLED
                ' con escudo (protaCharacter = 1) la energia es la del escudo: barra azul
                if protaCharacter then
                    printEnergyBar(currentEnergy, INITIAL_ENERGY, HUD_ENERGY_BAR_X, HUD_ENERGY_BAR_Y, HUD_ENERGY_BAR_SHIELD_COLOR)
                else
                    printEnergyBar(currentEnergy, INITIAL_ENERGY, HUD_ENERGY_BAR_X, HUD_ENERGY_BAR_Y, HUD_ENERGY_BAR_FULL_COLOR)
                end if
            #else
                printEnergyBar(currentEnergy, INITIAL_ENERGY, HUD_ENERGY_BAR_X, HUD_ENERGY_BAR_Y, HUD_ENERGY_BAR_FULL_COLOR)
            #endif
        #else
            PRINT AT HUD_ENERGY_Y, HUD_ENERGY_X; TEXT_3_SPACES
            PRINT AT HUD_ENERGY_Y, HUD_ENERGY_X; currentEnergy
        #endif
    #endif
    
    #ifdef JETPACK_FUEL
    #ifndef JETPACK_INFINITE
        PRINT AT HUD_JETPACK_FUEL_Y, HUD_JETPACK_FUEL_X; TEXT_3_SPACES
        PRINT AT HUD_JETPACK_FUEL_Y, HUD_JETPACK_FUEL_X; jumpEnergy
    #endif
    #endif
    #ifndef SWORD_COMBINED
        #ifdef WEAPON_ENABLED
            ' un arma (bala, boomerang o espada) con item weapon: su tile en el HUD si se tiene, vacio si no
            if hasWeapon then
                SetTile(WEAPON_TILE, attrSet(WEAPON_TILE), HUD_WEAPON_X, HUD_WEAPON_Y)
            else
                PRINT AT HUD_WEAPON_Y, HUD_WEAPON_X; " "
            end if
        #endif
    #endif
    #ifdef LANTERN_ENABLED
        ' linterna: su tile en el HUD si se lleva, vacio si no (como el arma)
        if lanternOn then
            SetTile(LANTERN_TILE, attrSet(LANTERN_TILE), HUD_LANTERN_X, HUD_LANTERN_Y)
        else
            PRINT AT HUD_LANTERN_Y, HUD_LANTERN_X; " "
        end if
    #endif
    #ifdef GLIDER_ENABLED
        #ifndef GLIDER_COUNTER
            ' planeador: su tile en el HUD si se lleva (con contador la logica va en el contador)
            if hasGlider then
                SetTile(GLIDER_TILE, attrSet(GLIDER_TILE), HUD_GLIDER_X, HUD_GLIDER_Y)
            else
                PRINT AT HUD_GLIDER_Y, HUD_GLIDER_X; " "
            end if
        #endif
        #ifdef GLIDER_COUNTER
            ' con contador: el numero de pasos que quedan (sin tile en el HUD)
            PRINT AT HUD_GLIDER_FUEL_Y, HUD_GLIDER_FUEL_X; TEXT_3_SPACES
            if hasGlider then PRINT AT HUD_GLIDER_FUEL_Y, HUD_GLIDER_FUEL_X; gliderFuel
        #endif
    #endif
    #ifdef AMMO_ENABLED
        PRINT AT HUD_AMMO_Y, HUD_AMMO_X; TEXT_3_SPACES
        PRINT AT HUD_AMMO_Y, HUD_AMMO_X; currentAmmo
    #endif
    #ifdef AMMO_DISTANCE
        ' barra de distancia de disparo: ammoLevel posiciones (de AMMO_DISTANCE_LEVELS) con el color, el resto con el de vacio
        ' (Next: el papel de la ULA es transparente: el color va en la tinta)
        dim ammoBarPos as ubyte
        for ammoBarPos = 0 to AMMO_DISTANCE_LEVELS - 1
            if ammoBarPos < ammoLevel then
                INK HUD_AMMO_BAR_COLOR
            else
                INK HUD_AMMO_BAR_EMPTY_COLOR
            end if
            PRINT AT HUD_AMMO_Y, HUD_AMMO_X + ammoBarPos; CHR$(HUD_AMMO_BAR_CHAR)
        next ammoBarPos
        Ink INK_VALUE
    #endif
    #ifndef ARCADE_MODE
        #ifdef KEYS_ENABLED
            PRINT AT HUD_KEYS_Y, HUD_KEYS_X; currentKeys
        #endif
        #ifdef KEYS2_ENABLED
            PRINT AT HUD_KEYS2_Y, HUD_KEYS2_X; currentKeys2
        #endif
    #endif

    #ifdef COINS_ENABLED
        PRINT AT HUD_COINS_Y, HUD_COINS_X; TEXT_3_SPACES
        PRINT AT HUD_COINS_Y, HUD_COINS_X; protaCoins
    #endif

    #ifdef HISCORE_ENABLED
        printScore5(HUD_HISCORE_Y, HUD_HISCORE_X, hiScore)
        printScore5(HUD_SCORE_Y, HUD_SCORE_X, score)
    #endif

    #ifndef ARCADE_MODE
        #ifdef ITEMS_ENABLED
            PRINT AT HUD_ITEMS_Y, HUD_ITEMS_X; TEXT_3_SPACES
            PRINT AT HUD_ITEMS_Y, HUD_ITEMS_X; currentItems
        #endif
    #endif
    
    #ifdef LEVELS_MODE
        PRINT AT HUD_LEVEL_Y, HUD_LEVEL_X; TEXT_3_SPACES
        PRINT AT HUD_LEVEL_Y, HUD_LEVEL_X; currentLevel + 1
    #endif
end sub

' item recogido o comprado: repinta el HUD (arma, linterna, planeador, vidas, municion...) y suena
sub itemPickup()
    printHud()
    BeepFX_Play(6)
end sub

#ifdef SCREEN_TITLES_ENABLED
    ' Titulo de la pantalla actual (hudShowScreenTitle): esta en el banco de textos, SCREEN_TITLE_LENGTH
    ' bytes por pantalla rellenos con espacios. Se lee cada caracter con el banco de textos puesto y se
    ' imprime con el del juego (ahi esta la fuente propia), sin cadenas para no gastar memoria.
    sub printScreenTitle()
        dim titleChar as ubyte
        dim titleCode as ubyte
        Ink INK_VALUE: Paper PAPER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
        for titleChar = 0 to SCREEN_TITLE_LENGTH - 1
            SetBank(textsBank)
            titleCode = screenTitles(currentScreen, titleChar)
            SetBank(gameBank)
            PRINT AT HUD_SCREEN_TITLE_Y, HUD_SCREEN_TITLE_X + titleChar; CHR$(titleCode)
        next titleChar
    end sub
#endif

#ifdef MESSAGES_ENABLED
    ' msgId: MSG_<nombre>. El texto esta en el banco de textos con el ancho del mensaje (relleno con
    ' espacios), asi que tambien borra el anterior
    ' attr: HUD_MESSAGE_*_ATTR (tinta + papel*8 + brillo*64 + parpadeo*128)
    sub printMessage(msgId as ubyte, attr as ubyte)
        if messageLoopCounter > 0 then return
        dim msgChar, msgCode as ubyte
        ' Next: el papel de la ULA es transparente: el papel del atributo va en la tinta y al reves (parpadea con el flash)
        Ink (attr >> 3) bAnd 7: Paper attr bAnd 7: Bright (attr >> 6) bAnd 1: Flash attr >> 7
        for msgChar = 0 to MESSAGE_LENGTH - 1
            SetBank(textsBank)
            msgCode = hudMessages(msgId, msgChar)
            SetBank(gameBank)
            PRINT AT HUD_MESSAGE_Y, HUD_MESSAGE_X + msgChar; CHR$(msgCode)
        next msgChar
        Paper PAPER_VALUE: Ink INK_VALUE: Flash 0: Bright BRIGHT_VALUE
        messageLoopCounter = MESSAGE_LOOPS_VISIBLE
    end sub
#endif

dim dtAddress as Integer = arrayBasePtr(damageTiles)

function isADamageTile(x as ubyte, y as ubyte) as UBYTE
    for i = 0 to DAMAGE_TILES_COUNT
        if peek(dtAddress + i) = GetTile(x,y) then return 1
    next i
    return 0
end function

function allEnemiesKilled() as ubyte
    'if Not enemiesScreen then return 1
    
    #ifdef ENEMIES_ROTATION_ONCE
        if enemiesNext < enemiesPoolCount then return 0
    #endif
    #ifdef ENEMIES_ROTATION_BOSS
        ' con el jefe vivo la pantalla no se completa aunque mueran todos a la vez
        if bossCurEnergy then return 0
    #endif

    if enemiesScreen then
        for enemyId=0 TO enemiesScreen - 1
            'ENEMY_PLATFORM
            #ifdef ENEMIES_PLATFORM_ENABLED
                if decompressedEnemiesScreen(enemyId, ENEMY_PLATFORM) then continue for
            #endif
            #ifdef ENEMIES_ROTATION_ONCE
                ' el que esta entrando (cuenta atras, -98 a -1) tambien cuenta; -99 = recien muerto, 0 = hueco vacio
                if decompressedEnemiesScreen(enemyId, ENEMY_ALIVE) > -99 and decompressedEnemiesScreen(enemyId, ENEMY_ALIVE) <> 0 then return 0
            #else
                if decompressedEnemiesScreen(enemyId, ENEMY_ALIVE) > 0 then return 0
            #endif
        next enemyId
    end if
    return 1
end function

Function attrWithBackground(attr As Ubyte) As Ubyte
    #ifdef SCREEN_ATTRIBUTES
        #ifdef SCREEN_BACKGROUND_ENABLED
            Dim backgroundAttr as ubyte = currentScreenBackground
        #else
            Dim backgroundAttr as ubyte = BACKGROUND_ATTRIBUTE
        #endif
    #else
        Dim backgroundAttr as ubyte = BACKGROUND_ATTRIBUTE
    #endif

    ' Si el tile tiene papel propio, o el fondo no tiene papel, se respeta el atributo del tile
    if (attr bAnd 56) or not (backgroundAttr bAnd 56) Then return attr

    ' Papel y brillo del fondo (bits 3-6) + tinta y parpadeo del tile (bits 0-2 y 7).
    ' Equivale a (papel*8) + tinta + brillo*64 + parpadeo*128, sin divisiones ni multiplicaciones.
    Return (backgroundAttr bAnd 120) bOr (attr bAnd 135)
End Function

Function tileAttrWithBackground(tile As Ubyte) As Ubyte
    #ifdef SCREEN_DARK_ENABLED
        return attrWithBackground(tileAttrSet(tile))
    #Else
        return attrWithBackground(attrSet(tile))
    #endif
End Function

' Quita la puerta door de la pantalla actual y sus tiles (sin llave, codigo o abrir)
sub removeDoorFromScreen()
    #ifndef ARCADE_MODE
        clearScreenObject(SCREEN_OBJECT_DOOR_INDEX)
    #endif
    #ifdef DOOR_TILE_RANGE
        removeTileRangeFromScreen(DOOR_TILE, DOOR_TILE_END)
    #else
        removeTilesFromScreen(DOOR_TILE)
    #endif
end sub

#ifdef KEYS2_ENABLED
' Quita la puerta door2 de la pantalla actual y sus tiles
sub removeDoor2FromScreen()
    #ifndef ARCADE_MODE
        clearScreenObject(SCREEN_OBJECT_DOOR2_INDEX)
    #endif
    #ifdef DOOR2_TILE_RANGE
        removeTileRangeFromScreen(DOOR2_TILE, DOOR2_TILE_END)
    #else
        removeTilesFromScreen(DOOR2_TILE)
    #endif
end sub
#endif

function isSolidTileByColLin(col as ubyte, lin as ubyte) as ubyte
    dim tile as ubyte = GetTile(col, lin)
    
    ' if tile < 1 then return 0
    
    if tile < 1 or tile > ENEMY_DOOR_TILE_END or lin > MAX_SCREEN_BOTTOM then return 0
    
    if isPlayerBucle then
        #ifdef KEYS_ENABLED
            #ifdef DOOR_TILE_RANGE
            If tile >= DOOR_TILE and tile <= DOOR_TILE_END Then
            #else
            If tile = DOOR_TILE Then
            #endif
                If currentKeys Then
                    currentKeys = currentKeys - 1
                    
                    #ifdef LEVELS_MODE
                        moveScreen = LEVEL_NEXT
                    #Else
                        removeDoorFromScreen()
                    #endif
                    
                    printHud()
                    BeepFX_Play(4)
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_DOOR_MESSAGE
                            Else
                                printMessage(MSG_NEED_KEYS, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif
                End If
            End If
        #endif

        #ifdef KEYS2_ENABLED
            ' puerta key2: se abre con una llave key2 (contador propio)
            If IS_DOOR2_TILE(tile) Then
                If currentKeys2 Then
                    currentKeys2 = currentKeys2 - 1
                    removeDoor2FromScreen()
                    printHud()
                    BeepFX_Play(4)
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_DOOR_MESSAGE
                        Else
                            printMessage(MSG_NEED_KEYS, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif
                End If
            End If
        #endif

        #ifdef MESSAGES_ENABLED
            #ifdef HUD_SHOW_WALL_MESSAGE
                If IS_ENEMY_DOOR_TILE(tile) Then
                    printMessage(MSG_KILL_ALL, HUD_MESSAGE_BAD_ATTR)
                End If
            #endif    
        #endif
    end if
    
    return tile
end function

function isInStep(x as ubyte) as ubyte
    Dim col as uByte = x >> 2
    Dim lin as uByte = (protaY + 7) >> 2    ' 2 px por encima de los pies

    Dim curTile as uByte = GetTile(col, lin)
    if curTile < STEPS_TILE_INIT or curTile > STEPS_TILE_END then return 0
    
    return 1
end function


#ifdef SIDE_VIEW
    function CheckStaticPlatform(x as uByte, y as uByte) as uByte
        Dim col as uByte = x >> 2
        Dim lin as uByte = y >> 2
        
        dim tile as ubyte = GetTile(col, lin)

        if tile > ENEMY_DOOR_TILE_END and tile < TRANSPASABLE_ITEMS then return tile
        
        return 0
    end function
#endif


' sprite de 16x16 en (x, y): 8x8 unidades de 2 pixels; ocupa 2 celdas, o 3 si no esta alineado
function CheckCollision(x as uByte, y as uByte) as uByte
    Dim col as uByte = x >> 2
    Dim lin as uByte = y >> 2
    
    Dim maxCol as uByte = 1
    Dim maxLin as uByte = 1

    if (x bAnd 3) Then maxCol = 2
    if (y bAnd 3) Then maxLin = 2
    
    for c=0 to maxCol
        for l=0 to maxLin
            if isSolidTileByColLin(col+c, lin+l) then return 1
        next l
    next c
    
    return 0
end function

#ifdef TILE_RANGES
' Borra de la pantalla todos los tiles entre firstTile y lastTile (ambos incluidos)
sub removeTileRangeFromScreen(firstTile as ubyte, lastTile as ubyte)
    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            dim rangeTile as ubyte = GetTile(tmpX, tmpY)
            if rangeTile >= firstTile and rangeTile <= lastTile then
#else
sub removeTilesFromScreen(tile as ubyte)
    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            if GetTile(tmpX, tmpY) = tile then
#endif
                #ifdef SCREEN_ATTRIBUTES
                    #ifdef SCREEN_TILE_ENABLED
                        #ifdef SCREEN_BACKGROUND_ENABLED
                            SetTileChecked(currentTileBackground, currentScreenBackground, tmpX, tmpY)
                        #else
                            SetTileChecked(currentTileBackground, BACKGROUND_ATTRIBUTE, tmpX, tmpY)
                        #endif
                    #else
                        #ifdef SCREEN_BACKGROUND_ENABLED
                            SetTileChecked(0, currentScreenBackground, tmpX, tmpY)
                        #else
                            SetTileChecked(0, BACKGROUND_ATTRIBUTE, tmpX, tmpY)
                        #endif
                    #endif
                #else
                    SetTileChecked(0, BACKGROUND_ATTRIBUTE, tmpX, tmpY)
                #endif
                #ifdef ARCADE_MODE
                    clearMapCell(tmpX, tmpY) ' no hay estado guardado: que no vuelva a salir al repintar
                #endif
            end if
        next tmpY
    next tmpX
end sub

#ifdef ARCADE_MODE
#ifdef SCREEN_PASSWORD_ENABLED
' arcade: 1 si quedan puertas (door / door2) en la pantalla (no se guarda su estado)
function doorsInScreen() as ubyte
    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            dim diTile as ubyte = GetTile(tmpX, tmpY)
            #ifdef DOOR_TILE_RANGE
                if diTile >= DOOR_TILE and diTile <= DOOR_TILE_END then return 1
            #else
                if diTile = DOOR_TILE then return 1
            #endif
            #ifdef KEYS2_ENABLED
                if IS_DOOR2_TILE(diTile) then return 1
            #endif
        next tmpY
    next tmpX
    return 0
end function
#endif
#endif


sub updateProtaData(lin as ubyte, col as ubyte, tile as ubyte, directionRight as ubyte)
    ' if sprite = PROTA_SPRITE then
    protaX = col
    protaY = lin
    protaTile = tile
    protaDirection = directionRight
end sub

#ifdef SIDE_VIEW
    #ifdef GLIDE_ENABLED
        ' 1 si se puede planear ahora: jumpGlide (siempre) o el item glider (mientras se lleve, o con contador)
        function gliderAvailable() as ubyte
            #ifdef SCREEN_CENITAL_ENABLED
                if screenIsTerrain then return 0 ' pantalla cenital: no se planea
            #endif
            #ifdef JUMP_GLIDE
                return 1
            #else
                #ifdef GLIDER_ENABLED
                    if not hasGlider then return 0
                    #ifdef GLIDER_COUNTER
                        if not gliderFuel then return 0
                    #endif
                    return 1
                #else
                    return 0
                #endif
            #endif
        end function

        ' gasta un paso de planeo (solo modo contador); al llegar a 0 se pierde el item
        sub gliderUse()
            #ifndef JUMP_GLIDE
                #ifdef GLIDER_ENABLED
                    #ifdef GLIDER_COUNTER
                        gliderFuel = gliderFuel - 1
                        if not gliderFuel then
                            hasGlider = 0
                            printHud()
                        else
                            ' repinta solo el contador en el HUD (printHud es demasiado pesado por cuadro)
                            PRINT AT HUD_GLIDER_FUEL_Y, HUD_GLIDER_FUEL_X; TEXT_3_SPACES
                            PRINT AT HUD_GLIDER_FUEL_Y, HUD_GLIDER_FUEL_X; gliderFuel
                        end if
                    #endif
                #endif
            #endif
        end sub
    #endif

    sub jump()
        #ifdef GLUE_PREVENT_JUMP
            if isOnGlue then return
        #endif

        if jumpCurrentKey = jumpStopValue and landed then
            landed = 0
            jumpCurrentKey = 0
        #ifdef DOUBLE_JUMP
            otherJump = 1
        Elseif jumpCurrentKey > 5 And otherJump Then    ' Next: el salto tiene el doble de pasos
            otherJump = 0
            landed = 0
            jumpCurrentKey = 0
        #endif
        #ifdef GLIDE_ENABLED
        ' planeo: con salto pulsado mientras cae, sube 1 (la gravedad baja 2) y cae a mitad de velocidad
        elseif not landed and jumpCurrentKey = jumpStopValue and gliderAvailable() then
            if HALF_LOOP then gliderUse()
            #ifdef GLIDE_HORIZONTAL
                ' planeo horizontal: cancela la gravedad de este cuadro (altura constante mientras dure)
                #ifdef LOW_GRAVITY
                    protaY = protaY - 1
                #else
                    protaY = protaY - 2
                #endif
            #else
                protaY = protaY - 1
            #endif
        #endif
        #ifdef WALL_JUMP
        Elseif jumpCurrentKey > 5 Then
            if CheckCollision(protaX - 1, protaY + 2) or CheckCollision(protaX + 1, protaY + 2) Then
                landed = 0
                jumpCurrentKey = 0

                #ifdef DOUBLE_JUMP
                    otherJump = 1
                #endif
            end if
        #endif
        end if
    end sub
#endif

Sub SetTileWithBackground(tile as uByte, x as ubyte, y as ubyte)
    #ifdef SCREEN_ATTRIBUTES
        SetTile(tile, tileAttrWithBackground(tile), x, y)
    #else
        #ifdef SCREEN_DARK_ENABLED
            SetTile(tile, tileAttrSet(tile), x, y)
        #Else
            SetTile(tile, attrSet(tile), x, y)
        #endif
    #endif
end sub

sub debugA(value as uBYTE)
    PRINT AT 0, 0; "----"
    PRINT AT 0, 0; value
end sub

sub debugB(value as uBYTE)
    PRINT AT 0, 5; "  "
    PRINT AT 0, 5; value
end sub

sub debugC(value as BYTE)
    PRINT AT 0, 10; "  "
    PRINT AT 0, 10; value
end sub

sub debugD(value as uinteger)
    PRINT AT 0, 15; "      "
    PRINT AT 0, 15; value
end sub

' sub debugD(value as UBYTE)
'     PRINT AT 18, 25; "  "
'     PRINT AT 18, 25; value
' end sub
