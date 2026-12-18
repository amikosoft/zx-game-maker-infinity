' ----------------------------------------------------------------
' Capa compatible con GuSprites para Next: mismas funciones y parametros
' que usa el motor, pintando los tiles en Layer 2 con NextGfxTile8.
' El color (atributo) se ignora: los tiles de Next ya llevan su color.
' Los sprites son de hardware (ver abajo).
' ----------------------------------------------------------------

' mapa de tiles de la pantalla (32x24) para GetTile
Dim nextTileMap(767) As UByte
' banco de tiles activo: T0 normal, T1 oscuro
Dim nextTileBank As UByte = NEXT_TILE_BANK_T0
' 1 mientras mapColor tiene tenidos los colores de los tiles (mapDraw los restaura; sin parpadeo)
Dim nextTinted As UByte = 0          ' 2: paleta tocada sin tenir (lanternHalo sin tenir): mapDraw la restaura y hay parpadeo
#ifdef LANTERN_HALO
' mascara de la ULA de lanternHalo en pantalla oscura: trama de 8x8 (lanternHaloDim; NEXT_HALO_PATTERN, un byte
' por linea de la celda, de config.bas: tabla _nextHaloPattern, en drawSpriteWithHalo) que oscurece Layer 2 como un
' filtro; el halo la deja a 0 (tabla _nextHaloClear)
Dim nextPalPriority As UByte = 128      ' bit de prioridad de Layer 2 que deja mapColor (0 en pantalla oscura)
#endif
#ifdef SCREEN_SCROLL_TRANSITION
' cambio de pantalla con scroll (screenScrollTransition): direccion de salida (4 izquierda, 6 derecha,
' 0 sin scroll) y 1 mientras mapDraw prepara la pantalla nueva solo en nextTileMap (sin pintarla)
Dim screenScrollDir As UByte = 0
Dim nextTileRecordOnly As UByte = 0
' pantalla vieja mientras dura el scroll
Dim scrollOldMap(767) As UByte
#ifdef LANTERN_HALO
' 1 si la pantalla que se ve es oscura (tapada por la mascara de la ULA): en el scroll su lado va con tile 0
Dim nextShownDark As UByte = 0
#endif
#endif


' Sin sprites por software no hace falta diferir nada: se pinta al momento
#define SetTileChecked SetTile
#define SetTileAnimated SetTile

Sub SetTile(TileNumber As UByte, Color As UInteger, X As UInteger, Y As UInteger)
    Dim prev As UByte = GetBank()
    nextTileMap((Y << 5) + X) = TileNumber
    #ifdef SCREEN_SCROLL_TRANSITION
    If nextTileRecordOnly = 0 Then
    #endif
    SetBank(nextTileBank)
    NextGfxTile8(X, Y, TileNumber)
    SetBank(prev)
    #ifdef SCREEN_SCROLL_TRANSITION
    End If
    #endif
    ' borra el texto de la ULA en la celda (en 128K el tile lo pisaba). Con lanternHalo, en la zona de juego
    ' de una pantalla oscura la celda se rellena con la trama negra (_nextHaloPattern): la mascara que oscurece
    ' Layer 2 (el halo la abre)
    ASM
        PROC
        LOCAL clearLoop
        #ifdef LANTERN_HALO
        LOCAL haloLit, ulaDone
        #ifdef SCREEN_SCROLL_TRANSITION
        ld a,(_nextTileRecordOnly)  ; pantalla nueva del scroll: la ULA la prepara mapDraw al hacer el scroll
        or a
        jr nz,ulaDone
        #endif
        #endif
        ld a,(IX+10)            ; Y
        ld e,a
        and $18
        or $40
        ld h,a                  ; tercio de la pantalla de la ULA
        ld a,e
        and 7
        rrca
        rrca
        rrca
        or (IX+8)               ; X
        ld l,a
        #ifdef LANTERN_HALO
        ld de,_nextHaloClear    ; pixels: 0 (transparente)
        ld a,(_screenIsDark)
        or a
        jr z,haloLit
        ld a,(IX+8)
        sub PLAY_AREA_X
        cp PLAY_AREA_W
        jr nc,haloLit
        ld a,(IX+10)
        sub PLAY_AREA_Y
        cp PLAY_AREA_H
        jr nc,haloLit
        ld de,_nextHaloPattern  ; trama de tinta
        push hl
        ld a,h                  ; atributo de la celda: $58 + tercio
        rrca
        rrca
        rrca
        and 3
        or $58
        ld h,a
        ld (hl),0               ; tinta negra
        pop hl
