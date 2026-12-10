' Mensaje de nivel completado centrado en la zona de juego (modos arcade y levels).
' Deja en lcRow la fila siguiente al mensaje (para escribir debajo).
' Con LEVEL_COMPLETE_BIG cada letra se dibuja a doble tamano (cada pixel 2x2, 16x16): maximo 16 letras.
' Si el proyecto tiene la pantalla levelcomplete.scr se muestra esa en lugar del mensaje.
' Despues se incluye levelCompleteEnd.bas (espera, musica y HUD).
#ifdef LEVEL_COMPLETE_MUSIC
    ' musica 3 mientras se muestra el mensaje (al terminar vuelve la del juego)
    VortexTracker_Play(MUSIC_3_ADDRESS)
#endif
#ifdef LEVELCOMPLETE_SCREEN_ENABLED
    ' pantalla propia: tapa tambien el HUD (se vuelve a cargar en levelCompleteEnd.bas)
    loadScreen(LEVELCOMPLETE_SCREEN_ADDRESS)
#else
    #ifdef LEVEL_COMPLETE_CLEAR
        ' zona de juego limpia (tile vacio con el color de fondo)
        CleanWithTile(0, BACKGROUND_ATTRIBUTE)
    #endif
    #ifdef LEVEL_COMPLETE_COLOR_ENABLED
        ' los tiles de la pantalla cambian al color elegido (como al morir con livesDeadBackgroundColor)
        mapColor(LEVEL_COMPLETE_COLOR)
    #endif
    dim lcText as string = TEXT_LEVEL_COMPLETE
    dim lcLen as ubyte = len(lcText)
    dim lcRow as ubyte = SKIP_HEIGHT_SIZE + (screenHeight >> 1) - 1
    #ifdef LEVEL_COMPLETE_BIG
        if lcLen > 16 then lcLen = 16
        dim lcCol as integer = SKIP_WIDTH_SIZE + (screenWidth >> 1) - lcLen
        if lcCol < 0 then lcCol = 0
        if lcCol + (lcLen << 1) > 32 then lcCol = 32 - (lcLen << 1)

        dim lcFont as uinteger = PEEK(uinteger, 23606)
        dim lcAttr as ubyte = PEEK(23695)
        dim lcChar, lcLine, lcBit, lcByte, lcRowCell, lcPixel, lcX as ubyte
        dim lcWide, lcAddress as uinteger

        for lcChar = 0 to lcLen - 1
            lcX = lcCol + (lcChar << 1)
            for lcLine = 0 to 7
                ' fila del caracter con cada bit duplicado (8 -> 16 pixeles)
                lcByte = PEEK(lcFont + (cast(uinteger, CODE(lcText(lcChar))) << 3) + lcLine)
                lcWide = 0
                for lcBit = 0 to 7
                    if lcByte bAnd (128 >> lcBit) then lcWide = lcWide bOr (49152 >> (lcBit << 1))
                next lcBit
                ' cada fila del caracter ocupa 2 lineas de pixeles
                for lcPixel = (lcLine << 1) to (lcLine << 1) + 1
                    lcRowCell = lcRow + (lcPixel >> 3)
                    lcAddress = 16384 + (cast(uinteger, lcRowCell bAnd 24) << 8) + (cast(uinteger, lcRowCell bAnd 7) << 5) + (cast(uinteger, lcPixel bAnd 7) << 8) + lcX
                    POKE lcAddress, lcWide >> 8
                    POKE lcAddress + 1, lcWide bAnd 255
                next lcPixel
            next lcLine
            lcAddress = 22528 + (cast(uinteger, lcRow) << 5) + lcX
            #ifdef LEVEL_COMPLETE_MULTICOLOR
                ' cada letra con una tinta del 1 al 7 (se mantienen papel, brillo y parpadeo)
                lcAttr = (lcAttr bAnd 248) bOr ((lcChar mod 7) + 1)
            #endif
            POKE lcAddress, lcAttr
            POKE lcAddress + 1, lcAttr
            POKE lcAddress + 32, lcAttr
            POKE lcAddress + 33, lcAttr
        next lcChar
        lcRow = lcRow + 3
    #else
        dim lcCol as integer = SKIP_WIDTH_SIZE + (screenWidth >> 1) - (lcLen >> 1)
        if lcCol < 0 then lcCol = 0
        #ifdef LEVEL_COMPLETE_MULTICOLOR
            ' cada letra con una tinta del 1 al 7
            dim lcChar as ubyte
            for lcChar = 0 to lcLen - 1
                Print AT lcRow, lcCol + lcChar; INK (lcChar mod 7) + 1; lcText(lcChar)
            next lcChar
        #else
            Print AT lcRow, lcCol; lcText
        #endif
        lcRow = lcRow + 2
    #endif
    ' indicacion de la tecla que hay que pulsar (con pantalla propia va dibujada en ella)
    #ifdef LEVEL_COMPLETE_WAIT_ENTER
        Print AT lcRow, SKIP_WIDTH_SIZE + (screenWidth >> 1) - (len(GENERIC_ENTER_CONTINUE) >> 1); GENERIC_ENTER_CONTINUE
    #endif
    #ifdef LEVEL_COMPLETE_WAIT_FIRE
        Print AT lcRow, SKIP_WIDTH_SIZE + (screenWidth >> 1) - (len(GENERIC_FIRE_CONTINUE) >> 1); GENERIC_FIRE_CONTINUE
    #endif
#endif
