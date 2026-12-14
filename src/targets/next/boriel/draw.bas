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
    NextSpritesHide()                   ' los de la pantalla anterior
    if nextTinted then                  ' deshace mapColor: colores de los tiles de nextPal_t0
        NextRegA($43, NEXT_PALETTE_LAYER2_SECOND)
        NextGfxLoadPalette(@nextPal_t0(0), NEXT_TILE_COLORS * 2, 0)
        nextTinted = 0
    end if
    NextReg($07, 3)                     ' 28 MHz mientras se pinta la pantalla: casi no se ve dibujarse
    #ifdef SCREEN_SCROLL_TRANSITION
        ' cambio de pantalla con scroll: se guarda la pantalla vieja (y su banco de tiles) y la nueva
        ' solo se apunta en nextTileMap; al final se desplaza la vieja y entra la nueva
        Dim scrollOldBank As UByte = nextTileBank
        if screenScrollDir then
            ASM
                ld hl,(_nextTileMap + 2)
                ld de,(_scrollOldMap + 2)
                ld bc,768
                ldir
            END ASM
            nextTileRecordOnly = 1
        end if
    #endif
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

    #ifdef SCREEN_DARK_ENABLED
        ' Next: banco de tiles T0 normal o T1 oscuro (tileSet y darkTileSet no existen: misma direccion)
        nextTileBank = NEXT_TILE_BANK_T0
        if SCREEN_LOOKS_DARK then nextTileBank = NEXT_TILE_BANK_T0 + 1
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
                            protaX = x*4
                            protaY = y*4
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
                        dim cordX as ubyte = textsCoord(texto, 1) >> 2
                        dim cordY as ubyte = textsCoord(texto, 2) >> 2
                        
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

    #ifdef SCREEN_SCROLL_TRANSITION
        ' Scroll de 2 en 2 columnas o filas: las dos pantallas van seguidas (saliendo por la derecha o por
        ' abajo, vieja y nueva; por la izquierda o por arriba, nueva y vieja) y se pinta la ventana del
        ' tamano de la zona de juego que empieza en scrollStep (derecha, abajo) o en el ancho o alto
        ' menos scrollStep (izquierda, arriba)
        if screenScrollDir then
            nextTileRecordOnly = 0
            Dim prevBank As UByte = GetBank()
            Dim scrollI, scrollStep, scrollCount, scrollOffX, scrollOffY, scrollCol, scrollRow, scrollSrcX, scrollSrcY, scrollCur As UByte
            Dim scrollPtr As UInteger
            ' primera y segunda pantalla
            Dim scrollFirstPtr As UInteger = @scrollOldMap(0)
            Dim scrollSecondPtr As UInteger = @nextTileMap(0)
            Dim scrollFirstBank As UByte = scrollOldBank
            Dim scrollSecondBank As UByte = nextTileBank
            if screenScrollDir = 4 or screenScrollDir = 8 then
                scrollFirstPtr = scrollSecondPtr
                scrollSecondPtr = @scrollOldMap(0)
                scrollFirstBank = nextTileBank
                scrollSecondBank = scrollOldBank
            end if
            scrollCount = screenHeight
            if screenScrollDir = 6 or screenScrollDir = 4 then scrollCount = screenWidth
            For scrollI = 1 To (scrollCount + 1) >> 1
                scrollStep = scrollI + scrollI
                if scrollStep > scrollCount then scrollStep = scrollCount     ' tamano impar: el ultimo paso es de 1
                scrollOffX = 0
                scrollOffY = 0
                if screenScrollDir = 6 then
                    scrollOffX = scrollStep
                elseif screenScrollDir = 4 then
                    scrollOffX = screenWidth - scrollStep
                elseif screenScrollDir = 2 then
                    scrollOffY = scrollStep
                else
                    scrollOffY = screenHeight - scrollStep
                end if
                For scrollCol = 0 To screenWidth - 1
                    scrollCur = 255                     ' banco por poner
                    For scrollRow = 0 To screenHeight - 1
                        scrollSrcX = scrollCol + scrollOffX
                        scrollSrcY = scrollRow + scrollOffY
                        if scrollSrcX < screenWidth and scrollSrcY < screenHeight then
                            scrollPtr = scrollFirstPtr
                            if scrollCur <> 0 then
                                SetBank(scrollFirstBank)
                                scrollCur = 0
                            end if
                        else
                            if scrollSrcX >= screenWidth then
                                scrollSrcX = scrollSrcX - screenWidth
                            else
                                scrollSrcY = scrollSrcY - screenHeight
                            end if
                            scrollPtr = scrollSecondPtr
                            if scrollCur <> 1 then
                                SetBank(scrollSecondBank)
                                scrollCur = 1
                            end if
                        end if
                        scrollPtr = scrollPtr + (cast(uinteger, SKIP_HEIGHT_SIZE + scrollSrcY) << 5) + SKIP_WIDTH_SIZE + scrollSrcX
                        NextGfxTile8(SKIP_WIDTH_SIZE + scrollCol, SKIP_HEIGHT_SIZE + scrollRow, Peek(scrollPtr))
                    Next scrollRow
                Next scrollCol
            Next scrollI
            SetBank(prevBank)
            screenScrollDir = 0
        end if
    #endif
    NextReg($07, NEXT_CPU_SPEED)        ' la velocidad del juego
End Sub