haloLit:
        #else
        xor a
        #endif
        ld b,8
clearLoop:
        #ifdef LANTERN_HALO
        ld a,(de)               ; linea de la trama
        inc de
        #endif
        ld (hl),a
        inc h
        djnz clearLoop
        #ifdef LANTERN_HALO
ulaDone:
        #endif
        ENDP
    END ASM
End Sub

Function GetTile(X As UInteger, Y As UInteger) As UByte
    Return nextTileMap((Y << 5) + X)
End Function

Sub FillWithTile(TileIndex As UByte, Width As UByte, Height As UByte, Attribute As UByte, X As UByte, Y As UByte)
    Dim tmpX, tmpY As UByte
    For tmpX = X To X + Width - 1
        For tmpY = Y To Y + Height - 1
            SetTile(TileIndex, Attribute, tmpX, tmpY)
        Next tmpY
    Next tmpX
End Sub

' En Layer 2 la pantalla se pinta sin parpadeo de atributos: no hace falta ocultarla
Sub HiddenTilesBegin(hideAttr As UByte)
End Sub

Sub HiddenTilesEnd()
End Sub

' ----------------------------------------------------------------
' Sprites de hardware. Como en GuSprites, cada fotograma el juego pide los sprites que se ven
' (Draw2x2Sprite, Draw1x1Sprite) y RenderFrame los muestra despues del halt: el que no se pide
' desaparece. Los IDs son los de GuSprites (empiezan en 1): el patron es el ID - 1 (NextGraphics pone
' los de 8x8 detras de la hoja). X e Y van en unidades de 2 pixels (en GuSprites, 4).
' ----------------------------------------------------------------

' Sprites como maximo por fotograma (5 bytes de atributos cada uno)
#define NEXT_SPRITES_MAX 32
Dim nextSpriteAttr(NEXT_SPRITES_MAX * 5 - 1) As UByte
' Sprites pedidos en este fotograma
Dim nextSpriteCount As UByte = 0

Sub Draw2x2Sprite(SpriteNumber As UByte, X As UByte, Y As UByte)
    Dim p As UInteger
    Dim px As UInteger
    If nextSpriteCount = NEXT_SPRITES_MAX Then Return
    p = @nextSpriteAttr(0) + nextSpriteCount * 5
    px = (CAST(UInteger, X) << 1) + 32          ' unidades de 2 pixels; (32, 32) = esquina de Layer 2
    SpriteNumber = SpriteNumber - 1
    Poke p, px
    Poke p + 1, (Y << 1) + 32
    #ifdef SPRITES_ALT_ENABLED
    Poke p + 2, (px >> 8) bOr (spritesAlt << 4)    ' bit 8 de X; desplazamiento de paleta del juego alternativo
    #else
    Poke p + 2, px >> 8                            ' bit 8 de X
    #endif
    Poke p + 3, 192 bOr (SpriteNumber >> 1)         ' visible, quinto byte, patron de 256 bytes
    Poke p + 4, 128 bOr ((SpriteNumber bAnd 1) << 6) ' 4 bits: mitad del patron de 256 bytes
    nextSpriteCount = nextSpriteCount + 1
End Sub

' Los de 8x8 son patrones de 16x16 con el dibujo en la esquina
#define Draw1x1Sprite Draw2x2Sprite

' Vuelca los atributos de los sprites pedidos desde el slot 0 y oculta los que se veian y ya no
' (hideAll <> 0: los 128 slots).
Sub Fastcall NextSpritesFlush(hideAll As UByte)
    ASM
        PROC
        LOCAL attrLoop, noAttr, hideLoop, noHide, keepShown, shown
        or a
        jr z,keepShown
        ld a,128
        ld (shown),a
keepShown:
        ld bc,$303B
        xor a
        out (c),a               ; slot 0
        ld hl,(_nextSpriteAttr + 2)  ; datos del array
        ld a,(_nextSpriteCount)
        ld d,a
        add a,a
        add a,a
        add a,d                 ; bytes = sprites * 5
        ld bc,$0057             ; puerto de atributos
        or a
        jr z,noAttr
