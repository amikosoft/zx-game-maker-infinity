const BURST_SPRITE_ID as ubyte = 32 ' frame 31 de la hoja: explosion de enemigos
const BULLET_SPEED as ubyte = 2 ' unidades de 2 pixels por vuelta

Function checkBulletTileCollision(posx as ubyte, posy as ubyte) as ubyte

    dim tile as ubyte = 0

    ' bala de 8x8: 4x4 unidades; se miran sus esquinas
    for c=0 to 3 step 3
        for l=0 to 3 step 3
            tile = isSolidTileByColLin((posx+c) >> 2, (posy+l) >> 2)
            if tile then return tile
        next l
    next c

    return tile
End Function

#ifdef SHOOTING_ENABLED
    sub moveBullet()
        if not bulletPositionX then return

        #ifdef SWORD_ENABLED
            ' golpe de espada: velocidad 0, dura swordTimer frames (sin chocar con paredes)
            if swordTimer then
                swordTimer = swordTimer - HALF_LOOP
                if not swordTimer then resetBullet()
                return
            end if
        #endif
        
    #ifdef BULLET_BOOMERANG
        if bulletDirection = BULLET_DIRECTION_BOOMERANG Then
            bulletPositionX = bulletPositionX + (sgn((protaX+2) - bulletPositionX)*BULLET_SPEED)
            bulletPositionY = bulletPositionY + (sgn((protaY+2) - bulletPositionY)*BULLET_SPEED)
            if bulletPositionX >= protaX and bulletPositionX <= (protaX+8) Then
                if bulletPositionY >= protaY and bulletPositionY <= (protaY+8) Then
                    resetBullet()
                    
                    #ifdef AMMO_ENABLED
                    #ifndef AMMO_MAGAZINE
                        ' con cargador no se recupera: cada lanzamiento gasta
                        currentAmmo = currentAmmo + 1
                        printHud()
                    #endif
                    #endif
                    Return
                end if
            End if
        else
        #endif
        ' desplazamiento de bala
        if bulletDirection = BULLET_DIRECTION_RIGHT then
            if bulletPositionX > bulletEndPositionX then
                #ifdef BULLET_BOOMERANG
                    bulletDirection = BULLET_DIRECTION_BOOMERANG
                    bulletPositionX = bulletEndPositionX
                #else
                    resetBullet()
                    return
                #endif
            Else
                bulletPositionX = bulletPositionX + BULLET_SPEED
            end if
        elseif bulletDirection = BULLET_DIRECTION_LEFT then
            if bulletPositionX < bulletEndPositionX then
                #ifdef BULLET_BOOMERANG
                    bulletDirection = BULLET_DIRECTION_BOOMERANG
                    bulletPositionX = bulletEndPositionX
                #else
                    resetBullet()
                    return
                #endif
            else
                bulletPositionX = bulletPositionX - BULLET_SPEED
            end if
        end if
        
        ' #ifdef SHOOT_ALL
        #ifdef BULLET_BOOMERANG
        if bulletDirection <> BULLET_DIRECTION_BOOMERANG then
        #endif
            if bulletDirectionVertical = BULLET_DIRECTION_DOWN then
                if bulletPositionY > bulletEndPositionY then
                    #ifdef BULLET_BOOMERANG
                        bulletDirection = BULLET_DIRECTION_BOOMERANG
                        bulletPositionY = bulletEndPositionY
                    #else
                        resetBullet()
                        return
                    #endif
                else
                    bulletPositionY = bulletPositionY + BULLET_SPEED
                end if
            elseif bulletDirectionVertical = BULLET_DIRECTION_UP then
                if bulletPositionY < bulletEndPositionY then
                    #ifdef BULLET_BOOMERANG
                        bulletDirection = BULLET_DIRECTION_BOOMERANG
                        bulletPositionY = bulletEndPositionY
                    #else
                        resetBullet()
                        return
                    #endif
                else
                    bulletPositionY = bulletPositionY - BULLET_SPEED
                end if
            end if
        #ifdef BULLET_BOOMERANG
        end if
        #endif
        
        ' #ifdef BULLET_BOOMERANG
        '     #ifdef BULLET_ANIMATION
        '         if currentBulletSpriteId = BULLET_SPRITE_RIGHT_ID Then
        '             currentBulletSpriteId = BULLET_SPRITE_LEFT_ID
        '         Else
        '             currentBulletSpriteId = BULLET_SPRITE_RIGHT_ID
        '         End if
        '     #endif
        ' #endif

        #ifdef BULLET_ANIMATION
            currentBulletSpriteId = BULLET_SPRITE_RIGHT_ID + (enemiesFrame band 1)
        #endif
        
        #ifdef BULLET_COLLISIONS
            dim tileCollision as ubyte = checkBulletTileCollision(bulletPositionX, bulletPositionY)
            if tileCollision Then
                #ifdef USE_BREAKABLE_TILE
                    checkAndRemoveBreakableTile(tileCollision)
                #endif
                
                #ifdef BULLET_BOOMERANG
                    bulletDirection = BULLET_DIRECTION_BOOMERANG
                #else
                    resetBullet()
                #endif
            end if
        #endif
        
        #ifdef BULLET_BOOMERANG
        End If
        #endif
    end sub
