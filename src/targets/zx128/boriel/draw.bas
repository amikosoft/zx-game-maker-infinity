sub CleanWithTile(TileIndex as uByte, Attribute as uByte)

    ' Dim tmpX as uByte
    ' Dim tmpY as uByte

    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            SetTile(TileIndex, Attribute, tmpX, tmpY)
        next tmpY
    next tmpX

end sub

Sub mapDraw(withHud as ubyte)
    'Ink INK_VALUE: Paper PAPER_VALUE: BRIGHT BRIGHT_VALUE: FLASH 0
    if withHud Then
        #ifdef HISCORE_ENABLED
            Print AT HUD_HISCORE_Y, HUD_HISCORE_X; TEXT_HI_SCORE_ZERO
            Print AT HUD_SCORE_Y, HUD_SCORE_X; TEXT_HI_SCORE_ZERO
        #endif

        printHud()
        #ifdef SCREEN_TITLES_ENABLED
            printScreenTitle()
        #endif
    end if

    #ifdef ITEMS_MULTICOLOR_ENABLED
        multicolorItem(0) = 0
    #endif

    #ifdef SCREEN_DARK_ENABLED
        if SCREEN_LOOKS_DARK then
            SetTileset(@darkTileSet(0,0))
        else
            SetTileset(@tileSet(0,0))
        end if
    #endif

    ' Dibujo oculto: la zona de juego se muestra con el color de fondo (tinta = papel)
    ' mientras se dibuja, y la pantalla nueva aparece de golpe al final (HiddenTilesEnd)
    #ifdef SCREEN_ATTRIBUTES
        #ifdef SCREEN_BACKGROUND_ENABLED
            dim hideAttr as ubyte = currentScreenBackground
        #else
            dim hideAttr as ubyte = BACKGROUND_ATTRIBUTE
        #endif
    #else
        dim hideAttr as ubyte = BACKGROUND_ATTRIBUTE
    #endif
    HiddenTilesBegin((hideAttr bAnd 248) bOr ((hideAttr >> 3) bAnd 7))

    ' Puntero al tile actual del mapa descomprimido (avanza una posicion por celda)
    Dim mapPtr As Uinteger = arrayBasePtr(decompressedMap)
    
    #ifdef FADE_TILES_ENABLED
    maxFadeTile = 0
    #endif

    for y = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
        for x = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
            dim nextTile as ubyte = Peek(mapPtr)
            
            #ifdef FADE_TILES_ENABLED
                ' FADE_TILE y FADE_TILE_END nunca son 0: en celdas vacias no hace falta comprobarlo
                if nextTile then
                    if maxFadeTile < FADE_TILE_TOTAL and (nextTile = FADE_TILE or nextTile = FADE_TILE_END) then
                        fadeTileStatus(maxFadeTile, 0) = x
                        fadeTileStatus(maxFadeTile, 1) = y
                        fadeTileStatus(maxFadeTile, 2) = FADE_TILE_FRAMES
                        maxFadeTile = maxFadeTile + 1
                    end if
                end if
            #endif

            #ifdef SCREEN_ATTRIBUTES
                #ifdef TELEPORT_ENABLED
                    if nextTile = TELEPORT_TILE then
                        if moveScreen = 10 then
                            protaX = x*2
                            protaY = y*2
                            #ifdef IDLE_ENABLED
                                protaLoopCounter = IDLE_TIME
                            #endif
                            #ifdef LIVES_MODE_ENABLED
                                #ifndef CHECKPOINTS_ENABLED
                                    protaXRespawn = protaX
                                    protaYRespawn = protaY
                                    protaScreenRespawn = currentScreen
                                #endif
                            #endif
                        
                            moveScreen = 0
                        end if
                        
                        #ifdef TELEPORT_DISABLED_TILE
                            if not currentTeleportTo then nextTile = TELEPORT_QUIT_TILE
                        #else
                            if not currentTeleportTo then nextTile = 0
                        #endif
                    end if
                #endif
            #endif

            drawTile(nextTile, x, y)

            mapPtr = mapPtr + 1
        next x
    next y
    
    #ifdef ANIMATED_TILES_ENABLED
        lastFrameTiles = ANIMATE_PERIOD_TILE
        For i=0 To ANIMATED_TILES_TOTAL
            firstTileInScreen = i
            if animatedTilesPerScreen(i, 0) = currentScreen Then Exit for
        next i
    #endif

    #ifdef IN_GAME_TEXT_ENABLED
        #ifdef IS_TEXT_ADVENTURE
            #ifdef ADVENTURE_TEXTS_MANAGE_TILES
                for texto=currentScreenFirstText to AVAILABLE_ADVENTURES
                    if textsCoord(texto, 0) <> currentScreen Then exit for
                    dim textState as ubyte = textsCoord(texto, 5)
                    
                    if textState Then
                        dim cordX as ubyte = textsCoord(texto, 1) >> 1
                        dim cordY as ubyte = textsCoord(texto, 2) >> 1
                        
                        #ifdef ADVENTURE_TEXTS_SHOW_TILES
                            if textState >= currentAdventureState Then
                                ' dim textTile as ubyte = textsCoord(texto, 4)
                                SetTileWithBackground(textsCoord(texto, 4), cordX, cordY)
                                'if textTile Then SetTileWithBackground(textTile, cordX, cordY)
                                ' if textTile Then
                                    ' #ifdef SCREEN_ATTRIBUTES
                                    '     SetTileAnimated(textTile, tileAttrWithBackground(textTile), cordX, cordY)
                                    ' #else
                                    '     #ifdef SCREEN_DARK_ENABLED
                                    '         SetTileAnimated(textTile, tileAttrSet(textTile), cordX, cordY)
                                    '     #Else
                                    '         SetTileAnimated(textTile, attrSet(textTile), cordX, cordY)
                                    '     #endif
                                    ' #endif
                                ' end if
                            End if
                        #else
                            #ifdef ADVENTURE_TEXTS_HIDE_TILES
                                if textState < currentAdventureState Then
                                    ' #ifdef SCREEN_ATTRIBUTES
                                    '     SetTile(currentTileBackground, currentScreenBackground, cordX, cordY)
                                    ' #else
                                    '     SetTile(0, BACKGROUND_ATTRIBUTE, cordX, cordY)
                                    ' #endif
                                    SetTileWithBackground(0, cordX, cordY)
                                End if
                            #endif
                        #endif
                    End if
                Next texto
            #endif
        #endif
    #endif

    HiddenTilesEnd()
