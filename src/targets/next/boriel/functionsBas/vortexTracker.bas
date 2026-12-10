' ----------------------------------------------------------------
' Musica AY (reproductor PT3 de Vortex Tracker) en Next. Igual que 128/vortexTracker.bas del 128K,
' pero el banco de musica se pagina en $C000 con la MMU (NextReg $56/$57) en vez del puerto $7FFD,
' y despues se deja el banco que habia (nextBankC000, de nextMemory.bas).
' El reproductor esta al principio del banco de musica ($C000): $C003 inicia una cancion (HL =
' direccion), $C005 toca la siguiente nota y $C008 la para.
' ----------------------------------------------------------------

Dim VortexTracker_Status As Ubyte = 0

Sub VortexTracker_Init()
    VortexTracker_Status = 0
End Sub

' Llama a la direccion del reproductor con el banco de musica paginado. HL = direccion; DE = cancion
' (solo la usa $C003, que la recibe en HL). Hay que llamarla sin interrupciones: desde la interrupcion
' (VortexTracker_NextNote) o entre DI y EI.
Sub Fastcall callVtAddress(address As Uinteger)
    Asm
        PROC
        LOCAL callhl
        ld (callhl+1),hl
        ld a,musicBank          ; banco de musica (definitions.bas)
        add a,a
        DB $ED,$92,$56          ; nextreg $56,a
        inc a
        DB $ED,$92,$57          ; nextreg $57,a
        ex de,hl                ; HL = cancion
        push ix
    callhl:
        call $1234              ; direccion del reproductor (automodificado)
        pop ix
        ld a,(_nextBankC000)    ; el banco que habia en $C000
        add a,a
        DB $ED,$92,$56          ; nextreg $56,a
        inc a
        DB $ED,$92,$57          ; nextreg $57,a
        ENDP
    End Asm
End Sub

Sub VortexTracker_Stop()
    VortexTracker_Status = 0
    Asm
        di
    End Asm
    callVtAddress($C008)
    Asm
        ei
    End Asm
End Sub

Sub Fastcall VortexTracker_Play(address As Uinteger)
    #ifdef MUSIC_TOGGLE_ENABLED
    if isMusicEnabled then
    #endif
        Asm
            di
            ex de,hl            ; DE = cancion
            ld hl,$C003
            call _callVtAddress
            ei
        End Asm
        VortexTracker_Status = 1
    #ifdef MUSIC_TOGGLE_ENABLED
    else
        VortexTracker_Stop()
    end if
    #endif
End Sub

' La llama la interrupcion (IM2Start) en cada fotograma
Sub Fastcall VortexTracker_NextNote()
    If not VortexTracker_Status Then Return
    callVtAddress($C005)
End Sub
