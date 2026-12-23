' Sub drawSprites()
    #ifdef DEMO_MODE_ENABLED
    If protaY < MAX_SCREEN_BOTTOM_PRINT and not demoActive Then
    #else
    If protaY < MAX_SCREEN_BOTTOM_PRINT Then
    #endif
        #ifdef LANTERN_HALO
            ' halo con linterna en pantalla oscura: todos los frames, aunque el sprite no se pinte (invencibilidad)
            if screenIsDark and lanternOn then drawSpriteWithHalo(0)
        #endif
        #ifdef LIVES_MODE_GRAVEYARD
            #ifdef ENERGY_ENABLED
                If not currentEnergy or Not invincible Or invincible bAnd 2 Then
                    #ifdef SPRITES_COLOR_ENABLED
                        #ifdef PLAYER_COLOR_ENABLED
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, PLAYER_COLOR)
                        #Else
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, backgroundAttr())
                        #endif
                    #Else
                        Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
                    #endif
                End If
            #else
                #ifdef SPRITES_COLOR_ENABLED
                    #ifdef PLAYER_COLOR_ENABLED
                        drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, PLAYER_COLOR)
                    #Else
                        drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, backgroundAttr())
                    #endif
                #Else
                    Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
                #endif
            #endif
        #else
            If not currentLife or Not invincible Or (invincible bAnd 2) Then
                #ifdef SPRITES_COLOR_ENABLED
                    #ifdef PLAYER_COLOR_ENABLED
                        drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, PLAYER_COLOR)
                    #Else
                        drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, backgroundAttr())
                    #endif
                #Else
                    Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
                #endif
            End If
        #endif
    End If
    
    #ifdef CROSSHAIR_ENABLED
        ' mirilla: 2 sprites (crosshair.zxp), apuntando y disparando (al principio de la espera)
        #ifdef WEAPON_ENABLED
        If crosshairX <> 255 and hasWeapon Then
        #else
        If crosshairX <> 255 Then
        #endif
            Draw1x1Sprite(BULLET_SPRITE_RIGHT_ID + ((crosshairTimer > CROSSHAIR_FLASH_END) bAND 1), crosshairX, crosshairY)
        End If
    #else
    #ifdef SHOOTING_ENABLED
        ' bala, boomerang o golpe de espada (con su sprite, sword.zxp)
        If bulletPositionX <> 0 Then
            Draw1x1Sprite(currentBulletSpriteId, bulletPositionX, bulletPositionY)
        End If
    #endif
    #endif
    
    RenderFrame()
' End Sub
