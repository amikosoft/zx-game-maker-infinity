#ifdef SIDE_VIEW
    Function getNextFrameJumpingFalling() As Ubyte
        Dim frame As Ubyte = PROTA_FRAME_JUMP_LEFT
        If protaDirection Then frame = PROTA_FRAME_JUMP_RIGHT
        If enemiesFrame > 4 Then frame = frame + 1
        Return frame
    End Function
    
    Function isFalling() As Ubyte
        If canMoveDown() Then
            #ifdef JETPACK_FUEL
                'If pressingUp() Then
                if verticalAxisKeyPressed = 1 then 
                    jumpCurrentKey = 0
                End If
            #endif
            Return 1
        Else
            If not landed Then
                landed = 1
                jumpCurrentKey = jumpStopValue
                #ifdef JETPACK_FUEL
                    #ifndef JETPACK_INFINITE
                        jumpEnergy = jumpStepsCount
                        printHud()
                    #endif

                    protaY = (protaY + 3) bAnd 252   ' alineado con la celda (hacia abajo)
                #else
                    protaY = protaY bAnd 252         ' alineado con la celda (hacia arriba)
                #endif

                if protaDirection then
                    protaTile = FIRST_RUNNING_PROTA_SPRITE_RIGHT
                else
                    protaTile = FIRST_RUNNING_PROTA_SPRITE_LEFT
                end if
            End If
            Return 0
        End If
    End Function
#endif