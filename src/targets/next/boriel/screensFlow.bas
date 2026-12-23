' Sub clearScreen()
'     'Ink 7: Paper 0: Border 0: BRIGHT 0: FLASH 0: Cls

'     Ink INK_VALUE: Paper PAPER_VALUE: Border BORDER_VALUE: BRIGHT 0: FLASH 0: Cls
' end sub

    #ifdef MUSIC_ENABLED
        #ifdef MUSIC_TOGGLE_ENABLED
        Sub toggleMusic()
            isMusicEnabled = not isMusicEnabled
            VortexTracker_Play(MUSIC_TITLE_ADDRESS)
        end sub
        #endif
    #endif

Sub showMenu()
    Ink INK_VALUE: Paper PAPER_VALUE: NextBorder(BORDER_VALUE): BRIGHT BRIGHT_VALUE: FLASH 0
        
        #ifdef MUSIC_ENABLED
            #ifdef MUSIC_TITLE_ENABLED
                VortexTracker_Play(MUSIC_TITLE_ADDRESS)
            #endif
        #endif

    #ifndef CONSOLE_MODE
        kempston = 0
    #endif

    #ifdef EXPLORATION_MODE_ENABLED
        #ifdef EXPLORATION_MODE_START_EXPLORATION
            arcadeMode = 0
        #else
            arcadeMode = 1
        #endif
    #endif

    ' showMenuTitle()
    loadScreen(TITLE_SCREEN_ADDRESS)

    #ifdef HISCORE_ENABLED
        printScore5(TITLE_HISCORE_Y, TITLE_HISCORE_X, hiScore)
    #endif

    #ifdef EXPLORATION_MODE_ENABLED
        if arcadeMode then
            Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_ARCADE_CHAR 'TEXT_EXPLORATION_MODE_OFF
        else
            Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_EXPLORATION_CHAR 'TEXT_EXPLORATION_MODE_ON
        end if
    #endif

    #ifdef SECOND_CHARACTER_MENU
        if protaCharacter then
            Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_2_CHAR
        else
            Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_1_CHAR
        end if
    #endif

    #ifdef DEMO_MODE_ENABLED
        dim demoIdleFrames as uinteger = 0
        demoActive = 0
    #endif

    Do
        #ifdef DEMO_MODE_ENABLED
            ' cuenta el tiempo sin pulsar teclas (un fotograma por vuelta)
            asm
                halt
            end asm
            demoNextScreen = demoNextScreen + 1
            if demoNextScreen > SCREENS_COUNT then demoNextScreen = 0

            if GetKeyScanCode() then
                demoIdleFrames = 0
            else
                demoIdleFrames = demoIdleFrames + 1
                if demoIdleFrames >= DEMO_IDLE_FRAMES then
                    ' runDemo()
                    demoActive = 1
                    
                    playGame()
                    
                    ' demoActive = 0

                    ' waitForReleaseKey()

                    ' Ink INK_VALUE: Paper PAPER_VALUE: Border BORDER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
                    ' showMenuTitle()

                    ' demoIdleFrames = 0
                end if
            end if
        #endif

        #ifdef CONSOLE_MODE
            If MultiKeys(KEYSPACE) Then
                waitForReleaseKey()
                playGame()
            #ifdef SECOND_CHARACTER_MENU
                elseif MultiKeys(KEYC) Then
                    protaCharacter = 1 - protaCharacter
                    if protaCharacter then
                        Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_2_CHAR
                    else
                        Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_1_CHAR
                    end if
                    waitForReleaseKey()
            #endif
                #ifdef MUSIC_ENABLED
                    #ifdef MUSIC_TOGGLE_ENABLED
                        elseif MultiKeys(KEYQ) Then
                            toggleMusic()
                            waitForReleaseKey()
                    #endif
                #endif
            #ifdef EXPLORATION_MODE_ENABLED
                elseif MultiKeys(KEYX) Then
                    arcadeMode = not arcadeMode

                    if arcadeMode then
                        Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_ARCADE_CHAR 'TEXT_EXPLORATION_MODE_ON
                    else
                        Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_EXPLORATION_CHAR 'TEXT_EXPLORATION_MODE_OFF
                    end if

                    waitForReleaseKey()
                #endif
            End if
        #else
            If MultiKeys(KEY1) Then
            ' If Not keyArray(LEFT) Then
            '     keyArray(LEFT) = KEYO
            '     keyArray(RIGHT) = KEYP
            '     keyArray(UP) = KEYQ
            '     keyArray(DOWN) = KEYA
            '     keyArray(FIRE) = KEYSPACE
            ' End If

                playGame()
            elseif MultiKeys(KEY2) Then
                kempston = 1
                playGame()
            elseif MultiKeys(KEY3) Then
                keyArray(LEFT)=KEY6
                keyArray(RIGHT)=KEY7
                keyArray(UP)=KEY9
                keyArray(DOWN)=KEY8
                keyArray(FIRE)=KEY0
                
                playGame()
                #ifdef REDEFINE_KEYS_ENABLED
                elseif MultiKeys(KEY4) Then
                    redefineKeys()
                #endif
                #ifdef SECOND_CHARACTER_MENU
                elseif MultiKeys(KEYC) Then
                    protaCharacter = 1 - protaCharacter
                    if protaCharacter then
                        Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_2_CHAR
                    else
                        Print AT TITLE_CHARACTER_Y, TITLE_CHARACTER_X; TITLE_CHARACTER_1_CHAR
                    end if
                    waitForReleaseKey()
                #endif

                    #ifdef MUSIC_ENABLED
                        #ifdef MUSIC_TOGGLE_ENABLED
                            elseif MultiKeys(KEYM) Then
                                toggleMusic()
                                waitForReleaseKey()
                        #endif
                    #endif
                #ifdef EXPLORATION_MODE_ENABLED
                elseif MultiKeys(KEYX) Then
                    arcadeMode = not arcadeMode

                    if arcadeMode then
                        Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_ARCADE_CHAR 'TEXT_EXPLORATION_MODE_OFF
                    else
                        Print AT TITLE_MODE_Y, TITLE_MODE_X; TITLE_MODE_EXPLORATION_CHAR 'TEXT_EXPLORATION_MODE_ON
                    end if

                    waitForReleaseKey()
                #endif
            End If
        #endif
    Loop
