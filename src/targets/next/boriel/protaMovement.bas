' Function canMoveLeft() As Ubyte
'     Return Not CheckCollision(protaX - 1, protaY)
' End Function

' Function canMoveRight() As Ubyte
'     Return Not CheckCollision(protaX + 1, protaY)
' End Function

' Siguiente frame de una animacion de 4 que empieza en firstTile (si no estaba en ella, el primero)
Function nextVerticalProtaTile(firstTile as ubyte) as ubyte
    Dim f As Ubyte = protaTile - firstTile ' ubyte: si protaTile < firstTile da la vuelta (> 2)
    If f > 2 Then Return firstTile
    Return protaTile + 1
End Function

Function canMoveUp() As Ubyte
    #ifdef ARCADE_MODE
        If protaY <= PLAYER_BOUNDS_TOP Then
            protaY = PLAYER_BOUNDS_BOTTOM
            Return 1
        End If
    #endif
    ' #ifdef KEYS_ENABLED
    '     If CheckDoor(protaX, protaY - 1) Then
    '         Return 0
    '     End If
    ' #endif
    Return Not CheckCollision(protaX, protaY - 1)
End Function

#ifdef SIDE_VIEW
    Function checkIsLadder(y as Ubyte, anim as Ubyte) as ubyte
        ' pies del sprite: borde izquierdo, centro y borde derecho (unidades 0, 4 y 7): todas las celdas que pisa
        for i=0 to 8 step 4
            dim tile as ubyte = CheckStaticPlatform(protaX + i - (i >> 3), y)
            #ifdef SCREEN_CENITAL_ENABLED
                if screenIsTerrain then tile = 255
            #endif
            if tile Then
                if tile > STEPS_TILE_END Then
                    ' if anim then protaDirection = 2
                    #ifdef SCREEN_CENITAL_ENABLED
                        if anim = 2 and screenIsTerrain Then
                            if not horizontalAxisKeyPressed then
                                protaDirection = 2
                                protaTile = nextVerticalProtaTile(PROTA_TILE_DOWN)
                            end if
                            return 1
                        end if
                    #endif
                    
                    if anim then
                        if not horizontalAxisKeyPressed then
                            protaDirection = 2
                            protaTile = nextVerticalProtaTile(PROTA_TILE_UP)
                        end if
                    End If
                end if
                return 2
            End if
        next i
        
        return 0
    end function
#endif

Function canMoveDown() As Ubyte
    #ifdef ARCADE_MODE
        If protaY > MAX_SCREEN_BOTTOM Then
            protaY = PLAYER_BOUNDS_TOP
            Return 1
        End If
    #endif
    
    #ifdef SIDE_VIEW
        If checkIsLadder(protaY + 8, 0) then Return 0

        'if protaY bAnd 1 then protaY = protaY - 1

        If CheckCollision(protaX, protaY + 2) Then 
            If not CheckCollision(protaX, protaY) Then Return 0
        end if
        
        #ifdef ENEMIES_PLATFORM_ENABLED
            If checkPlatformByXY() Then Return 0
        #endif
    #else
        If CheckCollision(protaX, protaY + 1) Then Return 0
    #endif
    Return 1
End Function

Function getNextFrameRunning() As Ubyte
    ' derecha: frames 0-3, izquierda: frames 4-7 (protaTile = protaFrame + 1)
    #ifdef SIDE_VIEW
        If protaDirection = 1 Then
            Return (protaFrame + 1) bAnd 3
        Elseif protaDirection = 0 Then
            Return PROTA_FRAME_LEFT + ((protaFrame + 1) bAnd 3)
        End If
    #Else
        If protaDirection = 1 Then
            Return (protaFrame + 1) bAnd 3
        Elseif protaDirection = 0 Then
            Return PROTA_FRAME_LEFT + ((protaFrame + 1) bAnd 3)
        Elseif protaDirection = 8 Then
            Return PROTA_FRAME_UP + ((protaFrame + 1) bAnd 3)
        Else ' down
            Return PROTA_FRAME_DOWN + ((protaFrame + 1) bAnd 3)
        End If
    #endif
End Function

Sub shoot()
    #ifdef WEAPON_ENABLED
        ' sin el item weapon no se puede disparar ni atacar (se pierde al morir)
        if not hasWeapon then return
    #endif

    ' la bala (o el golpe de espada) sigue en pantalla
    If bulletPositionX Then Return

    #ifdef SWORD_COMBINED
        ' proyectil + espada: con municion se dispara (y gasta); sin ella, espada (no gasta)
        dim isSword as ubyte = 0
        If currentAmmo Then
            currentAmmo = currentAmmo - 1
            #ifdef AMMO_MAGAZINE
                ammoReloadStart = PEEK(Uinteger, 23672) ' la recarga cuenta desde el ultimo disparo
            #endif
            printHud()
        Else
            isSword = 1
        End If
    #else
        ' un arma (bala, boomerang o espada): cada disparo o golpe gasta municion (ammo = -1: infinita)
        #ifdef AMMO_ENABLED
            If not currentAmmo Then Return
            currentAmmo = currentAmmo - 1
            #ifdef AMMO_MAGAZINE
                ammoReloadStart = PEEK(Uinteger, 23672) ' la recarga cuenta desde el ultimo disparo
            #endif
            printHud()
        #endif
    #endif

    #ifdef IDLE_ENABLED
        protaLoopCounter = 0 ' que se vea el frame de disparo antes de volver al idle
    #endif
    
    bulletDirection = -1
    bulletDirectionVertical = 0
    bulletPositionY = protaY + 2

    #ifndef SHOOTING_HORIZONTAL_ONLY
    if not horizontalAxisKeyPressed or verticalAxisKeyPressed then
        bulletPositionX = protaX + 2

        if protaDirection = 8 or verticalAxisKeyPressed = 1 Then
            #ifdef OVERHEAD_VIEW
            #ifdef IDLE_ENABLED
                protaTile = PROTA_TILE_SHOOT_UP
            #endif
            #endif
            bulletDirectionVertical = BULLET_DIRECTION_UP

            #ifndef BULLET_ANIMATION
                currentBulletSpriteId = BULLET_SPRITE_UP_ID
            #endif

            bulletPositionY = protaY

            #ifndef BULLET_DISTANCE_FULL
                bulletEndPositionY = protaY - BULLET_DISTANCE
                If bulletEndPositionY < PLAYER_BOUNDS_TOP Then
                    bulletEndPositionY = PLAYER_BOUNDS_TOP
                End If
            #Else
                bulletEndPositionY = PLAYER_BOUNDS_TOP
            #EndIf
        elseif protaDirection = 2 or verticalAxisKeyPressed = -1 then
            #ifdef OVERHEAD_VIEW
            #ifdef IDLE_ENABLED
                protaTile = PROTA_TILE_SHOOT_DOWN
            #endif
            #endif

            bulletDirectionVertical = BULLET_DIRECTION_DOWN

            #ifndef BULLET_ANIMATION
                currentBulletSpriteId = BULLET_SPRITE_DOWN_ID
            #endif
            
            bulletPositionY = protaY + 4

            #ifndef BULLET_DISTANCE_FULL
                bulletEndPositionY = protaY + BULLET_DISTANCE
                If bulletEndPositionY > PLAYER_BOUNDS_BOTTOM Then
                    bulletEndPositionY = PLAYER_BOUNDS_BOTTOM
                End If
            #Else
                bulletEndPositionY = PLAYER_BOUNDS_BOTTOM
            #EndIf
        end if

    end if
    #endif

    ' solo horizontal (vista side): siempre hacia donde mira el personaje
    #ifndef SHOOTING_HORIZONTAL_ONLY
    if not verticalAxisKeyPressed or horizontalAxisKeyPressed then
    #endif
        If protaDirection = 1 or horizontalAxisKeyPressed = 1 Then
            #ifdef IDLE_ENABLED
                protaTile = PROTA_TILE_SHOOT_RIGHT

                #ifndef OVERHEAD_VIEW
                    protaDirection = 1
                #endif
            #endif
            
            bulletDirection = BULLET_DIRECTION_RIGHT
            
            #ifndef BULLET_ANIMATION
                currentBulletSpriteId = BULLET_SPRITE_RIGHT_ID
            #endif
            bulletPositionX = protaX + 4
            
            #ifndef BULLET_DISTANCE_FULL
                bulletEndPositionX = protaX + BULLET_DISTANCE
                If bulletEndPositionX > PLAYER_BOUNDS_RIGHT Then
                    bulletEndPositionX = PLAYER_BOUNDS_RIGHT
                End If
            #Else
                bulletEndPositionX = PLAYER_BOUNDS_RIGHT
            #EndIf
        Elseif protaDirection = 0 or horizontalAxisKeyPressed = -1 then
            #ifdef IDLE_ENABLED
                protaTile = PROTA_TILE_SHOOT_LEFT
                #ifndef OVERHEAD_VIEW
                    protaDirection = 0
                #endif
            #endif
            
            bulletDirection = BULLET_DIRECTION_LEFT

            #ifndef BULLET_ANIMATION
                currentBulletSpriteId = BULLET_SPRITE_LEFT_ID
            #endif
            bulletPositionX = protaX
            
            #ifndef BULLET_DISTANCE_FULL
                bulletEndPositionX = protaX - BULLET_DISTANCE
                If bulletEndPositionX < (PLAYER_BOUNDS_LEFT+4) Then
                    bulletEndPositionX = PLAYER_BOUNDS_LEFT+4
                End If
            #Else
                bulletEndPositionX = PLAYER_BOUNDS_LEFT+4
            #EndIf
        End If
    #ifndef SHOOTING_HORIZONTAL_ONLY
    end if
    #endif

    #ifdef SWORD_ENABLED
        ' espada (sola, o sin municion en los combinados): la bala preparada se convierte en el golpe
        #ifdef SWORD_COMBINED
            if isSword then
                #include "functionsBas/swordAttack.bas"
            end if
        #else
            #include "functionsBas/swordAttack.bas"
        #endif
    #endif

    BeepFX_Play(2)
