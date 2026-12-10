' Sub drawSprites()
    #ifdef DEMO_MODE_ENABLED
    If protaY < MAX_SCREEN_BOTTOM_PRINT and not demoActive Then
    #else
    If protaY < MAX_SCREEN_BOTTOM_PRINT Then
    #endif
        #ifdef LIVES_MODE_GRAVEYARD
            #ifdef ENERGY_ENABLED
                If not currentEnergy or Not invincible Or invincible bAnd 2 Then
                    #ifdef SPRITES_COLOR_ENABLED
                        #ifdef PLAYER_COLOR_ENABLED
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, PLAYER_COLOR)
                        #Else
                            #ifdef SCREEN_BACKGROUND_ENABLED
                                drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, currentScreenBackground)
                            #else
                                drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, BACKGROUND_ATTRIBUTE)
                            #endif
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
                        #ifdef SCREEN_BACKGROUND_ENABLED
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, currentScreenBackground)
                        #else
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, BACKGROUND_ATTRIBUTE)
                        #endif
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
                        #ifdef SCREEN_BACKGROUND_ENABLED
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, currentScreenBackground)
                        #else
                            drawSpriteWithColor(PROTA_DRAW_TILE, protaX, protaY, BACKGROUND_ATTRIBUTE)
                        #endif
                    #endif
                #Else
                    Draw2x2Sprite(PROTA_DRAW_TILE, protaX, protaY)
                #endif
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