attrLoop:
        DB $ED,$90              ; outinb: out (c),(hl) e inc hl, sin tocar B
        dec a
        jr nz,attrLoop
noAttr:
        ld a,(shown)
        sub d
        jr c,noHide
        jr z,noHide
        ld e,a                  ; sprites a ocultar: 4 bytes a 0 (invisible, sin quinto byte)
        xor a
hideLoop:
        out (c),a
        out (c),a
        out (c),a
        out (c),a
        dec e
        jr nz,hideLoop
noHide:
        ld a,d
        ld (shown),a
        xor a
        ld (_nextSpriteCount),a
        ret
shown:
        DB 0                    ; sprites visibles (los del fotograma anterior)
        ENDP
    END ASM
End Sub

' Oculta todos los sprites (al cambiar de pantalla o salir del juego)
Sub NextSpritesHide()
    nextSpriteCount = 0
    NextSpritesFlush(1)
End Sub

#ifdef NEXT_FLASH_COUNT
' Tiles con FLASH (NextGraphics): cada 16 fotogramas sus entradas de la paleta activa de Layer 2 (la
' segunda, la del HUD) cambian entre su color y el del otro cada 32 vueltas, como el flash del 128K. Solo en la partida:
' RenderFrame es del bucle del juego, y al cargar otra pantalla su paleta sustituye a la del HUD.
Dim nextFlashFrame As UByte = 0

Sub NextFlashTiles(flashed As UByte)
    Dim i As UByte
    Dim p As UInteger = @nextFlash(0)
    NextRegA($43, NEXT_PALETTE_LAYER2_SECOND)
    For i = 1 To NEXT_FLASH_COUNT
        NextRegA($40, Peek(p))
        NextRegA($44, Peek(p + 1 + flashed))
        #ifdef LANTERN_HALO_NO_TINT
        ' pantalla oscura: sin la prioridad de los tiles front (si no, se pintan encima de la trama)
        if screenIsDark then NextRegA($44, Peek(p + 2 + flashed) bAnd 127) else NextRegA($44, Peek(p + 2 + flashed))
        #else
        NextRegA($44, Peek(p + 2 + flashed))
        #endif
        p = p + 5
    Next i
End Sub
#endif

#ifndef MUSIC_ENABLED
' Interrupcion sin musica: solo cuenta los fotogramas (lo hace IM2Start)
Sub Fastcall NextFrameTick()
End Sub
#endif

' FRAMES (byte bajo) en la vuelta anterior del bucle
Dim nextLoopFrame As UByte = 0
' Vueltas del bucle del juego. El bucle va a 50 vueltas por segundo con movimientos de 2 pixels (el
' doble de vueltas que en 128K, con la mitad de movimiento): los temporizadores y animaciones que
' cuentan vueltas solo avanzan en una de cada dos (HALF_LOOP = 1), y duran lo mismo que en 128K
Dim nextLoopTick As UByte = 0
#define HALF_LOOP (nextLoopTick bAnd 1)

' NEXT_LOOP_FRAMES fotogramas por vuelta del bucle del juego (al menos un halt: los sprites se
' cambian en el retrazado); si la vuelta ha tardado mas, no espera mas
Sub RenderFrame()
    Do
        Asm
            halt
        End Asm
    Loop While cast(UByte, Peek(23672) - nextLoopFrame) < NEXT_LOOP_FRAMES
    nextLoopFrame = Peek(23672)
    nextLoopTick = nextLoopTick + 1
    #ifdef NEXT_FLASH_COUNT
    nextFlashFrame = nextFlashFrame + 1
    If (nextFlashFrame bAnd 31) = 0 And nextTinted <> 1 Then NextFlashTiles((nextFlashFrame bAnd 32) >> 4)  ' 0: normal, 2: parpadeando
    #endif
    #ifdef SPRITES_ALT_ENABLED
    If spritesAlt <> nextSpritesLoaded Then NextSpritesLoad(spritesAlt)
    #endif
    #ifdef LANTERN_HALO
    if SCREEN_LOOKS_DARK then nextSpriteCount = 0  ' lanternHalo a oscuras (sin linterna): no se ve ningun sprite
    #endif
    NextSpritesFlush(0)
End Sub
