' Los fx estan siempre al principio del banco del juego (siempre paginado): no hay que cambiar de banco
Sub Fastcall BeepFX_Play(Sound As Ubyte)
    ASM
        push ix ; Guardamos ix
        ld [49153],a ; Cargamos el sonido a reproducir
        call 49152 ; Reproducimos el sonido
        pop ix ; Recuperamos ix
    End ASM
End Sub

#ifdef NEW_BEEPER_PLAYER
    Sub Fastcall BeepFX_NextNote()
        ASM
            call 49169 ; Siguiente nota
        End ASM
    End Sub
    
    Sub Fastcall BeepFX_Reset()
        ASM
            call 49361 ; Reset
        End ASM
    End Sub
#endif
