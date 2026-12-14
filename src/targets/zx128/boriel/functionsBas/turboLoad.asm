; Nucleo de la carga turbo: una copia de LD-BYTES de la ROM con los bits a doble velocidad.
; Lo usan TurboLoad (turboLoad.bas) y el cargador turbo de main (turboMainLoader.asm, TZX experimental).
; Entrada: IX = direccion (0: la que trae el bloque), interrupciones desactivadas.
; Bloque: direccion (2), longitud (2), datos y xor de todo lo anterior. Salida: carry si la carga es correcta.
; Los tiempos de los pulsos (TZX_TURBO en build.py) van ligados a TL_DELAY y a los contadores de TL_BYTE.

TL_BYTES:
    ld a, 15
    out (254), a
    in a, (254)
    rra
    and 32
    or 2
    ld c, a
    cp a
TL_BREAK:
    ret nz
TL_START:
    call TL_EDGE1
    jr nc, TL_BREAK
    ld hl, 32               ; espera corta (la ROM espera 1 s): el tono guia es mas corto
TL_WAIT:
    djnz TL_WAIT
    dec hl
    ld a, h
    or l
    jr nz, TL_WAIT
    call TL_EDGE2
    jr nc, TL_BREAK
    ld h, 192               ; 64 pares de tono guia (la ROM pide 256)
TL_LEADER:
    ld b, 156
    call TL_EDGE2
    jr nc, TL_BREAK
    ld a, 198
    cp b
    jr nc, TL_START
    inc h
    jr nz, TL_LEADER
TL_SYNC:
    ld b, 201
    call TL_EDGE1
    jr nc, TL_BREAK
    ld a, b
    cp 212
    jr nc, TL_SYNC
    call TL_EDGE1
    ret nc
    ld a, c
    xor 3
    ld c, a
    ld h, 0                 ; xor de comprobacion
    call TL_BYTE
    ret nc
    ld e, l
    call TL_BYTE
    ret nc
    ld d, l
    ld a, ixh
    or ixl
    jr nz, TL_LENGTH
    push de
    pop ix
TL_LENGTH:
    call TL_BYTE
    ret nc
    ld e, l
    call TL_BYTE
    ret nc
    ld d, l
TL_LOOP:
    call TL_BYTE
    ret nc
    ld (ix+0), l
    inc ix
    dec de
    ld a, d
    or e
    jr nz, TL_LOOP
    call TL_BYTE
    ret nc
    ld a, h
    cp 1                    ; carry si el xor es 0
    ret

TL_BYTE:
    ld l, 1
    ld b, 193               ; primer bit: compensa el codigo entre bytes
TL_BITS:
    call TL_EDGE2
    ret nc
    ld a, 203
    cp b
    rl l
    ld b, 191
    jr nc, TL_BITS
    ld a, h
    xor l
    ld h, a
    scf
    ret

TL_EDGE2:
    call TL_EDGE1
    ret nc
TL_EDGE1:
    ld a, 11                ; TL_DELAY (la ROM usa 22)
TL_DELAY:
    dec a
    jr nz, TL_DELAY
    and a
TL_SAMPLE:
    inc b
    ret z
    ld a, 127
    in a, (254)
    rra
    ret nc
    xor c
    and 32
    jr z, TL_SAMPLE
    ld a, c
    cpl
    ld c, a
    and 7
    or 8
    out (254), a
    scf
    ret