End Sub

#ifdef REDEFINE_KEYS_ENABLED
    Function LeerTecla() As Uinteger
        ' Do Loop While GetKeyScanCode()
        ' Do Loop Until GetKeyScanCode()
        pauseUntilPressKey()
        Return GetKeyScanCode()
    End Function
    
    Sub redefineKeys()
        #ifdef REDEFINE_SCREEN_ENABLED
            loadScreen(REDEFINE_SCREEN_ADDRESS)

            keyArray(LEFT) = LeerTecla()
            Print AT REDEFINE_POS_LEFT_Y, REDEFINE_POS_LEFT_X; REDEFINE_X

            keyArray(RIGHT) = LeerTecla()
            Print AT REDEFINE_POS_RIGHT_Y, REDEFINE_POS_RIGHT_X; REDEFINE_X

            #ifndef JUMP_CONTINUOUS
                keyArray(UP) = LeerTecla()
                Print AT REDEFINE_POS_UP_Y, REDEFINE_POS_UP_X; REDEFINE_X

                keyArray(DOWN) = LeerTecla()
                Print AT REDEFINE_POS_DOWN_Y, REDEFINE_POS_DOWN_X; REDEFINE_X
            #endif

            keyArray(FIRE) = LeerTecla()
            Print AT REDEFINE_POS_FIRE_Y, REDEFINE_POS_FIRE_X; REDEFINE_X

            #ifdef BUTTON_PAUSE_ENABLED
                keyArray(PAUSE_BUTTON) = LeerTecla()
                Print AT REDEFINE_POS_PAUSE_Y, REDEFINE_POS_PAUSE_X; REDEFINE_X

                #ifdef BUTTON_QUIT_ENABLED
                    keyArray(QUIT_BUTTON) = LeerTecla()
                    Print AT REDEFINE_POS_QUIT_Y, REDEFINE_POS_QUIT_X; REDEFINE_X
                #endif        
            #endif

            Print AT REDEFINE_POS_CONTINUE_Y, REDEFINE_POS_CONTINUE_X; GENERIC_ENTER_CONTINUE
        #else
            'clearScreen()
            Ink INK_VALUE: Paper PAPER_VALUE: NextBorder(BORDER_VALUE): BRIGHT BRIGHT_VALUE: FLASH 0: Cls
            NextSpritesHide()
            
            Print AT 7,5;REDEFINE_PRESS_KEY_FOR

            Print AT 9,10;REDEFINE_LEFT
            keyArray(LEFT) = LeerTecla()

            Print AT 10,10;REDEFINE_RIGHT
            keyArray(RIGHT) = LeerTecla()
            
            #ifndef JUMP_CONTINUOUS
                Print AT 11,10;REDEFINE_UP
                keyArray(UP) = LeerTecla()

                Print AT 12,10;REDEFINE_DOWN
                keyArray(DOWN) = LeerTecla()
            #endif
            
            Print AT 13,10;REDEFINE_FIRE
            keyArray(FIRE) = LeerTecla()

            #ifdef BUTTON_PAUSE_ENABLED
                Print AT 15,10;REDEFINE_PAUSE
                keyArray(PAUSE_BUTTON) = LeerTecla()
                
                #ifdef BUTTON_QUIT_ENABLED
                    Print AT 16,10;REDEFINE_QUIT
                    keyArray(QUIT_BUTTON) = LeerTecla()
                #endif        
            #endif

            Print AT 21,10;GENERIC_ENTER_CONTINUE
        #endif

        pauseUntilPressEnter()
        
        showMenu()
    End Sub
