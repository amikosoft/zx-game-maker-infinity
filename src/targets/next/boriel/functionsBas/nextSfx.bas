' Efectos de sonido de Next en el segundo AY (TurboSound): la musica (Vortex Tracker) sigue en el primero,
' asi que suenan tambien con musica y no paran el juego como el beeper (la ROM de 48K ni siquiera esta en
' $0000 en Next). Canal A con la envolvente \___ (decae sola hasta el silencio): solo hay que escribir los
' registros una vez. tone = periodo de tono del AY (1.75 MHz / (16 * frecuencia)); envelope = periodo de la
' envolvente (duracion = envelope * 4096 / 1.75 MHz, unos 2.3 ms por unidad)
' (va detras de la tabla IM2 alineada de im2.bas para no empujarla de pagina)
Sub Fastcall nextSfx(tone As UInteger, envelope As UInteger)
    ASM
        PROC
        LOCAL regs, regLoop
        pop bc                  ; direccion de vuelta
        pop de                  ; envelope
        push bc
        ld (regs),hl            ; R0-R1: tono del canal A
        ld (regs+11),de         ; R11-R12: periodo de la envolvente
        di                      ; la musica escribe en el AY seleccionado: que no entre en medio
        ld bc,$243B             ; NextReg $08: TurboSound activado (bit 1)
        ld a,$08
        out (c),a
        inc b
        in a,(c)
        or %00000010
        out (c),a
        dec b                   ; NextReg $09: segundo AY en mono (bit 6), el canal A por los dos lados
        ld a,$09
        out (c),a
        inc b
        in a,(c)
        or %01000000
        out (c),a
        ld bc,$FFFD
        ld a,%11111110          ; selecciona el segundo AY
        out (c),a
        ld hl,regs
        xor a
regLoop:
        ld b,$FF                ; registro a
        out (c),a
        ld b,$C0                ; outi decrementa B antes: valor en $BFFD
        outi
        inc a
        cp 14                   ; R13 (forma) al final: reinicia la envolvente
        jr nz,regLoop
        ld b,$FF
        ld a,%11111111          ; vuelve al primer AY (el de la musica)
        out (c),a
        ei
        ret
regs:
        DEFB 0,0, 0,0, 0,0, 0   ; R0-R5 tonos, R6 ruido
        DEFB %00111110          ; R7: solo el tono del canal A
        DEFB $10, 0, 0          ; R8: canal A con envolvente; R9-R10 canales B y C callados
        DEFB 0,0                ; R11-R12 envolvente
        DEFB 0                  ; R13: forma \___
        ENDP
    END ASM
End Sub
