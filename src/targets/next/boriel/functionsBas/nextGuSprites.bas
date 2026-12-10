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
Dim nextTinted As UByte = 0

' Sin sprites por software no hace falta diferir nada: se pinta al momento
#define SetTileChecked SetTile
#define SetTileAnimated SetTile

Sub SetTile(TileNumber As UByte, Color As UInteger, X As UInteger, Y As UInteger)
    Dim prev As UByte = GetBank()
    nextTileMap((Y << 5) + X) = TileNumber
    SetBank(nextTileBank)
    NextGfxTile8(X, Y, TileNumber)
    SetBank(prev)
    ' borra el texto de la ULA en la celda (en 128K el tile lo pisaba)
    ASM
        PROC
        LOCAL clearLoop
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
        xor a
        ld b,8
clearLoop:
        ld (hl),a
        inc h
        djnz clearLoop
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
' los de 8x8 detras de la hoja). X e Y van en pasos de 4 pixels, como en GuSprites.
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
    px = (CAST(UInteger, X) << 2) + 32          ' (32, 32) = esquina de Layer 2
    SpriteNumber = SpriteNumber - 1
    Poke p, px
    Poke p + 1, (Y << 2) + 32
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
' segunda, la del HUD) cambian entre su color y el del otro, como el flash del 128K. Solo en la partida:
' RenderFrame es del bucle del juego, y al cargar otra pantalla su paleta sustituye a la del HUD.
Dim nextFlashFrame As UByte = 0

Sub NextFlashTiles(flashed As UByte)
    Dim i As UByte
    Dim p As UInteger = @nextFlash(0)
    NextRegA($43, NEXT_PALETTE_LAYER2_SECOND)
    For i = 1 To NEXT_FLASH_COUNT
        NextRegA($40, Peek(p))
        NextRegA($44, Peek(p + 1 + flashed))
        NextRegA($44, Peek(p + 2 + flashed))
        p = p + 5
    Next i
End Sub
#endif

' Un fotograma por vuelta del bucle del juego
Sub RenderFrame()
    Asm
        halt
    End Asm
    #ifdef NEXT_FLASH_COUNT
    nextFlashFrame = nextFlashFrame + 1
    If (nextFlashFrame bAnd 15) = 0 And nextTinted = 0 Then NextFlashTiles((nextFlashFrame bAnd 16) >> 3)  ' 0: normal, 2: parpadeando
    #endif
    #ifdef SPRITES_ALT_ENABLED
    If spritesAlt <> nextSpritesLoaded Then NextSpritesLoad(spritesAlt)
    #endif
    NextSpritesFlush(0)
End Sub
