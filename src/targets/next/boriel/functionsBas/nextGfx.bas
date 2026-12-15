' ----------------------------------------------------------------
' Graficos de Next: Layer 2 (256x192, 8 bits) con tiles de 8x8 y paleta, y sprites
' de hardware de 16x16 a 4 bits.
'
' Requiere nextgfx.bas (generado por builder/NextGraphics.py: nextPal_t0, nextPal_s0),
' nextscreens.bas (builder/NextScreens.py: pantallas a todo color y NEXT_GLOBAL_TRANSPARENCY)
' y zx0.bas (dzx0Standard).
' ----------------------------------------------------------------

#ifndef __LIBRARY_NEXT_GFX__
#define __LIBRARY_NEXT_GFX__

' Banco fisico de 16K donde esta el tile T0 (paginado en $C000 al pintar)
#define NEXT_TILE_BANK_T0 6
' Banco de 16K de Layer 2 (NextReg $12): 8-10. El cargador del .nex deja la pantalla de carga en
' 8-10 o 9-11 (segun el banco de Layer 2 que tenga), asi que ningun banco de datos del .nex usa los
' bancos 8-11 (ver NextNex.py).
#define NEXT_LAYER2_BANK 8
' Banco fisico de 16K con los sprites S0 (128 bytes por sprite, 4 bits por pixel); S1 es el siguiente
#define NEXT_SPRITE_BANK_S0 12
' Paleta de Layer 2, primera (NextReg $43 bits 6-4 = 001)
#define NEXT_PALETTE_LAYER2_FIRST 16
' Paleta de Layer 2, segunda, y activa (NextReg $43 bits 6-4 = 101, bit 2 = 1): la de las pantallas
#define NEXT_PALETTE_LAYER2_SECOND 84
' Paleta de sprites, primera (NextReg $43 bits 6-4 = 010)
#define NEXT_PALETTE_SPRITES_FIRST 32
' Registros de MMU (paginas de 8K) de $0000 y $C000
#define NEXT_MMU_0000 $50
#define NEXT_MMU_C000 $56

' Carga count bytes de paleta (2 por color) en la paleta seleccionada en ese momento, desde el color first.
Sub NextGfxLoadPalette(addr As UInteger, count As UInteger, first As UByte)
    Dim i As UInteger
    NextRegA($40, first)
    For i = 0 To count - 1
        NextRegA($44, PEEK(addr + i))
    Next i
End Sub

' Pagina el banco de 16K 'bank' con la MMU en mmu y mmu + 1 (paginas de 8K). $C000 se pagina con SetBank.
' No se usa SetBank (puerto $7FFD): en Next sin sistema operativo puede no estar activo.
Sub NextGfxMapBank(mmu As UByte, bank As UByte)
    NextRegA(mmu, bank * 2)
    NextRegA(mmu + 1, bank * 2 + 1)
End Sub

#ifdef NEXT_HUD_BACKGROUND
' Copia de Layer 2 con el HUD recien cargado (3 bancos, uno por tercio): el tile 0 se saca de aqui
#define NEXT_HUD_BG_BANK NEXT_FREE_BANK
#endif

' Pinta el tile T (0..255) del banco paginado en $C000 en la celda (X, Y) de Layer 2 (X 0..31, Y 0..23).
' Copia de DoTile8 de NextLibLite: alli MUL_DE no esta definido y no se emite el mul, asi que el
' origen queda en $C000 + T en vez de $C000 + T * 64. Aqui se emite el mul d,e del Z80N a mano.
' Con NEXT_HUD_BACKGROUND el tile 0 es la celda del HUD (su copia en NEXT_HUD_BG_BANK).
Sub NextGfxTile8(ByVal X As UByte, ByVal Y As UByte, ByVal T As UByte)
    ASM
        PROC
        LOCAL tileLoop, closeWrite
        #ifdef NEXT_HUD_BACKGROUND
        LOCAL tileSource, bgLoop
        #endif
        ld a,(IX+5)             ; X
        rlca
        rlca
        rlca
        ld e,a                  ; e = X * 8
        ld a,(IX+7)             ; Y
        rlca
        rlca
        rlca
        ld d,a                  ; d = Y * 8 = linea
        and 192
        or 3                    ; banco de 16K de Layer 2 + escritura + visible
        ld bc,$123B
        out (c),a
        ld a,d
        and 63
        ld d,a                  ; linea dentro del banco
        ld a,(IX+9)             ; T
        #ifdef NEXT_HUD_BACKGROUND
        or a
        jr nz,tileSource
        ; tile 0: la celda del HUD, en la misma posicion de su copia (paginada en $C000)
        ld a,(_nextBankC000)
        push af                 ; banco de $C000, se repone al final
        ld a,(IX+7)
        rrca
        rrca
        rrca
        and 3                   ; tercio
        add a,NEXT_HUD_BG_BANK
        call _SetBank           ; solo toca A
        ld a,d
        or %11000000
        ld h,a
        ld l,e                  ; hl = $C000 + linea * 256 + X * 8
        ld a,8
bgLoop:
        push hl
        push de
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        pop de
        pop hl
        inc d                   ; siguiente linea (+256) en Layer 2 y en la copia
        inc h
        dec a
        jr nz,bgLoop
        pop af
        call _SetBank
        jr closeWrite
tileSource:
        #endif
        push de
        ld d,64
        ld e,a
        DB $ED,$30              ; mul d,e: de = T * 64
        ld a,%11000000
        or d
        ld h,a
        ld l,e                  ; hl = $C000 + T * 64
        pop de
        ld a,8