#endif

#ifdef BULLET_ENEMIES
    Function moveEnemyBullet(bulletId as ubyte) as ubyte
        ' bulletId = enemyId de moveEnemies; los datos se leen en enemyBulletPtr
        Dim localBulletX as byte = PEEK(Byte, enemyBulletPtr + 0)
        if Not localBulletX Then Return 0
                
        Dim localBulletY as byte = PEEK(Byte, enemyBulletPtr + 1)

        #ifdef BULLET_ENEMIES_DIRECTION_AIMED
            ' Bresenham: cada paso avanza 1 en el eje con mas distancia y en el otro cuando toca
            Dim bulletDx as byte = PEEK(Byte, enemyBulletPtr + 4)
            Dim bulletDy as byte = PEEK(Byte, enemyBulletPtr + 5)
            Dim bulletErr as byte = PEEK(Byte, enemyBulletPtr + 6)
            Dim bulletStep as ubyte

            for bulletStep = 1 to BULLET_ENEMIES_SPEED
                Dim bulletErrOld as byte = bulletErr
                ' equivale a 2*err >= dy y 2*err <= dx sin desbordar el byte
                if bulletErrOld >= bulletDy - bulletErrOld then
                    bulletErr = bulletErr + bulletDy
                    localBulletX = localBulletX + PEEK(Byte, enemyBulletPtr + 2)
                end if
                if bulletErrOld <= bulletDx - bulletErrOld then
                    bulletErr = bulletErr + bulletDx
                    localBulletY = localBulletY + PEEK(Byte, enemyBulletPtr + 3)
                end if
            next bulletStep

            POKE Byte enemyBulletPtr + 6, bulletErr

            if PEEK(Byte, enemyBulletPtr + 2) then
                if localBulletX >= PLAYER_BOUNDS_RIGHT or localBulletX <= PLAYER_BOUNDS_LEFT then
                    POKE Byte enemyBulletPtr + 0, 0
                    return 0
                end if
            end if

            if PEEK(Byte, enemyBulletPtr + 3) then
                if localBulletY >= PLAYER_BOUNDS_BOTTOM or localBulletY <= PLAYER_BOUNDS_TOP then
                    POKE Byte enemyBulletPtr + 0, 0
                    return 0
                end if
            end if
        #else
            Dim localBulletDirection as byte = PEEK(Byte, enemyBulletPtr + 2) * BULLET_ENEMIES_SPEED
            Dim localBulletDirectionY as byte = PEEK(Byte, enemyBulletPtr + 3) * BULLET_ENEMIES_SPEED
            
            if localBulletDirection then
                localBulletX = localBulletX + localBulletDirection
                if localBulletX >= PLAYER_BOUNDS_RIGHT or localBulletX <= PLAYER_BOUNDS_LEFT then
                    POKE Byte enemyBulletPtr + 0, 0
                    return 0
                end if
            end if

            if localBulletDirectionY then
                localBulletY = localBulletY + localBulletDirectionY
                if localBulletY >= PLAYER_BOUNDS_BOTTOM or localBulletY <= PLAYER_BOUNDS_TOP then
                    POKE Byte enemyBulletPtr + 0, 0
                    return 0
                end if
            end if
        #endif

        ' desplazamiento de bala
        ' #ifdef BULLET_ENEMIES_DIRECTION_HORIZONTAL
        '     if localBulletDirection = BULLET_DIRECTION_RIGHT then
        '         if localBulletX >= PLAYER_BOUNDS_RIGHT then
        '             enemyBullets(bulletId, 0) = 0
        '             return 0
        '         end if
        '         localBulletX = localBulletX + BULLET_ENEMIES_SPEED
        '     elseif localBulletDirection = BULLET_DIRECTION_LEFT then
        '         if localBulletX <= PLAYER_BOUNDS_LEFT then
        '             enemyBullets(bulletId, 0) = 0
        '             return 0
        '         end if
        '         localBulletX = localBulletX - BULLET_ENEMIES_SPEED
        '     end if
        ' #endif
        ' #ifdef BULLET_ENEMIES_DIRECTION_VERTICAL
        '     if localBulletDirection = BULLET_DIRECTION_DOWN then
        '         if localBulletY >= PLAYER_BOUNDS_BOTTOM then
        '             enemyBullets(bulletId, 0) = 0
        '             return 0
        '         end if
        '         localBulletY = localBulletY + BULLET_ENEMIES_SPEED
        '     elseif localBulletDirection = BULLET_DIRECTION_UP
        '         if localBulletY <= PLAYER_BOUNDS_TOP then
        '             enemyBullets(bulletId, 0) = 0
        '             return 0
        '         end if
        '         localBulletY = localBulletY - BULLET_ENEMIES_SPEED
        '     end if
        ' #endif
        
        #ifdef BULLET_ENEMIES_COLLIDE
            if checkBulletTileCollision(localBulletX, localBulletY) Then 
                POKE Byte enemyBulletPtr + 0, 0
                return 0
            end if
        #endIf

        POKE Byte enemyBulletPtr + 0, localBulletX
        POKE Byte enemyBulletPtr + 1, localBulletY

        #ifdef BULLET_COLLIDE_BULLET
            if bulletPositionX then
                dim bulletCollideBullet as ubyte = 1

                if (localBulletY + 4) < bulletPositionY or localBulletY > (bulletPositionY + 4) then bulletCollideBullet = 0
                if (localBulletX + 4) < bulletPositionX or localBulletX > (bulletPositionX + 4) then bulletCollideBullet = 0

                if bulletCollideBullet Then
                    POKE Byte enemyBulletPtr + 0, 0
                    resetBullet()
                    return 0
                end if
            end if
        #endif

        'colision con el player si es de enemigo
        if (localBulletX + 2) < protaX or localBulletX > (protaX + 8) then Return 1
        if (localBulletY + 2) < protaY or localBulletY > (protaY + 8) then Return 1

        POKE Byte enemyBulletPtr + 0, 0
        decrementLife()

        return 0
    end function
