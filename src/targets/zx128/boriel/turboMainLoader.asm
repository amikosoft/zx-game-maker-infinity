; Cargador turbo de main para el TZX experimental (<juego>-turbo-experimental.tzx).
; El cargador BASIC lo carga en $C000 (banco 0, RAM no contenida) con LOAD ""CODE y lo arranca con
; RANDOMIZE USR 49152: carga main en turbo (el bloque trae su direccion, 24576) y salta a el.
    org 49152

    ld ix, 0
    di
    call TL_BYTES
    jp nc, 0                ; error de carga: reinicia, como haria un fallo de cinta sin vuelta atras
    ld a, (23624)           ; BORDCR: el borde de antes
    rra
    rra
    rra
    and 7
    out (254), a
    ei
    jp 24576

#include "functionsBas/turboLoad.asm"
