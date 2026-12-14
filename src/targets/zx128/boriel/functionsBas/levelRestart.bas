' Reinicio del nivel al perder una vida (levelRestartOnDeath, modos arcade y levels): la pantalla en arcade,
' la fila de pantallas en levels (la columna en vertical levels). Objetos, enemigos y bloques rotos vuelven a su estado inicial.
' Despues hay que recargar la pantalla (en arcade el personaje sale de su posicion de inicio y se recuentan
' los items al recargarla).
dim lrScreen, lrFirst, lrLast as ubyte
dim lrIndex as uinteger
#ifdef LEVELS_COLUMNS
    lrFirst = currentLevel
    lrLast = currentLevel + LAST_ROW_SCREEN
    #define LR_STEP step MAP_SCREENS_WIDTH_COUNT
#else
    #define LR_STEP
    #ifdef LEVELS_ROWS
        lrFirst = currentLevel * MAP_SCREENS_WIDTH_COUNT
        lrLast = lrFirst + MAP_SCREENS_WIDTH_COUNT - 1
    #else
        lrFirst = currentScreen
        lrLast = currentScreen
    #endif
#endif
' los objetos de esas pantallas se copian byte a byte desde el estado inicial (sin los atributos de la fila)
for lrScreen = lrFirst to lrLast LR_STEP
    for lrIndex = 0 to MAX_ITEMS_COUNT_INDEX
        poke SCREEN_OBJECTS_DATA_ADDRESS + cast(uinteger, lrScreen) * SCREEN_ROW_SIZE + lrIndex, peek(SCREEN_OBJECTS_INITIAL_DATA_ADDRESS + cast(uinteger, lrScreen) * (MAX_ITEMS_COUNT_INDEX + 1) + lrIndex)
    next lrIndex
next lrScreen
for lrScreen = lrFirst to lrLast LR_STEP
    screensStatus(lrScreen) = SCREEN_STATUS_NOT_VISITED
next lrScreen
#ifdef LEVELS_MODE
    ' llaves e items como al empezar el nivel, y el personaje a su inicio
    #ifdef LEVELS_COLUMNS
        currentScreen = INITIAL_SCREEN + currentLevel
    #else
        currentScreen = lrFirst
    #endif
    currentKeys = levelStartKeys
    #ifdef KEYS2_ENABLED
        currentKeys2 = levelStartKeys2
    #endif
    currentItems = levelStartItems
    updateProtaData(INITIAL_MAIN_CHARACTER_Y, INITIAL_MAIN_CHARACTER_X, 1, 1)
#endif
