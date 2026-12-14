' Carga turbo del TZX (compilado con -D TURBO_LOAD): build.py copia dataLoader.bas a output/dataLoaderTurbo.bas
' cambiando load "" CODE por TurboLoad. Va al final de main.bas: asi queda por encima de $8000 (RAM no contenida).
' Lee bloques turbo sin cabecera a doble velocidad con una copia de LD-BYTES de la ROM en RAM.
' Bloque: direccion (2), longitud (2), datos y xor de todo lo anterior. Los tiempos de los pulsos
' (TZX_TURBO en build.py) van ligados a TL_DELAY y a los contadores de TL_BYTE.
' address 0: la direccion que trae el bloque (como load "" CODE sin direccion).
Sub Fastcall TurboLoad(address As UInteger)
    Asm
        push ix
        push hl
        pop ix
        ld a, i                 ; P/V = IFF2: estado de las interrupciones
        push af
        di
        call TL_BYTES
        ld a, (23624)           ; BORDCR: el borde de antes, como SA/LD-RET de la ROM
        rra
        rra
        rra
        and 7
        out (254), a
        pop af
        jp po, TL_NOEI
        ei
TL_NOEI:
        pop ix
        jp TL_END

#include "turboLoad.asm"
TL_END:
    End Asm
End Sub