#endif

#ifdef USE_BREAKABLE_TILE
    sub checkAndRemoveBreakableTile(tile as ubyte)
        if tile = BREAKABLE_TILE then
            BeepFX_Play(0)
            #ifdef BREAKABLE_INDIVIDUAL
                ' arcade (breakableIndividualArcade): se rompen solo los tiles que toca la bala / espada (la
                ' pantalla no guarda su estado: al reiniciarla vuelven todos)
                dim brCol, brLin as ubyte
                for brCol = bulletPositionX >> 2 to (bulletPositionX + 3) >> 2
                    for brLin = bulletPositionY >> 2 to (bulletPositionY + 3) >> 2
                        if GetTile(brCol, brLin) = BREAKABLE_TILE then
                            #ifdef SCREEN_ATTRIBUTES
                                #ifdef SCREEN_TILE_ENABLED
                                    #ifdef SCREEN_BACKGROUND_ENABLED
                                        SetTileChecked(currentTileBackground, currentScreenBackground, brCol, brLin)
                                    #else
                                        SetTileChecked(currentTileBackground, BACKGROUND_ATTRIBUTE, brCol, brLin)
                                    #endif
                                #else
                                    #ifdef SCREEN_BACKGROUND_ENABLED
                                        SetTileChecked(0, currentScreenBackground, brCol, brLin)
                                    #else
                                        SetTileChecked(0, BACKGROUND_ATTRIBUTE, brCol, brLin)
                                    #endif
                                #endif
                            #else
                                SetTileChecked(0, BACKGROUND_ATTRIBUTE, brCol, brLin)
                            #endif
                            clearMapCell(brCol, brLin) ' para que no vuelva a salir al repintar
                        end if
                    next brLin
                next brCol
                #ifdef BREAKABLE_COMPLETES_SCREEN
                    ' completa la pantalla al romper el ultimo rompible
                    for tmpX = SKIP_WIDTH_SIZE to SKIP_WIDTH_SIZE + screenWidth - 1
                        for tmpY = SKIP_HEIGHT_SIZE to SKIP_HEIGHT_SIZE + screenHeight - 1
                            if GetTile(tmpX, tmpY) = BREAKABLE_TILE then return
                        next tmpY
                    next tmpX
                #endif
            #else
                clearScreenObject(SCREEN_OBJECT_BREAKABLE_INDEX)
                removeTilesFromScreen(BREAKABLE_TILE)
            #endif
            #ifdef BREAKABLE_COMPLETES_SCREEN
                ' como al matar a todos los enemigos: pantalla completada y sin muro de enemigos
                screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                removeEnemyDoorTiles
            #endif
        end if
    end sub