End Sub

#ifdef SOUND_FX_MUSIC_CHECK
' los sonidos del beeper (pasos y salto) no suenan con la musica, salvo con soundWithMusic:
' suenan si se ha quitado en el menu o la pantalla no tiene musica
Function musicIsPlaying() as ubyte
    #ifdef MUSIC_TOGGLE_ENABLED
        if not isMusicEnabled then return 0
    #endif
    #ifdef NO_MUSIC_SELECTED
        if musicPlayed >= 10 then return 0
    #endif
    return 1
End Function
#endif

#ifdef SOUND_STEPS_ENABLED
' sonido de pasos (soundSteps): dos sonidos alternos al andar o subir escaleras
Sub playStepSound()
    if not HALF_LOOP then return   ' Next: un paso de cada dos (el doble de vueltas)
    #ifdef SOUND_FX_MUSIC_CHECK
        if musicIsPlaying() then return
    #endif
    ' vista lateral: solo en el suelo (o en pantalla cenital); en overhead siempre
    #ifdef SIDE_VIEW
        #ifdef SCREEN_CENITAL_ENABLED
            if not (landed or screenIsTerrain) then return
        #else
            if not landed then return
        #endif
    #endif
    If enemiesFrame band 2 Then
        nextSfx(SOUND_STEPS_AY_ALT, 9)
    Else
        nextSfx(SOUND_STEPS_AY, 9)
    End If
end sub
#endif

Sub leftKey(animate as ubyte)
    #ifndef PERMANENT_MOVEMENT_ENABLED
        horizontalAxisKeyPressed = -1
    #endif

    if animate then
        if protaDirection <> 0 Then
            protaFrame = PROTA_FRAME_LEFT
        End If

        protaTile = protaFrame + 1 
        protaDirection = 0
    end if
    
    If protaX <= PLAYER_BOUNDS_LEFT Then
        #ifdef SCREEN_WRAP_X
            protaX = MAX_SCREEN_RIGHT
            Return
        #Else
            moveScreen = 4
        #endif
    Else
        #ifdef GLUE_SLOW_DOWN
            if isOnGlue and (enemiesFrame band 1) then return
        #endif

        #ifdef SIDE_VIEW
            #ifdef STEPS_TILE_ENABLED
                if isInStep(protaX) then 
                    protaY = protaY - 1
                elseIf not screenIsTerrain and landed and (protaY bAND 3) Then 'corregir vista cenital
                    protaY = protaY + 1
                End If
            #endif
        #endif
        
        if Not CheckCollision(protaX - 1, protaY) then
            #ifdef SOUND_STEPS_ENABLED
                playStepSound()
            #endif
            protaX = protaX - 1
        #ifdef PERMANENT_MOVEMENT_BOUNCE
        Else
            horizontalAxisKeyPressed = 1
        #else
            #ifdef PERMANENT_MOVEMENT_ENABLED
            Else
                horizontalAxisKeyPressed = 0
            #endif
        #endif
        end if
    End If
End Sub

Sub rightKey(animate as ubyte)
    #ifndef PERMANENT_MOVEMENT_ENABLED
        horizontalAxisKeyPressed = 1
    #endif

    ' If animate and protaDirection <> 1 Then
    '     protaFrame = PROTA_FRAME_RIGHT
    ' End If

    if animate then
        if protaDirection <> 1 Then
            protaFrame = PROTA_FRAME_RIGHT
        End If

        protaTile = protaFrame + 1 
        protaDirection = 1
    end if

    If protaX >= PLAYER_BOUNDS_RIGHT Then
        #ifdef SCREEN_WRAP_X
            protaX = MAX_SCREEN_LEFT
            Return
        #Else
            moveScreen = 6
        #endif
    Else
        #ifdef GLUE_SLOW_DOWN
            if isOnGlue and (enemiesFrame band 1) then return
        #endif    

            
        #ifdef SIDE_VIEW
            #ifdef STEPS_TILE_ENABLED
                if isInStep(protaX+7) then 
                    protaY = protaY - 1
                elseIf not screenIsTerrain and landed and (protaY bAND 3) Then 
                    protaY = protaY + 1
                End If
            #endif
        #endif
        
        if Not CheckCollision(protaX + 1, protaY) then 
            #ifdef SOUND_STEPS_ENABLED
                playStepSound()
            #endif
            protaX = protaX + 1
        #ifdef PERMANENT_MOVEMENT_BOUNCE
        Else
            horizontalAxisKeyPressed = -1
        #else
            #ifdef PERMANENT_MOVEMENT_ENABLED
            Else
                horizontalAxisKeyPressed = 0
            #endif
        #endif
        end if
    End If
