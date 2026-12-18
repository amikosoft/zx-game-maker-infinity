sub CleanWithTile(TileIndex as uByte, Attribute as uByte)

    ' Dim tmpX as uByte
    ' Dim tmpY as uByte

    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
            SetTile(TileIndex, Attribute, tmpX, tmpY)
        next tmpY
    next tmpX

end sub

Declare Function drawTile(tile As Ubyte, x As Ubyte, y As Ubyte) As Ubyte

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
    #ifndef LANTERN_HALO
        ' modo halo: siempre los tiles normales (los atributos a 0 los ocultan; en el halo se ven)
        if SCREEN_LOOKS_DARK then
            SetTileset(@darkTileSet(0,0))
        else
            SetTileset(@tileSet(0,0))
        end if
    #endif
    #endif

    ' Dibujo oculto: la zona de juego se muestra con el color de fondo (tinta = papel)
    ' mientras se dibuja, y la pantalla nueva aparece de golpe al final (HiddenTilesEnd)
    dim hideAttr as ubyte = backgroundAttr()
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

            ' tile a pintar (0: la celda queda con el fondo)
            nextTile = drawTile(nextTile, x, y)
            if nextTile then
                SetTileWithBackground(nextTile, x, y)
            else
                #ifdef PLAYER_COLOR_ENABLED
                    #ifdef SCREEN_TILE_ENABLED
                        SetTile(currentTileBackground, attrWithBackground(PLAYER_COLOR), x, y)
                    #else
                        SetTile(0, attrWithBackground(PLAYER_COLOR), x, y)
                    #endif
                #else
                    #ifdef SCREEN_TILE_ENABLED
                        SetTile(currentTileBackground, backgroundAttr(), x, y)
                    #else
                        SetTile(0, backgroundAttr(), x, y)
                    #endif
                #endif
            end if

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

' Tile que se pinta en la celda (0: ninguno, queda el fondo). Lo pinta mapDraw, asi cada celda se pinta una vez
Function drawTile(tile As Ubyte, x As Ubyte, y As Ubyte) As Ubyte
    If not tile Then Return 0
    
    If tile < MAX_GENERIC_TILE Then
        If IS_ENEMY_DOOR_TILE(tile) Then
            #ifdef SHOULD_KILL_ENEMIES_ENABLED
                #ifdef EXPLORATION_MODE_ENABLED
                    if arcadeMode <> 1 then Return 0
                #endif
                If screensStatus(currentScreen) >= SCREEN_STATUS_COMPLETED Then Return 0
            #else
                Return 0
            #endif
            #ifdef APPEAR_TILE_ENABLED
            ' al reves que los bloques enemigos: solo con la pantalla completada
            Elseif IS_APPEAR_TILE(tile) Then
                If screensStatus(currentScreen) < SCREEN_STATUS_COMPLETED Then Return 0
            #endif
            ' arcade: las puertas no guardan estado: se dibujan como cualquier tile
            #ifndef ARCADE_MODE
            #ifdef KEYS_ENABLED
            #ifdef DOOR_TILE_RANGE
            Elseif tile >= DOOR_TILE and tile <= DOOR_TILE_END then
            #else
            Elseif tile = DOOR_TILE then
            #endif
                If not DOOR_OBJECT Then Return 0
            #endif
            #ifdef KEYS2_ENABLED
            Elseif IS_DOOR2_TILE(tile) then
                If not DOOR2_OBJECT Then Return 0
            #endif
            #endif
            #ifdef USE_BREAKABLE_TILE
            #ifndef BREAKABLE_INDIVIDUAL
            ' de uno en uno (arcade): el rompible se dibuja siempre (no hay estado guardado)
            ElseIf tile = BREAKABLE_TILE Then
                If not getScreenObject(SCREEN_OBJECT_BREAKABLE_INDEX) Then Return 0
            #endif
            #endif
            #ifdef FINAL_ITEM_ENABLED
            ElseIf tile = FINAL_ITEM_TILE Then
                #ifdef FINAL_ITEM_HIDE_UNTIL_FINISH
                    If currentItems <> GOAL_ITEMS Then Return 0
                #else
                    #ifdef FINAL_ITEM_SHOW_UNTIL_FINISH
                        If currentItems = GOAL_ITEMS Then Return 0
                    #else
                        #ifndef FINAL_ITEM_ALWAYS_SHOWN
                            Return 0
                        #endif
                    #endif
                #endif
            #endif
        End if
        Return tile
    End If

    #ifdef SCREEN_DARK_HIDE_ITEMS
        if SCREEN_LOOKS_DARK then Return 0
    #else
        #ifdef SCREEN_LIGHT_HIDE_ITEMS
            if not SCREEN_LOOKS_DARK then Return 0
        #endif
    #endif

    If tile = ITEM_TILE Then
        #ifndef ARCADE_MODE
            If not getScreenObject(SCREEN_OBJECT_ITEM_INDEX) Then Return 0
        #endif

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
            Return 0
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
    
    Return tile