#EndIf

sub resetBullet()
    bulletPositionX = 0
    bulletPositionY = 0
    bulletDirection = 0
    #ifdef SWORD_ENABLED
        swordTimer = 0
    #endif
end sub

#ifdef SCREEN_BOSSENERGY_ENABLED
    ' Mata a todos los enemigos de la pantalla menos las plataformas (que siguen visibles y moviendose)
    ' Mismo criterio de plataforma que allEnemiesKilled
    sub killBossScreenEnemies()
        For enemyBoss=0 To enemiesScreen - 1
            #ifdef ENEMIES_PLATFORM_ENABLED
                if decompressedEnemiesScreen(enemyBoss, ENEMY_PLATFORM) then continue for
            #endif
            decompressedEnemiesScreen(enemyBoss, ENEMY_ALIVE) = 0
        next enemyBoss
    end sub
#endif

sub damageEnemy(enemyToKill as Ubyte)
    #ifdef SCREEN_BOSSENERGY_ENABLED
    if bossCurEnergy > 0 then
        bossCurEnergy = bossCurEnergy - 1

        #ifdef HUD_ENEMIES_ENERGY_BAR      
            printEnergyBar(bossCurEnergy, bossTotalEnergy, HUD_ENEMY_ENERGY_BAR_X, HUD_ENEMY_ENERGY_BAR_Y, HUD_ENERGY_BAR_FULL_COLOR)
        #endif

        if bossCurEnergy = 0 then
           #ifdef FINAL_SCREEN_ENABLED
                #ifndef ARCADE_MODE
                    ' en arcade el boss final tambien muestra la llave: el juego acaba al cogerla
                    if currentScreen = FINAL_SCREEN then ending()

                    #ifdef BOSS_MUSIC
                        ' se acaba la musica del jefe: sin musica, como no_music (la siguiente pantalla con musica la vuelve a poner)
                        VortexTracker_Stop()
                        musicPlayed = 0
                    #endif        
                #endif
            #else
                #ifdef FINAL_BOSS_DARKNESS
                    ' jefe final con finalBossMode darkness: no se gana, se apagan todas las pantallas
                    if currentScreen = FINAL_SCREEN then
                        #include "functionsBas/gameDarkness.bas"
                    end if
                #endif
                #ifdef BOSS_MUSIC
                    ' se acaba la musica del jefe: sin musica, como no_music (la siguiente pantalla con musica la vuelve a poner)
                    VortexTracker_Stop()
                    musicPlayed = 0
                #endif
            #endif

            killBossScreenEnemies()

            screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED

            #ifdef SHOULD_KILL_ENEMIES
                removeEnemyDoorTiles
            #endif

            #ifdef ARCADE_MODE
                ' arcade: matar al boss (o al boss final) muestra la llave de pasar de pantalla, como coger todos los items
                showArcadeKey()
            #endif

            BeepFX_Play(0)
        else
            #ifdef BOSS_INVINCIBLE_LOOPS_ENABLED
                bossInvincible = BOSS_INVINCIBLE_LOOPS
            #endif
            
            BeepFX_Play(1)
        end if
    #ifdef ENEMIES_ROTATION_BOSS
    end if
    ' rotacion: el golpe tambien baja la vida del enemigo (al morir entra el siguiente de la lista). Si ha
    ' acabado con el jefe, killBossScreenEnemies ya los ha dejado a 0 y se sale abajo (alive < 1).
    ' Mientras el jefe vive (bossCurEnergy > 0) no se pinta la barra ni el sonido del enemigo
    #else
    else
    #endif
    #endif
        #ifdef ENEMIES_SLOW_DOWN
            decompressedEnemiesScreen(enemyToKill, ENEMY_ALIVE) = -50
            decompressedEnemiesScreen(enemyToKill, ENEMY_SPEED) = 0
            
            #ifdef HISCORE_ENABLED
                score = score + 5
                If score > hiScore Then
                    hiScore = score
                End If
                printHud()
            #endif
            
            BeepFX_Play(1)
        #else
            dim alive as ubyte = decompressedEnemiesScreen(enemyToKill, ENEMY_ALIVE)
            if alive < 1 then return
            
            alive = alive - 1

            #ifdef HUD_ENEMIES_ENERGY_BAR      
            #ifdef ENEMIES_ROTATION_BOSS
            if not bossCurEnergy then
            #endif
                ' printEnergyBar(alive, 8, 22, 21)
                #ifdef ENEMIES_RESPAWN_IN_SCREEN_ENABLED
                    printEnergyBar(alive, enemiesInitialLife(enemyToKill), HUD_ENEMY_ENERGY_BAR_X, HUD_ENEMY_ENERGY_BAR_Y, HUD_ENERGY_BAR_FULL_COLOR)
                #Else
                    printEnergyBar(alive, ENEMIES_MAX_ENERGY, HUD_ENEMY_ENERGY_BAR_X, HUD_ENEMY_ENERGY_BAR_Y, HUD_ENERGY_BAR_FULL_COLOR)
                #EndIf
                messageLoopCounter = MESSAGE_LOOPS_VISIBLE
            #ifdef ENEMIES_ROTATION_BOSS
            end if
            #endif
            #endif
            
            #ifdef HISCORE_ENABLED
                score = score + 5
                If score > hiScore Then
                    hiScore = score
                End If
                printHud()
            #endif
            
            decompressedEnemiesScreen(enemyToKill, ENEMY_ALIVE) = alive
            if not alive then
                ' enemySpriteTempTile(enemyToKill) = 0
                decompressedEnemiesScreen(enemyToKill, ENEMY_ALIVE) = -99
                #ifdef ENEMIES_ROTATION_BOSS
                    if not bossCurEnergy then BeepFX_Play(0)
                #else
                    BeepFX_Play(0)
                #endif
                
                #ifdef DROP_ENABLED
                    dim eneX as ubyte = decompressedEnemiesScreen(enemyToKill, ENEMY_CURRENT_COL) >> 2
                    dim eneY as ubyte = decompressedEnemiesScreen(enemyToKill, ENEMY_CURRENT_LIN) >> 2

                    if enemiesFrame band 2 = 2 Then
                        #ifdef DROP_DRAW_SIMPLE
                            'drawDrop(eneX, eneY)
                            for tx=eneX to (eneX + 1)
                                for ty=eneY to (eneY + 1)
                                    #ifdef SCREEN_TILE_ENABLED
                                        if GetTile(tx, ty) = currentTileBackground Then 
                                            SetTileChecked(DROP_TILE, tileAttrWithBackground(DROP_TILE), tx, ty)
                                        end if
                                    #Else
                                        if not GetTile(tx, ty) Then 
                                            SetTileChecked(DROP_TILE, tileAttrWithBackground(DROP_TILE), tx, ty)
                                        end if
                                    #endif
                                next ty
                            next tx
                        #else
                            if not GetTile(eneX, eneY) Then
                                #ifdef SCREEN_ATTRIBUTES
                                    SetTileChecked(DROP_TILE, tileAttrWithBackground(DROP_TILE), eneX, eneY)
                                #else
                                    SetTileChecked(DROP_TILE, attrSet(DROP_TILE), eneX, eneY)
                                #endif
                            End if
                        #endif
                    End if

                    Draw2x2Sprite(BURST_SPRITE_ID, eneX << 2, eneY << 2)
                #else
                    Draw2x2Sprite(BURST_SPRITE_ID, decompressedEnemiesScreen(enemyToKill, ENEMY_CURRENT_COL), decompressedEnemiesScreen(enemyToKill, ENEMY_CURRENT_LIN))
                #endif
                
                ' si ambos estan definidos
                #ifdef ENEMIES_NOT_RESPAWN_ENABLED
                    #ifdef SHOULD_KILL_ENEMIES
                        ' if not screensStatus(currentScreen) then
                        if allEnemiesKilled() then
                            screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                            removeEnemyDoorTiles
                        end if
                        ' end if
                    #endif
                #endif
                
                ' si solo uno esta definido
                #ifndef ENEMIES_NOT_RESPAWN_ENABLED
                    #ifdef SHOULD_KILL_ENEMIES
                        ' if not screensStatus(currentScreen) then
                        if allEnemiesKilled() then
                            screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                            removeEnemyDoorTiles
                        end if
                        ' end if
                    #endif
                #endif
                
                #ifndef SHOULD_KILL_ENEMIES_ENABLED
                    #ifdef ENEMIES_NOT_RESPAWN_ENABLED
                        ' if not screensStatus(currentScreen) then
                        if allEnemiesKilled() then
                            screensStatus(currentScreen) = SCREEN_STATUS_COMPLETED
                            removeEnemyDoorTiles
                        end if
                        ' end if
                    #endif
                #endif
            else
                #ifdef ENEMIES_ROTATION_BOSS
                    if not bossCurEnergy then BeepFX_Play(1)
                #else
                    BeepFX_Play(1)
                #endif
            end if
        #endif
    #ifdef SCREEN_BOSSENERGY_ENABLED
    #ifndef ENEMIES_ROTATION_BOSS
    end if
    #endif
    #endif
end sub