#endif

Sub playGame()
        #ifdef MUSIC_ENABLED
            #ifdef MUSIC_TITLE_ENABLED
                #ifdef DEMO_MODE_ENABLED
                    if not demoActive then VortexTracker_Stop()
                #else
                    VortexTracker_Stop()
                #endif
            #endif
        #endif
        
        #ifdef DEMO_MODE_ENABLED
        if not demoActive then
        #endif
        #ifdef INSTRUCTIONS_SCREEN_ENABLED
            loadScreen(INSTRUCTIONS_SCREEN_ADDRESS)
            pauseUntilPressKey()
        #endif
        
        #ifdef INTRO_SCREEN_ENABLED
            ' SetBank(DATA_BANK)
            ' dzx0Standard(INTRO_SCREEN_ADDRESS, $4000)
            ' SetBank(gameBank)
            loadScreen(INTRO_SCREEN_ADDRESS)
            pauseUntilPressKey()
        #endif
        #ifdef DEMO_MODE_ENABLED
        end if
        #endif
    
    #ifdef ARCADE_MODE
        currentScreen = 0
    #Else
        currentScreen = INITIAL_SCREEN
    #endif

    #ifdef DEMO_MODE_ENABLED
        if demoActive then
            currentScreen = demoNextScreen
            demoFrames = PEEK(Uinteger, 23672)
        end if
    #endif
    
    #ifndef PLAYER_READY_CONFIRMATION
        #ifdef HUD2_SCREEN_ENABLED
            #ifdef SCREEN_HUD2_ENABLED
                loadHUDScreen()
            #Else
                loadScreen(HUD_SCREEN_ADDRESS)
            #EndIf
        #Else
            loadScreen(HUD_SCREEN_ADDRESS)
        #endif
    #endif
    
        ' #ifdef MUSIC_ENABLED
        '     #ifdef DEMO_MODE_ENABLED
        '         if not demoActive then VortexTracker_Play(MUSIC_ADDRESS)
        '     #else
        '         VortexTracker_Play(MUSIC_ADDRESS)
        '     #endif
        ' #endif


    #ifndef ARCADE_MODE
        #ifdef LIVES_MODE_ENABLED
            protaXRespawn = INITIAL_MAIN_CHARACTER_X
            protaYRespawn = INITIAL_MAIN_CHARACTER_Y

            #ifdef CHECKPOINTS_ENABLED
                protaScreenRespawn = currentScreen
            #endif
        #endif    

        updateProtaData(INITIAL_MAIN_CHARACTER_Y, INITIAL_MAIN_CHARACTER_X, 1, 1)
    #endif
    
    #include "functionsBas/resetValues.bas"
    swapScreen(1)

    Do
        #ifdef DEMO_MODE_ENABLED
            if demoActive then
                ' cualquier tecla termina la demo; cada cierto tiempo (FRAMES, 50 por segundo) se cambia de pantalla
                ' if GetKeyScanCode() then exit do
                if GetKeyScanCode() then showMenu()

                ' pantalla que toca al cambiar: recorre en bucle de la primera a la ultima
                demoNextScreen = demoNextScreen + 1
                if demoNextScreen > SCREENS_COUNT then demoNextScreen = 0

                if PEEK(Uinteger, 23672) - demoFrames >= DEMO_SCREEN_FRAMES then
                    currentScreen = demoNextScreen
                    swapScreen(0)
                    demoFrames = PEEK(Uinteger, 23672)
                end if
            end if
        #endif

        #ifdef BUTTON_PAUSE_ENABLED
        if MultiKeys(keyArray(PAUSE_BUTTON)) then
            isPaused = 1

            #ifdef GAMEMAP_SCREEN_ENABLED
                loadScreen(GAMEMAP_SCREEN_ADDRESS)

                #ifdef GAMEMAP_SHOW_ENABLED
                    pathDraw()
                #endif
            #else
                #ifdef GAMEMAP_SHOW_ENABLED
                    mapColor(0)
                    pathDraw()
                #endif
            #endif
        
            waitForReleaseKey()

            while isPaused > 0
                #ifndef GAMEMAP_SCREEN_ENABLED
                    #ifdef MESSAGES_ENABLED
                    if not messageLoopCounter then printMessage(MSG_PAUSE, HUD_MESSAGE_BAD_ATTR)
                    #endif
                #endif
            
                if MultiKeys(keyArray(PAUSE_BUTTON)) then
                    #ifdef CONSOLE_MODE
                        isPaused = isPaused + 1
                        if isPaused > 200 then 
                            showMenu()
                        end if
                    #else
                        isPaused = 0
                    #endif
                #ifdef BUTTON_QUIT_ENABLED
                    elseif MultiKeys(keyArray(QUIT_BUTTON)) then
                        showMenu()
                    #endif
                #ifdef CONSOLE_MODE
                    elseif MultiKeys(KEYSPACE) then
                        isPaused = 0
                    else
                        isPaused = 1
                #EndIf
                end if
            wend

            ' while GetKeyScanCode():wend
            waitForReleaseKey()

            #ifdef AMMO_MAGAZINE
                ammoReloadStart = PEEK(Uinteger, 23672) ' la pausa no sirve para recargar
            #endif

            #ifndef GAMEMAP_SCREEN_ENABLED
                #ifdef MESSAGES_ENABLED
                    messageLoopCounter = 1
                #endif
            #endif

            ' DesactivarBuffer()
            ' switch2NormalScreen()
            #ifdef GAMEMAP_SCREEN_ENABLED
                'loadScreen(HUD_SCREEN_ADDRESS)
                #ifdef HUD2_SCREEN_ENABLED
                    #ifdef SCREEN_HUD2_ENABLED
                        loadHUDScreen()
                    #Else
                        loadScreen(HUD_SCREEN_ADDRESS)
                    #EndIf
                #Else
                    loadScreen(HUD_SCREEN_ADDRESS)
                #endif

                ' #ifdef HISCORE_ENABLED
                '     Ink INK_VALUE: Paper PAPER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
                '     Print AT 22, 13; TEXT_HI_SCORE_ZERO
                '     Print AT 23, 13; TEXT_HI_SCORE_ZERO
                ' #endif
                ' printHud()

                mapDraw(1)
            #else
                #ifdef GAMEMAP_SHOW_ENABLED
                    Ink INK_VALUE: Paper PAPER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
                    mapDraw(0)
                #endif
            #endif
        end if
        #endif

        ' Next: sin espera extra en las pantallas sin enemigos (el halt del 128K): RenderFrame ya espera al
        ' fotograma en cada vuelta

        #ifdef PLATFORM_MOVEABLE
            If not isOnPlatform and (enemiesFrame band 1) and HALF_LOOP Then
                protaFrame = getNextFrameRunning()
            End if
        #else
            If (enemiesFrame band 1) and HALF_LOOP Then
                protaFrame = getNextFrameRunning()
            End if
        #EndIf

        #ifdef ANIMATED_TILES_ENABLED
            lastFrameTiles = lastFrameTiles + HALF_LOOP
            If lastFrameTiles > ANIMATE_PERIOD_TILE Then
                lastFrameTiles = 0
                animatedFrame = Not animatedFrame

                For i=firstTileInScreen To ANIMATED_TILES_TOTAL
                    if i > ANIMATED_TILES_TOTAL or animatedTilesPerScreen(i, 0) <> currentScreen Then Exit for

                    #ifdef ANIMATED_ALL_HIDDEN    
                        Dim tile As Ubyte = animatedTilesPerScreen(i, 1)

                        tileMustHide = not tile band 1
                        if animatedFrame then
                            tileMustHide = tile band 1
                        end if
                        
                        if tileMustHide then
                            #ifdef SCREEN_ATTRIBUTES
                                #ifdef SCREEN_TILE_ENABLED
                                    #ifdef SCREEN_BACKGROUND_ENABLED
                                        SetTileAnimated(currentTileBackground, currentScreenBackground, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                    #else
                                        SetTileAnimated(currentTileBackground, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                    #endif
                                #else
                                    #ifdef SCREEN_BACKGROUND_ENABLED
                                        SetTileAnimated(0, currentScreenBackground, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                    #else
                                        SetTileAnimated(0, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                    #endif
                                #endif
                            #else
                                SetTileAnimated(0, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                            #endif
                        else
                            SetTileAnimated(tile, tileAttrWithBackground(tile), animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                        end if
                    #else
                        Dim tile As Ubyte = animatedTilesPerScreen(i, 1) + animatedFrame
                        #ifdef ANIMATED_SOLID_HIDDEN
                            tileMustHide = 0
                            if tile < ENEMY_DOOR_TILE then
                                tile = tile - animatedFrame

                                if animatedFrame then
                                    tileMustHide = tile band 1
                                else
                                    tileMustHide = not tile band 1
                                end if
                            end if

                            if tileMustHide then
                                #ifdef SCREEN_ATTRIBUTES
                                    #ifdef SCREEN_TILE_ENABLED
                                        #ifdef SCREEN_BACKGROUND_ENABLED
                                            SetTileAnimated(currentTileBackground, currentScreenBackground, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                        #else
                                            SetTileAnimated(currentTileBackground, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                        #endif
                                    #else
                                        #ifdef SCREEN_BACKGROUND_ENABLED
                                            SetTileAnimated(0, currentScreenBackground, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                        #else
                                            SetTileAnimated(0, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                        #endif
                                    #endif
                                #else
                                    SetTileAnimated(0, BACKGROUND_ATTRIBUTE, animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                                #endif
                            else
                                SetTileAnimated(tile, tileAttrWithBackground(tile), animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                            end if
                        #else
                            SetTileAnimated(tile, tileAttrWithBackground(tile), animatedTilesPerScreen(i, 2), animatedTilesPerScreen(i, 3))
                        #endif
                    #endif
                Next i
            End If
        #endif

        #ifdef DEMO_MODE_ENABLED
            if not demoActive then protaMovement()
        #else
            protaMovement()
        #endif
        
        #ifdef IDLE_ENABLED
            If protaLoopCounter >= IDLE_TIME Then
                protaTile = PROTA_TILE_IDLE
                If enemiesFrame > 4 Then protaTile = protaTile + 1
            End If
        #endif

        #ifdef MESSAGES_ENABLED
            ' checkMessageForDelete()
            if messageLoopCounter Then
                messageLoopCounter = messageLoopCounter - HALF_LOOP
                If not messageLoopCounter Then
                    PRINT AT HUD_MESSAGE_Y, HUD_MESSAGE_X; TEXT_EMPTY_STRING
                End If
            End if
        #endif

        If moveScreen Then
            moveToScreen(moveScreen)
        else
            ' #ifdef ENERGY_ENABLED
            '     if currentEnergy then moveEnemies()
            ' #else
            '     moveEnemies()
            ' #endif
            moveEnemies()

            #ifdef CROSSHAIR_ENABLED
                ' mirilla: el disparo solo dura la vuelta en la que se hace
                bulletPositionX = 0
                if crosshairTimer then crosshairTimer = crosshairTimer - HALF_LOOP
            #else
            #ifdef SWORD_ONLY
                ' solo espada: el golpe no se mueve, solo dura (sin compilar el movimiento de la bala)
                if swordTimer then
                    swordTimer = swordTimer - HALF_LOOP
                    if not swordTimer then resetBullet()
                end if
            #else
                #ifdef SHOOTING_ENABLED
                    moveBullet()
                #endif
            #endif
            #endif
        End If
        
        If currentLife = 0 and not invincible Then
            #include "functionsBas/gameOver.bas"
        end if
        
        #ifdef CHANGER_ENABLED
            if changerHeld then changerHeld = changerHeld - 1
        #endif

        #ifdef AMMO_MAGAZINE
            ' cargador (ammoMagazine): se llena, vacio o a medias, al pasar AMMO_RELOAD_FRAMES sin disparar
            ' (FRAMES: 50 por segundo). Con balas aun, no cuenta mientras dura el disparo
            if currentAmmo <> INITIAL_AMMO then
                #ifdef CROSSHAIR_ENABLED
                if currentAmmo and crosshairTimer then
                #else
                if currentAmmo and bulletPositionX then
                #endif
                    ammoReloadStart = PEEK(Uinteger, 23672)
                elseif PEEK(Uinteger, 23672) - ammoReloadStart >= AMMO_RELOAD_FRAMES then
                    currentAmmo = INITIAL_AMMO
                    printHud()
                end if
            end if
        #endif

        If invincible Then
            invincible = invincible - HALF_LOOP
            
            #ifdef BORDER_DAMAGE_COLOR
            if invincible < (INVINCIBLE_FRAMES - 5) Then NextBorder(BORDER_VALUE)
            #endif

            if not currentLife Then 
                protaTile = PROTA_TILE_DEATH
            #ifdef LIVES_MODE_GRAVEYARD
            Else
                #ifdef ENERGY_ENABLED
                if not currentEnergy then
                    protaTile = PROTA_TILE_DEATH
                #endif
                    if Not invincible Then
                        jumpCurrentKey = jumpStopValue

                        #ifdef ENERGY_ENABLED
                        currentEnergy = INITIAL_ENERGY
                        #endif
                        updateProtaData(protaYRespawn, protaXRespawn, 1, protaDirection)

                        #ifndef ARCADE_MODE
                            #ifdef CHECKPOINTS_ENABLED
                                currentScreen = protaScreenRespawn
                            #endif
                        #endif

                        #ifdef LEVEL_RESTART_ON_DEATH
                            #include "functionsBas/levelRestart.bas"
                            swapScreen(1)
                        #else
                            #ifdef BREAKABLE_INDIVIDUAL
                                ' rompibles de uno en uno sin reinicio: la pantalla sigue como estaba (rompibles
                                ' rotos, items y enemigos); solo se actualiza el HUD (sin color de muerte que deshacer)
                                printHud()
                            #else
                                swapScreen(1)
                            #endif
                        #endif
                    else
                        protaTile = PROTA_TILE_DEATH 
                    End if
                #ifdef ENERGY_ENABLED
                    End if
                #endif
            #endif
            End if
        End If
        
        #ifdef SOUND_JUMP_ENABLED
            #ifdef DEMO_MODE_ENABLED
            if not demoActive then
            #endif
                ' solo sin musica, como los pasos (salvo soundWithMusic)
                #ifdef SOUND_FX_MUSIC_CHECK
                if not landed and not screenIsTerrain and not musicIsPlaying() and HALF_LOOP then
                #else
                if not landed and not screenIsTerrain and HALF_LOOP then
                #endif
                    ' protaY va de 0 (arriba) a ~44 (abajo): nota de SOUND_JUMP_TONE a SOUND_JUMP_TONE - 22
                    ' (con signo: en el tono grave la nota puede ser negativa)
                    nextSfx(soundJumpAy(protaY >> 2), 17)
                end if
            #ifdef DEMO_MODE_ENABLED
            end if
            #endif
        #endif

        'drawSprites()
        #include "functionsBas/drawSprites.bas"

        #ifdef NEW_BEEPER_PLAYER
            BeepFX_NextNote()
        #endif
    Loop
End Sub

Sub ending()
    loadScreen(ENDING_SCREEN_ADDRESS)

        #ifdef MUSIC_ENABLED
            #ifdef MUSIC_ENDING_ENABLED
                VortexTracker_Play(MUSIC_ENDING_ADDRESS)
            #else
                VortexTracker_Stop()
            #endif
        #endif

    pauseUntilPressEnter()
    showMenu()
End Sub

Sub swapScreen(waitReady as ubyte)
    ' #ifdef HUD2_SCREEN_ENABLED
    '     #ifdef SCREEN_HUD2_ENABLED
    dim mustPrintHud as ubyte = waitReady
    '     #endif
    ' #endif
    dim offsetTmp as uinteger = screensOffsets(currentScreen)
    screenObjectsRow = SCREEN_OBJECTS_DATA_ADDRESS + cast(uinteger, currentScreen) * SCREEN_ROW_SIZE
    #ifdef SCREEN_DARK_ENABLED
        #ifdef GAME_DARKNESS
            screenIsDark = getScreenObject(SCREEN_OBJECT_DARK_INDEX) bOr finalDark
        #else
            screenIsDark = getScreenObject(SCREEN_OBJECT_DARK_INDEX)
        #endif
    #endif

    ' juego de sprites de la pantalla segun spritesAlternativeMode (leer spritesAlt en Basic evita
    ' que el compilador la quite: GuSprites la usa desde asm)
    #ifdef SCREEN_SPRITES_ALTERNATIVE_ENABLED
        dim screenSpritesAlt as ubyte = getScreenAttribute(SCREEN_SPRITES_ALTERNATIVE)
        #ifdef SPRITES_ALT_DARK
            if SCREEN_LOOKS_DARK then screenSpritesAlt = 1
        #endif
        if spritesAlt <> screenSpritesAlt then spritesAlt = screenSpritesAlt
    #else
        #ifdef SPRITES_ALT_DARK
            if spritesAlt <> SCREEN_LOOKS_DARK then spritesAlt = SCREEN_LOOKS_DARK
        #endif
    #endif
    #ifdef ARCADE_MODE
        mainCharactersRow = ARCADE_START_POSITIONS_DATA_ADDRESS + cast(uinteger, currentScreen) * 2
    #endif
    
    SetBank(mapsBank)
    dzx0Standard(MAPS_DATA_ADDRESS + offsetTmp, arrayBasePtr(decompressedMap))
    SetBank(gameBank)

    dzx0Standard(ENEMIES_DATA_ADDRESS + enemiesInScreenOffsets(currentScreen), arrayBasePtr(decompressedEnemiesScreen))

    enemiesScreen = enemiesPerScreen(currentScreen)

    #ifdef ENEMIES_ROTATION_ENABLED
        #ifdef ENEMIES_ROTATION_LOOP
            ' copia intacta de la lista detras de los huecos (la primera descompresion la pisa en parte)
            dzx0Standard(ENEMIES_DATA_ADDRESS + enemiesInScreenOffsets(currentScreen), ENEMIES_POOL_ADDRESS)
            for enemyId = 0 to MAX_ENEMIES_PER_SCREEN - 1
                enemiesSlotSource(enemyId) = enemyId
            next enemyId
        #endif
        enemiesPoolCount = enemiesScreen
        if enemiesScreen > MAX_ENEMIES_PER_SCREEN then enemiesScreen = MAX_ENEMIES_PER_SCREEN
        enemiesNext = enemiesScreen
        #ifdef ENEMIES_ROTATION_RANDOM
            #ifdef ENEMIES_ROTATION_ONCE
                enemiesRandom = enemiesScreen
            #endif
        #endif
    #endif

    if screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED then screensStatus(currentScreen) = SCREEN_STATUS_VISITED

    firstTimeEnemiesScreen = 1

    #ifdef SHOOTING_ENABLED
        bulletPositionX = 0
        #ifdef CROSSHAIR_ENABLED
            crosshairX = 255 ' se vuelve a colocar junto al personaje
        #endif
        #ifdef SWORD_ENABLED
            swordTimer = 0
        #endif

        #ifdef PREVENT_JUMP_ON_FIRE
            shootPressed = 0
        #endif
    #endif

    #ifdef AMMO_RELOAD_ON_SCREEN
        ' arcade y levels: cada pantalla empieza con el cargador lleno
        if currentAmmo <> INITIAL_AMMO then
            currentAmmo = INITIAL_AMMO
            mustPrintHud = 1
        end if
    #endif
    
    #ifdef ARCADE_MODE
        ' items de la pantalla: se cuentan en el mapa recien descomprimido (antes se contaban en lo
        ' dibujado, que aun era la pantalla anterior)
        itemsToFind = 0
        currentItems = 0
        for offsetTmp = 0 to SCREEN_LENGTH
            if decompressedMap(offsetTmp) = ITEM_TILE then itemsToFind = itemsToFind + 1
        next offsetTmp
        updateProtaData( getMainCharacter(1), getMainCharacter(0), 1, 1)
        
        #ifdef LIVES_MODE_ENABLED
            protaXRespawn = getMainCharacter(0)
            protaYRespawn = getMainCharacter(1)
        #endif
    #endif

    #ifdef IN_GAME_TEXT_ENABLED
        'esto es para agilizar la busqueda de textos
        for texto=0 to AVAILABLE_ADVENTURES
            if textsCoord(texto, 0) = currentScreen Then 
                currentScreenFirstText = texto
                Exit for
            end if
        next texto
    #endif

    #ifdef SCREEN_ATTRIBUTES
        #ifdef SCREEN_BACKGROUND_ENABLED
            currentScreenBackground = getScreenAttribute(SCREEN_BACKGROUND)
        ' #else
        '     currentScreenBackground = BACKGROUND_ATTRIBUTE
        #endif

        #ifdef SCREEN_TILE_ENABLED
            currentTileBackground = getScreenAttribute(SCREEN_TILE)
        ' #else
        '     currentTileBackground = 0
        #endif
        
        #ifdef SCREEN_TELEPORTTO_ENABLED
            currentTeleportTo = getScreenAttribute(SCREEN_TELEPORTTO)
        #endif

        #ifdef SCREEN_CENITAL_ENABLED
            screenIsTerrain = getScreenAttribute(SCREEN_CENITAL)
        #endif

        #ifdef HUD2_SCREEN_ENABLED
            #ifdef SCREEN_HUD2_ENABLED
                screenHud = getScreenAttribute(SCREEN_HUD2)
            #endif
        #endif

        #ifdef SCREEN_PASSWORD_ENABLED
            currentScreenPass(0) = getScreenAttribute(SCREEN_PASS1)
            currentScreenPass(1) = getScreenAttribute(SCREEN_PASS2)
            currentScreenPass(2) = getScreenAttribute(SCREEN_PASS3)
            currentScreenPass(3) = getScreenAttribute(SCREEN_PASS4)
        #endif

            #ifdef MUSIC_ENABLED
                #ifdef SCREEN_MUSIC_ENABLED
                    dim newScreenMusic as ubyte = getScreenAttribute(SCREEN_MUSIC)

                    #ifdef DEMO_MODE_ENABLED
                    if demoActive then newScreenMusic = 0
                    #endif
                    if newScreenMusic <> 0 and newScreenMusic <> musicPlayed Then
                        musicPlayed = newScreenMusic
                        
                        #ifdef NO_MUSIC_SELECTED
                            if newScreenMusic = 10 Then VortexTracker_Stop()
                        #endif
                        
                        #ifdef MUSIC_1_SELECTED
                            if newScreenMusic = 1 Then VortexTracker_Play(MUSIC_ADDRESS)
                        #endif
                        #ifdef MUSIC_2_SELECTED
                            #ifdef MUSIC_2_ENABLED
                                if newScreenMusic = 2 Then VortexTracker_Play(MUSIC_2_ADDRESS)
                            #endif
                        #endif
                        #ifdef MUSIC_3_SELECTED
                            #ifdef MUSIC_3_ENABLED
                                if newScreenMusic = 3 Then VortexTracker_Play(MUSIC_3_ADDRESS)
                            #endif
                        #endif
                        #ifdef MUSIC_4_SELECTED
                            #ifdef MUSIC_TITLE_ENABLED
                                if newScreenMusic = 4 Then VortexTracker_Play(MUSIC_TITLE_ADDRESS)
                            #endif
                        #endif
                        #ifdef MUSIC_5_SELECTED
                            #ifdef MUSIC_ENDING_ENABLED
                                if newScreenMusic = 5 Then VortexTracker_Play(MUSIC_ENDING_ADDRESS)
                            #endif
                        #endif
                        #ifdef MUSIC_6_SELECTED
                            #ifdef MUSIC_GAMEOVER_ENABLED
                                if newScreenMusic = 6 Then VortexTracker_Play(MUSIC_GAMEOVER_ADDRESS)
                            #endif
                        #endif
                    End if
                #endif
            #endif
    #endif

    #ifdef PLAYER_READY_CONFIRMATION
        if waitReady Then
            ' mustPrintHud = 1
            #ifdef HUD2_SCREEN_ENABLED
                #ifdef SCREEN_HUD2_ENABLED
                    loadHUDScreen()
                #Else
                    loadScreen(HUD_SCREEN_ADDRESS)
                #EndIf
            #Else
                loadScreen(HUD_SCREEN_ADDRESS)
            #endif
        #ifdef HUD2_SCREEN_ENABLED
            #ifdef SCREEN_HUD2_ENABLED
            elseif currentHud <> screenHud then
                loadHUDScreen()
                mustPrintHud = 1
            #endif
        #endif
        end if
    #else
        #ifdef HUD2_SCREEN_ENABLED
            #ifdef SCREEN_HUD2_ENABLED
            if currentHud <> screenHud then 
                loadHUDScreen()
                mustPrintHud = 1
            end if
            #endif
        #endif
    #endif

    if mustPrintHud then 
        #ifdef HISCORE_ENABLED
            Print AT HUD_HISCORE_Y, HUD_HISCORE_X; TEXT_HI_SCORE_ZERO
            Print AT HUD_SCORE_Y, HUD_SCORE_X; TEXT_HI_SCORE_ZERO
        #endif
        
        printHud()
    end if

    #ifdef SCREEN_BOSSENERGY_ENABLED
        bossTotalEnergy = getScreenAttribute(SCREEN_BOSSENERGY)
        bossCurEnergy = bossTotalEnergy

        #ifdef HUD_SHOW_BOSS_MESSAGE
            if bossTotalEnergy > 0 then
                if screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED then
                    killBossScreenEnemies()
                Else
                    printMessage(MSG_BOSS, HUD_MESSAGE_BAD_ATTR)
                    #ifdef BOSS_MUSIC
                        ' jefe vivo: musica 3 (al morir el jefe se para)
                        #ifdef DEMO_MODE_ENABLED
                        if not demoActive then
                        #endif
                            VortexTracker_Play(MUSIC_3_ADDRESS)
                            musicPlayed = 3
                        #ifdef DEMO_MODE_ENABLED
                        end if
                        #endif
                    #endif
                end if
            end if
        #else
            if bossTotalEnergy > 0 and screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED then
                killBossScreenEnemies()
            end if
            #ifdef BOSS_MUSIC
                ' jefe vivo: musica 3 (al morir el jefe se para)
                if bossTotalEnergy > 0 and screensStatus(currentScreen) <> SCREEN_STATUS_COMPLETED then
                    #ifdef DEMO_MODE_ENABLED
                    if not demoActive then
                    #endif
                        VortexTracker_Play(MUSIC_3_ADDRESS)
                        musicPlayed = 3
                    #ifdef DEMO_MODE_ENABLED
                    end if
                    #endif
                end if
            #endif
        #endif
    #endif
    
    #ifdef PLAYER_READY_CONFIRMATION
        #ifdef DEMO_MODE_ENABLED
        if waitReady and not demoActive then
        #else
        if waitReady then 
        #endif
            #ifdef PERMANENT_MOVEMENT_ENABLED
                verticalAxisKeyPressed = 0
                horizontalAxisKeyPressed = 1
            #endif

            #ifdef ADVENTURE_TEXTS_CONFIRM_FIRE
                pauseUntilPressFire()
            #else
                pauseUntilPressEnter()
            #endif
        end if
    #else
        #ifdef PERMANENT_MOVEMENT_ENABLED
            if waitReady then 
                verticalAxisKeyPressed = 0
                horizontalAxisKeyPressed = 1
            end if
        #endif
    #endif

    'printHud()

    ' Next: sin sprites por software no hay listas de GuSprites que limpiar; mapDraw repinta todo
    mapDraw(0)

    #ifdef SCREEN_TITLES_ENABLED
        printScreenTitle()
    #endif
End Sub