End Function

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
    #ifdef SCREEN_PUZZLE_ENABLED
        ' puzle de salidas (atributos puzzle/puzzleExit): cada salida intentada (2/4/6/8) suma su
        ' direccion; solo se pasa por puzzleExit con la suma exacta (pantalla completada). Si no, se
        ' reaparece por el lado opuesto (lo colocan las ramas de abajo).
        ' Por el lado de entrada se vuelve libre mientras la suma este a 0
        dim pzOld as ubyte ' pantalla a la que volver + 1 (0 = se sale normal)
        dim pzRes as ubyte = getScreenAttribute(SCREEN_PUZZLE)
        if pzRes and direction > 1 and direction < 10 and screensStatus(currentScreen) <> SCREEN_STATUS_COMPLETED then
            if direction <> puzzleBack or puzzleSum then
                puzzleSum = puzzleSum + direction
                pzOld = currentScreen + 1
                if puzzleSum > pzRes then
                    ' fallo: se paso de la suma (salga por donde salga)
                    puzzleSum = 0
                    #ifdef HUD_SHOW_PUZZLE_MESSAGE
                        printMessage(MSG_PUZZLE, HUD_MESSAGE_BAD_ATTR)
                    #endif
                elseif puzzleSum = pzRes and direction = getScreenAttribute(SCREEN_PUZZLEEXIT) then
                    screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                    pzOld = 0
                end if
            end if
        end if
        #ifdef LANTERN_HALO
            ' se queda en la pantalla: el halo de la salida no lo borra el del lado opuesto
            if pzOld and screenIsDark and lanternOn then drawSpriteWithHalo(1)
        #endif
    #endif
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
    
    #ifdef SCREEN_PUZZLE_ENABLED
        ' se queda en la misma pantalla, ya en el lado opuesto
        if pzOld then
            currentScreen = pzOld - 1
            moveScreen = 0
            return
        end if
        puzzleBack = 10 - direction
        puzzleSum = 0
    #endif
    swapScreen(0)
    
    moveScreen = 0
End Sub

#ifdef LANTERN_HALO
Sub FastCall drawSpriteWithHalo(eraseOnly as ubyte)
    ' eraseOnly: solo borra (el 8x8 a 0), antes de recolocar al prota en la misma pantalla (puzle).
    ' halo de 6x6 (el sprite de 2x2, 3x3 sin alinear, mas dos celdas alrededor: incluye el tile en el que se
    ' apoya) con un borde a 0 alrededor (8x8): el borde borra el halo de la posicion anterior.
    ' Celdas del prota desde su posicion actual (protaCol / protaLin siguen en la pantalla anterior al cambiar).
    ' Se pinta el 8x8 con atributo 0 y encima el 6x6 con LANTERN_HALO_ATTR (lanternHaloColor), cada uno
    ' recortado a la zona de juego.
    ' Solo el halo: el sprite se pinta aparte (drawSprites), y el halo se actualiza aunque parpadee.
    ASM
        PROC
        LOCAL fill, x1ok, x0clip, x0ok, y1ok, y0clip, y0ok, rows, cols, sameRow, outside, done
#ifdef LANTERN_HALO_FLICKER
        LOCAL noBright
#endif
        ld bc,$0300             ; b = margen 3 (8x8), c = atributo 0
        push af
        call fill
        pop af
        or a
        jr nz,done              ; eraseOnly
        ld b,2                  ; b = margen 2 (6x6)
        ld c,LANTERN_HALO_ATTR  ; c = atributo del halo (lanternHaloColor)