End Sub

Sub mapColor(color As Ubyte)
    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            SetTileColor(tmpX, tmpY, color)
        next tmpY
    next tmpX
End Sub

' const MAP_X_ADJUSTMENT as ubyte = 14
' const MAP_Y_ADJUSTMENT as ubyte = 10
Sub pathDraw()
    Dim y, x As Ubyte
    
    x = 0
    y = MAP_Y_ADJUSTMENT
    
    For index=0 To SCREENS_COUNT
        #ifdef GAMEMAP_ONLY_VISITED
        if screensStatus(index) <> SCREEN_STATUS_NOT_VISITED then
        #endif
            ' colores del mapa del juego segun el estado de la pantalla (atributos gameMapColor*)
            if screensStatus(index) = SCREEN_STATUS_VISITED then
                PAPER GAMEMAP_PAPER_VISITED: INK GAMEMAP_INK_VISITED: BRIGHT GAMEMAP_BRIGHT_VISITED: FLASH GAMEMAP_FLASH_VISITED
            elseif screensStatus(index) = SCREEN_STATUS_NOT_VISITED then
                PAPER GAMEMAP_PAPER_NOTVISITED: INK GAMEMAP_INK_NOTVISITED: BRIGHT GAMEMAP_BRIGHT_NOTVISITED: FLASH GAMEMAP_FLASH_NOTVISITED
            else
                PAPER GAMEMAP_PAPER_COMPLETED: INK GAMEMAP_INK_COMPLETED: BRIGHT GAMEMAP_BRIGHT_COMPLETED: FLASH GAMEMAP_FLASH_COMPLETED
            end if

            #ifdef GAMEMAP_SEPARATED_ROOMS
                if index = currentScreen then
                    PRINT AT y, MAP_X_ADJUSTMENT + (x*2); GAMEMAP_CURRENT_CHAR
                else
                    PRINT AT y, MAP_X_ADJUSTMENT + (x*2); " "
                end if
            #else
                if index = currentScreen then
                    PRINT AT y, MAP_X_ADJUSTMENT + x; GAMEMAP_CURRENT_CHAR
                else
                    PRINT AT y, MAP_X_ADJUSTMENT + x; " "
                end if
            #endif
        #ifdef GAMEMAP_ONLY_VISITED
        end if
        #endif

        x = x + 1
        If x >= MAP_SCREENS_WIDTH_COUNT Then
            x = 0

            #ifdef GAMEMAP_SEPARATED_ROOMS
                y = y + 2
            #else
                y = y + 1
            #endif
        End If
    Next index
    FLASH 0
