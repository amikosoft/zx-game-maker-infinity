' Despues del mensaje / pantalla de nivel completado (modos arcade y levels), antes de pasar de pantalla
' espera (levelCompleteWait): un tiempo, pulsar ENTER o pulsar disparo
#ifdef LEVEL_COMPLETE_WAIT_ENTER
    waitForReleaseKey()
    pauseUntilPressEnter()
#else
    #ifdef LEVEL_COMPLETE_WAIT_FIRE
        waitForReleaseKey()
        pauseUntilPressFire()
    #else
        dim lcFrame as uinteger
        for lcFrame = 1 to LEVEL_COMPLETE_FRAMES
            asm
                halt
            end asm
        next lcFrame
    #endif
#endif
#ifdef LEVEL_COMPLETE_MUSIC
    ' vuelve la musica del juego (la de la pantalla siguiente se aplica al entrar)
    VortexTracker_Play(MUSIC_ADDRESS)
    musicPlayed = 0
#endif
#ifdef LEVELCOMPLETE_SCREEN_ENABLED
    ' la pantalla levelcomplete tapaba el HUD: se vuelve a cargar con sus valores
    #ifdef HUD2_SCREEN_ENABLED
        #ifdef SCREEN_HUD2_ENABLED
            loadHUDScreen()
        #else
            loadScreen(HUD_SCREEN_ADDRESS)
        #endif
    #else
        loadScreen(HUD_SCREEN_ADDRESS)
    #endif
    #ifdef HISCORE_ENABLED
        Print AT HUD_HISCORE_Y, HUD_HISCORE_X; TEXT_HI_SCORE_ZERO
        Print AT HUD_SCORE_Y, HUD_SCORE_X; TEXT_HI_SCORE_ZERO
    #endif
    printHud()
#endif