End Sub

#ifdef SIDE_VIEW
function goUp(isPureUp as ubyte) as ubyte
    verticalAxisKeyPressed = isPureUp

    If checkIsLadder(protaY + 6, 1) Then

        if not horizontalAxisKeyPressed then protaDirection = 8
        checkProtaTop()

        if Not CheckCollision(protaX, protaY - 1) Then
            protaY = protaY - 1
            #ifdef SOUND_STEPS_ENABLED
                playStepSound()
            #endif
        
            return 1
        End If
    End If

    return 0
end function
#endif

Sub upKey()
    #ifdef OVERHEAD_VIEW
        #ifndef PERMANENT_MOVEMENT_ENABLED
            verticalAxisKeyPressed = 1
        #endif

        If canMoveUp() Then
            protaY = protaY - 1
            #ifdef SOUND_STEPS_ENABLED
                playStepSound()
            #endif

            if not horizontalAxisKeyPressed then
                protaDirection = 8
                protaTile = nextVerticalProtaTile(PROTA_TILE_UP)
            end if
            
            checkProtaTop()
        #ifdef PERMANENT_MOVEMENT_ENABLED
        Else
            verticalAxisKeyPressed = 0
        #endif
        End If
    #else
        #ifndef CONSOLE_MODE
            verticalAxisKeyPressed = 1
        #endif

        #ifdef CONSOLE_MODE
            if not goUp(0) then jump()
        #else
            If checkIsLadder(protaY + 6, 1) Then
                if not horizontalAxisKeyPressed then protaDirection = 8
                checkProtaTop()

                if Not CheckCollision(protaX, protaY - 1) Then
                    protaY = protaY - 1
                    #ifdef SOUND_STEPS_ENABLED
                        playStepSound()
                    #endif

                End If
            Else
                #ifdef PREVENT_JUMP_ON_FIRE
                    if shootPressed then return
                #endif

                jump()
            End If
        #endif
    #endif
End Sub

Sub downKey()
    #ifdef OVERHEAD_VIEW
        #ifndef PERMANENT_MOVEMENT_ENABLED
            verticalAxisKeyPressed = -1
        #endif

        If canMoveDown() Then
            If protaY < MAX_SCREEN_BOTTOM Then
                protaY = protaY + 1
                #ifdef SOUND_STEPS_ENABLED
                    playStepSound()
                #endif

                if not horizontalAxisKeyPressed then
                    protaDirection = 2
                    protaTile = nextVerticalProtaTile(PROTA_TILE_DOWN)
                end if
            #ifdef LEVELS_COLUMNS
                Elseif currentScreen < LAST_ROW_SCREEN then
                    moveScreen = 2
            #endif
            #ifndef LEVELS_MODE
                #ifndef ARCADE_MODE
                    Else
                        moveScreen = 2
                #endif
            #endif
            End If
        #ifdef PERMANENT_MOVEMENT_ENABLED
        Else
            verticalAxisKeyPressed = 0
        #endif
        End If
    #Else
        verticalAxisKeyPressed = -1
    
        #ifdef JUMP_CANCEL
            jumpCurrentKey = jumpStopValue
        #endif

        if not screenIsTerrain and protaY bAnd 1 then protaY = protaY + 1

        ' escalera: 2 unidades; pantalla cenital: 1. La colision se mira a la distancia del paso
        dim downStep as ubyte = checkIsLadder(protaY + 8, 2)
        If downStep and not CheckCollision(protaX, protaY + downStep) Then
            protaY = protaY + downStep
            #ifdef SOUND_STEPS_ENABLED
                playStepSound()
            #endif
        end if
    #endif
End Sub

#ifdef IN_GAME_TEXT_ENABLED
    Sub muestraDialogo(textId as ubyte, tile as ubyte)
        #ifdef FULLSCREEN_TEXTS
            #ifdef ADVENTURETEXTS_SCREEN_ENABLED
            '     FillWithTile(currentTileBackground, screenWidth, screenHeight, currentScreenBackground, SKIP_WIDTH_SIZE, SKIP_HEIGHT_SIZE)
                loadScreen(ADVENTURETEXTS_SCREEN_ADDRESS)
            #else
                'FillWithTile(0, screenWidth, screenHeight, BACKGROUND_ATTRIBUTE, SKIP_WIDTH_SIZE, SKIP_HEIGHT_SIZE)
                CleanWithTile(0, BACKGROUND_ATTRIBUTE)
            #endif
            
            SetTile(tile, attrSet(tile), 16, 4)
        #else
            #ifdef MAP_COLOR_TEXT_ENABLED
                mapColor(MAP_COLOR_TEXT_COLOR)
                SetTile(tile, attrSet(tile), 16, 4)
            #EndIf
        #EndIf

        for fila=0 to ((TEXTS_SIZE / 15 ) - 1)
            SetBank(textsBank)
            for letra=0 to 14
                #ifndef FULLSCREEN_TEXTS
                    if fila = 0 Then Print AT 5, 9 + letra; " "
                #endif

                #ifdef ADVENTURE_TEXTS_SOUND
                    dim nextChar as ubyte = textToDisplay(textId, (fila*15)+letra)

                    if nextChar <> 32 then nextSfx(263, 13)

                    #ifdef CUSTOM_FONT_ENABLED
                        SetBank(gameBank)
                        Print AT 6+fila, 9 + letra; Chr$(nextChar)
                        SetBank(textsBank)
                    #else
                        Print AT 6+fila, 9 + letra; Chr$(nextChar)
                    #endif
                #Else
                    #ifdef CUSTOM_FONT_ENABLED
                        dim nextChar as ubyte = textToDisplay(textId, (fila*15)+letra)

                        SetBank(gameBank)
                        Print AT 6+fila, 9 + letra; Chr$(nextChar)
                        SetBank(textsBank)
                    #else
                        Print AT 6+fila, 9 + letra; Chr$(textToDisplay(textId, (fila*15)+letra))
                    #endif
                #endif
            Next letra
            SetBank(gameBank)
            #ifndef FULLSCREEN_TEXTS
                #ifndef MAP_COLOR_TEXT_ENABLED
                    SetTile(tile, attrSet(tile), 16, 5)
                #endif
            #endif
        Next fila

        #ifdef ADVENTURE_TEXTS_CONFIRM_FIRE
            pauseUntilPressFire()
        #else
            pauseUntilPressEnter()
        #endif
    
        #ifdef FULLSCREEN_TEXTS
            #ifdef ADVENTURETEXTS_SCREEN_ENABLED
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
                '     Print AT 22, 13; TEXT_HI_SCORE_ZERO
                '     Print AT 23, 13; TEXT_HI_SCORE_ZERO
                ' #endif

                ' printHud()
            #endif
        #endif
        mapDraw(1)
    end sub
    
    Function validaTexto(validateTile as ubyte) as ubyte
        dim someTextFound as ubyte = 0
        #ifdef CROSSHAIR_PICKUP
            ' item cogido con la mirilla: su texto se busca en la celda del item, no junto al personaje
            dim textX as ubyte = protaX
            dim textY as ubyte = protaY
            if crosshairPicking then
                textX = (c << 2) + 2
                textY = (l << 2) + 2
            end if
        #endif
        #ifdef IS_TEXT_ADVENTURE
            dim adventureStateTmp as ubyte = currentAdventureState
        #EndIf

        for texto=currentScreenFirstText to AVAILABLE_ADVENTURES
            if textsCoord(texto, 0) <> currentScreen Then exit for
            dim cordX as ubyte = textsCoord(texto, 1)
            dim cordY as ubyte = textsCoord(texto, 2)
            
            #ifdef CROSSHAIR_PICKUP
            If (textX-2) <= cordX And (textX+8) >= cordX Then
                If (textY-2) <= cordY And (textY+8) >= cordY Then
            #else
            If (protaX-2) <= cordX And (protaX+8) >= cordX Then
                If (protaY-2) <= cordY And (protaY+8) >= cordY Then
            #endif
                    dim tileText as ubyte = GetTile(cordX>>2, cordY>>2)
                    
                    if tileText Then
                        ' textFound = 1
                        
                        #ifdef IS_TEXT_ADVENTURE
                            Dim textFound as ubyte = 1
        
                            #ifndef ARCADE_MODE
                                #ifndef LEVELS_MODE
                                    dim textState as ubyte = textsCoord(texto, 5)
                                    
                                    if not textState or textState = adventureStateTmp Then
                                        if textState = currentAdventureState and textsCoord(texto, 4) Then
                                            currentAdventureState = currentAdventureState + 1
                                            invincible = 2
                                        elseif validateTile and validateTile <> tileText Then
                                            textFound = 0
                                        end if
                                        
                                        if textFound Then 
                                            muestraDialogo(textsCoord(texto, 3), tileText)
                                            someTextFound = 1
                                        end if
                                    ' else
                                    '     textFound = 0
                                    end if
                                #EndIf
                            #EndIf
                        #Else
                            someTextFound = 1
                            muestraDialogo(textsCoord(texto, 3), tileText)
                        #EndIf
                    end if
                End If
            End if
        Next texto
        
        #ifdef IS_TEXT_ADVENTURE
            #ifndef ARCADE_MODE
                #ifndef LEVELS_MODE
                    ' #ifndef FINAL_ITEM_ENABLED
                    '     #ifndef FINAL_SCREEN_ENABLED
                            If currentAdventureState > MAX_ADVENTURE_STATE Then ending()
                    '     #EndIf
                    ' #EndIf
                #EndIf
            #EndIf
        #EndIf
        
        return someTextFound
    End Function
