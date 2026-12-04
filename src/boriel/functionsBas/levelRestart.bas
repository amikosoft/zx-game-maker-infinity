' Reinicio del nivel al perder una vida (levelRestartOnDeath, modos arcade y levels): la pantalla en arcade,
' la fila de pantallas en levels. Objetos, enemigos y bloques rotos vuelven a su estado inicial.
' Despues hay que recargar la pantalla (en arcade el personaje sale de su posicion de inicio y se recuentan
' los items al recargarla).
dim lrScreen, lrFirst, lrLast as ubyte
dim lrIndex as uinteger
#ifdef LEVELS_MODE
    lrFirst = currentLevel * MAP_SCREENS_WIDTH_COUNT
    lrLast = lrFirst + MAP_SCREENS_WIDTH_COUNT - 1
#else
    lrFirst = currentScreen
    lrLast = currentScreen
#endif
' las filas de objetos de esas pantallas son contiguas: se copian byte a byte desde el estado inicial
for lrIndex = cast(uinteger, lrFirst) * (MAX_ITEMS_COUNT_INDEX + 1) to cast(uinteger, lrLast) * (MAX_ITEMS_COUNT_INDEX + 1) + MAX_ITEMS_COUNT_INDEX
    poke SCREEN_OBJECTS_DATA_ADDRESS + lrIndex, peek(SCREEN_OBJECTS_INITIAL_DATA_ADDRESS + lrIndex)
next lrIndex
for lrScreen = lrFirst to lrLast
    screensStatus(lrScreen) = SCREEN_STATUS_NOT_VISITED
next lrScreen
#ifdef LEVELS_MODE
    ' llaves e items como al empezar el nivel, y el personaje a su inicio
    currentScreen = lrFirst
    currentKeys = levelStartKeys
    currentItems = levelStartItems
    updateProtaData(INITIAL_MAIN_CHARACTER_Y, INITIAL_MAIN_CHARACTER_X, 1, 1)
#endif
