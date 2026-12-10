' ----------------------------------------------------------------
' This file is released under the MIT License
'
' Copyleft (k) 2023
' by Juan Segura (a.k.a. Duefectu) <http://zx.duefectucorp.com>
'
' Mode 2 interrupt handling library
' ----------------------------------------------------------------

#ifndef __LIBRARY_IM2__

REM Avoid recursive / multiple inclusion

#define __LIBRARY_IM2__


' ----------------------------------------------------------------
' IM2Start configures and initialises the interrupt service.
' At each interruption the address "callBack" shall be called.
' When this service is activated, the FRAMES counter and the
' PAUSE and INKEY$ instructions no longer work correctly.
' Not working with "INVES +" models
'
' Sample of use:
' IM2Start(@MyIM2Routine)   ' Use @<name>
' SUB MyIM2Routine()
'   ' Do something not too complicated
' END SUB
'
' Parameters:
'     callback (UInteger): Address to jump on every interrupt
' ----------------------------------------------------------------
sub IM2Start(callBack AS UInteger)
ASM
    PROC
    LOCAL IM2_Table, IM2_Tick, IM2_Tick_End, IM2_End, IM2_CallBack

    ld [IM2_CallBack],hl

    ; Tabla completa de 257 bytes: el Next (y CSpect) no garantizan $FF en el bus al
    ; vectorizar, asi que cualquier byte debe llevar a IM2_Tick. Todas las entradas valen
    ; V = T+1 (T = pagina de la tabla) y IM2_Tick esta justo en $VVVV.
    di              ; Disable interrupts
    ld hl,IM2_Table
    ld a,h
    ld i,a
    inc a
    ld (hl),a
    ld d,h
    ld e,1
    ld bc,256
    ldir

    im 2            ; Set interrupt mode to 2
    ei              ; Enable interrupts
    jp IM2_End      ; Jump to the end to exit

    ALIGN 256
IM2_Table:
    DEFS 257
    DEFS IM2_Table/256  ; hasta (T+1)*256 + (T+1)

    ; Here you will jump at every interrupt
IM2_Tick:
    ; Save all registers
    push af
    push hl
    push bc
    push de
    push ix
    push iy
    exx
    ex af, af'
    push af
    push hl
    push bc
    push de

#ifdef DEMO_MODE_ENABLED
    ld hl,(23672)         ; contador FRAMES de la ROM (el modo demo mide el tiempo con el)
    inc hl
    ld (23672),hl
#endif

    ld hl,IM2_Tick_End    ; Set return address
    push hl
    ld hl,[IM2_CallBack]  ; Jump to callBack routine
    jp [hl]

IM2_Tick_End:
    ; Restore registers
    pop de
    pop bc
    pop hl
    pop af
    ex af, af'
    exx
    pop iy
    pop ix
    pop de
    pop bc
    pop hl
    pop af

    ei              ; Enable interrupts
    reti            ; Return from interrupt


IM2_CallBack:       ; CallBack address
    DW 0

IM2_End:
    ENDP
END ASM
end sub


' ----------------------------------------------------------------
' IM2Stop stops the interrupt service and restores ROM interrupts
' ----------------------------------------------------------------
sub IM2Stop()
ASM
    di              ; Disable interrupts
    im 1            ; Set interrupt mode 1 (ROM)
    ei              ; Enable interrupts
END ASM
end sub
#endif