' Next: Layer 2 no tiene atributos. Los colores de los tiles (salvo el negro) pasan a la tinta del
' atributo (con su brillo) en la paleta activa; el HUD tiene entradas propias y no cambia. mapDraw
' restaura la paleta. El papel no se aplica: el fondo negro lo comparten tiles y HUD.
Sub mapColor(color As Ubyte)
    Dim i As UByte
    Dim p As UInteger = @nextPal_t0(0)
    Dim level As UByte = 5
    Dim r, g, b As UByte
    if color bAnd 64 then level = 7
    r = 0: g = 0: b = 0
    if color bAnd 2 then r = level
    if color bAnd 4 then g = level
    if color bAnd 1 then b = level
    nextTinted = 1
    NextRegA($43, NEXT_PALETTE_LAYER2_SECOND)
    for i = 0 to NEXT_TILE_COLORS - 1
        if Peek(p) bOr (Peek(p + 1) bAnd 1) then
            NextRegA($40, i)
            NextRegA($44, (r << 5) bOr (g << 2) bOr (b >> 1))
            NextRegA($44, (b bAnd 1) bOr (Peek(p + 1) bAnd 128))
        end if
        p = p + 2
    next i
End Sub

' const MAP_X_ADJUSTMENT as ubyte = 14
' const MAP_Y_ADJUSTMENT as ubyte = 10
Sub pathDraw()
    Dim y, x As Ubyte
    Dim cellPaper As Ubyte
    
    x = 0
    y = MAP_Y_ADJUSTMENT
    
    For index=0 To SCREENS_COUNT
        #ifdef GAMEMAP_ONLY_VISITED
        if screensStatus(index) <> SCREEN_STATUS_NOT_VISITED then
        #endif
            ' colores del mapa del juego segun el estado de la pantalla (atributos gameMapColor*)
            ' Next: el papel de la ULA es transparente, asi que las casillas son un bloque lleno con el
            ' color del papel en la tinta; la actual, ademas, parpadea (flash)
            if screensStatus(index) = SCREEN_STATUS_VISITED then
                cellPaper = GAMEMAP_PAPER_VISITED: INK GAMEMAP_INK_VISITED: BRIGHT GAMEMAP_BRIGHT_VISITED: FLASH GAMEMAP_FLASH_VISITED
            elseif screensStatus(index) = SCREEN_STATUS_NOT_VISITED then
                cellPaper = GAMEMAP_PAPER_NOTVISITED: INK GAMEMAP_INK_NOTVISITED: BRIGHT GAMEMAP_BRIGHT_NOTVISITED: FLASH GAMEMAP_FLASH_NOTVISITED
            else
                cellPaper = GAMEMAP_PAPER_COMPLETED: INK GAMEMAP_INK_COMPLETED: BRIGHT GAMEMAP_BRIGHT_COMPLETED: FLASH GAMEMAP_FLASH_COMPLETED
            end if
            INK cellPaper
            if index = currentScreen then FLASH 1

            #ifdef GAMEMAP_SEPARATED_ROOMS
                PRINT AT y, MAP_X_ADJUSTMENT + (x*2); CHR$(143)
            #else
                PRINT AT y, MAP_X_ADJUSTMENT + x; CHR$(143)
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
    #else
        SetTile(0, BACKGROUND_ATTRIBUTE, x, y)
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
            ' arcade: las puertas no guardan estado: se dibujan como cualquier tile (rama Else)
            #ifndef ARCADE_MODE
            #ifdef KEYS_ENABLED
            #ifdef DOOR_TILE_RANGE
            Elseif tile >= DOOR_TILE and tile <= DOOR_TILE_END then
            #else
            Elseif tile = DOOR_TILE then
            #endif
                If DOOR_OBJECT Then
                    ' SetTile(tile, tileAttrWithBackground(tile), x, y)
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
            #ifdef KEYS2_ENABLED
            Elseif IS_DOOR2_TILE(tile) then
                If DOOR2_OBJECT Then
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
            #endif
            #ifdef USE_BREAKABLE_TILE
            #ifndef BREAKABLE_INDIVIDUAL
            ' de uno en uno (arcade): el rompible se dibuja siempre (no hay estado guardado)
            ElseIf tile = BREAKABLE_TILE Then
                If getScreenObject(SCREEN_OBJECT_BREAKABLE_INDEX) Then
                    'SetTileChecked(tile, tileAttrWithBackground(tile), x, y)
                    SetTileWithBackground(tile, x, y)
                End If
            #endif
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
            #ifndef ARCADE_MODE
                If not getScreenObject(SCREEN_OBJECT_ITEM_INDEX) Then return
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
    #ifdef LEVELS_COLUMNS
    If direction = LEVEL_NEXT Then
        #include "functionsBas/nextLevel.bas"
    Elseif direction = 6 Then
    #else
    If direction = 6 Then
    #endif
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
        #ifdef LEVELS_ROWS
            #include "functionsBas/nextLevel.bas"
        #else
            protaY = (SKIP_HEIGHT_SIZE << 1) + SCREEN_ADJUSTMENT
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
    
    #ifdef SCREEN_SCROLL_TRANSITION
        ' Next: los cambios de pantalla se hacen con scroll (mapDraw); en levels por filas, salir por
        ' abajo es pasar de nivel (sin scroll)
        if direction = 6 or direction = 4 or direction = 8 then screenScrollDir = direction
        #ifndef LEVELS_ROWS
            if direction = 2 then screenScrollDir = 2
        #endif
    #endif
    swapScreen(0)
    
    moveScreen = 0
End Sub
