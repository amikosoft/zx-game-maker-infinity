' Sub drawSprites()
    #ifdef DEMO_MODE_ENABLED
    If protaY < MAX_SCREEN_BOTTOM_PRINT and not demoActive Then
    #else
    If protaY < MAX_SCREEN_BOTTOM_PRINT Then
    #endif
        #ifdef LANTERN_HALO
            ' halo con linterna en pantalla oscura: todos los frames, aunque el sprite no se pinte (invencibilidad)
            if screenIsDark and lanternOn then
                drawSpriteWithHalo()
            end if
        #endif
        #ifdef LIVES_MODE_GRAVEYARD
            #ifdef ENERGY_ENABLED
                If not currentEnergy or Not invincible Or invincible bAnd 2 Then
                    Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
                End If
            #else
                Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
            #endif
        #else
            If not currentLife or Not invincible Or (invincible bAnd 2) Then
                Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
            End If
        #endif
    End If
    
    #ifdef SHOOTING_ENABLED
        ' bala, boomerang o golpe de espada (con su sprite, sword.zxp)
        If bulletPositionX <> 0 Then
            Draw1x1Sprite(currentBulletSpriteId, bulletPositionX, bulletPositionY)
        End If
    #endif
    
    RenderFrame()
' End Sub
