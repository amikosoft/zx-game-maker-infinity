' Disparo con mirilla (dentro de fireKey): no sale ninguna bala, se da el tiro justo donde esta la mirilla.
' Se usa la posicion de la bala durante una sola vuelta: moveEnemies la comprueba con cada enemigo
' (checkEnemyBullet: el centro de la mirilla dentro del enemigo) y screensFlow la quita despues.
#ifdef WEAPON_ENABLED
    if not hasWeapon then return
#endif
#ifdef AMMO_ENABLED
    if not currentAmmo then return
    currentAmmo = currentAmmo - 1
    #ifdef AMMO_MAGAZINE
        ammoReloadStart = PEEK(Uinteger, 23672) ' la recarga cuenta desde el ultimo disparo
    #endif
    printHud()
#endif

#ifdef IDLE_ENABLED
    protaLoopCounter = 0 ' que se vea el frame de disparo antes de volver al idle
    #ifdef OVERHEAD_VIEW
        if protaDirection = 8 then
            protaTile = PROTA_TILE_SHOOT_UP
        elseif protaDirection = 2 then
            protaTile = PROTA_TILE_SHOOT_DOWN
        elseif protaDirection = 1 then
            protaTile = PROTA_TILE_SHOOT_RIGHT
        else
            protaTile = PROTA_TILE_SHOOT_LEFT
        end if
    #else
        ' vista lateral: mira hacia el lado de la mirilla
        if crosshairX > protaX then
            protaDirection = 1
            protaTile = PROTA_TILE_SHOOT_RIGHT
        else
            protaDirection = 0
            protaTile = PROTA_TILE_SHOOT_LEFT
        end if
    #endif
#endif

bulletPositionX = crosshairX
bulletPositionY = crosshairY
crosshairTimer = CROSSHAIR_COOLDOWN ' cadencia con el disparo pulsado (crosshairCooldown)
BeepFX_Play(2)

#ifdef USE_BREAKABLE_TILE
    ' rompible que hay en el centro de la mirilla
    checkAndRemoveBreakableTile(GetTile((crosshairX + 1) >> 1, (crosshairY + 1) >> 1))
#endif

' x = 0 es "sin bala": pegada al borde izquierdo de la pantalla se comprueba una unidad a la derecha
if not bulletPositionX then bulletPositionX = 1