#endif

Sub fireKey()
    isActionPerformed = 0
    
    #ifdef FIRED_ITEMS_ENABLED
    checkObjectContact(0)
    #endif
    
    #ifdef IN_GAME_TEXT_ENABLED
        if not isActionPerformed then isActionPerformed = validaTexto(0)
    #endif
    
    #ifdef CROSSHAIR_ENABLED
        if isActionPerformed or crosshairTimer then return
        #include "functionsBas/crosshairShoot.bas"
    #else
    #ifdef SHOOTING_ENABLED
        if not isActionPerformed then shoot()
    #endif
    #endif
End Sub

Function checkTileObject(tile As Ubyte, withoutFire as ubyte) As Ubyte
    #ifdef CROSSHAIR_PICKUP
    ' con la mirilla solo se cogen items: el pegamento y los checkpoints son siempre del personaje
    #ifdef CHECKPOINTS_ENABLED
        if crosshairPicking and tile = FLAG_TILE then return 0
    #endif
    if not crosshairPicking then
    #endif
    #ifdef GLUE_TILE_ENABLED
        if IS_GLUE_TERRAIN_TILE(tile) then isOnGlue = 1
    #endif
    #ifdef CROSSHAIR_PICKUP
        #ifdef CROSSHAIR_PICKUP_ONLY
            #ifdef WEAPON_ENABLED
            if hasWeapon then ' sin el arma no se puede disparar: los coge el personaje
            #endif
            #ifdef AMMO_ENABLED
            #ifndef AMMO_MAGAZINE
            if currentAmmo then ' sin municion tampoco
            #endif
            #endif
            #ifdef CHECKPOINTS_ENABLED
                if withoutFire and tile <> FLAG_TILE then return 0
            #else
                if withoutFire then return 0
            #endif
            #ifdef AMMO_ENABLED
            #ifndef AMMO_MAGAZINE
            end if
            #endif
            #endif
            #ifdef WEAPON_ENABLED
            end if
            #endif
        #endif
    end if
    #endif

    if withoutFire then
        If tile = ITEM_TILE Then
            #ifdef SHOULD_PICKUP_ITEMS
                #ifndef ARCADE_MODE
                    ' un item por pantalla: al cogerlo se completa (en arcade, al coger todos: mas abajo)
                    screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                    removeEnemyDoorTiles
                #endif
            #endif

            #ifndef ARCADE_MODE
                clearScreenObject(SCREEN_OBJECT_ITEM_INDEX)
            #endif
            
            #ifdef HISCORE_ENABLED
                score = score + 100
                If score > hiScore Then
                    hiScore = score
                End If
            #endif

            'ITEMS_INCREMENT
            #ifdef ITEMS_COUNTDOWN_ENABLED
                if currentItems > 0 then
                    currentItems = currentItems - 1
                   
                    #ifndef ARCADE_MODE
                        #ifndef LEVELS_MODE
                            #ifdef ITEMS_DARKNESS
                                ' allItemsMode darkness: todos los items no dan la victoria, se apagan todas las pantallas
                                If currentItems = GOAL_ITEMS Then
                                    #include "functionsBas/gameDarkness.bas"
                                End If
                            #endif
                            #ifdef FINAL_ITEM_ENABLED
                                #ifndef FINAL_ITEM_ALWAYS_SHOWN
                                    If currentItems = GOAL_ITEMS Then
                                        #ifdef FINAL_ITEM_SHOW_UNTIL_FINISH
                                            removeTilesFromScreen(FINAL_ITEM_TILE)
                                        #else
                                            mapDraw(1)
                                        #endif
                                    end if
                                #endif
                            #else
                                #ifndef FINAL_SCREEN_ENABLED
                                    #ifndef ITEMS_DARKNESS
                                        If currentItems = GOAL_ITEMS Then
                                            ending()
                                        End If
                                    #endif
                                #endif
                            #endif
                        #endif
                    #endif
                    printHud()
                End If
            #else
                currentItems = currentItems + 1

                #ifndef ARCADE_MODE
                    #ifndef LEVELS_MODE
                        #ifdef ITEMS_DARKNESS
                            ' allItemsMode darkness: todos los items no dan la victoria, se apagan todas las pantallas
                            If currentItems = GOAL_ITEMS Then
                                #include "functionsBas/gameDarkness.bas"
                            End If
                        #endif
                        #ifdef FINAL_ITEM_ENABLED
                            #ifndef FINAL_ITEM_ALWAYS_SHOWN
                                If currentItems = GOAL_ITEMS Then
                                    #ifdef FINAL_ITEM_SHOW_UNTIL_FINISH
                                        removeTilesFromScreen(FINAL_ITEM_TILE)
                                    #else
                                        mapDraw(1)
                                    #endif
                                end if
                            #endif
                        #else
                            #ifndef FINAL_SCREEN_ENABLED
                                #ifndef ITEMS_DARKNESS
                                    If currentItems = GOAL_ITEMS Then
                                        ending()
                                    End If
                                #endif
                            #endif
                        #endif
                    #endif
                #endif

                printHud()
            #endif

            #ifdef ARCADE_MODE
                If currentItems = itemsToFind Then
                    showArcadeKey()
                    #ifdef SHOULD_PICKUP_ITEMS
                        ' todos los items de la pantalla: se completa y se abren las puertas de enemigo
                        screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                        removeEnemyDoorTiles
                    #endif
                End If
            #endif
            
            #ifdef MESSAGES_ENABLED
                #ifdef HUD_SHOW_ALL_ITEMS_MESSAGE
                    ' todos los items cogidos (arcade: los de la pantalla; si no: el objetivo goalItems)
                    #ifdef ARCADE_MODE
                    if currentItems = itemsToFind then
                    #else
                    if currentItems = GOAL_ITEMS then
                    #endif
                        printMessage(MSG_ALL_ITEMS, HUD_MESSAGE_GOOD_ATTR)
                    #ifdef HUD_SHOW_ITEMS_MESSAGE
                    else
                        printMessage(MSG_NEW_ITEM, HUD_MESSAGE_GOOD_ATTR)
                    #endif
                    end if
                #else
                    #ifdef HUD_SHOW_ITEMS_MESSAGE
                        printMessage(MSG_NEW_ITEM, HUD_MESSAGE_GOOD_ATTR)
                    #endif
                #endif
            #endif

            BeepFX_Play(5)
            Return tile
            #ifndef ARCADE_MODE
                #ifdef CHECKPOINTS_ENABLED
                ElseIf tile = FLAG_TILE Then
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_CHECKS_MESSAGE
                            if protaScreenRespawn <> currentScreen Then printMessage(MSG_CHECK_POINT, HUD_MESSAGE_GOOD_ATTR)
                        #endif
                    #endif
                    
                    protaXRespawn = protaX
                    protaYRespawn = protaY - 4
                    protaScreenRespawn = currentScreen
                #endif
            #endif
            #ifdef COINS_ENABLED
            Elseif IS_COIN_TILE(tile) Then
                protaCoins = protaCoins + PROTA_COINS_INCREMENT

                if protaCoins > 999 then protaCoins = 999
                printHud()
                #ifdef MESSAGES_ENABLED
                    #ifdef HUD_SHOW_COINS_MESSAGE
                        printMessage(MSG_COINS, HUD_MESSAGE_GOOD_ATTR)
                    #endif
                #endif
                clearCoinObject
                #ifdef COIN_TILE_RANGE
                    removeTileRangeFromScreen(COIN_TILE, COIN_TILE_END)
                #endif
                BeepFX_Play(3)
                Return tile
            #endif
            #ifdef KEYS_ENABLED
                #ifndef COINS_FOR_KEY_ENABLED
                #ifdef KEY_TILE_RANGE
                Elseif tile >= KEY_TILE and tile <= KEY_TILE_END Then
                #else
                Elseif tile = KEY_TILE Then
                #endif
                    #ifdef ARCADE_MODE
                        ' la llave puede ocupar varios tiles (rango key..key_end) y se revisan los 4 que pisa el
                        ' personaje: solo el primero completa la pantalla
                        if moveScreen then return 0
                        #ifdef FINAL_SCREEN_ENABLED
                        If currentScreen = SCREENS_COUNT or currentScreen = FINAL_SCREEN Then
                        #else
                        If currentScreen = SCREENS_COUNT Then
                        #endif
                            ending()
                        Else
                            #ifdef LEVEL_COMPLETE_MESSAGE
                                #include "functionsBas/levelComplete.bas"
                                #include "functionsBas/levelCompleteEnd.bas"
                            #endif
                            #ifdef LANTERN_ENABLED
                                lanternOn = 0 ' cada pantalla (nivel) empieza sin linterna
                                printHud()
                            #endif
                            moveScreen = 6
                            Return 1
                        End If
                    #endif

                    currentKeys = currentKeys + 1
                    printHud()
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_KEYS_MESSAGE
                            printMessage(MSG_KEY_FOUND, HUD_MESSAGE_GOOD_ATTR)
                        #endif
                    #endif
                    clearKeyObject
                    #ifdef KEY_TILE_RANGE
                        ' todos los tiles del rango son la misma llave: se quitan todos
                        removeTileRangeFromScreen(KEY_TILE, KEY_TILE_END)
                    #endif
                    BeepFX_Play(3)
                    Return tile
                #endif
            #endif
        #ifdef KEYS2_ENABLED
            Elseif IS_KEY2_TILE(tile) Then
                ' llave key2: solo abre puertas door2 (contador propio)
                currentKeys2 = currentKeys2 + 1
                printHud()
                #ifdef MESSAGES_ENABLED
                    #ifdef HUD_SHOW_KEYS_MESSAGE
                        printMessage(MSG_KEY_FOUND, HUD_MESSAGE_GOOD_ATTR)
                    #endif
                #endif
                clearKey2Object
                #ifdef KEY2_TILE_RANGE
                    removeTileRangeFromScreen(KEY2_TILE, KEY2_TILE_END)
                #endif
                BeepFX_Play(3)
                Return tile
        #endif
        #ifdef GLIDER_ENABLED
            #ifndef COINS_FOR_GLIDER_ENABLED
            Elseif IS_GLIDER_TILE(tile) Then
                ' planeador: se coge (con contador, el contador vuelve a llenarse)
                hasGlider = 1
                #ifdef GLIDER_COUNTER
                    gliderFuel = GLIDER_FUEL
                #endif
                clearGliderObject
                #ifdef GLIDER_TILE_RANGE
                    removeTileRangeFromScreen(GLIDER_TILE, GLIDER_TILE_END)
                #endif
                itemPickup()
                Return tile
            #endif
        #endif
        #ifdef LANTERN_ENABLED
            Elseif IS_LANTERN_TILE(tile) Then
                ' linterna: las pantallas oscuras se ven con luz mientras se lleve
                lanternOn = 1
                clearLanternObject
                #ifdef LANTERN_TILE_RANGE
                    removeTileRangeFromScreen(LANTERN_TILE, LANTERN_TILE_END)
                #endif
                #ifdef SCREEN_DARK_ENABLED
                    ' solo si la pantalla actual esta oscura se ve cambiar: repintar
                    if screenIsDark then
                        #ifdef SPRITES_ALT_DARK
                            spritesAlt = SCREEN_LOOKS_DARK
                        #endif
                        mapDraw(0)
                    end if
                #endif
                itemPickup()
                Return tile
        #endif
        #ifdef WEAPON_ENABLED
            #ifndef COINS_FOR_WEAPON_ENABLED
            Elseif IS_WEAPON_TILE(tile) Then
                ' item weapon: permite usar la espada (se pierde al morir)
                hasWeapon = 1
                #ifdef WEAPON_ONCE
                    clearWeaponObject
                #endif
                #ifdef WEAPON_TILE_RANGE
                    removeTileRangeFromScreen(WEAPON_TILE, WEAPON_TILE_END)
                #endif
                itemPickup()
                #ifdef HUD_SHOW_WEAPON_MESSAGE
                    printMessage(MSG_WEAPON, HUD_MESSAGE_GOOD_ATTR)
                #endif
                Return tile
            #endif
        #endif
        #ifdef SHIELD_ENABLED
            #ifndef COINS_FOR_SHIELD_ENABLED
            Elseif IS_SHIELD_TILE(tile) Then
                ' escudo: aspecto del segundo personaje y energia al maximo (si ya lo tenia, lo recarga)
                protaCharacter = 1
                currentEnergy = INITIAL_ENERGY
                clearShieldObject
                #ifdef SHIELD_TILE_RANGE
                    removeTileRangeFromScreen(SHIELD_TILE, SHIELD_TILE_END)
                #endif
                itemPickup()
                #ifdef HUD_SHOW_SHIELD_MESSAGE
                    printMessage(MSG_SHIELD, HUD_MESSAGE_SHIELD_ATTR)
                #endif
                Return tile
            #endif
        #endif
        #ifndef COINS_FOR_LIVES_ENABLED
            Elseif IS_LIFE_TILE(tile) Then
                #ifdef ENERGY_ENABLED
                    if currentEnergy = INITIAL_ENERGY Then
                        currentLife = currentLife + LIFE_AMOUNT
                    else
                        currentEnergy = INITIAL_ENERGY
                    End if
                #else
                    currentLife = currentLife + LIFE_AMOUNT
                #endif
                
                
                #ifdef MESSAGES_ENABLED
                    #ifdef HUD_SHOW_LIVES_MESSAGE
                        printMessage(MSG_LIFE, HUD_MESSAGE_BAD_ATTR)
                    #endif
                #endif
                
                clearLifeObject
                #ifdef LIFE_TILE_RANGE
                    removeTileRangeFromScreen(LIFE_TILE, LIFE_TILE_END)
                #endif
            
                itemPickup()
                Return tile
        #endif
        #ifdef AMMO_ENABLED
            #ifdef AMMO_MAGAZINE
                ' cargador: el item de municion no hace nada
            #else
            #ifndef COINS_FOR_AMMO_ENABLED
                Elseif IS_AMMO_TILE(tile) Then
                    currentAmmo = currentAmmo + AMMO_INCREMENT
                    
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_AMMO_MESSAGE
                            printMessage(MSG_AMMO, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif
                    
                    clearAmmoObject
                    #ifdef AMMO_TILE_RANGE
                        removeTileRangeFromScreen(AMMO_TILE, AMMO_TILE_END)
                    #endif
                    
                    itemPickup()
                    Return tile
            #endif
            #endif
        #endif
        #ifdef AMMO_DISTANCE
            #ifndef COINS_FOR_AMMO_ENABLED
                Elseif IS_AMMO_TILE(tile) Then
                    ' ammoDistance: sube un nivel de distancia de disparo: suma una parte (hasta AMMO_DISTANCE_LEVELS)
                    if ammoLevel < AMMO_DISTANCE_LEVELS then
                        ammoLevel = ammoLevel + 1
                        currentBulletDistance = currentBulletDistance + BULLET_DISTANCE_PART
                    end if

                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_AMMO_MESSAGE
                            printMessage(MSG_AMMO, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif

                    clearAmmoObject
                    #ifdef AMMO_TILE_RANGE
                        removeTileRangeFromScreen(AMMO_TILE, AMMO_TILE_END)
                    #endif

                    itemPickup()
                    Return tile
            #endif
        #endif
        #ifdef FINAL_ITEM_ENABLED
            #ifndef FINAL_ITEM_SHOW_UNTIL_FINISH
                ElseIf tile = FINAL_ITEM_TILE Then
                    ending()
            #endif
        #endif
        #ifdef INVINCIBLE_ITEM_ENABLED
            ElseIf tile = INVINCIBLE_ITEM_TILE and not invincible Then
                invincible = INVINCIBLE_ITEM_PERIOD
                BeepFX_Play(6)
        #endif
        
        End If
    #ifdef FIRED_ITEMS_ENABLED
    elseif not isActionPerformed then
        #ifdef CHANGER_ENABLED
            if IS_CHANGER_TILE(tile) Then
                ' solo al pulsar: manteniendo la tecla no vuelve a cambiar (changerHeld baja 1 por vuelta)
                if not changerHeld then
                    protaCharacter = 1 - protaCharacter ' alterna entre los dos protagonistas
                    nextSfx(186, 21)
                    #ifdef HUD_SHOW_CHANGER_MESSAGE
                        printMessage(MSG_CHANGER, HUD_MESSAGE_BAD_ATTR)
                    #endif
                end if
                changerHeld = 2
                isActionPerformed = tile
                return tile
            end if
        #endif
        #ifdef SCREEN_DARK_ENABLED
            #ifdef SWITCHES_ENABLED
                if tile = SWITCHER_TILE Then
                    #ifdef GAME_DARKNESS
                        ' con todo oscuro (modo darkness) los interruptores ya no dan luz
                        screenIsDark = (not screenIsDark) bOr finalDark
                    #else
                        screenIsDark = not screenIsDark
                    #endif
                    ' el cambio queda guardado en screenObjects: se mantiene al volver a la pantalla
                    ' durante la partida y se restaura al reiniciar partida o nivel
                    setScreenObject(SCREEN_OBJECT_DARK_INDEX, screenIsDark)
                    #ifdef SPRITES_ALT_DARK
                        spritesAlt = SCREEN_LOOKS_DARK
                        #ifdef SCREEN_SPRITES_ALTERNATIVE_ENABLED
                            if getScreenAttribute(SCREEN_SPRITES_ALTERNATIVE) then spritesAlt = 1
                        #endif
                    #endif
                    nextSfx(186, 21)
                    mapDraw(0)
                    isActionPerformed = tile
                    invincible = 2
                    return tile
                end if
            #endif
        #endif
        #ifdef SCREEN_PASSWORD_ENABLED
            if IS_KEYBOARD_TILE(tile) Then
                ' codeAction: el codigo quita las puertas (por defecto), los bloques enemigos o ambos
                #ifdef CODE_REMOVES_ENEMY_BLOCKS
                    #ifdef CODE_REMOVES_DOORS
                        if screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED or CODE_DOORS_PRESENT then
                    #else
                        if screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED then
                    #endif
                #else
                if CODE_DOORS_PRESENT then
                #endif
                    mapColor(4)
                    ' texto del codigo de la puerta (TEXT_CODE) en la caja de mensajes del HUD
                    #ifdef HUD_SHOW_DOOR_CODE_MESSAGE
                        #ifdef MESSAGES_ENABLED
                            messageLoopCounter = 0
                            printMessage(MSG_CODE, HUD_MESSAGE_GOOD_ATTR)
                        #else
                            PRINT AT HUD_MESSAGE_Y, HUD_MESSAGE_X; TEXT_CODE
                        #endif
                    #endif
                    
                    dim isPasswordCorrect as ubyte = 1
                    dim currentKey as ubyte = 0
                    For i=0 To 3
                        ' While GetKeyScanCode(): Wend
                        waitForReleaseKey()
                        currentKey = GetKey
                        Print AT HUD_CODE_Y, HUD_CODE_X + i; chr(currentKey)   ' posicion del editor del HUD
                        'beep .05, 8
                        
                        If currentKey <> currentScreenPass(i) Then
                        isPasswordCorrect = 0
                        End If
                    Next i
                    Print AT HUD_CODE_Y, HUD_CODE_X; "    "     ' borra lo escrito (puede estar fuera de la zona de juego)
                    isActionPerformed = tile   ' fire se ha usado para el codigo: que no dispare (fireKey)
                    
                    if isPasswordCorrect then
                        #ifdef CODE_REMOVES_ENEMY_BLOCKS
                            ' como al matar a todos los enemigos: pantalla completada y sin bloques
                            screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                            removeEnemyDoorTiles
                        #endif
                        #ifdef CODE_REMOVES_DOORS
                            #ifdef LEVELS_MODE
                                moveScreen = LEVEL_NEXT
                            #Else
                                removeDoorFromScreen()
                                #ifdef KEYS2_ENABLED
                                    removeDoor2FromScreen()
                                #endif
                            #endif
                        #endif
                    end if

                    #ifdef HUD_SHOW_DOOR_CODE_MESSAGE
                        #ifndef MESSAGES_ENABLED
                            PRINT AT HUD_MESSAGE_Y, HUD_MESSAGE_X; TEXT_EMPTY_STRING
                        #endif
                    #endif

                    #ifdef CODE_REMOVES_ENEMY_BLOCKS
                        mapDraw(1)
                    #else
                    #ifndef LEVELS_MODE
                        mapDraw(1)
                    #endif
                    #endif

                    ' if isPasswordCorrect then 
                    '     printMessage(MSG_KEY_FOUND, HUD_MESSAGE_GOOD_ATTR)
                    ' else
                    '     'decrementLife()
                    '     printMessage(MSG_KEY_NOT_FOUND, HUD_MESSAGE_BAD_ATTR)
                    ' end if
                end if
            end if
        #endif
        #ifdef TELEPORT_ENABLED
            #ifdef SCREEN_TELEPORTTO_ENABLED
                if tile = TELEPORT_TILE then
                    currentScreen = currentTeleportTo - 1
                    moveScreen = 10
                    isActionPerformed = tile
                    ' BeepFX_Play(6)
                    
                    #ifdef TELEPORT_ANIMATION
                        for color=1 to 7
                            #ifdef TELEPORT_SOUND
                                nextSfx(414 - 19 * Cast(UInteger, color), 17)   ' ~nota color
                                asm
                                    halt                ; el AY no espera como el beeper: un fotograma por color
                                end asm
                            #endif
                            mapColor(7-color)
                        next color
                    #endif
                End if
            #endif
        #endif
        #ifdef KEYS_ENABLED
            #ifdef COINS_FOR_KEY_ENABLED
                #ifdef KEY_TILE_RANGE
                if tile >= KEY_TILE and tile <= KEY_TILE_END Then
                #else
                if tile = KEY_TILE Then
                #endif
                    if protaCoins >= COINS_FOR_KEY_AMOUNT then
                        protaCoins = protaCoins - COINS_FOR_KEY_AMOUNT

                        currentKeys = currentKeys + 1
                        printHud()
                        #ifdef MESSAGES_ENABLED
                            #ifdef HUD_SHOW_KEYS_MESSAGE
                                printMessage(MSG_KEY_FOUND, HUD_MESSAGE_GOOD_ATTR)
                            #endif
                        #endif
                        
                        BeepFX_Play(3)
                    else
                        'printMessage(MSG_KEY_COINS, HUD_MESSAGE_BAD_ATTR)
                        #ifdef MESSAGES_ENABLED
                            printMessage(MSG_COINS_FOR_KEY, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    end if
                end if
            #endif
        #endif
        #ifdef SHIELD_ENABLED
            #ifdef COINS_FOR_SHIELD_ENABLED
                ' escudo comprado con monedas (el tile se queda, como en una tienda)
                if IS_SHIELD_TILE(tile) Then
                    if protaCoins >= COINS_FOR_SHIELD_AMOUNT then
                        protaCoins = protaCoins - COINS_FOR_SHIELD_AMOUNT

                        protaCharacter = 1
                        currentEnergy = INITIAL_ENERGY
                        #ifdef HUD_SHOW_SHIELD_MESSAGE
                            printMessage(MSG_SHIELD, HUD_MESSAGE_SHIELD_ATTR)
                        #endif

                        itemPickup()
                    else
                        #ifdef MESSAGES_ENABLED
                            printMessage(MSG_COINS_FOR_SHIELD, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    end if
                end if
            #endif
        #endif
        #ifdef WEAPON_ENABLED
            #ifdef COINS_FOR_WEAPON_ENABLED
                ' arma comprada con monedas (el tile se queda, como en una tienda)
                if IS_WEAPON_TILE(tile) Then
                    if protaCoins >= COINS_FOR_WEAPON_AMOUNT then
                        protaCoins = protaCoins - COINS_FOR_WEAPON_AMOUNT
                        hasWeapon = 1
                        #ifdef HUD_SHOW_WEAPON_MESSAGE
                            printMessage(MSG_WEAPON, HUD_MESSAGE_GOOD_ATTR)
                        #endif
                        itemPickup()
                    else
                        #ifdef MESSAGES_ENABLED
                            printMessage(MSG_COINS_FOR_WEAPON, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    end if
                end if
            #endif
        #endif
        #ifdef GLIDER_ENABLED
            #ifdef COINS_FOR_GLIDER_ENABLED
                ' planeador comprado con monedas (el tile se queda, como en una tienda)
                if IS_GLIDER_TILE(tile) Then
                    if protaCoins >= COINS_FOR_GLIDER_AMOUNT then
                        protaCoins = protaCoins - COINS_FOR_GLIDER_AMOUNT
                        hasGlider = 1
                        #ifdef GLIDER_COUNTER
                            gliderFuel = GLIDER_FUEL
                        #endif
                        itemPickup()
                    else
                        #ifdef MESSAGES_ENABLED
                            printMessage(MSG_COINS_FOR_GLIDER, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    end if
                end if
            #endif
        #endif
        #ifdef COINS_FOR_AMMO_ENABLED
            if IS_AMMO_TILE(tile) Then
                if protaCoins >= COINS_FOR_AMMO_AMOUNT then
                    protaCoins = protaCoins - COINS_FOR_AMMO_AMOUNT

                    #ifdef AMMO_DISTANCE
                        ' ammoDistance: sube un nivel de distancia de disparo: suma una parte (hasta AMMO_DISTANCE_LEVELS)
                        if ammoLevel < AMMO_DISTANCE_LEVELS then
                            ammoLevel = ammoLevel + 1
                            currentBulletDistance = currentBulletDistance + BULLET_DISTANCE_PART
                        end if
                    #else
                        currentAmmo = currentAmmo + AMMO_INCREMENT
                    #endif
                    
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_AMMO_MESSAGE
                            printMessage(MSG_AMMO, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif
                    
                    itemPickup()
                else
                    ' printMessage(MSG_AMMO_COINS, HUD_MESSAGE_BAD_ATTR)
                    #ifdef MESSAGES_ENABLED
                        printMessage(MSG_COINS_FOR_AMMO, HUD_MESSAGE_BAD_ATTR)
                    #endif
                end if
            end if
        #endif
        #ifdef COINS_FOR_LIVES_ENABLED
            if IS_LIFE_TILE(tile) Then
                if protaCoins >= COINS_FOR_LIVES_AMOUNT then
                    protaCoins = protaCoins - COINS_FOR_LIVES_AMOUNT
                    #ifdef ENERGY_ENABLED
                        if currentEnergy = INITIAL_ENERGY Then
                            if currentLife < INITIAL_LIFE then
                                currentLife = currentLife + 1
                            end if
                        else
                            currentEnergy = INITIAL_ENERGY
                        End if
                    #else
                        if (currentLife + LIFE_AMOUNT) < INITIAL_LIFE then
                            currentLife = currentLife + LIFE_AMOUNT
                        else
                            currentLife = INITIAL_LIFE
                        end if
                    #endif
                    
                    
                    #ifdef MESSAGES_ENABLED
                        #ifdef HUD_SHOW_LIVES_MESSAGE
                            printMessage(MSG_LIFE, HUD_MESSAGE_BAD_ATTR)
                        #endif
                    #endif
                
                    itemPickup()
                else
                    #ifdef MESSAGES_ENABLED
                        printMessage(MSG_COINS_FOR_LIVES, HUD_MESSAGE_BAD_ATTR)
                    #endif
                end if
            end if
        #endif
    #endif
    End if

    Return 0
End Function

Sub checkObjectContact(withoutFire as ubyte)
    ' las 2x2 celdas mas cercanas al sprite (redondeando su posicion a la celda): con pasos de 2 px el
    ' sprite puede pisar 6 px de una tercera fila o columna
    dim contactCol as ubyte = (protaX + 2) >> 2
    dim contactLin as ubyte = (protaY + 2) >> 2
    #ifdef CROSSHAIR_PICKUP
    dim contactSize as ubyte = 1
    if crosshairPicking then
        ' solo la celda que hay en el centro de la mirilla
        contactCol = (crosshairX + 2) >> 2
        contactLin = (crosshairY + 2) >> 2
        contactSize = 0
    end if
    for c=contactCol to (contactCol+contactSize)
        for l=contactLin to (contactLin+contactSize)
    #else
    for c=contactCol to (contactCol+1)
        for l=contactLin to (contactLin+1)
    #endif
            #ifdef CROSSHAIR_PICKUP
            if not crosshairPicking then
            #endif
            If withoutFire and isADamageTile(c, l) Then decrementLife()
            #ifdef CROSSHAIR_PICKUP
            end if
            #endif

            #ifdef IN_GAME_TEXT_ENABLED
                dim tile as ubyte = GetTile(c, l)
                    
                if checkTileObject(tile, withoutFire) then
                    validaTexto(tile)
                    
                    #ifdef SCREEN_ATTRIBUTES
                        #ifdef SCREEN_TILE_ENABLED
                            #ifdef SCREEN_BACKGROUND_ENABLED
                                if withoutFire then SetTileChecked(currentTileBackground, currentScreenBackground, c, l)
                            #else
                                if withoutFire then SetTileChecked(currentTileBackground, BACKGROUND_ATTRIBUTE, c, l)
                            #endif
                        #else
                            #ifdef SCREEN_BACKGROUND_ENABLED
                                if withoutFire then SetTileChecked(0, currentScreenBackground, c, l)
                            #else
                                if withoutFire then SetTileChecked(0, BACKGROUND_ATTRIBUTE, c, l)
                            #endif
                        #endif
                    #else
                        if withoutFire then SetTileChecked(0, BACKGROUND_ATTRIBUTE, c, l)
                    #endif
                    #ifdef ARCADE_MODE
                        ' arcade: el objeto cogido se quita tambien del mapa (no hay estado guardado)
                        if withoutFire then clearMapCell(c, l)
                    #endif
                End if
            #else
                If checkTileObject(GetTile(c, l), withoutFire) Then
                    #ifdef SCREEN_ATTRIBUTES
                        #ifdef SCREEN_TILE_ENABLED
                            #ifdef SCREEN_BACKGROUND_ENABLED
                                if withoutFire then SetTileChecked(currentTileBackground, currentScreenBackground, c, l)
                            #else
                                if withoutFire then SetTileChecked(currentTileBackground, BACKGROUND_ATTRIBUTE, c, l)
                            #endif
                        #else
                            #ifdef SCREEN_BACKGROUND_ENABLED
                                if withoutFire then SetTileChecked(0, currentScreenBackground, c, l)
                            #else
                                if withoutFire then SetTileChecked(0, BACKGROUND_ATTRIBUTE, c, l)
                            #endif
                        #endif
                    #else
                        if withoutFire then SetTileChecked(0, BACKGROUND_ATTRIBUTE, c, l)
                    #endif
                    #ifdef ARCADE_MODE
                        ' arcade: el objeto cogido se quita tambien del mapa (no hay estado guardado)
                        if withoutFire then clearMapCell(c, l)
                    #endif
                End if
            #endif
        next l
    next c
End Sub

Sub protaMovement()
    isPlayerBucle = 1
    #ifdef CROSSHAIR_PICKUP
        crosshairPicking = 0
    #endif

    #ifdef LIVES_MODE_GRAVEYARD
        #ifdef ENERGY_ENABLED
            if Not currentEnergy and invincible Then Return
        #Else
            If invincible Then Return
        #endif
    #endif
    
    ' keyboardListen()
    #include "functionsBas/keyboardListen.bas"

    if moveScreen then return

    protaCol = protaX >> 2
    protaLin = protaY >> 2
    
    #ifdef GLUE_TILE_ENABLED
        isOnGlue = 0
    #endif
    
    checkObjectContact(1)
    #ifdef CROSSHAIR_PICKUP
        ' items con la mirilla (crosshairPickup): al dispararles (bulletPositionX solo tiene valor en la vuelta
        ' del tiro). Si el personaje acaba de cambiar de pantalla, no
        if bulletPositionX and not moveScreen then
            crosshairPicking = 1
            checkObjectContact(1)
        end if
    #endif
    
    #ifdef SIDE_VIEW
        #include "functionsBas/checkJumpGravity.bas"
        
    '     #ifdef IDLE_ENABLED
    '         If protaLoopCounter >= IDLE_TIME Then
    '             If jumpCurrentKey <> jumpStopValue Then Return
    '             ' If isFalling() Then Return
    '             if not landed then return

    '             protaTile = 13 + animatedFrame
    '         End If
    '     #endif
    ' #else
    '     #ifdef IDLE_ENABLED
    '         If protaLoopCounter >= IDLE_TIME Then
    '             protaTile = 13 + animatedFrame
    '         End If
    '     #endif
    #endif
    
    ' #ifdef MESSAGES_ENABLED
    '     ' checkMessageForDelete()
    '     if messageLoopCounter Then
    '         messageLoopCounter = messageLoopCounter - 1
    '         If not messageLoopCounter Then
    '             PRINT AT 21, 11; TEXT_EMPTY_STRING
    '         End If
    '     End if
    ' #endif
End Sub