tileLoop:
        push de
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        pop de
        inc d                   ; siguiente linea (+256)
        dec a
        jr nz,tileLoop
closeWrite:
        ld a,2                  ; cierra la escritura, Layer 2 visible
        ld bc,$123B
        out (c),a
        ENDP
    END ASM
End Sub

' Colores de la ULA sin brillo en RGB332 (paleta por defecto de Next)
Dim nextUlaColor(7) As UByte => {$00, $02, $A0, $A2, $14, $16, $B4, $B6}

' Sustituye a Border: el borde usa las entradas de papel de la ULA, que son transparentes para
' que los textos vayan sobre Layer 2, asi que se ve el color de respaldo ($4A); se pone ahi el color.
Sub NextBorder(colour As UByte)
    Border colour
    NextRegA($4A, nextUlaColor(colour And 7))
End Sub

' Juego de patrones de sprites que hay en la memoria de patrones (0 = S0, 1 = S1)
Dim nextSpritesLoaded As UByte = 0

' Sube a la memoria de patrones los NEXT_SPRITE_PATTERNS patrones (128 bytes cada uno) de S0 o S1.
Sub NextSpritesLoad(alt As UByte)
    Dim saved As UByte = GetBank()
    nextSpritesLoaded = alt
    SetBank(NEXT_SPRITE_BANK_S0 + alt)
    ASM
        PROC
        LOCAL uploadLoop, done
        ld bc,$303B             ; patron 0
        xor a
        out (c),a
        ld hl,$C000
        ld de,NEXT_SPRITE_PATTERNS * 128
        ld a,d
        or e
        jr z,done
        ld bc,$005B             ; puerto de patrones
uploadLoop:
        DB $ED,$90              ; outinb: out (c),(hl) e inc hl, sin tocar B
        dec de
        ld a,d
        or e
        jr nz,uploadLoop
done:
        ENDP
    END ASM
    SetBank(saved)
End Sub

' Inicializa Layer 2 (256x192) con la paleta de tiles, y los sprites: paleta de S0 y los
' patrones de S0 subidos a la memoria de patrones (16K = 128 patrones de 4 bits).
Sub NextGfxInit()
    NextRegA($12, NEXT_LAYER2_BANK)
    NextRegA($14, NEXT_GLOBAL_TRANSPARENCY)
    NextRegA($43, NEXT_PALETTE_LAYER2_FIRST)
    NextGfxLoadPalette(@nextPal_t0(0), 512, 0)
    CLS256(0)
    ShowLayer2(1)

    NextRegA($43, NEXT_PALETTE_SPRITES_FIRST)
    NextGfxLoadPalette(@nextPal_s0(0), 32, 0)
    #ifdef SPRITES_ALT_ENABLED
    NextGfxLoadPalette(@nextPal_s1(0), 32, 16)  ' sprites alternativos: desplazamiento de paleta 1
    #endif
    NextRegA($4B, 0)                    ' indice 0 transparente en sprites

    ' Textos (Print) de la ULA por encima de Layer 2: el papel de la ULA (entradas 16-31 de su
    ' paleta) es el color transparente, asi que solo se ve la tinta. El borde usa esas mismas
    ' entradas y muestra el color de respaldo ($4A), que pone NextBorder.
    Dim i As UByte
    NextRegA($43, 0)                    ' editar la primera paleta de la ULA
    NextRegA($40, 16)
    For i = 16 To 31
        NextRegA($41, NEXT_GLOBAL_TRANSPARENCY)
    Next i
    NextRegA($4A, 0)                    ' color de respaldo (borde) negro hasta el primer NextBorder
    NextRegA($15, %00001001)            ' sprites visibles, orden sprites, ULA, Layer 2
    NextSpritesLoad(0)
End Sub

' Muestra una pantalla a todo color de nextscreens.bas: info = @nextScr_<nombre>(0), con {banco, dir}
' de la paleta y de los 3 tercios comprimidos (dir en la ventana de $C000). La paleta va a la segunda
' paleta de Layer 2 (los tiles conservan la primera). Cada tercio se descomprime con el banco de datos
' en $C000 y su banco de Layer 2 en $0000 (MMU0/1): $6000-$BFFF es codigo. Con las interrupciones de
' la ROM (IM1, sin musica) no puede haber interrupciones mientras la ROM no esta en $0000 (saltan a
' $0038); con la musica (IM2) la rutina esta en el codigo y la musica sigue sonando.
Sub NextGfxShowScreen(info As UInteger)
    Dim k As UByte
    Dim saved As UByte = GetBank()
    ShowLayer2(0)                       ' oculta mientras cambian la paleta y los tercios: no se ven a medias
    SetBank(Peek(UByte, info))
    NextRegA($43, NEXT_PALETTE_LAYER2_SECOND)
    NextGfxLoadPalette(Peek(UInteger, info + 2), 512, 0)
    For k = 0 To 2
        SetBank(Peek(UByte, info + 4 + k * 4))
        #ifndef MUSIC_ENABLED
        ASM
        DI
        END ASM
        #endif
        NextGfxMapBank(NEXT_MMU_0000, NEXT_LAYER2_BANK + k)
        dzx0Standard(Peek(UInteger, info + 6 + k * 4), 0)
        NextRegA(NEXT_MMU_0000, $FF)          ' ROM de nuevo en $0000-$3FFF
        NextRegA(NEXT_MMU_0000 + 1, $FF)
        #ifndef MUSIC_ENABLED
        ASM
        EI
        END ASM
        #endif
    Next k
    SetBank(saved)
    ShowLayer2(1)
End Sub

#endif