#ifdef LANTERN_HALO_FLICKER
        ld a,(_enemiesFrame)    ; lanternHaloFlicker: con brillo de enemiesFrame 1 a 4, sin el de 5 a 9
        cp 5
        jr nc,noBright
        set 6,c
noBright:
#endif
        call fill
        jp done

; pinta con el atributo c el rectangulo de la celda del prota - b a la celda + 1 + b, recortado a la zona de juego
fill:
        ; columnas: d = primera, e = ancho
        ld a,(_protaX)
        srl a                   ; columna del prota
        ld d,a
        add a,b
        inc a                   ; ultima = columna + 1 + margen
        cp PLAY_AREA_X + PLAY_AREA_W
        jr c,x1ok
        ld a,PLAY_AREA_X + PLAY_AREA_W - 1
x1ok:
        ld e,a
        ld a,d
        sub b                   ; primera = columna - margen
        jr c,x0clip
        cp PLAY_AREA_X
        jr nc,x0ok
x0clip:
        ld a,PLAY_AREA_X
x0ok:
        ld d,a
        ld a,e
        sub d
        ret c                   ; fuera de la zona de juego
        inc a
        ld e,a
        push de
        ; filas: d = primera, b = alto
        ld a,(_protaY)
        srl a                   ; fila del prota
        ld d,a
        add a,b
        inc a
        cp PLAY_AREA_Y + PLAY_AREA_H
        jr c,y1ok
        ld a,PLAY_AREA_Y + PLAY_AREA_H - 1
y1ok:
        ld e,a
        ld a,d
        sub b
        jr c,y0clip
        cp PLAY_AREA_Y
        jr nc,y0ok
y0clip:
        ld a,PLAY_AREA_Y
y0ok:
        ld d,a
        ld a,e
        sub d
        jr c,outside
        inc a
        ld b,a
        ; hl = $5800 + primera fila * 32 + primera columna
        ld l,d
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        pop de                  ; d = primera columna, e = ancho
        ld a,l
        or d                    ; l es multiplo de 32 y la columna < 32
        ld l,a
        ld a,h
        or $58
        ld h,a
rows:
        push hl
        ld d,e
cols:
        ld (hl),c
        inc hl
        dec d
        jr nz,cols
        pop hl
        ld a,l                  ; siguiente fila (+32)
        add a,32
        ld l,a
        jr nc,sameRow
        inc h
sameRow:
        djnz rows
        ret
outside:
        pop de
        ret
done:
        ENDP
    END ASM

    ' --- version anterior en Basic (unos 20000-25000 T-states por frame) ---
    ' ' halo de 6x6 (el sprite de 2x2, 3x3 sin alinear, mas dos celdas alrededor: incluye el tile en el que se
    ' ' apoya) con un borde a 0 alrededor (8x8): el borde borra el halo de la posicion anterior
    ' ' celdas del prota desde su posicion actual (protaCol / protaLin siguen en la pantalla anterior al cambiar)
    ' ' solo dentro de la zona de juego: con la resta sin signo, por la izquierda o arriba la celda pasa a
    ' ' 254-255 y tambien queda fuera
    ' dim spriteCol as ubyte = (protaX >> 1) - 3
    ' dim spriteLin as ubyte = (protaY >> 1) - 3
    ' dim haloI, haloJ, haloCol, haloLin as ubyte
    ' for haloI = 0 to 7
    '     haloCol = spriteCol + haloI
    '     if cast(ubyte, haloCol - SKIP_WIDTH_SIZE) < screenWidth then
    '         for haloJ = 0 to 7
    '             haloLin = spriteLin + haloJ
    '             if cast(ubyte, haloLin - SKIP_HEIGHT_SIZE) < screenHeight then
    '                 if haloI = 0 or haloI = 7 or haloJ = 0 or haloJ = 7 then
    '                     SetTileColor(haloCol, haloLin, 0)
    '                 else
    '                     SetTileColor(haloCol, haloLin, 6)
    '                 end if
    '             end if
    '         next haloJ
    '     end if
    ' next haloI
end sub
#endif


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