' Paso al siguiente nivel (modo levels): al abrir la puerta del nivel o con el codigo correcto.
' En horizontal (LEVELS_ROWS) cada nivel es una fila del mapa; en vertical (LEVELS_COLUMNS), una columna
' que empieza en la pantalla de inicio (arriba o abajo) de su columna.
currentLevel = currentLevel + 1
#ifdef LEVELS_COLUMNS
    if currentLevel = MAP_SCREENS_WIDTH_COUNT then
#else
    if currentLevel > (SCREENS_COUNT/MAP_SCREENS_WIDTH_COUNT) then
#endif
    moveScreen = 0
    ending()
Else
    #ifdef LEVEL_COMPLETE_MESSAGE
        #include "levelComplete.bas"
        #include "levelCompleteEnd.bas"
    #endif
    
    jumpCurrentKey = jumpStopValue
    #ifdef LANTERN_ENABLED
        lanternOn = 0 ' cada nivel empieza sin linterna
        printHud()
    #endif
    
    #ifdef LEVELS_COLUMNS
        currentScreen = INITIAL_SCREEN + currentLevel
    #else
        currentScreen = currentLevel * MAP_SCREENS_WIDTH_COUNT
    #endif
    #ifdef LEVEL_RESTART_ON_DEATH
        levelStartKeys = currentKeys
        levelStartItems = currentItems
        #ifdef KEYS2_ENABLED
            levelStartKeys2 = currentKeys2
        #endif
    #endif
    protaX = INITIAL_MAIN_CHARACTER_X
    protaY = INITIAL_MAIN_CHARACTER_Y
    
    #ifdef CHECKPOINTS_ENABLED
        protaScreenRespawn = currentScreen
        protaXRespawn = INITIAL_MAIN_CHARACTER_X
        protaYRespawn = INITIAL_MAIN_CHARACTER_Y
    #endif
End if