End Sub

Sub drawTile(tile As Ubyte, x As Ubyte, y As Ubyte)
    'Revisar draws de vacío innecesarios
    #ifdef SCREEN_ATTRIBUTES
        #ifdef PLAYER_COLOR_ENABLED
            #ifdef SCREEN_TILE_ENABLED
                SetTile(currentTileBackground, attrWithBackground(PLAYER_COLOR), x, y)
            #else
                SetTile(0, attrWithBackground(PLAYER_COLOR), x, y)
            #endif
        #else
            #ifdef SCREEN_TILE_ENABLED
                #ifdef SCREEN_BACKGROUND_ENABLED
                    SetTile(currentTileBackground, currentScreenBackground, x, y)
                #else
                    SetTile(currentTileBackground, BACKGROUND_ATTRIBUTE, x, y)
                #endif
            #else
                #ifdef SCREEN_BACKGROUND_ENABLED
                    SetTile(0, currentScreenBackground, x, y)
                #else
                    SetTile(0, BACKGROUND_ATTRIBUTE, x, y)
                #endif
            #endif
        #endif
    #else
        #ifdef PLAYER_COLOR_ENABLED
            SetTile(0, attrWithBackground(PLAYER_COLOR), x, y)
        #else
            SetTile(0, BACKGROUND_ATTRIBUTE, x, y)
        #endif
    #endif
    
    If not tile Then Return
    
    If tile < MAX_GENERIC_TILE Then
        If IS_ENEMY_DOOR_TILE(tile) Then
            #ifdef SHOULD_KILL_ENEMIES_ENABLED
                #ifdef EXPLORATION_MODE_ENABLED
                    if arcadeMode = 1 then
                        If screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED Then
                            'SetTile(tile, tileAttrWithBackground(tile), x, y)
                            SetTileWithBackground(tile, x, y)
                        End If
                    End If
                #else
                    If screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED Then
                        'SetTile(tile, tileAttrWithBackground(tile), x, y)
                        SetTileWithBackground(tile, x, y)
                    End If
                #endif
            #endif
            #ifdef KEYS_ENABLED
            #ifdef DOOR_TILE_RANGE
            Elseif tile >= DOOR_TILE and tile <= DOOR_TILE_END then
            #else
            Elseif tile = DOOR_TILE then
            #endif
                If getScreenObject(SCREEN_OBJECT_DOOR_INDEX) Then
                    ' SetTile(tile, tileAttrWithBackground(tile), x, y)
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
            #ifdef KEYS2_ENABLED
            Elseif IS_DOOR2_TILE(tile) then
                If getScreenObject(SCREEN_OBJECT_DOOR2_INDEX) Then
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
            #ifdef USE_BREAKABLE_TILE
            ElseIf tile = BREAKABLE_TILE Then
                If getScreenObject(SCREEN_OBJECT_BREAKABLE_INDEX) Then
                    'SetTileChecked(tile, tileAttrWithBackground(tile), x, y)
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
            ' #ifdef SCREEN_DARK_ENABLED
            ' #ifdef SWITCHES_ENABLED
            ' ElseIf tile = SWITCHER_TILE Then
            '     'SetTileChecked(tile, tileAttrWithBackground(tile), x, y)
            '     SetTileWithBackground(tile, x, y)
            ' #endif
            ' #endif
            ' #ifdef CHANGER_ENABLED
            ' ElseIf IS_CHANGER_TILE(tile) Then
            '     SetTileWithBackground(tile, x, y)
            ' #endif
            #ifdef FINAL_ITEM_ENABLED
            ElseIf tile = FINAL_ITEM_TILE Then
                #ifdef FINAL_ITEM_ALWAYS_SHOWN
                    SetTileWithBackground(tile, x, y)
                #endif
                #ifdef FINAL_ITEM_HIDE_UNTIL_FINISH
                    If currentItems = GOAL_ITEMS Then
                        SetTileWithBackground(tile, x, y)
                    end if
                #endif
                #ifdef FINAL_ITEM_SHOW_UNTIL_FINISH
                    If currentItems <> GOAL_ITEMS Then
                        SetTileWithBackground(tile, x, y)
                    end if
                #endif
            #endif
        Else
            'SetTile(tile, tileAttrWithBackground(tile), x, y)
            SetTileWithBackground(tile, x, y)
        End if
    Else
        #ifdef SCREEN_DARK_HIDE_ITEMS
            if SCREEN_LOOKS_DARK then Return
        #else
            #ifdef SCREEN_LIGHT_HIDE_ITEMS
                if not SCREEN_LOOKS_DARK then Return
            #endif
        #endif

        If tile = ITEM_TILE Then
            If not getScreenObject(SCREEN_OBJECT_ITEM_INDEX) Then return

            #ifdef ITEMS_MULTICOLOR_ENABLED
                multicolorItem(0) = x
                multicolorItem(1) = y
            #endif
        #ifdef KEY_TILE_RANGE
        Elseif tile >= KEY_TILE and tile <= KEY_TILE_END then
        #else
        Elseif tile = KEY_TILE then
        #endif
            #ifdef ARCADE_MODE
                ' arcade: la llave esta oculta hasta completar la pantalla (showArcadeKey)
                Return
            #Else
                returnIfNoKeyObject
            #endif
        #ifdef KEYS2_ENABLED
        Elseif IS_KEY2_TILE(tile) then
            returnIfNoKey2Object
        #endif
        #ifdef GLIDER_ENABLED
        Elseif IS_GLIDER_TILE(tile) then
            returnIfNoGliderObject
        #endif
        #ifdef LANTERN_ENABLED
        Elseif IS_LANTERN_TILE(tile) then
            returnIfNoLanternObject
        #endif
        Elseif IS_LIFE_TILE(tile) then
            returnIfNoLifeObject
        Elseif IS_AMMO_TILE(tile) then
            returnIfNoAmmoObject
        #ifdef SHIELD_ENABLED
        ElseIf IS_SHIELD_TILE(tile) then
            returnIfNoShieldObject
        #endif
        #ifdef COINS_ENABLED
        ElseIf IS_COIN_TILE(tile) then
            returnIfNoCoinObject
        #endif
        #ifdef WEAPON_ONCE
        ElseIf IS_WEAPON_TILE(tile) then
            returnIfNoWeaponObject
        #endif
        End If
        
        SetTileWithBackground(tile, x, y)
    End If
