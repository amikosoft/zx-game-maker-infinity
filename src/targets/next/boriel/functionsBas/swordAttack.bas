' Golpe de espada: la bala que acaba de preparar shoot() (direccion de 8, sprite y posicion pegada al
' personaje) se convierte en un golpe que no se mueve: se desplaza 6 unidades (de 2 px) mas en su direccion, hasta el
' centro de la casilla de 16x16 de al lado, y dura SWORD_FRAMES frames (swordTimer; moveBullet no la mueve)
' o hasta que da a un enemigo (checkEnemyBullet, como la bala). Rompe los bloques rompibles de su zona.
if bulletDirection = BULLET_DIRECTION_RIGHT then
    bulletPositionX = bulletPositionX + 6
elseif bulletDirection = BULLET_DIRECTION_LEFT then
    bulletPositionX = bulletPositionX - 6
end if
if bulletDirectionVertical = BULLET_DIRECTION_DOWN then
    bulletPositionY = bulletPositionY + 6
elseif bulletDirectionVertical = BULLET_DIRECTION_UP then
    bulletPositionY = bulletPositionY - 6
end if
' fuera de la zona de juego: sobre el personaje (resta sin signo: por debajo del limite da la vuelta)
if cast(ubyte, bulletPositionX - PLAYER_BOUNDS_LEFT) > PLAYER_BOUNDS_RIGHT + 4 - PLAYER_BOUNDS_LEFT then bulletPositionX = protaX + 2
if cast(ubyte, bulletPositionY - PLAYER_BOUNDS_TOP) > PLAYER_BOUNDS_BOTTOM + 4 - PLAYER_BOUNDS_TOP then bulletPositionY = protaY + 2
swordTimer = SWORD_FRAMES

' sprite de la espada (sword.zxp) segun la direccion; en diagonal, el del lado
if bulletDirection = BULLET_DIRECTION_RIGHT then
    currentBulletSpriteId = SWORD_SPRITE_RIGHT_ID
elseif bulletDirection = BULLET_DIRECTION_LEFT then
    currentBulletSpriteId = SWORD_SPRITE_LEFT_ID
elseif bulletDirectionVertical = BULLET_DIRECTION_UP then
    currentBulletSpriteId = SWORD_SPRITE_UP_ID
else
    currentBulletSpriteId = SWORD_SPRITE_DOWN_ID
end if

#ifdef USE_BREAKABLE_TILE
    ' rompe el bloque rompible de la zona del golpe (8x8), con la misma comprobacion que la bala
    checkAndRemoveBreakableTile(checkBulletTileCollision(bulletPositionX, bulletPositionY))
#endif
