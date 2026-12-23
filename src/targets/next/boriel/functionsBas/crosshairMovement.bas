' Mirilla (shootingMode = crosshair), en lugar de la lectura normal de teclas: la mirilla se mueve con las
' direcciones y el personaje tambien, salvo con el disparo pulsado (solo la mirilla).
' aimKeys: bits del joystick kempston (1 derecha, 2 izquierda, 4 abajo, 8 arriba, 16 disparo)
dim aimKeys as ubyte = 0
#ifdef CONSOLE_MODE
    if MultiKeys(KEYP) then aimKeys = 1
    if MultiKeys(KEYO) then aimKeys = aimKeys bOR 2
    if MultiKeys(KEYA) then aimKeys = aimKeys bOR 4
    if MultiKeys(KEYW) then aimKeys = aimKeys bOR 8
    if MultiKeys(KEYSPACE) then aimKeys = aimKeys bOR 16
#else
    if kempston then
        aimKeys = In(31)
    else
        if MultiKeys(keyArray(RIGHT)) then aimKeys = 1
        if MultiKeys(keyArray(LEFT)) then aimKeys = aimKeys bOR 2
        if MultiKeys(keyArray(DOWN)) then aimKeys = aimKeys bOR 4
        if MultiKeys(keyArray(UP)) then aimKeys = aimKeys bOR 8
        if MultiKeys(keyArray(FIRE)) then aimKeys = aimKeys bOR 16
    end if
#endif

if crosshairX = 255 then
    ' al entrar en la pantalla: encima del personaje
    crosshairX = protaX + 2
    crosshairY = PLAYER_BOUNDS_TOP
    if protaY > PLAYER_BOUNDS_TOP + 12 then crosshairY = protaY - 12
end if

' toda la zona de juego. Velocidad doble (crosshairSpeed): el paso se da dos veces
#ifdef CROSSHAIR_DOUBLE_SPEED
dim aimStep as ubyte
for aimStep = 0 to 1
#endif
if aimKeys bAND 1 then
    if crosshairX < PLAYER_BOUNDS_RIGHT + 4 then crosshairX = crosshairX + 1
end if
if aimKeys bAND 2 then
    if crosshairX > PLAYER_BOUNDS_LEFT then crosshairX = crosshairX - 1
end if
if aimKeys bAND 4 then
    if crosshairY < PLAYER_BOUNDS_BOTTOM + 4 then crosshairY = crosshairY + 1
end if
if aimKeys bAND 8 then
    if crosshairY > PLAYER_BOUNDS_TOP - 4 then crosshairY = crosshairY - 1
end if
#ifdef CROSSHAIR_DOUBLE_SPEED
next aimStep
#endif

#ifdef WEAPON_ENABLED
' sin el arma no se apunta: el personaje se mueve siempre
if not hasWeapon or not (aimKeys bAND 16) then
#else
if not (aimKeys bAND 16) then
#endif
    if aimKeys bAND 2 then leftKey(1)
    if aimKeys bAND 1 then rightKey(1)

    #ifdef JUMP_CONTINUOUS
        upKey()
    #else
        #ifdef CONSOLE_MODE
            #ifdef SIDE_VIEW
                ' boton de salto aparte
                if MultiKeys(KEYQ) then
                    upKey()
                elseif aimKeys bAND 8 then
                    goUp(1)
                end if
            #else
                if aimKeys bAND 8 then upKey()
            #endif
        #else
            if aimKeys bAND 8 then upKey()
        #endif
        if aimKeys bAND 4 then downKey()
    #endif
end if

if aimKeys bAND 16 then fireKey()