End Sub

#ifdef ARCADE_MODE
    ' Pantalla completada (todos los items o el boss): pinta los tiles de llave del mapa (rango key..key_end)
    ' Se recorre con indice y no con puntero: con -O4 el puntero se corrompia tras SetTileWithBackground
    Sub showArcadeKey()
        Dim mapIndex As Uinteger = 0
        for y = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            for x = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
                dim keyTile as ubyte = decompressedMap(mapIndex)
                #ifdef KEY_TILE_RANGE
                if keyTile >= KEY_TILE and keyTile <= KEY_TILE_END then SetTileWithBackground(keyTile, x, y)
                #else
                if keyTile = KEY_TILE then SetTileWithBackground(keyTile, x, y)
                #endif
                mapIndex = mapIndex + 1
            next x
        next y
    End Sub
#endif

Sub moveToScreen(direction As Ubyte)
    If direction = 6 Then
        ' EXITING RIGHT
        
        protaX = MAX_SCREEN_LEFT
        
        currentScreen = currentScreen + 1
        
        #ifdef LIVES_MODE_ENABLED
            #ifndef CHECKPOINTS_ENABLED
                protaXRespawn = 0 + SCREEN_ADJUSTMENT
                protaYRespawn = protaY
            #endif
        #endif
    Elseif direction = 4 Then
        ' EXITING LEFT
        protaX = MAX_SCREEN_RIGHT

        currentScreen = currentScreen - 1
    Elseif direction = 2 Then
        ' EXITING BOTTOM
        #ifdef LEVELS_MODE
            currentLevel = currentLevel + 1
            if currentLevel > (SCREENS_COUNT/MAP_SCREENS_WIDTH_COUNT) then
                moveScreen = 0
                ending()
            Else
                #ifdef LEVEL_COMPLETE_MESSAGE
                    #include "functionsBas/levelComplete.bas"
                    #include "functionsBas/levelCompleteEnd.bas"
                #endif
                
                jumpCurrentKey = jumpStopValue
                
                currentScreen = (currentLevel * MAP_SCREENS_WIDTH_COUNT )
                #ifdef LEVEL_RESTART_ON_DEATH
                    levelStartKeys = currentKeys
                    levelStartItems = currentItems
                    #ifdef KEYS2_ENABLED
                        levelStartKeys2 = currentKeys2
                    #endif
                #endif
                protaX = INITIAL_MAIN_CHARACTER_X
                protaY = INITIAL_MAIN_CHARACTER_Y
                
                #ifdef CHECKPOINTS_ENABLED
                    protaScreenRespawn = currentScreen
                    protaXRespawn = INITIAL_MAIN_CHARACTER_X
                    protaYRespawn = INITIAL_MAIN_CHARACTER_Y
                #endif
            End if
        #else
            protaY = SKIP_HEIGHT_SIZE + SCREEN_ADJUSTMENT
            currentScreen = currentScreen + MAP_SCREENS_WIDTH_COUNT
        #endif
    Elseif direction = 8 Then
        ' EXITING TOP
        protaY = MAX_SCREEN_BOTTOM - SCREEN_ADJUSTMENT
        
        #ifdef SIDE_VIEW
            if not landed Then jumpCurrentKey = 0
        #endif
        currentScreen = currentScreen - MAP_SCREENS_WIDTH_COUNT
    End If
    
    #ifdef LIVES_MODE_ENABLED
        #ifndef CHECKPOINTS_ENABLED
            protaXRespawn = protaX
            protaYRespawn = protaY
        #endif
    #endif
    
    swapScreen(0)
    
    moveScreen = 0
End Sub

Sub drawSpriteWithColor(spriteId as ubyte, spriteX as ubyte, spriteY as ubyte, color as ubyte)
    #ifdef LIVES_MODE_GRAVEYARD
        #ifdef MAP_COLOR_DEAD_ENABLED
            #ifdef ENERGY_ENABLED
                if currentEnergy then
            #else
                if not invincible then
            #endif
        #endif
    #endif

    dim spriteCol as ubyte = spriteX >> 1
    dim spriteLin as ubyte = spriteY >> 1
    for cc=spriteCol to (spriteCol+1)
        for lc=spriteLin to (spriteLin+1)
            if not GetTile(cc, lc) then SetTileColor(cc, lc, attrWithBackground(color))
        next lc
    next cc

    #ifdef LIVES_MODE_GRAVEYARD
        #ifdef MAP_COLOR_DEAD_ENABLED
            ' #ifdef ENERGY_ENABLED
                end if
            ' #endif
        #endif
    #endif

    Draw2x2Sprite(spriteId, spriteX, spriteY)
end sub