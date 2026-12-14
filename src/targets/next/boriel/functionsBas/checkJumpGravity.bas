#ifdef SIDE_VIEW
    #include "checkJumpGravityFunctions.bas"
    
    ' Function getNextFrameJumpingFalling() As Ubyte
    '     If protaDirection Then
    '         Return PROTA_FRAME_JUMP_RIGHT
    '     Else
    '         Return PROTA_FRAME_JUMP_LEFT
    '     End If
    ' End Function
    
    ' Function isFalling() As Ubyte
    '     If canMoveDown() Then
    '         #ifdef JETPACK_FUEL
    '             'If pressingUp() Then
    '             if verticalAxisKeyPressed = 1 then 
    '                 jumpCurrentKey = 0
    '             End If
    '         #endif
    '         Return 1
    '     Else
    '         If not landed Then
    '             landed = 1
    '             jumpCurrentKey = jumpStopValue
    '             #ifdef JETPACK_FUEL
    '                 jumpEnergy = jumpStepsCount
    '                 printHud()
    '             #endif
    '             If protaY bAND 1 Then
    '                 protaY = protaY - 1
    '             End If

    '             if protaDirection then
    '                 protaTile = FIRST_RUNNING_PROTA_SPRITE_RIGHT
    '             else
    '                 protaTile = FIRST_RUNNING_PROTA_SPRITE_LEFT
    '             end if
    '         End If
    '         Return 0
    '     End If
    ' End Function

    #ifndef JETPACK_FUEL
        #ifdef SCREEN_CENITAL_ENABLED
        If screenIsTerrain = 1 or jumpCurrentKey >= jumpStopValue or jumpCurrentKey >= jumpStepsCount - 1 Then
        #else
        If jumpCurrentKey >= jumpStopValue or jumpCurrentKey >= jumpStepsCount - 1 Then
        #endif
            jumpCurrentKey = jumpStopValue
            
            'gravity()
            #ifdef SCREEN_CENITAL_ENABLED
                if screenIsTerrain then
                    ' jumpCurrentKey = jumpStopValue
                    if protaY >= MAX_SCREEN_BOTTOM then
                        #ifdef ARCADE_MODE
                            protaY = PLAYER_BOUNDS_TOP
                        #else
                            #ifdef LEVELS_COLUMNS
                                if currentScreen < LAST_ROW_SCREEN then moveScreen = 2
                            #else
                                moveScreen = 2
                            #endif
                        #endif
                    end if
                    return
                end if
            #endif
            
            If isFalling() Then
                landed = 0
                If protaY >= MAX_SCREEN_BOTTOM Then
                    #ifdef LEVELS_MODE
                        #ifdef LEVELS_COLUMNS
                        if currentScreen < LAST_ROW_SCREEN then
                            moveScreen = 2
                        else
                        #endif
                        landed = 1
                        decrementLife()
                        
                        #ifndef LIVES_MODE_ENABLED
                            jump()
                        #endif
                        #ifdef LEVELS_COLUMNS
                        end if
                        #endif
                    #else
                        #ifdef ARCADE_MODE
                            ' arcade: al salir por abajo vuelve por arriba de la misma pantalla
                            protaY = PLAYER_BOUNDS_TOP
                        #else
                            moveScreen = 2
                        #endif
                    #endif
                Else
                    protaTile = getNextFrameJumpingFalling()
                    
                    protaTile = protaTile + (PROTA_FRAME_FALL_RIGHT - PROTA_FRAME_JUMP_RIGHT) ' mismo frame en la animacion de caida

                    #ifndef JETPACK_FUEL
                        #ifndef LOW_GRAVITY
                            protaY = protaY + 2
                        #Else
                            protaY = protaY + 1
                        #endif
                    #Else
                        protaY = protaY + 1
                    #endif
                End If
            #ifdef UNDER_PLAYER_VALIDATION
                Else
                    'CheckAutoBreakableTile()
                    #include "underTileValidations.bas"
                #endif
            End If
            Return
        End If

        protaTile = getNextFrameJumpingFalling()

        if not (checkProtaTop() or CheckCollision(protaX, protaY + jumpArray(jumpCurrentKey))) Then
            protaY = protaY + jumpArray(jumpCurrentKey)
        End if

        jumpCurrentKey = jumpCurrentKey + 1
    #else
        #ifdef SCREEN_CENITAL_ENABLED
        If screenIsTerrain = 1 or jumpCurrentKey = jumpStopValue Then
        #else
        If jumpCurrentKey = jumpStopValue Then
        #endif
            'gravity()
            #ifdef SCREEN_CENITAL_ENABLED
                if screenIsTerrain then
                    ' jumpCurrentKey = jumpStopValue
                    if protaY >= MAX_SCREEN_BOTTOM then
                        #ifdef ARCADE_MODE
                            protaY = PLAYER_BOUNDS_TOP
                        #else
                            #ifdef LEVELS_COLUMNS
                                if currentScreen < LAST_ROW_SCREEN then moveScreen = 2
                            #else
                                moveScreen = 2
                            #endif
                        #endif
                    end if
                    return
                end if
            #endif
            
            If isFalling() Then
                landed = 0
                If protaY >= MAX_SCREEN_BOTTOM Then
                    #ifdef LEVELS_MODE
                        #ifdef LEVELS_COLUMNS
                        if currentScreen < LAST_ROW_SCREEN then
                            moveScreen = 2
                        else
                        #endif
                        landed = 1
                        decrementLife()
                        
                        #ifndef LIVES_MODE_ENABLED
                            jump()
                        #endif
                        #ifdef LEVELS_COLUMNS
                        end if
                        #endif
                    #else
                        #ifdef ARCADE_MODE
                            ' arcade: al salir por abajo vuelve por arriba de la misma pantalla
                            protaY = PLAYER_BOUNDS_TOP
                        #else
                            moveScreen = 2
                        #endif
                    #endif
                Else
                    protaTile = getNextFrameJumpingFalling()
                    
                    protaTile = protaTile + (PROTA_FRAME_FALL_RIGHT - PROTA_FRAME_JUMP_RIGHT) ' mismo frame en la animacion de caida
                    
                    #ifndef JETPACK_FUEL
                        #ifndef LOW_GRAVITY
                            protaY = protaY + 2
                        #Else
                            protaY = protaY + 1
                        #endif
                    #Else
                        protaY = protaY + 1
                    #endif
                End If
            #ifdef UNDER_PLAYER_VALIDATION
                Else
                    'CheckAutoBreakableTile()
                    #include "underTileValidations.bas"
                #endif
            End If 
            Return
        end if
        
        #ifdef JETPACK_INFINITE
            ' jetpack infinito (jetPackFuel = -1): sin combustible ni contador
            checkProtaTop()
            If verticalAxisKeyPressed = 1 Then
        #else
            If jumpEnergy > 0 Then
                checkProtaTop()
            End if
            
            If verticalAxisKeyPressed = 1 And jumpEnergy > 0 Then
        #endif
            If Not CheckCollision(protaX, protaY - 1) Then
                protaY = protaY - 1
            End If

            protaTile = getNextFrameJumpingFalling()
            #ifndef JETPACK_INFINITE
                jumpCurrentKey = jumpCurrentKey + 1
                jumpEnergy = jumpEnergy - HALF_LOOP
                PRINT AT HUD_JETPACK_FUEL_Y, HUD_JETPACK_FUEL_X; TEXT_3_SPACES
                PRINT AT HUD_JETPACK_FUEL_Y, HUD_JETPACK_FUEL_X; jumpEnergy
            #endif
            Return
        End If
        
        ' stop flight
        jumpCurrentKey = jumpStopValue
    #endif
#endif